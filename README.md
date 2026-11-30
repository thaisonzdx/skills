# skills

Agent skills by thaisonzdx, installable with the [skills](https://skills.sh) CLI for Claude Code, Codex, Cursor and other agents.

| Skill | What it does |
|---|---|
| [gitcheck](skills/gitcheck/SKILL.md) | Commit, branch, merge, release and audit git work: Agile/Scrum flow (work branch → `dev`, `dev` → `main` per sprint, all `--no-ff`), Conventional Commits, per-project author / co-author rules, message review, pre-commit checks, signed commits, release notes. |
| [event-photo-sort](skills/event-photo-sort/SKILL.md) | Sort an event album shot on several cameras into one timeline: detect and measure wrong camera clocks (also from ffmpeg contact-sheet grids), place photos without EXIF, rename to `IMG_YYYYMMDDHHMMSS`, rewrite EXIF/XMP/IPTC/Finder dates, optionally split into segment folders. |

## Install

```sh
npx skills add thaisonzdx/skills --skill gitcheck
npx skills add thaisonzdx/skills --skill event-photo-sort
```

List everything in the repo first:

```sh
npx skills add thaisonzdx/skills --list
```

Install for one agent only, or globally:

```sh
npx skills add thaisonzdx/skills --skill gitcheck -a claude-code
npx skills add thaisonzdx/skills --skill gitcheck -g
```

## gitcheck quick start

In a repo, ask the agent to set it up ("thiết lập gitcheck cho repo này") or just commit ("commit giúp mình"). Conventions live in two places, both read with `git config`:

- `.gitcheck` at the repo root (committed): flow, branch names, scopes, ticket pattern, checks, tag format.
- `git config --local gitcheck.*` (not committed): who authors and co-authors each kind of commit, signing.

```ini
# .gitcheck
[gitcheck]
	flow = sprint
	scopes = auth search deps agents
	checks = npm run lint
[gitcheck "ticket"]
	pattern = [A-Z]+-[0-9]+
```

```sh
git config --local gitcheck.work.author agent
git config --local gitcheck.work.coauthor none
git config --local gitcheck.release.author me
git config --local gitcheck.release.coauthor agent
```

See [skills/gitcheck/references/config.md](skills/gitcheck/references/config.md) for every key.

Requires `git`, `sh` and `python3` (for the audit script). event-photo-sort needs `exiftool`, `ffmpeg` and `python3`.
