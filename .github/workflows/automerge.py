#!/usr/bin/env python3
"""Merge finished AI pull requests from GitHub's cloud. The same rules that passed in MAB-P.

Goes in each repository as .github/workflows/automerge.py, beside auto-merge.yml. Both paths are protected, so
only Mason can change them. Runs only the copy on main. It reads a pull request as data and never runs its code.

One switch decides who merges: the merger= line in .autosync.conf on main (studio, cloud or none; studio if absent).
The Studio's job reads the same line, so there is never a time when both merge or a separate switch to forget.
Unless the line says cloud, this only reports what it would have done.

Anything it can't read or doesn't recognize stops the merge. It never overrides a protected path: Mason merges those.
"""
import json, os, re, subprocess, sys, time
from datetime import datetime, timezone

DEFAULT_HELD = (r"(^|/)(CLAUDE|AGENTS)\.md$|^(AUTOSYNC\.md|\.autosync\.conf|ROUTING\.md|START-HERE\.md)$"
                r"|^\.claude/(hooks/|settings[^/]*\.json$)|^\.github/workflows/|^(00-governance|governance|decisions|baseline)/")
LEAK = re.compile(r"(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9_-]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}"
                  r"|-----BEGIN [A-Z ]*PRIVATE KEY|(API_KEY|SECRET|TOKEN|PASSWORD)[A-Z_]*=[^ $\"{]{8,})")
AI_BRANCH = re.compile(r"^(codex|claude|chatgpt)/")
ADOPT_SINCE = "2026-12-13T00:00:00Z"
GOOD_CHECKS = {"success", "neutral", "skipped"}
OWN_CHECK = "auto-merge"
STUCK_HOURS = 24      # a conflict or failed check nobody fixed for this long makes the run fail, so the alarm hears


class Unknown(Exception):
    """Something could not be read, so nothing may be merged on it."""


def run(args, data=None):
    p = subprocess.run(args, input=data, capture_output=True, text=True, errors="replace")
    if p.returncode:
        raise Unknown(f"{' '.join(args[:3])}: {p.stderr.strip()[:200]}")
    return p.stdout


def api(path, *extra, data=None):
    args = ["gh", "api", path, *extra]
    if data is not None:
        args += ["--input", "-"]
    out = run(args, json.dumps(data) if data is not None else None)
    try:
        return json.loads(out) if out.strip() else None
    except ValueError:
        raise Unknown(f"unreadable answer from {path}")


def pages(path, key=None):
    sep, page, got = "&" if "?" in path else "?", 1, []
    while True:
        r = api(f"{path}{sep}per_page=100&page={page}")
        rows = r[key] if key else r
        got += rows
        if len(rows) < 100:
            return got
        page += 1


def settings(text):
    """Rules from .autosync.conf text. An unknown merger value is an error, not a default."""
    vals = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            vals.setdefault(k.strip(), []).append(v.strip())
    merger = (vals.get("merger") or ["studio"])[-1]
    if merger not in ("studio", "cloud", "none"):
        raise Unknown(f"merger={merger} is not a known value")
    need = set(vals.get("require-check") or [])
    if merger == "cloud" and not need:
        raise Unknown("merger=cloud needs a require-check= line: a check's name, or none if that was decided")
    try:      # a repository's own list only adds to the built-in one
        held = re.compile("|".join([DEFAULT_HELD] + [h for h in vals.get("held", []) if h]))
    except re.error as e:
        raise Unknown(f"held= can't be read: {e}")
    return {"merger": merger, "held": held, "authors": set(vals.get("merge-author") or ["RTEOS"]),
            "required": need - {"none"}}


def decide(pr, conf, repo, default, paths, added, checks):
    """Return (merge | hold | wait | ignore, reason, label). Pure, so it can be tested without GitHub."""
    labels = {l["name"] for l in pr["labels"]}
    ours = "auto-sync" in labels or (pr["created_at"] >= ADOPT_SINCE and (
        "[auto-sync]" in pr["title"].lower() or AI_BRANCH.match(pr["head"]["ref"])))
    if pr["state"] != "open" or not ours:
        return "ignore", "not managed here", None
    if pr["draft"]:
        return "ignore", "still a draft", None
    if (pr["head"].get("repo") or {}).get("full_name") != repo:
        return "hold", "comes from another repository", "needs-mason"
    if pr["user"]["login"] not in conf["authors"]:
        return "hold", "opened by an account that isn't on the list", "needs-mason"
    if pr["base"]["ref"] != default:
        return "hold", "doesn't target the main copy", "needs-mason"
    if not paths:
        return "hold", "no changed files found", "needs-ai"
    held = [p for p in paths if conf["held"].search(p)]
    if held:
        return "hold", f"{len(held)} protected path(s)", "needs-mason"
    if any(LEAK.search(l) for l in added):
        return "hold", "possible password or key", "needs-ai"
    state = {}
    for name, status in checks:
        if name != OWN_CHECK:
            state.setdefault(name, []).append(status)
    if any(s not in GOOD_CHECKS and s != "pending" for v in state.values() for s in v):
        return "hold", "a check failed", "needs-ai"
    if any("pending" in v for v in state.values()):
        return "wait", "a check is still running", None
    if conf["required"] - set(state):
        return "wait", "a required check hasn't reported", None
    if any(s != "success" for name in conf["required"] for s in state[name]):
        return "hold", "a required check was skipped", "needs-ai"
    if pr.get("mergeable") is None:
        return "wait", "GitHub is still working out conflicts", None
    if not pr["mergeable"]:
        return "hold", "conflicts with main", "needs-ai"
    return "merge", "all rules passed", None


