# 규칙 지도 (RULES_MAP)

> 무엇을 정하는 파일: 어떤 규칙이 어느 파일에 있고(원본), 누가 그 규칙을 가리키는지(참조). 규칙 파일 목록·상태도 여기 하나에 둔다(옛 `index.md`는 2026-11-13 여기로 합침).
> 마지막 갱신: 2026-12-29 (`WORK_RULES.md` §7.1 Claude Code가 안티그래비티를 일꾼으로 부르는 규칙 반영) · 이전 2026-12-08 (`WORK_RULES.md` §7.2 Antigravity 난이도별 모델 자동 위임 반영) · 이전 2026-12-07 (Antigravity 전환·AGENTS.md 바로가기 구조 반영) · **이 파일이 원본 — 다른 문서는 여기를 가리킨다.**
> 근거: 사장님 결정 2026-11-11 (`~/projects/_meta/handoff/20261111_rules_consolidation.md`, REN-152), 2026-11-13 규칙 재정비 결정.

## 판단 순서
1. **안전 > 정확 > 속도.** 데이터 손실 방지가 먼저, 확실하지 않으면 실행하지 말고 질문.
2. 프로젝트 규칙이 공통 규칙보다 **구체적이면 프로젝트 규칙**을 따른다.
3. 단, **안전 규칙([SAFETY_RULES.md](SAFETY_RULES.md))은 항상 우선** — 어떤 프로젝트 규칙도 안전 규칙을 풀어 주지 못한다.
4. 사장님 결정이 옛 규칙 문구와 다르면 결정이 우선.

## 규칙을 어디에 적나 (2026-11-13 구조)
| 층 | 파일 | 무엇을 적나 |
|---|---|---|
| 전역 | `~/.claude/CLAUDE.md` (Claude Code) · `~/.gemini/config/plugins/` (Antigravity) | 안전 핵심(승인·절대 금지)·소통·저장 위치 몇 줄 + 이 지도 링크 |
| 본사 시작 | `~/projects/CLAUDE.md` · `~/projects/AGENTS.md` (`~/projects` 아래 모든 세션에 자동으로 읽힘, git 밖) | 찾아가는 길만 + 저장소 지도(`GIT_DEPLOY_RULES.md` §2)를 불러옴. 규칙 문구는 적지 않는다 (2026-11-15 홈 레포 방식) |
| 공통 원본 | `~/projects/_meta/governance/*.md` (아래 표) | 모든 프로젝트 공통 규칙의 원문 |
| 프로젝트 | 각 프로젝트 `CLAUDE.md` (`AGENTS.md`는 `CLAUDE.md` 바로가기, 80줄 이내 목표) | 그 프로젝트에만 있는 규칙·위험·폴더 지도. 공통 안전 문구(DROP·TRUNCATE 등)는 다시 적지 않는다. 날짜별 변경 이력은 그 프로젝트 `docs/CHANGELOG.md` |

