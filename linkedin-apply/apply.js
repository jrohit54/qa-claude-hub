require('dotenv').config();
const { program } = require('commander');
const fs = require('fs');
const path = require('path');

const { searchJobs } = require('./src/search');
const { scoreJob } = require('./src/scorer');
const { tailorResume } = require('./src/resume-tailor');
const { fillApplicationInPage } = require('./src/form-filler');
const Tracker = require('./src/tracker');

const profile = require('./config/profile.json');

function loadResume() {
  const resumePath = path.join(__dirname, 'data/resume.txt');
  if (!fs.existsSync(resumePath)) {
    console.error('❌ data/resume.txt is empty or missing. Paste your resume text into it first.');
    process.exit(1);
  }
  const text = fs.readFileSync(resumePath, 'utf8');
  if (text.trim().length < 50) {
    console.error('❌ data/resume.txt is too short. Paste your full resume text into data/resume.txt first.');
    process.exit(1);
  }
  return text;
}

function printSummary(stats) {
  const now = new Date().toLocaleString('en-IN', { dateStyle: 'short', timeStyle: 'short' });
  console.log(`
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Run Summary — ${now}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Jobs found:       ${String(stats.found).padStart(4)}
  Already applied:  ${String(stats.alreadyApplied).padStart(4)}  (skipped)
  Scored by Claude: ${String(stats.scored).padStart(4)}
  Applied:          ${String(stats.applied).padStart(4)}
  Flagged:          ${String(stats.flagged).padStart(4)}  → data/flagged-jobs.csv
  Skipped:          ${String(stats.skipped).padStart(4)}
  Errors:           ${String(stats.errors).padStart(4)}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);

  if (stats.flagged > 0) {
    console.log(`\n  Review flagged jobs → data/flagged-jobs.csv\n`);
  }
}

function elapsed(start) {
  const s = Math.floor((Date.now() - start) / 1000);
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m${s % 60}s`;
}

async function main() {
  program
    .option('--dry-run', 'Score jobs but do not submit any applications')
    .option('--max <n>', 'Max applications this run', parseInt)
    .option('--timeout <minutes>', 'Max total run time in minutes (default: 20)', parseInt)
    .option('--reset-session', 'Delete saved session cookies and force re-login')
    .parse();

  const opts = program.opts();
  const startTime = Date.now();
  const maxMinutes = opts.timeout ?? 20;
  const deadline = startTime + maxMinutes * 60 * 1000;

  if (opts.resetSession) {
    const sessionFile = path.join(__dirname, 'data/session.json');
    if (fs.existsSync(sessionFile)) fs.unlinkSync(sessionFile);
    console.log('🔄 Session reset — will re-login on next search.\n');
  }

  const resumeText = loadResume();
  const tracker = new Tracker();
  const maxApps = opts.max ?? profile.search.maxApplicationsPerRun;

  const keywords = profile.search.keywords.join(', ');
  const locations = [...profile.search.cities, ...profile.search.workTypes].join(', ');
  console.log(`\n🔍 Searching LinkedIn: ${keywords} | ${locations}`);
  console.log(`⏱  Time limit: ${maxMinutes} min | Max applications: ${maxApps}\n`);
  console.log(`📡 Step 1/2 — Searching LinkedIn (this takes 5-15 min for all keywords)...`);

  let jobs, browser, page;
  try {
    ({ jobs, browser, page } = await searchJobs(profile));
  } catch (err) {
    console.error(`\n❌ Search failed: ${err.message}`);
    process.exit(1);
  }

  console.log(`✅ Search done in ${elapsed(startTime)}`);

  const blocklist = (profile.company.blocklist || []).map(c => c.toLowerCase());
  const newJobs = jobs.filter(j =>
    !tracker.hasApplied(j.jobId) &&
    !blocklist.some(b => j.company.toLowerCase().includes(b))
  );
  console.log(`📋 Found ${jobs.length} Easy Apply jobs | ${jobs.length - newJobs.length} already applied (skipped)`);
  console.log(`\n📡 Step 2/2 — Evaluating & applying to up to ${maxApps} job(s)...\n`);

  const stats = {
    found: jobs.length,
    alreadyApplied: jobs.length - newJobs.length,
    scored: 0,
    applied: 0,
    flagged: 0,
    skipped: 0,
    errors: 0,
  };

  let appliedCount = 0;

  for (const job of newJobs) {
    if (appliedCount >= maxApps) {
      console.log(`\n🏁 Reached max applications (${maxApps}). Stopping.`);
      break;
    }
    if (Date.now() > deadline) {
      console.log(`\n⏱  Time limit reached (${maxMinutes} min). Stopping.`);
      break;
    }

    const label = `${job.title} @ ${job.company}`.slice(0, 45);

    // Navigate to job page and fetch description
    process.stdout.write(`🌐 Loading:   ${label.padEnd(45)}`);
    try {
      await page.goto(job.url, { waitUntil: 'load', timeout: 30000 });
      // Give SPA time to hydrate
      await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});

      const pageUrl = page.url();
      if (!pageUrl.includes('/jobs/')) {
        console.log(`skipped (redirected: ${pageUrl.slice(0, 60)})`);
        stats.skipped++;
        continue;
      }

      // Fetch description — h1 fallback confirms SPA mounted
      job.description = (await page.locator('.jobs-description__content, .jobs-box__html-content')
        .first().textContent().catch(() => '')).trim().slice(0, 8000);

      // Poll until Easy Apply appears — LinkedIn renders it async and may use span/a/div not button
      const easyApplyExists = await page.waitForFunction(() => {
        const all = [...document.querySelectorAll('button, a, [role="button"], span')];
        return all.some(el =>
          /^easy apply$/i.test((el.textContent || '').trim()) ||
          /easy apply/i.test(el.getAttribute('aria-label') || '')
        );
      }, { timeout: 12000 }).then(() => true).catch(() => false);

      if (!easyApplyExists) {
        console.log(`skipped (Easy Apply absent from DOM entirely — possible bot detection)`);
        stats.skipped++;
        continue;
      }

      console.log(`done`);
    } catch (err) {
      console.log(`failed (${err.message.slice(0, 40)})`);
      continue;
    }

    process.stdout.write(`⏳ Scoring:   ${label.padEnd(45)}`);
    const { score, decision, reason } = await scoreJob(job, resumeText, profile);
    stats.scored++;

    const icon = decision === 'apply' ? '✅ APPLY' : decision === 'flag' ? '🚩 FLAG ' : '⛔ SKIP ';
    console.log(`${score.toFixed(1)}/10 → ${icon}`);

    if (decision === 'skip') {
      tracker.record(job, 'skipped', score, reason);
      stats.skipped++;
      continue;
    }

    if (decision === 'flag') {
      tracker.record(job, 'flagged', score, reason);
      stats.flagged++;
      continue;
    }

    // decision === 'apply'
    if (opts.dryRun) {
      console.log(`  [dry-run] Would apply → ${job.url}`);
      stats.applied++;
      appliedCount++;
      continue;
    }

    process.stdout.write(`  📝 Applying: ${label.padEnd(45)}`);

    try {
      const tailored = await tailorResume(resumeText, job, profile);
      process.stdout.write(`tailored ✓ | `);
      // Re-navigate to job URL — Groq API calls may have taken 10-20s during which
      // LinkedIn could have changed page state or the session timer expired
      await page.goto(job.url, { waitUntil: 'load', timeout: 30000 });
      await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
      const result = await fillApplicationInPage(page, job, profile, tailored);
      if (result.success) {
        console.log(`submitted ✓ [${elapsed(startTime)}]`);
        tracker.record(job, 'applied', score, reason);
        stats.applied++;
        appliedCount++;
      } else {
        console.log(`flagged — ${result.reason}`);
        tracker.record(job, 'flagged', score, result.reason);
        stats.flagged++;
      }
    } catch (err) {
      console.log(`error — ${err.message}`);
      tracker.record(job, 'error', score, err.message);
      stats.errors++;
    }

    await new Promise(r => setTimeout(r, 15000 + Math.random() * 15000));
  }

  await browser?.close().catch(() => {});
  printSummary(stats);
}

main().catch(async err => {
  console.error('\n💥 Fatal error:', err.message);
  process.exit(1);
});
