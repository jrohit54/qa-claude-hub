const Groq = require('groq-sdk');

async function tailorResume(baseResume, job, profile) {
  const groq = new Groq({ apiKey: process.env.GROQ_API_KEY });

  try {
    const completion = await groq.chat.completions.create({
      model: profile.groq.scoringModel,
      max_tokens: 2000,
      messages: [
        {
          role: 'system',
          content:
            'You are a professional resume writer. Tailor the given resume to better match the job description ' +
            'WITHOUT fabricating any experience, skills, or achievements. Only reorder, emphasise, and highlight ' +
            'existing content. Keep all facts 100% accurate. Return only the tailored resume text — no explanation, no commentary.',
        },
        {
          role: 'user',
          content: `Base Resume:\n${baseResume}\n\nJob Title: ${job.title} at ${job.company}\nJob Description:\n${job.description}\n\nReturn the tailored resume text only.`,
        },
      ],
    });
    return completion.choices[0]?.message?.content?.trim() || baseResume;
  } catch (err) {
    console.error('[resume-tailor] Groq API error, returning base resume:', err.message);
    return baseResume;
  }
}

module.exports = { tailorResume };
