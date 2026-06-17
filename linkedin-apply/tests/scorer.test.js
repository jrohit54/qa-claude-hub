jest.mock('@anthropic-ai/sdk');
const Anthropic = require('@anthropic-ai/sdk');
const { scoreJob } = require('../src/scorer');

const mockJob = {
  jobId: '123',
  title: 'SDET-3',
  company: 'Flipkart',
  location: 'Bangalore',
  description: 'We need an automation engineer with Playwright and Java experience for our quality team.',
};
const mockResume = 'Rohit Jain, SDET-3 at Groupon, 10+ years experience in Playwright, Selenium, Java.';
const mockProfile = {
  search: { scoreThresholds: { apply: 7, flag: 4 } },
  claude: { scoringModel: 'claude-haiku-4-5-20251001' },
};

let mockCreate;

beforeEach(() => {
  mockCreate = jest.fn();
  Anthropic.mockImplementation(() => ({
    messages: { create: mockCreate },
  }));
  process.env.ANTHROPIC_API_KEY = 'test-key';
});

afterEach(() => {
  jest.clearAllMocks();
});

test('returns apply decision for score >= 7', async () => {
  mockCreate.mockResolvedValue({
    content: [{ text: '{"score": 8.5, "decision": "apply", "reason": "Strong Playwright match"}' }],
  });
  const result = await scoreJob(mockJob, mockResume, mockProfile);
  expect(result.decision).toBe('apply');
  expect(result.score).toBe(8.5);
  expect(result.reason).toBe('Strong Playwright match');
});

test('returns flag decision for score 4-6', async () => {
  mockCreate.mockResolvedValue({
    content: [{ text: '{"score": 5.5, "decision": "flag", "reason": "Unclear seniority level"}' }],
  });
  const result = await scoreJob(mockJob, mockResume, mockProfile);
  expect(result.decision).toBe('flag');
  expect(result.score).toBe(5.5);
});

test('returns skip decision for score < 4', async () => {
  mockCreate.mockResolvedValue({
    content: [{ text: '{"score": 2.0, "decision": "skip", "reason": "Junior role, manual QA only"}' }],
  });
  const result = await scoreJob(mockJob, mockResume, mockProfile);
  expect(result.decision).toBe('skip');
});

test('returns flag on Claude API error (never auto-skip)', async () => {
  mockCreate.mockRejectedValue(new Error('Network timeout'));
  const result = await scoreJob(mockJob, mockResume, mockProfile);
  expect(result.decision).toBe('flag');
  expect(result.reason).toContain('Claude API error');
});

test('returns flag when Claude returns malformed JSON', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'not json at all' }] });
  const result = await scoreJob(mockJob, mockResume, mockProfile);
  expect(result.decision).toBe('flag');
});

test('returns flag when Claude returns invalid decision value', async () => {
  mockCreate.mockResolvedValue({
    content: [{ text: '{"score": 8, "decision": "approve", "reason": "Good"}' }],
  });
  const result = await scoreJob(mockJob, mockResume, mockProfile);
  expect(result.decision).toBe('flag');
});

test('calls Claude with correct model from profile', async () => {
  mockCreate.mockResolvedValue({
    content: [{ text: '{"score": 8, "decision": "apply", "reason": "Good fit"}' }],
  });
  await scoreJob(mockJob, mockResume, mockProfile);
  expect(mockCreate).toHaveBeenCalledWith(
    expect.objectContaining({ model: 'claude-haiku-4-5-20251001' })
  );
});
