'''
Ashby Application Form Filler
Automates filling and submitting job applications on Ashby (jobs.ashbyhq.com).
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

from modules.helpers import print_lg, critical_error_log


def apply_ashby(driver, wait, actions, job_url: str, personal_info: dict,
                ai_client=None, ai_answer_fn=None, job_description: str = "",
                pause_before_submit: bool = True) -> tuple[bool, str]:
    '''
    Fills and submits an Ashby job application form.
    
    Args:
        driver: Selenium WebDriver
        wait: WebDriverWait instance
        actions: ActionChains instance
        job_url: URL of the Ashby job posting
        personal_info: Dict with personal info fields
        ai_client: Gemini AI client (optional)
        ai_answer_fn: Function to call for AI answers (optional)
        job_description: Job description text for AI context
        pause_before_submit: Whether to pause for manual review
    
    Returns:
        (success: bool, message: str)
    '''
    try:
        print_lg(f"Opening Ashby job page: {job_url}")
        driver.get(job_url)
        time.sleep(3)

        # Extract job description for AI context
        if not job_description:
            job_description = _extract_job_description(driver)

        # Ashby often has tabs - click Application tab
        _click_application_tab(driver)
        time.sleep(2)

        # Find the application form
        form = _find_application_form(driver)
        if not form:
            return False, "Could not find Ashby application form"

        # Fill standard fields
        # Ashby sometimes uses a single "Name" field, sometimes First/Last  
        _fill_name_fields(form, personal_info)
        _fill_field_by_label(form, "email", personal_info.get("email", ""))
        _fill_field_by_label(form, "phone", personal_info.get("phone", ""))

        # LinkedIn and GitHub
        _fill_field_by_label(form, "linkedin", personal_info.get("linkedin", ""))
        _fill_field_by_label(form, "github", personal_info.get("github", ""))
        _fill_field_by_label(form, "website", personal_info.get("website", ""))
        _fill_field_by_label(form, "portfolio", personal_info.get("website", ""))

        # Upload resume
        resume_path = personal_info.get("resume_path", "")
        if resume_path and os.path.exists(resume_path):
            _upload_resume(form, resume_path)

        # Handle location
        _fill_field_by_label(form, "location", personal_info.get("city", ""))
        _fill_field_by_label(form, "city", personal_info.get("city", ""))

        # Answer custom questions using AI
        _answer_custom_questions(form, personal_info, ai_client, ai_answer_fn, job_description)

        # Handle dropdowns
        _handle_dropdowns(form, personal_info, ai_client, ai_answer_fn, job_description)

        # Handle checkboxes
        _handle_checkboxes(form)

        # Pause for review
        if pause_before_submit:
            from pyautogui import confirm
            decision = confirm(
                "Please review the Ashby application form.\n\n"
                "Verify all fields are filled correctly.\n"
                "DO NOT click Submit yourself.\n\n"
                "Click 'Submit Application' when ready, or 'Skip' to skip this job.",
                "Review Application",
                ["Submit Application", "Skip"]
            )
            if decision == "Skip":
                return False, "Skipped by user"

        # Submit
        success = _click_submit(driver, wait)
        if success:
            return True, "Successfully submitted"
        else:
            return False, "Failed to click submit button"

    except Exception as e:
        print_lg(f"Error applying to Ashby job: {e}")
        critical_error_log("Ashby application error", e)
        return False, str(e)


def _extract_job_description(driver) -> str:
    '''Extracts job description from Ashby page.'''
    try:
        selectors = [
            "div[class*='description']",
            "div[class*='job-description']",
            "div[class*='posting-']",
            "section[class*='description']",
        ]
        for selector in selectors:
            try:
                elem = driver.find_element(By.CSS_SELECTOR, selector)
                if elem and elem.text.strip():
                    return elem.text.strip()[:3000]
            except NoSuchElementException:
                continue
    except:
        pass
    return ""


def _click_application_tab(driver):
    '''Clicks the Application tab on Ashby pages (they often use Overview/Application tabs).'''
    try:
        tab_selectors = [
            "//button[contains(text(), 'Application')]",
            "//a[contains(text(), 'Application')]",
            "//div[contains(text(), 'Application')]",
            "//button[contains(text(), 'Apply')]",
            "//a[contains(text(), 'Apply')]",
        ]
        for selector in tab_selectors:
            try:
                tab = driver.find_element(By.XPATH, selector)
                if tab and tab.is_displayed():
                    tab.click()
                    print_lg("   Clicked Application tab")
                    return True
            except (NoSuchElementException, ElementNotInteractableException):
                continue
    except:
        pass
    return False


def _find_application_form(driver) -> WebElement | None:
    '''Finds the application form element on Ashby page.'''
    selectors = [
        "form[class*='application']",
        "form[class*='ashby']",
        "div[class*='application-form']",
        "form",
    ]
    for selector in selectors:
        try:
            forms = driver.find_elements(By.CSS_SELECTOR, selector)
            for form in forms:
                # Make sure the form has input fields (not just a search form)
                inputs = form.find_elements(By.CSS_SELECTOR, "input, textarea, select")
                if len(inputs) >= 3:
                    return form
        except NoSuchElementException:
            continue
    return None


def _fill_name_fields(form: WebElement, personal_info: dict):
    '''Fills name fields — handles both single "Name" and separate First/Last fields.'''
    first = personal_info.get("first_name", "")
    last = personal_info.get("last_name", "")
    full = f"{first} {last}".strip()

    # Try separate first/last fields
    filled_first = _fill_field_by_label(form, "first name", first)
    filled_last = _fill_field_by_label(form, "last name", last)

    if not filled_first and not filled_last:
        # Try single name field
        _fill_field_by_label(form, "name", full)
        _fill_field_by_label(form, "full name", full)


def _fill_field_by_label(form: WebElement, keyword: str, value: str) -> bool:
    '''Fills a form field by matching its label text against a keyword.'''
    if not value:
        return False
    try:
        labels = form.find_elements(By.TAG_NAME, "label")
        for label in labels:
            label_text = label.text.lower().strip()
            if keyword.lower() in label_text:
                # Try to find input via 'for' attribute
                for_attr = label.get_attribute("for")
                if for_attr:
                    try:
                        field = form.find_element(By.ID, for_attr)
                        if field and field.is_displayed():
                            field.clear()
                            field.send_keys(value)
                            if keyword.lower() in ["location", "city"]:
                                time.sleep(1)
                                field.send_keys(Keys.DOWN)
                                time.sleep(0.5)
                                field.send_keys(Keys.RETURN)
                            return True
                    except NoSuchElementException:
                        pass

                # Try to find input as a sibling or child
                try:
                    parent = label.find_element(By.XPATH, "./..")
                    inputs = parent.find_elements(By.CSS_SELECTOR, "input[type='text'], input[type='email'], "
                                                                     "input[type='tel'], input[type='url'], textarea")
                    for inp in inputs:
                        if inp.is_displayed():
                            inp.clear()
                            inp.send_keys(value)
                            if keyword.lower() in ["location", "city"]:
                                time.sleep(1)
                                inp.send_keys(Keys.DOWN)
                                time.sleep(0.5)
                                inp.send_keys(Keys.RETURN)
                            return True
                except (NoSuchElementException, ElementNotInteractableException):
                    pass

        # Also try by placeholder or name attribute
        input_selectors = [
            f"input[placeholder*='{keyword}' i]",
            f"input[name*='{keyword}']",
            f"input[id*='{keyword}']",
            f"textarea[placeholder*='{keyword}' i]",
        ]
        for sel in input_selectors:
            try:
                field = form.find_element(By.CSS_SELECTOR, sel)
                if field and field.is_displayed():
                    field.clear()
                    field.send_keys(value)
                    if keyword.lower() in ["location", "city"]:
                        time.sleep(1)
                        field.send_keys(Keys.DOWN)
                        time.sleep(0.5)
                        field.send_keys(Keys.RETURN)
                    return True
            except (NoSuchElementException, ElementNotInteractableException):
                continue

    except Exception as e:
        print_lg(f"Error filling field '{keyword}':", e)
    return False


def _upload_resume(form: WebElement, file_path: str) -> bool:
    '''Uploads resume file.'''
    try:
        abs_path = os.path.abspath(file_path)
        file_inputs = form.find_elements(By.CSS_SELECTOR, "input[type='file']")

        for fi in file_inputs:
            # Check if this is the resume upload by looking at context
            try:
                parent = fi.find_element(By.XPATH, "./ancestor::div[position()<=3]")
                parent_text = parent.text.lower()
                if "resume" in parent_text or "cv" in parent_text:
                    fi.send_keys(abs_path)
                    print_lg(f"   Uploaded resume: {os.path.basename(file_path)}")
                    time.sleep(2)
                    return True
            except:
                pass

        # Fallback: upload to first file input
        if file_inputs:
            file_inputs[0].send_keys(abs_path)
            print_lg(f"   Uploaded file (fallback): {os.path.basename(file_path)}")
            time.sleep(2)
            return True

    except Exception as e:
        print_lg("Error uploading resume:", e)
    return False


def _answer_custom_questions(form: WebElement, personal_info: dict,
                             ai_client, ai_answer_fn, job_description: str):
    '''Answers custom text/textarea questions using AI or fallbacks.'''
    try:
        all_inputs = form.find_elements(By.CSS_SELECTOR, "input[type='text'], textarea")

        for inp in all_inputs:
            try:
                if not inp.is_displayed():
                    continue

                current_value = inp.get_attribute("value") or inp.text
                if current_value.strip():
                    continue

                label_text = _get_field_label(form, inp)
                if not label_text:
                    continue

                label_lower = label_text.lower()

                # Skip known standard fields
                known = ["first", "last", "name", "email", "phone", "linkedin",
                        "github", "website", "portfolio", "resume", "location", "city"]
                if any(k in label_lower for k in known):
                    continue

                # Try AI
                answer = ""
                if ai_client and ai_answer_fn:
                    try:
                        q_type = "textarea" if inp.tag_name == "textarea" else "text"
                        answer = ai_answer_fn(
                            ai_client, label_text, options=None,
                            question_type=q_type,
                            job_description=job_description,
                            user_information_all=personal_info.get("user_information_all", "")
                        )
                        if isinstance(answer, dict):
                            answer = ""
                    except Exception as e:
                        print_lg(f"   AI failed for '{label_text}':", e)

                # Fallbacks
                if not answer:
                    answer = _get_fallback_answer(label_lower, personal_info)

                if answer:
                    inp.clear()
                    inp.send_keys(str(answer))
                    print_lg(f"   Answered: '{label_text}' → '{str(answer)[:80]}...'")

            except (ElementNotInteractableException, NoSuchElementException):
                continue

    except Exception as e:
        print_lg("Error answering custom questions:", e)


def _handle_dropdowns(form: WebElement, personal_info: dict,
                      ai_client, ai_answer_fn, job_description: str):
    '''Handles dropdown/select fields.'''
    try:
        selects = form.find_elements(By.TAG_NAME, "select")
        for select_elem in selects:
            try:
                if not select_elem.is_displayed():
                    continue

                select = Select(select_elem)
                current = select.first_selected_option.text.strip()

                if current and current.lower() not in ["select", "select...", "-- select --",
                                                        "please select", "choose...", ""]:
                    continue

                label_text = _get_field_label(form, select_elem)
                if not label_text:
                    continue

                label_lower = label_text.lower()
                options = [o.text for o in select.options if o.text.strip()]

                answer = ""
                sponsor_answer = personal_info.get("require_sponsorship", "No")
                auth_answer = personal_info.get("work_authorized", "Yes")
                gender_answer = personal_info.get("demo_gender", "Decline to self-identify")
                race_answer = personal_info.get("demo_race", "Decline to self-identify")
                veteran_answer = personal_info.get("demo_veteran", "I am not a protected veteran")
                disability_answer = personal_info.get("demo_disability", "I don't wish to answer")
                hear_answer = personal_info.get("how_did_you_hear", "LinkedIn")

                if "sponsor" in label_lower or "visa" in label_lower:
                    answer = _find_best_option(options, [sponsor_answer, "no", "not require"])
                elif "authorized" in label_lower or "eligible" in label_lower:
                    answer = _find_best_option(options, [auth_answer, "yes", "authorized"])
                elif "gender" in label_lower:
                    answer = _find_best_option(options, [gender_answer, "decline", "prefer not"])
                elif "race" in label_lower or "ethnicity" in label_lower:
                    answer = _find_best_option(options, [race_answer, "decline", "prefer not"])
                elif "veteran" in label_lower:
                    answer = _find_best_option(options, [veteran_answer, "decline", "prefer not", "no"])
                elif "disability" in label_lower:
                    answer = _find_best_option(options, [disability_answer, "decline", "prefer not"])
                elif "hear" in label_lower:
                    answer = _find_best_option(options, [hear_answer, "linkedin", "job board", "other"])
                elif "relocat" in label_lower:
                    answer = _find_best_option(options, [personal_info.get("willing_to_relocate", "Yes"), "yes"])
                elif "education" in label_lower or "degree" in label_lower:
                    answer = _find_best_option(options, ["master", "graduate"])
                elif "clearance" in label_lower:
                    answer = _find_best_option(options, ["no", "not applicable"])

                if not answer and ai_client and ai_answer_fn:
                    try:
                        ai_resp = ai_answer_fn(
                            ai_client, label_text, options=options,
                            question_type="single_select",
                            job_description=job_description,
                            user_information_all=personal_info.get("user_information_all", "")
                        )
                        if isinstance(ai_resp, str):
                            answer = _find_best_option(options, [ai_resp])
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
    '''Auto-checks consent/agreement checkboxes.'''
    try:
        checkboxes = form.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
        for cb in checkboxes:
            try:
                if cb.is_displayed() and not cb.is_selected():
                    label = _get_field_label(form, cb)
                    label_lower = (label or "").lower()
                    if any(w in label_lower for w in ["agree", "consent", "acknowledge",
                                                      "confirm", "terms", "privacy"]):
                        cb.click()
                        print_lg(f"   Checked: '{label}'")
            except (ElementNotInteractableException, ElementClickInterceptedException):
                continue
    except Exception as e:
        print_lg("Error handling checkboxes:", e)


def _click_submit(driver, wait) -> bool:
    '''Clicks the submit button.'''
    selectors = [
        "//button[contains(text(), 'Submit')]",
        "//button[contains(text(), 'Apply')]",
        "//input[@type='submit']",
        "//button[@type='submit']",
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
    '''Gets label text for a form field.'''
    try:
        field_id = field.get_attribute("id")
        if field_id:
            try:
                label = container.find_element(By.CSS_SELECTOR, f"label[for='{field_id}']")
                if label and label.text.strip():
                    return label.text.strip()
            except NoSuchElementException:
                pass

        aria = field.get_attribute("aria-label")
        if aria:
            return aria

        placeholder = field.get_attribute("placeholder")
        if placeholder:
            return placeholder

        try:
            parent = field.find_element(By.XPATH, "./ancestor::div[position()<=3]")
            labels = parent.find_elements(By.TAG_NAME, "label")
            for label in labels:
                if label.text.strip():
                    return label.text.strip()
        except:
            pass

    except:
        pass
    return ""


def _find_best_option(options: list[str], keywords: list[str]) -> str:
    '''Finds best matching option from keywords.'''
    for keyword in keywords:
        for option in options:
            if keyword.lower() in option.lower():
                return option
    return ""


def _get_fallback_answer(label_lower: str, personal_info: dict) -> str:
    '''Returns fallback answers for common questions.'''
    if "salary" in label_lower or "compensation" in label_lower:
        return str(personal_info.get("desired_salary", "80000"))
    elif "experience" in label_lower or "years" in label_lower:
        return personal_info.get("years_of_experience", "1")
    elif "notice" in label_lower:
        return "0"
    elif "start" in label_lower and ("date" in label_lower or "when" in label_lower):
        return personal_info.get("earliest_start_date", "Immediately")
    elif "hear" in label_lower:
        return personal_info.get("how_did_you_hear", "LinkedIn")
    elif "sponsor" in label_lower or "visa" in label_lower:
        return personal_info.get("require_sponsorship", "No")
    elif "authorized" in label_lower:
        return personal_info.get("work_authorized", "Yes")
    elif "relocat" in label_lower:
        return personal_info.get("willing_to_relocate", "Yes")
    elif "github" in label_lower:
        return personal_info.get("github", "")
    return ""
