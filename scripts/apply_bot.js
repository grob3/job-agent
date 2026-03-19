#!/usr/bin/env node
/**
 * apply_bot.js — Job Application Bot (Playwright)
 * Called by n8n's Execute Command node to handle form-based applications.
 *
 * Usage:
 *   node apply_bot.js --url="https://..." --mode="linkedin_easy_apply" --job-id="dice-abc123"
 *
 * Modes:
 *   linkedin_easy_apply  — LinkedIn Easy Apply modal flow
 *   indeed_apply         — Indeed Instant Apply flow
 *   direct_url           — Open URL and log for manual follow-up
 */

const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

// ── Parse CLI args ──────────────────────────────────────────
const args = Object.fromEntries(
  process.argv.slice(2).map(arg => {
    const [key, ...val] = arg.replace(/^--/, '').split('=');
    return [key, val.join('=')];
  })
);

const { url, mode = 'direct_url', 'job-id': jobId } = args;

if (!url) {
  console.error('ERROR: --url is required');
  process.exit(1);
}

// ── Candidate profile ───────────────────────────────────────
const CANDIDATE = {
  name:        'Gary Robinson III',
  firstName:   'Gary',
  lastName:    'Robinson III',
  email:       'grobinson3@gmail.com',
  phone:       '7032615577',
  location:    'Vienna, VA',
  linkedin:    'https://www.linkedin.com/in/garyrobinsoniii',
  website:     'https://garyrobinsoniii.com',
  resumePath:  path.resolve(__dirname, '../resume/Gary_Robinson_Resume.pdf'),
  yearsExp:    '15',
  // Common screening question answers
  authorized:  'Yes',  // authorized to work in US
  sponsorship: 'No',   // require sponsorship
  salary:      '150000'
};

// ── Result logger ───────────────────────────────────────────
const LOG_FILE = path.resolve(__dirname, '../logs/applications.jsonl');
function logResult(result) {
  fs.mkdirSync(path.dirname(LOG_FILE), { recursive: true });
  fs.appendFileSync(LOG_FILE, JSON.stringify({ ...result, timestamp: new Date().toISOString() }) + '\n');
}

// ── Safety check: never submit sensitive financial forms ────
function isSensitiveField(labelText = '') {
  const t = labelText.toLowerCase();
  return ['ssn','social security','passport','bank account','routing number','ein','tax id'].some(s => t.includes(s));
}

// ─────────────────────────────────────────────────────────────
// MAIN
// ─────────────────────────────────────────────────────────────
(async () => {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
  });
  const page = await context.newPage();

  let result = { jobId, url, mode, status: 'unknown', error: null };

  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });

    if (mode === 'linkedin_easy_apply') {
      result = await handleLinkedInEasyApply(page, result);
    } else if (mode === 'indeed_apply') {
      result = await handleIndeedApply(page, result);
    } else {
      // direct_url — log URL for manual follow-up, confirm page loaded
      result.status = 'logged_for_manual';
      result.pageTitle = await page.title();
      console.log(`MANUAL APPLY REQUIRED: ${url}`);
    }

  } catch (err) {
    result.status = 'error';
    result.error = err.message;
    console.error(`ERROR [${jobId}]:`, err.message);
  } finally {
    logResult(result);
    await browser.close();
    // Output JSON for n8n to parse
    console.log(JSON.stringify(result));
  }
})();


// ─────────────────────────────────────────────────────────────
// LINKEDIN EASY APPLY HANDLER
// ─────────────────────────────────────────────────────────────
async function handleLinkedInEasyApply(page, result) {
  // Click Easy Apply button
  const easyApplyBtn = page.locator('button:has-text("Easy Apply"), .jobs-apply-button');
  if (!(await easyApplyBtn.isVisible({ timeout: 5000 }).catch(() => false))) {
    result.status = 'no_easy_apply_button';
    return result;
  }
  await easyApplyBtn.click();
  await page.waitForTimeout(1500);

  // Multi-step modal — iterate up to 10 steps
  for (let step = 0; step < 10; step++) {
    // Check for sensitive fields — halt if found
    const labels = await page.locator('label').allTextContents();
    const sensitiveLabel = labels.find(l => isSensitiveField(l));
    if (sensitiveLabel) {
      result.status = 'halted_sensitive_field';
      result.sensitiveField = sensitiveLabel;
      console.warn(`HALT: Sensitive field detected: "${sensitiveLabel}". Manual completion required.`);
      return result;
    }

    // Fill phone if empty
    const phoneInput = page.locator('input[name*="phone"], input[id*="phone"], input[placeholder*="Phone"]').first();
    if (await phoneInput.isVisible({ timeout: 1000 }).catch(() => false)) {
      const val = await phoneInput.inputValue();
      if (!val) await phoneInput.fill(CANDIDATE.phone);
    }

    // Upload resume if file input present and not already uploaded
    const fileInput = page.locator('input[type="file"]').first();
    if (await fileInput.isVisible({ timeout: 1000 }).catch(() => false)) {
      if (fs.existsSync(CANDIDATE.resumePath)) {
        await fileInput.setInputFiles(CANDIDATE.resumePath);
        await page.waitForTimeout(1000);
      }
    }

    // Answer common yes/no screening questions
    await fillScreeningQuestions(page);

    // Next / Submit button
    const nextBtn = page.locator('button:has-text("Next"), button:has-text("Continue"), button:has-text("Review")').first();
    const submitBtn = page.locator('button:has-text("Submit application"), button:has-text("Submit")').first();

    if (await submitBtn.isVisible({ timeout: 1000 }).catch(() => false)) {
      await submitBtn.click();
      await page.waitForTimeout(2000);
      result.status = 'submitted';
      result.submittedAt = new Date().toISOString();
      return result;
    } else if (await nextBtn.isVisible({ timeout: 1000 }).catch(() => false)) {
      await nextBtn.click();
      await page.waitForTimeout(1500);
    } else {
      // No recognized button — break to avoid infinite loop
      result.status = 'stalled_no_button';
      return result;
    }
  }

  result.status = 'max_steps_reached';
  return result;
}


