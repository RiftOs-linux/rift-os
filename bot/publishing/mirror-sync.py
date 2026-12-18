#!/usr/bin/env python3
"""Mirror the Rift repos from GitHub (the canonical public state) to Codeberg,
GitLab and the lab's Forgejo.

Source is GitHub, NOT /srv/rift: the working trees carry private work branches
(v1/*, integration, dated fix branches) that must never reach a public mirror.
Only the refs GitHub actually publishes are pushed: main, dev, hotfix/* and tags.

Bare mirrors are kept in $RIFT_MIRROR_STAGE/<repo>.git so each run is a fetch,
not a clone. The GitHub fetch runs as the `gh` user, the only holder of the push
key on this machine (lab-git-push keeps it unreadable by root, and so do we);
the pushes run as root, because the mirror tokens are root-only. Tokens come from
$RIFT_MIRROR_TOKENS (CODEBERG=, GITLAB=, FORGEJO=, see .env.example) and reach git
only through the environment, never argv.

  mirror-sync.py            every repo
  mirror-sync.py iso theme  those repos
  mirror-sync.py --check    report drift, push nothing
"""
import base64, os, pathlib, subprocess, sys

REPOS = ("account apps archive bot community desktop files handbook installer iso "
         "kernel settings store theme update website wine").split()
GITLAB_PATH = {"files": "rift-files", "update": "rift-update"}
STAGE = pathlib.Path(os.environ.get("RIFT_MIRROR_STAGE", "/var/tmp/rift/mirror"))
FORGEJO = os.environ.get("FORGEJO_PUSH_URL", "https://git.rift.example")
# what a public mirror may carry; anything else stays in the lab
WANTED = ("refs/heads/main", "refs/heads/dev", "refs/heads/hotfix/", "refs/tags/")

v = dict(l.strip().split("=", 1) for l in open(os.environ.get("RIFT_MIRROR_TOKENS", "/etc/rift-mirror/tokens.env")) if "=" in l)


def env_http(user, token):
    hdr = "Authorization: Basic " + base64.b64encode(f"{user}:{token}".encode()).decode()
    return os.environ | {"HOME": "/root", "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_COUNT": "1",
                         "GIT_CONFIG_KEY_0": "http.extraHeader", "GIT_CONFIG_VALUE_0": hdr}


def run(args, env=None, cwd=None):
    return subprocess.run(args, env=env, cwd=cwd, capture_output=True, text=True, timeout=600)


def as_gh(args):
    """git as the gh user: it alone can read the GitHub key."""
    return run(["sudo", "-u", "gh", "-H", "git",
                "-c", "safe.directory=" + str(STAGE) + "/*", *args])


def as_root(bare, args, env):
    """git as root on a gh-owned repo: say so, or git refuses the ownership."""
    return run(["git", "-c", f"safe.directory={bare}", "-C", str(bare), *args], env=env)


def wanted(ref):
    return any(ref == w or ref.startswith(w) for w in WANTED)


def refresh(repo):
    """Fetch the repo's published refs from GitHub into a bare mirror."""
    bare = STAGE / f"{repo}.git"
    url = f"git@github.com:RiftOs-linux/{repo}.git"
    if not bare.exists():
        bare.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["install", "-d", "-o", "gh", "-g", "gh", "-m", "755", str(bare)], check=True)
        r = as_gh(["init", "--bare", "-q", str(bare)])
        if r.returncode:
            return None, "init: " + r.stderr.strip()[:120]
        as_gh(["-C", str(bare), "remote", "add", "origin", url])
    as_gh(["-C", str(bare), "remote", "set-url", "origin", url])
    r = as_gh(["-C", str(bare), "fetch", "-q", "--prune", "--prune-tags", "--tags", "--force",
               "origin", "+refs/heads/*:refs/heads/*"])
    if r.returncode:
        return None, "fetch: " + (r.stderr.strip().splitlines() or [""])[-1][:120]
    out = as_gh(["-C", str(bare), "for-each-ref", "--format=%(refname)"]).stdout.split()
    return bare, sorted(r for r in out if wanted(r))


def push(bare, refs, url, user, token, check):
    env = env_http(user, token)
    have = {}
    r = run(["git", "ls-remote", url], env=env)
    if r.returncode:
        return "UNREACHABLE " + (r.stderr.strip().splitlines() or [""])[-1][:70]
    for line in r.stdout.splitlines():
        if "\t" in line:
            sha, ref = line.split("\t")
            have[ref] = sha[:7]
    want = {ref: as_root(bare, ["rev-parse", "--short=7", ref], env).stdout.strip()
            for ref in refs}
    behind = [r for r in want if have.get(r) != want[r]]
    extra = [r for r in have if wanted(r) and r not in want]
    if not behind and not extra:
        return "up to date (%d refs)" % len(want)
    if check:
        return "BEHIND: " + ", ".join(sorted(behind + ["-" + e for e in extra])[:6])
    spec = [f"+{r}:{r}" for r in refs] + [f":{e}" for e in extra]
    p = as_root(bare, ["push", "--atomic", url, *spec], env)
    if p.returncode:
        return "FAILED " + (p.stderr.strip().splitlines() or [""])[-1][:110]
    return "pushed %d ref(s)" % len(behind + extra)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    check = "--check" in sys.argv
    bad = 0
    for repo in (args or REPOS):
        bare, refs = refresh(repo)
        if bare is None:
            print(f"{repo}: github {refs}"); bad += 1; continue
        cb = push(bare, refs, f"https://codeberg.org/Rift-OS/{repo}.git", "rift", v["CODEBERG"], check)
        gl = push(bare, refs, f"https://gitlab.com/rift-os/{GITLAB_PATH.get(repo, repo)}.git",
                  "oauth2", v["GITLAB"], check)
        fj = (push(bare, refs, f"{FORGEJO}/Rift-OS/{repo}.git",
                   "rift-mirror", v["FORGEJO"], check) if v.get("FORGEJO") else "no token")
        for s in (cb, gl, fj):
            if s.startswith(("FAILED", "UNREACHABLE", "BEHIND")):
                bad += 1
        print(f"{repo:<11} ({len(refs)} refs) | codeberg {cb} | gitlab {gl} | forgejo {fj}")
    return 1 if bad else 0


sys.exit(main())
