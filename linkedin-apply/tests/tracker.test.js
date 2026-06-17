const fs = require('fs');
const os = require('os');
const path = require('path');

// Tracker accepts { appliedFile, flaggedFile } for testability
const Tracker = require('../src/tracker');

let tmpDir;
let tracker;
let appliedFile;
let flaggedFile;

beforeEach(() => {
  tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'tracker-test-'));
  appliedFile = path.join(tmpDir, 'applied-jobs.json');
  flaggedFile = path.join(tmpDir, 'flagged-jobs.csv');
  tracker = new Tracker({ appliedFile, flaggedFile });
});

afterEach(() => {
  fs.rmSync(tmpDir, { recursive: true, force: true });
});

const mockJob = { jobId: '12345', title: 'SDET-3', company: 'Acme', url: 'https://linkedin.com/jobs/view/12345' };

test('hasApplied returns false for unknown job', () => {
  expect(tracker.hasApplied('12345')).toBe(false);
});

test('hasApplied returns true after recording applied job', () => {
  tracker.record(mockJob, 'applied', 8.5, 'Great match');
  expect(tracker.hasApplied('12345')).toBe(true);
});

test('record persists entry to JSON file', () => {
  tracker.record(mockJob, 'applied', 8.5, 'Great match');
  const saved = JSON.parse(fs.readFileSync(appliedFile, 'utf8'));
  expect(saved).toHaveLength(1);
  expect(saved[0].jobId).toBe('12345');
  expect(saved[0].status).toBe('applied');
  expect(saved[0].score).toBe(8.5);
  expect(saved[0].company).toBe('Acme');
});

test('record writes flagged jobs to CSV with header', () => {
  tracker.record(mockJob, 'flagged', 5.0, 'Unclear remote policy');
  const csv = fs.readFileSync(flaggedFile, 'utf8');
  expect(csv).toContain('jobId,title,company');
  expect(csv).toContain('SDET-3');
  expect(csv).toContain('Unclear remote policy');
});

test('CSV header only written once for multiple flagged jobs', () => {
  const job2 = { ...mockJob, jobId: '99999', title: 'QA Lead' };
  tracker.record(mockJob, 'flagged', 5.0, 'Reason A');
  tracker.record(job2, 'flagged', 4.5, 'Reason B');
  const csv = fs.readFileSync(flaggedFile, 'utf8');
  const headerCount = (csv.match(/jobId,title/g) || []).length;
  expect(headerCount).toBe(1);
});

test('does not write CSV for applied or skipped jobs', () => {
  tracker.record(mockJob, 'applied', 8.5, 'Good match');
  tracker.record({ ...mockJob, jobId: '22222' }, 'skipped', 2.0, 'Junior role');
  expect(fs.existsSync(flaggedFile)).toBe(false);
});

test('new Tracker instance loads existing applied-jobs.json', () => {
  fs.writeFileSync(appliedFile, JSON.stringify([{ jobId: '55555' }]));
  const t2 = new Tracker({ appliedFile, flaggedFile });
  expect(t2.hasApplied('55555')).toBe(true);
});

test('recovers from corrupt JSON by backing up and starting fresh', () => {
  fs.writeFileSync(appliedFile, 'not valid json {{{');
  expect(() => new Tracker({ appliedFile, flaggedFile })).not.toThrow();
  const t2 = new Tracker({ appliedFile, flaggedFile });
  expect(t2.hasApplied('any')).toBe(false);
});

test('record entry includes today date', () => {
  tracker.record(mockJob, 'applied', 8.5, 'Match');
  const saved = JSON.parse(fs.readFileSync(appliedFile, 'utf8'));
  expect(saved[0].date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
});

test('CSV escapes newlines in reason field', () => {
  tracker.record(mockJob, 'flagged', 5.0, 'Reason\nwith newline');
  const csv = fs.readFileSync(flaggedFile, 'utf8');
  const lines = csv.trim().split('\n');
  expect(lines).toHaveLength(2); // header + 1 data row
});

test('record throws when job is missing required fields', () => {
  expect(() => tracker.record({}, 'applied', 8.5, 'Match')).toThrow('job must have jobId');
  expect(() => tracker.record({ jobId: '1' }, 'applied', 8.5, 'Match')).toThrow();
  expect(() => tracker.record({ jobId: '1', title: 'Test' }, 'applied', 8.5, 'Match')).toThrow();
  expect(() => tracker.record({ jobId: '1', title: 'Test', company: 'Acme' }, 'applied', 8.5, 'Match')).toThrow();
});
