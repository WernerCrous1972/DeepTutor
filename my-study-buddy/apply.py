#!/usr/bin/env python3
"""Turn a DeepTutor checkout into My Study Buddy, just before it is built.

The repository keeps DeepTutor's own files untouched, so new DeepTutor versions
can be merged without conflicts. Every edit states how many matches it expects:
if DeepTutor changes one of these places, this stops instead of half-rebranding.

Run on a clean checkout:  python my-study-buddy/apply.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil

import cookie_lax
import login_limit
import who_is_talking

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WEB = ROOT / "web"
BRAND = HERE / "brand"
OLD, NEW = "DeepTutor", "My Study Buddy"
WORD_SIZE = (1200, 179)
FULL_SIZE = (1600, 325)

# Wording that is really about the DeepTutor software keeps its name.
KEEP = re.compile(
    r"HKUDS|github\.com|SiliconFlow|DeepTutor releases?|DeepTutor version|distribution"
    r"|never installs an update|How DeepTutor is installed|Update and restart"
)
KEEP_KEYS = re.compile(r"^(settings\.agentSetup|updateJob)\.")


def edit(path: str, *changes: tuple[str, str, int]) -> None:
    """Apply (regex, replacement, expected match count) edits to one file."""
    file = ROOT / path
    text = file.read_text(encoding="utf-8")
    for pattern, replacement, expected in changes:
        text, count = re.subn(pattern, replacement, text)
        if count != expected:
            raise SystemExit(f"{path}: expected {expected} of {pattern!r}, found {count}")
    file.write_text(text, encoding="utf-8")


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def images() -> None:
    assert png_size(BRAND / "color-word.png") == WORD_SIZE
    assert png_size(BRAND / "color-word-dark.png") == WORD_SIZE
    assert png_size(BRAND / "color-full.png") == FULL_SIZE
    public = WEB / "public"
    targets = {
        "color-logo.png": ["brand/color-logo.png", "brand/black-logo.png", "logo.png", "logo-ver2.png", "logo_black.png"],
        "color-word.png": ["brand/color-word.png", "brand/black-word.png", "banner.png"],
        "color-full.png": ["brand/color-full.png", "brand/black-full.png"],
        "favicon-16x16.png": ["brand/favicon-16x16.png", "favicon-16x16.png"],
        "favicon-32x32.png": ["brand/favicon-32x32.png", "favicon-32x32.png"],
        "apple-touch-icon.png": ["brand/apple-touch-icon.png", "apple-touch-icon.png"],
    }
    for source, names in targets.items():
        for name in names:
            if not (public / name).exists():
                raise SystemExit(f"DeepTutor no longer has web/public/{name}")
            shutil.copyfile(BRAND / source, public / name)
    shutil.copyfile(BRAND / "color-word-dark.png", public / "brand/color-word-dark.png")


WORDMARK = re.compile(r'( *)<Image\n(?:(?!/>)[\s\S])*?src="/brand/color-word\.png"[\s\S]*?/>')


def wordmarks(path: str) -> None:
    """Show the dark lettering on light themes and the light lettering on dark ones."""
    file = ROOT / path
    text = file.read_text(encoding="utf-8")

    def swap(match: re.Match[str]) -> str:
        tag = match.group(0)
        tag, a = re.subn(r"width=\{1200\}", f"width={{{WORD_SIZE[0]}}}", tag)
        tag, b = re.subn(r"height=\{310\}", f"height={{{WORD_SIZE[1]}}}", tag)
        tag, c = re.subn(r'className="h-\[(?:22|18)px\] w-auto', 'className="h-[16px] w-auto', tag)
        if (a, b, c) != (1, 1, 1):
            raise SystemExit(f"{path}: the wordmark image changed shape")
        light = tag.replace('className="', 'className="dark:hidden ')
        dark = tag.replace('className="', 'className="hidden dark:block ').replace("color-word.png", "color-word-dark.png")
        return f"{light}\n{dark}"

    text, count = WORDMARK.subn(swap, text)
    if count != 1:
        raise SystemExit(f"{path}: expected 1 wordmark, found {count}")
    file.write_text(text, encoding="utf-8")


# DeepTutor 1.7.7's login page, which ours replaces. If a new version changes it,
# copy any sign-in changes into my-study-buddy/login/page.tsx, then update this.
LOGIN_SHA256 = "11f31e926b0a210bf8937df4915aca855bddac91edc0a84be8f769bc11c236ab"


def front_page() -> None:
    target = WEB / "app/(auth)/login"
    if hashlib.sha256((target / "page.tsx").read_bytes()).hexdigest() != LOGIN_SHA256:
        raise SystemExit("DeepTutor changed its login page; review my-study-buddy/login/page.tsx")
    for name in ("page.tsx", "welcome.module.css"):
        shutil.copyfile(HERE / "login" / name, target / name)
    shutil.copytree(BRAND / "welcome", WEB / "public/brand/welcome")
    # DeepTutor sends visitors who are not logged in away from videos; let ours through.
    edit(
        "web/lib/proxy-policy.ts",
        (r"(?m)^    STATIC_ASSET\.test\(pathname\)$", r"    STATIC_ASSET.test(pathname) ||\n    /^\\/brand\\/welcome\\/[\\w-]+\\.mp4$/.test(pathname)", 1),
    )


def start_page() -> None:
    """Send students to their study buddy, and everyone else to the chat."""
    shutil.copytree(HERE / "start", WEB / "app/start")
    edit("web/next.config.js", (r'source: "/", destination: "/chat"', 'source: "/", destination: "/start"', 1))


def interface() -> None:
    edit("web/app/(auth)/register/page.tsx", (r"(?m)^( +)DeepTutor$", rf"\1{NEW}", 1))
    edit(
        "web/app/layout.tsx",
        (r'title: "DeepTutor"', f'title: "{NEW}"', 1),
        (r'description: "Agent-native intelligent learning companion"', 'description: "Your AI study companion and tutor"', 1),
    )
    shell = "web/components/layout/AppShell.tsx"
    sidebar = "web/components/sidebar/SidebarShell.tsx"
    classic = "web/features/ui-layout/classic/ClassicSidebarShell.tsx"
    for path, labels in ((shell, 2), (sidebar, 4), (classic, 4)):
        edit(path, (r'(alt|aria-label)="DeepTutor"', rf'\1="{NEW}"', labels))
        wordmarks(path)
    # These two inverted a black logo on dark themes; the colour logo must not be inverted.
    for path in ("web/components/chat/home/SessionLoadingView.tsx", "web/features/chat/components/ChatWorkspace.tsx"):
        edit(
            path,
            (r'src="/brand/black-logo\.png"', 'src="/brand/color-logo.png"', 1),
            (r'alt="DeepTutor"', f'alt="{NEW}"', 1),
            (r"select-none dark:invert", "select-none", 1),
        )
    # On phones the 40px greeting wrapped to three lines and its top was cut off.
    edit(
        "web/features/chat/components/ChatWorkspace.tsx",
        (r"overflow-hidden pb-14 animate-fade-in", "overflow-hidden pb-6 sm:pb-14 animate-fade-in", 1),
        (r"font-serif text-\[40px\]", "font-serif text-[26px] sm:text-[40px]", 1),
    )
    edit("web/features/notes/components/NoteBlockPreview.tsx", (r"width=\{1600\} height=\{313\}", f"width={{{FULL_SIZE[0]}}} height={{{FULL_SIZE[1]}}}", 1))
    edit("web/features/chat/trace/TracePresentation.tsx", (r'\|\| "DeepTutor"', f'|| "{NEW}"', 1))
    edit("web/components/chat/home/AnswerModeMenu.tsx", (r'matches\("DeepTutor"\)', f'matches("{NEW}")', 1))
    sample = ROOT / "web/app/(workspace)/co-writer/sampleTemplate.ts"
    text = sample.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^(Student-+>+)DeepTutor:|^DeepTutor(-+>+)|(?<=Note right of )DeepTutor:", lambda m: m.group(0).replace(OLD, "StudyBuddy"), text)
    sample.write_text(text.replace(OLD, NEW).replace("#deeptutor-", "#my-study-buddy-"), encoding="utf-8")


CALL = re.compile(r"""\bt\(\s*(?:"((?:[^"\\\n]|\\.)*DeepTutor(?:[^"\\\n]|\\.)*)"|'((?:[^'\\\n]|\\.)*DeepTutor(?:[^'\\\n]|\\.)*)')""")


def wording() -> None:
    """Change what is displayed; the lookup keys stay DeepTutor's own."""
    used = set()
    for file in WEB.rglob("*.ts*"):
        relative = file.relative_to(WEB)
        if relative.parts[0] in {"node_modules", "tests", ".next"}:
            continue
        for double, single in CALL.findall(file.read_text(encoding="utf-8")):
            used.add(json.loads(f'"{double}"') if double else single.replace("\\'", "'"))
    changed = 0
    for file in sorted((WEB / "locales").glob("*/app.json")):
        catalog = json.loads(file.read_text(encoding="utf-8"))
        if file.parent.name == "en":
            for key in used:
                catalog.setdefault(key, key)
        for key, value in catalog.items():
            if key == "DeepTutor · Agent-Native Learning":
                catalog[key] = f"{NEW} · Built on {OLD}"
            elif isinstance(value, str) and OLD in value and not KEEP.search(key) and not KEEP.search(value) and not KEEP_KEYS.search(key):
                catalog[key] = value.replace(OLD, NEW)
                changed += file.parent.name == "en"
        file.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if changed < 60:
        raise SystemExit(f"Only {changed} English phrases were renamed; DeepTutor's wording files moved")
    print(f"Renamed {changed} English phrases")


def tutor() -> None:
    """How the tutor introduces itself."""
    prompts = "deeptutor/agents/chat/prompts/en"
    edit(f"{prompts}/agentic_chat.yaml", (r"You are DeepTutor, an interactive", f"You are {NEW}, an interactive", 1))
    edit(
        f"{prompts}/chat_agent.yaml",
        (
            r"You are DeepTutor, an intelligent AI learning assistant developed by the Data Intelligence Lab at HKU\.",
            f"You are {NEW}, an intelligent AI learning assistant built on the open-source DeepTutor project.",
            1,
        ),
    )


if __name__ == "__main__":
    images()
    front_page()
    start_page()
    interface()
    wording()
    tutor()
    login_limit.patch(ROOT / "deeptutor/api/routers/auth.py")
    cookie_lax.patch(ROOT / "deeptutor/api/routers/auth.py")
    who_is_talking.patch(ROOT / "deeptutor/services/partners/runtime.py")
    print(f"{NEW} branding applied")
