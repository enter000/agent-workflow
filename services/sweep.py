#!/usr/bin/env python3
"""Worktrees and local branches of the current repository that their merge request (GitLab) or pull request (GitHub) made useless.

Lists every one with the reason to remove or keep it; --apply removes the removable.
Removable: a branch whose commits are all in a merged MR or in the default branch; a worktree only when a merged MR
covers it; and nothing in the folder would be lost. The host is GitHub when origin is on github.com, GitLab otherwise.
"""
import glob
import json
import os
import re
import subprocess
import sys

KEEP = {"develop", "master", "main"}
# Ignored files that are rebuilt, not written by hand.
REBUILT = re.compile(r"(^|/)(node_modules|dist|build|coverage|storybook-static|preview|\.[\w-]*cache|\.vite|\.turbo|\.next|\.DS_Store|tsconfig\.tsbuildinfo)(/|$)")


def run(*cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout.strip("\n")


def git(*args, cwd=None):
    return run("git", *args, cwd=cwd)[1]


def ok(*args):
    return run("git", *args)[0] == 0


def worktrees():
    out = []
    for block in git("worktree", "list", "--porcelain").split("\n\n"):
        f = dict((l.split(" ", 1) + [""])[:2] for l in block.split("\n") if l)
        if f:
            out.append((f["worktree"], f["HEAD"], f.get("branch", "").replace("refs/heads/", ""), "locked" in f))
    return out


def on_github():
    return re.search(r"(^|[@/])github\.com[:/]", git("remote", "get-url", "origin")) is not None


GITHUB = False
MR = "MR"


def requests(branch):
    """The branch's merge or pull requests as {label, state: opened|merged|closed, sha, target, ref}; None: no answer."""
    if GITHUB:
        code, text = run("gh", "pr", "list", "--head", branch, "--state", "all", "--limit", "20", "--json", "number,state,headRefOid,baseRefName")
        if code:
            return None
        return [
            {"label": f"#{p['number']}", "state": {"OPEN": "opened", "MERGED": "merged"}.get(p["state"], "closed"),
             "sha": p["headRefOid"], "target": p["baseRefName"], "ref": f"refs/pull/{p['number']}/head"}
            for p in json.loads(text)
        ]
    code, text = run("glab", "api", f"projects/:id/merge_requests?source_branch={branch}&per_page=20")
    if code:
        return None
    return [
        {"label": f"!{m['iid']}", "state": m["state"], "sha": m["sha"], "target": m["target_branch"],
         "ref": f"refs/merge-requests/{m['iid']}/head"}
        for m in json.loads(text)
    ]


def merged(branch, sha, default, worktree=False):
    """(removable, reason)"""
    mrs = []
    if branch:
        mrs = requests(branch)
        if mrs is None:
            return False, ("GitHub" if GITHUB else "GitLab") + " did not answer"
    for m in mrs:
        if m["state"] == "opened":
            return False, f"{m['label']} is open"
    for m in mrs:
        if m["state"] == "merged":
            if m["sha"] == sha:
                return True, f"{m['label']} merged into {m['target']}"
            if ok("fetch", "-q", "origin", m["ref"]) and ok("merge-base", "--is-ancestor", sha, "FETCH_HEAD"):
                return True, f"{m['label']} merged into {m['target']}, the branch is behind it"
    if ok("merge-base", "--is-ancestor", sha, default):
        if not worktree:
            return True, f"all in {default}"
        if not any(m["state"] == "merged" for m in mrs):
            return False, f"no merged {MR}"
    ahead = git("rev-list", "--count", f"{default}..{sha}")
    if any(m["state"] == "merged" for m in mrs):
        return False, f"has commits its merged {MR} does not"
    return False, f"{ahead} commits not in {default}, " + (f"{MR} closed" if mrs else f"no {MR}")


def in_folder(path):
    """Reasons the folder itself must stay."""
    why = []
    changed = [l for l in git("status", "--porcelain", cwd=path).split("\n") if l]
    if changed:
        why.append(f"uncommitted: {len(changed)}")
    ignored = [l[3:] for l in git("status", "--porcelain", "--ignored", cwd=path).split("\n") if l.startswith("!! ")]
    own = [i for i in ignored if not REBUILT.search(i)]
    if own:
        why.append("ignored files: " + ", ".join(own[:3]))
    for f in glob.glob(os.path.expanduser("~/.claude/sessions/*.json")):
        try:
            s = json.load(open(f))
            os.kill(s["pid"], 0)
        except (OSError, ValueError, KeyError):
            continue
        if (s.get("cwd") + "/").startswith(path + "/"):
            why.append(f"session {s.get('name')}")
    for l in run("lsof", "-a", "-d", "cwd", "-Fcn")[1].split("\np"):
        name = re.search(r"\nn(.+)", l)
        cmd = re.search(r"\nc(.+)", l)
        if name and (name.group(1) + "/").startswith(path + "/"):
            why.append(f"process {cmd.group(1) if cmd else '?'}")
    return why


def main():
    global GITHUB, MR
    apply = "--apply" in sys.argv
    trees = worktrees()
    if not trees:
        sys.exit("not a git repository")
    GITHUB = on_github()
    MR = "PR" if GITHUB else "MR"
    git("fetch", "origin", "--prune", "-q")
    head = git("symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
    default = "origin/develop" if ok("rev-parse", "-q", "--verify", "origin/develop") else head
    if not default:
        sys.exit("no remote default branch")
    taken = {b for _, _, b, _ in trees}
    top = trees[0][0]
    here = os.path.realpath(git("rev-parse", "--show-toplevel"))
    for path, sha, branch, locked in trees[1:]:
        gone, why = merged(branch, sha, default, worktree=True)
        stay = in_folder(path) + (["locked"] if locked else []) + (["you are in it"] if os.path.realpath(path) == here else [])
        remove = gone and not stay
        print("remove" if remove else "keep  ", "worktree", os.path.relpath(path, top), f"[{branch or 'detached'}]", "—", "; ".join([why] + stay))
        if remove and apply:
            if not ok("worktree", "remove", path):
                print("       git refused, left as is")
            elif branch and branch not in KEEP:
                git("branch", "-D", branch)
    for line in git("for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads").split("\n"):
        branch, sha = line.split(" ")
        if branch in KEEP or branch in taken or f"origin/{branch}" == default:
            continue
        gone, why = merged(branch, sha, default)
        print("remove" if gone else "keep  ", "branch  ", branch, "—", why)
        if gone and apply:
            git("branch", "-D", branch)


if __name__ == "__main__":
    main()
