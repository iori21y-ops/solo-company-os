# 예약 작업 수정 계획 v1 (Claude 작성, 안티 검토용) 2026-12-10

A. cadam/ops/daily_report.sh (launchd com.cadam.daily-report 매일 08:05, PATH=/usr/local/bin:/usr/bin:/bin)
 - 14행 `mount` → `/sbin/mount` (PATH에 /sbin 없어 'mount: command not found' → 외장 SSD 끊김 오탐)
 - 42·45·51·80·150·166행 `/usr/bin/python3` → `/Users/kim/projects/_shared/bin/python3` (같은 CLT python 3.9.6을 가리키는 심볼릭 링크. 12-06 외장 _data TCC 거부 대책과 통일. 51행 GUARDRAIL은 _data 파일을 읽음)
 - 다른 세션이 07:05에 이 파일 커밋(63e3576), 현재 미커밋 변경 없음.

B. plist 2개 com.cadam.ledger-confirm(매일 14:20), com.cadam.rent-ledger-reload(월 08:50): `exec /usr/bin/python3` → `exec /Users/kim/projects/_shared/bin/python3`
 - ~/Library/LaunchAgents 와 cadam/ops/launchd 사본 둘 다(현재 동일). RunAtLoad=false.
 - 적용: plutil -lint → launchctl bootout gui/501/<label> → bootstrap gui/501 <plist> → launchctl print로 확인. 실행 중이 아닐 때(지금 07:3x) 적용.

C. content-engine/brands/rentailor/shorts_scripts.py (com.cadam.shorts-scripts 10분마다 --recent 24)
 - 현재 MAX_FAILS=18(사용 한도 3시간 버티기용). 사용 한도는 이미 LLMCooldownError로 따로 처리(실패로 안 셈).
 - 변경: 오류가 "no usable plan"(AI가 낸 기획이 모양·숫자 검사 탈락)이면 MAX_PLAN_FAILS=3에서 포기(기존 18회 포기와 같은 처리: shorts_plans에 script_status=failed 기록). 그 밖의 오류는 18 유지. process_recent_naver(316행 근처)·process_recent(953행 근처) 두 곳.
 - 사장님 승인 문구는 "3번 실패하면 24시간 쉬기"였음. 24시간 쉰 뒤 재시도 vs 3회 후 기존 포기 처리 중 무엇이 나은지 의견.
 - 예약 실행 중 파일이라 사본에서 고쳐 py_compile 후 mv로 한 번에 교체.

D. web-engine/cadam-erp/scripts/auto-estimate-tick.sh (com.cadam.auto-estimate 60초마다, 직접 실행되는 셸이라 ERP 재시작 불필요)
 - 21행 로그 조건: 응답에 "created":0 이 있고 "ok":false 가 없으면 기록 생략(report_exists·failed_before 반복 기록 17MB 원인). ok:false(생성 실패·query_failed)는 계속 기록.
 - 35행 /usr/bin/python3 → _shared/bin/python3.
 - 주기 60초는 유지(요약 스크립트가 60초 단위로 돌도록 설계됨, 12-04 결정).

E. com.cadam.shorts-picks StartInterval 60 → 300 (디스코드 S코드 선택 확인. 하루 1,440회 → 288회). 선택 후 제작 시작이 최대 5분 늦어짐. 코드 주석 "every minute" 수정.

F. 시각 분산(사장님 승인됨) — 작업 사이 의존(앞 작업 결과를 뒤 작업이 읽는지) 확인 후 의존 없는 것만 몇 분 옮김. 후보:
 01:30 naver-perf-extra · icloud-backup
 Mon 06:00 api-hub.blog-stats · api-hub.rental-industry · sitemap-scan · recall-collect · secondbrain.question-backlog
 07:00 guardrail-board · topic-candidates · health-check / 07:03 tracker-monthly / 07:05 terms-cellfix-post · deep-weekly(월)·deep-s1-thu(목)·deep-s1-sat(토) / 07:08 vehicle-fix-post / 07:10 growth-collect · shorts-morning
 Mon 08:20 gpu-off-if-woken · growth-weekly · rentailor-perf-weekly · sololab.report
 09:00 chazm-monthly · linear-diagnose / 09:05 doc-audit(월) / 09:07 danawa-sales · log-ingestion-watch / 09:10 monthly-roundup · site-canary · household-monthly / 09:12 stage-eval-dates

G. (Claude 추가) D 적용 시 auto-estimate.log가 새 상담 없을 때 안 바뀜 → infra_map build.py expected_gap(interval 작업은 26시간)으로 '기록 없음' 오경보 가능. cadam/docs/infra/manual.yaml job_quiet_ok에 `com.cadam.auto-estimate: null` 추가.
