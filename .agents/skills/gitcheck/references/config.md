# gitcheck config

Two files, one format. Both are git-config (INI) files, so plain `git config` reads and writes them and no YAML parser is needed.

| Where | Committed | Holds | Read with |
|---|---|---|---|
| `.gitcheck` at repo root | yes | team conventions | `git config -f .gitcheck --get-regexp '^gitcheck\.'` |
| `.git/config` | no | personal defaults: authorship, signing | `git config --local --get-regexp '^gitcheck\.'` |

For the same key, the local value wins. Any key may live in either file, but keep personal emails out of `.gitcheck`: it is public with the repo.

## Keys

| Key | Default | Meaning |
|---|---|---|
| `gitcheck.flow` | `sprint` | `sprint`: work merges into `dev`, `dev -> main` only on release. `direct`: every run also merges `dev -> main`. |
| `gitcheck.main` | `main` | Release branch name. |
| `gitcheck.dev` | `dev` | Integration branch name. |
| `gitcheck.language` | `en` | Language of commit messages, branch names, release notes. |
| `gitcheck.scopes` | (none) | Space-separated preferred scopes, e.g. `gallery photos auth deps agents`. |
| `gitcheck.ticket.pattern` | (none) | Extended regex for ticket ids, e.g. `[A-Z]+-[0-9]+` (Jira) or `#[0-9]+` (GitHub). Unset = no ticket handling. |
| `gitcheck.ticket.footer` | `Refs` | Footer key for ticket refs. |
| `gitcheck.checks` | (none) | Shell command run before committing, e.g. `npm run lint && npm test`. |
| `gitcheck.deleteMerged` | `false` | Delete work branches after they are merged into `dev`. |
| `gitcheck.tag.format` | `YY.MM.DD` | Release tag: `YY.MM.DD`, `YY.MM.n` (n-th release of the month), `sprint-N`, or `semver` (bump from Conventional Commits). |
| `gitcheck.sprint.current` | (none) | Current sprint number; Release mode bumps it. |
| `gitcheck.sprint.goal` | (none) | Optional one-line sprint goal, used as the tag/release title. |
| `gitcheck.changelog` | (none) | Path such as `CHANGELOG.md` to prepend release notes to on release. Unset = notes go in the tag message only. |
| `gitcheck.work.author` | `me` | Author of work commits. |
| `gitcheck.work.coauthor` | `agent` | Co-author(s) of work commits; repeatable; `none` for nobody. |
| `gitcheck.dev.author` | = work | Author of merges into `dev`. |
| `gitcheck.dev.coauthor` | = work | Co-author(s) of merges into `dev`. |
| `gitcheck.release.author` | `me` | Author of merges into `main` and of release tags. |
| `gitcheck.release.coauthor` | `agent` | Co-author(s) on `main` merges. |
| `gitcheck.agent` | (none) | Identity used for `agent`, e.g. `Claude <noreply@anthropic.com>`. Unset = the running agent uses its own standard identity. |
| `gitcheck.sign` | `off` | `off`, `gpg` or `ssh`. Personal: keep it local. |
| `gitcheck.confirmed` | (none) | Date the user last confirmed the authorship defaults (`YYYY-MM-DD`). |

Identity values: `me`, `agent`, `none` (co-author only), or `Name <email>`.

Known agent identities:

| Agent | Identity |
|---|---|
| Claude | `Claude <noreply@anthropic.com>` |
| Codex | `Codex <codex@users.noreply.github.com>` |
| Copilot | `Copilot <223556219+Copilot@users.noreply.github.com>` |

## Example

`.gitcheck` (committed):

```ini
[gitcheck]
	flow = sprint
	scopes = gallery photos faces auth seo i18n functions deps agents
	checks = npm run lint
	tag.format = YY.MM.DD
[gitcheck "ticket"]
	pattern = [A-Z]+-[0-9]+
```

Note that dotted keys like `ticket.pattern` are a subsection in INI form: `[gitcheck "ticket"] pattern = ...`. Writing with `git config` handles that for you.

Personal defaults (local):

```sh
git config --local gitcheck.work.author agent
git config --local gitcheck.work.coauthor none
git config --local gitcheck.release.author me
git config --local gitcheck.release.coauthor agent
git config --local gitcheck.confirmed 2026-11-30
```

## Setup mode

1. Run `state.sh` and look at the history: `git log --format='%an <%ae> | %cn | %s' -n 30` and recent trailers. Infer what the project already does (who authors, whether `dev` exists, scopes in use, tag format from `git tag`).
2. Propose a config built from that, one short block, recommended choices first. Ask only about what you cannot infer: authorship, flow, tickets, checks, signing.
3. After the user confirms, write team keys with `git config -f .gitcheck ...` and personal keys with `git config --local ...`. Set `gitcheck.confirmed` to today.
4. `.gitcheck` is a new file in the working tree: commit it like any change (`chore(agents): add gitcheck config`), or add it to `.git/info/exclude` if the user wants it private.
5. Create `dev` from `main` if it does not exist and the flow needs it (`git branch dev main`); create it from `origin/dev` if that exists.
