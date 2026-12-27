#!/usr/bin/env python3
"""Move old AI conversation records from the internal disk to the external SSD (2026-12-27 owner decision).

Moves whole conversations whose newest file is older than --days (default 14):
  ~/.claude/projects/<project>/<uuid>.jsonl  +  <project>/<uuid>/
  ~/.gemini/antigravity{,-cli}/conversations/<uuid>.*  and  brain/<uuid>/
Never touches memory/ folders, names that are not a UUID, or anything a running program has open.
The target sits outside _data on purpose: transcripts can contain secrets and must not enter the cloud backups.

Run: archive_ai_sessions.py            (list only)
     archive_ai_sessions.py --apply    (daily, com.solo.ai-sessions-archive)
To put one back, move it to the same relative path under the home folder.
Python 3.9.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
VOLUME = Path("/Volumes/NVMe2T")
DEST = VOLUME / "ai-sessions"
UUID = re.compile(r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}(?=$|\.)")
AGY = [HOME / ".gemini/antigravity", HOME / ".gemini/antigravity-cli"]


def groups():
    """Yield lists of paths that belong to one conversation."""
    parents = [p for p in (HOME / ".claude/projects").iterdir() if p.is_dir() and not p.is_symlink()]
    sets = [[p] for p in parents] + [[a / "conversations", a / "brain"] for a in AGY]
    for dirs in sets:
        found = {}
        for d in dirs:
            if not d.is_dir():
                continue
            for item in d.iterdir():
                m = UUID.match(item.name)
                if m and not item.is_symlink():
                    found.setdefault(m.group(0), []).append(item)
        yield from found.values()


def measure(path: Path):
    """Return (newest mtime, bytes on disk) of a file or a folder tree. Folder mtimes are ignored."""
    files = [path] if path.is_file() else [Path(r) / f for r, _, fs in os.walk(path) for f in fs]
    newest, size = 0.0, 0
    for f in files:
        st = f.lstat()
        newest, size = max(newest, st.st_mtime), size + st.st_blocks * 512
    return newest or path.lstat().st_mtime, size


def open_paths():
    out = subprocess.run(["/usr/sbin/lsof", "-nP", "-u", str(os.getuid()), "-Fn"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace").stdout
    names = [line[1:] for line in out.splitlines() if line.startswith("n/")]
    if not names:
        sys.exit("lsof returned nothing; stopping rather than guessing what is in use")
    return [n for n in names if "/.claude/projects/" in n or "/.gemini/antigravity" in n]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if a.days < 7:
        sys.exit("--days must be 7 or more")
    if not os.path.ismount(VOLUME):
        print("external SSD not mounted; nothing moved")
        return 1
    cut, used = time.time() - a.days * 86400, open_paths()
    moved = size = busy = failed = 0
    for items in groups():
        try:
            stats = [measure(p) for p in items]
            if max(s[0] for s in stats) >= cut:
                continue
            if any(u == str(p) or u.startswith(str(p) + "/") for p in items for u in used):
                busy += 1
                continue
            targets = [DEST / p.relative_to(HOME) for p in items]
            if any(t.exists() for t in targets):
                print("already archived, left in place:", items[0])
                failed += 1
                continue
            if a.apply:
                DEST.mkdir(mode=0o700, exist_ok=True)
                for p, t in zip(items, targets):
                    t.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(p), str(t))
            moved += 1
            size += sum(s[1] for s in stats)
        except OSError as e:
            failed += 1
            print("failed:", items[0], e)
    print(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {'moved' if a.apply else 'would move'} {moved} conversations, "
          f"{size / 2**30:.2f} GB; in use {busy}, failed {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
