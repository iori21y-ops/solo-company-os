#!/usr/bin/env python3
"""Wrap launchd jobs that start /usr/bin/python3 (or Homebrew node) directly in /bin/sh.

Why (2026-12-06): with _data on an external volume, macOS TCC checks Full Disk Access against the
*first* binary launchd starts. /usr/bin/python3 is an Xcode tool shim that shares one code identity
(com.apple.dt.xcode_select.tool-shim-public) with /usr/bin/git etc.; tccd sometimes attributes the
python process to /usr/bin/git (no FDA) and denies access. /bin/sh has FDA and a unique identity,
so the job becomes:  /bin/sh -c 'exec <PY> "$@"' sh <original args...>
Node (2026-12-06): FDA for node is granted to the versioned Cellar path, which changes on every
`brew upgrade`; wrapping in /bin/sh keeps FDA on /bin/sh and survives upgrades.

Usage: launchd_sh_wrap.py [--apply] [--reload]
  default = dry run (prints what would change)
  --apply  = back up originals, rewrite plists, sync identical repo copies
  --reload = bootout/bootstrap changed jobs that are not running right now
"""
import argparse
import os
import plistlib
import shutil
import subprocess
import sys
import time
from pathlib import Path

AGENTS = Path.home() / "Library/LaunchAgents"
PY = str(Path.home() / "projects/_shared/bin/python3")
SH_CMD = 'exec %s "$@"' % PY
NODE = "/opt/homebrew/bin/node"
# first ProgramArguments entry -> sh -c command used to exec the real interpreter
WRAP = {"/usr/bin/python3": SH_CMD, NODE: 'exec %s "$@"' % NODE}
BACKUP = Path.home() / ("projects/_data/shared/backups/launchagents-%s" % time.strftime("%Y%m%d-%H%M"))
REPO_ROOTS = [Path.home() / "projects" / d for d in
              ("content-engine", "cadam", "web-engine", "_meta", "_shared", "keyword-scan", "import-lease")]


def repo_copies(name, original_bytes):
    """Repo plist copies that are byte-identical to the live plist (rule: copies must match)."""
    out = []
    for root in REPO_ROOTS:
        if not root.exists():
            continue
        for p in root.rglob(name):
            if any(x in p.parts for x in ("node_modules", "_archive", ".git")):
                continue
            try:
                if p.read_bytes() == original_bytes:
                    out.append(p)
            except OSError:
                pass
    return out


def running_pid(label):
    r = subprocess.run(["launchctl", "list", label], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if '"PID"' in line:
            return line.split("=")[1].strip(" ;")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--reload", action="store_true")
    a = ap.parse_args()
    uid = os.getuid()
    changed, skipped_running = [], []
    for f in sorted(AGENTS.glob("*.plist")):
        raw = f.read_bytes()
        try:
            d = plistlib.loads(raw)
        except Exception:
            continue
        args = d.get("ProgramArguments") or []
        if not args or args[0] not in WRAP:
            continue
        new_args = ["/bin/sh", "-c", WRAP[args[0]], "sh"] + args[1:]
        copies = repo_copies(f.name, raw)
        print(f"{d.get('Label')}: {args[1:3]} -> sh wrap  repo copies={len(copies)}")
        if not a.apply:
            continue
        BACKUP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, BACKUP / f.name)
        d["ProgramArguments"] = new_args
        data = plistlib.dumps(d)
        f.write_bytes(data)
        for c in copies:
            c.write_bytes(data)
        changed.append(d["Label"])
    if a.apply:
        print(f"\nchanged {len(changed)} plists, backup {BACKUP}")
    if a.reload:
        for label in changed:
            if running_pid(label):
                skipped_running.append(label)
                continue
            path = AGENTS / f"{label}.plist"
            subprocess.run(["launchctl", "bootout", f"gui/{uid}/{label}"], capture_output=True)
            r = subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(path)], capture_output=True, text=True)
            print(f"reload {label}: {'ok' if r.returncode == 0 else r.stderr.strip()}")
        if skipped_running:
            print("\nrunning now (reload later):", " ".join(skipped_running))
    return 0


if __name__ == "__main__":
    sys.exit(main())
