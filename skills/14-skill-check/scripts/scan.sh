#!/bin/bash
# Fetch a candidate skill repo into an empty temp folder and run SkillSpector
# (static, no LLM). Prints only findings in parts that actually get installed
# (SKILL.md, scripts, hooks, plugin/MCP config) — docs/examples/svg are noise.
# Nothing from the clone is executed. Nothing is installed.
#
# Usage: scan.sh <owner/repo | https://github.com/owner/repo> [skill-subfolder]
#   e.g. scan.sh supabase/agent-skills skills/supabase
set -eu
[ $# -ge 1 ] || { echo "usage: scan.sh <owner/repo|url> [subfolder]" >&2; exit 2; }
src="$1"; sub="${2:-}"
case "$src" in http*) url="$src";; *) url="https://github.com/${src%@*}";; esac

work="$(mktemp -d "${TMPDIR:-/tmp}/skill-check.XXXXXX")"
# keep .git outside the scanned folder (its sample hooks are noise)
git clone -q --depth 1 --separate-git-dir "$work/gitdir" "$url" "$work/repo"
target="$work/repo"
[ -n "$sub" ] && target="$work/repo/$sub"
[ -d "$target" ] || { echo "no such folder: $sub" >&2; ls "$work/repo" >&2; exit 1; }

skillspector scan "$target" --recursive --no-llm --format json \
  --output "$work/report.json" >/dev/null 2>&1 || true

python3 -I - "$work/report.json" "$target" <<'PY'
import json, re, sys
rep, root = sys.argv[1], sys.argv[2]
try:
    d = json.load(open(rep))
except Exception as e:
    sys.exit(f"skillspector report missing: {e}")
reports = d if isinstance(d, list) else [d]
INSTALLED = re.compile(r'(^|/)(SKILL\.md|scripts/|hooks?/|plugin\.json|hooks\.json|\.mcp\.json|settings\.json|.*\.(sh|py|js|ts|mjs)$)')
NOISE = re.compile(r'(^|/)(examples?|docs?|tests?|assets|node_modules)/|\.(svg|png|jpg|gif|lock)$')
for r in reports:
    ra = r.get("risk_assessment", {})
    print(f"## {r.get('skill',{}).get('name')} — {ra.get('severity')} / {ra.get('recommendation')}")
    comps = r.get("components", [])
    exe = [c["path"] for c in comps if (c.get("executable") or c.get("type") in ("shell", "python", "javascript")) and not NOISE.search(c["path"])]
    print(f"파일 {len(comps)}개, 실행 파일 {len(exe)}개: {', '.join(exe[:15])}")
    shown = skipped = 0
    for i in r.get("issues", []):
        f = i.get("location", {}).get("file", "")
        if NOISE.search(f) or not INSTALLED.search(f):
            skipped += 1
            continue
        shown += 1
        snip = (i.get("code_snippet") or "").strip().splitlines()
        snip = snip[0][:140] if snip else ""
        print(f"- [{i.get('severity')}] {i.get('category')}/{i.get('pattern')} "
              f"{f}:{i.get('location',{}).get('start_line')} — {snip}")
    print(f"(설치되는 부분 지적 {shown}건 표시, 문서·예시 등 {skipped}건 제외)\n")
PY
echo "원본: $target"
echo "보고서: $work/report.json"
