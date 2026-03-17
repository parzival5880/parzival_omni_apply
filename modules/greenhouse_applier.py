'''
Greenhouse Application Form Filler
Automates filling and submitting job applications on Greenhouse (job-boards.greenhouse.io).
'''

import os
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support.select import Select
from selenium.webdriver.remote.webelement import WebElement
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException, 
    ElementNotInteractableException, ElementClickInterceptedException
)
from selenium.webdriver.common.keys import Keys

from modules.helpers import print_lg, critical_error_log, buffer


def apply_greenhouse(driver, wait, actions, job_url: str, personal_info: dict, 
                     ai_client=None, ai_answer_fn=None, job_description: str = "",
                     pause_before_submit: bool = True) -> tuple[bool, str]:
    '''
    Fills and submits a Greenhouse job application form.
    
    Args:
        driver: Selenium WebDriver
        wait: WebDriverWait instance
        actions: ActionChains instance  
        job_url: URL of the Greenhouse job posting
        personal_info: Dict with keys: first_name, last_name, email, phone, 
                       linkedin, website, resume_path, cover_letter,
                       user_information_all
        ai_client: Gemini AI client (optional)
        ai_answer_fn: Function to call for AI answers (optional)
        job_description: Job description text for AI context
        pause_before_submit: Whether to pause for manual review before submitting
    
    Returns:
        (success: bool, message: str)
    '''
    try:
        print_lg(f"Opening Greenhouse job page: {job_url}")
        driver.get(job_url)
        time.sleep(3)
        
        # Extract job description for AI context
        if not job_description:
            job_description = _extract_job_description(driver)
        
        # Find and click the Apply button (some pages show the form directly)
        if not _click_apply_button(driver, wait):
            print_lg("Apply button not found or form already visible")
        
        time.sleep(2)
        
        # Fill the application form
        form = _find_application_form(driver)
        if not form:
            return False, "Could not find application form"
        
        # Fill standard fields
        _fill_text_field(form, "first_name", personal_info.get("first_name", ""))
        _fill_text_field(form, "last_name", personal_info.get("last_name", ""))
        _fill_text_field(form, "email", personal_info.get("email", ""))
        _fill_text_field(form, "phone", personal_info.get("phone", ""))
        
        # Fill LinkedIn and Website (use only ONE keyword per call to avoid double-fill)
        _fill_field_by_labels(form, ["linkedin"], personal_info.get("linkedin", ""))
        _fill_field_by_labels(form, ["portfolio", "website", "personal website"], 
                             personal_info.get("website", ""))
        _fill_field_by_labels(form, ["github"], personal_info.get("github", ""))
        
        # Upload resume — prefer generated custom resume if available
        custom_resume = personal_info.get("custom_resume_path", "")
        default_resume = personal_info.get("resume_path", "")
        resume_to_upload = ""
        if custom_resume and os.path.exists(custom_resume):
            resume_to_upload = custom_resume
            print_lg(f"   Using generated custom resume: {os.path.basename(custom_resume)}")
        elif default_resume and os.path.exists(default_resume):
            resume_to_upload = default_resume
        if resume_to_upload:
            _upload_file(form, resume_to_upload, "resume")
        
        # Upload cover letter if generated
        custom_cl = personal_info.get("custom_cover_letter_path", "")
        if custom_cl and os.path.exists(custom_cl):
            _upload_file(form, custom_cl, "cover")
        
        # Handle location/city fields
        _fill_field_by_labels(form, ["location", "city", "current location"], 
                             personal_info.get("city", ""))
        _fill_field_by_labels(form, ["country"], personal_info.get("country", ""))
        
        # Handle dropdowns FIRST (demographic selects, sponsorship, etc.)
        # This prevents _answer_custom_questions from calling AI for these
        _handle_dropdowns(form, personal_info, ai_client, ai_answer_fn, job_description)
        
        # Handle checkboxes (terms, EEOC, etc.)
        _handle_checkboxes(form)
        
        # Handle custom text questions using AI (AFTER dropdowns so we don't duplicate)
        _answer_custom_questions(form, driver, personal_info, ai_client, ai_answer_fn, job_description)
        
        # Pause for review if configured
        if pause_before_submit:
            from pyautogui import confirm
            decision = confirm(
                "Please review the Greenhouse application form.\n\n"
                "Verify all fields are filled correctly.\n"
                "DO NOT click Submit yourself.\n\n"
                "Click 'Submit Application' when ready, or 'Skip' to skip this job.",
                "Review Application",
                ["Submit Application", "Skip"]
            )
            if decision == "Skip":
                return False, "Skipped by user"
        
        # Submit the form
        success = _click_submit(driver, wait)
        if success:
            return True, "Successfully submitted"
        else:
            return False, "Failed to click submit button"
    
    except Exception as e:
        print_lg(f"Error applying to Greenhouse job: {e}")
        critical_error_log("Greenhouse application error", e)
        return False, str(e)


