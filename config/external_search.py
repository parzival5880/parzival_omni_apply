'''
External Job Search Configuration
For Greenhouse, Ashby, and Lever job applications via Google Search discovery.
'''

# Search terms — Add 'Entry level' or 'Junior' to the Google search terms
search_terms = ["Entry level AI Engineer", "Junior Solutions Architect", "Entry level Machine Learning Engineer", "Junior Software Developer", "Entry level Python Developer"]

# Which ATS platforms to search
platforms = ["greenhouse.io", "ashbyhq.com", "lever.co"]

# Time filter for Google search: "d" = past day (24 hours), "w" = past week, "m" = past month
time_filter = "d"

# Include "remote" keyword in the search?
include_remote = True

# Maximum Google result pages to scrape per (search_term, platform) combo
max_google_pages = 3

# Delay between Google searches (seconds) to avoid CAPTCHAs
search_delay = 12

# Delay between job applications (seconds) to be respectful
apply_delay = 5

# Should the bot pause before submitting each application for your review?
pause_before_submit = True

# Maximum applications per run
max_applications = 50

# File paths for tracking
applied_file = "all excels/external_applied_history.csv"
failed_file = "all excels/external_failed_history.csv"
discovered_jobs_file = "all excels/discovered_jobs.csv"   # Persists discovered jobs so they survive crashes

# Search location filter (added to Google query)
search_location = "United States"

# Your GitHub URL (common on Ashby/Lever forms)
github_url = ""   # e.g. "https://github.com/yourusername"

# =====================================================
# DEMOGRAPHIC & COMMON FORM ANSWERS
# These are the most frequently asked questions across
# Greenhouse, Ashby, and Lever forms.
# =====================================================

# Work authorization
work_authorized = "Yes"              # "Yes" or "No" — Are you legally authorized to work in the US?
require_sponsorship = "No"           # "Yes" or "No" — Will you now or in the future require visa sponsorship?

# Equal Opportunity / Demographic (most forms let you decline)
demo_gender = "Decline to self-identify"             # "Male", "Female", "Non-binary", "Decline to self-identify"
demo_race = "Decline to self-identify"               # "Asian", "White", "Black or African American", "Hispanic or Latino", "Decline to self-identify", etc.
demo_veteran = "I am not a protected veteran"        # "I am a veteran", "I am not a protected veteran", "I don't wish to answer"
demo_disability = "I don't wish to answer"           # "Yes, I have a disability", "No, I don't have a disability", "I don't wish to answer"

# How did you hear about this job?
how_did_you_hear = "LinkedIn"        # "LinkedIn", "Google", "Job Board", "Company Website", "Referral", "Other"

# Are you willing to relocate?
willing_to_relocate = "Yes"          # "Yes", "No"

# Earliest start date
earliest_start_date = "Immediately"  # "Immediately", "2 weeks", "1 month", "2025-02-01", etc.
