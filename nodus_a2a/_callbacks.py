"""Calling a user-supplied callback without letting it break the caller."""
from __future__ import annotations

import logging
from typing import Any, Callable


def call_user_callback(
    log: logging.Logger, name: str, callback: Callable[..., Any], *args: Any
) -> bool:
    """Call ``callback(*args)``; on an exception, log it and return False.

    A callback failing must not undo the work that triggered it (the dead
    letter is already recorded, the run already reported), so the exception
    is not raised. It is logged as a warning with its traceback, under the
    calling module's logger. ``DeadLetterService`` used to swallow it with no
    trace at all, while the watchdog logged it (#11); both call this now.
    """
    try:
        callback(*args)
    except Exception:
        log.warning("[nodus-a2a] %s callback failed", name, exc_info=True)
        return False
    return True