def _extract_job_description(driver) -> str:
    '''Extracts job description text from the page.'''
    try:
        # Greenhouse typically has the description in a content section
        selectors = [
            "div.job__description",
            "div#content",
            "div.job-post-content",
            "section.job-description",
            "div[class*='description']"
        ]
        for selector in selectors:
            try:
                elem = driver.find_element(By.CSS_SELECTOR, selector)
                if elem and elem.text.strip():
                    return elem.text.strip()[:3000]  # Limit for AI context
            except NoSuchElementException:
                continue
    except:
        pass
    return ""


def _click_apply_button(driver, wait) -> bool:
    '''Clicks the Apply button on the job page.'''
    try:
        selectors = [
            "a.postings-btn",
            "a[data-job-id]",
            "a.btn--apply",
            "//a[contains(text(), 'Apply')]",
            "//button[contains(text(), 'Apply')]",
            "//a[contains(@class, 'apply')]",
        ]
        for selector in selectors:
            try:
                if selector.startswith("//"):
                    btn = driver.find_element(By.XPATH, selector)
                else:
                    btn = driver.find_element(By.CSS_SELECTOR, selector)
                btn.click()
                time.sleep(2)
                return True
            except (NoSuchElementException, ElementNotInteractableException):
                continue
    except:
        pass
    return False


def _find_application_form(driver) -> WebElement | None:
    '''Finds the application form element.'''
    selectors = [
        "form#application-form",
        "form[action*='applications']",
        "form#application_form",
        "div#application",
        "form",
    ]
    for selector in selectors:
        try:
            form = driver.find_element(By.CSS_SELECTOR, selector)
            if form:
                return form
        except NoSuchElementException:
            continue
    return None


def _fill_text_field(container: WebElement, field_name: str, value: str) -> bool:
    '''Fills a text input field by name/id attribute.'''
    if not value:
        return False
    selectors = [
        f"input[name*='{field_name}']",
        f"input[id*='{field_name}']",
        f"input[autocomplete*='{field_name}']",
    ]
    for selector in selectors:
        try:
            field = container.find_element(By.CSS_SELECTOR, selector)
            if field and field.is_displayed():
                field.clear()
                field.send_keys(value)
                return True
        except (NoSuchElementException, ElementNotInteractableException):
            continue
    return False


def _fill_field_by_labels(container: WebElement, label_keywords: list[str], value: str) -> bool:
    '''Fills a field by finding its label and then the associated input.'''
    if not value:
        return False
    try:
        labels = container.find_elements(By.TAG_NAME, "label")
        for label in labels:
            label_text = label.text.lower().strip()
            for keyword in label_keywords:
                if keyword.lower() in label_text:
                    # Try to find the input via 'for' attribute
                    for_attr = label.get_attribute("for")
                    if for_attr:
                        try:
                            field = container.find_element(By.ID, for_attr)
                            if field and field.is_displayed():
                                field.clear()
                                field.send_keys(value)
                                time.sleep(1)
                                field.send_keys(Keys.DOWN)
                                time.sleep(0.5)
                                field.send_keys(Keys.RETURN)
                                return True
                        except NoSuchElementException:
                            pass
                    # Try to find input inside the label's parent
                    try:
                        parent = label.find_element(By.XPATH, "./..")
                        field = parent.find_element(By.CSS_SELECTOR, "input, textarea")
                        if field and field.is_displayed():
                            field.clear()
                            field.send_keys(value)
                            time.sleep(1)
                            field.send_keys(Keys.DOWN)
                            time.sleep(0.5)
                            field.send_keys(Keys.RETURN)
                            return True
                    except (NoSuchElementException, ElementNotInteractableException):
                        pass
    except Exception as e:
        print_lg(f"Error filling field by label ({label_keywords}):", e)
    return False


