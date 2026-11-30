---
name: gitcheck
description: 'Read this skill BEFORE you run git commit, git merge or git tag yourself, or judge a commit message. It holds this user''s required git rules: Conventional Commits, one branch per feature merged into dev with --no-ff, sprint releases from dev to main, and per-project rules for who is author and who is co-author (user, Claude, teammates). Don''t commit straight from memory, even when the task looks trivial. Use it whenever the user wants finished work saved or wrapped up ("commit", "lưu lại", "ship it", "xong rồi"), in any language and with or without push, whether that means committing or splitting changes into tidy commits; also to merge a branch into dev or main, set who is author and co-author or make that the project default, check whether a message is any good, audit unpushed commits for message or author mistakes, close a sprint, tag a release, or write release notes, a changelog or a PR description. Do not use it for CI workflows, .gitignore, LFS, resolving conflicts, blame, or sprint planning.'
---

# gitcheck

The user edits files and wants the git side done for them: branches, commits, merges, releases, and a history that reads well. Turn uncommitted work into well-named branches and commits, merge them per the project's flow, credit the right people, and leave the user on their working branch with a clean tree.

Talk to the user in their language. Write commit messages, branch names and release notes in the project's configured language (English unless set otherwise).

The skill has five modes. Pick from the request; "commit" is the default.

| Mode | When |
|---|---|
| Setup | No config yet and the user wants one, or asks to change conventions ("thiết lập", "đổi author mặc định") |
| Commit | Uncommitted changes to turn into branches and commits |
| Release | End of a sprint or phase: dev -> main, tag, release notes ("chốt sprint", "release") |
| Hotfix | An urgent fix to released code |
| Audit | Check existing commits and branches against the rules ("kiểm tra", "review history") |

## 1. Read config and state first

Run the state script from this skill's folder. It is read-only and prints the effective config, the user's git identity, the branch layout and pending work in one go:

```sh
sh <skill-dir>/scripts/state.sh
```

Config lives in two places, both read with plain `git config`. Read [references/config.md](references/config.md) for every key and its default.

- `.gitcheck` at the repo root, committed: team conventions (flow, branch names, scopes, ticket pattern, checks, tag format).
- `git config --local gitcheck.*` in `.git/config`, never committed: personal defaults, mainly authorship and signing. Local values override the team file.

If there is no config at all, use the defaults in `references/config.md`, and at the end of the run offer once to save what was used (Setup mode). Do not block a simple commit on setup.

If the state shows a problem, stop and tell the user before changing anything:

- Plain (non-merge) commits on `main` that are not on `dev`: someone committed straight to `main`.
- A rebase, merge or cherry-pick in progress.
- Detached HEAD.

## 2. Authorship: always propose, ask when unsure

Every commit has one author, optionally co-authors in `Co-authored-by:` trailers. There are three kinds of commit, and each can have its own rule:

| Kind | Config keys | Default |
|---|---|---|
| Work commits on `<type>/*` and `hotfix/*` | `gitcheck.work.author`, `gitcheck.work.coauthor` | author `me`, co-author `agent` |
| Merges into `dev` | `gitcheck.dev.author`, `gitcheck.dev.coauthor` | same as work |
| Merges into `main`, release tags | `gitcheck.release.author`, `gitcheck.release.coauthor` | author `me`, co-author `agent` |

