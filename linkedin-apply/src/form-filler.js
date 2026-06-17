const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const { resolveAnswer } = require('./question-handler');

const SESSION_FILE = path.join(__dirname, '../data/session.json');
const RESUME_PDF = path.join(__dirname, '../data/resume.pdf');

function randomDelay(min, max) {
  return new Promise(r => setTimeout(r, Math.floor(Math.random() * (max - min) + min)));
}

async function fillTextInputs(page, job, profile, resumeText) {
  const inputs = await page.locator('input[type="text"]:visible, input[type="number"]:visible').all();
  for (const input of inputs) {
    const currentVal = await input.inputValue().catch(() => '');
    if (currentVal) continue;

    const handle = await input.elementHandle().catch(() => null);
    const fromLabel = handle
      ? await page.evaluate(el => {
          const id = el.id;
          return id ? (document.querySelector(`label[for="${id}"]`)?.textContent?.trim() || '') : '';
        }, handle).catch(() => '')
      : '';
    const label = await input.getAttribute('aria-label').catch(() => '')
      || await input.getAttribute('placeholder').catch(() => '')
      || fromLabel
      || '';

    if (!label.trim()) continue;

    const result = await resolveAnswer(label, 'text', job, profile, resumeText);
    if (result.unsure) throw new Error(`UNSURE: "${label}"`);
    if (result.answer) {
      await input.fill(String(result.answer));
      await randomDelay(200, 500);
    }
  }
}

async function fillDropdowns(page, job, profile, resumeText) {
  const selects = await page.locator('select:visible').all();
  for (const select of selects) {
    const label = await select.getAttribute('aria-label') || '';
    if (!label.trim()) continue;

    const result = await resolveAnswer(label, 'dropdown', job, profile, resumeText);
    if (result.unsure) throw new Error(`UNSURE: "${label}"`);
    if (result.answer) {
      await select.selectOption({ label: String(result.answer) }).catch(() =>
        select.selectOption({ value: String(result.answer) }).catch(() => {})
      );
      await randomDelay(200, 500);
    }
  }
}

async function fillRadioGroups(page, job, profile, resumeText) {
  const fieldsets = await page.locator('fieldset:visible').all();
  for (const fieldset of fieldsets) {
    const legend = await fieldset.locator('legend').textContent().catch(() => '');
    if (!legend.trim()) continue;

    const result = await resolveAnswer(legend, 'radio', job, profile, resumeText);
    if (result.unsure) throw new Error(`UNSURE: "${legend}"`);
    if (result.answer) {
      await fieldset.locator(`label:has-text("${result.answer}")`).first().click().catch(() => {});
      await randomDelay(200, 500);
    }
  }
}

async function handleResumeUpload(page) {
  if (!fs.existsSync(RESUME_PDF)) return;
  const uploadInput = page.locator('input[type="file"]').first();
  if (await uploadInput.isVisible({ timeout: 2000 }).catch(() => false)) {
    await uploadInput.setInputFiles(RESUME_PDF);
    await randomDelay(1000, 2000);
  }
}

async function fillCurrentStep(page, job, profile, resumeText) {
  await handleResumeUpload(page);
  await fillTextInputs(page, job, profile, resumeText);
  await fillDropdowns(page, job, profile, resumeText);
  await fillRadioGroups(page, job, profile, resumeText);
}

// Assumes page is already on the job's URL
async function applyOnPage(page, job, profile, resumeText) {

  // Scroll to top so the job header (where Easy Apply lives) is in view
  await page.evaluate(() => window.scrollTo(0, 0));
  await new Promise(r => setTimeout(r, 800));

  const alreadyApplied = await page.locator(
    '.jobs-s-apply__application-link:has-text("Applied"), span:has-text("Applied")'
  ).isVisible({ timeout: 2000 }).catch(() => false);
  if (alreadyApplied) return { success: false, reason: 'Already applied (detected on page)' };

  // Wait until Easy Apply appears in the DOM (LinkedIn renders it async)
  const easyApplyFound = await page.waitForFunction(() => {
    const all = [...document.querySelectorAll('button, a, [role="button"], span')];
    return all.some(el =>
      /^easy apply$/i.test((el.textContent || '').trim()) ||
      /easy apply/i.test(el.getAttribute('aria-label') || '')
    );
  }, { timeout: 12000 }).then(() => true).catch(() => false);

  if (!easyApplyFound) {
    return { success: false, reason: 'Easy Apply button not found' };
  }

  // Use a fresh locator (not stale handle) to click — re-queries DOM at click time
  const easyApplyLocator = page.locator([
    'button:has-text("Easy Apply")',
    'a:has-text("Easy Apply")',
    '[role="button"]:has-text("Easy Apply")',
    '[aria-label*="Easy Apply"]',
  ].join(', ')).first();

  await easyApplyLocator.scrollIntoViewIfNeeded().catch(() => {});
  // force: true bypasses LinkedIn's interop-outlet shadow DOM overlay that intercepts pointer events
  await easyApplyLocator.click({ timeout: 10000, force: true });
  await randomDelay(1500, 2500);

  for (let step = 0; step < 20; step++) {
    await fillCurrentStep(page, job, profile, resumeText);
    await randomDelay(1500, 3000);

    const submitBtn = page.locator('button:has-text("Submit application"), button:has-text("Submit")');
    const doneBtn = page.locator('button:has-text("Done")');
    const reviewBtn = page.locator('button:has-text("Review")');
    const nextBtn = page.locator('button:has-text("Next"), button:has-text("Continue")');

    if (await submitBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
      await submitBtn.first().click();
      await randomDelay(2000, 3000);
      return { success: true };
    }
    if (await doneBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await doneBtn.click();
      await randomDelay(2000, 3000);
      return { success: true };
    }
    if (await reviewBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      await reviewBtn.click();
      await randomDelay(1500, 2500);
      continue;
    }
    if (await nextBtn.isVisible({ timeout: 2000 }).catch(() => false)) {
      const hasErrors = await page.locator('.artdeco-inline-feedback--error').isVisible({ timeout: 1000 }).catch(() => false);
      if (hasErrors) return { success: false, reason: `Form validation error on step ${step + 1}` };
      await nextBtn.first().click();
      await randomDelay(1500, 2500);
      continue;
    }

    const modalVisible = await page.locator('[role="dialog"]').isVisible({ timeout: 1000 }).catch(() => false);
    if (!modalVisible) return { success: false, reason: `Modal closed unexpectedly on step ${step + 1}` };
    return { success: false, reason: `Unknown form state on step ${step + 1}` };
  }

  return { success: false, reason: 'Exceeded 20 form steps' };
}

// Reuses an existing logged-in page (preferred — same session as search)
async function fillApplicationInPage(page, job, profile, resumeText) {
  try {
    return await applyOnPage(page, job, profile, resumeText);
  } catch (err) {
    await page.locator('[aria-label="Dismiss"]').click().catch(() =>
      page.keyboard.press('Escape').catch(() => {})
    );
    if (err.message.startsWith('UNSURE:')) return { success: false, reason: err.message };
    throw err;
  }
}

module.exports = { fillApplicationInPage };
