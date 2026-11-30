#!/bin/sh
# gitcheck precheck: flag files that should not be committed. Read-only.
# Usage: sh precheck.sh [path ...]   (default: all changed and untracked files)
# Exit 1 if anything is flagged.
top=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "not a git repository"; exit 1; }
cd "$top" || exit 1
MAX_KB=${GITCHECK_MAX_KB:-5120}

if [ $# -gt 0 ]; then files=$(printf '%s\n' "$@")
else files=$( { git diff --name-only HEAD 2>/dev/null || git diff --name-only; git diff --name-only --cached; git ls-files --others --exclude-standard; } | sort -u)
fi

SECRET='(-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}|gh[ousr]_[A-Za-z0-9]{36}|xox[abpr]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{20,}|sk_live_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{35}|"private_key": *"|(api[_-]?key|secret|token|passw(or)?d)["'"'"' ]*[:=] *["'"'"'][^"'"'"' ]{12,})'

out=$(echo "$files" | while IFS= read -r f; do
  [ -z "$f" ] && continue
  case "$f" in
    (.env.sample|.env.example|*.env.sample|*.env.example) ;;
    (.env|.env.*|*/.env|*/.env.*) echo "local-file  $f"; continue ;;
    (*.pem|*.key|*.p12|*.pfx|*.keystore|*.jks|id_rsa*|id_ed25519*|serviceAccountKey*.json|*credentials*.json) echo "key-file  $f"; continue ;;
    (.DS_Store|*/.DS_Store|*.swp|*~|.idea/*|*/.idea/*|.vscode/settings.json) echo "local-file  $f"; continue ;;
    (node_modules/*|*/node_modules/*|dist/*|build/*|out/*|.next/*|target/*|bin/*|*.pyc|__pycache__/*|*/__pycache__/*) echo "build-output  $f"; continue ;;
  esac
  [ -f "$f" ] || continue
  kb=$(( $(wc -c < "$f") / 1024 ))
  [ "$kb" -gt "$MAX_KB" ] && echo "large-file  $f (${kb} KB)"
  if git ls-files --error-unmatch -- "$f" >/dev/null 2>&1; then
    git diff HEAD -- "$f" 2>/dev/null | grep '^+' | grep -Eiq "$SECRET" && echo "secret?  $f"
  else
    grep -Eiq "$SECRET" "$f" 2>/dev/null && echo "secret?  $f"
  fi
done)
if [ -n "$out" ]; then echo "$out"; exit 1; fi
echo "precheck: nothing flagged"
