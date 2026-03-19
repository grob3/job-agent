# 🤖 Job Application Agent — Setup Guide
**Gary Robinson III | AI Testing & Quality Engineering Roles**

---

## What You're Setting Up

A fully automated n8n workflow that runs every weekday at 9 AM and:
1. Scrapes LinkedIn, Indeed, and ZipRecruiter for AI/QA jobs
2. Scores each job against your resume using Claude (0–100% match)
3. Auto-applies to jobs scoring ≥ 60%, flags 40–59% for your review
4. Logs every result to Google Sheets with match details
5. Emails you a daily HTML digest with stats, tables, and skills gaps

**Estimated setup time: ~45 minutes**

---

## Prerequisites

| Tool | Purpose | Cost |
|------|---------|------|
| [n8n](https://n8n.io) | Workflow orchestration | Free (self-host) or ~$20/mo cloud |
| [Anthropic API](https://console.anthropic.com) | Resume scoring + cover letters | Pay-per-use (~$0.05–0.15/day) |
| Google Sheets | Job tracker | Free |
| Gmail | Daily digest | Free |

---

## Step 1 — Install n8n

### Option A: n8n Cloud (Easiest — Recommended)
1. Go to [n8n.io](https://n8n.io) → Sign up for free trial
2. Create a new workflow

### Option B: Self-hosted with Docker
```bash
docker run -it --rm \
  --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  n8nio/n8n
```
Then open: http://localhost:5678

---

## Step 2 — Install python-jobspy in n8n

The scraper uses `python-jobspy` to fetch jobs from LinkedIn/Indeed/ZipRecruiter.

### If using n8n Cloud:
Go to **Settings → Community Nodes** and search for any pre-built job board nodes, OR use the HTTP Request node approach (see Alternative below).

### If self-hosted:
```bash
# SSH into your n8n container/server
pip install python-jobspy pandas
```

### Alternative (no python-jobspy needed):
Replace the "Scrape Job Listings" Code node with **n8n HTTP Request nodes** hitting these APIs:
- **Adzuna API** (free, 100 calls/day): https://api.adzuna.com/v1/api/jobs/
- **The Muse API** (free): https://www.themuse.com/api/public/jobs
- **JSearch via RapidAPI** (~$10/mo): Covers LinkedIn + Indeed

---

## Step 3 — Set Up Google Sheets

### 3a. Create the Tracker Spreadsheet
1. Go to [Google Sheets](https://sheets.google.com) → Create new sheet
2. Name it: **Job Application Tracker**
3. Create these tabs (right-click tab to add):
   - `Job Applications`
   - `Daily Summary`
   - `Skills Gap Tracker`
   - `Blacklist`

### 3b. Set Up "Job Applications" Tab Headers (Row 1)
Add these exact column headers in Row 1:
```
A: Date Applied
B: Company
C: Job Title
D: Job Board
E: Job URL
F: Match Score
G: Score Label
H: Matched Keywords
I: Missing Keywords
J: Application Status
K: Cover Letter Used
L: Notes / Gaps
M: Agent Action
N: Reasoning
O: Location
P: Salary Range
```

### 3c. Set Up "Daily Summary" Tab Headers
```
A: Date
B: Jobs Discovered
C: Jobs Applied
D: Jobs Pending Review
E: Jobs Skipped
F: Avg Match Score
G: Top Gaps
```

### 3d. Get your Sheet ID
Copy the ID from the URL:
```
https://docs.google.com/spreadsheets/d/THIS_IS_YOUR_SHEET_ID/edit
```

---

## Step 4 — Configure Credentials in n8n

### 4a. Google Sheets + Gmail OAuth2
1. In n8n: **Credentials → New → Google Sheets OAuth2 API**
2. Follow the OAuth consent screen setup
3. Same credential works for both Sheets and Gmail

### 4b. Anthropic API Key
1. Get your key from [console.anthropic.com](https://console.anthropic.com)
2. In n8n: **Settings → Environment Variables**
3. Add:
   ```
   ANTHROPIC_API_KEY = sk-ant-your-key-here
   GOOGLE_SHEET_ID   = your-sheet-id-from-step-3d
   ```

---

## Step 5 — Import the Workflow

1. In n8n, click **Workflows → Import from File**
2. Upload: `job_agent_workflow.json`
3. The workflow opens with all nodes pre-configured

---

## Step 6 — Update Placeholders

Search for `YOUR_GOOGLE_SHEET_ID_HERE` in the workflow (3 Google Sheets nodes) and replace with your actual Sheet ID.

In each Google Sheets node, also update the credential reference to match the one you created in Step 4a.

---

## Step 7 — Test the Workflow

1. Click **Execute Workflow** (manual trigger) to run a test
2. Check each node's output by clicking on it
3. Verify a row appears in your Google Sheet
4. Verify the digest email arrives

**Tip:** The scraper includes a fallback sample job if `python-jobspy` isn't installed, so you can test the full scoring/email pipeline immediately.

---

## Step 8 — Activate the Schedule

1. Toggle the workflow **Active** (top-right switch)
2. The schedule node runs at **9:00 AM Mon–Fri**
3. To change timing: double-click the "Daily Trigger" node → edit cron expression

**Common cron expressions:**
```
0 9 * * 1-5    = 9am weekdays (default)
0 8 * * *      = 8am every day
0 9,17 * * 1-5 = 9am and 5pm weekdays
```

---

## Configuration Tuning

Edit these values in the **"Scrape Job Listings"** Code node:

```python
SEARCH_TERMS = [
    'AI Quality Engineer',          # Add/remove search terms
    'LLM Evaluation Engineer',
    # ...
]
RESULTS_PER_TERM = 15               # Jobs per search per term
HOURS_OLD = 24                      # Only jobs posted within N hours
```

Edit these in the **"Score Resume vs Job (Claude)"** Code node:
- **Auto-apply threshold:** Currently 60+ = auto_apply. Change in the SCORING_PROMPT guide section.
- **Resume text:** Update `RESUME_TEXT` when you update your resume.

---

## Score Thresholds

| Score | Label | Action |
|-------|-------|--------|
| 80–100% | Excellent / Strong Match | ✅ Auto-apply |
| 60–79% | Good Match | ✅ Auto-apply |
| 40–59% | Partial Match | 👀 Flagged for your review |
| 0–39% | Weak Match | ⏭️ Skipped (still logged) |

---

## Daily Email Example

You'll receive an email like:
```
Subject: 🤖 Job Agent Report — March 10, 2026 — 6 Applied, 2 Need Review

[Stats bar: 6 Applied | 2 Review | 14 Skipped | 78% Avg Score | 22 Discovered]

✅ Applications Submitted (6)
  Waymo          | AI Quality Engineer       | 87% Excellent Match | View
  Scale AI       | LLM Evaluation Engineer   | 82% Strong Match    | View
  ...

👀 Needs Your Review (2)
  Cruise         | SDET – Autonomous Systems | 54% Partial Match   | Review & Apply
  ...

🧠 Top Skills Gaps Today
  • MLOps
  • PyTorch
  • model monitoring
  ...

[📊 Open Tracker in Google Sheets]
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Scraper returns 0 jobs | Check if python-jobspy is installed; use API fallback |
| Claude scoring fails | Verify ANTHROPIC_API_KEY env variable is set correctly |
| Sheet not updating | Check Google Sheets credential + Sheet ID |
| No email received | Check Gmail OAuth2 credential + spam folder |
| Too many applications | Raise auto-apply threshold to 75 or 80 in scoring node |
| Duplicate jobs appear | The "Extract Seen URLs" node prevents this; verify it's connected |

---

## Project File Structure

```
job-agent/
├── n8n/
│   └── job_agent_workflow.json     ← Import this into n8n
├── scripts/
│   ├── job_scraper.py              ← Standalone scraper (for testing)
│   ├── score_resume.py             ← Standalone scorer (for testing)
│   └── build_digest.py             ← Standalone digest builder (for testing)
└── SETUP_GUIDE.md                  ← This file
```

---

## Next Enhancements (Phase 2)

- [ ] Add LinkedIn Easy Apply browser automation via Playwright
- [ ] Connect Dice.com scraper (add to SEARCH_TERMS sites list)  
- [ ] Build a simple web dashboard to review flagged jobs
- [ ] Add Slack notification in addition to email
- [ ] Skills Gap Tracker tab auto-populated with cumulative keyword data
- [ ] Auto-update resume keywords based on recurring gap patterns

---

*Built for Gary Robinson III | AI Testing & Quality Engineering Job Search Agent*
