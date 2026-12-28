# 안전 규칙 (SAFETY_RULES)

> 무엇을 정하는 파일: 승인이 필요한 일, 절대 하면 안 되는 일, DB 쓰기·삭제·백업·비밀 파일 다루는 법.
> 마지막 갱신: 2026-12-29 (자동 재시도 3회로 통일) · 2026-12-28 (검색 문구·약관 문구 3시간 유예 자동 반영) · 2026-12-25 (쇼츠 6시간 유예 예약 공개 예외 추가) · 2026-12-23 (운영 Supabase 자동 재시작 예외) · 2026-12-22 (유튜브 비공개 업로드는 승인 불필요) · 2026-12-10 (1급 상시 서버 한정 자동 재시작·카나리 되돌리기 카드 추가) · 2026-12-07 (승인 탭 사이트 묶음 배포 추가) · 2026-11-19 (무인 사이트 배포 2개 예외 명시) · 2026-11-13 (폴더 이동 반영: 백업·보류 스위치 경로) · **이 파일이 원본 — 다른 문서는 여기를 가리킨다.** 지도: [RULES_MAP.md](RULES_MAP.md)
> cadam 상세(Supabase 단계별 확인·RLS·도구별 허용 표·오류별 대응)는 `~/projects/cadam/docs/security.md`. 내용이 다르면 이 파일이 우선.

## 1. 승인 범위 (사장님 결정 3·8·10·11, 2026-11-11)
원칙: **되돌릴 수 없는 것만 승인**받는다. 나머지는 하고 나서 보고한다.

| 승인 필요 (먼저 묻고 "예"를 받은 뒤 실행) | 승인 불필요 — 하고 나서 보고 |
|---|---|
| DB 쓰기 (INSERT·UPDATE·DELETE, 표 만들기·바꾸기) | git 커밋 (작업 전 `checkpoint:` 커밋 포함) |
| git push · 배포 (cadam-web push = 즉시 사이트 반영) | 문서 수정 (CLAUDE.md·docs·규칙 파일) |
| 서비스 재시작 (`launchctl kickstart -k`, 서버 재시작) | 새 예약 작업(launchd) 등록, 예약 작업의 파일 경로 수정 |
| 파일 삭제 (보관함 비우기 포함) | 다시 만들 수 있는 캐시 삭제 (`.next`, `__pycache__`, 병합된 worktree) |
| 운영 중인 예약 작업 끄기 (`launchctl unload`) | 코드 수정·읽기·조회·백업 만들기 |
| 운영 중인 예약 작업의 **실행 시각 변경** | 글쓰기 보류 스위치 **켜기**(`~/projects/_data/rentailor/work/pipeline/WRITING_PAUSE` 만들기 = 발행 멈춤) |
| 글쓰기 보류 스위치 **끄기**(재개 — WP·네이버 발행이 다시 시작됨) | **유튜브 비공개 업로드**(롱폼·쇼츠 완성본, 사장님 결정 2026-12-22) — 아래 조건 |
| 실행 중인 서비스의 설정 변경 (위 "경로 수정"은 제외 — 전역 규칙 "확인 없이 설정 변경 금지") | |

- **"마무리해줘"(세션 종료 요청) = 문서·규칙 리포(_meta·_shared 등) push 승인**으로 본다. 코드·사이트 리포(cadam-doc — 2026-11-13부터 코드 포함, cadam-web·cadam-erp·content-engine·football-blog 등) push는 따로 승인 (결정 10). cadam-doc은 문서 리포가 아니라 코드 리포로 본다.

