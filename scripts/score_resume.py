"""
resume_scorer.py
Called by the n8n Code node (Python mode) or run standalone.
Sends a job description + Gary's resume to Claude and returns structured JSON.
"""

import json
import urllib.request
import urllib.error

RESUME_TEXT = """
GARY ROBINSON, III
GenAI Certified QA Engineering Leader | Active Clearance | Vienna, VA
grobinson3@gmail.com | (703) 261-5577 | linkedin.com/in/garyrobinsoniii

SUMMARY
Strategic QA Engineering Leader with 15+ years of experience advancing quality, automation, and
security across web, mobile, and enterprise platforms. GenAI certified with hands-on AI applications in
test design, data analysis, and defect triage. Skilled in integrating AI into QA workflows and driving
modern practices in performance, accessibility, and DevSecOps. Proven success leading QA strategy for
critical federal and commercial systems. Seeking to lead AI-driven quality initiatives.

KEY SKILLS
UI/API Test Automation | Performance Testing | 508 Accessibility Testing | Penetration Testing |
DevOps & CI/CD | Generative AI | Prompt Engineering | Data Science/Analytics |
Retrieval Augmented Generation (RAG) | Large Language Models (LLMs) |
Agile Development | JavaScript | Python | HTML | SQL | Shell Scripting

TOOLS & FRAMEWORKS
Katalon | Playwright | Robot Framework | Selenium | Appium | CodeceptJS | WebdriverIO | JMeter |
Postman | GitHub Actions | Jenkins | JIRA | Docker | AWS | GCP | Splunk | Wireshark

EXPERIENCE
QA Engineering Team Lead – Steampunk / FEMA NFIP (Jul 2023–Present)
- Leads team of 4 QA engineers; launched flood insurance quote app in 7 months
- Built 200+ API tests with Postman; performance testing with JMeter
- Jupyter/Colab notebook for data-driven test coverage (+30%)
- Katalon, Axe DevTools for functional, regression, automation, accessibility testing

QA Lead – Sentral (Apr 2022–Mar 2023)
- Playwright + Postman automation; ChecklyHQ CI monitoring; JIRA administration

QA Lead – Clearcover (Aug 2021–Apr 2022)
- Playwright, Jest, Postman, CodeceptJS; data-driven automated acceptance tests

QA Architect / Scrum Master – Flyreel AI (Jan 2021–Aug 2021)
- GitHub Actions CI/CD pipeline; TestProject mobile automation (90% Android coverage)

QA Lead / Software Engineer / Security Advocate – Rally Health / UHC (Feb 2015–Jan 2021)
- Robot Framework (Python), WebdriverIO (JS), Jenkins CI; OWASP ZAP threat modeling

QA Engineer II – Amazon Appstore (Mar 2014–Feb 2015)
Senior QA Engineer – Taxi Magic/Curb (Aug 2013–Mar 2014)
Principal SW QA Engineer – RSA Security / EMC (Apr 2013–Aug 2013)
SQA Engineer – Reality Mobile (Dec 2011–Apr 2013) | Penetration testing, mobile automation
SQA Engineer – Symantec MSS (Nov 2010–Dec 2011)
Software Engineer / Test Analyst – Accenture (Apr 2007–Nov 2010)

EDUCATION
George Mason University – B.S. Information Technology, Concentration in Information Security (2012)

CERTIFICATIONS
GenAI Essentials Certified – ExamPro (Apr 2025)
The Data Scientist's Toolbox – Johns Hopkins (Oct 2016)
Certified Application Tester – MIT / Accenture (Nov 2009)
"""

SCORING_PROMPT = """You are a senior technical recruiter evaluating a candidate for a job opening.
Compare the job description below against the candidate resume and return ONLY a valid JSON object — no markdown, no explanation.

Job Title: {job_title}
Company: {company}

Job Description:
{job_description}

Candidate Resume:
{resume_text}

Return this exact JSON structure:
{{
  "match_score": <integer 0-100>,
  "matched_keywords": [<list of matching skills/keywords found in both>],
  "missing_keywords": [<list of important JD keywords NOT in resume>],
  "strengths": [<2-4 specific strengths relevant to THIS role>],
  "gaps": [<2-3 specific gaps or risks for THIS role>],
  "recommended_action": "<auto_apply|manual_review|skip>",
  "score_label": "<Excellent Match|Strong Match|Good Match|Partial Match|Weak Match>",
  "reasoning": "<2-3 sentence plain-English summary of fit>"
}}

Scoring guide:
- 80-100: auto_apply (Excellent/Strong Match)
- 60-79:  auto_apply (Good Match)  
- 40-59:  manual_review (Partial Match)
- 0-39:   skip (Weak Match)"""


def score_job(job_title: str, company: str, job_description: str, api_key: str) -> dict:
    """Call Claude API to score a job against Gary's resume."""
    
    prompt = SCORING_PROMPT.format(
        job_title=job_title,
        company=company,
        job_description=job_description[:4000],  # truncate to avoid token overflow
        resume_text=RESUME_TEXT
    )

    payload = json.dumps({
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 1000,
        "messages": [{"role": "user", "content": prompt}]
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw = data["content"][0]["text"].strip()
            # Strip markdown fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            return json.loads(raw.strip())
    except urllib.error.HTTPError as e:
        return {"error": str(e), "match_score": 0, "recommended_action": "skip"}
    except (json.JSONDecodeError, KeyError) as e:
        return {"error": f"Parse error: {e}", "match_score": 0, "recommended_action": "skip"}


if __name__ == "__main__":
    import os
    import sys
    
    # Test with a sample job
    sample_job = {
        "title": "AI Quality Engineer",
        "company": "Waymo",
        "description": """We are looking for an AI Quality Engineer to join our team.
        You will design and implement test strategies for ML models and AI systems.
        Requirements: 5+ years QA experience, experience with LLM evaluation,
        Python programming, CI/CD pipelines, API testing, Playwright or Selenium.
        Nice to have: experience with generative AI, prompt engineering, RAG systems."""
    }
    
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        print("Set ANTHROPIC_API_KEY environment variable to test")
        sys.exit(1)
    
    result = score_job(sample_job["title"], sample_job["company"], sample_job["description"], api_key)
    print(json.dumps(result, indent=2))
