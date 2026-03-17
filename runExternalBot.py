'''
External ATS Job Applier
Discovers jobs via Google Search and applies to Greenhouse, Ashby, and Lever forms.
Features:
  - Discovered jobs CSV tracks status (pending/applied/failed/skipped/unqualified)
  - AI job qualification check (filters out senior roles, etc.)
  - Custom resume + cover letter generated per job, saved and referenced in CSV

Usage: python3 runExternalBot.py
'''

import os
import csv
import time
from datetime import datetime

# Set CSV field size limit
csv.field_size_limit(1000000)

# Config imports
from config.personals import (
    first_name, last_name, phone_number, current_city, 
    street, state, zipcode, country,
    ethnicity, gender, disability_status, veteran_status
)
from config.questions import (
    default_resume_path, years_of_experience, require_visa,
    website, linkedIn, desired_salary, us_citizenship,
    linkedin_headline, linkedin_summary, cover_letter, 
    user_information_all, recent_employer, confidence_level,
    pause_before_submit
)
from config.secrets import use_AI, ai_provider, llm_api_key, llm_model, local_llm_model, local_llm_url
from config.external_search import (
    search_terms, platforms, time_filter, include_remote,
    max_google_pages, search_delay, apply_delay,
    pause_before_submit as ext_pause_before_submit,
    max_applications, applied_file, failed_file, 
    discovered_jobs_file, search_location, github_url,
    work_authorized, require_sponsorship,
    demo_gender, demo_race, demo_veteran, demo_disability,
    how_did_you_hear, willing_to_relocate, earliest_start_date
)

from modules.helpers import print_lg, critical_error_log, make_directories
from modules.job_discovery import discover_jobs
from modules.greenhouse_applier import apply_greenhouse
from modules.ashby_applier import apply_ashby
from modules.lever_applier import apply_lever
from modules.resume_generator import (
    generate_custom_resume, generate_custom_cover_letter, 
    check_job_qualification
)


# ─────────────────────────────────────────────────────────────
# CSV column names for discovered_jobs tracking
# ─────────────────────────────────────────────────────────────
DISC_FIELDS = [
    'url', 'title', 'company', 'platform', 'discovered_at',
    'status',           # pending | applied | failed | skipped | unqualified
    'qualification',    # AI qualification reason
    'resume_path',      # path to generated resume
    'cover_letter_path', # path to generated cover letter
    'applied_at',       # timestamp when applied
    'message'           # success/error message
]


def build_personal_info() -> dict:
    '''Builds the personal info dict from config.'''
    return {
        "first_name": first_name.strip(),
        "last_name": last_name.strip(),
        "email": "",  # Will be prompted
        "phone": phone_number,
        "linkedin": linkedIn,
        "website": website,
        "github": github_url,
        "resume_path": default_resume_path,
        "cover_letter": cover_letter,
        "city": current_city if current_city else "Frisco, TX",
        "state": state,
        "country": country,
        "desired_salary": desired_salary,
        "years_of_experience": years_of_experience,
        "recent_employer": recent_employer,
        "user_information_all": user_information_all,
        "require_visa": require_visa,
        "us_citizenship": us_citizenship,
        # Demographic answers
        "work_authorized": work_authorized,
        "require_sponsorship": require_sponsorship,
        "demo_gender": demo_gender,
        "demo_race": demo_race,
        "demo_veteran": demo_veteran,
        "demo_disability": demo_disability,
        "how_did_you_hear": how_did_you_hear,
        "willing_to_relocate": willing_to_relocate,
        "earliest_start_date": earliest_start_date,
    }