def _upload_file(container: WebElement, file_path: str, file_type: str = "resume") -> bool:
    '''Uploads a file (resume, cover letter) to a file input.'''
    try:
        abs_path = os.path.abspath(file_path)
        # Find file inputs
        file_inputs = container.find_elements(By.CSS_SELECTOR, "input[type='file']")
        for file_input in file_inputs:
            # Check if this is the right file input by looking at nearby labels
            try:
                parent = file_input.find_element(By.XPATH, "./ancestor::div[contains(@class, 'field')]")
                parent_text = parent.text.lower()
                if file_type.lower() in parent_text:
                    file_input.send_keys(abs_path)
                    print_lg(f"   Uploaded {file_type}: {os.path.basename(file_path)}")
                    time.sleep(1)
                    return True
            except:
                pass
        
        # Fallback: if only one file input, upload to it
        if len(file_inputs) == 1:
            file_inputs[0].send_keys(abs_path)
            print_lg(f"   Uploaded file: {os.path.basename(file_path)}")
            time.sleep(1)
            return True
        
        # If multiple, upload to the first one (usually resume)
        if file_inputs and file_type == "resume":
            file_inputs[0].send_keys(abs_path)
            print_lg(f"   Uploaded resume: {os.path.basename(file_path)}")
            time.sleep(1)
            return True
            
    except Exception as e:
        print_lg(f"Error uploading {file_type}:", e)
    return False


def _answer_custom_questions(form: WebElement, driver, personal_info: dict, 
                             ai_client, ai_answer_fn, job_description: str):
    '''Answers text/textarea custom questions on the form using AI or defaults.
    Only for questions NOT handled by _handle_dropdowns or standard field filling.'''
    try:
        all_inputs = form.find_elements(By.CSS_SELECTOR, "input[type='text'], textarea")
        
        for inp in all_inputs:
            try:
                if not inp.is_displayed():
                    continue
                    
                current_value = inp.get_attribute("value") or inp.text
                if current_value.strip():
                    continue  # Already filled
                
                label_text = _get_field_label(form, inp)
                if not label_text:
                    continue
                
                label_lower = label_text.lower()
                
                # Skip ALL fields we handle elsewhere (standard + demographic)
                skip_fields = [
                    # Standard fields
                    "first", "last", "name", "email", "phone", "linkedin", "website", 
                    "portfolio", "resume", "cover letter", "city", "location", "country",
                    "github", "address", "zip", "state", "street",
                    # Demographic / EEOC fields — NEVER call AI for these
                    "gender", "sex", "race", "ethnic", "hispanic", "latino",
                    "veteran", "disability", "disabled",
                    "sponsor", "visa", "authorized", "authorization", "eligible", "legally",
                    "clearance", "relocat",
                ]
                if any(kf in label_lower for kf in skip_fields):
                    continue
                
                # Try FALLBACK answers FIRST (no API cost)
                answer = _get_fallback_answer(label_lower, personal_info)
                
                # Only call AI for truly custom questions
                if not answer and ai_client and ai_answer_fn:
                    try:
                        question_type = "textarea" if inp.tag_name == "textarea" else "text"
                        answer = ai_answer_fn(
                            ai_client, label_text, options=None,
                            question_type=question_type,
                            job_description=job_description,
                            about_company=None,
                            user_information_all=personal_info.get("user_information_all", "")
                        )
                        if isinstance(answer, dict):
                            answer = ""  # AI returned an error dict
                    except Exception as e:
                        print_lg(f"   AI failed for question '{label_text}':", e)
                
                if answer:
                    inp.clear()
                    inp.send_keys(str(answer))
                    print_lg(f"   Answered: '{label_text}' -> '{str(answer)[:80]}...'")
                    
            except (ElementNotInteractableException, NoSuchElementException):
                continue
                
    except Exception as e:
        print_lg("Error answering custom questions:", e)


