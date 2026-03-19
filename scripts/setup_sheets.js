#!/usr/bin/env node
/**
 * setup_sheets.js — One-time Google Sheets setup
 * Creates all required tabs and headers in your tracker spreadsheet.
 *
 * Prerequisites:
 *   npm install googleapis
 *   Set GOOGLE_SERVICE_ACCOUNT_JSON env var (path to service account key file)
 *   Set GOOGLE_SHEET_ID env var
 *
 * Run once: node setup_sheets.js
 */

const { google } = require('googleapis');
const fs = require('fs');

const SHEET_ID = process.env.GOOGLE_SHEET_ID;
const SA_KEY_PATH = process.env.GOOGLE_SERVICE_ACCOUNT_JSON || './service_account.json';

if (!SHEET_ID) { console.error('Set GOOGLE_SHEET_ID env var'); process.exit(1); }

const auth = new google.auth.GoogleAuth({
  keyFile: SA_KEY_PATH,
  scopes: ['https://www.googleapis.com/auth/spreadsheets']
});

const TABS = [
  {
    title: 'Job Applications',
    headers: [
      'Date Applied', 'Job ID', 'Company', 'Job Title', 'Job Board',
      'Job URL', 'Match Score', 'Matched Keywords', 'Missing Keywords',
      'Application Status', 'Cover Letter Used', 'Gaps / Notes',
      'Agent Action', 'Reasoning'
    ],
    color: { red: 0.1, green: 0.34, blue: 0.86 }
  },
  {
    title: 'Daily Summary',
    headers: ['Date', 'Jobs Found', 'Applied', 'Review Queue', 'Skipped', 'Avg Match Score', 'Top Skills Gaps'],
    color: { red: 0.09, green: 0.64, blue: 0.32 }
  },
  {
    title: 'Skills Gap Tracker',
    headers: ['Skill / Keyword', 'Times Missing', 'First Seen', 'Last Seen', 'Notes'],
    color: { red: 0.95, green: 0.61, blue: 0.07 }
  },
  {
    title: 'Blacklist',
    headers: ['Company / Domain', 'Reason', 'Date Added'],
    color: { red: 0.83, green: 0.18, blue: 0.18 }
  }
];

async function setup() {
  const sheets = google.sheets({ version: 'v4', auth: await auth.getClient() });

  // Get existing sheets
  const meta = await sheets.spreadsheets.get({ spreadsheetId: SHEET_ID });
  const existing = meta.data.sheets.map(s => s.properties.title);

  const requests = [];

  for (const tab of TABS) {
    if (!existing.includes(tab.title)) {
      // Add new sheet
      requests.push({
        addSheet: {
          properties: {
            title: tab.title,
            tabColor: tab.color
          }
        }
      });
    }
  }

  if (requests.length > 0) {
    await sheets.spreadsheets.batchUpdate({
      spreadsheetId: SHEET_ID,
      requestBody: { requests }
    });
    console.log(`Created ${requests.length} new tab(s)`);
  }

  // Write headers to each tab
  const data = TABS.map(tab => ({
    range: `${tab.title}!A1`,
    values: [tab.headers]
  }));

  await sheets.spreadsheets.values.batchUpdate({
    spreadsheetId: SHEET_ID,
    requestBody: {
      valueInputOption: 'RAW',
      data
    }
  });

  // Bold + freeze header rows
  const meta2 = await sheets.spreadsheets.get({ spreadsheetId: SHEET_ID });
  const formatRequests = [];

  for (const tab of TABS) {
    const sheetObj = meta2.data.sheets.find(s => s.properties.title === tab.title);
    if (!sheetObj) continue;
    const sheetId = sheetObj.properties.sheetId;

    // Bold header row
    formatRequests.push({
      repeatCell: {
        range: { sheetId, startRowIndex: 0, endRowIndex: 1 },
        cell: { userEnteredFormat: { textFormat: { bold: true }, backgroundColor: { red: 0.9, green: 0.93, blue: 1 } } },
        fields: 'userEnteredFormat(textFormat,backgroundColor)'
      }
    });

    // Freeze header row
    formatRequests.push({
      updateSheetProperties: {
        properties: { sheetId, gridProperties: { frozenRowCount: 1 } },
        fields: 'gridProperties.frozenRowCount'
      }
    });
  }

  if (formatRequests.length > 0) {
    await sheets.spreadsheets.batchUpdate({
      spreadsheetId: SHEET_ID,
      requestBody: { requests: formatRequests }
    });
  }

  console.log('✅ Google Sheets setup complete!');
  console.log(`   Spreadsheet: https://docs.google.com/spreadsheets/d/${SHEET_ID}`);
  TABS.forEach(t => console.log(`   ✓ Tab: "${t.title}"`));
}

setup().catch(err => { console.error('Setup failed:', err.message); process.exit(1); });
