"""
job_scraper.py
Scrapes job listings from LinkedIn, Indeed, and Dice using jobspy.
Returns a list of normalized job dicts for the n8n pipeline.

Install: pip install python-jobspy
"""

import json
import re
import sys
from datetime import datetime, timedelta

try:
    from jobspy import scrape_jobs
    import pandas as pd
    JOBSPY_AVAILABLE = True
except ImportError:
    JOBSPY_AVAILABLE = False


# ─────────────────────────────────────────
# CONFIG — edit these to tune the search
# ─────────────────────────────────────────
SEARCH_TERMS = [
    "AI Quality Engineer",
    "AI Testing Engineer",
    "QA Automation AI",
    "LLM Evaluation Engineer",
    "SDET AI",
    "ML Quality Engineer",
    "Generative AI QA",
    "AI Test Automation",
]

LOCATION = "United States"
RESULTS_PER_TERM = 20   # jobs per search term per board
HOURS_OLD = 24           # only fetch jobs posted within this many hours
IS_REMOTE = True         # prefer remote listings

# ── EXCLUDE FILTER ──
EXCLUDE_KEYWORDS = [
    "hardware", "manufacturing", "mechanical", "factory",
    "clearance required", "ts/sci", "entry level", "junior qa",
    "pen tester only", "penetration tester"
]

# ── INCLUDE FILTER (at least one must match) ──
INCLUDE_KEYWORDS = [
    "qa", "quality", "test", "automation", "ai", "ml", "llm",
    "generative", "sdet", "quality engineer", "test engineer"
]


def normalize_job(row) -> dict:
    """Convert a jobspy DataFrame row to a clean dict."""
    desc = str(row.get("description", "") or "")
    return {
        "id": str(row.get("id", "")),
        "title": str(row.get("title", "") or ""),
        "company": str(row.get("company", "") or ""),
        "location": str(row.get("location", "") or ""),
        "job_url": str(row.get("job_url", "") or ""),
        "source": str(row.get("site", "") or ""),
        "date_posted": str(row.get("date_posted", datetime.now().date()) or ""),
        "description": desc[:5000],
        "is_remote": bool(row.get("is_remote", False)),
        "salary_min": str(row.get("min_amount", "") or ""),
        "salary_max": str(row.get("max_amount", "") or ""),
        "fetched_at": datetime.utcnow().isoformat()
    }


def passes_filter(job: dict) -> bool:
    """Return True if the job should proceed to scoring."""
    combined = (job["title"] + " " + job["description"]).lower()

    # Must contain at least one include keyword
    if not any(kw in combined for kw in INCLUDE_KEYWORDS):
        return False

    # Must NOT contain exclude keywords
    if any(kw in combined for kw in EXCLUDE_KEYWORDS):
        return False

    return True


def scrape_all_jobs() -> list[dict]:
    """Run all search terms across all boards and return deduplicated jobs."""
    if not JOBSPY_AVAILABLE:
        print("ERROR: python-jobspy not installed. Run: pip install python-jobspy")
        return []

    all_jobs = []
    seen_urls = set()

    for term in SEARCH_TERMS:
        print(f"  Searching: '{term}'...")
        try:
            df = scrape_jobs(
                site_name=["linkedin", "indeed", "zip_recruiter"],
                search_term=term,
                location=LOCATION,
                results_wanted=RESULTS_PER_TERM,
                hours_old=HOURS_OLD,
                is_remote=IS_REMOTE,
                linkedin_fetch_description=True,
                country_indeed="USA"
            )

            if df is None or df.empty:
                continue

            for _, row in df.iterrows():
                job = normalize_job(row)
                url = job["job_url"]
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                if passes_filter(job):
                    all_jobs.append(job)

        except Exception as e:
            print(f"  Warning: scrape failed for '{term}': {e}")
            continue

    print(f"\nTotal jobs after dedup + filter: {len(all_jobs)}")
    return all_jobs


# ─────────────────────────────────────────
# n8n Code Node entry point
# n8n passes items as $input.all() — this
# function returns the job list as n8n items
# ─────────────────────────────────────────
def run_for_n8n(seen_job_ids: list[str] = None) -> list[dict]:
    """
    Called from n8n Code node.
    Returns list of {json: job_dict} for n8n item format.
    """
    seen = set(seen_job_ids or [])
    jobs = scrape_all_jobs()
    new_jobs = [j for j in jobs if j["id"] not in seen]
    print(f"New jobs (not yet seen): {len(new_jobs)}")
    return [{"json": job} for job in new_jobs]


if __name__ == "__main__":
    jobs = scrape_all_jobs()
    print(json.dumps(jobs[:3], indent=2))
    print(f"\nFound {len(jobs)} total jobs.")
