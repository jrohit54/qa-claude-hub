require('dotenv').config();
const { chromium } = require('playwright');
const fs = require('fs');

const SESSION_FILE = './data/session.json';
const CSV_FILE     = './data/hiring-posts/hiring-posts-2026-06-06.csv';

function parseCSV(content) {
  const rows = [];
  for (const line of content.split('\n')) {
    if (!line.trim()) continue;
    const cols = []; let cur = '', inQ = false;
    for (let i = 0; i < line.length; i++) {
      const c = line[i];
      if (c === '"') { if (inQ && line[i+1] === '"') { cur += '"'; i++; } else inQ = !inQ; }
      else if (c === ',' && !inQ) { cols.push(cur); cur = ''; }
      else cur += c;
    }
    cols.push(cur);
    rows.push(cols);
  }
  return rows;
}

function escapeCSV(v) { return `"${String(v||'').replace(/"/g,'""')}"`; }
function wait(ms) { return new Promise(r => setTimeout(r, ms)); }

(async () => {
  const rows = parseCSV(fs.readFileSync(CSV_FILE, 'utf8'));
  const header = rows[0];

  // Add LinkedIn URL column if not present
  if (!header.includes('LinkedIn URL')) header.push('LinkedIn URL');
  const urlIdx = header.indexOf('LinkedIn URL');
  const nameIdx = header.indexOf('Name');
  const titleIdx = header.indexOf('Title');
  const msgIdx  = header.indexOf('Personal Message');

  const contacts = rows.slice(1).filter(r => r[msgIdx] && r[msgIdx].trim());

  const browser = await chromium.launch({ headless: false, slowMo: 40, args: ['--disable-blink-features=AutomationControlled'] });
  const ctxOpts = {
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    viewport: { width: 1280, height: 800 },
  };
  if (fs.existsSync(SESSION_FILE)) {
    const raw = JSON.parse(fs.readFileSync(SESSION_FILE, 'utf8'));
    if (raw.cookies) ctxOpts.storageState = SESSION_FILE;
  }
  const ctx = await browser.newContext(ctxOpts);
  await ctx.addInitScript(() => { Object.defineProperty(navigator, 'webdriver', { get: () => undefined }); });
  const page = await ctx.newPage();

  await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 30000 });
  if (!page.url().includes('/feed')) { console.error('❌ Not logged in'); await browser.close(); process.exit(1); }

  console.log(`\n🔍 Finding LinkedIn URLs for ${contacts.length} contacts...\n`);

  for (const row of rows.slice(1)) {
    const name  = row[nameIdx]  || '';
    const title = row[titleIdx] || '';
    const msg   = row[msgIdx]   || '';

    if (!msg.trim()) {
      // Ensure URL column exists even for skipped rows
      while (row.length <= urlIdx) row.push('');
      continue;
    }

    // Already have URL
    if (row[urlIdx] && row[urlIdx].includes('linkedin.com/in/')) {
      console.log(`  ✓ ${name} — already have URL`);
      continue;
    }

    process.stdout.write(`  🔎 ${name}... `);

    try {
      const searchUrl = `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(name)}&origin=GLOBAL_SEARCH_HEADER`;
      await page.goto(searchUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await wait(2500);

      // Get all /in/ links with surrounding text for matching
      const candidates = await page.$$eval('a[href*="/in/"]', els =>
        els.map(el => {
          const card = el.closest('li') || el.parentElement;
          const text = card ? card.textContent.replace(/\s+/g, ' ').trim() : el.textContent.trim();
          return {
            href: el.href.split('?')[0],
            text,
          };
        }).filter(l => /linkedin\.com\/in\/[^/]+\/?$/.test(l.href))
      );

      // Score by matching name + title
      const nameParts  = name.toLowerCase().replace(/[^a-z\s]/g, '').split(/\s+/).filter(p => p.length > 1);
      const titleWords = title.toLowerCase().replace(/[^a-z\s]/g, '').split(/\s+/).filter(p => p.length > 2).slice(0, 4);

      const scored = candidates.map(c => {
        const t = c.text.toLowerCase().replace(/[^a-z\s]/g, '');
        const nameScore  = nameParts.filter(p => t.includes(p)).length;
        const titleScore = titleWords.filter(p => t.includes(p)).length;
        return { ...c, nameScore, titleScore, total: nameScore * 3 + titleScore };
      }).sort((a, b) => b.total - a.total);

      const best = scored[0];

      // Require at least 2 name parts to match
      if (best && best.nameScore >= 2) {
        while (row.length <= urlIdx) row.push('');
        row[urlIdx] = best.href;
        console.log(`✅ ${best.href}`);
      } else if (best && best.nameScore === 1 && best.titleScore >= 1) {
        while (row.length <= urlIdx) row.push('');
        row[urlIdx] = best.href;
        console.log(`⚠️  ${best.href} (partial match — please verify)`);
      } else {
        while (row.length <= urlIdx) row.push('');
        row[urlIdx] = '';
        console.log(`❌ not found`);
      }
    } catch (e) {
      while (row.length <= urlIdx) row.push('');
      row[urlIdx] = '';
      console.log(`❌ error: ${e.message.slice(0, 60)}`);
    }

    await wait(2000 + Math.random() * 2000);
  }

  await browser.close();

  // Write updated CSV
  const out = [header.map(escapeCSV).join(',')];
  for (const row of rows.slice(1)) {
    while (row.length < header.length) row.push('');
    out.push(row.map(escapeCSV).join(','));
  }
  fs.writeFileSync(CSV_FILE, out.join('\n'));
  console.log(`\n✅ Done. LinkedIn URLs saved → ${CSV_FILE}\n`);
})().catch(e => { console.error('FATAL:', e.message); process.exit(1); });
