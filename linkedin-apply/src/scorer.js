const Groq = require('groq-sdk');

function sanitize(str) {
  return (str || '').replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\n/g, ' ').replace(/\r/g, '');
}

async function scoreJob(job, resumeText, profile) {
  const { apply, flag } = profile.search.scoreThresholds;
  const groq = new Groq({ apiKey: process.env.GROQ_API_KEY });

  let completion;
  try {
    completion = await groq.chat.completions.create({
      model: profile.groq.scoringModel,
      max_tokens: 200,
      messages: [
        { role: 'system', content: 'You are a job fit evaluator. Be concise and decisive. Return JSON only — no markdown, no explanation.' },
        { role: 'user', content: `Resume:\n${resumeText}\n\nJob Title: ${sanitize(job.title)} at ${sanitize(job.company)}\nLocation: ${sanitize(job.location)}\nJob Description:\n${sanitize(job.description)}\n\nScore this job 0-10 for fit. Return:\n{"score": <number>, "decision": "<apply|flag|skip>", "reason": "<one sentence>"}\n\nRules:\n- score >= ${apply} → "apply"\n- score ${flag}-${apply - 1} → "flag"\n- score < ${flag} → "skip"` },
      ],
    });
  } catch {
    return { score: 0, decision: 'flag', reason: 'Groq API error — flagged for manual review' };
  }

  const raw = completion.choices[0]?.message?.content?.trim() || '';
  const clean = raw.replace(/^```(?:json)?\n?/, '').replace(/\n?```$/, '').trim();

  let result;
  try {
    result = JSON.parse(clean);
  } catch {
    return { score: 0, decision: 'flag', reason: 'Invalid JSON from Groq — flagged for manual review' };
  }

  if (typeof result.score !== 'number' || !['apply', 'flag', 'skip'].includes(result.decision)) {
    return { score: 0, decision: 'flag', reason: 'Invalid scoring response — flagged for manual review' };
  }

  return { score: result.score, decision: result.decision, reason: result.reason };
}

module.exports = { scoreJob };
