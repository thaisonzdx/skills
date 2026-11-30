#!/usr/bin/env python3
"""gitcheck audit: check commits against the gitcheck rules. Read-only.

Usage: python3 audit.py [RANGE ...]
  RANGE defaults to: unpushed commits on all branches + <main>..<dev>.
  Any git rev-list range works: main..dev, HEAD~10..HEAD, v1.2.0..main
See references/audit.md for what each finding means.
"""
import re
import subprocess
import sys

US, RS = "\x02", "\x03"


def git(*args, check=False):
    r = subprocess.run(["git", *args], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(r.stderr.strip() or f"git {' '.join(args)} failed")
    return r.stdout.strip()


def cfg(key, default=None, multi=False):
    """Local value wins over the team file (.gitcheck)."""
    top = git("rev-parse", "--show-toplevel")
    for src in (["--local"], ["-f", f"{top}/.gitcheck"]):
        out = git("config", *src, "--get-all" if multi else "--get", key)
        if out:
            return out.splitlines() if multi else out
    return default


git("rev-parse", "--git-dir", check=True)
MAIN, DEV = cfg("gitcheck.main", "main"), cfg("gitcheck.dev", "dev")
TICKET = cfg("gitcheck.ticket.pattern")
SIGN = cfg("gitcheck.sign", "off")
SCOPES = (cfg("gitcheck.scopes") or "").split()
ME = f"{git('config', 'user.name')} <{git('config', 'user.email')}>"
AGENT = cfg("gitcheck.agent")
HAS_RULES = any(cfg(f"gitcheck.{k}.{f}") for k in ("work", "dev", "release") for f in ("author", "coauthor"))


def ident(v):
    v = v.strip()
    if v == "me":
        return ME
    if v == "agent":
        return AGENT  # None when unknown: compared loosely below
    if v == "none":
        return None
    return v


def rule(kind):
    base = {"work": ("me", ["agent"]), "dev": None, "release": ("me", ["agent"])}
    a = cfg(f"gitcheck.{kind}.author")
    c = cfg(f"gitcheck.{kind}.coauthor", multi=True)
    if kind == "dev" and a is None and c is None:
        return rule("work")
    d = base[kind] or base["work"]
    return (a or d[0], c if c is not None else d[1])


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def ref_exists(r):
    return bool(git("rev-parse", "-q", "--verify", r))


ranges = sys.argv[1:]
shas = []
if ranges:
    for r in ranges:
        shas += git("rev-list", "--reverse", *r.split()).splitlines()
else:
    if git("remote"):
        shas += git("rev-list", "--reverse", "--branches", "--not", "--remotes").splitlines()
    if ref_exists(MAIN) and ref_exists(DEV):
        shas += git("rev-list", "--reverse", f"{MAIN}..{DEV}").splitlines()
        shas += git("rev-list", "--reverse", "--no-merges", "--first-parent", f"{DEV}..{MAIN}").splitlines()
    if not shas:
        shas = git("rev-list", "--reverse", "-n", "30", "HEAD").splitlines()
seen, order = set(), []
for s in shas:
    if s and s not in seen:
        seen.add(s)
        order.append(s)

main_fp = set(git("rev-list", "--first-parent", MAIN).splitlines()) if ref_exists(MAIN) else set()
direct = set(git("rev-list", "--no-merges", "--first-parent", f"{DEV}..{MAIN}").splitlines()) \
    if ref_exists(MAIN) and ref_exists(DEV) else set()

CONV = re.compile(r"^(feat|fix|refactor|perf|style|docs|build|ci|chore|test|revert)(\(([a-z0-9][a-z0-9._/-]*)\))?!?: (.+)$")
WIP = re.compile(r"^(wip|tmp|temp|update|updates|fix|fixes|fix bugs?|changes|misc|test|asdf|\.)\b.{0,12}$", re.I)
MERGE = re.compile(r"^Merge (branch|remote-tracking branch|pull request) ")
SECRET = re.compile(r"^\+.*(-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_\w{40,}"
                    r"|xox[abpr]-[\w-]{10,}|sk_live_\w{16,}|AIza[\w-]{35}|\"private_key\": *\")", re.M)

fmt = US.join(["%H", "%h", "%P", "%an <%ae>", "%cn <%ce>", "%G?", "%s", "%b"]) + RS
counts = {"error": 0, "warn": 0, "info": 0}
lines = []
for sha in order:
    raw = git("show", "-s", f"--format={fmt}", sha).rstrip(RS)
    H, h, parents, author, committer, sig, subj, body = raw.split(US)
    is_merge = len(parents.split()) > 1
    found = []

    def add(sev, code, msg=""):
        counts[sev] += 1
        found.append(f"{sev:5} {code}" + (f"  {msg}" if msg else ""))

    coauthors = re.findall(r"^Co-authored-by:\s*(.+)$", body, re.M | re.I)
    if H in direct:
        add("error", "direct-main", f"plain commit on {MAIN}")
    if not is_merge:
        diff = git("show", "--format=", "-U0", sha)
        if SECRET.search(diff):
            add("error", "secret", "diff adds something that looks like a secret")
        m = CONV.match(subj)
        if not m:
            add("warn", "wip" if WIP.match(subj) else "not-conventional", repr(subj))
        else:
            summary = m.group(4)
            if summary[:1].isupper() and not re.match(r"^[A-Z0-9]{2,}\b", summary):
                add("warn", "subject-case")
            if SCOPES and m.group(3) and m.group(3) not in SCOPES:
                add("info", "unknown-scope", m.group(3))
        if TICKET and not re.search(TICKET, subj + "\n" + body):
            branches = git("branch", "--contains", sha, "--format=%(refname:short)")
            if not re.search(TICKET, branches):
                add("info", "no-ticket")
    else:
        if MERGE.match(subj) and not re.search(r": \S", subj.split("'", 2)[-1] if "'" in subj else subj):
            add("warn", "merge-no-summary", repr(subj))
    if len(subj) > 72:
        add("warn", "subject-long", f"{len(subj)} chars")
    if subj.endswith("."):
        add("warn", "subject-period")
    if any(norm(c) == norm(author) for c in coauthors):
        add("warn", "self-coauthor")

    if HAS_RULES:
        kind = "work" if not is_merge else ("release" if H in main_fp else "dev")
        exp_a, exp_c = rule(kind)
        ea = ident(exp_a)
        if ea and norm(ea) != norm(author):
            add("warn", "author-mismatch", f"{kind}: author {author}, expected {ea}")
        elif exp_a == "agent" and not ea and norm(author) == norm(ME):
            add("warn", "author-mismatch", f"{kind}: author is the user, expected the agent")
        want = [ident(c) for c in exp_c if c.strip() != "none"]
        want = [w for w in want if w]
        have = {norm(c) for c in coauthors}
        missing = [w for w in want if norm(w) not in have and norm(w) != norm(author)]
        extra = [c for c in coauthors if norm(c) not in {norm(w) for w in want}]
        if "agent" in [c.strip() for c in exp_c] and not AGENT and not coauthors and exp_a != "agent":
            missing.append("the agent")
        if missing:
            add("warn", "author-mismatch", f"{kind}: missing co-author {', '.join(missing)}")
        if extra and not ("agent" in [c.strip() for c in exp_c] and not AGENT):
            add("warn", "author-mismatch", f"{kind}: unexpected co-author {', '.join(extra)}")

    if SIGN in ("gpg", "ssh") and norm(committer) == norm(ME) and sig in ("N", ""):
        add("info", "unsigned")

    pushed = "pushed" if git("branch", "-r", "--contains", sha) else "local"
    head = f"{h} {pushed:6} {author.split(' <')[0][:14]:14} {subj[:70]}"
    lines.append(head + "".join(f"\n        {f}" for f in found))

label = " ".join(ranges) if ranges else f"unpushed + {MAIN}..{DEV}"
print(f"gitcheck audit: {label} ({len(order)} commits)")
print(f"config rules: {'yes' if HAS_RULES else 'no (authorship not checked)'}; ticket: {TICKET or 'off'}; sign: {SIGN}")
print("\n".join(lines) if lines else "(no commits)")
print(f"errors {counts['error']}  warnings {counts['warn']}  info {counts['info']}")
sys.exit(1 if counts["error"] else 0)
