#!/usr/bin/env zsh
# @desc: Show docs for commands Claude ran. Called from watch.zsh or standalone.
# @usage: claude-explain <command-string-or-word>

# Doc-type routing map: command → fetch strategy
typeset -A _CW_DOCS
_CW_DOCS=(
  # POSIX/GNU coreutils
  ls man   cp man   mv man   rm man   find man   grep man
  sed man  awk man  cut man  sort man uniq man   wc man
  head man tail man cat man  tee man  xargs man  chmod man
  chown man touch man mkdir man ln man tar man gzip man
  # Network/transfer
  curl man  wget man  ssh man  rsync man  nc man
  # Text/pager
  jq help  bat help  less man  more man
  # VCS
  git git  gh help
  # Containers
  docker docker
  # Node/Python
  node help  npm help  npx help  python3 man  pip help  pip3 help
  # Build/devops
  make man  tmux man  fzf help  rg help  fd help
)

# ---------------------------------------------------------------------------
# Dependency check — run once at source time
# ---------------------------------------------------------------------------
_cw_check_deps() {
  local ok=1

  # Required — without these nothing works
  if ! command -v less &>/dev/null; then
    printf "claude-watch: ERROR: 'less' not found\n"
    printf "  Used for: lets you scroll up and down through docs at your own\n"
    printf "            pace — without it, content floods the terminal all at\n"
    printf "            once with no way to navigate\n"
    printf "  Install: sudo -A apt install less\n"
    ok=0
  fi
  if ! command -v tput &>/dev/null; then
    printf "claude-watch: ERROR: 'tput' not found\n"
    printf "  Used for: switches the terminal to a full-screen doc view and\n"
    printf "            back — the same way man and vim take over the screen\n"
    printf "            and return you exactly where you were\n"
    printf "  Install: sudo -A apt install ncurses-bin\n"
    ok=0
  fi
  (( ok == 0 )) && return 1

  # man — recommended (fallback when tldr unavailable)
  if ! command -v man &>/dev/null; then
    printf "claude-watch: WARNING: 'man' not found\n"
    printf "  Used for: the complete reference for a command — every flag,\n"
    printf "            option, and edge case, straight from the authors\n"
    printf "  Without it: only --help output available, which varies by tool\n"
    printf "              and is often incomplete\n"
    printf "  Install: sudo -A apt install man-db\n"
  fi

  # tldr — optional but strongly recommended
  if ! command -v tldr &>/dev/null; then
    printf "claude-watch: INFO: 'tldr' not found\n"
    printf "  Used for: instead of reading walls of man page text, shows you\n"
    printf "            3-5 practical examples of the command in real use\n"
    printf "            (e.g. the most common ways people use grep day-to-day)\n"
    printf "  Without it: falls back to man pages — works, but more verbose\n"
    printf "  Install: npm install -g tldr\n"
  fi
}
_cw_check_deps