- **예외 — 사람 없이 하는 사이트 배포 2개 (사장님 결정 2026-11-19, 점검 보고서 #10)**: 차량 자료(`car_publish`, 매일 12:30과 수정 10분 뒤)와 월 렌트료(`rent_publish`)는 사이트 저장소에 스스로 push한다(=배포). 가드가 있다: 가격 ±20%·행 수 30% 감소 등에 걸리면 배포하지 않고 보류 알림을 보낸다. 배포·보류·실패마다 디스코드 알림이 한 줄씩 간다. 멈추는 법: 차량 자료는 `~/projects/_data/rentailor/collected/price_crawler/car_publish/PUSH_ENABLED` 파일을 지운다. 렌트료는 끄는 파일이 없어 `--no-push`로 돌게 바꾸거나 예약 작업(`com.cadam.chazm-monthly`)을 끈다(끄기는 승인). 이 두 작업 말고 사람이 하는 push·배포는 계속 승인 대상이다.
- **승인 탭으로 하는 사이트 배포 1개 — 사이트 묶음 배포 (사장님 결정 2026-12-07, 안전망 트랙 D; 2026-12-10 리다이렉트·되돌리기 카드 확대)**: 데이터·문구만 바뀐 사이트 수정(`src/data` JSON·`src/constants/blog-redirects.json`·`public` 이미지·.ts/.tsx 문구 허용 목록 + 차 사진 교체 항목(그 차의 사진 이름·폴더 이름만, 사장님 결정 2026-12-23), 렌트료·차량 자동 파일과 코드·화면 변경은 제외)을 `cadam/check/monitoring/site_bundle.py`가 21:20에 따로 작업 사본에서 빌드·차량 정답 검사·실화면 카나리로 검사하고, 22:00 #시스템알림 '사이트 묶음 배포 승인' 카드에 **사장님이 ✅를 누른 경우에만** 예약 작업(`com.cadam.site-bundle-poll`)이 검사한 커밋 그대로 push한다(=배포). 배포 뒤 카나리 이상이 새로 잡히면 #시스템알림에 1클릭 되돌리기 승인 카드(`git revert` 배포)를 띄우고, 이 또한 **사장님이 ✅를 누른 경우에만** 되돌리기 커밋을 빌드 확인 후 push한다(무인 자동 롤백·Vercel Instant Rollback 금지). 멈추는 법: 예약 작업 2개(`com.cadam.site-bundle-prepare`·`-poll`)를 끈다(끄기는 승인) — 카드에 ✅를 누르지 않으면 아무것도 배포되지 않는다.
- **예외 — 1급 상시 서버 한정 자동 재시작 (사장님 결정 2026-12-10, 사이트·인프라 자동화 결정 1)**: `cadam/ops/tier1.yaml`에 등록된 돈줄 1급 상시 서버 5종(`com.cadam.erp` :3001, `com.cadam.erp-tunnel` :4040 고정 도메인, `com.cadam.car-db-postgrest` :54331, `com.cadam.car-db-proxy` :54330, `com.cadam.naver` :3100)이 5분 간격 점검(`com.cadam.tier1-watch`)에서 **2회 연속 무응답**일 때만 설정 변경 없이 `launchctl kickstart -k`로 자동 재시작한다(첫 3일 `2026-12-10~12` 알림 확인 뒤 `2026-12-13 09:00`부터 자동 재시작 가동). 서비스당 **시간당 1회·하루 최대 3회 상한**이며, 상한 초과 시 자동 재시작을 멈추고 즉시 알림을 보낸다. 재시작할 때마다 기록을 남기고 알린다(심야 23~08시 내부 재시작 성공 건은 08:05 일일 리포트에 묶음). 멈추는 법: `~/projects/_data/rentailor/work/monitoring/TIER1_RESTART_PAUSE` 파일을 만들면 알림만 보내고 재시작은 하지 않는다. 이 5종 밖의 서비스 재시작은 계속 승인 대상이다.
- **예외 — 운영 Supabase 자동 재시작 (사장님 결정 2026-12-23)**: 같은 5분 점검에서 운영 DB가 **20분 넘게** 막히고 **수파베이스 관리 API도 DB·REST를 비정상이라고 할 때만** 재시작을 요청한다(`cadam/check/monitoring/supabase_restart.py`). **24시간에 1번**까지이고 매번 디스코드로 알린다. 그래도 안 살아나면 사람을 부르는 알림을 보낸다. 멈추는 법은 위와 같은 `TIER1_RESTART_PAUSE` 파일. 사람·AI가 직접 하는 DB 재시작은 계속 승인 대상이다.

- **유튜브 비공개 업로드는 승인 없이 (사장님 결정 2026-12-22)**: 완성본이 마지막 검사(최종 관문·감독관)를 통과했으면 `private`로 올리고 주소를 보고한다. 검사에 걸린 영상은 올리지 않고 먼저 묻는다. **공개·일부 공개 전환은 계속 사장님만** 한다. 사장님이 그 회차에 '업로드 금지'라고 하셨으면 그 말씀이 우선이고, 나중에 하신 말씀이 앞의 말씀을 바꾼다. 같은 회차를 여러 세션이 다루면 한 세션만 올린다(`episode.json`의 `youtube_id`를 먼저 확인).
- **예외 — 쇼츠 6시간 유예 예약 공개 (사장님 결정 2026-12-25)**: 모든 자동 검수(조기 심판 B·감독관·음성 대조·옵션 DB 대조)를 통과한 렌테일러 **쇼츠** 완성본에 한해, `shorts_auto_publish` 스위치가 켜져 있을 때 유튜브 API 예약 공개(`privacyStatus: "private"` + `publishAt`: 최소 6시간 이상 뒤의 골든타임 슬롯)로 자동 업로드한다. 유예 시간 안에 폰 결정함에서 `[보류]`를 누르면 즉시 예약(`publishAt`)을 해제해 비공개로 고정한다. 멈추는 법: `python3 -m solo_common.guardrail_switch off shorts_auto_publish`(또는 환경변수 `SHORTS_AUTO_PUBLISH=0`). 롱폼은 2주 안정화 확인 뒤 별도 전환한다.
- **예외 — 검색 문구·약관 문구 3시간 유예 자동 반영 (사장님 결정 2026-12-28)**: ① 매주 월요일 #마케팅 S카드 중 **제목·설명**(사이트 검색 문구·블로그·쇼츠) ② 개정 약관 중 **저장된 값이 전부 같은(문구만 바뀐) 문서**의 사이트 반영. 카드가 올라온 뒤 낮 시간(08~23시) 3시간 안에 사장님 ❌가 없으면 자동 반영한다. 카드를 읽지 못하면 반영하지 않고, 자동 시도는 한 번뿐이며 실패하면 사장님 ✅를 기다린다. 본문 보강 제안과 값이 하나라도 다른 약관은 계속 ✅ 필수. 멈추는 법: `~/projects/cadam/logs/growth_auto_apply.ON`·`terms_auto_apply.ON` 파일을 지운다. (새 데이터 수집 후보는 Linear 등록만 자동 — `data_candidate_auto.ON`, 수집 시작은 세션에서.)
- 승인은 그때 그 일 하나에만 유효하다. 한 번 "예"가 다음 일까지 허락하지 않는다.
- 확신이 없으면 승인 필요 쪽으로 본다 (판단 순서: 안전 > 정확 > 속도).
- 승인 요청 양식: 작업 / 영향 범위 / 지금 상태 / 바뀐 뒤 상태 / 되돌리는 법 → "진행할까요?"

## 2. 절대 금지 (NEVER — 사장님이 시켜도 위험을 설명하고 하지 않는다)
| 구분 | 금지 |
|---|---|
| DB | `DROP TABLE`·`TRUNCATE` (표 통째 삭제·비우기) |
| DB | `WHERE`(조건) 없는 `DELETE`·`UPDATE` |
| DB | 백업 없이 스키마(표 구조) 바꾸기 |
| DB | 운영 Supabase에 `psql` 등으로 직접 접속 — 승인 받은 쓰기만 MCP 또는 Management API로 (결정 9) |
| DB | 브라우저용 anon 클라이언트(공개 키)로 UPDATE·DELETE — 서버 API(service_role) 경유 |
| 비밀 | `.env`·`.env.local`·API 키·토큰·비밀번호를 git에 커밋하거나 화면·로그에 출력 |
| 비밀 | 비밀 파일(`.env`, `~/.cadam-secrets/`, 발행 서버 `config.json`·쿠키) 옮기기·복사 — 제자리에서 읽기만 |
| 파일 | `rm -rf`, `rm -r` (폴더 통째 삭제) |
| git | `--force` push (강제 덮어쓰기), `git reset --hard` (작업 내용 날리기) |
| 시스템 | 시스템 폴더(`/etc`, `/usr`, `/System` 등)·시스템 설정 변경, 맥미니 재부팅·종료 |
| 시스템 | launchd plist 삭제 — 멈출 땐 `unload`(승인 후) |
| 접근 | GPU 서버에 IP 직접 입력 — 항상 `ssh gpu-server` |

안전장치: `~/.claude/hooks/block_dangerous_sql.py`가 DROP·TRUNCATE·WHERE 없는 DELETE/UPDATE를 자동으로 막는다. 막혀도 규칙은 그대로 — 채팅 승인은 따로 받는다.

## 3. DB 쓰기 절차 (운영 DB 쓰기는 승인 후 MCP·Management API로만, WHERE 필수·사전 조회 — 결정 9)
1. 바꿀 대상의 **지금 상태**를 조회해 보여 준다 (UPDATE·DELETE는 같은 WHERE로 SELECT 먼저, 영향 행 수 확인).
2. 무엇을 바꾸는지 **요약**한다 (변경 전/후 대조).
3. **되돌리는 법**을 적는다 (백업 SELECT·파일).
4. **승인** 후 실행 → 다시 SELECT로 결과·행 수 확인.
- 10행 이상이면 영향 범위를 명시하고, 가능하면 5~10행씩 나눠 실행.
- Supabase는 무료 플랜 한도 안에서 — 대량 입력·새 표·이미지 업로드 전 용량 확인 ([WORK_RULES.md](WORK_RULES.md) 비용).

## 4. 오류가 나면
- 즉시 멈추고 오류 메시지 전체를 보고한다.
- 자동 재시도는 **최대 3회**(처음 한 번 + 다시 3번). 같은 명령 다시 하기와 자동 고치기(글·영상·코드) 모두 같다. 그래도 실패하면 멈추고 원인 분석을 보고하며, 사람 없이 도는 작업은 알림을 보낸다. (사장님 결정 2026-12-29, 옛 기준 2회) 더 적게 정한 곳은 그대로 둔다(예: §1의 서버·DB 자동 재시작 횟수).
- 되돌릴 수 있으면 방법을 제시만 한다 — 자동 되돌리기는 하지 않는다(승인 필요).
- merge 충돌은 자동 해결하지 않는다. push 거부 시 `git pull --rebase`는 제안만.

## 5. 정리·삭제 (결정 3 + [FOLDER_RULES.md](FOLDER_RULES.md) §5)
1. 다시 만들 수 있는 것(`.next`, `__pycache__`, 병합된 worktree)은 바로 지우고 보고. worktree는 `git worktree remove`.
2. 그 밖의 파일·폴더는 지우지 않고 **보관함** `~/projects/_archive/<YYYY-MM-DD>/<원래 경로>`로 옮긴다 → 예약 작업·코드가 그 파일을 안 쓰는지 확인.
3. **7일** 뒤 목록을 사장님께 보여 주고, 승인 받으면 비운다.
4. 실행 중인 예약 작업이 가리키는 파일을 옮기면 같은 작업에서 plist도 고치고 다시 불러온다.
5. 옮기기 전 그 저장소에서 `checkpoint:` 커밋. 다른 세션의 미커밋 변경이 있으면 멈추고 보고.

## 6. 백업 (사장님 결정 4, 2026-11-11)
| 종류 | 위치 |
|---|---|
| 자동 백업 (예약 작업이 만드는 것) | 데이터 창고 `~/projects/_data/<사업>/backups/auto/` (예: DB 덤프 `_data/rentailor/backups/auto/postgres/`) |
| 일회성 백업 (작업 전 손으로 뜨는 것) | `~/projects/_data/<사업>/backups/manual/` |
| 옛 `~/backups/` | 2026-11-23 없앰(2026-07 옛 설정 사본, 지금 규칙·스킬로 대체됨 → `_archive/2026-11-23/home-backups`). 홈에 백업 폴더를 새로 만들지 않는다 |
| 로컬 PostgreSQL DB (`cadam`) | `~/projects/cadam/ops/backup_cadam.sh` → `_data/rentailor/backups/auto/postgres/`: 최근 **14일은 매일**, 그 뒤 **84일(12주)까지 일요일분만**(2026-11-12 사장님 결정, 검증된 덤프가 생겼을 때만 옛것 정리) + iCloud Drive 사본 **주 1회, 최근 8개**(약 2달). 기록 `_data/rentailor/backups/auto/backup.log` |
| content-engine 글쓰기 작업 파일(json·md) | 같은 스크립트가 매일 `content-engine-outbox.tar.gz`로 묶어 `_data/rentailor/backups/auto/<날짜>/`에 |
| 데이터 창고 `~/projects/_data` 전체 (맥 밖 사본) | `_meta/scripts/icloud_backup.sh` (예약 `com.solo.icloud-backup` 매일 01:30) → iCloud Drive `data-warehouse-backup/`: 매일 `data_날짜.tar.zst`(media 제외, SQLite 안전 사본·Postgres 덤프 포함, 최근 7개+일요일분 4개) + 매일 `system_날짜.tar.zst`(맥 복원용: `~/projects` 코드·문서, Claude 설정·메모리, LaunchAgents, 설치 목록 — 비밀 파일·node_modules 제외) + 토요일 `media_날짜.tar`(사진·영상, 최근 4개). 동기화가 아니라 날짜별 묶음이라 맥에서 지워도 백업은 남는다. 결과는 디스코드. 복원 순서: iCloud 폴더의 `RESTORE.md` (2026-11-13). **예외 승인 2건(사장님 2026-11-13)**: ① 비밀 파일은 사장님 암호로 AES-256 잠근 `secrets_날짜.tar.zst.enc`로만 보관(암호=키체인 `icloud-backup-secrets`) ② 운영 Supabase DB(사이트 public 표 전부)를 매일 **읽기 전용(GET)** 으로 내보냄 — `scripts/supabase_rest_export.py`, 사이트 서비스 키로 REST API 조회 → `_data/rentailor/backups/auto/supabase/날짜/표.jsonl.gz` 14일. (pg_dump는 임시 DB 계정이 상담 등 잠긴 표를 못 읽어 포기, auth·storage 제외) |
| `_meta`·`content-engine`·`web-engine`·`_shared` 코드·문서 | 사업 폴더가 아니므로 따로 backups 폴더를 두지 않는다 — **GitHub 리모트가 백업** (커밋·push로 보관) |

- 파일 이름: `{원본파일명}_{YYYYMMDD}_{HHMMSS}.bak`
- 설정 파일(plist·`brand.yaml`·`config.json` 등)은 고치기 전에 백업 → 고친 뒤 `diff`로 확인. JSON이면 `python3 -m json.tool`로 문법 확인.

## 7. 비밀 파일
- 실제 위치: **`~/.cadam-secrets/`** (git 금지, 옮기기·복사 금지) + 각 프로젝트의 `.env`·`config/.env`.
- 값은 화면·로그·git·위키·메모리에 남기지 않는다. 필요한 코드는 그 경로에서 직접 읽는다.
- 고객 개인정보(이름·연락처·차량번호)는 위키·학습 노트·로그에 저장하지 않는다.
