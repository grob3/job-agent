"""
build_digest.py
Builds the HTML daily digest email from the day's results.
Called from n8n Code node after all jobs are processed.
"""

from datetime import datetime
import json


def score_color(score: int) -> str:
    if score >= 80:   return "#16a34a"   # green
    if score >= 60:   return "#2563eb"   # blue
    if score >= 40:   return "#d97706"   # amber
    return "#dc2626"                      # red


def score_badge(score: int, label: str) -> str:
    color = score_color(score)
    return (f'<span style="background:{color};color:#fff;padding:2px 10px;'
            f'border-radius:12px;font-size:12px;font-weight:bold;">'
            f'{score}% — {label}</span>')


def build_digest_html(
    applied_jobs: list[dict],
    manual_review_jobs: list[dict],
    skipped_count: int,
    top_gaps: list[str],
    sheet_url: str = "#",
    date_str: str = None
) -> str:
    date_str = date_str or datetime.now().strftime("%B %d, %Y")
    total_discovered = len(applied_jobs) + len(manual_review_jobs) + skipped_count
    avg_score = (
        int(sum(j.get("match_score", 0) for j in applied_jobs) / len(applied_jobs))
        if applied_jobs else 0
    )

    # ── applied rows ──
    applied_rows = ""
    for j in applied_jobs:
        score = j.get("match_score", 0)
        label = j.get("score_label", "")
        badge = score_badge(score, label)
        applied_rows += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #e5e7eb;">
            <strong>{j.get('company','')}</strong>
          </td>
          <td style="padding:10px 12px;border-bottom:1px solid #e5e7eb;">
            {j.get('title','')}
          </td>
          <td style="padding:10px 12px;border-bottom:1px solid #e5e7eb;">{badge}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #e5e7eb;">
            <a href="{j.get('job_url','#')}" style="color:#2563eb;">View Job</a>
          </td>
        </tr>"""

    # ── manual review rows ──
    review_rows = ""
    for j in manual_review_jobs:
        score = j.get("match_score", 0)
        label = j.get("score_label", "Partial Match")
        badge = score_badge(score, label)
        review_rows += f"""
        <tr>
          <td style="padding:10px 12px;border-bottom:1px solid #fde68a;">
            <strong>{j.get('company','')}</strong>
          </td>
          <td style="padding:10px 12px;border-bottom:1px solid #fde68a;">
            {j.get('title','')}
          </td>
          <td style="padding:10px 12px;border-bottom:1px solid #fde68a;">{badge}</td>
          <td style="padding:10px 12px;border-bottom:1px solid #fde68a;">
            <a href="{j.get('job_url','#')}" style="color:#2563eb;">Review & Apply</a>
          </td>
        </tr>"""

    # ── gaps list ──
    gap_items = "".join(
        f'<li style="margin:4px 0;color:#374151;">{g}</li>'
        for g in (top_gaps[:8] if top_gaps else ["No gaps identified today"])
    )

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f3f4f6;font-family:Arial,sans-serif;">
<div style="max-width:700px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.08);">

  <!-- HEADER -->
  <div style="background:#1a56db;padding:28px 32px;">
    <div style="font-size:11px;color:#bfdbfe;letter-spacing:1px;text-transform:uppercase;margin-bottom:6px;">
      Daily Job Agent Report
    </div>
    <div style="font-size:24px;font-weight:bold;color:#fff;">
      {date_str}
    </div>
    <div style="font-size:13px;color:#bfdbfe;margin-top:4px;">
      AI Testing &amp; Quality Engineering Roles
    </div>
  </div>

  <!-- STATS ROW -->
  <div style="display:flex;padding:24px 32px;gap:0;border-bottom:1px solid #e5e7eb;background:#f8faff;">
    <div style="flex:1;text-align:center;">
      <div style="font-size:32px;font-weight:bold;color:#1a56db;">{len(applied_jobs)}</div>
      <div style="font-size:12px;color:#6b7280;margin-top:2px;">Applied</div>
    </div>
    <div style="flex:1;text-align:center;border-left:1px solid #e5e7eb;">
      <div style="font-size:32px;font-weight:bold;color:#d97706;">{len(manual_review_jobs)}</div>
      <div style="font-size:12px;color:#6b7280;margin-top:2px;">Needs Review</div>
    </div>
    <div style="flex:1;text-align:center;border-left:1px solid #e5e7eb;">
      <div style="font-size:32px;font-weight:bold;color:#6b7280;">{skipped_count}</div>
      <div style="font-size:12px;color:#6b7280;margin-top:2px;">Skipped</div>
    </div>
    <div style="flex:1;text-align:center;border-left:1px solid #e5e7eb;">
      <div style="font-size:32px;font-weight:bold;color:#16a34a;">{avg_score}%</div>
      <div style="font-size:12px;color:#6b7280;margin-top:2px;">Avg Match Score</div>
    </div>
    <div style="flex:1;text-align:center;border-left:1px solid #e5e7eb;">
      <div style="font-size:32px;font-weight:bold;color:#374151;">{total_discovered}</div>
      <div style="font-size:12px;color:#6b7280;margin-top:2px;">Discovered</div>
    </div>
  </div>

  <div style="padding:24px 32px;">

    <!-- APPLIED SECTION -->
    <h2 style="font-size:16px;font-weight:bold;color:#111827;margin:0 0 12px 0;padding-bottom:8px;border-bottom:2px solid #1a56db;">
      ✅ Applications Submitted ({len(applied_jobs)})
    </h2>
    {"<p style='color:#6b7280;font-size:14px;'>No applications submitted today.</p>" if not applied_jobs else f'''
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <thead>
        <tr style="background:#f1f5ff;">
          <th style="padding:8px 12px;text-align:left;color:#374151;">Company</th>
          <th style="padding:8px 12px;text-align:left;color:#374151;">Role</th>
          <th style="padding:8px 12px;text-align:left;color:#374151;">Match</th>
          <th style="padding:8px 12px;text-align:left;color:#374151;">Link</th>
        </tr>
      </thead>
      <tbody>{applied_rows}</tbody>
    </table>'''}

    <!-- MANUAL REVIEW SECTION -->
    <h2 style="font-size:16px;font-weight:bold;color:#111827;margin:28px 0 12px 0;padding-bottom:8px;border-bottom:2px solid #d97706;">
      👀 Needs Your Review ({len(manual_review_jobs)})
    </h2>
    {"<p style='color:#6b7280;font-size:14px;'>No jobs flagged for review today.</p>" if not manual_review_jobs else f'''
    <div style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;padding:10px 16px;margin-bottom:12px;font-size:13px;color:#92400e;">
      These jobs scored 40–59%. Review and apply manually if they look like a good fit.
    </div>
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <thead>
        <tr style="background:#fffbeb;">
          <th style="padding:8px 12px;text-align:left;color:#374151;">Company</th>
          <th style="padding:8px 12px;text-align:left;color:#374151;">Role</th>
          <th style="padding:8px 12px;text-align:left;color:#374151;">Match</th>
          <th style="padding:8px 12px;text-align:left;color:#374151;">Link</th>
        </tr>
      </thead>
      <tbody>{review_rows}</tbody>
    </table>'''}

    <!-- SKILLS GAP SECTION -->
    <h2 style="font-size:16px;font-weight:bold;color:#111827;margin:28px 0 12px 0;padding-bottom:8px;border-bottom:2px solid #6b7280;">
      🧠 Top Skills Gaps Today
    </h2>
    <p style="font-size:13px;color:#6b7280;margin:0 0 8px 0;">
      Keywords appearing in jobs that aren't strongly represented in your resume:
    </p>
    <ul style="margin:0;padding-left:20px;">{gap_items}</ul>

    <!-- SHEET LINK -->
    <div style="margin-top:28px;padding:16px;background:#f0f4ff;border-radius:8px;text-align:center;">
      <a href="{sheet_url}"
         style="background:#1a56db;color:#fff;text-decoration:none;padding:10px 24px;border-radius:6px;font-weight:bold;font-size:14px;">
        📊 Open Full Tracker in Google Sheets
      </a>
    </div>

  </div>

  <!-- FOOTER -->
  <div style="padding:16px 32px;background:#f9fafb;border-top:1px solid #e5e7eb;font-size:11px;color:#9ca3af;text-align:center;">
    Automated Job Application Agent · Running daily · Reply to this email to pause
  </div>

</div>
</body>
</html>"""

    return html


# ── standalone test ──
if __name__ == "__main__":
    sample_applied = [
        {"company": "Waymo", "title": "AI Quality Engineer", "match_score": 87,
         "score_label": "Excellent Match", "job_url": "https://example.com/1"},
        {"company": "Scale AI", "title": "LLM Evaluation Engineer", "match_score": 82,
         "score_label": "Strong Match", "job_url": "https://example.com/2"},
    ]
    sample_review = [
        {"company": "Cruise", "title": "SDET – Autonomous Systems", "match_score": 54,
         "score_label": "Partial Match", "job_url": "https://example.com/3"},
    ]
    sample_gaps = ["MLOps", "PyTorch", "model monitoring", "data labeling", "Kubernetes", "dbt"]

    html = build_digest_html(
        applied_jobs=sample_applied,
        manual_review_jobs=sample_review,
        skipped_count=12,
        top_gaps=sample_gaps,
        sheet_url="https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID"
    )

    with open("/tmp/digest_preview.html", "w") as f:
        f.write(html)
    print("Digest HTML written to /tmp/digest_preview.html")
