#!/usr/bin/env bash
# Dependency checker for claude-shell-tools.
# Outputs: "MISSING_REQUIRED <dep>" or "MISSING_OPTIONAL <dep>" per missing item.
# Exit 0 = all required deps present. Exit 1 = at least one required dep missing.

has_missing=0

# Required: without these the tools don't work at all
for dep in fzf python3 less tput jq; do
  if ! command -v "$dep" &>/dev/null; then
    echo "MISSING_REQUIRED $dep"
    has_missing=1
  fi
done

# Optional: used by claude-explain for better docs; graceful degradation without it
if ! command -v tldr &>/dev/null; then
  echo "MISSING_OPTIONAL tldr"
fi

exit $has_missing