## 공통 규칙 (원본 = `~/projects/_meta/governance/`)
| 규칙 종류 | 원본 파일 | 한 줄 요약 | 가리키는 곳 |
|---|---|---|---|
| 소통·작업 방식 | [WORK_RULES.md](WORK_RULES.md) §1 | 되돌릴 수 있으면 한 줄 설명 후 바로 실행, 아니면 먼저 질문 | `~/.claude/CLAUDE.md`, `cadam/docs/security.md` |
| 추측 금지 | WORK_RULES §2 | 코드 먼저 읽고 실행, 모르면 확인 명령과 함께 보고 | `~/.claude/CLAUDE.md` |
| 완료 보고 | WORK_RULES §3 | "완료"는 도구 결과로 근거 | `~/.claude/CLAUDE.md`, `security.md` |
| 동시 세션 | WORK_RULES §4 | 한 리포 한 세션, 시작 전 `git status`, 남의 변경 보고 | `~/.claude/CLAUDE.md`, 메모리 `feedback_check_parallel_sessions.md` |
| 세션 관리 | WORK_RULES §5 | `/advisor`, 용량 과다 시 메모리 저장·인계 | `~/.claude/CLAUDE.md` |
| 작업 기록 (Linear) | WORK_RULES §6 | REN 이슈 댓글·완료, 남은 일은 새 이슈, 커밋에 `Refs/Fixes REN-N` | `~/.claude/CLAUDE.md`, 메모리 `project_linear.md` |
| 비용 | WORK_RULES §7 | Supabase 무료 한도, Vercel Hobby 주의, HyperFrames, API 예산 | 메모리 `feedback_supabase_free_plan.md`, `content-engine/video/CLAUDE.md` |
| AI 지시문 양식 | WORK_RULES §9 | 무엇·왜·끝나는 기준·금지·확인 못 한 것, 길이는 늘리지 않기 | — |
| 실행 환경 | WORK_RULES §8 | launchd·공용·엔진 = 시스템 Python 3.9(plist는 `/bin/sh`로 감싸기), 수동 쇼츠 = `.venv`, GPU = `ssh gpu-server` | `cadam/core/CLAUDE.md`, `content-engine/CLAUDE.md`, `content-engine/video/CLAUDE.md` |
| 승인 범위 | [SAFETY_RULES.md](SAFETY_RULES.md) §1 | 되돌릴 수 없는 것만 승인(DB 쓰기·push·재시작·삭제·예약 작업 끄기) | `~/.claude/CLAUDE.md`, `security.md` |
| 절대 금지 | SAFETY §2 | DROP·TRUNCATE·조건 없는 DELETE/UPDATE·비밀 커밋·`rm -rf`·강제 push 등 | `~/.claude/CLAUDE.md`, `security.md` |
| DB 쓰기 절차 | SAFETY §3 | 지금 상태 → 요약 → 되돌리는 법 → 승인, 10행+ 나눠서 | `security.md` |
| 오류 시 | SAFETY §4 | 멈추고 전문 보고, 재시도 3회까지, 자동 되돌리기 없음 | `security.md` |
| 정리·삭제 | SAFETY §5 + [FOLDER_RULES.md](FOLDER_RULES.md) §5 | 캐시는 바로 삭제, 나머지는 보관함 7일 후 승인 받고 비움 | `~/.claude/CLAUDE.md`, `security.md` |
| 백업 | SAFETY §6 | 자동·일회성 백업은 데이터 창고 `_data/<사업>/backups/{auto,manual}`, `~/backups`는 읽기 전용 | `FOLDER_RULES.md` §4, `cadam/CLAUDE.md` |
| 비밀 파일 | SAFETY §7 | `~/.cadam-secrets/`·`.env`는 제자리에서 읽기만, 값 출력 금지 | `~/.claude/CLAUDE.md`, `security.md`, `content-engine/video/CLAUDE.md` |
| 커밋·리포 | [GIT_DEPLOY_RULES.md](GIT_DEPLOY_RULES.md) §1~4 | 영어 메시지, 고치기 전 `checkpoint:`, 내 파일만 커밋, push는 승인 | `~/.claude/CLAUDE.md`, `cadam/CLAUDE.md`, `web-engine/cadam-web/CLAUDE.md` |
| 배포 | GIT_DEPLOY_RULES §5 | 승인 → 로컬 빌드 → Claude가 push(cadam-web = 즉시 배포) → `npx vercel ls` | `cadam/CLAUDE.md`, `web-engine/cadam-web/CLAUDE.md`, `cadam/docs/deploy.md` |
| 수집·웹 도구 | [COLLECT_RULES.md](COLLECT_RULES.md) | ego-browser 기본, 예절 수집, 약관 금지 사이트는 승인 예외 표만 | `~/.claude/CLAUDE.md`, `cadam/collect/COLLECTOR_CONVENTION.md`, `football-blog/CLAUDE.md` |
| 데이터 창고 기준 | [DATA_RULES.md](DATA_RULES.md) v1.0 | 쓰이는 것만 남긴다, 데이터 명세·카테고리·늘리고 줄이는 기준 | `FOLDER_RULES.md` §4, `COLLECTOR_CONVENTION.md` §1 |
| 저장 위치·폴더 | [FOLDER_RULES.md](FOLDER_RULES.md) | 산출물은 `~/projects/<프로젝트>/`, 데이터는 `_data`, 사업별 같은 모양, 다른 프로젝트 import 금지 | `~/.claude/CLAUDE.md`, `cadam/CLAUDE.md` |
| 임시 연결·사본 | [COMPAT_LIST.md](COMPAT_LIST.md) | 옛 주소 연결·코드 사본·남은 위반과 없애는 기한 | `FOLDER_RULES.md` §6 |
| 디스코드 채널·봇 | [DISCORD_CHANNELS.md](DISCORD_CHANNELS.md) | 채널은 이름으로 찾는다(이름 바꾸지 말 것), 봇은 "알림" 하나 | `_shared/solo_common/discord_client.py` |
| 문서·노션·세션 종료 | [DOCS_RULES.md](DOCS_RULES.md) §1~4 | 운영 사실은 cadam/docs, 상태는 대시보드, 종료 4단계 | `cadam/CLAUDE.md` |
| 위키 | DOCS_RULES §5 (요약) — 원본은 볼트 `CLAUDE.md` | index 먼저, raw 읽기 전용, index·log 갱신 | `~/.claude/CLAUDE.md` |
| 구조 변경 후 문서 정리 | DOCS_RULES §6 | `retired:` 추가 → `doc_audit.py` → 0건까지 | [doc_registry.yaml](doc_registry.yaml) |

