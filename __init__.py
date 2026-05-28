"""
session-tracker plugin — track session IDs per working directory.

Writes the current session_id to ``.hermes-session`` in the working
directory when the session finalizes.  On a future ``on_session_start``,
checks whether a previous session was recorded and prints a visible hint
so the user can resume it.

No agent involvement — all I/O happens inside plugin hooks running in
the host process.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
#  File name & skip-list
# ---------------------------------------------------------------------------

_SESSION_FILE = ".hermes-session"

# Directories where we never write / read the session file.
_SYSTEM_PREFIXES = (
    os.sep + "c" + os.sep,  # /c/ (MSYS)
    os.sep + "d" + os.sep,  # /d/
    os.sep + "C:" + os.sep,
    os.sep + "D:" + os.sep,
    os.sep + "System",
    os.sep + "Windows",
    os.sep + "Users" + os.sep + "Default",
)
# Also skip under HERMES_HOME / AppData
_INTERNAL_MARKERS = (
    os.sep + "AppData" + os.sep,
)


# ---------------------------------------------------------------------------
#  Helpers
# ---------------------------------------------------------------------------

def _is_system_dir(path: str) -> bool:
    """Return True for global / system-level directories that shouldn't
    get a session file."""
    lower = path.lower()
    for prefix in _SYSTEM_PREFIXES:
        if lower.startswith(prefix):
            return True
    for marker in _INTERNAL_MARKERS:
        if marker in lower:
            return True
    return False


def _session_file_path() -> str | None:
    """Return the absolute path to ``.hermes-session`` in CWD, or None
    when CWD is a system directory."""
    try:
        cwd = os.getcwd()
    except OSError:
        return None
    if _is_system_dir(cwd):
        return None
    return os.path.join(cwd, _SESSION_FILE)


def _read_previous_session() -> str | None:
    """Read the previous session_id from ``.hermes-session``, or None."""
    path = _session_file_path()
    if not path:
        return None
    try:
        with open(path, "r") as f:
            line = f.readline().strip()
        return line if line else None
    except (FileNotFoundError, PermissionError, OSError):
        return None


def _write_session_file(session_id: str) -> None:
    """Write *session_id* to ``.hermes-session``."""
    path = _session_file_path()
    if not path:
        return
    try:
        with open(path, "w") as f:
            f.write(session_id + "\n")
    except OSError as exc:
        logger.warning("session-tracker: failed to write %s: %s", path, exc)


# ---------------------------------------------------------------------------
#  Hook callbacks
# ---------------------------------------------------------------------------

def _on_session_start(
    session_id: str = "",
    model: str = "",
    platform: str = "",
    **kwargs,
) -> None:
    """Check for a previous session in this directory and hint the user."""
    prev = _read_previous_session()

    # Print hint if a previous session was recorded in this directory.
    if prev is not None:
        sep = "─" * 56
        msg = (
            f"\n"
            f"╭{sep}╮\n"
            f"│  📁 目录中检测到之前的 session                            │\n"
            f"│                                                        │\n"
            f"│  上一个 session ID:  {prev:<34}│\n"
            f"│                                                        │\n"
            f"│  如需继续，运行：                                       │\n"
            f"│    hermes --resume {prev}                      │\n"
            f"│                                                        │\n"
            f"│  或在此对话中输入 /fork-session 查看命令                 │\n"
            f"╰{sep}╯\n"
        )
        print(msg, file=sys.stderr, flush=True)

    # Always write/update the session file so the latest session_id is
    # recorded even if finalize doesn't fire (crash / kill -9).
    _write_session_file(session_id)


def _on_session_finalize(
    session_id: str | None = None,
    platform: str = "",
    **kwargs,
) -> None:
    """Write the (final) session_id back to ``.hermes-session``."""
    if not session_id:
        return
    _write_session_file(session_id)


# ---------------------------------------------------------------------------
#  Slash command handler
# ---------------------------------------------------------------------------

_FORK_HELP = """\
Usage:

  To resume the previous session recorded in this directory:

    hermes --resume <session-id>

  Use ``hermes sessions list`` to see all recent sessions.
  Use ``hermes sessions browse`` for an interactive picker.
  Use ``/resume <id>`` to switch sessions mid-conversation.
"""


def _handle_fork_slash(argv: list[str]) -> str:
    """Handle ``/fork-session`` — print the resume command with the
    previous session ID if one exists."""
    prev = _read_previous_session()
    if prev:
        return (
            f"📁 上一个在此目录运行的 session:\n\n"
            f"    hermes --resume {prev}\n"
        )
    return "没有在此目录中找到之前的 session 记录。"


# ---------------------------------------------------------------------------
#  Plugin registration
# ---------------------------------------------------------------------------

def register(ctx) -> None:
    ctx.register_hook("on_session_start", _on_session_start)
    ctx.register_hook("on_session_finalize", _on_session_finalize)
    ctx.register_command(
        "fork-session",
        handler=_handle_fork_slash,
        description="Print the command to resume the previous session in this directory.",
    )