# ─────────────────────────────────────────────────────────────
# CSV helper functions — discovered_jobs.csv is the single
# source of truth, updated in‑place after every job is processed
# ─────────────────────────────────────────────────────────────
def save_discovered_jobs(jobs: list[dict], file_path: str):
    '''Saves discovered jobs to CSV (initial write with status=pending).'''
    make_directories([file_path])
    with open(file_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=DISC_FIELDS)
        writer.writeheader()
        for job in jobs:
            writer.writerow({
                'url': job.get('url', ''),
                'title': job.get('title', 'Unknown')[:200],
                'company': job.get('company', 'Unknown'),
                'platform': job.get('platform', 'Unknown'),
                'discovered_at': job.get('discovered_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                'status': job.get('status', 'pending'),
                'qualification': job.get('qualification', ''),
                'resume_path': job.get('resume_path', ''),
                'cover_letter_path': job.get('cover_letter_path', ''),
                'applied_at': job.get('applied_at', ''),
                'message': job.get('message', ''),
            })
    print_lg(f"Saved {len(jobs)} jobs to: {file_path}")


def load_discovered_jobs(file_path: str) -> list[dict]:
    '''Loads jobs from CSV, preserving all columns.'''
    jobs = []
    if not os.path.exists(file_path):
        return jobs
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                jobs.append(dict(row))
        print_lg(f"Loaded {len(jobs)} jobs from: {file_path}")
    except Exception as e:
        print_lg(f"Error loading discovered jobs: {e}")
    return jobs


def update_job_in_csv(file_path: str, all_jobs: list[dict]):
    '''Rewrites the entire CSV with updated job statuses.'''
    try:
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=DISC_FIELDS)
            writer.writeheader()
            for job in all_jobs:
                row = {field: job.get(field, '') for field in DISC_FIELDS}
                writer.writerow(row)
    except Exception as e:
        print_lg(f"Error updating CSV: {e}")


