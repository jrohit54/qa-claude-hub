# Capture plugin root at source time (${(%):-%N} gives the sourced file path in zsh)
_CSHELL_ROOT="${${(%):-%N}:A:h:h}"

# @desc: Resume a Claude session via fzf picker. Use --list for plain table, --yolo to open in yolo mode.
# @usage: claude-sessions [--days N] [--limit N] [--yolo] [--list] [--format table|tsv]
function claude-sessions() {
  local yolo=0 list_only=0
  local -a extra_args=()

  for arg in "$@"; do
    case "$arg" in
      --yolo|-y) yolo=1 ;;
      --list|-l) list_only=1 ;;
      *) extra_args+=("$arg") ;;
    esac
  done

  if [[ $list_only -eq 1 ]]; then
    python3 "${_CSHELL_ROOT}/scripts/sessions-list.sh" "${extra_args[@]}"
    return
  fi

  # Resolve effective --days / --limit / --sort / --msg for the header legend
  local days_val=7 limit_val=100 sort_val=last-act msg_val=first
  for ((i=1; i<=${#extra_args[@]}; i++)); do
    case "${extra_args[$i]}" in
      --days)  days_val="${extra_args[$((i+1))]:-7}" ;;
      --limit) limit_val="${extra_args[$((i+1))]:-100}" ;;
      --sort)  sort_val="${extra_args[$((i+1))]:-last-act}" ;;
      --msg)   msg_val="${extra_args[$((i+1))]:-first}" ;;
    esac
  done
  local mode_label; [[ $yolo -eq 1 ]] && mode_label="yolo" || mode_label="normal"
  local header="sort: $sort_val  msg: $msg_val  mode: $mode_label  |  Enter resume · alt-s sort · alt-m msg · alt-p parent · ? help"

  local _version
  _version=$(python3 -c "import json; print(json.load(open('${_CSHELL_ROOT}/.claude-plugin/plugin.json'))['version'])" 2>/dev/null || echo "?")

  local help_text
  help_text="claude-shell-tools v${_version}
─────────────────────────────────────────
Keys:
  Enter      Resume selected session
  Esc        Cancel
  alt-s      Toggle sort (last-act / created)
  alt-m      Toggle message column (first / last)
  alt-p      Jump to parent session (forked sessions only — auto-expands --days)
  alt-r      Refresh session list
  ?          Toggle this help panel

fzf usage:
  Type     Exact substring search across all fields: UUID (with or without -),
           title, slug, project, message
  Prefix ! to exclude a term (e.g. !api-lazlo to hide that project)
  ↑ / ↓   Navigate
  Ctrl+C   Cancel

List columns:
  dim        Date — switches between last activity and creation based on sort
  magenta    Session title — set via /rename inside Claude (e.g. /rename my-task)
  dim        Short session ID — shown when no title is set
  ⎇          Icon shown when session was forked from another session
  cyan       Project directory where the session was started
  white      First or last user message (toggleable with alt-m)

  yellow ─── lines are day separators (not selectable)

Preview pane fields:
  Title    Custom name from /rename — magenta if set; yellow hint if not set
  Session  UUID — used internally and by: claude --resume <id>
  Slug     Auto-generated random identifier; no meaning
  Fork of  Parent session ID (only shown for forked sessions)
  Created  Timestamp of first event (only shown when different from last activity)
  Last act Timestamp of last message in the session
  First/Last message  Shown in full (Last only shown if different from First)