// ─────────────────────────────────────────────────────────────
// INDEED APPLY HANDLER
// ─────────────────────────────────────────────────────────────
async function handleIndeedApply(page, result) {
  const applyBtn = page.locator('button:has-text("Apply now"), a:has-text("Apply now"), button:has-text("Easily apply")').first();
  if (!(await applyBtn.isVisible({ timeout: 5000 }).catch(() => false))) {
    result.status = 'no_apply_button';
    return result;
  }
  await applyBtn.click();
  await page.waitForTimeout(2000);

  for (let step = 0; step < 8; step++) {
    const labels = await page.locator('label').allTextContents();
    const sensitiveLabel = labels.find(l => isSensitiveField(l));
    if (sensitiveLabel) {
      result.status = 'halted_sensitive_field';
      result.sensitiveField = sensitiveLabel;
      return result;
    }

    // Fill name fields
    const firstNameInput = page.locator('input[name*="firstName"], input[id*="firstName"]').first();
    if (await firstNameInput.isVisible({ timeout: 500 }).catch(() => false)) {
      const v = await firstNameInput.inputValue();
      if (!v) await firstNameInput.fill(CANDIDATE.firstName);
    }

    const lastNameInput = page.locator('input[name*="lastName"], input[id*="lastName"]').first();
    if (await lastNameInput.isVisible({ timeout: 500 }).catch(() => false)) {
      const v = await lastNameInput.inputValue();
      if (!v) await lastNameInput.fill(CANDIDATE.lastName);
    }

    const emailInput = page.locator('input[type="email"], input[name*="email"]').first();
    if (await emailInput.isVisible({ timeout: 500 }).catch(() => false)) {
      const v = await emailInput.inputValue();
      if (!v) await emailInput.fill(CANDIDATE.email);
    }

    const phoneInput = page.locator('input[type="tel"], input[name*="phone"]').first();
    if (await phoneInput.isVisible({ timeout: 500 }).catch(() => false)) {
      const v = await phoneInput.inputValue();
      if (!v) await phoneInput.fill(CANDIDATE.phone);
    }

    const fileInput = page.locator('input[type="file"]').first();
    if (await fileInput.isVisible({ timeout: 500 }).catch(() => false)) {
      if (fs.existsSync(CANDIDATE.resumePath)) {
        await fileInput.setInputFiles(CANDIDATE.resumePath);
        await page.waitForTimeout(1000);
      }
    }

    await fillScreeningQuestions(page);

    const continueBtn = page.locator('button:has-text("Continue"), button:has-text("Next")').first();
    const submitBtn = page.locator('button:has-text("Submit"), button:has-text("Submit your application")').first();

    if (await submitBtn.isVisible({ timeout: 1000 }).catch(() => false)) {
      await submitBtn.click();
      await page.waitForTimeout(2000);
      result.status = 'submitted';
      result.submittedAt = new Date().toISOString();
      return result;
    } else if (await continueBtn.isVisible({ timeout: 1000 }).catch(() => false)) {
      await continueBtn.click();
      await page.waitForTimeout(1500);
    } else {
      result.status = 'stalled_no_button';
      return result;
    }
  }

  result.status = 'max_steps_reached';
  return result;
}


// ─────────────────────────────────────────────────────────────
// SCREENING QUESTION AUTO-FILLER
// ─────────────────────────────────────────────────────────────
async function fillScreeningQuestions(page) {
  // Years of experience inputs
  const expInputs = page.locator('input[id*="experience"], input[placeholder*="years"]');
  for (const input of await expInputs.all()) {
    const v = await input.inputValue().catch(() => '');
    if (!v) await input.fill(CANDIDATE.yearsExp).catch(() => {});
  }

  // Work authorization radio/select — look for "Yes" to work authorization
  const authQuestions = page.locator('fieldset:has-text("authorized"), fieldset:has-text("legally"), div:has-text("authorized to work")');
  for (const q of await authQuestions.all()) {
    const yesRadio = q.locator('input[type="radio"]').first();
    if (await yesRadio.isVisible({ timeout: 300 }).catch(() => false)) {
      await yesRadio.check().catch(() => {});
    }
  }

  // Sponsorship — "No" to requiring sponsorship
  const sponsorQuestions = page.locator('fieldset:has-text("sponsorship"), div:has-text("require sponsorship")');
  for (const q of await sponsorQuestions.all()) {
    const radios = await q.locator('input[type="radio"]').all();
    // Select the last radio (typically "No" for sponsorship needed)
    if (radios.length > 1) {
      await radios[radios.length - 1].check().catch(() => {});
    }
  }
}
