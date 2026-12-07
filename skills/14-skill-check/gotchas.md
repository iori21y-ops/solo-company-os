# 함정 (Gotchas)

이 작업을 하다 발견한 "클로드가 틀리는 지점"만 적는다.
당연한 건 쓰지 않는다. 실수가 나올 때마다 한 줄씩 추가한다.

- `npx skills find`는 대화형이라 그냥 돌리면 멈춘다 → `scripts/find.sh`(입력 막고 40초 제한). macOS엔 `timeout`이 없다.
- SkillSpector `--no-llm`은 글자만 보고 판단한다 — supabase 공식 스킬도 "키·토큰" 단어만으로 HIGH/DO_NOT_INSTALL(12-08). 등급으로 거절하지 말고 원문 확인.
- 저장소째 검사하면 `.git/hooks/*.sample`·테스트 파일이 "실행 파일"로 잡힌다 → scan.sh는 .git을 밖에 두고 하위 폴더 지정 가능.
- 추천기(claude-automation-recommender)는 Playwright MCP·Memory MCP·create-migration을 자주 권한다 → 여기선 ego-browser·메모리 체계·`new-migration`이 이미 있어 대개 제외.
- 폴더 훅은 그 폴더의 예약 작업 claude 세션에도 걸린다 — 사람 세션용 훅을 자동 작업 폴더에 넣지 말 것(12-08 Ponytail).
- Antigravity(agy) 헤드리스는 파일을 못 읽는다 → 파일 내용을 프롬프트에 붙여 넣고 `--mode plan`으로 돌린다.
- 전역 auto 모드에서는 `claude -p`에 `--allowedTools`만 줘도 제한이 안 된다 → `--tools` + `--permission-mode dontAsk` + `--strict-mcp-config`를 함께 쓴다(12-08 실측). inventory.py가 빠진 호출을 file:line으로 찾아 준다.
- 이 Claude Code 빌드에는 Grep 도구가 없다(검색은 Bash로 감) → Read deny 규칙만으로는 `cat`·`grep`을 못 막는다. Bash 쪽 deny도 같이 건다.
- 사람이 `~/projects`(홈)에서 연 세션에는 그 폴더의 `.claude` 설정이 적용되지 않는다. inventory.py의 세션 수·경고 줄로 확인. 세션 종류 판별: transcript 첫 user 줄의 `entrypoint`가 `sdk-cli`면 `claude -p`(자동), `cli`·`claude-desktop`이면 사람.
- git 훅은 worktree끼리 공유된다 → worktree가 있으면 훅 하나가 여러 작업 폴더에 걸린다(inventory.py `git worktree` 칸).
