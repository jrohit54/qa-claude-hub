/**
 * LinkedIn QA Hiring Post Link Scraper
 * Finds posts about QA/SDET hiring and returns the direct post URLs for review
 */

const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const SESSION_FILE = path.join(__dirname, 'data', 'session.json');
const OUT_FILE     = path.join(__dirname, 'data', 'post-links.csv');

const KEYWORDS = [
  'hiring QA',
  'hiring SDET',
  'QA automation hiring',
  'SDET opening',
  'QA Lead hiring',
  'automation engineer opening',
  'QA engineer Bangalore',
  'test automation hiring',
];

const SCROLL_ROUNDS = 5;
const DELAY = ms => new Promise(r => setTimeout(r, ms));

function csvEscape(val = '') {
  const s = String(val).replace(/\r?\n/g, ' ').trim();
  return s.includes(',') || s.includes('"') ? `"${s.replace(/"/g, '""')}"` : s;
}

(async () => {
  console.log('\n🔍 LinkedIn Post Link Scraper');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  if (!fs.existsSync(SESSION_FILE)) {
    console.error('❌  session.json not found.');
    process.exit(1);
  }

  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    viewport: { width: 1280, height: 900 },
    storageState: SESSION_FILE,
  });
  const page = await context.newPage();

  await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 30000 });
  await DELAY(2000);

  if (!page.url().includes('/feed')) {
    console.log('⚠️  Please log in manually, then wait...');
    await page.waitForURL('**/feed**', { timeout: 120000 });
    await context.storageState({ path: SESSION_FILE });
  }

  console.log('✅ Logged in\n');

  const seenPosts = new Set();
  const results   = [];

  for (const keyword of KEYWORDS) {
    const encoded = encodeURIComponent(keyword);
    const url = `https://www.linkedin.com/search/results/content/?keywords=${encoded}&origin=GLOBAL_SEARCH_HEADER`;

    console.log(`🔎 "${keyword}"`);
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForSelector(
      '.update-components-actor__name, .feed-shared-actor__name, .scaffold-finite-scroll__content',
      { timeout: 10000 }
    ).catch(() => {});
    await DELAY(2500);

    for (let i = 0; i < SCROLL_ROUNDS; i++) {
      await page.evaluate(() => window.scrollBy(0, 1400));
      await DELAY(1800);
    }

    const posts = await page.evaluate(() => {
      const out = [];
      const seenUrls = new Set();

      // Find all profile links to locate post containers
      const profileLinks = Array.from(document.querySelectorAll('a[href*="/in/"]'));

      profileLinks.forEach(link => {
        try {
          const rawText = (link.innerText || '').trim();
          if (!rawText) return;
          const name = rawText.split('\n')[0].trim();
          if (!name || name.length < 2) return;

          let profileUrl = (link.href || '').split('?')[0].replace(/\/$/, '');
          if (!profileUrl.includes('/in/')) return;

          // Walk up to find "Feed post" container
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
          const lower = fullText.toLowerCase();

          // Must be hiring-related QA post
          const isQA = ['qa', 'sdet', 'quality assurance', 'automation engineer', 'test engineer', 'quality engineer'].some(k => lower.includes(k));
          const isHiring = ['hiring', 'looking for', 'opening', 'vacancy', 'we are looking', 'join our team', 'job opportunity'].some(k => lower.includes(k));
          if (!isQA || !isHiring) return;

          // Find post URL via multiple strategies
          let postUrl = '';
          const allLinks = Array.from(postContainer.querySelectorAll('a[href]'));

          // Strategy 1: highlightedUpdateUrn param (LinkedIn encodes activity URN in query string)
          for (const a of allLinks) {
            const href = a.href || '';
            const match = href.match(/highlightedUpdateUrn=([^&]+)/);
            if (match) {
              const urn = decodeURIComponent(match[1]);
              postUrl = `https://www.linkedin.com/feed/update/${encodeURIComponent(urn)}/`;
              break;
            }
          }

          // Strategy 2: direct /feed/update/ href
          if (!postUrl) {
            for (const a of allLinks) {
              const href = a.href || '';
              if (href.includes('/feed/update/')) {
                postUrl = href.split('?')[0];
                break;
              }
            }
          }

          // Strategy 3: any href containing urn:li:activity or urn:li:ugcPost
          if (!postUrl) {
            for (const a of allLinks) {
              const href = a.href || '';
              if (href.includes('urn:li:activity') || href.includes('urn%3Ali%3Aactivity') || href.includes('ugcPost')) {
                // Try to extract the URN
                const raw = href.includes('urn:li') ? href.match(/(urn:li:[^/?&"]+)/)?.[1]
                          : decodeURIComponent(href).match(/(urn:li:[^/?&"]+)/)?.[1];
                if (raw) {
                  postUrl = `https://www.linkedin.com/feed/update/${encodeURIComponent(raw)}/`;
                  break;
                }
              }
            }
          }

          // Strategy 4: data-urn attribute
          if (!postUrl) {
            const urnEl = postContainer.querySelector('[data-urn]');
            if (urnEl) {
              const urn = urnEl.getAttribute('data-urn') || '';
              if (urn.includes('activity') || urn.includes('ugcPost')) {
                postUrl = `https://www.linkedin.com/feed/update/${encodeURIComponent(urn)}/`;
              }
            }
          }

          // If no post URL found, use a search-based fallback URL
          if (!postUrl) {
            postUrl = `[no direct link — search: "${name}" on LinkedIn]`;
          }
          const dedupeKey = postUrl.startsWith('http') ? postUrl : profileUrl;
          if (seenUrls.has(dedupeKey)) return;
          seenUrls.add(dedupeKey);

          // Snippet — first 200 chars of post body
          const lines = fullText.split('\n')
            .map(l => l.trim())
            .filter(l => l.length > 3
              && l !== 'Feed post'
              && !l.match(/^\d+(st|nd|rd|th)$/)
              && !l.match(/^(Like|Comment|Repost|Send|Follow|Connect|\d+ reaction)/i)
            );
          const snippet = lines.slice(3).join(' ').slice(0, 200);

          out.push({ name, profileUrl, postUrl, snippet });
        } catch (_) {}
      });

      return out;
    });

    let newCount = 0;
    for (const p of posts) {
      const key = p.postUrl.startsWith('http') ? p.postUrl : p.profileUrl;
      if (!seenPosts.has(key)) {
        seenPosts.add(key);
        results.push({ ...p, keyword });
        newCount++;
      }
    }

    console.log(`   → ${newCount} new posts (total: ${results.length})`);
    await DELAY(2000);
  }

  await browser.close();

  // Write CSV
  const header = ['Name', 'Post URL', 'Profile URL', 'Snippet', 'Keyword'].join(',');
  const rows = results.map(r =>
    [csvEscape(r.name), csvEscape(r.postUrl), csvEscape(r.profileUrl), csvEscape(r.snippet), csvEscape(r.keyword)].join(',')
  );
  fs.writeFileSync(OUT_FILE, [header, ...rows].join('\n'), 'utf8');

  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`  Total posts found: ${results.length}`);
  console.log(`  Saved → ${OUT_FILE}`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  console.log('📋 Post Links for Review:\n');
  results.forEach((r, i) => {
    console.log(`${i + 1}. ${r.name}`);
    console.log(`   🔗 ${r.postUrl}`);
    console.log(`   "${r.snippet.slice(0, 120)}..."`);
    console.log();
  });
})();
