Skills I made along the way. Each one started as a chore I kept explaining to my coding agent over and over, until it made more sense to write it down once and reuse it everywhere. They are shaped by my own projects and habits, tested on sample cases before they land here, and they work with Claude Code, Codex, Cursor, Copilot and any other agent the [skills](https://skills.sh) CLI supports.

| Skill | Born from | Needs |
|---|---|---|
| [gitcheck](#gitcheck) | Seven slightly different `commit` skills scattered across my projects, each tweaked by hand, now merged into one: branches, commits, sprint releases and history checks, with clear say over who authors what | `git`, `sh`, `python3` |
| [event-photo-sort](#event-photo-sort) | Sorting event albums from several photographers, where one camera is always set to the wrong hour | `exiftool`, `ffmpeg`, `python3` |

## Install

```sh
npx skills add thaisonzdx/skills --skill gitcheck
npx skills add thaisonzdx/skills --skill event-photo-sort
```

| To | Run |
|---|---|
| See what the repo offers | `npx skills add thaisonzdx/skills --list` |
| Install for one agent only | `npx skills add thaisonzdx/skills --skill gitcheck -a claude-code` |
| Install for all your projects | `npx skills add thaisonzdx/skills --skill gitcheck -g` |
| Check for updates | `npx skills check` |
| Update | `npx skills update gitcheck` |

The repository is private: installing uses your own GitHub access (git credentials, GitHub CLI or SSH).

Once installed, the agent picks a skill up from what you ask. You can also call one by name, e.g. `/gitcheck`.

## gitcheck

I edit, the agent handles git. It turns uncommitted work into well-named branches and Conventional Commits, merges them per the project's flow, credits the right author and co-authors, and keeps the history readable. Each project remembers its own conventions, so I stop repeating them.

**Ask for things like:**

- "commit giúp mình mấy thay đổi này, phần search là ticket WEB-12"
- "commit với message 'Updated login page and fixed some bugs.'" (it proposes a better message and splits unrelated changes)
- "chốt sprint 14, viết release notes"
- "kiểm tra mấy commit chưa push xem message và author có đúng không"
- "thiết lập gitcheck cho repo này"

**What it does:**

| Mode | Result |
|---|---|
| Commit | One branch per feature from `dev`, small commits, `--no-ff` merge into `dev` with a summary; secrets and build output left out |
| Release | Release notes from the commits since the last release, `dev` → `main` merge, annotated tag (`YY.MM.DD`, `YY.MM.n`, `sprint-N` or semver), next sprint number |
| Hotfix | Branch from `main`, merge into both `main` and `dev` |
| Audit | Flags non-conventional or long subjects, merges without a summary, wrong author or co-author, commits made straight on `main`, likely secrets |
| Setup | Infers your conventions from history and saves them |

It never pushes on its own, never rewrites pushed commits, and never touches your `user.name` / `user.email`.

**Authorship.** Work commits, merges into `dev`, and merges into `main` can each have their own author and co-authors: you, the agent (`Claude <noreply@anthropic.com>`), or anyone else. Without a saved default it asks once and proposes; with one it states it in the plan and asks again only when something doesn't fit (another agent, a teammate's code, a missing git identity).

**Config.** Two places, both plain `git config`:

```ini
# .gitcheck at the repo root, committed: team conventions
[gitcheck]
	flow = sprint            # or direct: also merge dev into main every time
	scopes = auth search deps agents
	checks = npm run lint && npm test
[gitcheck "ticket"]
	pattern = [A-Z]+-[0-9]+
[gitcheck "tag"]
	format = YY.MM.DD
```

```sh
# .git/config, not committed: your own defaults
git config --local gitcheck.work.author agent        # agent authors work commits
git config --local gitcheck.work.coauthor none
git config --local gitcheck.release.author me        # you author merges into main
git config --local gitcheck.release.coauthor agent   # with the agent as co-author
git config --local gitcheck.sign ssh                 # sign what you commit
```

Every key: [skills/gitcheck/references/config.md](skills/gitcheck/references/config.md).

## event-photo-sort

After an event I get photos from several cameras, and the album only reads well once they are in true time order. I drop them in a folder and answer a few questions; the agent finds the camera with the bad clock, measures the offset by looking at the photos, renames everything to `IMG_YYYYMMDDHHMMSS` by real capture time, and writes those dates back into the files.

**Ask for things like:**

- "xử lý loạt ảnh mới trong ~/Pictures/devfest-2026"
- "sắp xếp album sự kiện này, chia theo từng đoạn giúp mình"
- "máy Canon bị lệch giờ, ghép ảnh 3 máy lại cho đúng thứ tự"

**How it works:**

1. Reads capture times per camera and warns about cameras whose whole range sits early or late, odd hours, or wrong timezone tags.
2. Builds contact-sheet grids with ffmpeg and looks at them: the same moment in two cameras gives the exact offset (`offset.py`), photos without EXIF get placed in the right scene, and the day splits into segments.
3. Asks once: event date, shifts, photos without a time, flat album or one folder per segment, backup.
4. Renames (dry run first), rewrites EXIF/XMP/IPTC and Finder dates in the event's timezone (+07:00 by default), optionally moves photos into segment folders, then checks the result.

**Output, inside the photo folder:**

| What | Where |
|---|---|
| Sorted photos | `IMG_YYYYMMDDHHMMSS.JPG` (same second: `_1`, `_2`…), or `01_don-khach/`, `02_khai-mac/`… |
| Photos it could not date | `_xu_ly_sau/`, original names kept |
| Old → new name logs | `_logs/*.csv` |
| Grids it looked at | `_grids/` (safe to delete) |

Writing dates overwrites the original files: keep a backup. Homebrew's ffmpeg has no `drawtext`, so grid tiles carry a colour stripe per camera and each sheet comes with a `.txt` index instead of labels.

More: [skills/event-photo-sort/README.md](skills/event-photo-sort/README.md) (Vietnamese).

## Repository layout

```
skills/<name>/SKILL.md     one folder per skill: SKILL.md, references/, scripts/
.agents/skills/            skills installed from other repos for working on this one (e.g. skill-creator)
skills-lock.json           versions of those installed skills
```

Skills are written and tested with [skill-creator](https://github.com/anthropics/skills): each is run on sample cases with and without the skill and graded before it lands here. The test workspaces (`*-workspace/`) stay local.