def _handle_dropdowns(form: WebElement, personal_info: dict, 
                      ai_client, ai_answer_fn, job_description: str):
    '''Handles dropdown/select questions on the form.'''
    try:
        selects = form.find_elements(By.TAG_NAME, "select")
        for select_elem in selects:
            try:
                if not select_elem.is_displayed():
                    continue
                
                select = Select(select_elem)
                current = select.first_selected_option.text.strip()
                
                # If already answered (not a placeholder), skip
                if current and current.lower() not in ["select", "select...", "-- select --", 
                                                        "please select", "choose...", ""]:
                    continue
                
                label_text = _get_field_label(form, select_elem)
                if not label_text:
                    continue
                
                label_lower = label_text.lower()
                options = [o.text for o in select.options if o.text.strip()]
                
                # Common dropdown answers — use configured responses
                answer = ""
                sponsor_answer = personal_info.get("require_sponsorship", "No")
                auth_answer = personal_info.get("work_authorized", "Yes") 
                gender_answer = personal_info.get("demo_gender", "Decline to self-identify")
                race_answer = personal_info.get("demo_race", "Decline to self-identify")
                veteran_answer = personal_info.get("demo_veteran", "I am not a protected veteran")
                disability_answer = personal_info.get("demo_disability", "I don't wish to answer")
                hear_answer = personal_info.get("how_did_you_hear", "LinkedIn")
                relocate_answer = personal_info.get("willing_to_relocate", "Yes")
                
                if "sponsor" in label_lower or "visa" in label_lower:
                    answer = _find_best_option(options, [sponsor_answer, "no", "not require"])
                elif "authorized" in label_lower or "eligible" in label_lower or "legally" in label_lower:
                    answer = _find_best_option(options, [auth_answer, "yes", "authorized"])
                elif "gender" in label_lower:
                    answer = _find_best_option(options, [gender_answer, "decline", "prefer not"])
                elif "race" in label_lower or "ethnicity" in label_lower:
                    answer = _find_best_option(options, [race_answer, "decline", "prefer not"])
                elif "veteran" in label_lower:
                    answer = _find_best_option(options, [veteran_answer, "not a veteran", "decline"])
                elif "disability" in label_lower:
                    answer = _find_best_option(options, [disability_answer, "decline", "don't wish"])
                elif "hear" in label_lower and ("about" in label_lower or "this" in label_lower or "us" in label_lower):
                    answer = _find_best_option(options, [hear_answer, "linkedin", "job board", "online", "other"])
                elif "relocat" in label_lower or "willing to move" in label_lower:
                    answer = _find_best_option(options, [relocate_answer, "yes"])
                elif "remote" in label_lower or "work model" in label_lower or "on-site" in label_lower or "hybrid" in label_lower:
                    answer = _find_best_option(options, ["yes", "open to", "flexible"])
                elif "clearance" in label_lower or "security" in label_lower:
                    answer = _find_best_option(options, ["no", "not applicable"])
                elif "start" in label_lower and ("when" in label_lower or "date" in label_lower or "available" in label_lower):
                    answer = _find_best_option(options, ["immediately", "2 weeks", "asap"])
                elif "education" in label_lower or "degree" in label_lower:
                    answer = _find_best_option(options, ["master", "graduate"])
                
                # Try AI for unknown dropdowns
                if not answer and ai_client and ai_answer_fn:
                    try:
                        ai_response = ai_answer_fn(
                            ai_client, label_text, options=options,
                            question_type="single_select",
                            job_description=job_description,
                            user_information_all=personal_info.get("user_information_all", "")
                        )
                        if isinstance(ai_response, str):
                            answer = _find_best_option(options, [ai_response])
                    except:
                        pass
                
                if answer:
                    try:
                        select.select_by_visible_text(answer)
                        print_lg(f"   Selected: '{label_text}' → '{answer}'")
                    except:
                        pass
                        
            except (ElementNotInteractableException, NoSuchElementException):
                continue
                
    except Exception as e:
        print_lg("Error handling dropdowns:", e)


