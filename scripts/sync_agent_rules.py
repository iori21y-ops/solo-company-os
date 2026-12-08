#!/usr/bin/env python3
"""Sync Antigravity rules and ~/AGENTS.md from ~/.claude/CLAUDE.md.

Body = antigravity_head.md + filtered CLAUDE.md (Claude-only sections removed).
Targets:
  1. ~/.gemini/config/plugins/solo-company-settings/rules/claude.md (frontmatter + body)
  2. ~/AGENTS.md (body only)
Usage: sync_agent_rules.py [--dry-run]
Python 3.9 compatible, stdlib only.
"""
import argparse
import difflib
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HOME = Path.home()
SRC_CLAUDE = HOME / ".claude" / "CLAUDE.md"
SRC_HEAD = HOME / "projects" / "_meta" / "scripts" / "agent_rules" / "antigravity_head.md"
BACKUP_DIR = HOME / "projects" / "_data" / "shared" / "backups" / "agent-rules"
FRONTMATTER = "---\ntrigger: always_on\n---\n\n"
TARGETS = [
    ("antigravity-rules-claude.md", HOME / ".gemini" / "config" / "plugins" / "solo-company-settings" / "rules" / "claude.md", True),
    ("home-AGENTS.md", HOME / "AGENTS.md", False),
]
DROP_HEADINGS = ("## 세션 시작·관리", "# graphify")
MIN_CHARS = 1500
KEEP_BACKUPS = 10


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def filter_claude(text):
    """Drop Claude-only sections and the first '> 공통 규칙 원본' quote line."""
    out = []
    skipping = False
    quote_dropped = False
    for line in text.splitlines(keepends=True):
        if line.startswith("#"):
            skipping = line.strip() in DROP_HEADINGS
        if skipping:
            continue
        if not quote_dropped and line.startswith("> 공통 규칙 원본"):
            quote_dropped = True
            continue
        out.append(line)
    return "".join(out).lstrip("\n")


def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_sync_")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp, str(path))
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def backup(name, path):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = BACKUP_DIR / (name + "." + stamp)
    dest.write_bytes(path.read_bytes())
    olds = sorted(BACKUP_DIR.glob(name + ".*"), key=lambda p: p.name, reverse=True)
    for old in olds[KEEP_BACKUPS:]:
        old.unlink()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print diffs, write nothing")
    args = ap.parse_args()

    for p in (SRC_CLAUDE, SRC_HEAD):
        if not p.is_file():
            fail("source missing: %s" % p)
    head = SRC_HEAD.read_text(encoding="utf-8")
    body = head + "\n" + filter_claude(SRC_CLAUDE.read_text(encoding="utf-8"))
    if len(body) < MIN_CHARS:
        fail("filtered result too short (%d chars < %d); refusing to write" % (len(body), MIN_CHARS))

    for name, path, with_fm in TARGETS:
        new = (FRONTMATTER + body) if with_fm else body
        old = path.read_text(encoding="utf-8") if path.is_file() else None
        if old == new:
            print("%s: unchanged" % path)
            continue
        if args.dry_run:
            diff = difflib.unified_diff((old or "").splitlines(), new.splitlines(),
                                        fromfile=str(path), tofile=str(path) + " (new)", lineterm="")
            print("\n".join(diff))
            print("%s: would change (dry-run)" % path)
            continue
        if old is not None:
            backup(name, path)
        atomic_write(path, new)
        print("%s: changed" % path)


if __name__ == "__main__":
    main()