# ---------------------------------------------------------------------------
# _ce_parse_cmd — extract base command and optional subcommand
# Sets _ce_base and _ce_sub in the caller's scope
# ---------------------------------------------------------------------------
_ce_parse_cmd() {
  local raw="$*"

  # Take only the first segment (before pipe, &&, ;)
  raw="${raw%%|*}"
  raw="${raw%%&&*}"
  raw="${raw%%;*}"
  raw="${raw%%&}"

  # Strip leading variable assignments (FOO=bar cmd → cmd)
  while [[ "$raw" =~ ^[A-Z_][A-Z_0-9]*=[^[:space:]]*[[:space:]]+ ]]; do
    raw="${raw#*=[^[:space:]]* }"
    raw="${raw##[[:space:]]}"
  done

  # Strip sudo variants (sudo, sudo -A, sudo -u user)
  raw="${raw##sudo -[Au] [^ ]* }"
  raw="${raw##sudo -[Au] }"
  raw="${raw##sudo }"

  # Split into tokens (zsh word-splitting, respects quotes)
  local -a tokens=("${(z)raw}")
  # Strip path prefix from base command only (/usr/bin/grep → grep).
  # Must not apply to the full string — paths in arguments (e.g. find ~/git/foo/bar)
  # would otherwise clobber the base command with the last path component.
  _ce_base="${tokens[1]##*/}"

  # Subcommand: second token only if it doesn't start with -
  _ce_sub=""
  [[ ${#tokens[@]} -gt 1 && "${tokens[2]}" != -* ]] && _ce_sub="${tokens[2]}"
}

# ---------------------------------------------------------------------------
# _ce_parse_pipeline — split command on shell operators and parse each segment
# Sets globals: _ce_seg_texts, _ce_seg_bases, _ce_seg_subs (parallel arrays)
# Callers must NOT declare these as local — they must remain globals so
# _ce_build_output (called in a subshell) can read them.
# ---------------------------------------------------------------------------
_ce_parse_pipeline() {
  local raw="$*"

  # Normalise all shell chaining operators → unit separator (0x1F).
  # Order matters: && before & so && is fully consumed first;
  # || before | for the same reason.
  local normalized="$raw"
  normalized="${normalized//&&/$'\x1F'}"
  normalized="${normalized//||/$'\x1F'}"
  normalized="${normalized//|/$'\x1F'}"
  normalized="${normalized//;/$'\x1F'}"

  _ce_seg_texts=()
  _ce_seg_bases=()
  _ce_seg_subs=()

  local -a parts=("${(@s:$'\x1F':)normalized}")
  local seg
  for seg in $parts; do
    seg="${seg# }"  # trim one leading space (common after operator split)
    seg="${seg% }"  # trim one trailing space
    [[ -z "$seg" ]] && continue

    local _ce_base="" _ce_sub=""
    _ce_parse_cmd "$seg"

    _ce_seg_texts+=("$seg")
    _ce_seg_bases+=("$_ce_base")
    _ce_seg_subs+=("$_ce_sub")
  done
}

# ---------------------------------------------------------------------------
# _ce_build_output — assemble concatenated docs with pipeline headers
# Reads globals: _ce_seg_texts, _ce_seg_bases, _ce_seg_subs
# Prints assembled content to stdout (caller captures with $(...))
# ---------------------------------------------------------------------------
_ce_build_output() {
  local total=${#_ce_seg_texts[@]}
  local sep="━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

  if (( total >= 2 )); then
    printf "  \033[0;90mj/k scroll  ·  / search  ·  ] [ jump section  ·  q quit\033[0m\n\n"
  fi

  local i content
  for (( i = 1; i <= total; i++ )); do
    local seg_text="${_ce_seg_texts[$i]}"
    local base="${_ce_seg_bases[$i]}"
    local sub="${_ce_seg_subs[$i]}"

    if (( total >= 2 )); then
      printf "\033[0;90m%s\033[0m\n" "$sep"
      printf "\033[1;33m[%d/%d]\033[0m  \033[1;37m%s\033[0m\n" "$i" "$total" "$seg_text"
      printf "\033[0;90m%s\033[0m\n\n" "$sep"
    fi

    content=$(_ce_fetch_docs "$base" "$sub")

    if [[ -z "$content" ]]; then
      printf "\033[0;90m(no docs found for '%s')\033[0m\n" "$base"
    else
      printf '%s\n' "$content"
    fi

    (( i < total )) && printf '\n'
  done
}

# ---------------------------------------------------------------------------
# _ce_fetch_docs — return doc content on stdout
# ---------------------------------------------------------------------------
_ce_fetch_docs() {
  local base="$1" sub="$2"
  local doc_type="${_CW_DOCS[$base]:-man}"

  # Try tldr first — short, practical, with real examples
  # Filter [dotenv@...] lines: the npm tldr package prints dotenv noise to stdout
  if command -v tldr &>/dev/null; then
    local tldr_target="$base"
    [[ "$doc_type" == "git" && -n "$sub" ]] && tldr_target="git-$sub"
    [[ "$doc_type" == "docker" && -n "$sub" ]] && tldr_target="docker-$sub"
    local tldr_out
    tldr_out=$(tldr --color always "$tldr_target" 2>/dev/null | grep -v '^\[dotenv')
    if [[ -n "${tldr_out// /}" ]]; then
      printf '%s' "$tldr_out"
      return 0
    fi
  fi

  # Fallback by doc_type
  case "$doc_type" in
    git)
      if [[ -n "$sub" ]]; then
        local git_out
        git_out=$(MAN_KEEP_FORMATTING=1 man "git-$sub" 2>/dev/null)
        [[ -n "$git_out" ]] && { printf '%s' "$git_out"; return 0; }
      fi
      MAN_KEEP_FORMATTING=1 man git 2>/dev/null
      ;;
    docker)
      if [[ -n "$sub" ]]; then
        docker "$sub" --help 2>&1
        return
      fi
      docker --help 2>&1
      ;;
    help)
      "$base" --help 2>&1
      ;;
    man|*)
      local man_out
      man_out=$(MAN_KEEP_FORMATTING=1 man "$base" 2>/dev/null)
      if [[ -n "$man_out" ]]; then
        printf '%s' "$man_out"
      else
        "$base" --help 2>&1
      fi
      ;;
  esac
}

