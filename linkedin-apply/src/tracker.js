const fs = require('fs');
const path = require('path');

const DEFAULT_APPLIED = path.join(__dirname, '../data/applied-jobs.json');
const DEFAULT_FLAGGED = path.join(__dirname, '../data/flagged-jobs.csv');

class Tracker {
  constructor({ appliedFile = DEFAULT_APPLIED, flaggedFile = DEFAULT_FLAGGED } = {}) {
    this.appliedFile = appliedFile;
    this.flaggedFile = flaggedFile;
    this.jobs = this._load();
  }

  _load() {
    if (!fs.existsSync(this.appliedFile)) return [];
    try {
      return JSON.parse(fs.readFileSync(this.appliedFile, 'utf8'));
    } catch {
      const backup = this.appliedFile + '.backup.' + Date.now();
      fs.copyFileSync(this.appliedFile, backup);
      console.warn(`⚠️  applied-jobs.json was corrupt — backed up to ${path.basename(backup)}`);
      return [];
    }
  }

  hasApplied(jobId) {
    return this.jobs.some(j => j.jobId === jobId && j.status === 'applied');
  }

  record(job, status, score, reason) {
    if (!job?.jobId || !job?.title || !job?.url) {
      throw new Error('job must have jobId, title, and url');
    }
    const entry = {
      jobId: job.jobId,
      title: job.title,
      company: job.company,
      url: job.url,
      status,
      score,
      reason,
      date: new Date().toISOString().split('T')[0],
    };
    this.jobs.push(entry);
    fs.writeFileSync(this.appliedFile, JSON.stringify(this.jobs, null, 2));
    if (status === 'flagged') this._appendCSV(entry);
  }

  _appendCSV(entry) {
    const isNew = !fs.existsSync(this.flaggedFile);
    const cols = ['jobId', 'title', 'company', 'url', 'score', 'reason', 'date'];
    const line = cols
      .map(k => `"${String(entry[k] ?? '').replace(/"/g, '""').replace(/\n/g, ' ')}"`)
      .join(',');
    if (isNew) {
      fs.writeFileSync(this.flaggedFile, cols.join(',') + '\n' + line + '\n');
    } else {
      fs.appendFileSync(this.flaggedFile, line + '\n');
    }
  }
}

module.exports = Tracker;
