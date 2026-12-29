#!/usr/bin/env python3
"""Pause an account's login for 5 minutes after 5 wrong passwords in a row.

DeepTutor has no such limit. ``apply.py`` adds this when the app is built, and it
can also be run on an installed copy. Running it twice changes nothing.

Usage:  python my-study-buddy/login_limit.py path/to/deeptutor/api/routers/auth.py
"""

from __future__ import annotations

from pathlib import Path
import sys

MARKER = "# --- My Study Buddy login limit ---"

HELPERS_BEFORE = "def _cookie_attrs() -> dict:\n"
HELPERS = MARKER + '''
# Counted per username, because the frontend hides visitors' addresses. Kept in
# memory: a restart clears it. Unknown usernames count too, so the limit does not
# reveal which accounts exist.
_LOGIN_MAX_FAILURES = 5
_LOGIN_PAUSE_SECONDS = 300
_LOGIN_TRACKED_MAX = 1000
_login_failures: dict[str, tuple[int, float]] = {}
_login_clock = time.monotonic


def _login_pause_left(key: str) -> float:
    count, last = _login_failures.get(key, (0, 0.0))
    if count < _LOGIN_MAX_FAILURES:
        return 0.0
    return max(0.0, last + _LOGIN_PAUSE_SECONDS - _login_clock())


def _refuse_paused_login(username: str) -> None:
    left = int(-(-_login_pause_left(username[:256]) // 1))
    if left <= 0:
        return
    minutes = -(-left // 60)
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=(
            "Too many wrong passwords. Please wait "
            f"{minutes} minute{'' if minutes == 1 else 's'} and try again."
        ),
        headers={"Retry-After": str(left)},
    )


def _note_login_result(username: str, *, ok: bool) -> None:
    key = username[:256]
    if ok:
        _login_failures.pop(key, None)
        return
    now = _login_clock()
    count, last = _login_failures.get(key, (0, now))
    if now - last >= _LOGIN_PAUSE_SECONDS:
        count = 0
    if key not in _login_failures and len(_login_failures) >= _LOGIN_TRACKED_MAX:
        # Drop the oldest entry, keeping paused accounts as long as possible.
        del _login_failures[
            min(_login_failures, key=lambda k: (_login_pause_left(k) > 0, _login_failures[k][1]))
        ]
    _login_failures[key] = (count + 1, now)


'''

LOGIN = """    result = authenticate(body.username, body.password)
    if not result:
"""
LIMITED_LOGIN = """    _refuse_paused_login(body.username)
    result = authenticate(body.username, body.password)
    _note_login_result(body.username, ok=result is not None)
    if not result:
"""


def add_limit(text: str) -> str:
    if MARKER in text and LIMITED_LOGIN in text:
        return text
    for anchor in (HELPERS_BEFORE, LOGIN):
        if text.count(anchor) != 1:
            raise SystemExit(f"login limit: expected 1 of {anchor!r}, found {text.count(anchor)}")
    return text.replace(HELPERS_BEFORE, HELPERS + HELPERS_BEFORE).replace(LOGIN, LIMITED_LOGIN)


def patch(path: Path) -> None:
    before = path.read_text(encoding="utf-8")
    after = add_limit(before)
    if after != before:
        path.write_text(after, encoding="utf-8")


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
