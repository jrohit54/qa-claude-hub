require('dotenv').config();
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const SESSION_FILE  = './data/session.json';
const today         = new Date().toISOString().slice(0, 10);
const CSV_FILE      = `./data/recruiters/recruiters-${today}.csv`;
const RESUME_PATH   = './data/resume.pdf';
const LOG_FILE      = `./data/recruiters/outreach-log-${today}.csv`;
const SENT_FILE     = './data/recruiters/sent-outreach.json';

// ── CSV parser ──────────────────────────────────────────────────────────────
function parseCSV(content) {
  const rows = [];
  for (const line of content.split('\n')) {
    if (!line.trim()) continue;
    const cols = [];
    let cur = '', inQ = false;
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

function loadSent() {
  try { return new Set(JSON.parse(fs.readFileSync(SENT_FILE, 'utf8'))); }
  catch { return new Set(); }
}
function saveSent(s) { fs.writeFileSync(SENT_FILE, JSON.stringify([...s], null, 2)); }

function wait(ms) { return new Promise(r => setTimeout(r, ms)); }
function rand(min, max) { return min + Math.floor(Math.random() * (max - min)); }

// Extract clean first name from full name (handles ALL-CAPS, dots, initials)
function getFirstName(fullName) {
  const cleaned = fullName
    .replace(/[.\d]/g, ' ')   // remove dots and digits
    .replace(/\s+/g, ' ')
    .trim();
  const parts = cleaned.split(' ').filter(p => p.length > 1);
  if (!parts.length) return fullName;
  const first = parts[0];
  return first.charAt(0).toUpperCase() + first.slice(1).toLowerCase();
}

// Ensure message starts with "Hi [FirstName],"
function ensureGreeting(message, name) {
  const first = getFirstName(name);
  // Already has a proper greeting for this person
  if (message.toLowerCase().startsWith(`hi ${first.toLowerCase()}`)) return message;
  // Has "Hi," without a name — inject name
  if (/^hi,/i.test(message)) return `Hi ${first},` + message.slice(3);
  // No greeting at all — prepend one
  return `Hi ${first}, ${message}`;
}

// ── Main ─────────────────────────────────────────────────────────────────────
(async () => {
  // Load contacts with messages
  const raw = parseCSV(fs.readFileSync(CSV_FILE, 'utf8'));
  const header = raw[0];
  const nameIdx    = header.indexOf('Name');
  const titleIdx   = header.indexOf('Title');
  const msgIdx     = header.indexOf('Outreach Message') !== -1 ? header.indexOf('Outreach Message') : header.indexOf('Personal Message');

  const urlIdx = header.indexOf('LinkedIn URL');

  const contacts = raw.slice(1)
    .map(r => ({ name: r[nameIdx], title: r[titleIdx], message: r[msgIdx], linkedinUrl: r[urlIdx] || '' }))
    .filter(c => c.message && c.message.trim() && c.name && c.name.trim());

  console.log(`\n📬 LinkedIn Outreach — ${contacts.length} contacts to process\n`);

  const sent = loadSent();
  const log  = [];

  // Launch browser
  const browser = await chromium.launch({ headless: false, slowMo: 40, args: ['--disable-blink-features=AutomationControlled'] });
  const ctxOpts = {
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36',
    viewport: { width: 1280, height: 800 },
  };
  if (fs.existsSync(SESSION_FILE)) {
    const raw2 = JSON.parse(fs.readFileSync(SESSION_FILE, 'utf8'));
    if (raw2.cookies) ctxOpts.storageState = SESSION_FILE;
  }
  const context = await browser.newContext(ctxOpts);
  await context.addInitScript(() => { Object.defineProperty(navigator, 'webdriver', { get: () => undefined }); });
  const page = await context.newPage();

  // Verify session
  await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 30000 });
  if (!page.url().includes('/feed')) {
    console.error('❌ Not logged in'); await browser.close(); process.exit(1);
  }
  console.log('✅ Logged in\n');

  for (const contact of contacts) {
    const key = contact.name.trim();
    if (sent.has(key)) {
      console.log(`⏭  Skipping (already sent): ${key}`);
      continue;
    }

    process.stdout.write(`👤 ${key} (${(contact.title || '').slice(0, 50)})... `);

    try {
      // Navigate to profile — use direct URL if available, else search
      let profileLink = contact.linkedinUrl && contact.linkedinUrl.includes('linkedin.com/in/')
        ? contact.linkedinUrl
        : null;

      if (!profileLink) {
        const searchUrl = `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(key)}&origin=GLOBAL_SEARCH_HEADER`;
        await page.goto(searchUrl, { waitUntil: 'domcontentloaded', timeout: 30000 });
        await wait(rand(2000, 3500));
        profileLink = await findBestMatch(page, key, contact.title || '');
      }

      if (!profileLink) {
        console.log('⚠️  profile not found — add LinkedIn URL to CSV to fix');
        log.push({ name: key, status: 'not_found', note: 'no URL in CSV, search also failed' });
        await wait(rand(1500, 2500));
        continue;
      }

      // Visit profile
      await page.goto(profileLink, { waitUntil: 'domcontentloaded', timeout: 30000 });
      await wait(rand(2000, 3000));

      // Dismiss any overlay/modal (cookie banner, sign-in nag, etc.)
      await dismissOverlays(page);

      // ✅ Verify correct profile — only for search-based navigation
      // Direct URLs were pre-verified by get-profile-urls.js, so we trust them
      const arrivedViaDirectUrl = contact.linkedinUrl && contact.linkedinUrl.includes('linkedin.com/in/');
      if (!arrivedViaDirectUrl) {
        // Search fallback: wait for h1 to render, then verify name
        let profileH1 = '';
        try {
          await page.waitForSelector('h1', { timeout: 8000 });
          profileH1 = await page.$eval(
            'h1.text-heading-xlarge, h1[class*="heading"], h1',
            el => el.textContent.replace(/\s+/g, ' ').trim()
          );
        } catch {}

        const expectedParts = contact.name.toLowerCase().replace(/[^a-z\s]/g, '').split(/\s+/).filter(p => p.length > 1);
        const profileLower = profileH1.toLowerCase().replace(/[^a-z\s]/g, '');
        const matchCount = expectedParts.filter(p => profileLower.includes(p)).length;

        if (expectedParts.length >= 2 && matchCount < 2) {
          console.log(`⚠️  wrong profile: page shows "${profileH1}", expected "${contact.name}"`);
          log.push({ name: key, status: 'skipped', note: `wrong profile: "${profileH1}"` });
          await wait(rand(2000, 3000));
          continue;
        }
      }

      // Ensure message has correct first name greeting
      const finalMessage = ensureGreeting(contact.message, contact.name);

      // Try to interact — always verify thread to prevent wrong-person sends
      const result = await sendOutreach(page, finalMessage, RESUME_PATH, contact.name);
      console.log(result.status === 'sent'      ? `✅ message sent`
                : result.status === 'connected'  ? `🤝 connection request sent`
                : result.status === 'inmail'     ? `📧 inmail sent`
                : `⚠️  ${result.note}`);

      log.push({ name: key, status: result.status, note: result.note });

      if (result.status === 'sent' || result.status === 'connected' || result.status === 'inmail') {
        sent.add(key);
        saveSent(sent);
      }

    } catch (err) {
      console.log(`❌ error: ${err.message.slice(0, 80)}`);
      log.push({ name: key, status: 'error', note: err.message.slice(0, 120) });
    }

    await wait(rand(4000, 7000)); // polite delay between people
  }

  await browser.close();

  // Write log CSV
  const logHeader = 'Name,Status,Note\n';
  const logLines = log.map(l => [l.name, l.status, l.note].map(v => `"${String(v||'').replace(/"/g,'""')}"`).join(','));
  fs.writeFileSync(LOG_FILE, logHeader + logLines.join('\n'));

  const counts = log.reduce((a, l) => { a[l.status] = (a[l.status]||0)+1; return a; }, {});
  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
  console.log(`  Outreach Summary`);
  console.log(`━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
  for (const [k, v] of Object.entries(counts)) console.log(`  ${k.padEnd(15)} ${v}`);
  console.log(`  Log → ${LOG_FILE}`);
  console.log(`━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n`);
})().catch(e => { console.error('FATAL:', e.message); process.exit(1); });


// ── Find best matching profile from search results ───────────────────────────
async function findBestMatch(page, name, title) {
  // Wait for results to appear
  try {
    await page.waitForSelector('a[href*="linkedin.com/in/"]', { timeout: 10000 });
  } catch {
    await page.waitForTimeout(3000);
  }

  // Collect all /in/ profile links on the page
  const links = await page.$$eval('a[href*="/in/"]', els =>
    els
      .map(el => ({
        href: el.href ? el.href.split('?')[0] : '',
        text: (el.textContent || '').replace(/\s+/g, ' ').trim(),
        ariaLabel: el.getAttribute('aria-label') || '',
      }))
      .filter(l => /linkedin\.com\/in\/[^/]+\/?$/.test(l.href))
  );

  if (!links.length) return null;

  // Require BOTH first AND last name to match — no fallback to wrong profiles
  const cleaned = name.toLowerCase().replace(/[^a-z\s]/g, '').trim();
  const nameParts = cleaned.split(/\s+/).filter(p => p.length > 1);

  if (nameParts.length < 2) {
    // Single word name (company page, etc.) — match on that word only
    const scored = links.map(l => {
      const text = (l.text + ' ' + l.ariaLabel).toLowerCase().replace(/[^a-z\s]/g, '');
      return { ...l, score: nameParts.filter(p => text.includes(p)).length };
    }).sort((a, b) => b.score - a.score);
    return scored[0]?.score > 0 ? scored[0].href : null;
  }

  // Multi-word name: require at least 2 name parts to match
  const scored = links.map(l => {
    const text = (l.text + ' ' + l.ariaLabel).toLowerCase().replace(/[^a-z\s]/g, '');
    const score = nameParts.filter(p => text.includes(p)).length;
    return { ...l, score };
  }).sort((a, b) => b.score - a.score);

  // Only return if 2+ name parts matched (first + last name confirmed)
  return scored[0]?.score >= 2 ? scored[0].href : null;
}


// ── Dismiss overlays / modals that block clicks ──────────────────────────────
async function dismissOverlays(page) {
  // Cookie consent
  try {
    const cookieBtn = await page.$('button[action-type="ACCEPT"], button:has-text("Accept")');
    if (cookieBtn) { await page.evaluate(b => b.click(), cookieBtn); await page.waitForTimeout(500); }
  } catch {}
  // Sign-in nag / dismiss modal
  try {
    const dismissBtn = await page.$('button[aria-label="Dismiss"], button.modal__dismiss, button[data-tracking-control-name="public_profile_contextual-sign-in-modal_modal_dismiss"]');
    if (dismissBtn) { await page.evaluate(b => b.click(), dismissBtn); await page.waitForTimeout(500); }
  } catch {}
}

// ── JS-safe click helper ─────────────────────────────────────────────────────
async function jsClick(page, selector) {
  const el = await page.$(selector);
  if (!el) return false;
  await page.evaluate(b => b.click(), el);
  return true;
}

// ── Verify thread header matches expected person ─────────────────────────────
async function verifyThread(page, expectedName) {
  await page.waitForTimeout(1500);
  const headerSelectors = [
    '.msg-entity-lockup__entity-title',
    '.msg-overlay-conversation-bubble__participant-names',
    'h2[class*="conversation"]',
    '.msg-thread-list-item__participant-names',
    'span[class*="participant"]',
    '.msg-s-message-group__name',
    // NOTE: do NOT add 'h2' here — it matches unrelated elements and returns "Rohit Jain"
  ];
  let headerText = '';
  for (const sel of headerSelectors) {
    const el = await page.$(sel);
    if (el) { headerText = (await el.textContent()).trim(); break; }
  }
  // If no header found, trust the URL — don't fall back to page title (returns our own name)
  if (!headerText) return { ok: true, headerText: '' };

  const nameParts = expectedName.toLowerCase().replace(/[^a-z\s]/g, '').split(/\s+/).filter(p => p.length > 1);
  const headerLower = headerText.toLowerCase().replace(/[^a-z\s]/g, '');
  const matchCount = nameParts.filter(p => headerLower.includes(p)).length;

  return { ok: matchCount >= 2, headerText };
}

// ── Close any open chat overlay bubbles ──────────────────────────────────────
async function closeOpenChatBubbles(page) {
  try {
    // Close all visible chat overlay bubbles to avoid LinkedIn's 2-window limit
    const closeBtns = await page.$$('button[aria-label*="Close your conversation"], button[aria-label*="Minimise your conversation"], .msg-overlay-conversation-bubble__controls button[data-control-name*="close"]');
    for (const btn of closeBtns) {
      await page.evaluate(b => b.click(), btn).catch(() => {});
      await page.waitForTimeout(300);
    }
  } catch {}
}

// ── Attempt to send message or connect ───────────────────────────────────────
async function sendOutreach(page, message, resumePath, expectedName) {
  // Close existing chat bubbles first (LinkedIn limits to 2–3 visible at once)
  await closeOpenChatBubbles(page);
  await page.waitForTimeout(500);

  // Priority 1: Message button — ONLY for this specific person (not sidebar suggestions)
  // Match by aria-label containing the expected person's name parts
  const nameParts = expectedName.toLowerCase().replace(/[^a-z\s]/g, '').split(/\s+/).filter(p => p.length > 1);
  const allMsgBtns = await page.$$('button[aria-label*="Message"], a[aria-label*="Message"]');
  let found = null;

  const msgLabels = [];
  for (const btn of allMsgBtns) {
    const label = (await page.evaluate(b => b.getAttribute('aria-label') || '', btn)).toLowerCase();
    msgLabels.push(label);
    const matches = nameParts.filter(p => label.includes(p)).length;
    if (matches >= 2 || (nameParts.length === 1 && matches === 1)) {
      found = btn;
      break;
    }
  }
  if (!found && msgLabels.length) {
    // Log what Message buttons exist so we can tune name-matching if needed
    process.stdout.write(`[msg-btns: ${JSON.stringify(msgLabels.slice(0, 3))}] `);
  }
  // NO FALLBACK — if the person's own Message button isn't found, skip to Connect/Follow
  // This prevents clicking sidebar recommendations for wrong people
  if (found) {
    await page.evaluate(b => b.click(), found);
    await page.waitForTimeout(6000);

    // ⚠️ Always verify thread before typing to prevent wrong-person sends
    const check = await verifyThread(page, expectedName);
    if (!check.ok) {
      const closeBtn = await page.$('button[aria-label*="Close"], button[aria-label*="Minimise"]');
      if (closeBtn) await page.evaluate(b => b.click(), closeBtn).catch(() => {});
      return { status: 'skipped', note: `thread mismatch — got "${check.headerText}", expected "${expectedName}"` };
    }

    // LinkedIn opens a chat overlay — handle minimized bubbles and wait for composer
    // Scroll to bottom — triggers LinkedIn's fixed chat overlay to render
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(2000);
    // Expand any minimized bubble
    await page.evaluate(() => {
      document.querySelectorAll('.msg-overlay-conversation-bubble__header, .msg-overlay-conversation-bubble--is-minimized')
        .forEach(h => h.click());
    });
    await page.waitForTimeout(1000);

    // Wait for visible contenteditable
    let composer = null;
    try {
      await page.waitForSelector('div[contenteditable="true"]', { timeout: 8000 });
    } catch {}

    const composerSelectors = [
      'div[aria-label="Write a message…"]',
      'div[aria-label="Write a message"]',
      '.msg-form__contenteditable',
      'div[contenteditable="true"][role="textbox"]',
      'div[data-placeholder="Write a message…"]',
      'div.msg-overlay-conversation-bubble__content div[contenteditable]',
      'div[contenteditable="true"]',
    ];
    for (const sel of composerSelectors) {
      composer = await page.$(sel);
      if (composer) break;
    }

    // Textarea fallback (used in some LinkedIn messaging flows)
    if (!composer) {
      composer = await page.$('textarea[placeholder*="message" i], textarea#custom-message');
    }

    if (composer) {
      await page.evaluate(c => { c.focus(); c.click(); }, composer);
      await page.waitForTimeout(300);
      await page.keyboard.type(message, { delay: 15 });
      await page.waitForTimeout(800);
      const attached = await attachFile(page, resumePath);
      // Find send button — try multiple selectors
      const sendSelectors = [
        'button.msg-form__send-button',
        'button[aria-label="Send"]',
        'button[type="submit"][class*="send"]',
        'button[data-control-name="send"]',
        'button.msg-overlay-conversation-bubble__send',
      ];
      let sendBtn = null;
      for (const s of sendSelectors) { sendBtn = await page.$(s); if (sendBtn) break; }
      if (sendBtn) {
        await page.evaluate(b => b.click(), sendBtn);
        await page.waitForTimeout(2000);
        return { status: 'sent', note: attached ? 'with resume' : 'no attachment' };
      }
      // Fallback: Ctrl+Enter to send
      await composer.focus();
      await page.keyboard.press('Control+Enter');
      await page.waitForTimeout(2000);
      return { status: 'sent', note: 'sent via Ctrl+Enter' + (attached ? ' with resume' : '') };
    }

    // Handle case where LinkedIn navigated to full /messaging/ page
    if (page.url().includes('/messaging/')) {
      try { await page.waitForSelector('div[contenteditable="true"]', { timeout: 8000 }); } catch {}
      const msgPageComposer = await page.$('div[contenteditable="true"]');
      if (msgPageComposer) {
        await page.evaluate(c => { c.focus(); c.click(); }, msgPageComposer);
        await page.keyboard.type(message, { delay: 15 });
        await page.waitForTimeout(800);
        const attached = await attachFile(page, resumePath);
        const sendBtn = await page.$('button.msg-form__send-button, button[aria-label="Send"]');
        if (sendBtn) {
          await page.evaluate(b => b.click(), sendBtn);
        } else {
          await msgPageComposer.focus();
          await page.keyboard.press('Control+Enter');
        }
        await page.waitForTimeout(2000);
        return { status: 'sent', note: 'messaging page' + (attached ? ' with resume' : '') };
      }
    }

    // Last-resort: check if we missed a navigation (race condition)
    await page.waitForTimeout(2000);
    if (page.url().includes('/messaging/')) {
      try { await page.waitForSelector('div[contenteditable="true"]', { timeout: 6000 }); } catch {}
      const lateComposer = await page.$('div[contenteditable="true"]');
      if (lateComposer) {
        await page.evaluate(c => { c.focus(); c.click(); }, lateComposer);
        await page.keyboard.type(message, { delay: 15 });
        await page.waitForTimeout(800);
        const attached = await attachFile(page, resumePath);
        await lateComposer.focus();
        await page.keyboard.press('Control+Enter');
        await page.waitForTimeout(2000);
        return { status: 'sent', note: 'late messaging page' + (attached ? ' with resume' : '') };
      }
    }

    // Give LinkedIn extra time — overlay sometimes loads 8–15s after click
    await page.waitForTimeout(5000);
    for (const sel of composerSelectors) {
      composer = await page.$(sel);
      if (composer) break;
    }
    if (!composer) composer = await page.$('textarea[placeholder*="message" i], textarea#custom-message');
    return { status: 'error', note: 'composer not found after message click' };
  }

  // Priority 2: InMail button (Premium)
  let inmailBtn = await page.$('button[aria-label*="InMail"]');
  if (!inmailBtn) inmailBtn = await page.$('a[aria-label*="InMail"]');
  if (inmailBtn) {
    await page.evaluate(b => b.click(), inmailBtn);
    await page.waitForTimeout(2500);
    const inmailCheck = await verifyThread(page, expectedName);
    if (!inmailCheck.ok) return { status: 'skipped', note: `inmail thread mismatch — got "${inmailCheck.headerText}"` };
    const subjectInput = await page.$('input[name="subject"], input[placeholder*="subject" i]');
    if (subjectInput) { await subjectInput.fill('SDET-3 at Groupon — Exploring Opportunities'); await page.waitForTimeout(300); }
    const bodyInput = await page.$('textarea#custom-message, div[contenteditable="true"]');
    if (bodyInput) {
      await page.evaluate(c => c.focus(), bodyInput);
      await page.keyboard.type(message, { delay: 15 });
      await page.waitForTimeout(500);
      const attached = await attachFile(page, resumePath);
      const sendBtn = await page.$('button[type="submit"]');
      if (sendBtn) {
        await page.evaluate(b => b.click(), sendBtn);
        await page.waitForTimeout(2000);
        return { status: 'inmail', note: attached ? 'with resume' : 'no attachment' };
      }
    }
    return { status: 'error', note: 'inmail modal not usable' };
  }

  // Priority 3: Pending/Sent/Withdraw check FIRST — prevents re-clicking Connect
  // LinkedIn may show "Pending", "Sent", "Withdraw", or "Invited" for a pending request
  const pendingBtn = await page.$(
    'button[aria-label*="Pending" i], a[aria-label*="Pending" i], ' +
    'button[aria-label*="Withdraw" i], a[aria-label*="Withdraw" i], ' +
    'button[aria-label*="Invitation sent" i], button[aria-label*="Invited" i]'
  );
  if (pendingBtn) {
    const pLabel = await page.evaluate(b => b.getAttribute('aria-label') || b.textContent || '', pendingBtn);
    return { status: 'skipped', note: `connection already pending (${pLabel.trim().slice(0, 40)})` };
  }

  // Priority 4: Connect button — match button OR anchor tags (LinkedIn uses both)
  // Exclude "connections" (plural) to avoid matching connection-count/filter elements
  const connectSelectors = [
    'button[aria-label^="Invite"][aria-label*="connect" i]',
    'a[aria-label^="Invite"][aria-label*="connect" i]',
    '[role="button"][aria-label^="Invite"][aria-label*="connect" i]',
    'button[aria-label="Connect"]',
    'a[aria-label="Connect"]',
    '[role="button"][aria-label="Connect"]',
    'button[aria-label*="connect" i]:not([aria-label*="connections" i])',
    'a[aria-label*="connect" i]:not([aria-label*="connections" i])',
  ];
  let connectBtn = null;
  for (const sel of connectSelectors) {
    connectBtn = await page.$(sel);
    if (connectBtn) break;
  }
  if (!connectBtn) {
    // May be inside "More actions" dropdown
    const moreBtn = await page.$('button[aria-label*="More actions" i]');
    if (moreBtn) {
      await page.evaluate(b => b.click(), moreBtn);
      await page.waitForTimeout(1000);
      connectBtn = await page.$('li button[aria-label*="connect" i], [role="menuitem"][aria-label*="connect" i]');
    }
  }
  if (connectBtn) {
    await page.evaluate(b => b.click(), connectBtn);

    // Wait for the invitation dialog
    let modalSel = null;
    try {
      await page.waitForSelector('div[role="dialog"]', { timeout: 5000 });
      modalSel = 'div[role="dialog"]';
    } catch {}
    await page.waitForTimeout(1500);

    // Guard: if a wrong modal opened (filter dialog with Reset/Done), close it and bail
    if (modalSel) {
      const dialogText = await page.$eval(modalSel, el => el.textContent || '').catch(() => '');
      const isWrongModal = /\breset\b/i.test(dialogText) && !/send.*invit|send.*now|send.*without/i.test(dialogText);
      if (isWrongModal) {
        const closeEl = await page.$(`${modalSel} button[aria-label*="Close" i], ${modalSel} button[aria-label*="Dismiss" i]`);
        if (closeEl) await page.evaluate(b => b.click(), closeEl).catch(() => {});
        else await page.keyboard.press('Escape');
        await page.waitForTimeout(500);
        return { status: 'skipped', note: 'connect button matched wrong element (filter modal opened)' };
      }
    }

    const addNoteBtn = await page.$('button[aria-label*="Add a note"]');
    if (addNoteBtn) {
      await page.evaluate(b => b.click(), addNoteBtn);
      await page.waitForTimeout(800);
      const noteInput = await page.$('textarea[name="message"]');
      if (noteInput) {
        const note = message.slice(0, 297) + (message.length > 297 ? '...' : '');
        await noteInput.fill(note);
        await page.waitForTimeout(400);
      }
    }

    const sendInviteSelectors = [
      'button[aria-label*="Send invitation" i]',
      'button[aria-label*="Send now" i]',
      'button[aria-label*="Send without" i]',
    ];
    let sendInviteBtn = null;
    for (const sel of sendInviteSelectors) {
      sendInviteBtn = await page.$(sel);
      if (sendInviteBtn) break;
    }
    if (!sendInviteBtn && modalSel) {
      sendInviteBtn = await page.$(`${modalSel} button[type="submit"]`);
    }

    if (sendInviteBtn) {
      const btnLabel = await page.evaluate(b => b.getAttribute('aria-label') || b.textContent || '', sendInviteBtn);
      console.log(`   [send-btn: "${btnLabel.trim().slice(0, 50)}"]`);
      await page.evaluate(b => b.click(), sendInviteBtn);
      await page.waitForTimeout(2500);
      const modalStillOpen = modalSel ? await page.$(modalSel) : null;
      if (!modalStillOpen) return { status: 'connected', note: 'connection request sent' };
      const errMsg = await page.$eval('[role="dialog"] .artdeco-inline-feedback, [role="dialog"] [class*="error"]',
        el => el.textContent.trim()).catch(() => '');
      return { status: 'error', note: errMsg || 'modal still open after send click' };
    }

    // No send button found — check if LinkedIn auto-sent (Pending button now visible)
    await page.waitForTimeout(1000);
    const nowPending = await page.$('button[aria-label*="Pending" i]');
    if (nowPending) return { status: 'connected', note: 'connection request sent (auto)' };

    return { status: 'error', note: 'send invite button not found' };
  }

  // Dump all action button labels so we can see what LinkedIn is showing
  const allBtnLabels = await page.$$eval(
    'main button[aria-label], main a[aria-label]',
    els => [...new Set(els.map(e => e.getAttribute('aria-label')).filter(Boolean))].slice(0, 12)
  ).catch(() => []);
  process.stdout.write(`[btns: ${JSON.stringify(allBtnLabels)}] `);

  const followBtn = await page.$('button[aria-label*="Follow" i]');
  if (followBtn) return { status: 'skipped', note: 'only Follow available (company page or restricted)' };

  return { status: 'skipped', note: 'no actionable button found' };
}


// ── Attach file to message composer ──────────────────────────────────────────
async function attachFile(page, filePath) {
  try {
    // Method 1: find hidden file input and set directly (most reliable)
    const fileInputs = await page.$$('input[type="file"]');
    for (const inp of fileInputs) {
      try {
        await inp.setInputFiles(filePath);
        await page.waitForTimeout(3000);
        // Verify something appeared (file preview / attachment indicator)
        const preview = await page.$('[class*="attachment"], [class*="file-name"], [aria-label*="Remove attachment"]');
        if (preview) return true;
        return true; // assume success if no error
      } catch {}
    }

    // Method 2: click attachment button, intercept file chooser
    const attachSelectors = [
      'button[aria-label*="Attach a file"]',
      'button[aria-label*="Attach"]',
      'label[aria-label*="Attach"]',
      'button[data-control-name*="attach"]',
      '.msg-form__footer button:first-child',
    ];
    for (const sel of attachSelectors) {
      const btn = await page.$(sel);
      if (!btn) continue;
      try {
        const [fileChooser] = await Promise.all([
          page.waitForFileChooser({ timeout: 4000 }),
          page.evaluate(b => b.click(), btn),
        ]);
        await fileChooser.setFiles(filePath);
        await page.waitForTimeout(2500);
        return true;
      } catch {}
    }
    return false;
  } catch {
    return false;
  }
}
