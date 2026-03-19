# 🤖 Job Application Agent — Setup Guide

**Stack:** n8n · Claude API · SerpAPI · Playwright · Google Sheets · Gmail  
**Estimated Setup Time:** 60–90 minutes (mostly credential setup)

---

## What This System Does

Every morning at 6AM the agent:
1. Searches LinkedIn, Indeed, and Dice.com for AI Testing / QA roles
2. Filters listings by keyword rules
3. Scores each job against your resume using Claude (0–100% match)
4. Auto-applies to jobs scoring **≥80%** (with a tailored cover letter)
5. Flags jobs scoring **55–79%** for your manual review
6. Logs everything to your Google Sheet
7. Sends you a daily HTML digest email

---

## Step 1 — Install n8n

**Option A — Docker (recommended for always-on)**
```bash
mkdir -p ~/.n8n ~/job-agent

docker run -d \
  --name n8n \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  -v ~/job-agent:/opt/job-agent \
  -e N8N_BASIC_AUTH_ACTIVE=true \
  -e N8N_BASIC_AUTH_USER=admin \
  -e N8N_BASIC_AUTH_PASSWORD=yourpassword \
  --restart unless-stopped \
  n8nio/n8n
```

**Option B — npm (local/dev)**
```bash
npm install -g n8n
n8n start
```

Open n8n at: **http://localhost:5678**

---

## Step 2 — Get Your API Keys

### 2a. Anthropic API Key (Claude — for resume scoring)
1. Go to **https://console.anthropic.com/settings/keys**
2. Click **Create Key**
3. Copy the key (starts with `sk-ant-...`)
4. Save it — you'll add it to n8n credentials

### 2b. SerpAPI Key (for job board searching)
1. Go to **https://serpapi.com** → Sign up (free tier = 100 searches/month)
2. Go to **Dashboard → API Key**
3. Copy your key

> **Tip:** 100 free searches/month may limit daily runs. The $50/month plan gives 5,000 searches. Alternatively, you can use the **Bright Data** or **ScrapingBee** APIs.

### 2c. Google Service Account (for Sheets)
1. Go to **https://console.cloud.google.com**
2. Create a new project (or use existing)
3. Enable **Google Sheets API**: APIs & Services → Enable APIs → search "Sheets"
4. Go to **IAM & Admin → Service Accounts → Create Service Account**
5. Name it `job-agent`, click Create
6. Click the service account → **Keys tab → Add Key → JSON**
7. Download the JSON file → save as `service_account.json` in `/opt/job-agent/`
8. Copy the `client_email` from that JSON (looks like `job-agent@project.iam.gserviceaccount.com`)

### 2d. Create Your Google Sheet
1. Go to **https://sheets.new** — create a new spreadsheet
2. Name it: **Job Application Tracker**
3. Copy the Sheet ID from the URL: `docs.google.com/spreadsheets/d/`**`THIS_PART`**`/edit`
4. Share the sheet with your service account email (from step 2c) with **Editor** access

### 2e. Run the Sheets Setup Script
```bash
cd /opt/job-agent
npm install
GOOGLE_SHEET_ID=your_sheet_id_here \
GOOGLE_SERVICE_ACCOUNT_JSON=./service_account.json \
node scripts/setup_sheets.js
```

This creates all 4 tabs with headers automatically.

---

## Step 3 — Install the Apply Bot

```bash
cd /opt/job-agent
npm install
npm run install-browser   # installs Playwright's Chromium browser
```

Copy your resume PDF:
```bash
mkdir -p /opt/job-agent/resume
cp /path/to/your/resume.pdf /opt/job-agent/resume/Gary_Robinson_Resume.pdf
```

---

## Step 4 — Import the n8n Workflow

1. Open n8n at `http://localhost:5678`
2. Click **+** → **Import from file**
3. Select: `n8n/job_agent_workflow.json`
4. The workflow will appear with all nodes

---

## Step 5 — Configure n8n Credentials

In n8n, go to **Settings → Credentials** and create:

### Anthropic API (HTTP Header Auth)
- **Name:** `Anthropic API`
- **Header Name:** `x-api-key`
- **Header Value:** `sk-ant-your-key-here`

### Google Sheets OAuth2
- **Name:** `Google Sheets — Job Agent`
- Use n8n's built-in Google Sheets credential
- Connect with your Google account (the one that owns the spreadsheet)

### Gmail OAuth2
- **Name:** `Gmail — Job Agent`  
- Use n8n's built-in Gmail credential
- Connect with `grobinson3@gmail.com`

---

## Step 6 — Update Workflow Variables

In the n8n workflow, open the **"Agent Configuration"** node and update:

