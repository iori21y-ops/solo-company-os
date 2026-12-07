# 함정 (Gotchas)

이 작업을 하다 발견한 "클로드가 틀리는 지점"만 적는다.
당연한 건 쓰지 않는다. 실수가 나올 때마다 한 줄씩 추가한다.

- `npx skills find`는 대화형이라 그냥 돌리면 멈춘다 → `scripts/find.sh`(입력 막고 40초 제한). macOS엔 `timeout`이 없다.
- SkillSpector `--no-llm`은 글자만 보고 판단한다 — supabase 공식 스킬도 "키·토큰" 단어만으로 HIGH/DO_NOT_INSTALL(12-08). 등급으로 거절하지 말고 원문 확인.
- 저장소째 검사하면 `.git/hooks/*.sample`·테스트 파일이 "실행 파일"로 잡힌다 → scan.sh는 .git을 밖에 두고 하위 폴더 지정 가능.
- 추천기(claude-automation-recommender)는 Playwright MCP·Memory MCP·create-migration을 자주 권한다 → 여기선 ego-browser·메모리 체계·`new-migration`이 이미 있어 대개 제외.
- 폴더 훅은 그 폴더의 예약 작업 claude 세션에도 걸린다 — 사람 세션용 훅을 자동 작업 폴더에 넣지 말 것(12-08 Ponytail).
