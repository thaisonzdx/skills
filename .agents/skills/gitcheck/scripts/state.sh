#!/bin/sh
# gitcheck state: effective config, identity, branches and pending work. Read-only.
# Usage: sh state.sh
top=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "not a git repository"; exit 1; }
cd "$top" || exit 1

cfg() { # cfg KEY DEFAULT -> local value, else team value, else default
  v=$(git config --local --get "$1" 2>/dev/null) || \
  v=$( [ -f .gitcheck ] && git config -f .gitcheck --get "$1" 2>/dev/null) || v=$2
  printf '%s' "$v"
}
main=$(cfg gitcheck.main main)
dev=$(cfg gitcheck.dev dev)

echo "== config"
found=0
if [ -f .gitcheck ]; then
  git config -f .gitcheck --get-regexp '^gitcheck\.' | sed 's/^/team   /'; found=1
fi
if git config --local --get-regexp '^gitcheck\.' >/dev/null 2>&1; then
  git config --local --get-regexp '^gitcheck\.' | sed 's/^/local  /'; found=1
fi
[ $found = 0 ] && echo "(none: defaults apply, see references/config.md)"

echo "== identity"
echo "user   $(git config user.name 2>/dev/null || echo '<unset>') <$(git config user.email 2>/dev/null || echo unset)>"
[ "$(git config --bool user.useConfigOnly 2>/dev/null)" = true ] && echo "user.useConfigOnly = true"
echo "sign   commit.gpgsign=$(git config commit.gpgsign 2>/dev/null || echo unset) gpg.format=$(git config gpg.format 2>/dev/null || echo openpgp)"

echo "== repo"
echo "branch $(git branch --show-current 2>/dev/null || echo '(detached)')"
gd=$(git rev-parse --git-dir)
for f in rebase-merge rebase-apply MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD; do
  [ -e "$gd/$f" ] && echo "IN PROGRESS: $f"
done
if ! git rev-parse -q --verify HEAD >/dev/null; then echo "no commits yet"; fi
for b in "$main" "$dev"; do
  if git rev-parse -q --verify "refs/heads/$b" >/dev/null; then echo "local  $b"
  elif git rev-parse -q --verify "refs/remotes/origin/$b" >/dev/null; then echo "remote-only origin/$b"
  else echo "missing $b"; fi
done
echo "remotes $(git remote | tr '\n' ' ')"

if git rev-parse -q --verify "refs/heads/$main" >/dev/null && git rev-parse -q --verify "refs/heads/$dev" >/dev/null; then
  echo "== $dev ahead of $main (first-parent)"
  git log --oneline --first-parent "$main..$dev" | head -20
  direct=$(git log --oneline --no-merges --first-parent "$dev..$main")
  [ -n "$direct" ] && { echo "!! plain commits on $main not in $dev:"; echo "$direct"; }
  echo "== branches not merged into $dev"
  git branch --no-merged "$dev" --format='%(refname:short)' | grep -v -x -e "$main" -e "$dev"
fi

echo "== unpushed commits"
if [ -n "$(git remote)" ]; then git log --oneline --branches --not --remotes | head -20
else echo "(no remote)"; fi

echo "== last tags"
git tag --sort=-creatordate | head -5

echo "== working tree"
git status --short | head -60
n=$(git status --short | wc -l | tr -d ' ')
[ "$n" -gt 60 ] && echo "... $n entries"
exit 0
