#!/usr/bin/env python3
"""
List recent Claude Code sessions across all projects.
Usage: sessions-list [--days N] [--limit N] [--sort last-act|created] [--format table|tsv]
"""
import json
import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description='List recent Claude sessions across all projects')
    parser.add_argument('--days', type=int, default=7, help='Look back N days (default: 7)')
    parser.add_argument('--limit', type=int, default=100, help='Max sessions to show (default: 100)')
    parser.add_argument('--sort', choices=['last-act', 'created'], default='last-act',
                        help='Sort by: last-act (default) or created')
    parser.add_argument('--msg', choices=['first', 'last'], default='first',
                        help='Message column: first (default) or last')
    parser.add_argument('--format', choices=['table', 'tsv'], default='table',
                        help='Output format: table (default) or tsv for fzf/scripting')
    args = parser.parse_args()

    home = str(Path.home())
    projects_dir = Path.home() / '.claude' / 'projects'
    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
    sessions = []

    if not projects_dir.is_dir():
        import sys
        print("WARNING: ~/.claude/projects does not exist", file=sys.stderr)
        if args.format != 'tsv':
            print(f"{'DATE':<12} {'TITLE / SESSION':<28} {'PROJECT':<40}  FIRST MESSAGE")
            print(f"No sessions found. ~/.claude/projects does not exist.")
        return

    for proj_dir in projects_dir.iterdir():
        if not proj_dir.is_dir():
            continue
        for f in proj_dir.glob('*.jsonl'):
            mtime = datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc)
            if mtime < cutoff:
                continue

            session_id = f.stem
            cwd = None
            slug = None
            custom_title = None
            creation_epoch = None
            forked_from = None
            first_msg = None
            first_msg_preview = None
            last_msg_preview = None

            try:
                lines = f.read_text().splitlines()
                for line in lines:
                    try:
                        obj = json.loads(line)
                        # Capture creation time from the first event that has a timestamp
                        if not creation_epoch and obj.get('timestamp'):
                            try:
                                dt = datetime.fromisoformat(obj['timestamp'].replace('Z', '+00:00'))
                                creation_epoch = int(dt.timestamp())
                            except Exception:
                                pass
                        # Use the FIRST cwd seen — this is where the session was created,
                        # which determines the ~/.claude/projects/<slug>/ directory.
                        # turn_duration reflects the last active cwd (can change mid-session
                        # via cd), which causes `claude --resume` to fail if used for cd.
                        if not cwd and obj.get('cwd'):
                            cwd = obj['cwd']
                        if not slug and obj.get('slug'):
                            slug = obj['slug']
                        if obj.get('type') == 'custom-title' and obj.get('customTitle'):
                            raw = obj['customTitle'].replace('\t', ' ').replace('\n', ' ').replace('\r', ' ').strip()
                            if raw:
                                custom_title = raw
                        if not forked_from and obj.get('forkedFrom', {}).get('sessionId'):
                            forked_from = obj['forkedFrom']['sessionId']  # full UUID needed for alt-p jump
                        # Capture first and last real user messages
                        if obj.get('type') == 'user':
                            content = obj.get('message', {}).get('content', '')
                            text = None
                            if isinstance(content, list):
                                for c in content:
                                    if isinstance(c, dict) and c.get('type') == 'text':
                                        t = c['text'].strip()
                                        if not t.startswith('<') and len(t) > 5:
                                            text = t
                                            break
                            elif isinstance(content, str):
                                t = content.strip()
                                if not t.startswith('<') and len(t) > 5:
                                    text = t
                            if text:
                                if not first_msg:
                                    first_msg = text[:80].replace('\n', ' ').replace('\t', ' ')
                                    first_msg_preview = text[:400].replace('\n', ' ').replace('\t', ' ')
                                last_msg_preview = text[:400].replace('\n', ' ').replace('\t', ' ')
                    except Exception:
                        pass
            except Exception:
                continue

            # Skip empty sessions (user opened Claude but typed nothing)
            if not slug and not first_msg:
                continue

            cwd_raw = cwd or ''
            if cwd:
                project_short = cwd.replace(home + '/', '~/', 1) if cwd.startswith(home + '/') else cwd
            else:
                project_short = '(unknown)'

            ts_epoch = int(mtime.timestamp())
            resolved_creation = creation_epoch or ts_epoch
            sessions.append((mtime, session_id, session_id[:8], project_short, cwd_raw,
                             first_msg or '', first_msg_preview or '', ts_epoch,
                             slug or '', custom_title or '', resolved_creation, last_msg_preview or '',
                             forked_from or ''))

    if args.sort == 'created':
        sessions.sort(key=lambda x: x[10], reverse=True)  # sort by creation_epoch (index 10)
    else:
        sessions.sort(reverse=True)  # sort by mtime (index 0)

    if args.format == 'tsv':
        # Column layout for fzf (--ansi --with-nth=1):
        #   col 1 (DISPLAY): colored, fixed-width — date | title-or-session | folder | message
        #   col 2: short_id       (for reference)
        #   col 3: full_id        (used by cls to resume)
        #   col 4: cwd_raw        (used by cls to cd)
        #   col 5: proj_short     (plain, for search)
        #   col 6: first_msg      (80 chars, for inline display)
        #   col 7: first_msg_prev (400 chars, for fzf preview pane — first message)
        #   col 8: ts_epoch       (last-activity Unix timestamp)
        #   col 9: slug           (auto-generated random ID, for preview)
        #   col 10: custom_title  (user-defined via /rename; empty if not set)
        #   col 11: creation_epoch (Unix timestamp of first event)
        #   col 12: last_msg_prev (400 chars, last user message, for fzf preview pane)
        #   col 13: forked_from   (full parent session UUID if forked; empty otherwise — full UUID needed for alt-p)
        DIM     = '\033[2m'
        BOLD    = '\033[1m'
        CYAN    = '\033[36m'
        MAGENTA = '\033[35m'
        YELLOW  = '\033[1;33m'
        CONCEAL = '\033[8m'   # invisible in terminal; fzf strips ANSI before searching
        RESET   = '\033[0m'
        PROJ_WIDTH = 28
        SLUG_WIDTH = 28

        date_col_label = 'CREATED' if args.sort == 'created' else 'LAST ACT'
        msg_col_label  = 'LAST MESSAGE' if args.msg == 'last' else 'FIRST MESSAGE'

        # Pre-compute session counts per display-day for separator labels
        day_counts = {}
        for row in sessions[:args.limit]:
            d_epoch = row[10] if args.sort == 'created' else row[7]
            d_str = datetime.fromtimestamp(d_epoch).date().strftime('%d-%m-%Y')
            day_counts[d_str] = day_counts.get(d_str, 0) + 1

        # Build reverse map: parent_uuid -> [child_uuids] for bidirectional search
        forked_by = {}
        for row in sessions[:args.limit]:
            pf = row[12]  # forked_from
            if pf:
                forked_by.setdefault(pf, []).append(row[1])  # row[1] = full_id

        # Emit header row — fzf will pin it via --header-lines=1
        hdr = (
            f"{BOLD}{date_col_label:<12}{RESET}  "
            f"{BOLD}{'TITLE / SESSION':<{SLUG_WIDTH}}{RESET}  "
            f"{BOLD}{'PROJECT':<{PROJ_WIDTH}}{RESET}  "
            f"{BOLD}{msg_col_label}{RESET}"
        )
        print(f"{hdr}\t\t\t\t\t\t\t\t\t\t\t\t")

        today_date = datetime.now().date()
        current_day = None

        for _, full_id, short_id, proj, cwd_raw, msg, msg_prev, ts_epoch, slug, custom_title, creation_epoch, last_msg_prev, forked_from in sessions[:args.limit]:
            display_epoch = creation_epoch if args.sort == 'created' else ts_epoch
            display_ts = datetime.fromtimestamp(display_epoch).strftime('%d-%m %H:%M')
            session_date = datetime.fromtimestamp(display_epoch).date()
            day_str = session_date.strftime('%d-%m-%Y')

            if day_str != current_day:
                if current_day is not None:
                    diff_days = (today_date - session_date).days
                    if diff_days == 0:   rel = 'today'
                    elif diff_days == 1: rel = 'yesterday'
                    else:                rel = f'{diff_days}d ago'

                    count = day_counts.get(day_str, 0)
                    n_str = f'{count} session{"s" if count != 1 else ""}'
                    label = f'  {day_str}  {rel}  ·  {n_str}  '
                    sep = YELLOW + '─' * 5 + label + '─' * max(0, 88 - len(label)) + RESET
                    # Separator row: empty data cols so cls ignores it on Enter
                    print(f"{sep}\t\t\t\t\t\t\t\t\t\t\t\t")

                current_day = day_str

            proj_trunc = (proj[:PROJ_WIDTH - 2] + '..') if len(proj) > PROJ_WIDTH else proj
            name = custom_title if custom_title else full_id[:13]  # xxxxxxxx-xxxx
            fork_children = forked_by.get(full_id, [])
            if forked_from:
                icon       = '⎇ '
                fork_sfx   = f' ←{forked_from[:8]}'   # ' ←aa7b2c1f' = 10 chars
                max_name   = SLUG_WIDTH - len(icon) - len(fork_sfx)
                name_trunc = (name[:max_name - 2] + '..') if len(name) > max_name else name
                if custom_title:
                    name_col = (f"{MAGENTA}{icon}{name_trunc:<{max_name}}{RESET}"
                                f"{DIM}{fork_sfx}{RESET}")
                else:
                    name_col = f"{DIM}{icon}{name_trunc:<{max_name}}{fork_sfx}{RESET}"
            elif fork_children:
                fork_ind   = f' ↙{len(fork_children)}'   # e.g. ' ↙2' = 3 chars
                max_name   = SLUG_WIDTH - len(fork_ind)
                name_trunc = (name[:max_name - 2] + '..') if len(name) > max_name else name
                if custom_title:
                    name_col = (f"{MAGENTA}{name_trunc:<{max_name}}{RESET}"
                                f"{DIM}{fork_ind}{RESET}")
                else:
                    name_col = f"{DIM}{name_trunc:<{max_name}}{fork_ind}{RESET}"
            else:
                name_trunc = (name[:SLUG_WIDTH - 2] + '..') if len(name) > SLUG_WIDTH else name
                name_col   = (f"{MAGENTA}{name_trunc:<{SLUG_WIDTH}}{RESET}" if custom_title
                              else f"{DIM}{name_trunc:<{SLUG_WIDTH}}{RESET}")
            display_msg = last_msg_prev[:80] if args.msg == 'last' else msg
            # Concealed suffix: invisible in terminal but searchable in fzf
            # Includes UUID (with/without dashes), slug, title, and children UUIDs
            uuid_nodash   = full_id.replace('-', '')
            children_hidden = ' '.join(c + ' ' + c.replace('-', '') for c in fork_children)
            hidden = f"{CONCEAL} {full_id} {uuid_nodash} {slug} {custom_title} {children_hidden}{RESET}"
            display = (
                f"{DIM}{display_ts}{RESET}  "
                f"{name_col}  "
                f"{CYAN}{proj_trunc:<{PROJ_WIDTH}}{RESET}  "
                f"{display_msg}"
                f"{hidden}"
            )
            print(f"{display}\t{short_id}\t{full_id}\t{cwd_raw}\t{proj}\t{msg}\t{msg_prev}\t{ts_epoch}\t{slug}\t{custom_title}\t{creation_epoch}\t{last_msg_prev}\t{forked_from}")
        return

    # Default: table output
    date_hdr = 'CREATED' if args.sort == 'created' else 'DATE'
    msg_hdr  = 'LAST MESSAGE' if args.msg == 'last' else 'FIRST MESSAGE'
    print(f"{date_hdr:<12} {'TITLE / SESSION':<28} {'PROJECT':<40}  {msg_hdr}")
    print('-' * 130)

    for _, full_id, short_id, proj, cwd_raw, msg, msg_prev, ts_epoch, slug, custom_title, creation_epoch, last_msg_prev, forked_from in sessions[:args.limit]:
        display_epoch = creation_epoch if args.sort == 'created' else ts_epoch
        display_ts = datetime.fromtimestamp(display_epoch).strftime('%d-%m %H:%M')
        name = custom_title or full_id[:13]
        display_msg = last_msg_prev[:80] if args.msg == 'last' else msg
        print(f"{display_ts:<12} {name:<28} {proj:<40}  {display_msg}")

    total = len(sessions)
    shown = min(total, args.limit)
    print(f'\n{shown}/{total} sessions shown (last {args.days}d). Resume: cd <dir> && claude --resume <full-session-id>')
    print('Full session IDs:')
    for _, full_id, short_id, proj, cwd_raw, msg, msg_prev, ts_epoch, slug, custom_title, creation_epoch, last_msg_prev, forked_from in sessions[:args.limit]:
        name = custom_title or full_id[:13]
        print(f'  {name}  {full_id}  {proj}')

if __name__ == '__main__':
    main()
