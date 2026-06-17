jest.mock('@anthropic-ai/sdk');
const Anthropic = require('@anthropic-ai/sdk');
const { tailorResume } = require('../src/resume-tailor');

const baseResume = 'Rohit Jain, SDET-3 at Groupon, 10+ years experience in Playwright, Selenium, Java.';
const mockJob = {
  title: 'QA Lead',
  company: 'Swiggy',
  description: 'Looking for a QA Lead with Playwright and team management experience.',
};
const mockProfile = { claude: { scoringModel: 'claude-haiku-4-5-20251001' } };

let mockCreate;

beforeEach(() => {
  mockCreate = jest.fn();
  Anthropic.mockImplementation(() => ({ messages: { create: mockCreate } }));
  process.env.ANTHROPIC_API_KEY = 'test-key';
});

afterEach(() => { jest.clearAllMocks(); });

test('returns tailored text from Claude response', async () => {
  const tailored = 'Rohit Jain, QA Lead candidate, strong in Playwright and team leadership.';
  mockCreate.mockResolvedValue({ content: [{ text: tailored }] });
  const result = await tailorResume(baseResume, mockJob, mockProfile);
  expect(result).toBe(tailored);
});

test('returns base resume unchanged on Claude API error', async () => {
  mockCreate.mockRejectedValue(new Error('API timeout'));
  const result = await tailorResume(baseResume, mockJob, mockProfile);
  expect(result).toBe(baseResume);
});

test('calls Claude with correct model from profile', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'tailored' }] });
  await tailorResume(baseResume, mockJob, mockProfile);
  expect(mockCreate).toHaveBeenCalledWith(
    expect.objectContaining({ model: 'claude-haiku-4-5-20251001' })
  );
});

test('includes job title and company in user prompt', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'tailored' }] });
  await tailorResume(baseResume, mockJob, mockProfile);
  const call = mockCreate.mock.calls[0][0];
  const textParts = call.messages[0].content.map(p => p.text).join(' ');
  expect(textParts).toContain('QA Lead');
  expect(textParts).toContain('Swiggy');
});

test('returns a non-empty string', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'tailored resume text' }] });
  const result = await tailorResume(baseResume, mockJob, mockProfile);
  expect(typeof result).toBe('string');
  expect(result.length).toBeGreaterThan(0);
});

test('system prompt forbids fabrication', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'tailored' }] });
  await tailorResume(baseResume, mockJob, mockProfile);
  const call = mockCreate.mock.calls[0][0];
  expect(call.system.toLowerCase()).toContain('fabricat');
});

test('applies cache_control ephemeral to base resume block', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'tailored' }] });
  await tailorResume(baseResume, mockJob, mockProfile);
  const call = mockCreate.mock.calls[0][0];
  expect(call.messages[0].content[0].cache_control).toEqual({ type: 'ephemeral' });
});

test('calls Claude with max_tokens 2000', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'tailored' }] });
  await tailorResume(baseResume, mockJob, mockProfile);
  expect(mockCreate).toHaveBeenCalledWith(
    expect.objectContaining({ max_tokens: 2000 })
  );
});

test('sends base resume and job details as two separate content blocks', async () => {
  mockCreate.mockResolvedValue({ content: [{ text: 'tailored' }] });
  await tailorResume(baseResume, mockJob, mockProfile);
  const call = mockCreate.mock.calls[0][0];
  expect(call.messages[0].content).toHaveLength(2);
  expect(call.messages[0].content[0].text).toContain('Base Resume');
  expect(call.messages[0].content[1].text).toContain('QA Lead');
});

test('returns base resume when Claude returns empty content', async () => {
  mockCreate.mockResolvedValue({ content: [] });
  const result = await tailorResume(baseResume, mockJob, mockProfile);
  expect(result).toBe(baseResume);
});
