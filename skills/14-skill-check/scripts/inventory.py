#!/usr/bin/env python3
"""List the Claude Code automations that already exist for a folder.

Used by the skill-check skill to drop recommendations that duplicate
what is already installed. Read-only: prints a Markdown inventory.

Usage: inventory.py <folder>
"""
import json
import re
import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()


def load_json(p):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return None


def skill_names(d):
    d = Path(d)
    if not d.is_dir():
        return []
    out = []
    for c in sorted(d.iterdir()):
        if c.name.startswith(".") or c.name.startswith("_"):
            continue
        if c.is_dir() or c.is_symlink():
            tag = " (link)" if c.is_symlink() else ""
            out.append(c.name + tag)
    return out


def hooks_of(settings):
    rows = []
    for ev, arr in ((settings or {}).get("hooks") or {}).items():
        for h in arr:
            for x in h.get("hooks", []):
                cmd = (x.get("command") or x.get("prompt") or "")[:100]
                rows.append(f"{ev} [{h.get('matcher') or '*'}] {cmd}")
    return rows


RISKY_RE = re.compile(r"git push|^Bash\(git:\*\)|apply_migration|execute_sql|deploy|restart|"
                      r"kickstart|bootout|launchctl load|update_firewall|vercel --prod|rm -")
SECRET_RE = re.compile(r"bot\d{6,}:[A-Za-z0-9_-]{20,}|eyJ[A-Za-z0-9_-]{20,}|([A-Za-z0-9]{4} ){5}[A-Za-z0-9]{4}"
                       r"|-u [^ ]+:[^ ]{6,}|Authorization|(?i:password|token|secret|apikey|api_key)[=: ]+\S{8,}")
# Broad execution allows (added 2026-12-08, G6): any code/shell runner allowed
# wholesale is as good as no permission prompt. Matches both `cmd:*` and `cmd *`.
BROAD_CMDS = ["python3", "python", "node", "npx tsx", "curl", "find", "xargs kill",
              "npm install", "pip3 install", "pip install"]
BROAD_RE = re.compile(r"^Bash\((?:" + "|".join(re.escape(c) for c in BROAD_CMDS) + r")(?::\*| \*)\)$"
                      r"|^Edit\(~?/(?:Users/[^/]+/|)Library/LaunchAgents/\*\*\)$"
                      r"|^Edit\(~/Library/LaunchAgents/\*\*\)$"
                      r"|^Bash\(/usr/libexec/PlistBuddy[ :]\*\)$")
SKIP_DIRS = {"node_modules", ".git", ".venv", "venv", ".next", "__pycache__"}


def sub_claude_dirs(folder, max_depth=4):
    """Find .claude dirs below the folder (not the folder's own)."""
    out = []
    for root, dirs, _ in os.walk(folder):
        depth = Path(root).relative_to(folder).parts
        if len(depth) >= max_depth:
            dirs[:] = []
            continue
        if ".claude" in dirs and Path(root) != folder:
            out.append(Path(root) / ".claude")
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
    return sorted(out)


def claude_p_without_guard(folder, max_files=3000):
    """List `claude -p` / "-p" calls in code lacking --permission-mode dontAsk or --tools.

    Looks at the call line plus the next 8 lines (args are often split over lines).
    """
    out, n = [], 0
    pat = re.compile(r"claude\b.*(?:\s-p\b|[\"']-p[\"'])|[\"']claude[\"'].*[\"']-p[\"']")
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != "dist" and d != "build"]
        for fn in files:
            if not fn.endswith((".py", ".js", ".mjs", ".sh")):
                continue
            n += 1
            if n > max_files:
                return out + ["(파일 너무 많아 일부만 검사)"]
            fp = Path(root) / fn
            try:
                lines = fp.read_text(errors="ignore").splitlines()
            except Exception:
                continue
            for i, line in enumerate(lines):
                if "claude" not in line or not pat.search(line) or line.lstrip().startswith(("#", "//")):
                    continue
                nxt = [j for j in range(i + 1, min(i + 9, len(lines))) if "claude" in lines[j]]
                ctx = " ".join(lines[i:(nxt[0] if nxt else i + 9)])
                if not (re.search(r"dontAsk", ctx) and re.search(r"--tools", ctx)):
                    miss = [m for m, ok in (("--permission-mode dontAsk", "dontAsk" in ctx),
                                            ("--tools", "--tools" in ctx)) if not ok]
                    out.append(f"{fp.relative_to(folder)}:{i + 1} — 빠짐: {', '.join(miss)}")
    return out


