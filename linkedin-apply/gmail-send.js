require('dotenv').config();
const fs   = require('fs');
const path = require('path');
const readline = require('readline');
const { google } = require('googleapis');

// ── Config ────────────────────────────────────────────────────────────────────
const CREDENTIALS_FILE = '/Users/rohjain/Downloads/client_secret_420152255142-5vvo4r6pqpnf7t19gv44l557qm34tkie.apps.googleusercontent.com.json';
const TOKEN_FILE       = './data/gmail-token.json';
const CSV_FILE         = './data/hiring-posts/hiring-posts-2026-06-06.csv';
const RESUME_PATH      = '/Users/rohjain/Downloads/RohitCV_Classic_Theme_26-1.pdf';
const SENT_FILE        = './data/gmail-sent.json';

const SENDER_NAME  = 'Rohit Jain';
const SENDER_EMAIL = 'jrohit54@gmail.com';

const SCOPES = ['https://www.googleapis.com/auth/gmail.send'];

// ── CSV parser ────────────────────────────────────────────────────────────────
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

// Extract first email address from text
function extractEmail(text) {
  const m = text.match(/[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}/);
  return m ? m[0] : null;
}

function getFirstName(fullName) {
  const cleaned = fullName.replace(/[.\d]/g, ' ').replace(/\s+/g, ' ').trim();
  const parts = cleaned.split(' ').filter(p => p.length > 1);
  if (!parts.length) return fullName;
  const first = parts[0];
  return first.charAt(0).toUpperCase() + first.slice(1).toLowerCase();
}

function loadSent() {
  try { return new Set(JSON.parse(fs.readFileSync(SENT_FILE, 'utf8'))); }
  catch { return new Set(); }
}
function saveSent(s) { fs.writeFileSync(SENT_FILE, JSON.stringify([...s], null, 2)); }

// ── OAuth2 ────────────────────────────────────────────────────────────────────
function loadCredentials() {
  const raw  = JSON.parse(fs.readFileSync(CREDENTIALS_FILE, 'utf8'));
  const cred = raw.installed || raw.web;
  // Use the first registered redirect URI from the credentials file
  const redirectUri = (cred.redirect_uris || ['urn:ietf:wg:oauth:2.0:oob'])[0];
  return { client: new google.auth.OAuth2(cred.client_id, cred.client_secret, redirectUri) };
}

function ask(question) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  return new Promise(resolve => rl.question(question, ans => { rl.close(); resolve(ans.trim()); }));
}

async function authorize(oauth2Client) {
  // Already have a saved token?
  if (fs.existsSync(TOKEN_FILE)) {
    const token = JSON.parse(fs.readFileSync(TOKEN_FILE, 'utf8'));
    oauth2Client.setCredentials(token);
    if (token.expiry_date && token.expiry_date < Date.now()) {
      const { credentials } = await oauth2Client.refreshAccessToken();
      fs.writeFileSync(TOKEN_FILE, JSON.stringify(credentials, null, 2));
      oauth2Client.setCredentials(credentials);
    }
    return oauth2Client;
  }

  // First time — manual code flow (works with any redirect URI)
  const authUrl = oauth2Client.generateAuthUrl({ access_type: 'offline', scope: SCOPES });

  console.log('\n🔐 Step 1 — Open this URL in your browser:\n');
  console.log('  ' + authUrl);
  console.log('\n🔐 Step 2 — Approve access.');
  console.log('   Your browser will show an error page (that\'s OK).');
  console.log('   Copy the FULL URL from your browser\'s address bar and paste it below.\n');

  const input = await ask('Paste the redirect URL here: ');

  // Accept either full redirect URL or just the bare code
  let code;
  try {
    const u = new URL(input);
    code = u.searchParams.get('code') || input;
  } catch {
    code = input;
  }

  const { tokens } = await oauth2Client.getToken(code);
  oauth2Client.setCredentials(tokens);
  fs.mkdirSync(path.dirname(TOKEN_FILE), { recursive: true });
  fs.writeFileSync(TOKEN_FILE, JSON.stringify(tokens, null, 2));
  console.log('\n✅ Authorized! Token saved.\n');
  return oauth2Client;
}

