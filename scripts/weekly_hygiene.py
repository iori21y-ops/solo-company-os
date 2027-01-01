#!/usr/bin/env python3
"""Weekly hygiene report & 1-click _archive cleanup card (2026-12-10 owner decision #6).

Read-only towards all git repos, with one exception: after the owner's ✅ on an instruction-trim card,
instruction_trim.py commits that CLAUDE.md move (2027-01-01 owner decision). NEVER pushes, NEVER uses rm -rf.
Modes:
  --report [--dry-run] : Monday 09:15 (com.solo.weekly-hygiene). Summarizes:
      1) uncommitted / untracked file counts + unpushed commits across the main repos (flags recent <60m activity as active session);
      2) infra-map ledger drift one-liner + latest doc_audit counts (missing paths, copied helpers);
      3) ~/projects/_archive/<YYYY-MM-DD> folders older than 7 days -> posts a separate ✅/❌ approval card in #시스템알림.
  --poll [--dry-run]   : every 30 min (com.solo.weekly-hygiene-poll). Returns in <10 ms with 0 network calls unless an
                         archive cleanup card is in status 'asked'. On owner ✅, moves the approved >=7-day archive folders
                         to macOS Trash (~/.Trash/_archive_purged_<ts>/) via shutil.move (never rm -rf).

Python 3.9.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path.home() / "projects/_shared"))

from solo_common import discord_client as dc  # noqa: E402
from solo_common import notify  # noqa: E402

KST = timezone(timedelta(hours=9))
HOME = Path.home()
PROJECTS = HOME / "projects"
ARCHIVE = PROJECTS / "_archive"
TRASH = HOME / ".Trash"
DOC_AUDIT_JSON = PROJECTS / "_meta/logs/doc_audit.json"
INFRA_BUILD = PROJECTS / "cadam/ops/infra_map/build.py"
STATE_DIR = PROJECTS / "_data/shared/work/hygiene"
FALLBACK_DIR = Path("/tmp/solo_hygiene_fallback")
CHANNEL = "시스템알림"
DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REPOS = [
    "_meta",
    "_shared",
    "cadam",
    "cadam/services/gpu-agent",
    "content-engine",
    "content-engine/video",
    "web-engine/cadam-web",
    "web-engine/cadam-erp",
    "import-lease",
    "keyword-scan",
]


def now_kst() -> datetime:
    return datetime.now(KST)


def state_file() -> Path:
    try:
        if Path("/Volumes/NVMe2T").is_dir():
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            return STATE_DIR / "archive_card.json"
    except OSError:
        pass
    FALLBACK_DIR.mkdir(parents=True, exist_ok=True)
    return FALLBACK_DIR / "archive_card.json"


def load_state() -> dict:
    p = state_file()
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(st: dict) -> None:
    p = state_file()
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def dir_size_mb(p: Path) -> float:
    total = 0
    for root, _, files in os.walk(p):
        for fn in files:
            try:
                total += (Path(root) / fn).lstat().st_size
            except OSError:
                pass
    return round(total / (1024 * 1024), 1)


def repo_hygiene_lines() -> list[str]:
    lines = []
    now_ep = time.time()
    for rel in REPOS:
        rp = PROJECTS / rel
        if not (rp / ".git").exists():
            continue
        r = subprocess.run(["git", "-C", str(rp), "status", "-sb"], capture_output=True, text=True, timeout=15)
        out = [l for l in r.stdout.splitlines() if l.strip()]
        if not out:
            continue
        head = out[0]
        dirty_lines = out[1:]
        ahead_m = re.search(r"ahead (\d+)", head)
        ahead = int(ahead_m.group(1)) if ahead_m else 0
        if not dirty_lines and ahead == 0:
            continue
        recent = False
        for dl in dirty_lines[:30]:
            fp = rp / dl[3:].strip().strip('"')
            try:
                if now_ep - fp.stat().st_mtime < 3600:
                    recent = True
                    break
            except OSError:
                continue
        parts = []
        if ahead:
            parts.append(f"미push {ahead}커밋")
        if dirty_lines:
            parts.append(f"미커밋 {len(dirty_lines)}개")
        if recent:
            parts.append("최근 1시간 내 작업 흔적")
        lines.append(f"• `{rel}`: {' · '.join(parts)}")
    return lines


def infra_and_doc_lines() -> list[str]:
    lines = []
    if INFRA_BUILD.is_file():
        r = subprocess.run(["/usr/bin/python3", str(INFRA_BUILD), "--summary"], capture_output=True, text=True, timeout=45)
        s = (r.stdout or "").strip().splitlines()
        if s:
            lines.append(s[-1])
    if DOC_AUDIT_JSON.is_file():
        try:
            d = json.loads(DOC_AUDIT_JSON.read_text(encoding="utf-8"))
            counts = d.get("counts") or {}
            miss = counts.get("missing", len(d.get("missing") or []))
            pl = counts.get("plist", len(d.get("plist") or []))
            hc = d.get("helper_copies")
            hlp = sum(hc.values()) if isinstance(hc, dict) else d.get("copied_helpers_total", "?")
            lines.append(f"📄 문서 점검: 없는 경로 {miss}건 · plist 사본 차이 {pl}건 · 복사된 도우미 {hlp}개")
        except (OSError, ValueError):
            pass
    return lines


def old_archive_folders(min_age_days: int = 7) -> list[dict]:
    if not ARCHIVE.is_dir():
        return []
    cutoff = date.today() - timedelta(days=min_age_days)
    out = []
    for d in sorted(ARCHIVE.iterdir()):
        if not d.is_dir() or not DATE_DIR_RE.match(d.name):
            continue
        try:
            folder_date = date.fromisoformat(d.name)
        except ValueError:
            continue
        if folder_date <= cutoff:
            out.append({"name": d.name, "path": str(d), "mb": dir_size_mb(d), "age_days": (date.today() - folder_date).days})
    return out


def instruction_size_lines() -> list[str]:
    try:
        import instruction_trim
        return instruction_trim.size_lines()
    except Exception as e:  # noqa: BLE001 - must not stop the weekly report
        return [f"⚠️ 지침 크기 점검 실패: {str(e)[:120]}"]


def run_instruction_trim(report: bool) -> None:
    """Runs after the archive work. A failure is alerted at most once a day and never stops this job."""
    try:
        import instruction_trim
        if report:
            print("\n".join(instruction_trim.monthly()))
        else:
            instruction_trim.poll()
    except Exception as e:  # noqa: BLE001
        print(f"[instruction_trim] {e}", file=sys.stderr)
        mark = Path("/tmp") / f"instruction-trim-alert-{now_kst():%Y%m%d}"
        if not mark.exists():
            mark.touch()
            try:
                notify.send(f"⚠️ 지침 자동 정리 실패: {str(e)[:300]}", "system")
            except Exception as e2:  # noqa: BLE001
                print(f"[instruction_trim] alert failed: {e2}", file=sys.stderr)


def cmd_report(dry_run: bool) -> int:
    t = now_kst()
    repos = repo_hygiene_lines()
    meta_lines = infra_and_doc_lines() + instruction_size_lines()
    archives = old_archive_folders(7)

    body = [f"🧹 **주간 코드·문서·보관함 위생 보고 ({t:%Y-%m-%d})**", "_(읽기 전용 요약 — 타 세션 보호를 위해 자동 커밋·push는 하지 않습니다)_", ""]
    body.append("**1) 저장소 미push·미커밋 현황**")
    body += (repos[:12] if repos else ["• 전 저장소 깨끗함 ✅"])
    body.append("")
    body.append("**2) 인프라 원장·문서 정합성**")
    body += (meta_lines if meta_lines else ["• 요약 없음"])
    body.append("")
    if archives:
        tot_mb = round(sum(a["mb"] for a in archives), 1)
        body.append(f"**3) 보관함(`_archive`) 7일 경과**: {len(archives)}개 폴더 ({tot_mb} MB) → 아래 승인 카드에서 ✅ 시 맥 휴지통으로 비웁니다.")
    else:
        body.append("**3) 보관함(`_archive`) 7일 경과**: 비울 항목 없음 ✅")

    report_txt = "\n".join(body)
    print(report_txt)
    if dry_run:
        if archives:
            print("\n[dry-run] archive cleanup candidates:", [a["name"] for a in archives])
        return 0

    notify.send(report_txt[:1900], "system")

    if archives:
        st = load_state()
        if st.get("status") != "asked" or st.get("folders") != [a["name"] for a in archives]:
            cid = dc.find_channel(CHANNEL)
            if cid:
                card_lines = [
                    f"🗑️ **보관함(`~/projects/_archive`) 7일 경과분 비우기 승인 ({len(archives)}개 폴더)**",
                    *[f"• `{a['name']}` ({a['age_days']}일 경과 · {a['mb']} MB)" for a in archives[:12]],
                    "",
                    "✅ = 맥 휴지통(`~/.Trash`)으로 이동해 보관함 비우기 (`rm -rf` 미사용) · ❌ = 그대로 두기",
                ]
                m = dc.send(cid, "\n".join(card_lines)[:1900])
                for e in ("✅", "❌"):
                    dc.react(cid, m["id"], e)
                save_state({
                    "status": "asked",
                    "channel_id": cid,
                    "msg_id": m["id"],
                    "asked_at": t.isoformat(timespec="seconds"),
                    "folders": [a["name"] for a in archives],
                })
    return 0


def cmd_poll(dry_run: bool) -> int:
    st = load_state()
    if st.get("status") != "asked":
        return 0
    t = now_kst()
    asked = datetime.fromisoformat(st["asked_at"])
    owner = dc.owner_id()
    yes = dc.owner_reacted(st["channel_id"], st["msg_id"], "✅", owner)
    no = dc.owner_reacted(st["channel_id"], st["msg_id"], "❌", owner)
    say = lambda m: dc.send(st["channel_id"], m[:1900], reply_to=st["msg_id"])  # noqa: E731

    if no:
        if dry_run:
            print("[dry-run] owner ❌ on archive card")
            return 0
        st["status"] = "kept"
        save_state(st)
        say("⏸️ 보관함을 비우지 않고 그대로 두었습니다.")
        return 0
    if not yes:
        if (t - asked) >= timedelta(days=6) and not dry_run:
            st["status"] = "expired"
            save_state(st)
        return 0
    if dry_run:
        print("[dry-run] owner ✅ — would move folders to ~/.Trash:", st.get("folders"))
        return 0

    dest_root = TRASH / f"_archive_purged_{t:%Y%m%d_%H%M%S}"
    dest_root.mkdir(parents=True, exist_ok=True)
    moved = []
    for name in st.get("folders") or []:
        if not DATE_DIR_RE.match(name):
            continue
        src = ARCHIVE / name
        if src.is_dir():
            shutil.move(str(src), str(dest_root / name))
            moved.append(name)
    st.update(status="purged", purged_at=t.isoformat(timespec="seconds"), moved=moved, trash_path=str(dest_root))
    save_state(st)
    say(f"✅ 보관함 {len(moved)}개 폴더를 맥 휴지통(`{dest_root.name}`)으로 옮겨 정리했습니다: {', '.join(moved) or '없음'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--report", action="store_true")
    g.add_argument("--poll", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    try:
        return cmd_report(a.dry_run) if a.report else cmd_poll(a.dry_run)
    finally:
        if not a.dry_run:
            run_instruction_trim(a.report)


if __name__ == "__main__":
    sys.exit(main())
