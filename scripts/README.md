# scripts/

운영 자동화 스크립트 모음.

## server-health-check.sh

서버 상태 자동 점검 스크립트. 매일 07:00 launchd(`com.rentailor.health-check`)가 실행.

**점검 항목 (12개):** 디스크·메모리·claude-broker·OpenClaw·n8n Docker·Ollama·Tailscale·포트(5678/9722)·LaunchAgent·broker 에러로그·rentailor.co.kr·Docker 디스크·대용량 로그

**동작:**
- 문제 감지 → Claude sonnet이 분석 보고서 생성 → 관리팀장 봇으로 디스코드 전송
- 각 항목에 복구 명령어 포함 (`→ 복구: ...`)
- 자동 복구 가능 명령어는 `~/projects/_meta/logs/health-check-fixes.sh`에 별도 저장
- 디스코드에서 `복구 승인` 입력 시 fixes.sh 자동 실행
- Claude/봇 실패 시 디스코드 웹훅으로 fallback

**관련 파일:**
- `~/Library/LaunchAgents/com.rentailor.health-check.plist` — launchd 등록
- `~/projects/_meta/logs/health-check.log` — 실행 이력
- `~/projects/_meta/logs/health-check-fixes.sh` — 복구 명령어 목록

---

핸드오프 시스템 자동화 스크립트.

## new-handoff.sh

신규 핸드오프 영역을 생성합니다.

```bash
./scripts/new-handoff.sh <category> <name> [description]
```

| 인자 | 설명 | 예시 |
|------|------|------|
| category | 영역 분류 | `projects` / `meta` / `scratch` |
| name | 영역 이름 (영문·하이픈) | `rentailor` / `agents` |
| description | 영역 설명 (선택, 따옴표) | `"랜테일러 프로젝트"` |

**생성되는 파일:**
- `handoff/{category}/{name}/{DATE}-init.md` — 초기 핸드오프 내용
- `handoff/{category}/{name}/handoff-latest.md` — init 복사본 (공개)
- (category=projects인 경우만) `DECISIONS.md`, `current-state.md` — 로컬 전용

**실행 예시:**
```bash
# 일회성 작업
./scripts/new-handoff.sh scratch test-area "스크립트 테스트"

# 새 프로젝트
./scripts/new-handoff.sh projects myproject "새 사업 프로젝트"

# 메타 작업
./scripts/new-handoff.sh meta ops "운영 에이전트 정비"
```

실행 후 `refresh-readme.sh`가 자동 호출되어 루트 README가 갱신됩니다.

---

## refresh-readme.sh

루트 `README.md`의 "🚀 활성 핸드오프 영역" 섹션을 자동 갱신합니다.

```bash
./scripts/refresh-readme.sh
```

`handoff/` 디렉토리를 스캔해 `handoff-latest.md`가 있는 모든 영역을 표로 생성합니다.
`AUTO-GENERATED:START/END active_areas` 마커 사이 내용을 덮어씁니다.
마커가 없으면 README 맨 끝에 섹션을 추가합니다.

## save-handoff.sh

세션 마무리 시 핸드오프를 영역에 박제하고 push.

사용법:
  ./scripts/save-handoff.sh <태그|경로> [세션명]

태그 매핑:
  - 랜테일러 → projects/rentailor
  - 에이전트 → meta/agents
  - 일회성 → scratch/general

또는 풀 경로: projects/rentailor, meta/agents, scratch/general

본문 전달 (두 가지 방식):

방식 1 - 환경변수:
  HANDOFF_CONTENT="내용" ./scripts/save-handoff.sh 에이전트 "세션명"

방식 2 - 파이프:
  echo "내용" | ./scripts/save-handoff.sh 랜테일러 "세션명"

자동 처리:
  - 날짜 파일 생성: handoff/{area}/YYYY-MM-DD-{session}.md
  - handoff-latest.md 갱신 (날짜 파일 복사)
  - 금지 패턴 자가 점검 (IP, Supabase, 키 등)
  - README 자동 갱신 (refresh-readme.sh 호출)
  - git add/commit/push
  - raw URL 검증 (200 확인)

Claude 자연어 패턴:
  "세션 마무리 에이전트"
  "세션 마무리 meta/agents"

Claude가 자동:
  1. 영역 인지 (페치한 area 프론트매터 또는 메모리)
  2. 오늘 세션 내용 요약
  3. save-handoff.sh 호출 명령 생성
  4. 클코에 던지면 끝

## Claude 장기 토큰 (`claude_token_env.sh`, launchd `com.solo.claude-token`) — 2026-11-14
- 예약 작업의 `claude -p`가 브라우저 로그인 만료로 멈추지 않게, `claude setup-token`으로 만든 토큰을 모든 launchd 작업에 넘긴다(`launchctl setenv CLAUDE_CODE_OAUTH_TOKEN`). 맥이 켜질 때와 토큰 파일이 바뀔 때 자동 실행.
- 토큰 파일: `~/.cadam-secrets/claude_oauth_token` (권한 600, git·백업 대상 아님, 출력 금지). 기록: `_meta/logs/claude_token.log` (글자 수만).
- 갱신(만료 시): 터미널에서 `claude setup-token` → 출력된 토큰 복사 → 아래 한 줄 → 끝(자동으로 다시 읽음).
  `(umask 077; pbpaste | tr -d '[:space:]' > ~/.cadam-secrets/claude_oauth_token); echo -n "" | pbcopy; wc -c ~/.cadam-secrets/claude_oauth_token`
- 이미 켜져 있던 상주 서비스는 재시작해야 토큰을 받는다(주기 실행 작업은 다음 실행부터 자동).
- 별도: `~/.cadam-secrets/claude-token.env`(10-26)는 linear_approval·linear_diagnose·audit-agent·server-health-check가 직접 읽는 옛 토큰 파일 — 이 장치와 별개.

## agy_worker.py

Claude Code에서 Antigravity(`agy`)를 일꾼으로 부르는 스크립트. 지정한 파일만 열어 주고 터미널 명령·비밀 파일·`_data` 접근은 자동으로 막는다.

- `python3 scripts/agy_worker.py read -p "할 일" 파일...` — 파일 읽기·요약 (Neon, 읽기 전용. 단순 분류만 `--light`로 Hydrogen)
- `python3 scripts/agy_worker.py review -p "할 일" 파일...` — 검토·2차 의견 (Neon, 읽기 전용)
- `python3 scripts/agy_worker.py edit -p "할 일" 파일... [--ref 참고파일]` — 임시 git 작업 사본(worktree)에서 지정 파일만 수정·생성 (Neon)
- `python3 scripts/agy_worker.py apply <작업사본>` — 검토한 변경을 원래 저장소에 반영(커밋 안 함) 후 작업 사본 정리
- `python3 scripts/agy_worker.py drop <작업사본>` — 변경을 버리고 작업 사본 정리
- `python3 scripts/agy_worker.py stats` — 최근 7일 호출·성공 횟수 확인
- `-p -`로 할 일을 표준입력으로 넘길 수 있다. 규칙 원본: `governance/WORK_RULES.md §7.1.1`