def read_changes(base, head):
    """File names and added lines. Renames count as a delete plus an add, so an old protected name is seen."""
    run(["git", "fetch", "-q", "--no-tags", "origin", base, head])
    names = run(["git", "-c", "core.quotepath=off", "diff", "--no-renames", "--name-only", "-z", f"{base}...{head}"])
    diff = run(["git", "diff", "--no-renames", "--no-ext-diff", "--no-textconv", f"{base}...{head}"])
    return [n for n in names.split("\0") if n], [l for l in diff.splitlines() if l.startswith("+")]


def read_checks(repo, sha):
    out = [(c["name"], c["conclusion"] if c["status"] == "completed" else "pending")
           for c in pages(f"repos/{repo}/commits/{sha}/check-runs", "check_runs")]
    out += [(s["context"], s["state"]) for s in api(f"repos/{repo}/commits/{sha}/status?per_page=100")["statuses"]]
    return out


def hours_old(repo, sha):
    when = api(f"repos/{repo}/commits/{sha}")["commit"]["committer"]["date"]
    return (datetime.now(timezone.utc) - datetime.fromisoformat(when.replace("Z", "+00:00"))).total_seconds() / 3600


def main_now(repo, default):
    return api(f"repos/{repo}/commits/{default}")["sha"]


def conf_at(sha):
    run(["git", "fetch", "-q", "--no-tags", "origin", sha])
    if not run(["git", "ls-tree", "--name-only", sha, ".autosync.conf"]).strip():
        return settings("")
    return settings(run(["git", "show", f"{sha}:.autosync.conf"]))


def look(repo, default, n):
    pr = api(f"repos/{repo}/pulls/{n}")
    for _ in range(6):
        if pr["mergeable"] is not None or pr["state"] != "open":
            break
        time.sleep(5)
        pr = api(f"repos/{repo}/pulls/{n}")
    base, head = main_now(repo, default), pr["head"]["sha"]
    conf = conf_at(base)
    paths, added = read_changes(base, head)
    return (pr, base, head, conf) + decide(pr, conf, repo, default, paths, added, read_checks(repo, head))


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    default = api(f"repos/{repo}")["default_branch"]
    mode = conf_at(main_now(repo, default))["merger"]
    print(f"merger={mode}: " + ("merging is on here" if mode == "cloud" else "report only, nothing will change"))
    bad = 0
    for item in pages(f"repos/{repo}/pulls?state=open&sort=created&direction=asc"):
        n = item["number"]
        try:
            pr, base, head, conf, what, why, label = look(repo, default, n)
            if what == "merge" and conf["merger"] == "cloud":
                # Look again right before merging. Any change since the first look means wait for the next run.
                pr2, base2, head2, conf2, what2, why2, _ = look(repo, default, n)
                if (base2, head2, what2, conf2["merger"]) != (base, head, "merge", "cloud"):
                    what, why = "wait", "something changed while checking"
                else:
                    # GitHub refuses the merge itself if the head is no longer the one that was checked.
                    done = api(f"repos/{repo}/pulls/{n}/merge", "-X", "PUT", data={"sha": head, "merge_method": "merge"})
                    if not done or not done.get("merged"):
                        raise Unknown("GitHub didn't confirm the merge")
                    if api(f"repos/{repo}/compare/{head}...{default}")["status"] not in ("ahead", "identical"):
                        raise Unknown("merged, but not found on main when read back")
                    what = "merged"
            elif what == "hold" and conf["merger"] == "cloud" and label:
                api(f"repos/{repo}/issues/{n}/labels", "-X", "POST", data={"labels": [label]})
                if label == "needs-ai" and hours_old(repo, head) > STUCK_HOURS:
                    bad += 1
                    why += f", waiting more than {STUCK_HOURS} hours"
            if what != "ignore":
                print(f"#{n} {head[:7]}: {what}, {why}")
        except (Unknown, KeyError, TypeError) as e:
            bad += 1
            print(f"#{n}: NOT merged, couldn't be checked: {e}")
    if bad:
        sys.exit(1)      # the run fails, so the alarm hears a failure


if __name__ == "__main__":
    try:
        main()
    except (Unknown, KeyError, TypeError) as e:
        sys.exit(f"Nothing merged: {e}")
