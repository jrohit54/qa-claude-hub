const Groq = require('groq-sdk');

const groq = new Groq({ apiKey: process.env.GROQ_API_KEY });

// Titles that indicate a hiring decision-maker or recruiter
const HIRING_TITLES = [
  'engineering manager', 'qa manager', 'quality manager',
  'head of qa', 'head of quality', 'head of engineering',
  'director of qa', 'director of quality', 'director of engineering',
  'vp engineering', 'vp of qa', 'vp quality',
  'sdet lead', 'qa lead', 'test lead', 'automation lead',
  'recruiter', 'talent acquisition', 'technical recruiter',
  'hiring manager', 'people partner', 'hr manager',
];

function isHiringTitle(title) {
  const t = (title || '').toLowerCase();
  return HIRING_TITLES.some(ht => t.includes(ht));
}

async function searchPeople(page, query, maxResults = 15) {
  const url = `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(query)}&origin=GLOBAL_SEARCH_HEADER`;
  await page.goto(url, { waitUntil: 'load', timeout: 30000 });
  await page.waitForLoadState('networkidle', { timeout: 8000 }).catch(() => {});
  await new Promise(r => setTimeout(r, 2500));

  return await page.evaluate((max) => {
    // LinkedIn uses hashed CSS classes — use URL-based dedup on /in/ links instead
    const seenUrls = new Set();
    const byUrl = {};

    document.querySelectorAll('a[href*="/in/"]').forEach(link => {
      const href = link.href.split('?')[0];
      if (!href.includes('/in/') || href.includes('/search/') || href.endsWith('/in/')) return;
      if (!byUrl[href]) byUrl[href] = [];
      byUrl[href].push(link);
    });

    const results = [];
    for (const [profileUrl, links] of Object.entries(byUrl)) {
      if (results.length >= max) break;

      // Pick the link with the most text (often contains name + partial title)
      const best = links.sort((a, b) =>
        (b.textContent || '').length - (a.textContent || '').length
      )[0];

      const rawText = (best.textContent || '').replace(/\s+/g, ' ').trim();
      if (!rawText || rawText.toLowerCase().includes('linkedin member')) continue;

      // Parse name: text before "•" or connection degree marker
      let name = rawText.split(/\s*[•·]\s*/)[0].trim();
      // Remove trailing degree indicator like "2nd", "3rd"
      name = name.replace(/\s+\d(?:st|nd|rd|th)\s*$/, '').trim();
      if (!name || name.length < 2) continue;

      // Climb up DOM to find title in a sibling/parent text block
      let title = '';
      let container = best.parentElement;
      for (let i = 0; i < 6 && container; i++) {
        const full = (container.textContent || '').replace(/\s+/g, ' ').trim();
        const idx = full.indexOf(name);
        if (idx !== -1) {
          const after = full.substring(idx + name.length).replace(/^\s*[•·]\s*\d\w*\s*/, '').trim();
          if (after.length > 10 && after.length < 200) {
            title = after.slice(0, 120);
            break;
          }
        }
        container = container.parentElement;
      }

      results.push({ name, title, location: '', url: profileUrl });
    }

    return results;
  }, maxResults).catch(() => []);
}

async function generateOutreachMessage(person, query, profile) {
  const prompt = `Write a short LinkedIn connection request (under 280 chars) from ${profile.profile.name} to ${person.name} (${person.title || 'hiring manager'}).

${profile.profile.name}'s background: ${profile.profile.currentTitle} with ${profile.profile.totalExperienceYears} SDET/QA experience.
Context: Found ${person.name} while searching for "${query}" hiring contacts.

Rules:
- Sound like a human, not a bot
- One specific reason to connect (role match or expertise)
- One ask only
- No emojis, no "I hope this finds you well"
- Return ONLY the message text`;

  try {
    const res = await groq.chat.completions.create({
      model: 'llama-3.1-8b-instant',
      max_tokens: 100,
      messages: [{ role: 'user', content: prompt }],
    });
    return (res.choices[0]?.message?.content || '').trim().replace(/^["']|["']$/g, '');
  } catch {
    return `Hi ${person.name}, I came across your profile while exploring QA/SDET opportunities. With ${profile.profile.totalExperienceYears} of test automation experience, I'd love to connect and explore potential fits at your org.`;
  }
}

module.exports = { searchPeople, generateOutreachMessage, isHiringTitle };