## 프로젝트별 규칙 (그 프로젝트에 남는 원본)
| 규칙 | 원본 위치 |
|---|---|
| 렌테일러 사업 공통(리포·폴더 지도·주의) | `~/projects/cadam/CLAUDE.md` |
| 렌테일러 공용 설정·모듈(`core/`) | `~/projects/cadam/core/CLAUDE.md` |
| 렌테일러 사이트: 월 렌탈료 표기·계산식 폐기, 차량 상세 서버 조회, 상담 창, 이미지·성능 기준 | `~/projects/web-engine/cadam-web/CLAUDE.md` |
| ERP·모니터 | `~/projects/web-engine/cadam-erp/CLAUDE.md` |
| 웹 묶음(사이트·ERP·작업 사본) | `~/projects/web-engine/CLAUDE.md` |
| cadam 보안 상세 (Supabase 단계별 확인, RLS, 도구별 허용 표, 오류별 대응) | `~/projects/cadam/docs/security.md` |
| 배포 상세 (Vercel 설정·환경변수·도메인·브랜치) | `~/projects/cadam/docs/deploy.md` |
| 수집기 상세 (저장·등록·실패·알림·인벤토리) | `~/projects/cadam/collect/COLLECTOR_CONVENTION.md` |
| 콘텐츠 엔진(글·영상) 구조·실행 | `~/projects/content-engine/CLAUDE.md` (상세 `README.md`) |
| 글쓰기 규칙 (공통·발행처·블로그 층) | `~/projects/content-engine/rules/README.md` |
| 쇼츠 제작 규칙 (수동 쇼츠 작업 공간) | `~/projects/content-engine/video/CLAUDE.md` |
| 해외파 콘텐츠·사진·데이터 규칙 | `~/projects/football-blog/CLAUDE.md` |
| 위키 스키마 (인제스트·린트·볼트 업데이트) | `~/second-brain/CLAUDE.md` (iCloud 볼트) |

