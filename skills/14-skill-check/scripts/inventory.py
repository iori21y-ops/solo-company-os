#!/usr/bin/env python3
"""List the Claude Code automations that already exist for a folder.

Used by the skill-check skill to drop recommendations that duplicate
what is already installed. Read-only: prints a Markdown inventory.

Usage: inventory.py <folder>
"""
import json
import os
import sys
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
