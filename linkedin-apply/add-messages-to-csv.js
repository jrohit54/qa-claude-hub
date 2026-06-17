const fs = require('fs');
const path = require('path');

const INPUT = './data/hiring-posts/hiring-posts-2026-06-06.csv';
const OUTPUT = './data/hiring-posts/hiring-posts-2026-06-06.csv';

// Personal messages keyed by name
const MESSAGES = {
  'KRITIKA BANSAL': `Hi Kritika, I came across your post about the Network Switch SDK QA Engineer role in Bangalore. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in test automation (Playwright, Selenium, Java, Python). Would love to connect and explore if there are other QA/automation opportunities at your clients. Happy to share my profile!`,

  'Sonam Tripathy': `Hi Sonam, I saw your post hiring Automation Testers (E2E) with Cypress/Selenium/Appium. I'm a SDET-3 at Groupon — 10+ years in automation, strong hands-on with Playwright, Selenium, Java, Cypress, and Appium. Actively exploring with a 30-day notice. Would love to share my resume!`,

  'SHUBHRA SHOME': `Hi Shubhra, Your post about the Senior SDET/QA Automation Engineer (Python) role at Smart IMS caught my eye. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation — experienced in Python, Playwright, Selenium, Java, and CI/CD. Available in 30 days. Happy to connect and share my resume!`,

  'VISHAL PATIL': `Hi Vishal, Thanks for sharing the PriceLabs QA Engineer opening! I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation (Playwright, Selenium, Java, Cypress). The remote India role looks exciting — can you help me with the application or referral? I can join in 30 days.`,

  'AAKASH.V. JONATHAN': `Hi Aakash, I saw your Hiring Alert for QA Automation Engineer – Playwright! Perfect match — I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation, hands-on with Playwright (JS/TypeScript), Selenium, CI/CD, and SQL. On a 30-day notice. Can I share my resume with you?`,

  'Aishvarya .': `Hi Aishvarya, I came across your post about hiring a Mobile QA Engineer at GreedyGame. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in QA — including mobile testing with Appium on Android/iOS. Would love to connect and explore this role!`,

  'Sruthi Nair': `Hi Sruthi, I saw your post about hiring a QA Automation Engineer (Playwright) in Bangalore. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation — strong in Playwright. Could you share more details? Happy to send my resume!`,

  'Ganesh Thik': `Hi Ganesh, The QA AI Testing Engineer role at Dassault Systèmes looks really interesting! I'm Rohit Jain, SDET-3 at Groupon with 10+ years in test automation (Playwright, Selenium, Java). Very keen on AI-driven testing. Would love to connect and know more!`,

  'PayPay India': `Hi, I saw your post about hiring QA Engineers at PayPay India. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation — Appium, Selenium, Rest Assured, Playwright. Would love to apply! Could you share the application link or the right contact?`,

  'Sathyanarayana Goggi': `Hi Sathyanarayana, I saw your SDET opening for PAN India. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation — Python, Playwright, Selenium, CI/CD. 7+ years matches well. Available with 30-day notice. Can I share my resume?`,

  'Kanchan Hiwarekar Mone': `Hi Kanchan, I saw your post about PwC India's QA Automation Hiring Drive in Bangalore on June 13! I'm Rohit Jain, SDET-3 at Groupon — 8+ years Java/Selenium, Playwright, API testing. Would love to attend. Could you share the application link to register for a slot?`,

  'Ripandeep Kaur': `Hi Ripandeep, Your post about hiring a Senior QA Engineer for backend/Python automation caught my attention. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — Python automation, API testing, Linux environments, SQL. Available in 30 days. Would love to learn more!`,

  'Mayank Nema': `Hi Mayank, Thanks for sharing the PwC India openings! The QA Engineer (Playwright/TypeScript) role in Bangalore is a great fit. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — hands-on Playwright with TypeScript. Would love to apply through you!`,

  'Gokul Rajan': `Hi Gokul, I saw your post about PwC India hiring QA Engineers (Java/Selenium) in Bangalore. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — 8 years in Java and 4+ in Selenium. Would love to explore this opportunity. Can I share my resume?`,

  'Rahul Malhotra': `Hi Rahul, Your NTT DATA post about hiring Playwright Python AI QA Automation Engineers in Bangalore stood out. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — Playwright, Python, CI/CD. Very interested in the QA role. Can I share my resume?`,

  'SelvaKumar Rajendran': `Hi SelvaKumar, I saw your post about Saarthee hiring a Senior QA/SDET remotely in India. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — REST Assured, Playwright, CI/CD, Postman. Can join within 30 days. Would love to be considered!`,

  'TA SAI AAKANKSHA': `Hi, I saw your post about hiring an AI/QA Engineer in Bangalore. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in QA automation — Python, test frameworks, API testing. Excited about AI-driven testing. Would love to learn more about this role!`,

  'Santhosh Kumar Paida': `Hi Santhosh, I saw your post about the Payments Tosca Automation Tester opening. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation. Available within 30 days. Would love to connect and explore this opportunity!`,

  'Mahendran Mahesh R': `Hi Mahendran, Thanks for sharing the PwC QA Automation Hiring Drive on June 13 in Bangalore! I'm Rohit Jain, SDET-3 at Groupon — Java/Selenium (8+ yrs), Playwright, Python. Very keen to attend. Do you have the registration link?`,

  'Irfan Syed': `Hi Irfan, I saw your post about PwC India's in-person QA Automation hiring drive on June 13 in Bangalore. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — Selenium, Playwright, Java. Would love to attend. Could you share the registration link?`,

  'Anubhav Patel': `Hi Anubhav, I saw the post about Verto hiring Senior QA Engineers. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — strong in API testing, automation frameworks, and product environments. Would love to explore this opportunity!`,

  'Antara Das': `Hi Antara, I came across your post about hiring a QA Automation Engineer at Square Yards. I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation. Open to exploring remote/hybrid arrangements. Would love to connect!`,

  'Poonam Patnaik': `Hi Poonam, I saw your SDET opening at Electrolux for immediate joiners! I'm Rohit Jain, SDET-3 at Groupon with 10+ years — Python, JavaScript, automation frameworks. I can join within 30 days. Would love to be considered! Can I send you my resume?`,

  'Dhanapati Naorem': `Hi Dhanapati, I saw your post about PwC India's QA Automation hiring drive on June 13 in Bangalore. I'm Rohit Jain, SDET-3 at Groupon — Java/Selenium (8+ yrs), Python Automation, Playwright. Very keen to attend. Could you share the registration link?`,

  'Krishpi .': `Hi Krishpi, I came across your post about the Senior Test Engineer contract role (remote India, 7+ yrs). I'm Rohit Jain, SDET-3 at Groupon with 10+ years in automation and functional testing. Open to contract roles. Would love to know more!`,

  'Raj Bandi': `Hi Raj, I saw your post about the Senior Cypress QA role in Hyderabad. I'm Rohit Jain, SDET-3 at Groupon with 10+ years — including Cypress automation and healthcare domain knowledge. Would love to learn more about this opportunity!`,
};

