# Releasing a new teamwork-qa binary

The plugin ships a pre-built Linux x86_64 binary at `bin/teamwork-linux-x86_64`. The Python source lives
in `git@github.yourcompany.com:toolshed/teamwork.git` — that's the canonical repo. The plugin only ships
compiled artifacts.

## When to rebuild

| Trigger                                             | Version bump              | Notes                                                                   |
| --------------------------------------------------- | ------------------------- | ----------------------------------------------------------------------- |
| Bug fix in the existing CLI                         | patch (`0.1.0` → `0.1.1`) | Most refreshes.                                                         |
| New CLI flag, new query helper                      | minor (`0.1.0` → `0.2.0`) | Update SKILL.md if the new flag changes the documented invocation.      |
| Schema change, removed flag, breaking output format | major (`0.1.0` → `1.0.0`) | Coordinate with `alfred-qa` so the dispatcher prompt still makes sense. |

## Build steps (Linux x86_64 host)

The build happens in the **`toolshed/teamwork` checkout**, not in `claude-hub`.

```bash
cd ~/Documents/projects/teamwork
git switch main && git pull --rebase
uv sync --dev                     # ensure pyinstaller is installed (dev group)
uv run pyinstaller \
  --onefile \
  --name teamwork \
  --collect-submodules teamwork \
  src/teamwork/__main__.py
# → produces dist/teamwork (~30-50MB)

# Smoke-test that it runs without Python on the host. Use debian:stable-slim
# (glibc, no Python). Don't use alpine — that's musl libc, which PyInstaller's
# --onefile output doesn't link against, so the binary won't exec there.
docker run --rm -v "$(pwd)/dist:/app" -w /app debian:stable-slim /app/teamwork --help
```

If `--help` prints inside that container, the binary is genuinely self-contained.

## Drop into the plugin

```bash
cd ~/Documents/projects/claude-hub
git switch main && git pull --rebase
git switch -c chore/teamwork-qa-binary-refresh

cp ../teamwork/dist/teamwork teamwork-qa/bin/teamwork-linux-x86_64
chmod +x teamwork-qa/bin/teamwork-linux-x86_64

# Note the source commit so users can audit what they're running.
TW_SHA=$(cd ../teamwork && git rev-parse --short HEAD)
echo "Built from teamwork @ ${TW_SHA}" >> teamwork-qa/skills/teamwork/references/release-process.md

# Bump version in plugin.json (manual edit). semver per the table above.
$EDITOR teamwork-qa/.claude-plugin/plugin.json
```

## Smoke-test inside the plugin

```bash
# Validate the binary in its install location.
./teamwork-qa/bin/teamwork-linux-x86_64 --help
./teamwork-qa/bin/teamwork-linux-x86_64 status   # needs local Postgres
```

## PR

```bash
git add teamwork-qa/bin/teamwork-linux-x86_64 \
        teamwork-qa/.claude-plugin/plugin.json \
        teamwork-qa/skills/teamwork/references/release-process.md
git commit -m "chore(teamwork-qa): refresh binary to teamwork@${TW_SHA}"
# Open the PR via the /company-pr skill.
```

## Build provenance log

| Plugin version | teamwork commit | Built by | Date       |
| -------------- | --------------- | -------- | ---------- |
| 0.1.0          | `67c743e`       | Alex R.  | 2026-05-07 |

(Append a row each release so users can audit the binary they're running.)

## Future polish

A GitHub Action in `claude-hub` could pull a tagged release from `toolshed/teamwork`, build the binary in CI,
and open a PR. Out of scope for v0.1 — manual refresh is fine while the user base is small.
