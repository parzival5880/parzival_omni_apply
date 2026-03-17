'''
Resume & Cover Letter Generator
Uses Gemini AI to create tailored resumes and cover letters for each job application.
Generated files are saved to all resumes/generated/ and referenced in the CSV.
'''

import os
import time
from datetime import datetime

from modules.helpers import print_lg, critical_error_log, make_directories
import markdown
from weasyprint import HTML, CSS

GENERATED_DIR = "all resumes/generated"


def generate_custom_resume(ai_client, ai_completion_fn, job_title: str, company: str,
                           job_description: str, base_resume: str, 
                           platform: str = "") -> tuple[str, str]:
    '''
    Generates a tailored resume using Gemini AI.
    
    Args:
        ai_client: Gemini model object
        ai_completion_fn: gemini_completion function
        job_title: Title of the job
        company: Company name
        job_description: Full job description text
        base_resume: User's base resume text (user_information_all)
        platform: ATS platform name
    
    Returns:
        (resume_text: str, saved_path: str)
    '''
    if not ai_client or not ai_completion_fn:
        return "", ""
    
    try:
        prompt = f"""You are an expert resume writer. Tailor the following resume for the specific job posting below.

INSTRUCTIONS:
- Keep ALL factual information accurate — do NOT fabricate experience, skills, or achievements
- Reorder bullet points to prioritize the most relevant experience for this role
- Adjust the Summary/Objective to directly address what this role needs
- Mirror the exact terminology from the JD. If they say "retrieval-augmented generation," use that phrase, not "RAG pipeline" alone. If they say "production ML systems," use that, not "ML models." This is for ATS keyword matching AND for the human reader's pattern recognition.
- Emphasize matching skills and technologies mentioned in the job description
Use numbers from my real experience. Don't invent metrics, but frame existing work quantitatively (e.g., "multi-provider LLM orchestration across 3 providers" is truthful).
- Keep the same format and structure as the original resume
- Use strong action verbs and quantified achievements where they already exist
- Do NOT add fake companies, or certifications
- Keep it concise — 1 page equivalent (no more than the original length)
- Output ONLY the resume text, no commentary or explanation

BASE RESUME:
{base_resume}

JOB TITLE: {job_title}
COMPANY: {company}

JOB DESCRIPTION:
{job_description[:3000]}

Generate the tailored resume now:"""

        resume_text = ai_completion_fn(ai_client, prompt)
        
        if isinstance(resume_text, dict):
            print_lg(f"   AI returned error for resume generation: {resume_text}")
            return "", ""
        
        # Save to file
        safe_company = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in company).strip()[:30]
        safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in job_title).strip()[:30]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename = f"resume_{safe_company}_{safe_title}_{timestamp}.pdf"
        filepath = os.path.join(GENERATED_DIR, filename)
        
        make_directories([filepath])
        
        # Add basic CSS for reasonable margins and font
        css = CSS(string='''
            @page { margin: 1in; }
            body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.5; }
            h1, h2, h3 { color: #333; margin-top: 1em; margin-bottom: 0.5em; }
            h1 { font-size: 16pt; border-bottom: 1px solid #ccc; padding-bottom: 5px; }
            h2 { font-size: 14pt; }
            h3 { font-size: 12pt; }
            ul { margin-top: 0; padding-left: 20px; }
            li { margin-bottom: 5px; }
        ''')
        
        # Convert markdown to HTML
        html_content = markdown.markdown(resume_text)
        header = f"<!-- Platform: {platform} -->\n"
        full_html = f"<html><head><meta charset='utf-8'></head><body>{header}{html_content}</body></html>"
        
        # Generate PDF
        HTML(string=full_html).write_pdf(filepath, stylesheets=[css])
        
        print_lg(f"   Generated custom resume: {filename}")
        return resume_text, filepath
        
    except Exception as e:
        print_lg(f"   Error generating custom resume: {e}")
        critical_error_log("Resume generation error", e)
        return "", ""