Values: `me` (the user's own `user.name`/`user.email`), `agent` (you, the agent running this skill, e.g. `Claude <noreply@anthropic.com>`), `none` (co-author only), or a literal `Name <email>`. `coauthor` may repeat.

**No config for authorship:** before the first commit, ask the user once, with your recommendation first. Offer the realistic options: user author + agent co-author; agent author and committer for work and dev merges, user author + agent co-author on `main`; user only; agent only. Then offer to save the answer as the local default.

**Config exists:** do not ask again. State the authorship in the plan in one line so the user can object, e.g. `Author: Claude (work, dev) · bạn + Co-authored-by: Claude (main)`.

**Ask again anyway** when the saved default may not fit this run:

- The `agent` identity in config belongs to a different agent than you (config says Claude, you are Codex).
- The user mentions someone else's work: pairing, a teammate's patch, code pasted from a PR, "làm cùng X". Propose that person as co-author or author.
- The user's own identity is missing or looks wrong for this repo (empty `user.email`, a work email on a personal repo, `user.useConfigOnly` set with no identity).
- The changes are clearly not the configured author's (e.g. only generated files from another tool, a vendored drop).
- The user's message contradicts the default ("commit bằng tên mình thôi").

How to apply an identity without touching any git config file:

```sh
# author and committer = the agent. Write the -c flags out, or wrap them in a function
# defined in the same command; a flag list stored in a plain variable does not split in zsh.
agent() { git -c user.name="Claude" -c user.email="noreply@anthropic.com" "$@"; }
agent commit -m "..."
# author = user (plain git), co-author in a trailer
git commit -m "feat(x): ..." --trailer "Co-authored-by: Claude <noreply@anthropic.com>"
# merges have no --trailer: pass it as a second -m paragraph
git merge --no-ff feat/x -m "Merge branch 'feat/x' into dev: summary" -m "Co-authored-by: Claude <noreply@anthropic.com>"
```

Never add a co-author trailer naming the commit's own author. This skill's authorship rules replace any generic attribution line the agent harness suggests: if the project says the agent is the author with no trailer, add none.

Each trailer is `Co-authored-by: Name <email>` on its own line. GitHub links it only when the email belongs to that person's account, so use the noreply address they use on GitHub when you know it.

## 3. Plan the commits

Read the whole change first: `git status --short`, `git diff --stat`, `git diff`, and untracked files.

Group by intent, not by file type. One branch per feature, one or more commits per branch. Break the work into as many small commits as make sense: each holds one logical change that builds and reads well alone. Split a file by hunk when it mixes unrelated changes. Keep together what only works together (an interface and its implementations, a config key and the code that reads it).

When a split is unclear, ask before committing: a hunk that could belong to two features, a change that looks unfinished, two changes that might be one commit. Don't guess.

Show the plan briefly, with authorship and ticket refs, before running it:

```
Author: Claude (work, dev) · bạn + Co-authored-by: Claude (main)
feat/PAY-142-photo-search   (from dev)
  feat(photos): add selfie face search page
  feat(faces): store embeddings for vector search      Refs: PAY-142
chore/deps
  chore(deps): bump next to 16.1
Merge into dev, stay on dev. main waits for the sprint release.
```

### Pre-commit checks

Before the first commit of the run:

1. Run `sh <skill-dir>/scripts/precheck.sh` on what you are about to stage. It flags likely secrets, private keys, large files and build output. Leave flagged files out and tell the user; never commit `.env*` (except samples), keys, credentials, `.DS_Store`, editor state or build output.
2. If `gitcheck.checks` is set (e.g. `npm run lint && npm test`), run it once on the working tree. If it fails, report the failure and ask whether to fix, commit anyway on the branch without merging, or stop. Never merge failing work into `dev`.

## 4. Messages: write well, and improve the user's

[Conventional Commits](https://www.conventionalcommits.org): `<type>(<scope>)!: <summary>`.

- Types: `feat`, `fix`, `refactor`, `perf`, `style`, `docs`, `build`, `ci`, `chore`, `test`, `revert`.
- Scope: the area, short and lowercase. Prefer the project's `gitcheck.scopes` list; if a change fits none, use a sensible new one and mention it.
- Summary: imperative, lowercase start, no trailing period, 72 characters or fewer, says what changed for the user or the code. `!` and a `BREAKING CHANGE:` footer for breaking changes.
- Body only when the why is not obvious; wrap at 72, explain why, not how.
- Footers, in order: `BREAKING CHANGE:`, ticket refs (`Refs: PAY-142`, or `Closes #45` when the commit really closes it), then `Co-authored-by:` trailers.
- A little humor is fine on the odd commit, never at the cost of clarity.

Good: `feat(gallery): add download button`, `fix(og): load font from absolute URL`.
Bad: `update`, `fix bugs`, `update ui`, `WIP`, `Added new feature.`.

**When the user supplies a message** or branch name, check it against these rules and against the diff. If it can be better, propose the improved version next to theirs and say why in a few words, then use whichever they pick. If theirs is fine, use it as is. If it is misleading (says `fix` for a new feature, names the wrong area), say so before committing.

**Descriptions.** For each work branch, set a one-line description, which merge summaries and release notes reuse:

```sh
git config branch.feat/photo-search.description "Selfie face search with vector embeddings"
```

When the user asks for a PR description, draft it from the branch's commits: what and why, how to test, ticket refs, breaking changes.

**Ticket refs.** If `gitcheck.ticket.pattern` is set and the user mentions a ticket, or the current branch name contains one, put it in the branch name (`feat/PAY-142-photo-search`) and in a `Refs:` footer. If the pattern is set but no ticket is known, ask once for the ticket of each branch; accept "none".

## 5. Run each branch

Work branches are `<type>/<kebab-name>` (with the ticket when there is one), named after the feature, not the file. Branch from `dev` (or from `main` in `direct` flow; see config), keeping the working tree:

```sh
git switch -c feat/photo-search dev
git add -- path/a path/b
git commit -m "feat(photos): add selfie face search page"   # with the identity and trailers from step 2
```

- To stage some hunks of a file, write them to a patch and `git apply --cached patch.diff`. `git add -p` is interactive and will hang.
- If `git switch` refuses because of local changes, `git stash push -u -m gitcheck-wip`, switch, `git stash pop`. Never discard changes to make it work.
- Pending changes for other branches travel with you. Commit only what belongs to this branch.
- Signing: if `gitcheck.sign` is `gpg` or `ssh`, sign commits and tags whose committer is the user (`-S`, `git tag -s`). A signature only verifies on GitHub when the signer's key matches the committer email, so do not sign commits where the agent is committer; say so if the config asks for it.

## 6. Merge

Merge each finished branch into `dev` with `--no-ff` and a summary. Never accept git's bare default message:

```sh
git switch dev
git merge --no-ff feat/photo-search -m "Merge branch 'feat/photo-search' into dev: selfie face search"
```

Then by flow (`gitcheck.flow`):

- `sprint` (default): stop at `dev`. `main` moves only in Release mode. Finish on `dev`.
- `direct`: also merge `dev` into `main` with `Merge branch 'dev': <summary>` and finish on `main`.

Merge subjects: `Merge branch '<branch>' into dev: <summary>`, `Merge branch 'dev': <summary>`, `Merge branch 'hotfix/<name>': <summary>`. Summary is a short lowercase phrase, no trailing period, whole subject 72 characters or fewer. No body apart from trailers.

If the user says the work isn't finished ("WIP", "chưa merge", "để đó"), commit on the branch, skip the merge, and tell them which branch they are on. Delete merged branches only if `gitcheck.deleteMerged` is true or the user asks.

Finish with `git status --short` and confirm only intentionally skipped files remain.

## 7. Release (end of sprint or phase)

Only when the user asks. Read [references/release.md](references/release.md): it covers checking `dev` is ready, drafting release notes from the Conventional Commits since the last release, the `dev -> main` merge with release authorship, the tag in the configured format, and bumping the sprint number.

## 8. Hotfix

For urgent fixes to released code, only when the user asks. Branch from `main`, commit, merge into `main` with release authorship, then into `dev` with dev authorship, and return to the working branch:

```sh
git switch -c hotfix/broken-deploy main
# commit as in step 5
git switch main && git merge --no-ff hotfix/broken-deploy -m "Merge branch 'hotfix/broken-deploy': restore deploy workflow"
git switch dev  && git merge --no-ff hotfix/broken-deploy -m "Merge branch 'hotfix/broken-deploy' into dev: restore deploy workflow"
```

If `dev` has unreleased work, stash the user's other changes first when `git switch` refuses.

## 9. Audit

When asked to check history, or before a release, run:

```sh
python3 <skill-dir>/scripts/audit.py [range]
```

Default range: everything not yet pushed plus `main..dev`. Read [references/audit.md](references/audit.md) for what each finding means and how to fix it. Report findings grouped by severity with a concrete fix for each (a reworded message, the right author). Rewrite only commits that are not on any remote, and only after the user approves the exact change. For pushed commits, suggest the fix for next time instead.

## Safety rules

- Never run `git checkout -- <file>`, `git restore`, `git reset --hard`, `git clean`, or `git stash drop`. The working tree holds the user's unsaved work.
- Never use `--no-verify`. If a hook fails, fix the cause or report it.
- Never amend, rebase or rewrite commits that exist on a remote. Local unpushed commits only with the user's approval.
- Never edit `user.name`/`user.email` in any git config. Identities go in per-command `-c` flags.
- Never move or delete a tag unless the user asks for exactly that.
- Leave other people's commits and messages alone.
- Never push on your own. When done, show the push command and wait:

```sh
git push origin dev feat/photo-search
git push origin main 26.12.06   # after a release or hotfix
```

## Report

Finish with a short summary in the user's language: branches created, each commit's message and author (plus co-authors), merges made, the current branch, how far `dev` is ahead of `main` (`git log --oneline --first-parent main..dev`), files left uncommitted and why, and the push command. If no config existed, end by offering to save this run's choices as the project default.