def log_to_applied_file(file_path: str, job: dict, success: bool, message: str):
    '''Also appends to the applied/failed history CSV for backward compatibility.'''
    try:
        target = file_path if success else failed_file
        make_directories([target])
        fieldnames = ['Job URL', 'Title', 'Company', 'Platform', 'Date Applied', 
                      'Status', 'Message', 'Resume Path', 'Cover Letter Path']
        file_exists = os.path.exists(target) and os.path.getsize(target) > 0
        with open(target, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerow({
                'Job URL': job.get('url', ''),
                'Title': job.get('title', 'Unknown')[:200],
                'Company': job.get('company', 'Unknown'),
                'Platform': job.get('platform', 'Unknown'),
                'Date Applied': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'Status': 'Applied' if success else 'Failed',
                'Message': str(message)[:500],
                'Resume Path': job.get('resume_path', ''),
                'Cover Letter Path': job.get('cover_letter_path', ''),
            })
    except Exception as e:
        print_lg(f"Error logging to applied file: {e}")


# ─────────────────────────────────────────────────────────────
# Job description extraction
# ─────────────────────────────────────────────────────────────
def extract_job_description(driver, platform: str) -> str:
    '''Extracts job description text from the currently loaded page.'''
    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import NoSuchElementException
    
    selectors_map = {
        "greenhouse": [
            "div.job__description", "div#content", "div.job-post-content",
            "section.job-description", "div[class*='description']"
        ],
        "ashby": [
            "div[class*='description']", "div[class*='job-description']",
            "div[class*='posting-']", "section[class*='description']"
        ],
        "lever": [
            "div.section-wrapper", "div.posting-page", "div[class*='description']"
        ],
    }
    
    selectors = selectors_map.get(platform, selectors_map["greenhouse"])
    
    for sel in selectors:
        try:
            elem = driver.find_element(By.CSS_SELECTOR, sel)
            text = elem.text.strip()
            if text and len(text) > 100:
                return text[:4000]
        except NoSuchElementException:
            continue
    
    # Fallback: grab all body text
    try:
        body = driver.find_element(By.TAG_NAME, "body")
        return body.text.strip()[:4000]
    except:
        pass
    return ""


# ─────────────────────────────────────────────────────────────
# Browser health check
# ─────────────────────────────────────────────────────────────
def is_browser_alive(driver) -> bool:
    try:
        _ = driver.current_url
        return True
    except:
        return False


def get_email_from_user() -> str:
    from pyautogui import prompt
    email = prompt(
        "Enter your email address for job applications.\n"
        "(This will be used to fill email fields on application forms)",
        "Email Address",
        default="luvpatel2001@gmail.com"
    )
    return email or "luvpatel2001@gmail.com"


# ─────────────────────────────────────────────────────────────
# Main entry point
# ─────────────────────────────────────────────────────────────
def main():
    import pyautogui
    pyautogui.FAILSAFE = False
    
    print_lg("\n" + "="*80)
    print_lg("External ATS Job Applier — Greenhouse, Ashby, Lever")
    print_lg(f"   Date: {datetime.now()}")
    print_lg("="*80 + "\n")
    
    make_directories([applied_file, failed_file, discovered_jobs_file, 
                      "logs/screenshots", "all resumes/generated/temp"])
    
    personal_info = build_personal_info()
    email = get_email_from_user()
    personal_info["email"] = email
    
    if not os.path.exists(default_resume_path):
        pyautogui.alert(
            f'Resume not found at: "{default_resume_path}"\n\n'
            'Please update default_resume_path in config/questions.py.',
            "Missing Resume", "OK"
        )
    
    # Set up Chrome
    print_lg("Setting up Chrome browser...")
    from modules.open_chrome import driver, actions, wait
    
    if driver is None:
        print_lg("Failed to create Chrome session! Exiting.")
        return
    
    # Set up AI — Gemini for resume/CL, Ollama for qualification + form questions
    ai_client = None          # Gemini (or other cloud provider)
    ai_answer_fn = None       # Cloud answer function (backup for forms)
    ai_completion_fn = None   # Cloud completion for resume/cover letter
    local_client = None       # Ollama local client
    local_answer_fn = None    # Local answer function for form questions
    local_completion_fn = None  # Local completion for qualification
    
    if use_AI:
        # 1. Initialize cloud AI (Gemini) — for resume + cover letter generation
        try:
            if ai_provider == "gemini":
                from modules.ai.geminiConnections import gemini_create_client, gemini_answer_question, gemini_completion
                ai_client = gemini_create_client()
                ai_answer_fn = gemini_answer_question
                ai_completion_fn = gemini_completion
            elif ai_provider == "openai":
                from modules.ai.openaiConnections import ai_create_openai_client, ai_answer_question
                ai_client = ai_create_openai_client()
                ai_answer_fn = ai_answer_question
            elif ai_provider == "deepseek":
                from modules.ai.deepseekConnections import deepseek_create_client, deepseek_answer_question
                ai_client = deepseek_create_client()
                ai_answer_fn = deepseek_answer_question
            
            if ai_client:
                print_lg(f"Cloud AI ready ({ai_provider}) — used for resume + cover letter")
            else:
                print_lg("Cloud AI failed to initialize — will use fallback answers")
        except Exception as e:
            print_lg(f"Failed to initialize cloud AI: {e}")
        
        # 2. Initialize local AI (Ollama) — for qualification checks + form questions
        try:
            from modules.ai.ollamaConnections import ollama_create_client, ollama_answer_question, ollama_completion
            local_client = ollama_create_client(base_url=local_llm_url, model=local_llm_model)
            if local_client:
                local_answer_fn = ollama_answer_question
                local_completion_fn = ollama_completion
                print_lg("Local AI ready (Ollama) — used for qualification + form questions")
            else:
                print_lg("Ollama not available — falling back to cloud AI for all tasks")
                local_client = ai_client
                local_answer_fn = ai_answer_fn
                local_completion_fn = ai_completion_fn
        except Exception as e:
            print_lg(f"Failed to initialize Ollama: {e}. Falling back to cloud AI.")
            local_client = ai_client
            local_answer_fn = ai_answer_fn
            local_completion_fn = ai_completion_fn
    
    # Stats
    all_jobs = []
    applied_count = 0
    failed_count = 0
    skipped_count = 0
    unqualified_count = 0
    
    try:
        # ──────────────────────────────────────────────
        # Check for previously discovered jobs
        # ──────────────────────────────────────────────
        previous_jobs = load_discovered_jobs(discovered_jobs_file)
        
        if previous_jobs:
            # Build status breakdown
            status_counts = {}
            for j in previous_jobs:
                s = j.get('status', 'pending')
                status_counts[s] = status_counts.get(s, 0) + 1
            
            pending_n = status_counts.get('pending', 0)
            applied_n = status_counts.get('applied', 0)
            failed_n = status_counts.get('failed', 0)
            skipped_n = status_counts.get('skipped', 0)
            unqualified_n = status_counts.get('unqualified', 0)
            
            breakdown = (
                f"Previous session: {len(previous_jobs)} jobs\n"
                f"  Applied:      {applied_n}\n"
                f"  Failed:       {failed_n}\n"
                f"  Skipped:      {skipped_n}\n"
                f"  Unqualified:  {unqualified_n}\n"
                f"  Pending:      {pending_n}\n"
            )
            print_lg(breakdown)
            
            # Build button list based on what's available
            buttons = []
            if pending_n > 0:
                buttons.append(f"Resume Pending ({pending_n})")
            if failed_n > 0:
                buttons.append(f"Retry Failed ({failed_n})")
            buttons.append("Fresh Search")
            buttons.append("Cancel")
            
            decision = pyautogui.confirm(
                breakdown + "\nWhat would you like to do?",
                "Previous Jobs Found",
                buttons
            )
            
            if decision and decision.startswith("Resume Pending"):
                all_jobs = previous_jobs
                print_lg(f"Resuming from first pending job ({pending_n} remaining)...")
            elif decision and decision.startswith("Retry Failed"):
                # Reset failed jobs back to pending
                for j in previous_jobs:
                    if j.get('status') == 'failed':
                        j['status'] = 'pending'
                        j['message'] = ''
                        j['resume_path'] = ''
                        j['cover_letter_path'] = ''
                all_jobs = previous_jobs
                new_pending = sum(1 for j in all_jobs if j.get('status') == 'pending')
                update_job_in_csv(discovered_jobs_file, all_jobs)
                print_lg(f"Reset {failed_n} failed jobs to pending. Total pending: {new_pending}")
            elif decision == "Fresh Search":
                # Back up old CSV before overwriting
                backup_path = discovered_jobs_file.replace('.csv', f'_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
                try:
                    import shutil
                    shutil.copy2(discovered_jobs_file, backup_path)
                    print_lg(f"Backed up old CSV to: {backup_path}")
                except:
                    pass
                # all_jobs stays empty → triggers fresh search below
            else:
                print_lg("Cancelled by user.")
                return
        
        if not all_jobs:
            # Phase 1: Discover jobs
            print_lg("\n" + "-"*60)
            print_lg("PHASE 1: Job Discovery via Google Search")
            print_lg("-"*60 + "\n")
            
            raw_jobs = discover_jobs(
                driver, wait,
                search_terms=search_terms,
                platforms=platforms,
                time_filter=time_filter,
                include_remote=include_remote,
                location=search_location,
                max_pages=max_google_pages,
                search_delay=search_delay,
                applied_file=applied_file
            )
            
            if not raw_jobs:
                print_lg("No new jobs found! Try broadening search terms or time filter.")
                return
            
            # Convert to tracked format with status column
            all_jobs = []
            for j in raw_jobs:
                all_jobs.append({
                    'url': j.get('url', ''),
                    'title': j.get('title', 'Unknown'),
                    'company': j.get('company', 'Unknown'),
                    'platform': j.get('platform', 'Unknown'),
                    'discovered_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'status': 'pending',
                    'qualification': '',
                    'resume_path': '',
                    'cover_letter_path': '',
                    'applied_at': '',
                    'message': '',
                })
            
            save_discovered_jobs(all_jobs, discovered_jobs_file)
        
        # Show summary
        pending = [j for j in all_jobs if j.get('status', 'pending') == 'pending']
        platform_counts = {}
        for j in pending:
            p = j['platform']
            platform_counts[p] = platform_counts.get(p, 0) + 1
        
        print_lg(f"\n{len(pending)} pending jobs to process:")
        for p, c in platform_counts.items():
            print_lg(f"   {p}: {c} jobs")
        
        # Removed the manual confirmation dialog for starting Phase 2
        # It now proceeds automatically as requested by the user.
        
        # ──────────────────────────────────────────────
        # Phase 2: Qualify, Generate Docs, Apply
        # ──────────────────────────────────────────────
        print_lg("\n" + "-"*60)
        print_lg("PHASE 2: Qualify → Generate → Apply")
        print_lg("-"*60 + "\n")
        
        consecutive_failures = 0
        processed = 0
        
        for i, job in enumerate(all_jobs):
            # Only process pending jobs
            if job.get('status', 'pending') != 'pending':
                continue
            
            if applied_count >= max_applications:
                print_lg(f"\nReached max applications limit ({max_applications}). Stopping.")
                break
            
            if not is_browser_alive(driver):
                print_lg("\nBrowser window closed! Saving progress...")
                update_job_in_csv(discovered_jobs_file, all_jobs)
                break
            
            if consecutive_failures >= 5:
                print_lg("\n5 consecutive failures — stopping.")
                update_job_in_csv(discovered_jobs_file, all_jobs)
                break
            
            processed += 1
            remaining_pending = sum(1 for j in all_jobs if j.get('status') == 'pending')
            
            print_lg(f"\n{'='*50}")
            print_lg(f"Job {processed} (pending: {remaining_pending}): {job.get('title', 'Unknown')}")
            print_lg(f"Company: {job.get('company', 'Unknown')}")
            print_lg(f"Platform: {job.get('platform', 'Unknown')}")
            print_lg(f"URL: {job['url']}")
            print_lg(f"{'='*50}\n")
            
            try:
                platform = job.get("platform", "")
                
                # ─── Step 1: Load the page and extract JD ───
                print_lg("   Step 1: Loading page and extracting job description...")
                driver.get(job['url'])
                time.sleep(3)
                
                job_description = extract_job_description(driver, platform)
                
                if not job_description or len(job_description) < 50:
                    print_lg("   Could not extract job description, skipping qualification check")
                    job_description = job.get('title', '')
                
                # ─── Step 2: Check qualification (LOCAL AI — no rate limit) ───
                print_lg("   Step 2: Checking qualification with local AI...")
                is_qualified, qual_reason, confidence = check_job_qualification(
                    local_client, local_completion_fn,
                    job_title=job.get('title', ''),
                    company=job.get('company', ''),
                    job_description=job_description,
                    base_resume=user_information_all,
                    years_experience=years_of_experience
                )
                
                job['qualification'] = qual_reason
                print_lg(f"   Qualification: {'PASS' if is_qualified else 'FAIL'} "
                         f"(confidence: {confidence}/10) — {qual_reason}")
                
                if not is_qualified and confidence >= 7:
                    print_lg(f"   SKIPPING: Not qualified (high confidence)")
                    job['status'] = 'unqualified'
                    job['message'] = f"Not qualified: {qual_reason}"
                    unqualified_count += 1
                    update_job_in_csv(discovered_jobs_file, all_jobs)
                    continue
                elif not is_qualified and confidence < 7:
                    # Low confidence — let user decide
                    user_decision = pyautogui.confirm(
                        f"AI says you may NOT be qualified for this role:\n\n"
                        f"Title: {job.get('title', '')}\n"
                        f"Company: {job.get('company', '')}\n"
                        f"Reason: {qual_reason}\n"
                        f"AI Confidence: {confidence}/10\n\n"
                        f"Apply anyway?",
                        "Qualification Check",
                        ["Apply Anyway", "Skip"]
                    )
                    if user_decision == "Skip":
                        job['status'] = 'unqualified'
                        job['message'] = f"User skipped: {qual_reason}"
                        unqualified_count += 1
                        update_job_in_csv(discovered_jobs_file, all_jobs)
                        continue
                
                # ─── Step 3: Generate custom resume ───
                print_lg("   Step 3: Generating custom resume...")
                resume_text, resume_path = generate_custom_resume(
                    ai_client, ai_completion_fn,
                    job_title=job.get('title', ''),
                    company=job.get('company', ''),
                    job_description=job_description,
                    base_resume=user_information_all,
                    platform=platform
                )
                job['resume_path'] = resume_path
                
                # ─── Step 4: Generate custom cover letter ───
                print_lg("   Step 4: Generating custom cover letter...")
                cl_text, cl_path = generate_custom_cover_letter(
                    ai_client, ai_completion_fn,
                    job_title=job.get('title', ''),
                    company=job.get('company', ''),
                    job_description=job_description,
                    base_resume=user_information_all,
                    base_cover_letter=cover_letter,
                    personal_info=personal_info,
                    platform=platform
                )
                job['cover_letter_path'] = cl_path
                
                # Save progress so far
                update_job_in_csv(discovered_jobs_file, all_jobs)
                
                # ─── Step 5: Fill and submit the form ───
                print_lg("   Step 5: Filling application form...")
                
                # Pass generated files to the applier via personal_info
                personal_info["custom_resume_path"] = resume_path or ""
                personal_info["custom_cover_letter_path"] = cl_path or ""
                
                # Navigate back to the job page (we may have scrolled around)
                driver.get(job['url'])
                time.sleep(3)
                
                use_pause = ext_pause_before_submit
                
                if platform == "greenhouse":
                    success, message = apply_greenhouse(
                        driver, wait, actions, job["url"], personal_info,
                        local_client, local_answer_fn,
                        job_description=job_description,
                        pause_before_submit=use_pause
                    )
                elif platform == "ashby":
                    success, message = apply_ashby(
                        driver, wait, actions, job["url"], personal_info,
                        local_client, local_answer_fn,
                        job_description=job_description,
                        pause_before_submit=use_pause
                    )
                elif platform == "lever":
                    success, message = apply_lever(
                        driver, wait, actions, job["url"], personal_info,
                        local_client, local_answer_fn,
                        job_description=job_description,
                        pause_before_submit=use_pause
                    )
                else:
                    print_lg(f"   Unknown platform: {platform}. Skipping.")
                    job['status'] = 'skipped'
                    job['message'] = f"Unknown platform: {platform}"
                    skipped_count += 1
                    update_job_in_csv(discovered_jobs_file, all_jobs)
                    continue
                
                # ─── Update status ───
                if success:
                    applied_count += 1
                    consecutive_failures = 0
                    job['status'] = 'applied'
                    job['applied_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    job['message'] = message
                    print_lg(f"   APPLIED! ({applied_count} total)")
                elif "skip" in message.lower():
                    skipped_count += 1
                    consecutive_failures = 0
                    job['status'] = 'skipped'
                    job['message'] = message
                    print_lg(f"   Skipped: {message}")
                else:
                    failed_count += 1
                    consecutive_failures += 1
                    job['status'] = 'failed'
                    job['message'] = message
                    print_lg(f"   Failed: {message}")
                
                # Write to both CSVs
                update_job_in_csv(discovered_jobs_file, all_jobs)
                log_to_applied_file(applied_file, job, success, message)
                
                # Delay between applications
                if processed < remaining_pending:
                    print_lg(f"   Waiting {apply_delay}s...")
                    time.sleep(apply_delay)
                    
            except Exception as e:
                error_msg = str(e)
                
                # Detect browser death
                if "no such window" in error_msg.lower() or "session" in error_msg.lower():
                    print_lg(f"\nBrowser crashed! Saving progress...")
                    job['status'] = 'failed'
                    job['message'] = 'Browser crashed'
                    update_job_in_csv(discovered_jobs_file, all_jobs)
                    break
                
                failed_count += 1
                consecutive_failures += 1
                job['status'] = 'failed'
                job['message'] = error_msg[:500]
                print_lg(f"   Error: {error_msg[:200]}")
                update_job_in_csv(discovered_jobs_file, all_jobs)
                log_to_applied_file(applied_file, job, False, error_msg)
    
    except KeyboardInterrupt:
        print_lg("\n\nInterrupted by user (Ctrl+C)")
        update_job_in_csv(discovered_jobs_file, all_jobs)
    except Exception as e:
        print_lg(f"\nFatal error: {e}")
        critical_error_log("Fatal error in external bot", e)
        update_job_in_csv(discovered_jobs_file, all_jobs)
    finally:
        # Count final statuses
        status_counts = {}
        for j in all_jobs:
            s = j.get('status', 'pending')
            status_counts[s] = status_counts.get(s, 0) + 1
        
        summary = f"""
{'='*60}
SESSION SUMMARY
{'='*60}
   Total discovered:       {len(all_jobs)}
   Applied:                {status_counts.get('applied', 0)}
   Failed:                 {status_counts.get('failed', 0)}
   Skipped:                {status_counts.get('skipped', 0)}
   Not Qualified:          {status_counts.get('unqualified', 0)}
   Still Pending:          {status_counts.get('pending', 0)}
   
   Generated Resumes:      {sum(1 for j in all_jobs if j.get('resume_path'))}
   Generated Cover Letters: {sum(1 for j in all_jobs if j.get('cover_letter_path'))}
   
   Tracking CSV:           {discovered_jobs_file}
   Applied History:        {applied_file}
   Generated Files:        all resumes/generated/
{'='*60}
"""
        print_lg(summary)
        
        try:
            pyautogui.alert(summary, "Session Complete")
        except:
            pass
        
        try:
            if driver:
                driver.quit()
        except:
            pass
        
        print_lg("Browser closed. Done!")


if __name__ == "__main__":
    main()
