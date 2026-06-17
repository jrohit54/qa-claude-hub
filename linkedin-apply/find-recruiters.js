require('dotenv').config();
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const { searchPeople, generateOutreachMessage, isHiringTitle } = require('./src/recruiter-finder');

const SESSION_FILE = path.join(__dirname, 'data/session.json');
const OUTPUT_DIR = path.join(__dirname, 'data/recruiters');
const SEEN_FILE = path.join(__dirname, 'data/seen-recruiters.json');
const profile = require('./config/profile.json');

// LinkedIn People search queries — targets hiring managers and recruiters for QA/SDET roles
const SEARCH_QUERIES = [
  'SDET engineering manager Bangalore hiring',
  'QA manager Bangalore hiring',
  'automation testing lead Bangalore',
  'technical recruiter QA SDET India',
  'head of quality assurance Bangalore',
  'QA director India hiring',
];

function loadSeen() {
  try { return new Set(JSON.parse(fs.readFileSync(SEEN_FILE, 'utf8'))); }
  catch { return new Set(); }
}

function saveSeen(seen) {
  fs.writeFileSync(SEEN_FILE, JSON.stringify([...seen], null, 2));
}

function writeCSV(rows, filePath) {
  const header = 'Name,Title,Location,LinkedIn URL,Search Query,Outreach Message\n';
  const lines = rows.map(r =>
    [r.name, r.title, r.location, r.url, r.query, r.message]
      .map(v => `"${String(v || '').replace(/"/g, '""')}"`)
      .join(',')
  );
  fs.writeFileSync(filePath, header + lines.join('\n'));
}

async function main() {
  const today = new Date().toISOString().slice(0, 10);
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  const outputFile = path.join(OUTPUT_DIR, `recruiters-${today}.csv`);

  console.log(`\n👥 Phase 2 — Finding hiring managers & recruiters`);
  console.log(`📅 Date: ${today}\n`);

  // Launch browser with session
  const browser = await chromium.launch({ headless: false, slowMo: 50, args: ['--disable-blink-features=AutomationControlled'] });
  const contextOptions = {
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    viewport: { width: 1280, height: 800 },
  };
  if (fs.existsSync(SESSION_FILE)) {
    try {
      const raw = JSON.parse(fs.readFileSync(SESSION_FILE, 'utf8'));
      if (raw.cookies) contextOptions.storageState = SESSION_FILE;
    } catch {}
  }
  const context = await browser.newContext(contextOptions);
  await context.addInitScript(() => {
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
  });
  const page = await context.newPage();

  // Verify session
  await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 20000 });
  if (!page.url().includes('/feed')) {
    console.error('❌ Not logged in — run the apply script first to create a session.');
    await browser.close();
    process.exit(1);
  }

  const seen = loadSeen();
  const results = [];

  console.log(`📡 Searching LinkedIn People (${SEARCH_QUERIES.length} queries)...\n`);

  for (const query of SEARCH_QUERIES) {
    process.stdout.write(`  🔎 "${query}"\n`);

    const people = await searchPeople(page, query, 15);
    const newPeople = people.filter(p =>
      p.url &&
      !seen.has(p.url) &&
      (isHiringTitle(p.title) || people.length < 5) // always include if few results
    );

    if (!newPeople.length) {
      console.log(`     → no new hiring contacts found\n`);
      await new Promise(r => setTimeout(r, 3000 + Math.random() * 2000));
      continue;
    }

    console.log(`     → ${people.length} people found, ${newPeople.length} new hiring contacts`);

    for (const person of newPeople) {
      process.stdout.write(`     ✉️  ${person.name} (${(person.title || 'unknown').slice(0, 40)})... `);
      const message = await generateOutreachMessage(person, query, profile);
      console.log(`done`);

      results.push({ ...person, query, message });
      seen.add(person.url);
    }

    console.log('');
    await new Promise(r => setTimeout(r, 4000 + Math.random() * 3000));
  }

  await browser.close();
  saveSeen(seen);

  if (!results.length) {
    console.log(`⚠️  No new contacts found today. Seen list has ${seen.size} total people.`);
    return;
  }

  writeCSV(results, outputFile);

  console.log(`━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Phase 2 Summary — ${today}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  New contacts:     ${String(results.length).padStart(4)}
  Total seen ever:  ${String(seen.size).padStart(4)}  (no repeats)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  📄 Saved → ${outputFile}

  Next steps:
  1. Open the CSV file
  2. Visit each LinkedIn URL
  3. Send the ready-made connection message
`);
}

main().catch(err => {
  console.error('\n💥 Fatal error:', err.message);
  process.exit(1);
});
