"""Read-only update checks for authenticated local Git clones."""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip().replace("-", " ")
ALLOWED_REMOTES = {
    "https://github.com/ol2me/speech.git", "https://github.com/ol2me/speech",
    "git@github.com:ol2me/speech.git", "git@github.com:ol2me/speech",
    "ssh://git@github.com/ol2me/speech.git",
}

def git(*args):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never",
               GIT_SSH_COMMAND="ssh -o BatchMode=yes")
    return subprocess.run(["git", "-C", str(ROOT), *args], env=env,
                          capture_output=True, text=True, timeout=30, check=True).stdout.strip()

def status(check_remote=False):
    result = {"version": VERSION, "commit": None, "state": "archive", "remote_commit": None}
    if not (ROOT / ".git").exists():
        return result
    try:
        result["commit"] = git("rev-parse", "HEAD")
        branch = git("branch", "--show-current")
        remote = git("remote", "get-url", "origin")
        if branch != "main" or remote not in ALLOWED_REMOTES:
            result["state"] = "unsupported"
            return result
        if git("status", "--porcelain", "--untracked-files=no"):
            result["state"] = "modified"
            return result
        result["state"] = "ready"
        if not check_remote:
            return result
        # ls-remote never changes local source files or fetches executable code.
        line = git("ls-remote", "--exit-code", "origin", "refs/heads/main")
        remote_sha = line.split()[0]
        if not re.fullmatch(r"[0-9a-f]{40,64}", remote_sha):
            raise ValueError("Invalid remote response")
        result["remote_commit"] = remote_sha
        result["state"] = "current" if remote_sha == result["commit"] else "different"
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        result["state"] = "unavailable"
    return result
