Skills I made along the way. Each one started as a chore I kept explaining to my coding agent over and over, until it made more sense to write it down once and reuse it everywhere. They are shaped by my own projects and habits, tested on sample cases before they land here, and they work with Claude Code, Codex, Cursor, Copilot and any other agent the [skills](https://skills.sh) CLI supports.

## Contents

| Skill | Born from | Jump to |
|---|---|---|
| [**gitcheck**](#gitcheck) | Seven slightly different `commit` skills scattered across my projects, each tweaked by hand, now merged into one: branches, commits, sprint releases and history checks, with clear say over who authors what | [Install](#install-gitcheck) · [Use](#use-gitcheck) · [Modes](#what-gitcheck-does) · [Authorship and config](#gitcheck-authorship-and-config) |
| [**event-photo-sort**](#event-photo-sort) | Sorting event albums from several photographers, where one camera is always set to the wrong hour | [Install](#install-event-photo-sort) · [Use](#use-event-photo-sort) · [How it works](#how-event-photo-sort-works) · [Output](#event-photo-sort-output) |
| [**guide-me**](#guide-me) | Wanting to learn a codebase by doing the work myself, with the agent as coach instead of the one typing | [Install](#install-guide-me) · [Use](#use-guide-me) · [How guide-me works](#how-guide-me-works) |

Also: [Updating and other install options](#updating-and-other-install-options) · [Repository layout](#repository-layout)

## gitcheck

I edit, the agent handles git. It turns uncommitted work into well-named branches and Conventional Commits, merges them per the project's flow, credits the right author and co-authors, and keeps the history readable. Each project remembers its own conventions, so I stop repeating them.

### Install gitcheck

```sh
npx skills add thaisonzdx/skills --skill gitcheck
```

Needs `git`, `sh` and `python3` (for the audit script).

### Use gitcheck

Just ask; the agent picks the skill up, or call it as `/gitcheck`:

- "commit giúp mình mấy thay đổi này, phần search là ticket WEB-12"
- "commit với message 'Updated login page and fixed some bugs.'" (it proposes a better message and splits unrelated changes)
- "chốt sprint 14, viết release notes"
- "kiểm tra mấy commit chưa push xem message và author có đúng không"
- "thiết lập gitcheck cho repo này"

### What gitcheck does

| Mode | Result |
|---|---|
| Commit | One branch per feature from `dev`, small commits, `--no-ff` merge into `dev` with a summary; secrets and build output left out |
| Release | Release notes from the commits since the last release, `dev` → `main` merge, annotated tag (`YY.MM.DD`, `YY.MM.n`, `sprint-N` or semver), next sprint number |
| Hotfix | Branch from `main`, merge into both `main` and `dev` |
| Audit | Flags non-conventional or long subjects, merges without a summary, wrong author or co-author, commits made straight on `main`, likely secrets |
| Setup | Infers your conventions from history and saves them |

It never pushes on its own, never rewrites pushed commits, and never touches your `user.name` / `user.email`.

### gitcheck authorship and config

Work commits, merges into `dev`, and merges into `main` can each have their own author and co-authors: you, the agent (`Claude <noreply@anthropic.com>`), or anyone else. Without a saved default it asks once and proposes; with one it states it in the plan and asks again only when something doesn't fit (another agent, a teammate's code, a missing git identity).

Settings live in two places, both plain `git config`:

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

### Install event-photo-sort

```sh
npx skills add thaisonzdx/skills --skill event-photo-sort
brew install exiftool ffmpeg
```

Needs `exiftool`, `ffmpeg` and `python3`.

### Use event-photo-sort

Put one event's photos in a folder and ask, or call it as `/event-photo-sort`:

- "xử lý loạt ảnh mới trong ~/Pictures/devfest-2026"
- "sắp xếp album sự kiện này, chia theo từng đoạn giúp mình"
- "máy Canon bị lệch giờ, ghép ảnh 3 máy lại cho đúng thứ tự"

Writing dates overwrites the original files: keep a backup.

### How event-photo-sort works

1. Reads capture times per camera and warns about cameras whose whole range sits early or late, odd hours, or wrong timezone tags.
2. Builds contact-sheet grids with ffmpeg and looks at them: the same moment in two cameras gives the exact offset (`offset.py`), photos without EXIF get placed in the right scene, and the day splits into segments.
3. Asks once: event date, shifts, photos without a time, flat album or one folder per segment, backup.
4. Renames (dry run first), rewrites EXIF/XMP/IPTC and Finder dates in the event's timezone (+07:00 by default), optionally moves photos into segment folders, then checks the result.

Homebrew's ffmpeg has no `drawtext`, so grid tiles carry a colour stripe per camera and each sheet comes with a `.txt` index instead of labels.

### event-photo-sort output

Inside the photo folder:

| What | Where |
|---|---|
| Sorted photos | `IMG_YYYYMMDDHHMMSS.JPG` (same second: `_1`, `_2`…), or `01_don-khach/`, `02_khai-mac/`… |
| Photos it could not date | `_xu_ly_sau/`, original names kept |
| Old → new name logs | `_logs/*.csv` |
| Grids it looked at | `_grids/` (safe to delete) |

More, in Vietnamese: [skills/event-photo-sort/README.md](skills/event-photo-sort/README.md).

## guide-me

Coach mode. The agent reads the code, splits the task into short rounds of hands-on steps (where, what, why, how to check), then reviews my diff and leads the next round. It never edits a file or runs a state-changing command itself: I type, I run, it watches and explains.

### Install guide-me

```sh
npx skills add thaisonzdx/skills --skill guide-me
```

No dependencies.

### Use guide-me

Ask for guidance instead of the result, or call it as `/guide-me`:

- "hướng dẫn mình thêm phân trang cho trang danh sách user, để mình tự code"
- "cầm tay chỉ việc giúp mình setup ESLint cho repo này"
- "walk me through fixing this failing test, don't touch the code"

It stays on until I say to leave guide mode ("thôi, làm hộ mình đi").

### How guide-me works

1. Restates the goal, reads the relevant code, gives a short roadmap.
2. Writes the next 2–5 steps, each with where, what, why and how to check; literal code only for boilerplate or when I'm stuck.
3. When I'm done, reads `git diff` and the output I paste, points out issues with `file:line` and tells me how to fix them, hints first, answers last.
4. Repeats until done, then a final review and what's left.

## Updating and other install options

| To | Run |
|---|---|
| See every skill in this repo | `npx skills add thaisonzdx/skills --list` |
| Install for one agent only | `npx skills add thaisonzdx/skills --skill <name> -a claude-code` |
| Install for all your projects | `npx skills add thaisonzdx/skills --skill <name> -g` |
| Check for updates | `npx skills check` |
| Update | `npx skills update <name>` |

The repository is private: installing uses your own GitHub access (git credentials, GitHub CLI or SSH).

## Repository layout

```
skills/<name>/       one folder per skill: SKILL.md, references/, scripts/
.agents/skills/      skills installed for working on this repo: skill-creator, plus this repo's own skills
.claude/skills/      links to the .agents copies, for Claude Code
skills-lock.json     the version of each installed skill
```

Skills are written and tested with [skill-creator](https://github.com/anthropics/skills): each is run on sample cases with and without the skill and graded before it lands here. The test workspaces stay local.
