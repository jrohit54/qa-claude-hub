jest.mock('@anthropic-ai/sdk');
const Anthropic = require('@anthropic-ai/sdk');
const { resolveAnswer } = require('../src/question-handler');

const mockProfile = {
  profile: {
    noticePeriod: '30 days',
    expectedCTC: '35',
    currentCTC: '30',
    totalExperienceYears: '10+ years',
    workAuthorization: 'Indian Citizen',
    willingToRelocate: false,
  },
  answers: {
    yearsOfExperience: { selenium: '4', playwright: '2', java: '8', javascript: '4', python: '2' },
    remoteReady: true,
    immediateJoiner: true,
  },
  claude: { questionModel: 'claude-haiku-4-5-20251001' },
};
const mockJob = { title: 'SDET-3', company: 'Flipkart' };

let mockCreate;

beforeEach(() => {
  mockCreate = jest.fn();
  Anthropic.mockImplementation(() => ({
    messages: { create: mockCreate },
  }));
  process.env.ANTHROPIC_API_KEY = 'test-key';
});

afterEach(() => { jest.clearAllMocks(); });

test('resolves notice period from config', async () => {
  const result = await resolveAnswer('What is your notice period?', 'text', mockJob, mockProfile, '');
  expect(result.answer).toBe('30 days');
  expect(result.source).toBe('config');
  expect(mockCreate).not.toHaveBeenCalled();
});

test('resolves expected CTC from config', async () => {
  const result = await resolveAnswer('What is your expected CTC in LPA?', 'text', mockJob, mockProfile, '');
  expect(result.answer).toBe('35');
  expect(result.source).toBe('config');
});

test('resolves playwright years from config', async () => {
  const result = await resolveAnswer('Years of experience with Playwright?', 'text', mockJob, mockProfile, '');
  expect(result.answer).toBe('2');
  expect(result.source).toBe('config');
});

test('resolves selenium years from config', async () => {
  const result = await resolveAnswer('How many years of Selenium experience?', 'text', mockJob, mockProfile, '');
  expect(result.answer).toBe('4');
  expect(result.source).toBe('config');
});

test('resolves immediate joiner from config', async () => {
  const result = await resolveAnswer('Are you an immediate joiner?', 'radio', mockJob, mockProfile, '');
  expect(result.answer).toBe('true');
  expect(result.source).toBe('config');
});

test('resolves remote ready from config', async () => {
  const result = await resolveAnswer('Are you comfortable working from home?', 'radio', mockJob, mockProfile, '');
  expect(result.answer).toBe('true');
  expect(result.source).toBe('config');
});

test('falls back to Claude for unknown questions', async () => {
  mockCreate.mockResolvedValue({
    content: [{ text: 'I have strong experience with agile methodologies and sprint ceremonies.' }],
  });
  const result = await resolveAnswer('Describe your agile experience', 'text', mockJob, mockProfile, 'Resume text');
  expect(result.source).toBe('claude');
  expect(result.answer).toContain('agile');
  expect(mockCreate).toHaveBeenCalledTimes(1);
});

test('returns unsure flag when Claude responds UNSURE', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'UNSURE' }] });
  const result = await resolveAnswer('What is your bond period?', 'text', mockJob, mockProfile, '');
  expect(result.unsure).toBe(true);
  expect(result.source).toBe('claude');
});

test('returns unsure flag on Claude API error', async () => {
  mockCreate.mockRejectedValue(new Error('Rate limited'));
  const result = await resolveAnswer('Some unknown question', 'text', mockJob, mockProfile, '');
  expect(result.unsure).toBe(true);
  expect(result.source).toBe('claude-error');
});
