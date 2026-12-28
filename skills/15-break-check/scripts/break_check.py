#!/usr/bin/env python3
"""Break one thing at a time in a throwaway copy and see whether the check notices.

Usage: break_check.py CASES.json [--only ID] [--keep]
Exit: 0 every break was caught, 1 some break was missed, 2 something could not be judged.
Never touches the repository: tracked files are copied, checks run with no network, no secrets and no writes outside the copy.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

# A check that dies on these did not judge anything, so the failure must not count as "caught".
CRASH = re.compile(r"SyntaxError|TransformError|Transform failed|ERR_MODULE_NOT_FOUND|Cannot find module|ReferenceError|command not found|sandbox-exec:")
SECRET = re.compile(r"(^|/)\.env|\.pem$|\.key$|cookies?.*\.json$|credential", re.I)


def find_tsx():
    found = sorted(Path.home().glob(".npm/_npx/*/node_modules/tsx/dist/loader.mjs"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def make_copy(repo, spec, dest):
    paths = spec.get("copy", ["."])
    names = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--", *paths], capture_output=True, text=True, check=True).stdout.split("\0")
    for name in filter(None, names):
        src = repo / name
        if SECRET.search(name) or not src.is_file():
            continue
        out = dest / name
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-c", str(src), str(out)], capture_output=True).returncode and shutil.copy2(src, out)
    if (repo / "node_modules").is_dir():
        (dest / "node_modules").symlink_to(repo / "node_modules")


def run(cmd, work, tmp, extra_env):
    profile = f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{os.path.realpath(tmp)}") (literal "/dev/null"))'
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp), "TMPDIR": str(tmp), "LANG": "en_US.UTF-8", "TZ": "Asia/Seoul", **extra_env}
    try:
        p = subprocess.run(["sandbox-exec", "-p", profile, *cmd], cwd=work, env=env, capture_output=True, text=True, timeout=180)
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        return None, "timed out after 180 s"


def tail(text):
    lines = [l for l in text.strip().splitlines() if l.strip()]
    hit = [l for l in lines if re.search(r"Error|✖|missing", l)]
    return (hit or lines or [""])[0].strip()[:160]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases")
    ap.add_argument("--only")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    cases_file = Path(a.cases).expanduser().resolve()
    spec = json.loads(cases_file.read_text())
    repo = Path(spec["repo"]).expanduser().resolve()
    tsx = find_tsx()
    tmp = Path(tempfile.mkdtemp(prefix="break-check-"))
    work = tmp / "work"
    work.mkdir()
    count = {"caught": 0, "missed": 0, "unknown": 0}

    def say(kind, label, note=""):
        mark = {"caught": "✅ 잡음", "missed": "❌ 못 잡음", "unknown": "⚠️ 판단 못 함"}[kind]
        count[kind] += 1
        print(f"  {mark}  {label}" + (f"  — {note}" if note else ""), flush=True)

    try:
        make_copy(repo, spec, work)
        for probe in cases_file.parent.glob("probes/*.ts"):
            (work / "_probes").mkdir(exist_ok=True)
            shutil.copy2(probe, work / "_probes" / probe.name)
        for check in spec["checks"]:
            if a.only and a.only != check["id"]:
                continue
            print(f"\n■ {check['name']}")
            if check["run"].endswith(".ts"):
                if not tsx:
                    say("unknown", "tsx가 없어 실행 못 함", "npx tsx --version 을 한 번 실행하면 생김")
                    continue
                cmd = ["node", "--import", tsx.as_uri(), check["run"]]
            elif check["run"].endswith(".py"):
                cmd = [sys.executable, "-B", check["run"], *check.get("args", [])]
            else:
                cmd = ["node", check["run"]]
            code, out = run(cmd, work, tmp, check.get("env", {}))
            if code != 0:
                say("unknown", "망가뜨리기 전인데 이미 실패", tail(out))
                continue
            print("  · 정상 상태에서는 통과")
            for b in check["breaks"]:
                path = work / b["file"]
                before = path.read_text() if path.exists() else None
                if "add" in b:
                    if before is not None:
                        say("unknown", b["what"], "넣으려는 파일이 이미 있음")
                        continue
                    made = [p for p in path.parents if not p.exists()]
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(b["add"])
                else:
                    n = (before or "").count(b["find"])
                    if n != 1:
                        say("unknown", b["what"], f"바꿀 자리가 {n}곳(1곳이어야 함) — 코드가 바뀌었으니 목록을 고칠 것")
                        continue
                    path.unlink()  # never write through a clone or link
                    path.write_text(before.replace(b["find"], b["replace"]))
                code, out = run(cmd, work, tmp, check.get("env", {}))
                if "add" in b:
                    path.unlink()
                    for p in made:
                        p.rmdir()
                else:
                    path.write_text(before)
                if code == 0:
                    say("missed", b["what"], b["file"])
                elif code is None or CRASH.search(out):
                    say("unknown", b["what"], tail(out))
                else:
                    say("caught", b["what"], tail(out))
        for s in spec.get("not_covered", []):
            print(f"\n· 시험 안 함: {s}")
    finally:
        if a.keep:
            print(f"\n사본: {tmp}")
        else:
            shutil.rmtree(tmp)
    print(f"\n합계: 잡음 {count['caught']} · 못 잡음 {count['missed']} · 판단 못 함 {count['unknown']}")
    sys.exit(2 if count["unknown"] or not sum(count.values()) else 1 if count["missed"] else 0)


if __name__ == "__main__":
    main()
