#!/bin/bash
# Daily LinkedIn auto-apply script — runs at 8 AM via cron

DIR="/Users/rohjain/Documents/workplace/claude-hub/linkedin-apply"
NODE="/Users/rohjain/.nvm/versions/node/v22.21.1/bin/node"
LOG_DIR="$DIR/data/logs"
LOG_FILE="$LOG_DIR/apply-$(date +%Y-%m-%d).log"

mkdir -p "$LOG_DIR"

echo "" >> "$LOG_FILE"
echo "=== Run started: $(date) ===" >> "$LOG_FILE"

cd "$DIR"

echo "" >> "$LOG_FILE"
echo "--- Phase 1: Auto Apply ---" >> "$LOG_FILE"
"$NODE" apply.js --max 10 --timeout 60 >> "$LOG_FILE" 2>&1

echo "" >> "$LOG_FILE"
echo "--- Phase 2: Find Recruiters ---" >> "$LOG_FILE"
"$NODE" find-recruiters.js >> "$LOG_FILE" 2>&1

echo "=== Run ended: $(date) ===" >> "$LOG_FILE"