```javascript
// Update these if needed:
AUTO_APPLY_THRESHOLD: 80,        // raise to 85 to be more selective
MANUAL_REVIEW_THRESHOLD: 55,     // lower to 45 to see more options
MAX_APPLICATIONS_PER_DAY: 10,    // daily safety cap
```

Also update these nodes with your actual values:

| Node | What to Update |
|------|---------------|
| `Fetch Job Results (HTTP)` | Replace `{{SERPAPI_KEY}}` with your real key |
| `Log to Sheet (Applied)` | Replace `{{GOOGLE_SHEET_ID}}` with your sheet ID |
| `Log to Sheet (Review Queue)` | Same sheet ID |
| `Log Daily Summary to Sheet` | Same sheet ID |
| `Send Daily Digest (Gmail)` | Confirm email address |

> **Pro tip:** In n8n, you can set environment variables in Settings → Environment Variables instead of hardcoding them in nodes.

---

## Step 7 — Test the Workflow

1. In n8n, open the workflow
2. Click **"Test Workflow"** (runs once immediately)
3. Watch the execution — green = success, red = error
4. Check your Google Sheet — rows should appear
5. Check your email — digest should arrive

**If the scorer returns no results:** The job boards may have changed their response format. Check the `Parse & Normalize Listings` node output and adjust field mappings.

---

## Step 8 — Enable the Daily Schedule

1. Click the **"Daily Trigger (6AM)"** node
2. Set your preferred time (default: every 24 hours)
3. Toggle the workflow **Active** (top-right switch)

The agent now runs automatically every day. ✅

---

## Google Sheet Structure

### Tab 1: Job Applications
| Column | Description |
|--------|-------------|
| Date Applied | When the agent ran |
| Job ID | Unique identifier for deduplication |
| Company | Employer name |
| Job Title | Role title |
| Job Board | linkedin / indeed / dice |
| Job URL | Link to original listing |
| **Match Score** | 0–100% from Claude |
| Matched Keywords | Skills that align with your resume |
| Missing Keywords | Skills gaps Claude identified |
| Application Status | Applied / Needs Review / Skipped |
| Cover Letter Used | Yes / No |
| Gaps / Notes | Key gaps from scoring |
| Agent Action | auto_apply / manual_review / skip |
| Reasoning | Claude's 2-3 sentence fit summary |

### Tab 2: Daily Summary
Aggregated stats per day — track trends over time.

### Tab 3: Skills Gap Tracker
Manually update this with recurring missing keywords to prioritize upskilling.

### Tab 4: Blacklist
Add company names here to have the agent skip them automatically.

---

## Tuning Your Score Thresholds

Start conservative and loosen as you get comfortable:

| Phase | Auto-Apply | Review |
|-------|-----------|--------|
| Week 1 (cautious) | 85+ | 70+ |
| Week 2–3 (normal) | 80+ | 55+ |
| Week 4+ (aggressive) | 75+ | 45+ |

---

## Important Safety Notes

- The apply bot will **halt and log** any application form that asks for SSN, passport, EIN, or bank details — these always require you to complete manually
- Applications are capped at **10/day** by default — change `MAX_APPLICATIONS_PER_DAY` in the config node
- The agent won't apply to the same job twice (deduplication via Sheet ID check)
- Keep an eye on your **Review Queue** tab daily — these are the 55–79% matches that need your decision

---

## Cost Estimates

| Service | Tier | Monthly Cost |
|---------|------|-------------|
| n8n | Self-hosted | Free |
| Claude API | ~300 scoring calls/month | ~$3–8 |
| SerpAPI | Free tier | $0 (limited) |
| SerpAPI | Hobby plan | $50 |
| Google Sheets | Free | $0 |
| Gmail | Free | $0 |
| **Total** | | **~$3–58/month** |

---

## Troubleshooting

**"No jobs found"** → Check SerpAPI key and quota. Try running the search URL manually in your browser.

**"Google Sheets authentication error"** → Re-authorize the Google Sheets credential in n8n. Make sure the service account has Editor access to the sheet.

**"Claude API error"** → Verify your Anthropic API key and check you have credits at console.anthropic.com.

**"Apply bot fails on LinkedIn"** → LinkedIn frequently updates their DOM. Check `scripts/apply_bot.js` selectors. The `direct_url` mode still logs the job for manual application.

**"Duplicate emails"** → Check the workflow isn't running more than once per day. Verify the schedule node settings.

---

## File Structure

```
/opt/job-agent/
├── n8n/
│   └── job_agent_workflow.json    ← Import this into n8n
├── scripts/
│   ├── apply_bot.js               ← Playwright application bot
│   └── setup_sheets.js            ← One-time Sheets setup
├── resume/
│   └── Gary_Robinson_Resume.pdf   ← Your resume (add manually)
├── logs/
│   └── applications.jsonl         ← Local application log (auto-created)
├── .env.example                   ← Copy to .env, fill in values
└── package.json
```