def worktree_info(folder):
    try:
        r = subprocess.run(["git", "-C", str(folder), "worktree", "list"],
                           capture_output=True, text=True, timeout=10)
    except Exception:
        return ["git 확인 실패"]
    if r.returncode != 0:
        return ["git 리포 아님"]
    rows = [l for l in r.stdout.splitlines() if l.strip()]
    gitp = folder / ".git"
    info = []
    if gitp.is_file():
        info.append("이 폴더는 worktree (.git이 파일) — 훅은 본 리포와 공유")
    if len(rows) > 1:
        info.append(f"worktree {len(rows)}개 — git 훅은 모든 worktree가 공유")
    if not info:
        info.append("worktree 없음 (단독)")
    return info + rows


def session_counts(folder, days=14):
    """Count transcripts by kind over the last N days.

    Marker (checked on real files 2026-12-08): first user line has
    entrypoint "sdk-cli" for claude -p runs; "cli"/"claude-desktop" etc. = human.
    """
    base = HOME / ".claude/projects"
    cutoff = time.time() - days * 86400

    def enc(p):
        return re.sub(r"[^A-Za-z0-9-]", "-", str(p))

    def kind(fp):
        try:
            with open(fp, errors="ignore") as f:
                for line in f:
                    if '"user"' not in line:
                        continue
                    o = json.loads(line)
                    if o.get("type") != "user":
                        continue
                    ep = o.get("entrypoint")
                    return "auto" if ep == "sdk-cli" else ("human" if ep else "unknown")
        except Exception:
            pass
        return "unknown"

    def count(d, needle=None):
        c = {"human": 0, "auto": 0, "unknown": 0}
        if not d.is_dir():
            return c
        for fp in d.glob("*.jsonl"):
            try:
                if fp.stat().st_mtime < cutoff:
                    continue
                if needle and needle.encode() not in fp.read_bytes():
                    continue
            except Exception:
                continue
            c[kind(fp)] += 1
        return c

    own = count(base / enc(folder))
    home_c = count(base / enc(HOME / "projects"), needle=str(folder))
    rows = [f"이 폴더에서 시작한 세션(최근 {days}일): 사람 {own['human']} · 자동(claude -p) {own['auto']}"
            + (f" · 판별불가 {own['unknown']}" if own["unknown"] else ""),
            f"~/projects에서 시작했고 이 폴더 경로가 나온 세션: 사람 {home_c['human']} · 자동 {home_c['auto']}"]
    if home_c["human"] > own["human"] and home_c["human"] > 0:
        rows.append("⚠ 사람 세션 대부분이 ~/projects(홈)에서 열림 — 이 폴더의 .claude 설정·훅·deny는 그 세션에 "
                    "적용 안 됨 (전역 설정·_meta로 막아야 함)")
    return rows


