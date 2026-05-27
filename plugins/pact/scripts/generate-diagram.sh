#!/usr/bin/env bash
# Generate nirvana-flow.png from nirvana-flow.mmd
#
# Uses @mermaid-js/mermaid-cli (mmdc) via npx — no global install required.
# On WSL2, mmdc requires Chromium. If it fails with a Puppeteer/Chrome error,
# use the no-install alternatives below.
#
# No-install alternatives:
#   1. VS Code: install "Mermaid Preview" extension, open the .mmd file,
#      Ctrl+Shift+P → "Mermaid: Open Preview", then export as PNG
#   2. Browser: paste content at https://mermaid.live and export PNG to:
#      assets/nirvana-flow.png

set -euo pipefail

# Source nvm if available — ensures the Linux node/npx is used instead of
# any Windows binaries that may be in PATH on WSL2.
if [ -f "$HOME/.nvm/nvm.sh" ]; then
  # shellcheck source=/dev/null
  source "$HOME/.nvm/nvm.sh"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(dirname "$SCRIPT_DIR")"
INPUT="$PLUGIN_ROOT/assets/nirvana-flow.mmd"
OUTPUT="$PLUGIN_ROOT/assets/nirvana-flow.png"

# Resolve mmdc: prefer global binary, fall back to npx
if command -v mmdc &>/dev/null; then
  MMDC="mmdc"
elif npx --yes @mermaid-js/mermaid-cli --version &>/dev/null 2>&1; then
  MMDC="npx --yes @mermaid-js/mermaid-cli"
else
  echo "Could not find or run mmdc."
  echo ""
  echo "Try: npm install -g @mermaid-js/mermaid-cli"
  echo ""
  echo "No-install alternatives:"
  echo "  1. VS Code + 'Mermaid Preview' extension: open $INPUT and export"
  echo "  2. mermaid.live: paste the .mmd content and export as PNG to:"
  echo "       $OUTPUT"
  exit 1
fi

echo "Generating $OUTPUT ..."

$MMDC \
  -i "$INPUT" \
  -o "$OUTPUT" \
  --width 2400 \
  --backgroundColor white

echo "Done: $OUTPUT"
echo ""
echo "Next: commit assets/nirvana-flow.png alongside assets/nirvana-flow.mmd"
echo "      and update knowledge/yourcompany-context/nirvana-flow.md if the flow changed."
