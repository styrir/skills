#!/usr/bin/env python3
"""Run Verk as the current author session, preserving normal CLI arguments."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

AUTHOR_VERBS = {"brief", "view", "add", "set", "need", "drop", "start", "checkpoint", "ask", "reconcile", "setup", "help"}


def valid_session(value):
    return bool(value and re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", value) and value not in {".", ".."})


def session_identity(harness, environment):
    """The executing thread (also the key for thread-local closeout state)."""
    thread = (environment.get("CLAUDE_CODE_SESSION_ID") if harness == "claude-code" else
              environment.get("CODEX_THREAD_ID") or environment.get("CODEX_SESSION_ID"))
    if not valid_session(thread):
        raise ValueError(f"{harness} session identity is unavailable; no Verk command was run.")
    return thread


def installed(name, environment, bin_dir=None):
    """Where the install put it: the folder given, then VERK_BIN_DIR, then PATH, then the install's default."""
    folder = bin_dir or environment.get("VERK_BIN_DIR")
    if folder:
        return Path(folder) / name
    found = shutil.which(name, path=environment.get("PATH", ""))
    return Path(found) if found else Path.home() / ".local" / "bin" / name


def invocation(arguments, environment, bin_dir=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", choices=("codex", "claude-code"), default="codex")
    parser.add_argument("--repo", type=Path)
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    options = parser.parse_args(arguments)
    args = options.arguments
    if not args:
        parser.error("supply a Verk verb, such as brief --json")
    verb = args[0]
    if verb not in AUTHOR_VERBS and verb != "check":
        raise ValueError(f"{verb!r} is outside this author-session wrapper; use the operator's own interface if required.")
    if verb == "setup" and any(a == "--apply" or a.startswith("--apply=") for a in args[1:]):
        raise ValueError("Applying setup is the operator's action; this wrapper can show setup plans only.")
    thread = session_identity(options.harness, environment)
    session = thread
    if options.harness == "codex":
        session = environment.get("CODEX_SESSION_ID") or thread
        if not valid_session(session):
            raise ValueError("Codex root session identity is invalid; no Verk command was run.")
    repo = (options.repo or Path.cwd()).expanduser().resolve()
    if not repo.is_dir():
        raise ValueError(f"Repository directory does not exist: {repo}")
    binary = installed("verk-check" if verb == "check" else "verk", environment, bin_dir)
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise ValueError(f"Installed executable is unavailable: {binary}")
    env = dict(environment)
    actor = f"{options.harness}:{session}"
    if thread != session:
        actor += f"/{thread}"
    env["VERK_ACTOR"] = actor
    env["VERK_SESSION"] = session
    env.pop("VERK_REVIEWER", None)
    command = [str(binary), *(args[1:] if verb == "check" else args)]
    return command, repo, env


def main(arguments=None):
    try:
        command, repo, env = invocation(sys.argv[1:] if arguments is None else arguments, os.environ)
        return subprocess.run(command, cwd=repo, env=env, check=False).returncode
    except (ValueError, OSError) as error:
        print(f"verk skill: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
