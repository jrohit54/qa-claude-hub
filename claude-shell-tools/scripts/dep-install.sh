#!/usr/bin/env bash
# Install dependencies for claude-shell-tools.
# Usage: dep-install.sh dep1 [dep2 ...]
# Detects macOS (brew) vs Linux (apt/apt-get). tldr is always installed via npm.

if [[ $# -eq 0 ]]; then
  echo "Usage: dep-install.sh dep1 [dep2 ...]"
  exit 1
fi

OS="$(uname -s)"
has_error=0

_install_pkg() {
  local pkg="$1"
  if [[ "$OS" == "Darwin" ]]; then
    if ! command -v brew &>/dev/null; then
      echo "ERROR: Homebrew not found. Install from https://brew.sh then re-run /claude-shell-tools:setup"
      return 1
    fi
    brew install "$pkg" || return 1
  elif [[ "$OS" == "Linux" ]]; then
    local apt_cmd
    if command -v apt-get &>/dev/null; then
      apt_cmd="apt-get"
    elif command -v apt &>/dev/null; then
      apt_cmd="apt"
    else
      echo "ERROR: apt-get not found on this Linux distro. Please install '$pkg' manually."
      return 1
    fi
    case "$pkg" in
      tput) pkg="ncurses-bin" ;;
    esac
    echo "Installing $pkg via $apt_cmd (may prompt for password)..."
    sudo "$apt_cmd" install -y "$pkg" || return 1
  else
    echo "ERROR: Unsupported OS '$OS'. Please install '$pkg' manually."
    return 1
  fi
}

for dep in "$@"; do
  case "$dep" in
    tldr)
      if command -v npm &>/dev/null; then
        echo "Installing tldr via npm..."
        npm install -g tldr || has_error=1
      else
        echo "INFO: npm not found — install tldr manually: npm install -g tldr"
        echo "      (or install Node.js first: https://nodejs.org)"
      fi
      ;;
    *)
      if command -v "$dep" &>/dev/null; then
        echo "$dep already installed, skipping."
      else
        _install_pkg "$dep" || has_error=1
      fi
      ;;
  esac
done

exit $has_error
