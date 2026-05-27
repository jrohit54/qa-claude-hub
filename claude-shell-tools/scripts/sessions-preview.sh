#!/usr/bin/env bash
# Preview pane for cls fzf picker.
# Called by fzf --preview with field references substituted by fzf.
# Args: $1=proj_short  $2=full_id  $3=first_msg_preview  $4=ts_epoch  $5=slug  $6=custom_title  $7=creation_epoch  $8=last_msg_preview  $9=forked_from

proj="$1"
sid="$2"
msg="$3"
epoch="$4"
slug="$5"
custom_title="$6"
creation_epoch="$7"
last_msg="$8"
forked_from="$9"

# Separator rows (day dividers) have no epoch — nothing to preview
[ -z "$epoch" ] && exit 0

BOLD=$'\033[1m'
ITALIC_DIM=$'\033[2;3m'
CYAN=$'\033[36m'
MAGENTA=$'\033[35m'
YELLOW=$'\033[33m'
DIM=$'\033[2m'
RESET=$'\033[0m'

# Relative time helper
relative_time() {
  local e="$1"
  local now diff
  now=$(date +%s)
  diff=$((now - e))
  if   [ "$diff" -lt 60 ];     then echo "just now"
  elif [ "$diff" -lt 3600 ];   then echo "$((diff / 60))m ago"
  elif [ "$diff" -lt 86400 ];  then echo "$((diff / 3600))h ago"
  else                              echo "$((diff / 86400))d ago"
  fi
}

fmt_ts() {
  date -d "@$1" '+%d-%m-%Y %H:%M' 2>/dev/null || date -r "$1" '+%d-%m-%Y %H:%M'
}

activity_fmt=$(fmt_ts "$epoch")
activity_ago=$(relative_time "$epoch")

printf "${CYAN}Project:${RESET}   %s\n" "$proj"
[ -n "$forked_from" ] && printf "${DIM}Fork of:${RESET}   ${DIM}%s${RESET}  ${ITALIC_DIM}(session fork — alt-p to jump)${RESET}\n" "$forked_from"

if [ -n "$custom_title" ]; then
  printf "${MAGENTA}Title:${RESET}     ${BOLD}%s${RESET}\n" "$custom_title"
  printf "${MAGENTA}Session:${RESET}   ${DIM}%s${RESET}  ${ITALIC_DIM}(full ID — used with --resume)${RESET}\n"      "$sid"
else
  printf "${YELLOW}Title:${RESET}     ${DIM}(no name — use /rename <name> inside Claude to set one)${RESET}\n"
  printf "${MAGENTA}Session:${RESET}   ${BOLD}%s${RESET}  ${ITALIC_DIM}(full ID — used with --resume)${RESET}\n"     "$sid"
fi
printf "${DIM}Slug:${RESET}      ${DIM}%s${RESET}  ${ITALIC_DIM}(random auto-generated ID)${RESET}\n"              "$slug"

# Find sessions that forked from this one
forks=$(grep -rl --include="*.jsonl" "\"forkedFrom\":{\"sessionId\":\"$sid\"" "$HOME/.claude/projects" 2>/dev/null \
  | while IFS= read -r f; do basename "$f" .jsonl; done \
  | head -5)
if [ -n "$forks" ]; then
  fork_count=$(echo "$forks" | wc -l | tr -d ' ')
  printf "${DIM}Forked by:${RESET} ${ITALIC_DIM}(%s fork%s branched from this session)${RESET}\n" \
    "$fork_count" "$([ "$fork_count" -eq 1 ] && echo '' || echo 's')"
  echo "$forks" | while IFS= read -r fid; do
    printf "  ${DIM}%s${RESET}\n" "${fid:0:13}"
  done
fi

if [ -n "$creation_epoch" ] && [ "$creation_epoch" != "$epoch" ]; then
  created_fmt=$(fmt_ts "$creation_epoch")
  created_ago=$(relative_time "$creation_epoch")
  printf "${DIM}Created:${RESET}   ${DIM}%s  (%s)${RESET}\n" "$created_fmt" "$created_ago"
fi

printf "${DIM}Last act:${RESET}  ${DIM}%s  (%s)${RESET}  ${ITALIC_DIM}← last message in this session${RESET}\n"    "$activity_fmt" "$activity_ago"

if [ -n "$msg" ]; then
  printf "\n${YELLOW}First message:${RESET}\n%s\n" "$msg"
fi

if [ -n "$last_msg" ] && [ "$last_msg" != "$msg" ]; then
  printf "\n${YELLOW}Last message:${RESET}\n%s\n" "$last_msg"
fi
