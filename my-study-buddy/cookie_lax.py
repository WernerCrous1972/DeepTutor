#!/usr/bin/env python3
"""Keep the login cookie SameSite=Lax when it is also marked Secure.

DeepTutor switches to SameSite=None together with Secure, and its WebSocket does
not check where a connection comes from. Another website could then open a chat
with a visitor's login. The app and its API share one address here, so Lax works.
Running this twice changes nothing.

Usage:  python my-study-buddy/cookie_lax.py path/to/deeptutor/api/routers/auth.py
"""

from __future__ import annotations

from pathlib import Path
import sys

BEFORE = '_SAMESITE = "none" if _SECURE else "lax"\n'
AFTER = '_SAMESITE = "lax"  # My Study Buddy: never sent with other websites\' requests\n'


def patch(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if AFTER in text:
        return
    if text.count(BEFORE) != 1:
        raise SystemExit(f"cookie: expected 1 of {BEFORE!r}, found {text.count(BEFORE)}")
    path.write_text(text.replace(BEFORE, AFTER), encoding="utf-8")


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
