#!/usr/bin/env python3
"""Run Verk as the current author session, preserving normal CLI arguments."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

AUTHOR_VERBS = {"brief", "view", "add", "set", "need", "drop", "start", "checkpoint", "ask", "reconcile", "pr", "setup", "help"}


def valid_session(value):
    return bool(value and re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", value) and value not in {".", ".."})


def session_identity(harness, environment):
    """The executing thread (also the key for thread-local closeout state)."""
    thread = (environment.get("CLAUDE_CODE_SESSION_ID") if harness == "claude-code" else
              environment.get("CODEX_THREAD_ID") or environment.get("CODEX_SESSION_ID"))
    if not valid_session(thread):
        raise ValueError(f"{harness} session identity is unavailable; no Verk command was run.")
    return thread


# What each harness leaves in its agent shell. Another harness's name here means the shell is not this wrapper's principal.
HOST_VARIABLES = {"codex": ("CODEX_THREAD_ID", "CODEX_SESSION_ID"), "claude-code": ("CLAUDE_CODE_SESSION_ID", "CLAUDECODE"),
                  "pi": ("PI_CODING_AGENT", "PI_SESSION_ID")}


def reviewer_launch(environment):
    return environment.get("VERK_REVIEWER") == "1"


def foreign_variables(harness, environment):
    return sorted(name for host, names in HOST_VARIABLES.items() if host != harness
                  for name in names if environment.get(name))


def refuse_other_principals(harness, environment):
    """Validate the caller before any subprocess or lookup; return its actor and root session."""
    if reviewer_launch(environment):
        raise ValueError("This is a designated reviewer launch (VERK_REVIEWER=1); the author wrapper never serves reviewers. "
                         "Run `verk` directly: its integration supplies your identity. No Verk command was run.")
    foreign = foreign_variables(harness, environment)
    if foreign:
        raise ValueError(f"{', '.join(foreign)} shows another harness's session, and this wrapper serves only {harness}. "
                         "Run `verk` directly in that harness: its integration supplies your identity. No Verk command was run.")
    thread = session_identity(harness, environment)
    session = thread
    if harness == "codex":
        session = environment.get("CODEX_SESSION_ID") or thread
        if not valid_session(session):
            raise ValueError("Codex root session identity is invalid; no Verk command was run.")
    actor = f"{harness}:{session}"
    if thread != session:
        actor += f"/{thread}"
    for name, own in (("VERK_ACTOR", actor), ("VERK_SESSION", session)):
        if environment.get(name) and environment[name] != own:
            raise ValueError(f"{name}={environment[name]} names another principal than this {harness} session ({own}); "
                             f"the wrapper never overwrites it. Run `verk` directly as that principal. No Verk command was run.")
    return actor, session


def author_copy(harness, environment, session):
    """The environment scoped to a Stop payload's author: no claim to another principal, no foreign host's variables."""
    drop = {"VERK_ACTOR", "VERK_SESSION", "VERK_REVIEWER", *foreign_variables(harness, environment)}
    scoped = {name: value for name, value in environment.items() if name not in drop}
    scoped[HOST_VARIABLES[harness][0]] = session
    return scoped


def installed(name, environment, bin_dir=None):
    """Where the install put it: the folder given, then VERK_BIN_DIR, then PATH, then the install's default."""
    folder = bin_dir or environment.get("VERK_BIN_DIR")
    if folder:
        return Path(folder) / name
    found = shutil.which(name, path=environment.get("PATH", ""))
    return Path(found) if found else Path.home() / ".local" / "bin" / name


def guard_setup(args):
    # Accept the CLI's marked command shape, not a bare --apply with a marker
    # tacked on. Verk verifies the plan, delegation and first-policy eligibility.
    if args[:2] == ["--delegated", "--project"] and len(args) >= 5 and args[-2] == "--apply":
        options, values = args[1::2], args[2::2]
        if (len(options) == len(values) and len(set(options)) == len(options)
                and set(options) <= {"--project", "--strategy", "--completion", "--integration-ref",
                                     "--pr-repo", "--pr-base", "--deliver", "--apply"}
                and all(value and not value.startswith("-") for value in values)):
            return
    if any(arg.split("=", 1)[0] in {"--apply", "--delegated", "--delegate"} for arg in args):
        raise ValueError("Only the delegated apply command printed by Verk setup may run in this author wrapper; "
                         "unmarked setup approval and delegation changes are the operator's actions.")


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
    if verb == "setup":
        guard_setup(args[1:])
    actor, session = refuse_other_principals(options.harness, environment)
    repo = (options.repo or Path.cwd()).expanduser().resolve()
    if not repo.is_dir():
        raise ValueError(f"Repository directory does not exist: {repo}")
    binary = installed("verk-check" if verb == "check" else "verk", environment, bin_dir)
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise ValueError(f"Installed executable is unavailable: {binary}")
    env = dict(environment)
    env["VERK_ACTOR"] = actor
    env["VERK_SESSION"] = session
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
