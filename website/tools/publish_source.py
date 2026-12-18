#!/usr/bin/python3 -I
"""Publish the reviewed website main checkout from the Rift release host."""

import base64
import fcntl
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

CHECKOUT = Path("/srv/rift-source-publisher/website")
GIT_CREDENTIALS = Path("/root/rift-keys/mirror-tokens.env")
R2_CREDENTIALS = Path("/var/lib/rift-release/r2.env")
MAIN = "refs/heads/main"
ROOT_ENV = {"PATH": "/usr/bin:/usr/sbin:/usr/local/bin:/usr/local/sbin",
            "GIT_TERMINAL_PROMPT": "0"}
MIRRORS = {
    "GITLAB": ("https://gitlab.com/rift-linux/website.git", "oauth2"),
    "CODEBERG": ("https://codeberg.org/Rift-OS/website.git", "rift"),
    "FORGEJO": ("https://git.rift.example/Rift-OS/website.git", "rift-mirror"),
}


def run(args, *, env=ROOT_ENV):
    # Git and rclone diagnostics can contain credentials. Report only the operation.
    result = subprocess.run(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True, timeout=180)
    if result.returncode:
        raise RuntimeError("Command failed")
    return result.stdout.strip()


def git(*args, repo=CHECKOUT, env=ROOT_ENV):
    return run(["/usr/bin/git", "-C", str(repo), *args], env=env)


def controlled(path, *, private=False):
    info = path.lstat()
    forbidden = 0o077 if private else 0o022
    if info.st_uid != 0 or info.st_mode & forbidden or stat.S_ISLNK(info.st_mode):
        raise RuntimeError("Untrusted publisher file")
    return path


def settings(path):
    values = {}
    for line in controlled(path, private=True).read_text().splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#"):
            values[key] = value.strip().strip('"').strip("'")
    return values


def publish_git_mirror(url, user, token, expected):
    auth = base64.b64encode(f"{user}:{token}".encode()).decode()
    env = ROOT_ENV | {
        "GIT_CONFIG_COUNT": "2",
        "GIT_CONFIG_KEY_0": "http.extraHeader",
        "GIT_CONFIG_VALUE_0": "Authorization: Basic " + auth,
        "GIT_CONFIG_KEY_1": "http.followRedirects", "GIT_CONFIG_VALUE_1": "false",
    }
    current = git("ls-remote", url, MAIN, env=env).split()
    if current:
        git("merge-base", "--is-ancestor", current[0], expected)
    git("-c", "core.hooksPath=/dev/null", "push", "--no-follow-tags", url,
        f"{expected}:{MAIN}", env=env)
    if git("ls-remote", url, MAIN, env=env).split()[:1] != [expected]:
        raise RuntimeError("Mirror head differs from approved main")


def publish_r2(expected):
    url = "https://dl.rift.example/git/website.git"
    current = git("ls-remote", url, MAIN).split()
    if current:
        git("merge-base", "--is-ancestor", current[0], expected)
    values = settings(R2_CREDENTIALS)
    env = ROOT_ENV | {
        "RCLONE_CONFIG_R2_TYPE": "s3",
        "RCLONE_CONFIG_R2_PROVIDER": "Cloudflare",
        "RCLONE_CONFIG_R2_ACCESS_KEY_ID": values["R2_ACCESS_KEY_ID"],
        "RCLONE_CONFIG_R2_SECRET_ACCESS_KEY": values["R2_SECRET_ACCESS_KEY"],
        "RCLONE_CONFIG_R2_ENDPOINT": f"https://{values['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
    }
    remote = f"r2:{values['R2_BUCKET']}/git/website.git"
    with tempfile.TemporaryDirectory() as directory:
        git("init", "--bare", "--initial-branch=main", repo=directory)
        git("fetch", "--no-tags", "--no-write-fetch-head", str(CHECKOUT),
            f"{expected}:{MAIN}", repo=directory)
        git("repack", "-a", "-d", repo=directory)
        git("update-server-info", repo=directory)
        for local in ("objects", "HEAD", "info/refs"):
            action = "copy" if local == "objects" else "copyto"
            run(["/usr/bin/rclone", action, f"{directory}/{local}", f"{remote}/{local}",
                 "--s3-no-head"], env=env)
    if run(["/usr/bin/rclone", "cat", f"{remote}/info/refs"], env=env).split()[:2] != [expected, MAIN]:
        raise RuntimeError("R2 head differs from approved main")


def publish():
    for path in (CHECKOUT.parent, CHECKOUT, CHECKOUT / ".git"):
        controlled(path)
    expected = git("rev-parse", "--verify", MAIN)
    # GitHub is the primary. Leave every mirror untouched if it refuses publication.
    run(["/usr/local/sbin/lab-git-push", str(CHECKOUT), "origin"])
    print("GitHub verified", expected, flush=True)
    tokens = settings(GIT_CREDENTIALS)
    failed = False
    for name, (url, user) in MIRRORS.items():
        try:
            publish_git_mirror(url, user, tokens[name], expected)
        except (KeyError, RuntimeError, subprocess.TimeoutExpired):
            failed = True
            print(f"{name}: publish or verification failed", file=sys.stderr, flush=True)
        else:
            print(f"{name}: verified {expected}", flush=True)
    try:
        publish_r2(expected)
    except (OSError, KeyError, RuntimeError, subprocess.TimeoutExpired):
        failed = True
        print("R2: publish or verification failed", file=sys.stderr, flush=True)
    else:
        print(f"R2: verified {expected}", flush=True)
    return int(failed)


def main(args):
    if os.geteuid() != 0:
        raise SystemExit("Run through the authorized publisher on the release host")
    if args:
        raise SystemExit("The publisher takes no arguments")
    try:
        with Path("/run/lock/rift-source-publish.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return publish()
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        raise SystemExit("Publisher setup or primary publication failed") from None


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