def _handle_checkboxes(form: WebElement):
    '''Handles checkbox fields (usually terms acceptance, EEOC consent).'''
    try:
        checkboxes = form.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
        for cb in checkboxes:
            try:
                if cb.is_displayed() and not cb.is_selected():
                    label = _get_field_label(form, cb)
                    label_lower = (label or "").lower()
                    # Auto-check consent/agreement checkboxes
                    if any(word in label_lower for word in ["agree", "consent", "acknowledge", 
                                                            "confirm", "terms", "privacy", "data"]):
                        cb.click()
                        print_lg(f"   Checked: '{label}'")
            except (ElementNotInteractableException, ElementClickInterceptedException):
                continue
    except Exception as e:
        print_lg("Error handling checkboxes:", e)


def _click_submit(driver, wait) -> bool:
    '''Clicks the submit button on the application form.'''
    selectors = [
        "//button[contains(text(), 'Submit')]",
        "//input[@type='submit']",
        "//button[@type='submit']",
        "//button[contains(text(), 'Apply')]",
        "//button[contains(@id, 'submit')]",
    ]
    for selector in selectors:
        try:
            btn = driver.find_element(By.XPATH, selector)
            if btn and btn.is_displayed():
                btn.click()
                time.sleep(3)
                print_lg("   Clicked Submit!")
                return True
        except (NoSuchElementException, ElementNotInteractableException):
            continue
    return False


def _get_field_label(container: WebElement, field: WebElement) -> str:
    '''Gets the label text for a form field.'''
    try:
        # Try via 'id' + 'for' attribute
        field_id = field.get_attribute("id")
        if field_id:
            try:
                label = container.find_element(By.CSS_SELECTOR, f"label[for='{field_id}']")
                if label and label.text.strip():
                    return label.text.strip()
            except NoSuchElementException:
                pass
        
        # Try via aria-label
        aria = field.get_attribute("aria-label")
        if aria:
            return aria
        
        # Try via placeholder
        placeholder = field.get_attribute("placeholder")
        if placeholder:
            return placeholder
        
        # Try via parent element's label
        try:
            parent = field.find_element(By.XPATH, "./ancestor::div[contains(@class, 'field')]")
            label = parent.find_element(By.TAG_NAME, "label")
            if label and label.text.strip():
                return label.text.strip()
        except:
            pass
            
    except:
        pass
    return ""


def _find_best_option(options: list[str], keywords: list[str]) -> str:
    '''Finds the best matching option from a list based on keywords.'''
    for keyword in keywords:
        for option in options:
            if keyword.lower() in option.lower():
                return option
    return ""


def _get_fallback_answer(label_lower: str, personal_info: dict) -> str:
    '''Returns fallback answers for common questions when AI is not available.'''
    if "salary" in label_lower or "compensation" in label_lower or "pay" in label_lower:
        return str(personal_info.get("desired_salary", "80000"))
    elif "experience" in label_lower or "years" in label_lower:
        return personal_info.get("years_of_experience", "1")
    elif "notice" in label_lower:
        return "0"
    elif "start" in label_lower and ("date" in label_lower or "when" in label_lower or "available" in label_lower):
        return personal_info.get("earliest_start_date", "Immediately")
    elif "hear" in label_lower and ("about" in label_lower or "us" in label_lower or "this" in label_lower):
        return personal_info.get("how_did_you_hear", "LinkedIn")
    elif "sponsor" in label_lower or "visa" in label_lower:
        return personal_info.get("require_sponsorship", "No")
    elif "authorized" in label_lower or "eligible" in label_lower or "legally" in label_lower:
        return personal_info.get("work_authorized", "Yes")
    elif "relocat" in label_lower:
        return personal_info.get("willing_to_relocate", "Yes")
    elif "clearance" in label_lower:
        return "No"
    elif "github" in label_lower:
        return personal_info.get("github", "")
    elif "address" in label_lower:
        return personal_info.get("city", "")
    return ""
