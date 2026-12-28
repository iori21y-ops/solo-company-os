# 스킬 라이브러리 백로그 (9분류 점검표)

원칙: 폴더(빈 그릇)는 먼저 만든다. 내용은 그 작업을 실제로 하며 채운다.
type 기준: 정답이 하나로 정해지나? YES→script / NO→rule

| # | 스킬 | type | 상태 | 비고 |
|---|------|------|------|------|
| 1 | broker-api | rule | 🪦은퇴 | 2026-11-13 결재 에이전트 체계 폐지로 은퇴(커밋 `ef3ca5b`). 필요하면 `git show 9f4bf0b:skills/1-broker-api/SKILL.md`로 복원 |
| 2 | verify-distribute | script ⭐ | 🪦은퇴 | 같은 날 은퇴(카드 배분 검증 — 체계 폐지). 복원 `git show 9f4bf0b:skills/2-verify-distribute/SKILL.md` |
| 3 | supabase-query | script | ✅완료 | 가드 7/7 PASS, 실제 쓰기 0 |
| 4 | handoff-writer | rule | ✅완료 | — |
| 5 | new-migration | script | ✅완료 | 2026-11-15 개정 — 아래 연결 상태표 |
| 6 | code-before-acting | rule | ✅완료 | 2026-12-28 개정 — "커밋 금지" 문구 삭제(SAFETY_RULES §1과 충돌), 시작해도 되는 기준 4가지 |
| 7 | launchd-restart | script | ✅완료 | 2026-11-15 개정 — 아래 연결 상태표 |
| 8 | databot-alert-debug | script ⭐ | 🪦은퇴 | 같은 날 은퇴(데이터봇 알림 — 체계 폐지). 복원 `git show 9f4bf0b:skills/8-databot-alert-debug/SKILL.md` |
| 9 | bak-cleanup | script | ✅완료 | 2026-11-15 개정 — 아래 연결 상태표 |
| 10 | field-note | rule | ✅완료 | 2026-11-15 신설 — 사장님 현장 메모 → raw/ 원문 보관 → 위키 '현장 설명' 칸, 확정 사실은 확인 후. 스크립트는 `~/second-brain/scripts/field_note.py`(save·suggest·pending) 바로가기 |
| 11 | knowledge-check | script | ✅완료 | 2026-11-15 신설 — field-note의 반대 방향: 위키 장기렌트 문장을 사장님께 10개씩 검증(ㅇ·x·고침·?), 맞음→확정 사실 자동, 고침→현장 설명. 스크립트 `~/second-brain/scripts/knowledge_check.py`, 상태 `_data/shared/work/knowledge-check/` |
| 12 | grill-me | rule | ✅완료 | 2026-11-22 도입 — Matt Pocock `grilling`+`grill-me`(MIT, `abeeaf9`)를 한 파일로 합치고 한국어·질문 7개 한도·결정표 저장 규칙 추가. 원문 `upstream/`. 사장님이 "그릴미"·`/grill-me`라고 할 때만 |
| 13 | video-director | rule | ✅완료 | 2026-11-29 신설 — 대화로 영상 만들기 |
| 14 | skill-check | rule | ✅완료 | 2026-12-08 신설 — 폴더별 스킬·훅·MCP 추천(읽기 전용). 도우미 `scripts/inventory.py`·`find.sh`·`scan.sh`(SkillSpector). 첫 실행 cadam, 보고서 `_data/shared/work/skill-check/` |
| 15 | break-check | script | ✅완료 | 2026-12-29 신설 — 검사가 틀린 입력을 실제로 잡는지 버리는 사본에서 일부러 망가뜨려 확인. 2026-12-29 사이트 35/37·ERP 10/10(첫 실행에서 찾은 상담 버튼 검사 빈틈 2건은 고침) |

⭐ = Anthropic 문서가 효과 최대로 꼽은 2개(검증·런북). 둘 다 script형.

## Claude Code 연결 상태 (2026-11-15 점검)
연결 = `~/.claude/skills/<이름>` → `~/projects/_meta/skills/<번호-이름>` 바로가기(심볼릭 링크). 모든 세션에서 자동으로 쓰인다. 끊으려면 그 바로가기 하나만 지운다(원본은 그대로).

| 스킬 | 연결 | 이유 |
|---|---|---|
| supabase-query | ✅ 연결 | 읽기 전용 가드 + Management API(규칙 허용 경로). `.env` 경로 문구 갱신 |
| handoff-writer | ✅ 연결 | "인수인계 작성해줘" 명시 지시 때만 작동 |
| code-before-acting | ✅ 연결 | 추측 금지 4단계. 옛 예시(broker) 문구 갱신 |
| bak-cleanup | ✅ 연결 | 2026-11-15 개정: `rm` → `_archive/<날짜>/` 이동 + `MOVED.txt`, `~/projects` 안만, 비밀 가능 백업·데이터 창고 백업·git 추적·launchd 참조 보존. 테스트 16/16 PASS |
| launchd-restart | ✅ 연결 | 2026-11-15 개정: 정확한 라벨만, 상시 서비스(`--run`)와 예약형(`--run-scheduled-now`, 지금 한 번 실행) 구분, 승인 후에만 실행. 테스트 11/11 PASS(재시작 0회) |
| new-migration | ✅ 연결 | 2026-11-15 개정: `find.sh`(그 표를 마지막으로 다룬 폴더) + `new.sh`(본파일+롤백, 승인·백업 칸). DB 적용 안 함. 테스트 26/26 PASS. 렌테일러 DB는 `cadam/db` 한 곳(2026-11-15 사장님 결정), 같은 이름 표가 여러 사업 DB에 있으면 묻기 |
| knowledge-check | ✅ 연결 | 2026-11-15 신설. "지식 검증 (이어서)" 트리거 |
| field-note | ✅ 연결 | 2026-11-15 신설. "현장메모:" 트리거, 밤 인제스트는 second-brain CLAUDE.md §4.1.7로 같은 절차 |
| grill-me | ✅ 연결 | 2026-11-22 도입. 명시 호출 때만 작동("그릴미: 주제") |
| video-director | ✅ 연결 | 2026-11-29 신설(셀토스 첫 작품). 영상 제작 요청 때 질문→장면표→시작 그림→영상→완성. 교훈 원본 gpu-agent `docs/directing-lessons.md`, 영상 요청 시 전역 훅이 교훈 읽기 안내 |
| skill-check | ✅ 연결 | 2026-12-08 신설. "스킬 점검"·`/skill-check` 명시 호출 때만. 추천만 하고 설치·적용은 사장님 선택 뒤 |
| break-check | ✅ 연결 | 2026-12-29 신설. "망가뜨려 보기"·`/break-check`. 목록은 비공개 `cadam/check/break_check/`, 네트워크·사본 밖 쓰기 차단 |
| broker-api · verify-distribute · databot-alert-debug | 🪦 은퇴 | 2026-11-13 결재 에이전트 체계 폐지로 은퇴(커밋 `ef3ca5b`). 디스크에 없음, git 이력(`9f4bf0b`)에만 남음 |
