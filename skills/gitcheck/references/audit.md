# Audit

`python3 scripts/audit.py [range]` prints one line per commit and the findings for it. Severity:

| Code | Severity | Finding | Fix |
|---|---|---|---|
| `direct-main` | error | Plain commit on `main` not via a merge | Stop. Ask the user. Usually: create `dev` work from it, never rewrite pushed `main`. |
| `secret` | error | Diff adds something that looks like a secret or private key | Unpushed: remove it from the commit (approval needed) and rotate the secret. Pushed: tell the user to rotate it now; history rewrite is their call. |
| `not-conventional` | warn | Subject is not `<type>(<scope>): <summary>` | Propose a reworded subject from the diff. |
| `subject-long` | warn | Subject over 72 characters | Propose a shorter one. |
| `subject-period` | warn | Subject ends with a period | Drop it. |
| `subject-case` | warn | Summary starts with a capital letter | Lowercase it (keep proper nouns and acronyms). |
| `merge-no-summary` | warn | Merge subject without `: <summary>` | Propose `Merge branch 'x' into dev: <summary>` from the branch's commits. |
| `unknown-scope` | info | Scope not in `gitcheck.scopes` | Fine if new; suggest adding it to the list or using an existing scope. |
| `self-coauthor` | warn | `Co-authored-by` names the commit's own author | Drop the trailer. |
| `author-mismatch` | warn | Author/co-authors differ from the configured rule for that commit kind | Show expected vs actual. Unpushed: offer `git commit --amend --author=...` or a reworded trailer. |
| `no-ticket` | info | Ticket pattern configured but the commit and branch have none | Ask whether there is a ticket. |
| `wip` | warn | Subject like `wip`, `tmp`, `update`, `fix bugs` | Propose a real message, or squash it into its neighbour if unpushed. |
| `unsigned` | info | Signing configured, user-committed commit is not signed | Sign future commits; re-signing pushed ones is not worth it. |

The script checks only what can be decided mechanically. Also look yourself at:

- Does the type match the diff? A `fix` that adds a whole feature, a `chore` that changes behaviour.
- Does the scope match the files touched?
- Commits that mix unrelated changes and would be clearer split.

## Rewriting

Only for commits that are on no remote (`git branch -r --contains <sha>` prints nothing). Get the user's approval for the exact new messages and authors first.

- Last commit: `git commit --amend -m "..."` (add `--author="Name <email>"` to change the author; with `-c user.name=... -c user.email=...` to change the committer).
- Older commits: there is no interactive rebase here. Use `git rebase --exec` with a small script, or rebuild the branch with `git cherry-pick` + amend. Explain the plan and keep a backup branch (`git branch backup/<name>`) before starting.

For pushed commits, report the finding and how to avoid it next time. Do not rewrite.

## Report format

```
gitcheck audit: main..dev (12 commits)
errors   0
warnings 3
  a1b2c3d  not-conventional  "Update gallery"            -> feat(gallery): add download button
  d4e5f6a  merge-no-summary  "Merge branch 'feat/x' ..." -> ... into dev: selfie face search
  0f9e8d7  author-mismatch   author Thai Son, expected Claude (work.author = agent)
info     1
  ...
Unpushed and fixable: a1b2c3d, d4e5f6a. Fix them?
```
