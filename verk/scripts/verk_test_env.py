"""Explicit environments for subprocesses using a disposable Verk store."""
import os
import pwd
from pathlib import Path


INSTALLED_BIN = Path.home() / '.local/bin'


def fixture_env(root, *, thread=None):
    env = {key: os.environ[key] for key in ('HOME', 'PATH', 'TMPDIR', 'LANG') if key in os.environ}
    env['USER'] = pwd.getpwuid(os.getuid()).pw_name  # Verk's fallback if OS user lookup fails.
    env['VERK_HOME'] = str(root / 'store')
    env['VERK_BIN_DIR'] = str(INSTALLED_BIN)
    return env if thread is None else codex_thread(env, thread)


def operator_env(env):
    """Fixture setup uses the OS operator in an unmarked terminal."""
    return {key: value for key, value in env.items() if key not in ('CODEX_SESSION_ID', 'CODEX_THREAD_ID')}


def codex_thread(env, thread):
    """Switch to a different root Codex session, not a subagent."""
    return dict(env, CODEX_SESSION_ID=thread, CODEX_THREAD_ID=thread)
