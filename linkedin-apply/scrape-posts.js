/**
 * LinkedIn Hiring Post Scraper
 * Finds people actively posting about QA / SDET / automation hiring
 * Exports name, title, company, profile URL, post snippet → data/hiring-contacts.csv
 */

const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const SESSION_FILE = path.join(__dirname, 'data', 'session.json');
const OUT_FILE     = path.join(__dirname, 'data', 'hiring-contacts.csv');

const KEYWORDS = [
  'hiring SDET',
  'hiring QA automation',
  'looking for SDET',
  'QA Lead hiring',
  'Senior QA Engineer hiring',
  'SDET Lead opening',
  'automation tester hiring',
  'QA Engineer opening Bangalore',
];

const SCROLL_ROUNDS = 4; // scroll per keyword search page to load more posts
const DELAY = ms => new Promise(r => setTimeout(r, ms));

// ── helpers ──────────────────────────────────────────────────────────────────

function csvEscape(val = '') {
  const s = String(val).replace(/\r?\n/g, ' ').trim();
  return s.includes(',') || s.includes('"') ? `"${s.replace(/"/g, '""')}"` : s;
}

function csvRow(...cols) {
  return cols.map(csvEscape).join(',');
}

// ── main ─────────────────────────────────────────────────────────────────────

(async () => {
  console.log('\n🔍 LinkedIn Hiring Post Scraper');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  if (!fs.existsSync(SESSION_FILE)) {
    console.error('❌  session.json not found. Run the main bot first to save a session.');
    process.exit(1);
  }

  const storageStateOpts = fs.existsSync(SESSION_FILE)
    ? { storageState: SESSION_FILE }
    : {};

  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    viewport: { width: 1280, height: 900 },
    ...storageStateOpts,
  });
  const page = await context.newPage();

  // Login flow (mirrors search.js)
  await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 30000 });
  await DELAY(2000);

  if (!page.url().includes('/feed')) {
    // Try auto-login via .env credentials
    require('dotenv').config();
    const autoLoginEl = await page.locator('#username, input[name="session_key"]').first()
      .waitFor({ timeout: 8000 }).then(() => true).catch(() => false);

    if (autoLoginEl && process.env.LINKEDIN_EMAIL && process.env.LINKEDIN_PASSWORD) {
      await page.locator('#username, input[name="session_key"]').first().fill(process.env.LINKEDIN_EMAIL);
      await DELAY(500);
      await page.locator('#password, input[name="session_password"]').first().fill(process.env.LINKEDIN_PASSWORD);
      await DELAY(400);
      await page.click('[type="submit"]');
    } else {
      console.log('⚠️  Please log in manually in the browser window, then wait...');
    }
    // Wait up to 2 min for manual/auto login
    await page.waitForURL('**/feed**', { timeout: 120000 });
    // Save refreshed session
    await context.storageState({ path: SESSION_FILE });
    console.log('✅ Session saved');
  }

  console.log('✅ Logged into LinkedIn\n');

  const seen    = new Set();   // deduplicate by profile URL
  const results = [];

  for (const keyword of KEYWORDS) {
    const encoded = encodeURIComponent(keyword);
    const url = `https://www.linkedin.com/search/results/content/?keywords=${encoded}&origin=GLOBAL_SEARCH_HEADER`;

    console.log(`🔎 Searching posts: "${keyword}"`);
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    // Wait for post cards to appear
    await page.waitForSelector(
      '.update-components-actor__name, .feed-shared-actor__name, .scaffold-finite-scroll__content',
      { timeout: 10000 }
    ).catch(() => {});
    await DELAY(3000);

    // Scroll to load more results
    for (let i = 0; i < SCROLL_ROUNDS; i++) {
      await page.evaluate(() => window.scrollBy(0, 1200));
      await DELAY(1800);
    }

    // Extract post cards
    // LinkedIn uses obfuscated class names — we rely on text content patterns instead.
    // Every post card has innerText starting with "Feed post\n".
    const posts = await page.evaluate(() => {
      const out = [];
      const seenProfiles = new Set();

      // Find all profile links that have a person's name
      const profileLinks = Array.from(document.querySelectorAll('a[href*="/in/"]'));

      profileLinks.forEach(link => {
        try {
          // Get name from link text (first non-empty, non-bullet line)
          const rawText = (link.innerText || '').trim();
          if (!rawText) return;
          const name = rawText.split('\n')[0].trim();
          if (!name || name.length < 2) return;

          // Clean profile URL
          let profileUrl = (link.href || '').split('?')[0].replace(/\/$/, '');
          if (!profileUrl.includes('/in/')) return;
          if (seenProfiles.has(profileUrl)) return;
          seenProfiles.add(profileUrl);

          // Walk up the DOM to find the "Feed post" container
          // (Every post card starts with "Feed post\n")
          let el = link.parentElement;
          let postContainer = null;
          for (let depth = 0; depth < 20 && el; depth++) {
            const t = el.innerText || '';
            if (t.startsWith('Feed post\n') || t.startsWith('Feed post ')) {
              postContainer = el;
              break;
            }
            el = el.parentElement;
          }
          if (!postContainer) return;

          const fullText = postContainer.innerText || '';

          // Filter: must contain hiring/QA keywords
          const lower = fullText.toLowerCase();
          const relevant = [
            'hiring', 'we are hiring', 'looking for', 'opening', 'vacancy',
            'qa', 'sdet', 'quality assurance', 'automation engineer',
            'qe ', 'quality engineer', 'test engineer'
          ].some(k => lower.includes(k));
          if (!relevant) return;

          // Parse lines — skip "Feed post", blanks, connection degree
          const lines = fullText.split('\n')
            .map(l => l.trim())
            .filter(l => l.length > 2
              && l !== 'Feed post'
              && !l.match(/^[•·]\s*\d(st|nd|rd|th)/)
              && !l.match(/^\d+(st|nd|rd|th)$/)
              && !l.match(/^(Like|Comment|Repost|Send|React|View|Follow|Connect|\d+ reaction|\d+ comment|\d+ repost)/i)
              && l !== '...'
            );

          // First meaningful line should be the name — find tagline (next line after name)
          const nameIdx = lines.findIndex(l => l.toLowerCase().startsWith(name.toLowerCase().split(' ')[0]));
          const tagline = nameIdx >= 0 && lines[nameIdx + 1] ? lines[nameIdx + 1] : '';

          // Post body: everything after the actor section (~3-4 lines in)
          const bodyLines = lines.slice(Math.max(nameIdx + 2, 2));
          const snippet = bodyLines.join(' ').slice(0, 300);

          out.push({ name, profileUrl, tagline, snippet });
        } catch (_) {}
      });

      return out;
    });

    let newCount = 0;
    for (const p of posts) {
      if (!seen.has(p.profileUrl)) {
        seen.add(p.profileUrl);
        results.push({ ...p, keyword });
        newCount++;
      }
    }

    console.log(`   → ${posts.length} posts found, ${newCount} new contacts (total: ${results.length})`);
    await DELAY(2000);
  }

  await browser.close();

  // ── Write CSV ──────────────────────────────────────────────────────────────
  const header = csvRow('Name', 'Title / Company', 'LinkedIn Profile', 'Post Snippet', 'Search Keyword');
  const rows = results.map(r => csvRow(r.name, r.tagline, r.profileUrl, r.snippet, r.keyword));
  const csv = [header, ...rows].join('\n');
  fs.writeFileSync(OUT_FILE, csv, 'utf8');

  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`  Total unique contacts found: ${results.length}`);
  console.log(`  Saved → ${OUT_FILE}`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  // Print preview
  console.log('📋 Preview (first 10):\n');
  results.slice(0, 10).forEach((r, i) => {
    console.log(`  ${i + 1}. ${r.name}`);
    console.log(`     ${r.tagline}`);
    console.log(`     ${r.profileUrl}`);
    console.log(`     "${r.snippet.slice(0, 100)}..."`);
    console.log();
  });
})();
