const Groq = require('groq-sdk');

const CONFIG_MATCHERS = [
  // CTC / Salary
  { keys: ['notice period', 'noticeperiod', 'notice'], field: p => p.profile.noticePeriod },
  { keys: ['expected ctc', 'expected salary', 'expectedctc', 'expected compensation', 'expected package'], field: p => p.profile.expectedCTC },
  { keys: ['current ctc', 'current salary', 'currentctc', 'current package'], field: p => p.profile.currentCTC },
  // Current role / company / location
  { keys: ['current company', 'current employer', 'current organization', 'employer name'], field: p => p.profile.currentCompany },
  { keys: ['current title', 'current role', 'current designation', 'job title'], field: p => p.profile.currentTitle },
  { keys: ['current city', 'current location', 'city', 'location'], field: p => p.profile.currentCity },
  // Contact / profile
  { keys: ['linkedin', 'linkedin url', 'linkedin profile'], field: p => p.profile.linkedinUrl },
  { keys: ['phone', 'mobile', 'contact number'], field: p => p.profile.phone },
  // Specific skill matchers BEFORE general "years of experience" (specificity matters)
  { keys: ['appium'], field: p => p.answers.yearsOfExperience.appium },
  { keys: ['cypress'], field: p => p.answers.yearsOfExperience.cypress },
  { keys: ['rest assured', 'restassured', 'rest-assured'], field: p => p.answers.yearsOfExperience.restAssured },
  { keys: ['testng', 'test ng'], field: p => p.answers.yearsOfExperience.testng },
  { keys: ['cucumber', 'bdd', 'gherkin'], field: p => p.answers.yearsOfExperience.cucumber },
  { keys: ['jenkins', 'ci/cd', 'ci cd', 'continuous integration'], field: p => p.answers.yearsOfExperience.jenkins },
  { keys: ['docker', 'containerization'], field: p => p.answers.yearsOfExperience.docker },
  { keys: ['git', 'version control', 'github', 'gitlab', 'bitbucket'], field: p => p.answers.yearsOfExperience.git },
  { keys: ['jira', 'atlassian'], field: p => p.answers.yearsOfExperience.jira },
  { keys: ['sql', 'database', 'mysql', 'postgresql'], field: p => p.answers.yearsOfExperience.sql },
  { keys: ['api testing', 'api test', 'rest api', 'web services'], field: p => p.answers.yearsOfExperience.api },
  { keys: ['javascript', 'js experience', 'node.js'], field: p => p.answers.yearsOfExperience.javascript },
  { keys: ['playwright'], field: p => p.answers.yearsOfExperience.playwright },
  { keys: ['selenium'], field: p => p.answers.yearsOfExperience.selenium },
  { keys: ['java'], field: p => p.answers.yearsOfExperience.java },
  { keys: ['python'], field: p => p.answers.yearsOfExperience.python },
  // General experience matchers after specific skills
  { keys: ['total experience', 'overall experience', 'total years'], field: p => p.profile.totalExperienceYears },
  { keys: ['years of experience', 'how many years'], field: p => p.profile.totalExperienceYears },
  // Education
  { keys: ['highest degree', 'highest qualification', 'education level', 'highest education', 'degree'], field: p => p.profile.highestDegree },
  { keys: ['university', 'college', 'institution', 'school'], field: p => p.profile.university },
  { keys: ['graduation year', 'year of graduation', 'passing year', 'pass out year'], field: p => p.profile.graduationYear },
  // Authorization / relocation / work style
  { keys: ['work authorization', 'legally authorized', 'right to work', 'work permit'], field: p => p.profile.workAuthorization },
  { keys: ['willing to relocate', 'open to relocation', 'relocation'], field: p => String(p.profile.willingToRelocate) },
  { keys: ['home', 'wfh', 'remotely', 'remote'], field: p => String(p.answers.remoteReady) },
  { keys: ['immediate joiner', 'immediate joining', 'join immediately', 'immediate availability'], field: p => String(p.answers.immediateJoiner) },
  // Diversity / compliance
  { keys: ['gender'], field: p => p.profile.gender },
  { keys: ['veteran', 'military'], field: p => p.profile.veteranStatus },
  { keys: ['disability', 'disabled'], field: p => p.profile.disability },
];

async function resolveAnswer(questionText, questionType, job, profile, resumeText) {
  const lower = questionText.toLowerCase();

  // Stage 1: config lookup via substring match
  for (const matcher of CONFIG_MATCHERS) {
    if (matcher.keys.some(k => lower.includes(k))) {
      const answer = matcher.field(profile);
      if (answer !== undefined && answer !== '') {
        return { answer: String(answer).trim(), source: 'config' };
      }
    }
  }

  // Stage 2: Groq fallback
  const groq = new Groq({ apiKey: process.env.GROQ_API_KEY });

  try {
    const completion = await groq.chat.completions.create({
      model: profile.groq.questionModel,
      max_tokens: 120,
      messages: [
        { role: 'system', content: 'Answer this job application screening question professionally and concisely in 1-2 sentences. If you cannot answer confidently from the resume provided, reply with exactly: UNSURE' },
        { role: 'user', content: `Resume: ${resumeText}\nJob: ${job.title} at ${job.company}\nQuestion: ${questionText}` },
      ],
    });
    const answer = completion.choices[0]?.message?.content?.trim() || 'UNSURE';
    if (answer.toUpperCase() === 'UNSURE') return { unsure: true, source: 'groq' };
    return { answer, source: 'groq' };
  } catch {
    return { unsure: true, source: 'groq-error' };
  }
}

module.exports = { resolveAnswer };