def section(title, items):
    print(f"\n## {title}")
    if not items:
        print("- (없음)")
    for i in items:
        print(f"- {i}")


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: inventory.py <folder>")
    folder = Path(sys.argv[1]).expanduser().resolve()
    print(f"# 이미 있는 자동화 — {folder}")

    section("공용 스킬 (_meta/skills)", skill_names(HOME / "projects/_meta/skills"))
    section("전역 스킬 (~/.claude/skills)", skill_names(HOME / ".claude/skills"))
    section("다른 도구 스킬 (~/.agents/skills)", skill_names(HOME / ".agents/skills"))
    section("이 폴더 스킬 (.claude/skills)", skill_names(folder / ".claude/skills"))
    cmds = folder / ".claude/commands"
    section("이 폴더 명령 (.claude/commands)",
            sorted(p.stem for p in cmds.glob("*.md")) if cmds.is_dir() else [])

    g = load_json(HOME / ".claude/settings.json") or {}
    section("전역 훅 (~/.claude/settings.json)", hooks_of(g))
    hookdir = HOME / ".claude/hooks"
    section("전역 훅 파일 (~/.claude/hooks)",
            sorted(p.name for p in hookdir.iterdir() if p.is_file()) if hookdir.is_dir() else [])
    proj_rows = []
    for name in ("settings.json", "settings.local.json"):
        s = load_json(folder / ".claude" / name)
        proj_rows += [f"{name}: {r}" for r in hooks_of(s)]
    section("이 폴더 훅 (.claude/settings*.json)", proj_rows)

    deny = list((g.get("permissions") or {}).get("deny") or [])
    for name in ("settings.json", "settings.local.json"):
        s = load_json(folder / ".claude" / name) or {}
        deny += [f"{name}: {d}" for d in (s.get("permissions") or {}).get("deny") or []]
    section("막아 둔 명령 (permissions.deny)", deny)

    # Risky auto-allows and secrets stored in allow rules (added 2026-12-08:
    # earlier inventory only showed deny and missed git push / migration allows).
    files = [("전역", HOME / ".claude/settings.json")]
    for name in ("settings.json", "settings.local.json"):
        files.append(("이 폴더", folder / ".claude" / name))
    for sub in sub_claude_dirs(folder):
        for name in ("settings.json", "settings.local.json"):
            files.append((f"하위 {sub.parent.relative_to(folder)}", sub / name))
    risky, secrets, modes = [], [], []
    for label, p in files:
        s = load_json(p)
        if not s:
            continue
        perms = s.get("permissions") or {}
        if perms.get("defaultMode"):
            modes.append(f"{label} {p.name}: defaultMode={perms['defaultMode']}")
        for a in perms.get("allow") or []:
            if SECRET_RE.search(a):
                secrets.append(f"{label} {p.name}: 비밀값 의심 1줄 (값 미출력)")
            elif RISKY_RE.search(a) or BROAD_RE.search(a.strip()):
                risky.append(f"{label} {p.name}: {a[:90]}")
    section("권한 모드 (defaultMode)", modes)
    section("⚠ 승인 대상인데 자동 허용된 것 (permissions.allow)", risky)
    section("⚠ 허용 목록에 저장된 비밀값 의심", secrets)
    section("하위 폴더 .claude (그 폴더에서 시작한 세션에만 적용 — 자동 작업 cwd 확인)",
            [str(d.relative_to(folder)) for d in sub_claude_dirs(folder)])

    section("세션 수 (최근 14일, 사람 vs 자동)", session_counts(folder))
    section("git worktree", worktree_info(folder))
    section("⚠ claude -p 호출 중 --permission-mode dontAsk / --tools 빠진 곳 (file:line)",
            claude_p_without_guard(folder))

    agents = folder / "AGENTS.md"
    claude_md = folder / "CLAUDE.md"
    if agents.exists():
        same = (agents.resolve() == claude_md.resolve()) or (
            claude_md.exists() and agents.read_text(errors="ignore") == claude_md.read_text(errors="ignore"))
        ag = [f"AGENTS.md 있음 — CLAUDE.md와 {'같음' if same else '다름(확인 필요)'}",
              ".claude 훅·deny는 Antigravity 세션에는 안 걸림 → 양쪽 방어 필요 항목은 [AGY 별도 확인] 표시"]
    else:
        ag = ["AGENTS.md 없음"]
    section("Antigravity 참고", ag)

    plugins = g.get("enabledPlugins") or {}
    section("플러그인", [f"{k} — {'켜짐' if v else '꺼짐'}" for k, v in plugins.items()])

    cj = load_json(HOME / ".claude.json") or {}
    mcp = [f"전역: {k}" for k in (cj.get("mcpServers") or {})]
    mcp += [f"이 폴더: {k}" for k in
            ((cj.get("projects") or {}).get(str(folder), {}).get("mcpServers") or {})]
    pm = load_json(folder / ".mcp.json") or {}
    mcp += [f".mcp.json: {k}" for k in (pm.get("mcpServers") or {})]
    section("MCP 서버 (로컬 설정)", mcp)
    print("\n※ claude.ai 커넥터(Supabase·Vercel·Gmail·Drive·Linear 등)는 설정 파일에 없다 — "
          "세션의 도구 목록(mcp__claude_ai_*, mcp__plugin_*)으로 확인.")


if __name__ == "__main__":
    main()