Options:
  --days N                   Sessions from last N days      (current: $days_val, default: 7)
  --limit N                  Max sessions shown             (current: $limit_val, default: 100)
  --sort last-act|created    Sort order                     (current: $sort_val)
  --yolo                     Resume without permission prompts (current: $mode_label)
  --list                     Plain table output, no fzf
  --format table|tsv         Output format (with --list; fzf mode always uses tsv)"

  # State and script temp files — cleaned up after fzf exits
  local _sort_file _msg_file _days_file _help_file
  local _toggle_sort_sh _toggle_msg_sh _jump_parent_sh _refresh_sh
  _sort_file=$(mktemp /tmp/.cls-sort-XXXXXX)
  _msg_file=$(mktemp /tmp/.cls-msg-XXXXXX)
  _days_file=$(mktemp /tmp/.cls-days-XXXXXX)
  _help_file=$(mktemp /tmp/.cls-help-XXXXXX)
  _toggle_sort_sh=$(mktemp /tmp/.cls-ts-XXXXXX)
  _toggle_msg_sh=$(mktemp /tmp/.cls-tm-XXXXXX)
  _jump_parent_sh=$(mktemp /tmp/.cls-jp-XXXXXX)
  _refresh_sh=$(mktemp /tmp/.cls-rf-XXXXXX)
  printf '%s' "$sort_val" > "$_sort_file"
  printf '%s' "$msg_val"  > "$_msg_file"
  printf '%s' "$days_val" > "$_days_file"
  printf '%s' "$help_text" > "$_help_file"

  # Strip --format / --format=... from args passed to _base — fzf mode always forces tsv
  local -a _base_args=()
  local _skip=0
  for ((i=1; i<=${#extra_args[@]}; i++)); do
    if (( _skip )); then _skip=0; continue; fi
    if [[ "${extra_args[$i]}" == --format ]]; then _skip=1
    elif [[ "${extra_args[$i]}" != --format=* ]]; then _base_args+=("${extra_args[$i]}")
    fi
  done
  local _base="python3 ${_CSHELL_ROOT}/scripts/sessions-list.sh --format tsv ${_base_args[*]}"
  local _hdr_suffix="mode: $mode_label  |  Enter resume · alt-s sort · alt-m msg · alt-p parent · ? help"

  # Each action is a script file — avoids fzf misparse of ')' inside transform(...)
  cat > "$_toggle_sort_sh" << EOF
#!/bin/bash
cur=\$(cat '$_sort_file' 2>/dev/null || echo last-act)
[ "\$cur" = last-act ] && new=created || new=last-act
printf '%s' "\$new" > '$_sort_file'
msg=\$(cat '$_msg_file' 2>/dev/null || echo first)
days=\$(cat '$_days_file' 2>/dev/null || echo 7)
echo "reload($_base --days \$days --sort \$new --msg \$msg)+change-header(sort: \$new  msg: \$msg  $_hdr_suffix)"
EOF
  chmod +x "$_toggle_sort_sh"

  cat > "$_toggle_msg_sh" << EOF
#!/bin/bash
cur=\$(cat '$_msg_file' 2>/dev/null || echo first)
[ "\$cur" = first ] && new=last || new=first
printf '%s' "\$new" > '$_msg_file'
sort=\$(cat '$_sort_file' 2>/dev/null || echo last-act)
days=\$(cat '$_days_file' 2>/dev/null || echo 7)
echo "reload($_base --days \$days --sort \$sort --msg \$new)+change-header(sort: \$sort  msg: \$new  $_hdr_suffix)"
EOF
  chmod +x "$_toggle_msg_sh"

  cat > "$_jump_parent_sh" << EOF
#!/bin/bash
# PARENT_ID is injected by fzf via env var: transform(PARENT_ID={13} script)
parent="\${PARENT_ID:-}"
[ -z "\$parent" ] && echo "change-header(Not a forked session)" && exit 0
parent_file=\$(find "\$HOME/.claude/projects" -name "\${parent}.jsonl" 2>/dev/null | head -1)
if [ -z "\$parent_file" ]; then
  echo "change-header(Parent session not found on disk: \${parent:0:13})"
  exit 0
fi
parent_epoch=\$(stat -c %Y "\$parent_file" 2>/dev/null || stat -f %m "\$parent_file" 2>/dev/null)
now=\$(date +%s)
days_needed=\$(( (now - parent_epoch) / 86400 + 2 ))
# Never narrow the current window — use whichever is larger
days_to_use=\$(( days_needed > $days_val ? days_needed : $days_val ))
printf '%s' last-act   > '$_sort_file'
printf '%s' \$days_to_use > '$_days_file'
msg=\$(cat '$_msg_file' 2>/dev/null || echo first)
echo "reload($_base --days \$days_to_use --sort last-act --msg \$msg)+change-query(\${parent:0:8})+change-header(↑ parent \${parent:0:13}  days: \$days_to_use  $_hdr_suffix)"
EOF
  chmod +x "$_jump_parent_sh"

  cat > "$_refresh_sh" << EOF
#!/bin/bash
sort=\$(cat '$_sort_file' 2>/dev/null || echo last-act)
msg=\$(cat  '$_msg_file'  2>/dev/null || echo first)
days=\$(cat '$_days_file' 2>/dev/null || echo 7)
echo "reload($_base --days \$days --sort \$sort --msg \$msg)+change-header(sort: \$sort  msg: \$msg  $_hdr_suffix)"
EOF
  chmod +x "$_refresh_sh"

  local selected
  selected=$(python3 "${_CSHELL_ROOT}/scripts/sessions-list.sh" --format tsv "${extra_args[@]}" \
    | fzf --ansi \
          --delimiter=$'\t' \
          --with-nth=1 \
          --exact \
          --header-lines=1 \
          --header="$header" \
          --height=100% \
          --layout=reverse \
          --preview="${_CSHELL_ROOT}/scripts/sessions-preview.sh {5} {3} {7} {8} {9} {10} {11} {12} {13}" \
          --preview-window='down:55%:wrap' \
          --color='hl:-1:bold:underline,hl+:6:underline' \
          --bind="?:execute(less '$_help_file')" \
          --bind="alt-s:transform($_toggle_sort_sh)" \
          --bind="alt-m:transform($_toggle_msg_sh)" \
          --bind="alt-p:transform(PARENT_ID={13} $_jump_parent_sh)" \
          --bind="alt-r:transform($_refresh_sh)")
  rm -f "$_sort_file" "$_msg_file" "$_days_file" "$_help_file" "$_toggle_sort_sh" "$_toggle_msg_sh" "$_jump_parent_sh" "$_refresh_sh"

  [[ -z "$selected" ]] && return 0

  local full_id dir
  full_id=$(printf '%s' "$selected" | cut -f3)
  dir=$(printf '%s' "$selected" | cut -f4)

  # Separator rows have empty full_id — ignore silently
  [[ -z "$full_id" ]] && return 0

  if [[ -z "$dir" || "$dir" == "(unknown)" || ! -d "$dir" ]]; then
    echo "Cannot resolve project directory for this session." >&2
    return 1
  fi

  cd "$dir" || return 1

  if [[ $yolo -eq 1 ]]; then
    claude --resume "$full_id" --dangerously-skip-permissions
  else
    claude --resume "$full_id"
  fi
}

alias cls=claude-sessions