// ── Build MIME email with attachment ──────────────────────────────────────────
function buildEmail(to, toName, subject, bodyText, attachmentPath) {
  const boundary = `----=_Part_${Date.now()}`;
  const filename  = path.basename(attachmentPath);
  const fileData  = fs.readFileSync(attachmentPath).toString('base64');

  const mime = [
    `From: ${SENDER_NAME} <${SENDER_EMAIL}>`,
    `To: ${toName} <${to}>`,
    `Subject: ${subject}`,
    `MIME-Version: 1.0`,
    `Content-Type: multipart/mixed; boundary="${boundary}"`,
    ``,
    `--${boundary}`,
    `Content-Type: text/plain; charset=UTF-8`,
    `Content-Transfer-Encoding: quoted-printable`,
    ``,
    bodyText,
    ``,
    `--${boundary}`,
    `Content-Type: application/pdf; name="${filename}"`,
    `Content-Transfer-Encoding: base64`,
    `Content-Disposition: attachment; filename="${filename}"`,
    ``,
    fileData,
    `--${boundary}--`,
  ].join('\r\n');

  // Base64url encode
  return Buffer.from(mime).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

// ── Send via Gmail API ────────────────────────────────────────────────────────
async function sendEmail(gmail, to, toName, subject, body, attachmentPath) {
  const raw = buildEmail(to, toName, subject, body, attachmentPath);
  await gmail.users.messages.send({ userId: 'me', requestBody: { raw } });
}

// ── Main ──────────────────────────────────────────────────────────────────────
(async () => {
  // Load contacts that have an email in their post snippet
  const rows = parseCSV(fs.readFileSync(CSV_FILE, 'utf8'));
  const header     = rows[0];
  const nameIdx    = header.indexOf('Name');
  const snippetIdx = header.indexOf('Post Snippet');
  const msgIdx     = header.indexOf('Personal Message');

  const contacts = rows.slice(1)
    .map(r => ({
      name:    r[nameIdx]?.trim() || '',
      snippet: r[snippetIdx] || '',
      message: r[msgIdx]?.trim() || '',
      email:   extractEmail(r[snippetIdx] || ''),
    }))
    .filter(c => c.email && c.message);

  if (!contacts.length) {
    console.log('⚠️  No contacts with both an email address and a personal message found in CSV.');
    process.exit(0);
  }

  console.log(`\n📧 Gmail Outreach — ${contacts.length} contacts with emails\n`);
  contacts.forEach(c => console.log(`   • ${c.name} → ${c.email}`));
  console.log('');

  // Auth
  const { client: oauth2Client } = loadCredentials();
  await authorize(oauth2Client);
  const gmail = google.gmail({ version: 'v1', auth: oauth2Client });

  const sent = loadSent();

  for (const contact of contacts) {
    if (sent.has(contact.email)) {
      console.log(`⏭  Skipping (already sent): ${contact.name} <${contact.email}>`);
      continue;
    }

    const firstName = getFirstName(contact.name);
    const subject   = `SDET-3 at Groupon — Exploring QA Opportunities (${firstName})`;
    const body      = contact.message + '\n\nBest regards,\nRohit Jain\nSDET-3 | Groupon\njrohit54@gmail.com';

    process.stdout.write(`📤 ${contact.name} <${contact.email}>... `);
    try {
      await sendEmail(gmail, contact.email, contact.name, subject, body, RESUME_PATH);
      console.log('✅ sent with resume');
      sent.add(contact.email);
      saveSent(sent);
      // Polite delay
      await new Promise(r => setTimeout(r, 2000));
    } catch (err) {
      console.log(`❌ ${err.message.slice(0, 80)}`);
    }
  }

  console.log('\n✅ Done\n');
})().catch(e => { console.error('FATAL:', e.message); process.exit(1); });
