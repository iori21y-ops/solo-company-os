#!/usr/bin/env python3
"""Antigravity PreToolUse hook: prevent infinite mobile hang on external volumes.

When read_file / edit_file / write_file targets ~/projects/_data (a symlink to
/Volumes/NVMe2T/_data) or any /Volumes/* path, Antigravity's file tool stalls
indefinitely on mobile sessions waiting for a desktop volume permission prompt.
This hook immediately denies such file-tool calls and instructs the model to
use run_command (BypassSandbox: true) instead.
"""
import json
import os
import sys

PATH_KEYS = (
    "Path",
    "path",
    "TargetFile",
    "targetFile",
    "AbsolutePath",
    "absolutePath",
    "File",
    "file",
)

SAFE_PREFIXES = (
    "/Users/kim/projects/",
    "/Users/kim/.gemini/",
    "/Users/kim/.claude/",
    "/tmp/",
    "/private/tmp/",
)

DENY_REASON = (
    "외장 SSD(/Volumes/ 및 ~/projects/_data 심볼릭 링크) 경로에 read_file/edit_file/write_file을 "
    "직접 호출하면 모바일 세션에서 데스크톱 볼륨 권한 대기로 무한 멈춤이 발생합니다. "
    "대신 run_command(BypassSandbox: true)에서 python3·head·sed·cp 등으로 읽거나 쓰세요."
)


def extract_paths(args):
    paths = []
    if not isinstance(args, dict):
        return paths
    for k in PATH_KEYS:
        v = args.get(k)
        if isinstance(v, str) and v.strip():
            cleaned = v.strip()
            if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
                cleaned = cleaned[1:-1]
            paths.append(cleaned)
    return paths


def decide(payload):
    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    cwd = payload.get("cwd") or "/Users/kim/projects"

    paths = extract_paths(args)
    if not paths:
        return {"decision": "ask"}

    all_safe = True
    for raw in paths:
        expanded = os.path.expanduser(raw)
        if not os.path.isabs(expanded):
            expanded = os.path.join(cwd, expanded)
        norm = os.path.normpath(expanded)
        real = os.path.realpath(norm)

        if (
            norm == "/Users/kim/projects/_data"
            or norm.startswith("/Users/kim/projects/_data/")
            or norm.startswith("/Volumes/")
            or real.startswith("/Volumes/")
        ):
            return {"decision": "deny", "reason": DENY_REASON}

        if not (
            real == "/Users/kim/projects"
            or real.startswith(SAFE_PREFIXES)
        ):
            all_safe = False

    if all_safe:
        return {"decision": "allow"}
    return {"decision": "ask"}


def main():
    try:
        raw_in = sys.stdin.read()
        payload = json.loads(raw_in) if raw_in.strip() else {}
        out = decide(payload)
    except Exception:
        out = {"decision": "ask"}
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
