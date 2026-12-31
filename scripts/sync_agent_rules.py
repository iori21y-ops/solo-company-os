#!/usr/bin/env python3
"""Sync Antigravity rules, shared skills, and AGENTS.md links from Claude sources.

Targets:
  1. ~/.gemini/config/plugins/solo-company-settings/rules/claude.md (frontmatter + antigravity_head + filtered CLAUDE.md)
  2. ~/AGENTS.md (body only)
  3. ~/.gemini/config/plugins/solo-company-settings/skills/<name>/ (synced from ~/projects/_meta/skills/<N>-<name>/)
  4. ~/projects/AGENTS.md -> CLAUDE.md symlink (replaces stale static copy if needed)
Usage: sync_agent_rules.py [--dry-run]
Python 3.9 compatible, stdlib only.
"""
import argparse
import difflib
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HOME = Path.home()
SRC_CLAUDE = HOME / ".claude" / "CLAUDE.md"
SRC_HEAD = HOME / "projects" / "_meta" / "scripts" / "agent_rules" / "antigravity_head.md"
SRC_SKILLS_DIR = HOME / "projects" / "_meta" / "skills"
DST_SKILLS_DIR = HOME / ".gemini" / "config" / "plugins" / "solo-company-settings" / "skills"
PROJECTS_ROOT = HOME / "projects"
BACKUP_DIR = HOME / "projects" / "_data" / "shared" / "backups" / "agent-rules"
FRONTMATTER = "---\ntrigger: always_on\n---\n\n"
TARGETS = [
    ("antigravity-rules-claude.md", HOME / ".gemini" / "config" / "plugins" / "solo-company-settings" / "rules" / "claude.md", True),
    ("home-AGENTS.md", HOME / "AGENTS.md", False),
]
DROP_HEADINGS = ("## 세션 시작·관리", "# graphify")
SKILL_DIR_RE = re.compile(r"^\d+-(.+)$")
SKIP_NAMES = {".DS_Store", "__pycache__"}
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


def atomic_write_bytes(path, raw, mode=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_sync_")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        if mode is not None:
            os.chmod(tmp, mode)
        os.replace(tmp, str(path))
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def atomic_write(path, content):
    atomic_write_bytes(path, content.encode("utf-8"))


def backup(name, path):
    try:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = BACKUP_DIR / (name + "." + stamp)
        dest.write_bytes(path.read_bytes())
        olds = sorted(BACKUP_DIR.glob(name + ".*"), key=lambda p: p.name, reverse=True)
        for old in olds[KEEP_BACKUPS:]:
            old.unlink()
    except OSError as e:
        print("WARN: backup skipped for %s (%s)" % (name, e), file=sys.stderr)


def sync_skills(dry_run):
    if not SRC_SKILLS_DIR.is_dir():
        return
    for entry in sorted(SRC_SKILLS_DIR.iterdir()):
        if not entry.is_dir():
            continue
        m = SKILL_DIR_RE.match(entry.name)
        if not m or not (entry / "SKILL.md").is_file():
            continue
        skill_name = m.group(1)
        dst_root = DST_SKILLS_DIR / skill_name
        for root, dirs, files in os.walk(str(entry)):
            dirs[:] = [d for d in dirs if d not in SKIP_NAMES and not d.startswith(".")]
            rel_dir = Path(root).relative_to(entry)
            for fn in sorted(files):
                if fn in SKIP_NAMES or fn.startswith(".") or fn.endswith(".pyc"):
                    continue
                src_file = Path(root) / fn
                dst_file = dst_root / rel_dir / fn
                src_bytes = src_file.read_bytes()
                old_bytes = dst_file.read_bytes() if dst_file.is_file() else None
                if old_bytes == src_bytes:
                    continue
                if dry_run:
                    print("%s: would sync from %s (dry-run)" % (dst_file, src_file))
                    continue
                if old_bytes is not None:
                    safe = ("skill-" + skill_name + "-" + str(rel_dir / fn)).replace(os.sep, "_")
                    backup(safe, dst_file)
                mode = os.stat(str(src_file)).st_mode & 0o777
                atomic_write_bytes(dst_file, src_bytes, mode=mode)
                print("%s: synced" % dst_file)


def ensure_projects_agents_link(dry_run):
    claude_md = PROJECTS_ROOT / "CLAUDE.md"
    agents_md = PROJECTS_ROOT / "AGENTS.md"
    if not claude_md.is_file():
        return
    if agents_md.is_symlink() and os.readlink(str(agents_md)) == "CLAUDE.md":
        return
    if dry_run:
        print("%s: would replace with symlink -> CLAUDE.md (dry-run)" % agents_md)
        return
    if agents_md.is_file() and not agents_md.is_symlink():
        backup("projects-AGENTS.md", agents_md)
    tmp_link = PROJECTS_ROOT / (".tmp_agents_link_%d" % os.getpid())
    if tmp_link.exists() or tmp_link.is_symlink():
        tmp_link.unlink()
    os.symlink("CLAUDE.md", str(tmp_link))
    os.replace(str(tmp_link), str(agents_md))
    print("%s: linked -> CLAUDE.md" % agents_md)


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

    sync_skills(args.dry_run)
    ensure_projects_agents_link(args.dry_run)


if __name__ == "__main__":
    main()
