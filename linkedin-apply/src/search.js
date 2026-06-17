const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const SESSION_FILE = path.join(__dirname, '../data/session.json');

function randomDelay(min, max) {
  return new Promise(r => setTimeout(r, Math.floor(Math.random() * (max - min) + min)));
}

async function saveSession(context) {
  const dir = path.dirname(SESSION_FILE);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  await context.storageState({ path: SESSION_FILE });
}

async function login(page, context) {
  // storageState already loaded at context creation — check if session is valid
  try {
    await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 15000 });
    await randomDelay(1500, 2500);
    if (page.url().includes('/feed')) return;
  } catch {
    // session expired or network issue — fall through to credential login
  }

  if (!process.env.LINKEDIN_EMAIL || !process.env.LINKEDIN_PASSWORD) {
    throw new Error('LINKEDIN_EMAIL and LINKEDIN_PASSWORD must be set in .env');
  }

  await page.goto('https://www.linkedin.com/login', { waitUntil: 'domcontentloaded' });

  // Try automated fill; if selector not found within 10s, fall through to manual login
  const autoLoginOk = await page.locator('#username, input[name="session_key"]').first()
    .waitFor({ timeout: 10000 })
    .then(() => true)
    .catch(() => false);

  if (autoLoginOk) {
    await page.locator('#username, input[name="session_key"]').first().fill(process.env.LINKEDIN_EMAIL);
    await randomDelay(500, 1000);
    await page.locator('#password, input[name="session_password"]').first().fill(process.env.LINKEDIN_PASSWORD);
    await randomDelay(300, 700);
    await page.click('[type="submit"]');
  } else {
    console.log('\n⚠️  Automated login form not found (CAPTCHA or checkpoint?).');
    console.log('   Please log in manually in the browser window, then wait...\n');
  }

  // Wait up to 2 minutes for the user to reach the feed (handles CAPTCHA, 2FA, manual login)
  await page.waitForURL('**/feed**', { timeout: 120000 });
  await saveSession(context);
}

async function scrapeJobCard(card, jobId) {
  try {
    const data = await card.evaluate(el => ({
      title: (
        el.querySelector('.job-card-list__title--link, .job-card-list__title, a[data-tracking-control-name*="job"]')?.textContent ||
        el.querySelector('a[href*="/jobs/view/"]')?.textContent || ''
      ).trim(),
      company: (
        el.querySelector('.job-card-container__company-name, .artdeco-entity-lockup__subtitle, .job-card-container__primary-description')?.textContent || ''
      ).trim(),
      location: (
        el.querySelector('.job-card-container__metadata-item, .artdeco-entity-lockup__caption')?.textContent || ''
      ).trim(),
    })).catch(() => null);

    if (!data) return null;
    return {
      jobId: jobId.trim(),
      title: data.title,
      company: data.company,
      location: data.location,
      url: `https://www.linkedin.com/jobs/view/${jobId.trim()}`,
    };
  } catch {
    return null;
  }
}

async function searchWithFilters(page, keyword, location, workTypes, fWTParams, allJobs, label) {
  const locLabel = workTypes.join('/');
  console.log(`  🔎 ${label} | "${keyword}" in ${locLabel}...`);
  const params = new URLSearchParams({
    keywords: keyword,
    location: location,
    f_AL: 'true',
    f_WT: fWTParams.join(','),
    f_TPR: 'r864000', // posted within last 10 days (10 * 24 * 60 * 60 seconds)
  });
  await randomDelay(2000, 5000);
  const url = `https://www.linkedin.com/jobs/search/?${params}`;
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 }).catch(async () => {
    await randomDelay(3000, 5000);
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  });
  await randomDelay(2000, 4000);

  // Work type filtering is already handled via f_WT URL param — UI filter is optional
  try {
    const allFiltersBtn = page.locator('button:has-text("All filters")');
    if (await allFiltersBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
      await allFiltersBtn.click({ timeout: 5000 });
      await randomDelay(1000, 2000);

      for (const wt of workTypes) {
        const checkbox = page.locator(`label:has-text("${wt}")`).first();
        if (await checkbox.isVisible({ timeout: 2000 }).catch(() => false)) {
          await checkbox.click({ timeout: 5000 });
          await randomDelay(300, 600);
        }
      }

      const applyBtn = page.locator('button:has-text("Apply")').last();
      if (await applyBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
        await applyBtn.click({ timeout: 5000 });
        await randomDelay(2000, 3000);
      }
    }
  } catch {
    // UI filter failed — URL params already applied the work type filter, safe to continue
  }

  let prevCount = 0;
  for (let scrollAttempt = 0; scrollAttempt < 5; scrollAttempt++) {
    // Extract all job IDs via evaluate — immune to virtual DOM removal
    const jobIds = await page.evaluate(() =>
      [...document.querySelectorAll('[data-job-id]')].map(el => {
        const id = el.getAttribute('data-job-id');
        if (id) return id;
        const link = el.querySelector('a[href*="/jobs/view/"]');
        return link ? (link.href.match(/\/jobs\/view\/(\d+)/)?.[1] || null) : null;
      }).filter(Boolean)
    ).catch(() => []);

    if (jobIds.length === prevCount) break;
    prevCount = jobIds.length;

    for (const jobId of jobIds) {
      if (allJobs.has(jobId)) continue;
      const card = page.locator(`[data-job-id="${jobId}"]`).first();
      const job = await scrapeJobCard(card, jobId);
      if (job) allJobs.set(job.jobId, job);
    }

    await page.evaluate(() => window.scrollBy(0, 600));
    await randomDelay(1500, 2500);
  }
  console.log(`     → ${allJobs.size} unique jobs collected so far`);
}

async function searchJobs(profile) {
  const browser = await chromium.launch({
    headless: false,
    slowMo: 50,
    args: ['--disable-blink-features=AutomationControlled'],
  });
  const contextOptions = {
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    viewport: { width: 1280, height: 800 },
    permissions: ['geolocation'],
  };
  if (fs.existsSync(SESSION_FILE)) {
    try {
      const raw = JSON.parse(fs.readFileSync(SESSION_FILE, 'utf8'));
      // Support both old cookie-array format and new storageState format
      if (raw.cookies) contextOptions.storageState = SESSION_FILE;
    } catch { /* ignore corrupt session */ }
  }
  const context = await browser.newContext(contextOptions);
  // Mask navigator.webdriver so LinkedIn doesn't detect Playwright automation
  await context.addInitScript(() => {
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
    delete window.__playwright;
    delete window.__pw_manual;
  });
  const page = await context.newPage();
  const allJobs = new Map();

  await login(page, context);

  const keywords = profile.search.keywords;
  for (let i = 0; i < keywords.length; i++) {
    const kw = keywords[i];
    const label = `(${i * 2 + 1}/${keywords.length * 2})`;
    await searchWithFilters(page, kw, 'Bangalore, Karnataka, India', ['On-site', 'Hybrid'], ['1', '3'], allJobs, label);
    await randomDelay(3000, 6000);

    const label2 = `(${i * 2 + 2}/${keywords.length * 2})`;
    await searchWithFilters(page, kw, 'India', ['Remote'], ['2'], allJobs, label2);
    await randomDelay(3000, 6000);
  }

  // Return browser and page so the caller can reuse the same logged-in session for applying
  return { jobs: Array.from(allJobs.values()), browser, page };
}

module.exports = { searchJobs };
