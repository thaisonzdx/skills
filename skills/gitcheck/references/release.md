# Release: dev -> main

Run only when the user asks to release, close a sprint or phase ("chốt sprint", "release", "merge vào main").

## 1. Check dev is ready

```sh
git log --oneline --first-parent main..dev     # what this release carries
python3 <skill-dir>/scripts/audit.py main..dev      # problems to fix before release
```

- Nothing in `main..dev`: tell the user there is nothing to release.
- Unmerged work branches the user may have forgotten: `git branch --no-merged dev`. Mention them; do not merge them without asking.
- Run `gitcheck.checks` on `dev` if set. Do not release failing work without the user's explicit go-ahead.
- Audit errors (secrets, commits straight on `main`) block the release until the user decides.

## 2. Draft release notes

Group the commits in `main..dev` (no merges) by type:

```sh
git log --no-merges --format='%s%n%b%x00' main..dev
```

```markdown
## 26.12.06 — Sprint 14: selfie photo search

### Breaking changes
- api: photo URLs now require a signed token (PAY-150)

### Features
- photos: add selfie face search page (PAY-142)
- gallery: add download button

### Fixes
- og: load font from absolute URL

### Other
- deps: bump next to 16.1
```

- Breaking changes first (`!` or `BREAKING CHANGE:`), then `feat`, then `fix`, then `perf`; fold `refactor`, `build`, `ci`, `chore`, `docs`, `style`, `test` into "Other" or drop them if they don't matter to readers.
- One line per change, rewritten for a reader: scope, then what changed. Add ticket ids from `Refs:` footers.
- Use branch descriptions (`git config branch.<name>.description`) to name larger features.
- Show the draft to the user and take their edits before releasing.

## 3. Merge and tag

Merge with the release authorship from config (default: the user as author, the agent as co-author):

```sh
git switch main
git merge --no-ff dev -m "Merge branch 'dev': selfie search, download button, og font" \
  -m "Co-authored-by: Claude <noreply@anthropic.com>"
```

The summary names the main items of the release, lowercase, whole subject 72 characters or fewer.

Tag with the configured format, annotated, on the merge commit, with the notes as the message:

| `gitcheck.tag.format` | Example | How |
|---|---|---|
| `YY.MM.DD` (default) | `26.12.06` | today's date; if taken, append `.2` |
| `YY.MM.n` | `26.12.3` | n = number of existing `YY.MM.*` tags + 1 |
| `sprint-N` | `sprint-14` | `gitcheck.sprint.current` |
| `semver` | `v1.4.0` | from the last `v*` tag: major if any breaking change, else minor if any `feat`, else patch |

```sh
git tag -a 26.12.06 --cleanup=verbatim -F notes.md     # -s instead of -a when gitcheck.sign is set and the user is the tagger
```

`--cleanup=verbatim` is needed with `-F`: by default git strips every line starting with `#` from a tag message, which deletes the Markdown headings of the notes.

Write `notes.md` to a temporary path, not the repo. If `gitcheck.changelog` is set, prepend the notes to that file and commit it on `dev` first as `docs(changelog): release 26.12.06`, then merge.

## 4. After the release

- `git switch dev`. `main` and `dev` now have the same tree.
- If `gitcheck.sprint.current` is set, bump it: `git config --local gitcheck.sprint.current 15` (or in `.gitcheck` if that is where it lives, then commit that change on `dev`). Ask for the new sprint goal if the project uses one.
- Show the push command and wait:

```sh
git push origin main dev 26.12.06
```