def generate_custom_cover_letter(ai_client, ai_completion_fn, job_title: str, company: str,
                                  job_description: str, base_resume: str, base_cover_letter: str,
                                  personal_info: dict, platform: str = "") -> tuple[str, str]:
    '''
    Generates a tailored cover letter using Gemini AI.
    
    Returns:
        (cover_letter_text: str, saved_path: str)
    '''
    if not ai_client or not ai_completion_fn:
        return "", ""
    
    try:
        name = f"{personal_info.get('first_name', '')} {personal_info.get('last_name', '')}".strip()
        city = personal_info.get('city', '')
        email = personal_info.get('email', '')
        phone = personal_info.get('phone', '')
        linkedin = personal_info.get('linkedin', '')
        
        prompt = f"""You are an expert cover letter writer. Write a tailored cover letter for this specific job.

INSTRUCTIONS:
- Write in first person, conversational but professional tone
- Reference specific aspects of the company and role from the job description
- Connect the candidate's actual experience to what the role needs
- Keep it to 3-4 concise paragraphs (250-350 words)
- Do NOT fabricate any experience or skills — only use what's in the resume
- Show genuine enthusiasm for the specific role and company
- End with a clear call to action
- Do NOT include headers like "Dear Hiring Manager" or date — just the body text
- Make it sound human and authentic, not generic or AI-generated

CANDIDATE INFO:
Name: {name}
Location: {city}
Email: {email}
Phone: {phone}
LinkedIn: {linkedin}

CANDIDATE RESUME:
{base_resume[:2000]}

REFERENCE COVER LETTER STYLE (match this tone):
{base_cover_letter[:1000] if base_cover_letter else 'No reference provided — use a professional, conversational tone.'}

JOB TITLE: {job_title}
COMPANY: {company}

JOB DESCRIPTION:
{job_description[:3000]}

Generate the tailored cover letter now:"""

        cover_text = ai_completion_fn(ai_client, prompt)
        
        if isinstance(cover_text, dict):
            print_lg(f"   AI returned error for cover letter generation: {cover_text}")
            return "", ""
        
        # Save to file
        safe_company = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in company).strip()[:30]
        safe_title = "".join(c if c.isalnum() or c in (' ', '-', '_') else '' for c in job_title).strip()[:30]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename = f"cover_{safe_company}_{safe_title}_{timestamp}.pdf"
        filepath = os.path.join(GENERATED_DIR, filename)
        
        make_directories([filepath])
        
        css = CSS(string='''
            @page { margin: 1in; }
            body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.5; }
            p { margin-bottom: 1em; }
        ''')
        
        # Convert markdown to HTML
        html_content = markdown.markdown(cover_text)
        header = f"<!-- Platform: {platform} -->\n"
        full_html = f"<html><head><meta charset='utf-8'></head><body>{header}{html_content}</body></html>"
        
        # Generate PDF
        HTML(string=full_html).write_pdf(filepath, stylesheets=[css])
        
        print_lg(f"   Generated custom cover letter: {filename}")
        return cover_text, filepath
        
    except Exception as e:
        print_lg(f"   Error generating custom cover letter: {e}")
        critical_error_log("Cover letter generation error", e)
        return "", ""


def check_job_qualification(ai_client, ai_completion_fn, job_title: str, company: str,
                            job_description: str, base_resume: str,
                            years_experience: str = "1") -> tuple[bool, str, int]:
    '''
    Uses Gemini AI to check if the candidate is qualified for the job.
    Filters out jobs that require significantly more experience or are clearly not a match.
    
    Returns:
        (is_qualified: bool, reason: str, confidence: int 1-10)
    '''
    if not ai_client or not ai_completion_fn:
        # If no AI, apply to everything (let the human review)
        return True, "AI not available — defaulting to apply", 5
    
    try:
        prompt = f"""You are a job application advisor. Analyze whether this candidate should apply to this job.

CANDIDATE RESUME:
{base_resume[:2000]}

CANDIDATE'S YEARS OF EXPERIENCE: {years_experience}

JOB TITLE: {job_title}
COMPANY: {company}

JOB DESCRIPTION:
{job_description[:3000]}

EVALUATION CRITERIA:
1. Does the candidate meet at least 50% of the required skills/technologies?
2. CRITICAL RULE: If the job description explicitly requires MORE THAN 3 years of experience (e.g., "4+ years", "5 years", "Senior"), the candidate is NOT qualified. Skip it.
3. Is the required experience level reasonable? (e.g., if job says "7+ years" and candidate has 1 year, NOT qualified)
4. Does the role match the candidate's career direction (AI/ML, backend, full-stack)?
5. Are there hard disqualifiers? (e.g., specific clearance, specific degree, 5+ years in a niche area)

RESPOND IN EXACTLY THIS FORMAT (no other text):
QUALIFIED: YES or NO
CONFIDENCE: 1-10
REASON: One sentence explanation

Examples:
QUALIFIED: YES
CONFIDENCE: 7
REASON: Role requires Python and AWS experience which candidate has, and 1-3 years experience matches.

QUALIFIED: NO
CONFIDENCE: 9
REASON: Role requires 7+ years of experience and Staff-level leadership which candidate does not have."""

        response = ai_completion_fn(ai_client, prompt)
        
        if isinstance(response, dict):
            return True, "AI error — defaulting to apply", 5
        
        # Parse response
        response_text = str(response).strip()
        lines = response_text.split("\n")
        
        is_qualified = True
        reason = "Could not parse AI response"
        confidence = 5
        
        for line in lines:
            line = line.strip()
            if line.upper().startswith("QUALIFIED:"):
                val = line.split(":", 1)[1].strip().upper()
                is_qualified = "YES" in val
            elif line.upper().startswith("CONFIDENCE:"):
                try:
                    confidence = int(line.split(":", 1)[1].strip())
                except ValueError:
                    confidence = 5
            elif line.upper().startswith("REASON:"):
                reason = line.split(":", 1)[1].strip()
        
        return is_qualified, reason, confidence
        
    except Exception as e:
        print_lg(f"   Error checking job qualification: {e}")
        return True, f"Qualification check failed: {e}", 5
