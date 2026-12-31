#!/usr/bin/env python3
"""Call Antigravity (agy) as a worker from Claude Code. Rule: governance/WORK_RULES.md 7.1.1.

  agy_worker.py read   -p "task" FILE...             read + summarize   (Neon, read-only; --light = Hydrogen for simple sorting)
  agy_worker.py review -p "task" FILE...             review / 2nd view  (Neon, read-only)
  agy_worker.py edit   -p "task" FILE... [--ref F]   edit or create the listed files (Neon, in a git worktree)
  agy_worker.py apply  WORKTREE                      copy the reviewed diff to the main tree (no commit), drop the worktree
  agy_worker.py drop   WORKTREE                      throw the worktree away
  agy_worker.py stats                                calls in the last 7 days

"-p -" reads the task from stdin. Only the listed files are readable/writable for agy; terminal commands stay denied.
Exit codes: 0 ok, 1 agy failed or empty answer, 2 refused before calling agy, 3 edit finished without any change.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
LOG = os.path.join(HOME, ".claude", "hooks", "state", "agy_worker.jsonl")
LIGHT = "gemini-4-hydrogen-medium"
MODEL = {"read": "gemini-4-neon-medium", "review": "gemini-4-neon-medium", "edit": "gemini-4-neon-medium"}
SECRET = re.compile(r"(^|/)\.env|cookie|secret|credential|token\.|oauth|\.pem$|\.key$|\.p12$|id_rsa|id_ed25519|"
                    r"publishers/naver/config\.json", re.I)
WT_MARK = "/.claude/worktrees/agy-"
IMAGE = re.compile(r"\.(png|jpe?g|webp|gif)$", re.I)
# without this line the model silently reads typos as the correct word (tested 2026-12-30)
IMAGE_RULE = ("이미지는 직접 열어 본다. 글자는 뜻으로 짐작하거나 고쳐 읽지 말고 한 자씩 보이는 그대로 옮긴 뒤 "
              "맞춤법·숫자 자릿수와 비교한다. 볼 수 없으면 추측하지 말고 볼 수 없다고 적는다.")
VIDEO_LESSONS = os.path.join(HOME, "projects", "cadam", "services", "gpu-agent", "docs", "directing-lessons.md")
DRAMA_CLAUDE = os.path.join(HOME, "projects", "content-engine", "brands", "drama", "CLAUDE.md")
DRAMA_TPL = os.path.join(HOME, "projects", "content-engine", "brands", "drama", "_TEMPLATE_DIRECTING.md")
STORY_CLAUDE = os.path.join(HOME, "projects", "content-engine", "video", "story", "CLAUDE.md")
STORY_GUIDE = os.path.join(HOME, "projects", "content-engine", "video", "story", "SCENES_GUIDE.md")
VIDEO_CLAUDE = os.path.join(HOME, "projects", "content-engine", "video", "CLAUDE.md")


def auto_video_refs(paths):
    """Attach §8 directing rules automatically whenever video/drama files are delegated to Antigravity."""
    joined = "\n".join(paths)
    extra = []
    is_drama = "/brands/drama/" in joined
    is_story = "/video/story/" in joined
    is_video = is_drama or is_story or "/content-engine/video/" in joined or "/brands/rentailor/video/" in joined or "/services/gpu-agent/" in joined
    if is_video and os.path.isfile(VIDEO_LESSONS):
        extra.append(VIDEO_LESSONS)
    if is_drama:
        for p in (DRAMA_CLAUDE, DRAMA_TPL):
            if os.path.isfile(p):
                extra.append(p)
    elif is_story:
        for p in (STORY_CLAUDE, STORY_GUIDE, VIDEO_CLAUDE):
            if os.path.isfile(p):
                extra.append(p)
    elif "/content-engine/video/" in joined and os.path.isfile(VIDEO_CLAUDE):
        extra.append(VIDEO_CLAUDE)
    return [p for p in extra if p not in paths]


def refuse(msg):
    print(f"[agy_worker] 거절: {msg}", file=sys.stderr)
    sys.exit(2)


def git(cwd, *args, check=True, data=None):
    r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, input=data)
    if check and r.returncode:
        refuse(f"git {args[0]} 실패: {r.stderr.decode(errors='replace').strip()}")
    return r


def checked_path(p, must_exist=True):
    full = os.path.realpath(os.path.expanduser(p))
    for shown in (os.path.abspath(os.path.expanduser(p)), full):
        if SECRET.search(shown):
            refuse(f"비밀 파일로 보임 — {p}")
        if shown.startswith("/Volumes/") or shown.startswith(os.path.join(HOME, "projects", "_data") + os.sep):
            refuse(f"_data·/Volumes 파일은 안티가 멈춘다 — {p}")
    if os.path.isdir(full):
        refuse(f"폴더 말고 파일을 하나씩 적는다(안티는 목록을 못 본다) — {p}")
    if must_exist and not os.path.isfile(full):
        refuse(f"파일 없음 — {p}")
    return full


def log(row):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": int(time.time()), **row}, ensure_ascii=False) + "\n")


def call(kind, task, reads, writes, cwd, timeout, model=None):
    extra_refs = auto_video_refs(list(reads) + list(writes))
    all_reads = list(reads) + [p for p in extra_refs if p not in reads]
    lines = ["아래 일을 끝까지 하고 한국어로 보고한다. 중간 경과만 말하고 끝내지 않는다.",
             "파일 도구만 쓴다. 터미널 명령과 폴더 목록 보기는 자동으로 거절되므로 쓰지 않는다.",
             "커밋·push·삭제·재시작·DB 쓰기 금지. 아래에 없는 파일은 열거나 고치지 않는다.", ""]
    if extra_refs:
        lines += ["영상·드라마 필수 기준: 읽을 파일에 포함된 directing-lessons.md §8(모든 영상 §8.1 공통 + 렌테일러 §8.2 / 드라마 §8.3, 장면표 §8.5)과 해당 폴더 CLAUDE.md 규칙을 반드시 먼저 읽고 적용한다.", ""]
    if writes:
        lines += ["고치거나 새로 만들 파일(이 파일만):", *writes, ""]
    refs = [r for r in all_reads if r not in writes]
    if refs:
        lines += ["읽을 파일(고치지 않는다):", *refs, ""]
    if any(IMAGE.search(p) for p in all_reads):
        lines += [IMAGE_RULE, ""]
    lines += ["할 일:", task, "",
              "보고: " + ("바꾼 파일, 확인한 방법, 못 한 것을 짧게." if writes else
                        "결론 먼저, 근거는 파일 이름과 줄로. 못 읽은 파일과 확실하지 않은 것은 따로 적는다.")]
    allow = [f"read_file({p})" for p in all_reads] + [f"write_file({p})" for p in writes]
    cmd = ["agy", "--settings", json.dumps({"permissions": {"allow": allow}}), "--model", model or MODEL[kind],
           "--mode", "accept-edits" if writes else "plan", "--print-timeout", f"{timeout}s", "-p", "\n".join(lines)]
    start = time.time()
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout + 30,
                           stdin=subprocess.DEVNULL)
        out, err, code = r.stdout.strip(), r.stderr.strip(), r.returncode
    except subprocess.TimeoutExpired:
        out, err, code = "", "시간 초과", 124
    except FileNotFoundError:
        out, err, code = "", "agy 명령을 찾지 못함", 127
    if out.startswith("agy: no output produced"):
        code = code or 1
    print(out or "(보고문이 비어 있음)")
    if err:
        print(f"[stderr] {err[-1500:]}")
    return bool(out) and code == 0, round(time.time() - start)


def run_edit(a):
    first = checked_path(a.files[0], must_exist=False)
    parent = os.path.dirname(first)
    while not os.path.isdir(parent):
        parent = os.path.dirname(parent)
    root = os.path.realpath(git(parent, "rev-parse", "--show-toplevel").stdout.decode().strip())
    if WT_MARK in root + "/":
        refuse("작업 사본 안에서는 부르지 않는다")
    rel_w = [os.path.relpath(checked_path(f, must_exist=False), root) for f in a.files]
    rel_r = [os.path.relpath(checked_path(f), root) for f in a.ref]
    if any(r.startswith("..") for r in rel_w + rel_r):
        refuse("한 번에 한 저장소의 파일만 맡긴다")
    dirty = git(root, "status", "--porcelain", "--", *rel_w, *rel_r).stdout.decode().strip()
    if dirty:
        refuse(f"커밋 안 된 변경이 있음(checkpoint 커밋 먼저, 다른 세션 것이면 보고):\n{dirty}")
    missing = [r for r in rel_w + rel_r if os.path.exists(os.path.join(root, r))
               and git(root, "ls-files", "--error-unmatch", "--", r, check=False).returncode]
    if missing:
        refuse(f"git에 없는 파일이라 작업 사본에 안 들어간다: {', '.join(missing)}")
    # keep worktrees out of `git status` without touching the tracked .gitignore
    exclude = git(root, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude").stdout.decode().strip()
    old = open(exclude, encoding="utf-8").read() if os.path.exists(exclude) else ""
    if ".claude/worktrees/" not in old:
        os.makedirs(os.path.dirname(exclude), exist_ok=True)
        with open(exclude, "a", encoding="utf-8") as f:
            f.write(("" if not old or old.endswith("\n") else "\n") + ".claude/worktrees/\n")
    wt = f"{root}{WT_MARK}{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
    git(root, "worktree", "add", "--detach", wt, "HEAD")
    writes = [os.path.join(wt, r) for r in rel_w]
    ok, sec = call("edit", a.prompt, writes + [os.path.join(wt, r) for r in rel_r], writes, wt, a.timeout)
    git(wt, "add", "-A")
    made = [r for r in rel_w if os.path.exists(os.path.join(wt, r))]
    if made:
        git(wt, "add", "-f", "--", *made)   # listed files count even when .gitignore covers them
    names = git(wt, "diff", "--cached", "--name-only", "--no-renames", "-z").stdout.decode().split("\0")
    extra = [n for n in names if n and n not in rel_w]
    for n in extra:   # undo anything outside the listed files
        git(wt, "rm", "-q", "-f", "--cached", "--ignore-unmatch", "--", n)
        if git(wt, "cat-file", "-e", f"HEAD:{n}", check=False).returncode == 0:
            git(wt, "checkout", "HEAD", "--", n)
        elif os.path.lexists(os.path.join(wt, n)):
            os.remove(os.path.join(wt, n))
    if extra:
        print(f"\n[agy_worker] 주의: 맡기지 않은 파일을 건드려 되돌림 — {', '.join(extra)}")
    stat = git(wt, "diff", "--cached", "--stat").stdout.decode().strip()
    log({"kind": "edit", "ok": ok and bool(stat), "sec": sec, "files": len(writes), "repo": os.path.basename(root)})
    if not stat:
        git(root, "worktree", "remove", "--force", wt)
        print("\n[agy_worker] 바뀐 파일 없음 → 작업 사본 정리함. 한 번만 다시 시키고, 또 안 되면 worker로 넘긴다.")
        sys.exit(3)
    me = os.path.abspath(__file__)
    print(f"\n[agy_worker] 바뀐 내용 (보고문이 아니라 이것으로 판단)\n{stat}\n"
          f"검사: git -C '{wt}' diff --cached\n반영: python3 {me} apply '{wt}'\n버리기: python3 {me} drop '{wt}'")
    sys.exit(0 if ok else 1)


def finish(a):
    wt = os.path.realpath(a.worktree)
    if WT_MARK not in wt or not os.path.isfile(os.path.join(wt, ".git")):
        refuse("이 도구가 만든 작업 사본이 아님")
    root = wt.split(WT_MARK)[0]
    if a.kind == "apply":
        git(wt, "add", "-A")
        patch = git(wt, "diff", "--cached", "--binary", "--no-color", "--no-ext-diff", "--no-textconv",
                    "--src-prefix=a/", "--dst-prefix=b/", "HEAD").stdout
        if patch:
            git(root, "apply", "--whitespace=nowarn", "-", data=patch)   # all or nothing
    git(root, "worktree", "remove", "--force", wt)
    print("반영함(커밋은 아직 안 함), 작업 사본 정리함" if a.kind == "apply" else "작업 사본 버림")


def stats():
    since, rows = time.time() - 7 * 86400, []
    if os.path.exists(LOG):
        for line in open(LOG, encoding="utf-8"):
            try:
                r = json.loads(line)
                if r["t"] >= since:
                    rows.append(r)
            except (ValueError, KeyError, TypeError):
                continue
    for k in ("read", "review", "edit"):
        mine = [r for r in rows if r["kind"] == k]
        print(f"{k}: {len(mine)}번, 성공 {sum(r['ok'] for r in mine)}번")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="kind", required=True)
    for k in ("read", "review", "edit"):
        s = sub.add_parser(k)
        s.add_argument("-p", "--prompt", required=True)
        s.add_argument("files", nargs="+")
        s.add_argument("--timeout", type=int, default=480 if k == "edit" else 240)
        if k == "read":
            s.add_argument("--light", action="store_true", help="Hydrogen, for simple sorting only")
        if k == "edit":
            s.add_argument("--ref", action="append", default=[], help="read-only reference file (repeatable)")
    for k in ("apply", "drop"):
        sub.add_parser(k).add_argument("worktree")
    sub.add_parser("stats")
    a = ap.parse_args()
    if a.kind == "stats":
        return stats()
    if a.kind in ("apply", "drop"):
        return finish(a)
    if a.prompt == "-":
        a.prompt = sys.stdin.read()
    if a.kind == "edit":
        return run_edit(a)
    files = [checked_path(f) for f in a.files]
    ok, sec = call(a.kind, a.prompt, files, [], os.path.dirname(files[0]), a.timeout,
                   LIGHT if getattr(a, "light", False) else None)
    log({"kind": a.kind, "ok": ok, "sec": sec, "files": len(files)})
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