## 규칙 파일 목록 (옛 index.md)
| 파일 | 무엇 | 버전·시행 | 상태 |
|---|---|---|---|
| RULES_MAP.md | 규칙 지도·판단 순서·파일 목록 (이 파일) | 2026-12-08 | active |
| WORK_RULES.md | 일하는 방식·소통·세션·Linear·비용·모델 분담·실행 환경 | 2026-12-08 | active |
| SAFETY_RULES.md | 승인 범위·절대 금지·DB 쓰기·삭제·백업·비밀 | 2026-11-13 | active |
| GIT_DEPLOY_RULES.md | 커밋·리포·push·배포 | 2026-11-13 | active |
| COLLECT_RULES.md | 웹 수집 도구·예절·약관 예외·수집기 운영 | 2026-11-13 | active |
| DOCS_RULES.md | 문서 원본·노션·세션 종료·위키·구조 변경 후 문서 정리 | 2026-11-13 | active |
| FOLDER_RULES.md | 폴더·저장 위치 | v1.7, 2026-11-13 | active |
| DATA_RULES.md | 데이터 창고 기준 | v1.0, 2026-11-13 (사장님 확정) | active |
| DISCORD_CHANNELS.md | 디스코드 채널 지도·봇 | 2026-12-07 | active |
| COMPAT_LIST.md | 임시 연결·사본·남은 위반 목록 | 2026-11-13 | active |
| doc_registry.yaml | 문서 점검 설정 (실행 `python3 ~/projects/_meta/scripts/doc_audit.py`) | 2026-12-07 | active |

> ⚠️ 폐기 — 기록용: 에이전트 결재·보고 규정 `REG-001`·합의메모·에이전트 학습 볼트(`_meta/agents`)는 결재 에이전트 체계 폐지(2026-11-13)로 `_meta/_trash/20261113_agent-system/`에 보관했다가 같은 날 사장님 결정으로 비움(삭제됨). 지금 규칙이 아니다.

## 규칙을 바꿀 때
1. **원본 파일만** 고친다 (위 표의 원본 파일). 다른 문서에는 내용을 옮겨 적지 말고 원본을 가리킨다.
2. 원본 파일 맨 위 "마지막 갱신" 날짜와 위 "규칙 파일 목록"의 날짜를 바꾼다.
3. `python3 ~/projects/_meta/scripts/doc_audit.py` 실행 → `~/projects/_meta/logs/doc_audit.md`에 걸린 곳을 고친다 ([DOCS_RULES.md](DOCS_RULES.md) §6).

## 후속 확인 (Linear) — 수집 예외 미확인 6건
사장님 결정 2(2026-11-11): 아래는 Linear 후속 이슈로 확인한다. 확인 전까지 [COLLECT_RULES.md](COLLECT_RULES.md) 예외 표에 넣지 않는다. (해외파 TM·FBref·Capology의 **이용 등급**은 DATA_RULES v1.0에서 C로 확정 — 약관 확인은 여전히 아래 이슈로.)
1. **Transfermarkt 감독 이력**(`tm_managers`) 수집 승인일이 기록에 없음.
2. **Capology** 연봉 수집(사용자 결정 2026-11-10, robots `use=reference` 준수) — 약관상 자동 수집 금지인지 기록이 없음.
3. **리그 공식 사이트**: `football-blog/docs/operations.md`(옛 CLAUDE.md 내용)에 "보류(premierleague.com 약관이 DB 생성 금지)"와 "추가 수집 `official.py`(2026-11-09 사용자 지시)"가 함께 있음.
4. ~~엔카 웹 시세~~ — 2026-11-13 확인·결정: 위험 알고 유지, 예외 표에 올림(REN-154).
5. **인스타그램** 공식 계정 사진 수집(2026-11-06 사용자 결정, 수집 전용 계정) — 약관 상태 기록 없음.
6. ~~무공해차 통합누리집 충전요금~~ — 2026-11-13 확인: 약관·금지 조항 없음, 노출 허용(REN-154).

## 알려진 불일치 (원본이 맞고, 다른 문서를 고칠 차례)
- `cadam/collect/COLLECTOR_CONVENTION.md` 2.2는 창고 백업을 `warehouse_backup.sh`(로컬 4개 + iCloud 8개)로 적었으나, 그 예약 작업 plist가 `~/Library/LaunchAgents`에 없다(2026-11-11 확인). 실제 DB 백업은 `cadam/ops/backup_cadam.sh`. 원본: [SAFETY_RULES.md](SAFETY_RULES.md) §6.
