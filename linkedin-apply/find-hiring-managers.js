require('dotenv').config();
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const SESSION_FILE = './data/session.json';
  const OUTPUT_DIR = './data/hiring-posts';
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  const today = new Date().toISOString().slice(0, 10);
  const outputFile = path.join(OUTPUT_DIR, `hiring-posts-${today}.csv`);

  const browser = await chromium.launch({ headless: false, slowMo: 30, args: ['--disable-blink-features=AutomationControlled'] });
  const contextOptions = {
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    viewport: { width: 1280, height: 800 },
  };
  if (fs.existsSync(SESSION_FILE)) {
    const raw = JSON.parse(fs.readFileSync(SESSION_FILE, 'utf8'));
    if (raw.cookies) contextOptions.storageState = SESSION_FILE;
  }
  const context = await browser.newContext(contextOptions);
  await context.addInitScript(() => { Object.defineProperty(navigator, 'webdriver', { get: () => undefined }); });
  const page = await context.newPage();

  // Verify session
  await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 30000 });
  if (!page.url().includes('/feed')) {
    console.error('❌ Not logged in');
    await browser.close();
    process.exit(1);
  }

  const queries = [
    'hiring SDET QA automation engineer India',
    'we are hiring QA automation Bangalore',
    'hiring automation test engineer India',
    'looking for SDET quality engineer India',
    'join my team QA SDET automation India',
    'open position QA automation engineer Bangalore',
    'hiring quality assurance engineer India',
    'recruiting SDET automation tester India',
  ];

  let fullText = '';

  console.log(`\n🔍 Searching LinkedIn posts from past week...\n`);

  for (const query of queries) {
    const url = 'https://www.linkedin.com/search/results/content/?keywords=' +
      encodeURIComponent(query) + '&datePosted=past-week&origin=FACETED_SEARCH&sortBy=date';
    console.error(`  🔎 "${query}"`);
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await new Promise(r => setTimeout(r, 3000));
    // Scroll to load more posts
    for (let i = 0; i < 6; i++) {
      await page.evaluate(() => window.scrollBy(0, 1200));
      await new Promise(r => setTimeout(r, 1200));
    }
    const text = await page.evaluate(() => document.body.innerText);
    fullText += '\n\nQUERY:' + query + '\n' + text;
    await new Promise(r => setTimeout(r, 2000));
  }

  await browser.close();

  const blocks = fullText.split(/Feed post\n/);
  const results = [];
  const seen = new Set();

  for (const block of blocks) {
    const lines = block.split('\n').map(l => l.trim()).filter(Boolean);
    if (lines.length < 4) continue;

    const name = lines[0].replace(/\s*[•·].*/, '').trim();
    if (!name || name.length < 2 || name.startsWith('0 ') || name === 'Posts') continue;
    if (seen.has(name)) continue;

    let headline = '';
    for (let i = 1; i < Math.min(6, lines.length); i++) {
      if (!lines[i].match(/^[•·]?\s*(1st|2nd|3rd|\d+th)/) &&
          !lines[i].match(/^\d+(m|h|d|w)/) &&
          lines[i].length > 5) {
        headline = lines[i];
        break;
      }
    }

    let daysAgo = 999;
    let timeText = '';
    for (const line of lines.slice(0, 10)) {
      const m = line.match(/^(\d+)(m|h|d|w)\s*[•·]/);
      if (m) {
        const n = parseInt(m[1]), u = m[2];
        daysAgo = u === 'm' || u === 'h' ? 0 : u === 'd' ? n : n * 7;
        timeText = line.replace(/\s*[•·].*/, '').trim();
        break;
      }
    }

    if (daysAgo > 7) continue;

    const content = lines.join(' ').toLowerCase();

    // Must be a hiring post about QA/automation
    if (!/hir|opening|join.*team|we.*need|looking for|opportunit|recruiting|vacancy/i.test(content)) continue;
    if (!/playwright|selenium|automation|sdet|qa engineer|test engineer|quality engineer|quality assurance/i.test(content)) continue;

    seen.add(name);
    const snippet = lines.slice(0, 25).join(' ').slice(0, 500);
    results.push({ name, headline, timeText, daysAgo, snippet });
  }

  results.sort((a, b) => a.daysAgo - b.daysAgo);

  if (!results.length) {
    console.log('\n⚠️  No hiring posts found from the past week.');
    return;
  }

  // Save CSV
  const header = 'Name,Title,Posted,Post Snippet\n';
  const csvLines = results.map(r =>
    [r.name, r.headline, r.timeText, r.snippet]
      .map(v => `"${String(v || '').replace(/"/g, '""')}"`)
      .join(',')
  );
  fs.writeFileSync(outputFile, header + csvLines.join('\n'));

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
  console.log(`  Hiring Posts Found — ${today}`);
  console.log(`━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
  results.forEach((r, i) => {
    console.log(`\n  ${i + 1}. ${r.name}`);
    console.log(`     Title:   ${r.headline || 'N/A'}`);
    console.log(`     Posted:  ${r.timeText}`);
    console.log(`     Post:    ${r.snippet.slice(0, 200)}...`);
  });
  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
  console.log(`  Total: ${results.length} people  |  Saved → ${outputFile}`);
  console.log(`━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n`);
})().catch(e => {
  console.error('ERROR:', e.message);
  process.exit(1);
});
