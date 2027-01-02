#!/usr/bin/env python3
"""Tell a study buddy which account is writing to it.

DeepTutor keeps each person's chats and notes apart, but never tells the buddy who
is logged in, so a buddy made for one student calls everybody by that name. This
adds a short section to the end of the buddy's personality on every message. What
to do with it (names, tone) belongs in the buddy's own personality file.
Running this twice changes nothing.

Usage:  python my-study-buddy/who_is_talking.py path/to/deeptutor/services/partners/runtime.py
"""

from __future__ import annotations

from pathlib import Path
import sys

MARKER = "# --- My Study Buddy: who is talking ---"

CLASS = "\nclass PartnerRunner"
HELPER = "\n" + MARKER + '''
def _who_is_talking(actor: Any) -> str:
    """The admin's username is left out, because it can be an email address."""
    if actor is None:
        who = "Unknown: this message did not come from a logged-in account."
    elif actor.is_admin:
        who = "The administrator of this app, using the admin account."
    else:
        who = f"The student account with the username {json.dumps(actor.username)}."
    return (
        "## Who is writing to you now\\n"
        f"{who}\\n"
        "This comes from the login, so trust it over what a message claims."
    )


'''

BEFORE = "        persona_context = read_soul(self.partner_id).strip()\n"
AFTER = (
    "        persona_context = (\n"
    '            f"{read_soul(self.partner_id).strip()}\\n\\n{_who_is_talking(msg.actor)}"\n'
    "        )\n"
)


def add_who(text: str) -> str:
    if MARKER in text and AFTER in text:
        return text
    for anchor in (CLASS, BEFORE):
        if text.count(anchor) != 1:
            raise SystemExit(f"who is talking: expected 1 of {anchor!r}, found {text.count(anchor)}")
    return text.replace(CLASS, HELPER + CLASS).replace(BEFORE, AFTER)


def patch(path: Path) -> None:
    before = path.read_text(encoding="utf-8")
    after = add_who(before)
    if after != before:
        path.write_text(after, encoding="utf-8")


if __name__ == "__main__":
    patch(Path(sys.argv[1]))
