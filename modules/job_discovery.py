'''
Job Discovery Module
Uses Google Search with site: operator to discover job postings on Greenhouse, Ashby, and Lever.
'''

import csv
import os
import re
import time
from urllib.parse import quote_plus, urlparse

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from modules.helpers import print_lg, critical_error_log, make_directories, buffer


def build_google_url(search_term: str, platform: str, time_filter: str = "w", 
                     include_remote: bool = True, location: str = "") -> str:
    '''
    Builds a Google Search URL with site: operator.
    Example: https://www.google.com/search?q="AI Engineer" site:greenhouse.io remote United States&tbs=qdr:w
    '''
    query_parts = [f'"{search_term}"', f'site:{platform}']
    if include_remote:
        query_parts.append("remote")
    if location:
        query_parts.append(location)
    
    query = " ".join(query_parts)
    encoded_query = quote_plus(query)
    
    time_map = {"d": "qdr:d", "w": "qdr:w", "m": "qdr:m"}
    tbs = time_map.get(time_filter, "qdr:w")
    
    return f"https://www.google.com/search?q={encoded_query}&tbs={tbs}"


def extract_job_urls_from_google(driver, wait, platform: str) -> list[dict]:
    '''
    Extracts job URLs from Google Search results page.
    Returns list of dicts: [{"url": ..., "title": ..., "company": ...}, ...]
    '''
    jobs = []
    
    try:
        # Wait for search results to load
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div#search")))
        time.sleep(2)
        
        # Find all search result links
        result_links = driver.find_elements(By.CSS_SELECTOR, "div#search a[href]")
        
        for link in result_links:
            href = link.get_attribute("href")
            if not href:
                continue
            
            # Filter for actual job URLs on the target platform
            if platform == "greenhouse.io" and "greenhouse.io" in href:
                # Valid patterns: job-boards.greenhouse.io/company/jobs/123 or boards.greenhouse.io/company/jobs/123
                if re.search(r'greenhouse\.io/[^/]+/jobs/\d+', href):
                    title = link.text.strip() if link.text else "Unknown"
                    company = extract_company_from_url(href, platform)
                    jobs.append({"url": href, "title": title, "company": company, "platform": "greenhouse"})
            
            elif platform == "ashbyhq.com" and "ashbyhq.com" in href:
                # Valid pattern: jobs.ashbyhq.com/company/job-id
                if re.search(r'ashbyhq\.com/[^/]+/[a-f0-9-]+', href):
                    title = link.text.strip() if link.text else "Unknown"
                    company = extract_company_from_url(href, platform)
                    jobs.append({"url": href, "title": title, "company": company, "platform": "ashby"})
            
            elif platform == "lever.co" and "lever.co" in href:
                # Valid pattern: jobs.lever.co/company/job-id
                if re.search(r'lever\.co/[^/]+/[a-f0-9-]+', href):
                    title = link.text.strip() if link.text else "Unknown"
                    company = extract_company_from_url(href, platform)
                    jobs.append({"url": href, "title": title, "company": company, "platform": "lever"})
    
    except TimeoutException:
        print_lg("Google search results page timed out!")
    except Exception as e:
        print_lg("Error extracting job URLs from Google:", e)
    
    return jobs


def extract_company_from_url(url: str, platform: str) -> str:
    '''
    Extracts company name from ATS URL.
    greenhouse: job-boards.greenhouse.io/COMPANY/jobs/123 -> COMPANY
    ashby: jobs.ashbyhq.com/COMPANY/abc-123 -> COMPANY
    lever: jobs.lever.co/COMPANY/abc-123 -> COMPANY
    '''
    try:
        parsed = urlparse(url)
        path_parts = [p for p in parsed.path.split("/") if p]
        if path_parts:
            return path_parts[0]
    except:
        pass
    return "Unknown"


def go_to_next_google_page(driver, wait) -> bool:
    '''
    Clicks "Next" on Google search results. Returns True if successful, False if no more pages.
    '''
    try:
        next_button = driver.find_element(By.CSS_SELECTOR, "a#pnnext")
        next_button.click()
        time.sleep(3)
        return True
    except NoSuchElementException:
        return False
    except Exception as e:
        print_lg("Error navigating to next Google page:", e)
        return False


def handle_google_captcha(driver):
    '''
    Detects if Google is showing a CAPTCHA and pauses for manual solve.
    '''
    try:
        page_text = driver.page_source.lower()
        if "unusual traffic" in page_text or "captcha" in page_text or "recaptcha" in page_text:
            print_lg("\n⚠️  Google CAPTCHA detected! Please solve it manually in the browser.")
            from pyautogui import alert
            alert("Google is showing a CAPTCHA. Please solve it in the browser, then click OK.", "CAPTCHA Detected", "OK")
            time.sleep(2)
            return True
    except:
        pass
    return False


def get_applied_job_urls(file_path: str) -> set:
    '''
    Loads previously applied job URLs from the CSV file to avoid duplicates.
    '''
    applied = set()
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    applied.add(row.get('Job URL', ''))
    except Exception as e:
        print_lg("Error reading applied jobs history:", e)
    return applied


def dedup_jobs(jobs: list[dict], applied_urls: set) -> list[dict]:
    '''
    Removes duplicate and already-applied jobs.
    '''
    seen = set()
    unique_jobs = []
    for job in jobs:
        # Normalize URL (strip trailing slashes, query params)
        url = job["url"].split("?")[0].rstrip("/")
        if url not in seen and url not in applied_urls:
            seen.add(url)
            job["url"] = url
            unique_jobs.append(job)
    return unique_jobs


def discover_jobs(driver, wait, search_terms: list, platforms: list, time_filter: str = "w",
                  include_remote: bool = True, location: str = "", max_pages: int = 3,
                  search_delay: int = 12, applied_file: str = "") -> list[dict]:
    '''
    Main discovery function. Runs Google searches for each (search_term, platform) combo.
    Returns deduplicated list of job dicts.
    '''
    all_jobs = []
    applied_urls = get_applied_job_urls(applied_file) if applied_file else set()
    
    total_searches = len(search_terms) * len(platforms)
    search_count = 0
    
    for term in search_terms:
        for platform in platforms:
            search_count += 1
            print_lg(f"\n🔍 [{search_count}/{total_searches}] Searching: \"{term}\" on {platform}")
            
            url = build_google_url(term, platform, time_filter, include_remote, location)
            print_lg(f"   URL: {url}")
            
            driver.get(url)
            time.sleep(3)
            
            # Check for CAPTCHA
            if handle_google_captcha(driver):
                # After manual solve, the page should be showing results now
                pass
            
            # Scrape results from multiple pages
            for page in range(max_pages):
                print_lg(f"   Scraping Google page {page + 1}...")
                
                page_jobs = extract_job_urls_from_google(driver, wait, platform)
                all_jobs.extend(page_jobs)
                print_lg(f"   Found {len(page_jobs)} jobs on this page")
                
                if page < max_pages - 1:
                    if not go_to_next_google_page(driver, wait):
                        print_lg(f"   No more Google pages for this search")
                        break
            
            # Delay between searches to avoid Google CAPTCHAs
            if search_count < total_searches:
                print_lg(f"   Waiting {search_delay}s before next search...")
                time.sleep(search_delay)
    
    # Dedup
    unique_jobs = dedup_jobs(all_jobs, applied_urls)
    print_lg(f"\n📊 Discovery complete: {len(all_jobs)} total → {len(unique_jobs)} unique new jobs")
    
    return unique_jobs