function parseCSV(content) {
  const rows = [];
  const lines = content.split('\n');
  for (const line of lines) {
    if (!line.trim()) continue;
    const cols = [];
    let current = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        if (inQuotes && line[i + 1] === '"') { current += '"'; i++; }
        else inQuotes = !inQuotes;
      } else if (ch === ',' && !inQuotes) {
        cols.push(current); current = '';
      } else {
        current += ch;
      }
    }
    cols.push(current);
    rows.push(cols);
  }
  return rows;
}

function escapeCSV(val) {
  return `"${String(val || '').replace(/"/g, '""')}"`;
}

const content = fs.readFileSync(INPUT, 'utf8');
const rows = parseCSV(content);

const header = rows[0];
header.push('Personal Message');

const output = [header.map(escapeCSV).join(',')];
let withMessage = 0, skipped = 0;

for (const row of rows.slice(1)) {
  const name = row[0] || '';
  const message = MESSAGES[name] || '';
  if (!message) skipped++;
  else withMessage++;
  row.push(message);
  output.push(row.map(escapeCSV).join(','));
}

fs.writeFileSync(OUTPUT, output.join('\n'));
console.log(`✅ Done. ${withMessage} messages added, ${skipped} rows without message (irrelevant roles).`);
console.log(`📄 Saved → ${OUTPUT}`);