# ---------------------------------------------------------------------------
# _ce_display — render content in less via a tmpfile (avoids pipe rendering
# issues and gives less accurate %L total-line count for the status bar).
# For pipelines (2+ segments): compiles a lesskey file at runtime to bind
# ] and [ to jump between [N/M] section headers (bold yellow ANSI \e[1;33m).
# ---------------------------------------------------------------------------
_ce_display() {
  local content="$1"
  local tmpfile
  tmpfile=$(mktemp /tmp/claude-explain-XXXXXX)
  printf '%s\n' "$content" > "$tmpfile"
  if (( ${#_ce_seg_texts[@]} >= 2 )) && command -v lesskey &>/dev/null; then
    local lksrc lkbin
    lksrc=$(mktemp /tmp/claude-explain-lk-XXXXXX)
    lkbin=$(mktemp /tmp/claude-explain-lk-XXXXXX)
    printf '#command\n]\tforw-search\t\\e[1;33m\n[\tback-search\t\\e[1;33m\n' > "$lksrc"
    lesskey -o "$lkbin" "$lksrc" 2>/dev/null
    less -R -k "$lkbin" \
      -P "  j/k scroll · / search · ]/[ jump section · q quit  [line %l/%L]" \
      "$tmpfile"
    rm -f "$lksrc" "$lkbin"
  else
    less -R -P "  j/k scroll · / search · q quit  [line %l/%L]" "$tmpfile"
  fi
  rm -f "$tmpfile"
}

# ---------------------------------------------------------------------------
# _cw_show_explain — fetch and display docs for a raw command string
# Used by watch.zsh keypress handler. entry_num is the stream line number.
# ---------------------------------------------------------------------------
_cw_show_explain() {
  local cmd="$1" entry_num="${2:-?}"
  _ce_parse_pipeline "$cmd"

  if [[ ${#_ce_seg_texts[@]} -eq 0 ]]; then
    printf "\r\033[K  Could not parse command — press any key\n"
    read -t 2 -k 1 2>/dev/null
    return 1
  fi

  # Print permanent preview line in stream before opening docs
  printf "  \033[0;90mexplain\033[0m \033[1;33m#%s\033[0m \033[1;32m→\033[0m \033[1;33m%s\033[0m\n" \
    "$entry_num" "$cmd"

  local content
  content=$(_ce_build_output)
  _ce_display "$content"
}

# ---------------------------------------------------------------------------
# claude-explain — public standalone entry point
# ---------------------------------------------------------------------------
claude-explain() {
  if [[ -z "$1" ]]; then
    printf "Usage: claude-explain <command-string>\n"
    printf "Examples:\n"
    printf "  claude-explain grep\n"
    printf "  claude-explain \"git rebase --onto main feature HEAD\"\n"
    printf "  claude-explain \"find . -name '*.js' | grep -v node\"\n"
    return 1
  fi

  _ce_parse_pipeline "$@"

  if [[ ${#_ce_seg_texts[@]} -eq 0 ]]; then
    printf "claude-explain: could not parse command: %s\n" "$*"
    return 1
  fi

  local content
  content=$(_ce_build_output)
  _ce_display "$content"
}
