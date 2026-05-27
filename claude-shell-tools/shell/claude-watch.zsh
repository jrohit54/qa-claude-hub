#!/usr/bin/env zsh
# @desc: Watch Claude Code tool calls in real time.
# @usage: claude-watch [--all] [--filter <pattern>]

source "${${(%):-%N}:A:h}/claude-explain.zsh"

# Remove alias if it exists — zsh forbids defining a function with an active alias name
unalias claude-watch 2>/dev/null || true

# Build an OSC 8 hyperlink for a file path.
# On WSL2 produces a file:////wsl.localhost/<distro>/abs/path URI so Windows
# opens it with the default handler. On native Linux uses file:///abs/path.
_cw_path_link() {
  local display="$1"
  local abs="${display/#\~/$HOME}"
  local uri
  if [[ -n "$WSL_DISTRO_NAME" ]]; then
    uri="file:////wsl.localhost/${WSL_DISTRO_NAME}${abs}"
  else
    uri="file://${abs}"
  fi
  printf '\e]8;;%s\e\\%s\e]8;;\e\\' "$uri" "$display"
}

claude-watch() {
  local log="${CLAUDE_WATCH_LOG:-${XDG_DATA_HOME:-$HOME/.local/share}/claude-watch/watch.log}"
  if [ ! -f "$log" ]; then
    echo "No log yet. Start a Claude session and run some commands first."
    echo "Log path: $log"
    return 1
  fi

  local show_all=0 filter_pattern=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --all)    show_all=1; shift ;;
      --filter) shift; filter_pattern="$1"; shift ;;
      *)        shift ;;
    esac
  done

  local RESET=$'\033[0m'
  local HIST_TS=$'\033[0;90m'
  local HIST_CMD=$'\033[0;37m'
  local HIST_NUM=$'\033[38;5;172m'
  local LIVE_TS=$'\033[0;34m'
  local LIVE_NUM=$'\033[38;5;214m'
  local LIVE_DNGR=$'\033[91m'
  local CAT_BASH=$'\033[0;33m'
  local CAT_EDIT=$'\033[0;36m'
  local CAT_WRITE=$'\033[0;35m'
  local LISTEN=$'\033[1;32m'
  local SEP=$'\033[0;90m'
  local DOC_SEP=$'\033[1;33m'   # bold yellow for ? on doc-eligible lines
  local ts exit_code cmd cmd_color cat_label cat_color raw count=0
  local _cmd_has_docs=0 _sep="" _sep_color=""

  _cw_parse() {
    local line="$1"
    ts="${line%] \[*}]"
    local rest="${line#*\] \[}"
    if [[ "$rest" =~ ^\[?([0-9]+)\]\ (.+)$ ]]; then
      exit_code="${match[1]}"
      cmd="${match[2]}"
    elif [[ "$rest" =~ ^([0-9]+)\]\ (.+)$ ]]; then
      exit_code="${match[1]}"
      cmd="${match[2]}"
    else
      exit_code=""
      cmd="${line#*] }"
    fi
    if [[ "$cmd" == \[Edit\]* ]]; then
      cat_label="Edit"; cat_color="$CAT_EDIT"
      cmd="${cmd#\[Edit\] }"; cmd_color="$RESET"
    elif [[ "$cmd" == \[Write\]* ]]; then
      cat_label="Write"; cat_color="$CAT_WRITE"
      cmd="${cmd#\[Write\] }"; cmd_color="$RESET"
    elif [[ "$cmd" =~ ^(rm\ |sudo\ |git\ push.*--force[^-]|git\ reset\ --hard|DROP\ |truncate\ ) ]]; then
      cat_label="Bash"; cat_color="$LIVE_DNGR"; cmd_color="$LIVE_DNGR"
    else
      cat_label="Bash"; cat_color="$CAT_BASH"; cmd_color="$RESET"
    fi
    cmd="${cmd//$HOME/~}"

    # Docs lookup: check if base command is in the known-docs map
    _cmd_has_docs=0
    if [[ "$cat_label" == "Bash" ]]; then
      local _base="${cmd%%[[:space:]]*}"
      _base="${_base##*/}"
      _base="${_base##sudo }"
      [[ -n "${_CW_DOCS[$_base]}" ]] && _cmd_has_docs=1
    fi

    # Separator: ? (bold yellow) for doc-eligible Bash lines, | (dim) otherwise
    if (( _cmd_has_docs )); then
      _sep="?" _sep_color="$DOC_SEP"
    else
      _sep="|" _sep_color="$SEP"
    fi
  }

  if (( show_all )); then
    local h_num=0
    while IFS= read -r raw; do
      [[ "$raw" == \[* ]] || continue
      _cw_parse "$raw"
      [[ -n "$filter_pattern" && "$cmd" != *"$filter_pattern"* ]] && continue
      h_num=$((h_num + 1))
      local cmd_display
      if [[ "$cat_label" == "Edit" || "$cat_label" == "Write" ]]; then
        cmd_display="$(_cw_path_link "$cmd")"
      else
        cmd_display="$cmd"
      fi
      printf "%s%3d%s %s·%s %s%s%s %s%-5s%s %s%s  %s%s%s\n" \
        "$HIST_NUM" "$h_num" "$RESET" "$SEP" "$RESET" \
        "$HIST_TS" "$ts" "$RESET" \
        "$cat_color" "$cat_label" "$RESET" "$_sep_color" "$_sep" \
        "$HIST_CMD" "$cmd_display" "$RESET"
    done < "$log"
    printf "\n%s─── history above · live below ───%s\n\n" "$SEP" "$RESET"
  fi

  local filter_info=""
  [[ -n "$filter_pattern" ]] && filter_info=" · filter: ${filter_pattern}"

  local _frames=("" " ·" " ··" " ···")
  local _fi=0

  # Entry tracking: entry number → command string
  typeset -A _cw_entry_map

  # Repeat-collapse state
  local _run_key=""    # "cat_label:cmd" of current run
  local _run_count=0   # total entries in current run

  _cw_cleanup() {
    exec {_tail_fd}<&- 2>/dev/null
    return 0
  }
  trap _cw_cleanup INT TERM

  _cw_print_entry() {
    # args: num ts cat_color cat_label sep_color sep cmd_color cmd
    printf "%s%3d%s %s·%s %s%s%s %s%-5s%s %s%s  %s%s%s\n" \
      "$LIVE_NUM" "$1" "$RESET" "$SEP" "$RESET" \
      "$LIVE_TS" "$2" "$RESET" \
      "$3" "$4" "$RESET" "$5" "$6" \
      "$7" "$8" "$RESET"
  }

  printf "\n"

  local _tail_fd
  exec {_tail_fd}< <(tail -f -n 0 "$log")

  printf "%s⬤ listening%s%s  ·  [:N] explain  ·  [q] quit%s\n" \
    "$LISTEN" "$filter_info" "$SEP" "$RESET"

  while true; do
    if IFS= read -r -t 0.4 raw <&$_tail_fd; then
      [[ "$raw" == \[* ]] || continue
      _cw_parse "$raw"
      [[ -n "$filter_pattern" && "$cmd" != *"$filter_pattern"* ]] && continue
      count=$((count + 1))

      # Build display string — Write/Edit paths become OSC 8 hyperlinks
      local cmd_display
      if [[ "$cat_label" == "Edit" || "$cat_label" == "Write" ]]; then
        cmd_display="$(_cw_path_link "$cmd")"
      else
        cmd_display="$cmd"
      fi

      # Store Bash entries for :N goto
      if [[ "$cat_label" == "Bash" ]]; then
        _cw_entry_map[$count]="$cmd"
      fi

      local _cur_key="$cat_label:$cmd"
      if [[ "$_cur_key" == "$_run_key" ]]; then
        _run_count=$((_run_count + 1))
        if (( _run_count == 2 )); then
          # Second identical — show normally, threshold (>2) not yet met
          printf "\033[2A\r\033[J"
          _cw_print_entry "$count" "$ts" "$cat_color" "$cat_label" "$_sep_color" "$_sep" "$cmd_color" "$cmd_display"
        elif (( _run_count == 3 )); then
          # Third identical — replace 2nd entry with collapse header
          printf "\033[3A\r\033[J"
          printf "     %s│%s  %s×1%s\n" "$SEP" "$RESET" "$HIST_TS" "$RESET"
          _cw_print_entry "$count" "$ts" "$cat_color" "$cat_label" "$_sep_color" "$_sep" "$cmd_color" "$cmd_display"
        else
          # 4th+ — update middle count in-place
          printf "\033[4A\r\033[J"
          printf "     %s│%s  %s×%d%s\n" "$SEP" "$RESET" "$HIST_TS" $((_run_count - 2)) "$RESET"
          _cw_print_entry "$count" "$ts" "$cat_color" "$cat_label" "$_sep_color" "$_sep" "$cmd_color" "$cmd_display"
        fi
      else
        _run_key="$_cur_key"
        _run_count=1
        printf "\033[2A\r\033[J"
        (( count == 1 )) && printf "\n"
        _cw_print_entry "$count" "$ts" "$cat_color" "$cat_label" "$_sep_color" "$_sep" "$cmd_color" "$cmd_display"
      fi
      _fi=0
      printf "\n%s⬤ listening%s%s  ·  [:N] explain  ·  [q] quit%s\n" \
        "$LISTEN" "$filter_info" "$SEP" "$RESET"
    else
      _fi=$(( (_fi % 4) + 1 ))
      printf "\033[1A\r\033[K%s⬤ listening%s%-4s%s  ·  [:N] explain  ·  [q] quit\n" \
        "$LISTEN" "$filter_info" "${_frames[$_fi]}" "$RESET"
    fi

    # Non-blocking keypress check
    local _key=""
    if read -t 0 -k 1 _key 2>/dev/null; then
      # Explicit Ctrl+C check (suppressed by read -k raw mode)
      [[ "$_key" == $'\x03' ]] && { _cw_cleanup; return 0; }

      case "$_key" in
        :)
          # Goto mode: read full entry number + Enter
          printf "\033[1A\r\033[J%s⬤ :%s " "$LISTEN" "$RESET"
          local _num=""
          read _num
          # read echoes input + newline — go back up and clear the ": N" prompt line
          printf "\033[1A\r\033[K"
          if [[ "$_num" =~ ^[0-9]+$ ]] && [[ -n "${_cw_entry_map[$_num]}" ]]; then
            _cw_show_explain "${_cw_entry_map[$_num]}" "$_num"
          elif [[ -n "$_num" ]]; then
            printf "  Entry %s not found — press any key\n" "$_num"
            read -t 2 -k 1 2>/dev/null
          fi
          printf "\n%s⬤ listening%s%s  ·  [:N] explain  ·  [q] quit%s\n" \
            "$LISTEN" "$filter_info" "$SEP" "$RESET"
          ;;
        q)
          _cw_cleanup
          return 0
          ;;
      esac
    fi
  done
}
