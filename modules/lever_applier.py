'''
Lever Application Form Filler
Automates filling and submitting job applications on Lever (jobs.lever.co).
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


def apply_lever(driver, wait, actions, job_url: str, personal_info: dict,
                ai_client=None, ai_answer_fn=None, job_description: str = "",
                pause_before_submit: bool = True) -> tuple[bool, str]:
    '''
    Fills and submits a Lever job application form.
    
    Returns:
        (success: bool, message: str)
    '''
    try:
        print_lg(f"Opening Lever job page: {job_url}")
        driver.get(job_url)
        time.sleep(3)

        # Extract job description
        if not job_description:
            job_description = _extract_job_description(driver)

        # Click Apply button
        _click_apply_button(driver)
        time.sleep(2)

        # Find form
        form = _find_application_form(driver)
        if not form:
            return False, "Could not find Lever application form"

        # Fill standard fields
        _fill_field_by_label(form, "name", f"{personal_info.get('first_name', '')} {personal_info.get('last_name', '')}".strip())
        _fill_field_by_label(form, "full name", f"{personal_info.get('first_name', '')} {personal_info.get('last_name', '')}".strip())
        _fill_field_by_label(form, "email", personal_info.get("email", ""))
        _fill_field_by_label(form, "phone", personal_info.get("phone", ""))
        _fill_field_by_label(form, "current company", personal_info.get("recent_employer", ""))
        _fill_field_by_label(form, "linkedin", personal_info.get("linkedin", ""))
        _fill_field_by_label(form, "website", personal_info.get("website", ""))
        _fill_field_by_label(form, "github", personal_info.get("github", ""))
        _fill_field_by_label(form, "twitter", "")
        _fill_field_by_label(form, "location", personal_info.get("city", ""))

        # Upload resume
        resume_path = personal_info.get("resume_path", "")
        if resume_path and os.path.exists(resume_path):
            _upload_resume(form, resume_path)

        # Custom questions
        _answer_custom_questions(form, personal_info, ai_client, ai_answer_fn, job_description)
        _handle_dropdowns(form, personal_info, ai_client, ai_answer_fn, job_description)
        _handle_checkboxes(form)

        # Pause for review
        if pause_before_submit:
            from pyautogui import confirm
            decision = confirm(
                "Please review the Lever application form.\n\n"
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
            return False, "Failed to click submit"

    except Exception as e:
        print_lg(f"Error applying to Lever job: {e}")
        critical_error_log("Lever application error", e)
        return False, str(e)


def _extract_job_description(driver) -> str:
    try:
        selectors = ["div.section-wrapper", "div.posting-page", "div[class*='description']"]
        for sel in selectors:
            try:
                elem = driver.find_element(By.CSS_SELECTOR, sel)
                if elem and elem.text.strip():
                    return elem.text.strip()[:3000]
            except NoSuchElementException:
                continue
    except:
        pass
    return ""


def _click_apply_button(driver):
    selectors = [
        "//a[contains(@class, 'postings-btn')]",
        "//a[contains(text(), 'Apply')]",
        "//button[contains(text(), 'Apply')]",
    ]
    for sel in selectors:
        try:
            btn = driver.find_element(By.XPATH, sel)
            if btn and btn.is_displayed():
                btn.click()
                print_lg("   Clicked Apply button")
                return True
        except (NoSuchElementException, ElementNotInteractableException):
            continue
    return False


def _find_application_form(driver) -> WebElement | None:
    selectors = ["form.application-form", "div.application-form", "form"]
    for sel in selectors:
        try:
            forms = driver.find_elements(By.CSS_SELECTOR, sel)
            for form in forms:
                inputs = form.find_elements(By.CSS_SELECTOR, "input, textarea, select")
                if len(inputs) >= 3:
                    return form
        except NoSuchElementException:
            continue
    return None


def _fill_field_by_label(form: WebElement, keyword: str, value: str) -> bool:
    if not value:
        return False
    try:
        labels = form.find_elements(By.TAG_NAME, "label")
        for label in labels:
            if keyword.lower() in label.text.lower().strip():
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
                try:
                    parent = label.find_element(By.XPATH, "./..")
                    inp = parent.find_element(By.CSS_SELECTOR, "input, textarea")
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

        # Try by placeholder/name
        for sel in [f"input[name*='{keyword}']", f"input[placeholder*='{keyword}' i]",
                    f"input[id*='{keyword}']"]:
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
        print_lg(f"Error filling Lever field '{keyword}':", e)
    return False


def _upload_resume(form: WebElement, file_path: str) -> bool:
    try:
        abs_path = os.path.abspath(file_path)
        file_inputs = form.find_elements(By.CSS_SELECTOR, "input[type='file']")
        if file_inputs:
            file_inputs[0].send_keys(abs_path)
            print_lg(f"   Uploaded resume: {os.path.basename(file_path)}")
            time.sleep(2)
            return True
    except Exception as e:
        print_lg("Error uploading resume to Lever:", e)
    return False


def _answer_custom_questions(form, personal_info, ai_client, ai_answer_fn, job_description):
    try:
        all_inputs = form.find_elements(By.CSS_SELECTOR, "input[type='text'], textarea")
        for inp in all_inputs:
            try:
                if not inp.is_displayed():
                    continue
                current = inp.get_attribute("value") or inp.text
                if current.strip():
                    continue
                label_text = _get_field_label(form, inp)
                if not label_text:
                    continue
                label_lower = label_text.lower()
                known = ["name", "email", "phone", "linkedin", "github", "website",
                        "company", "resume", "location"]
                if any(k in label_lower for k in known):
                    continue
                answer = ""
                if ai_client and ai_answer_fn:
                    try:
                        q_type = "textarea" if inp.tag_name == "textarea" else "text"
                        answer = ai_answer_fn(
                            ai_client, label_text, options=None, question_type=q_type,
                            job_description=job_description,
                            user_information_all=personal_info.get("user_information_all", "")
                        )
                        if isinstance(answer, dict):
                            answer = ""
                    except:
                        pass
                if not answer:
                    if "salary" in label_lower or "compensation" in label_lower:
                        answer = str(personal_info.get("desired_salary", "80000"))
                    elif "experience" in label_lower or "years" in label_lower:
                        answer = personal_info.get("years_of_experience", "1")
                if answer:
                    inp.clear()
                    inp.send_keys(str(answer))
                    print_lg(f"   Answered: '{label_text}' → '{str(answer)[:80]}...'")
            except (ElementNotInteractableException, NoSuchElementException):
                continue
    except Exception as e:
        print_lg("Error answering Lever questions:", e)


def _handle_dropdowns(form, personal_info, ai_client, ai_answer_fn, job_description):
    try:
        selects = form.find_elements(By.TAG_NAME, "select")
        for sel_elem in selects:
            try:
                if not sel_elem.is_displayed():
                    continue
                select = Select(sel_elem)
                current = select.first_selected_option.text.strip().lower()
                if current not in ["select", "select...", "-- select --", "please select", "choose...", ""]:
                    continue
                label = _get_field_label(form, sel_elem)
                if not label:
                    continue
                options = [o.text for o in select.options if o.text.strip()]
                label_lower = label.lower()
                answer = ""
                if "sponsor" in label_lower or "visa" in label_lower:
                    answer = _find_option(options, ["no", "not require"])
                elif "authorized" in label_lower:
                    answer = _find_option(options, ["yes"])
                elif "gender" in label_lower or "race" in label_lower or "veteran" in label_lower or "disability" in label_lower:
                    answer = _find_option(options, ["decline", "prefer not"])
                if not answer and ai_client and ai_answer_fn:
                    try:
                        resp = ai_answer_fn(ai_client, label, options=options,
                                           question_type="single_select",
                                           job_description=job_description,
                                           user_information_all=personal_info.get("user_information_all", ""))
                        if isinstance(resp, str):
                            answer = _find_option(options, [resp])
                    except:
                        pass
                if answer:
                    select.select_by_visible_text(answer)
                    print_lg(f"   Selected: '{label}' → '{answer}'")
            except (ElementNotInteractableException, NoSuchElementException):
                continue
    except Exception as e:
        print_lg("Error handling Lever dropdowns:", e)


def _handle_checkboxes(form):
    try:
        for cb in form.find_elements(By.CSS_SELECTOR, "input[type='checkbox']"):
            try:
                if cb.is_displayed() and not cb.is_selected():
                    label = _get_field_label(form, cb)
                    if any(w in (label or "").lower() for w in ["agree", "consent", "acknowledge", "terms"]):
                        cb.click()
                        print_lg(f"   Checked: '{label}'")
            except:
                continue
    except:
        pass


def _click_submit(driver, wait) -> bool:
    for sel in ["//button[contains(text(), 'Submit')]", "//a[contains(text(), 'Submit')]",
                "//input[@type='submit']", "//button[@type='submit']"]:
        try:
            btn = driver.find_element(By.XPATH, sel)
            if btn and btn.is_displayed():
                btn.click()
                time.sleep(3)
                print_lg("   Clicked Submit!")
                return True
        except (NoSuchElementException, ElementNotInteractableException):
            continue
    return False


def _get_field_label(container, field):
    try:
        fid = field.get_attribute("id")
        if fid:
            try:
                lbl = container.find_element(By.CSS_SELECTOR, f"label[for='{fid}']")
                if lbl.text.strip():
                    return lbl.text.strip()
            except NoSuchElementException:
                pass
        for attr in ["aria-label", "placeholder"]:
            val = field.get_attribute(attr)
            if val:
                return val
        try:
            parent = field.find_element(By.XPATH, "./ancestor::div[position()<=3]")
            for lbl in parent.find_elements(By.TAG_NAME, "label"):
                if lbl.text.strip():
                    return lbl.text.strip()
        except:
            pass
    except:
        pass
    return ""


def _find_option(options, keywords):
    for kw in keywords:
        for opt in options:
            if kw.lower() in opt.lower():
                return opt
    return ""
