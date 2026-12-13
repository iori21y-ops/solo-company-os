[plan_v1.md](file:///Users/kim/projects/_meta/handoff/scratch/anti-cron-review-20261210/plan_v1.md)의 **F(시각 분산)** 읽기 전용 검토 결과입니다. (수정·실행·`launchctl` 변경 없음)

---

## 1. 핵심 결론

후보 30개 중 **실제 타임아웃·실행 중첩 근거가 확인되어 옮길 가치가 있는 것은 2곳(총 4개 plist)**입니다.

1. **`09:07 com.cadam.log-ingestion-watch` → `09:17`** (최우선)  
   - **실제 충돌 로그**: `2026-11-25 09:07`에 같은 시각의 `com.cadam.danawa-sales`와 동시에 Supabase를 호출해 **양쪽 모두 `The read operation timed out`** 발생 ([danawa_sales_cron.log](file:///Users/kim/projects/cadam/logs/danawa_sales_cron.log#L24), [log_ingestion_watch.log](file:///Users/kim/projects/cadam/logs/log_ingestion_watch.log#L97)).
2. **`07:05 com.blogengine.deep-weekly`(월) · `deep-s1-thu`(목) · `deep-s1-sat`(토) → `07:16`** (권고)  
   - **실제 실행 중첩 로그**: 앞 작업 `07:03 com.blogengine.tracker-monthly`가 월초 작성일에 `07:05:04~07:05:18`까지 실행되어([tracker_monthly.log](file:///Users/kim/projects/content-engine/logs/tracker_monthly.log)) 월 `07:05 deep-weekly` 시작과 정면 중첩. 두 작업 모두 **Claude CLI + 로컬 창고 DB + Discord `#콘텐츠기획`**을 동시에 사용.
3. **조건부 예방 1건 (실제 충돌 로그 없음)**: `Day 5 09:10 com.cadam.monthly-roundup` → `09:28`  
   - `09:07 danawa-sales`가 `car_sales_monthly`를 채운 뒤 읽는 선행 의존([monthly_roundup.py](file:///Users/kim/projects/content-engine/brands/rentailor/monthly_roundup.py#L5)) + 둘 다 **ego lite + Supabase** 사용. 다나와 실제 수집일(페이지당 10~14초, [scrape_danawa.py](file:///Users/kim/projects/cadam/collect/api-hub/domestic/car-sales/scrape_danawa.py#L64))에 3분 간격이 부족할 수 있음. (단, 현재까지 충돌 로그는 0건)
4. **나머지 25개 후보**: 실제 충돌·429·타임아웃 로그가 없거나(외부 일시 장애·단독 실행 오류 제외), 앞뒤 의존이 걸려 있어 **옮기지 않는 것**을 권고합니다.

---

## 2. 특별 확인: `07:00 guardrail-board` · `08:05 daily-report` 집계 의존성

### ① `07:00 com.cadam.guardrail-board` ([guardrail_board.py](file:///Users/kim/projects/cadam/check/monitoring/guardrail_board.py)) → **옮기지 말 것**
- **앞 작업 결과 집계함**:
  - `06:50 com.cadam.guardrail-report`가 쓴 당일 `_data/.../guardrail-test/go_live_report.md`를 읽음([guardrail_board.py](file:///Users/kim/projects/cadam/check/monitoring/guardrail_board.py#L232-L246)) → **06:50 이전 이동 불가**.
  - `02:30 com.cadam.shorts-night` 결과(`shorts_night/<date>.json`) 집계([guardrail_board.py](file:///Users/kim/projects/cadam/check/monitoring/guardrail_board.py#L184-L212)).
  - `guardrail-decisions`(15분 주기) 스냅샷(`snapshots/decision_sweep.json`) 및 `NAVER_DIR`·`SOLO_DIR` 초안 JSON 집계([guardrail_board.py](file:///Users/kim/projects/cadam/check/monitoring/guardrail_board.py#L43-L46), [L111-L119](file:///Users/kim/projects/cadam/check/monitoring/guardrail_board.py#L111-L119)).
  - 집계 창이 `어제 07:00 ~ 실행 시각`([guardrail_board.py](file:///Users/kim/projects/cadam/check/monitoring/guardrail_board.py#L395-L400)).
- **뒤 작업에 결과 제공**: `board_latest.md`를 기록([guardrail_board.py](file:///Users/kim/projects/cadam/check/monitoring/guardrail_board.py#L473)) → `08:05 daily-report`가 오늘 날짜 mtime 확인([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L59-L64)).
- **같은 07:00 작업(`topic-candidates`, `health-check`)과의 의존**: 없음. 단, `health-check`가 장애 알림을 낼 때만 같은 `#시스템알림` 채널 사용(충돌 로그 0건).

### ② `08:05 com.cadam.daily-report` ([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh)) → **옮기지 말 것**
- **앞 작업 전체를 모으는 핵심 앵커**:
  - `launchctl list`로 `01:30`·`06:00`·`07:00~07:50` 전체 예약 작업의 exit code 점검([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L31)).
  - `watchdog --summary`, `infra_map/build.py --summary`, `tier1_watch.py --summary-24h` 호출([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L42-L49)).
  - `07:00 guardrail-board`의 `board_latest.md` 당일 갱신 여부·어제 `llm_budget` 확인([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L51-L73)).
  - Supabase `diagnosis_result_sends` 조회([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L80-L97)).
  - `cadam/logs/nightly_ok_<key>.txt` 스탬프 7종(26시간 기준) 확인 — **`01:30 icloud-backup`**, **`07:00 health-check`**, `07:30 audit`, **전날 `09:07 log-ingestion-watch`** 포함([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L106-L119)).
  - 실패 잡을 Linear 이슈로 동기화([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L147-L167)) → 뒤 작업 **`09:00 linear-diagnose`**가 이를 진단.

---

## 3. 후보 구간별 자원·의존·실제 로그 근거

### 구간 A: `01:30` (`naver-perf-extra`, `icloud-backup`)
| 라벨 | 읽고 쓰는 대상 / 자원 | 의존성 | 실제 충돌·오류 로그 |
|---|---|---|---|
| `com.cadam.naver-perf-extra` | **ego lite(`Profile 5`)** → `_data/.../naver_perf/extra/<date>.json` 쓰기 ([naver_perf.py](file:///Users/kim/projects/content-engine/brands/rentailor/naver_perf.py#L34-L36), [L364-L401](file:///Users/kim/projects/content-engine/brands/rentailor/naver_perf.py#L364-L401)). Supabase·Discord·LLM 없음. ~55초 소요(`01:30:55`). | `01:10 naver-perf-collect` 뒤, `01:55 naver-mate-citations` 앞 (같은 `Profile 5`·로그 공유). | 충돌·429·타임아웃 **없음** ([naver_perf.log](file:///Users/kim/projects/cadam/logs/naver_perf.log#L218)). |
| `com.solo.icloud-backup` | **Supabase REST 전량 GET**(`01:30:04~01:31:21`) → SQLite snapshot → `_data`·`~/projects`·secrets 압축(`01:31:22~01:33:05`) → iCloud + `nightly_ok_icloud.txt` ([icloud_backup.sh](file:///Users/kim/projects/_meta/scripts/icloud_backup.sh#L168-L174), [L282](file:///Users/kim/projects/_meta/scripts/icloud_backup.sh#L282)). 실패 시 `#시스템알림`. ego·LLM 없음. | `08:05 daily-report`가 `nightly_ok_icloud.txt` 확인. `naver-perf-extra`가 `01:30:55`에 끝나 `01:31:22` tar에 포함됨. | 충돌 **없음** (`tar rc=0, failed=0`, `_data/shared/work/icloud-backup/backup.log`). |
- **판정**: 공유 자원 0개, 실제 충돌 로그 0건 → **둘 다 옮기지 말 것**.

### 구간 B: `Mon 06:00` (5개)
| 라벨 | 읽고 쓰는 대상 / 자원 | 의존성 | 실제 충돌·오류 로그 |
|---|---|---|---|
| `com.cadam.api-hub.blog-stats` (월) | 11개 수집기 순차 실행(**29분 소요**, `06:00:03~06:29:25`). **ego lite 4회**(`ev-charge-prices` 06:00, `ev-range` 06:01, `defect-reports` 06:13~06:28, `crefia` 06:28) + 외부 API + 로컬 창고 PG ([run_blog_stats_weekly.sh](file:///Users/kim/projects/cadam/collect/api-hub/run_blog_stats_weekly.sh#L18-L27)). Supabase·LLM 없음. | `06:35 data-health` 이전 완료 필수. 뒤로 밀면 `06:10 danawa-sales`(ego lite)와도 겹침 위험. | 충돌 **없음** ([blog_stats_weekly.log](file:///Users/kim/projects/cadam/logs/blog_stats_weekly.log#L990-L1427)). |
| `com.cadam.api-hub.rental-industry` (월) | KRCA/SCRA HTTP + 신규 이미지 시만 **Claude CLI(`claude -p`)** + 창고 PG `rental_industry_stats` ([fetch_rental_industry.py](file:///Users/kim/projects/cadam/collect/api-hub/domestic/rental-industry/fetch_rental_industry.py#L8-L9), [L63](file:///Users/kim/projects/cadam/collect/api-hub/domestic/rental-industry/fetch_rental_industry.py#L63), [L71](file:///Users/kim/projects/cadam/collect/api-hub/domestic/rental-industry/fetch_rental_industry.py#L71)). 평소 6초 완료. ego·Supabase 없음. | `06:35 data-health` 이전. | 충돌 **없음** ([rental_industry_cron.log](file:///Users/kim/projects/cadam/collect/api-hub/logs/rental_industry_cron.log)). |
| `com.cadam.sitemap-scan` (매일) | 로컬 파일·`launchctl`·포트 스캔 + 변경 시 `#시스템알림` ([scan-map.js](file:///Users/kim/projects/_meta/sitemap/scan-map.js#L136-L240)). 1초 소요. ego·Supabase·LLM 없음. | 없음. | 충돌 **없음** ([scan.log](file:///Users/kim/projects/_meta/sitemap/scan.log)). |
| `com.rentailor.recall-collect` (매일) | 소비자24 API + **Supabase REST**(`car_model_alias`, `recalls`, `recall_slugs`) + 로컬 PG ([recall_collect.py](file:///Users/kim/projects/cadam/collect/recall/recall_collect.py#L209-L210), [L346-L402](file:///Users/kim/projects/cadam/collect/recall/recall_collect.py#L346-L402)). ~10초 소요. | `06:35 data-health`, `07:00 topic-candidates`([topic_candidates.py](file:///Users/kim/projects/content-engine/brands/rentailor/topic_candidates.py#L325-L328)) 이전 필수. | `2026-12-02(수)·12-03(목) 06:02` Supabase read timeout·522 ([recall_collect_cron.log](file:///Users/kim/projects/cadam/logs/recall_collect_cron.log#L1564-L1589)). 단, **월요일이 아닌 평일 단독 실행 시 발생한 Supabase 외부 일시 장애**(06:00 다른 후보는 Supabase 미사용). |
| `com.user.secondbrain.question-backlog` (매일) | 로컬 Ollama 임베딩 + 창고 PG `wiki_question_backlog` + iCloud 위키 파일 ([question_backlog.py](file:///Users/kim/second-brain/scripts/question_backlog.py#L27), [L131-L135](file:///Users/kim/second-brain/scripts/question_backlog.py#L131-L135), [L555-L556](file:///Users/kim/second-brain/scripts/question_backlog.py#L555-L556)). ego·Supabase·Discord·Claude 없음. | **강한 앞뒤 의존**: `05:50 wiki-embed` 뒤 ~ **`06:15 pipeline-watch` 앞**([pipeline_watch.py](file:///Users/kim/second-brain/scripts/pipeline_watch.py#L14), [L258-L269](file:///Users/kim/second-brain/scripts/pipeline_watch.py#L258-L269)), `07:00 topic-candidates` 앞. | 충돌 **없음** ([question_backlog.log](file:///Users/kim/second-brain/logs/question_backlog.log)). |
- **판정**: 5개 모두 서로 공유하는 외부 자원(ego/Supabase/Claude/Discord)이 겹치지 않으며 실제 상호 충돌 로그 0건 → **전원 옮기지 말 것** (`recall-collect`의 12-02·03 522는 외부 일시 장애로 정각 회피 효과 불확실).

### 구간 C: `07:00 ~ 07:10` (11개)
| 라벨 | 읽고 쓰는 대상 / 자원 | 의존성 | 실제 충돌·오류 로그 |
|---|---|---|---|
| `07:00 guardrail-board` | 로컬 JSONL/md → `#시스템알림` + `board_latest.md`. | `06:50 guardrail-report` 뒤, `08:05 daily-report` 앞. | 충돌 **없음** ([guardrail-board.log](file:///Users/kim/projects/cadam/logs/guardrail-board.log)). |
| `07:00 topic-candidates` | **Supabase** + 창고 PG + **Gemini/Groq/Claude LLM** + `#콘텐츠기획` ([topic_candidates.py](file:///Users/kim/projects/content-engine/brands/rentailor/topic_candidates.py#L44-L46), [L609-L621](file:///Users/kim/projects/content-engine/brands/rentailor/topic_candidates.py#L609-L621)). ~2분 소요(`07:02` 완료). | `06:00 recall-collect`, `06:00 question-backlog` 뒤. `topic-selector`(10분 주기)가 결과 읽음. | 과거 Gemini/Groq 429 ([topic_candidates.log](file:///Users/kim/projects/content-engine/logs/topic_candidates.log#L10-L146), [L1314-L1315](file:///Users/kim/projects/content-engine/logs/topic_candidates.log#L1314-L1315), 최근 11-28; 12월 0건). |
| `07:00 health-check` | 로컬 점검 + **장애 시만 Claude + `#시스템알림` + Linear** + `nightly_ok_health.txt` ([server-health-check.sh](file:///Users/kim/projects/_meta/scripts/server-health-check.sh#L104-L164)). ~4초 소요. | `08:05 daily-report`가 `nightly_ok_health.txt` 읽음. | 충돌·429 **없음** ([health-check.log](file:///Users/kim/projects/_meta/logs/health-check.log)). |
| `07:03 tracker-monthly` | 창고 PG + **트래커 작성기(Claude/LLM, 최대 30분)** + `#콘텐츠기획` ([tracker_monthly.py](file:///Users/kim/projects/content-engine/brands/rentailor/tracker_monthly.py#L132-L166)). | 월초 데이터 수집 후 실행, `07:50 channel-check` 앞. | **실제 중첩**: 12-04 `07:05:18`, 12-07(월) `07:05:04` 종료 → **`07:05 deep-weekly`와 동시 실행**([tracker_monthly.log](file:///Users/kim/projects/content-engine/logs/tracker_monthly.log)). 오류·429는 0건. |
| `07:05 terms-cellfix-post` | 로컬 SQLite(`terms_cellfix.db`) + 창고 PG `terms_key_conditions` + `#시스템알림` ([terms_cellfix.py](file:///Users/kim/projects/cadam/collect/terms_crawler/terms_cellfix.py#L368-L436)). ego·Supabase·LLM 없음. | `04:41 terms-accuracy` 뒤. | 충돌 **없음** ([terms-cellfix.log](file:///Users/kim/projects/cadam/logs/terms-cellfix.log)). |
| `07:05 deep-weekly`(월) / `deep-s1-thu`(목) / `deep-s1-sat`(토) | **Claude CLI(`deep-series`/`s1` 서브프로세스, 최대 25분)** + 창고 PG + WP REST + `#콘텐츠기획` ([deep_weekly.py](file:///Users/kim/projects/content-engine/brands/rentailor/deep_weekly.py#L52-L53), [L102-L114](file:///Users/kim/projects/content-engine/brands/rentailor/deep_weekly.py#L102-L114), [L681-L696](file:///Users/kim/projects/content-engine/brands/rentailor/deep_weekly.py#L681-L696)). ~3분+ 소요(12-10 `07:08` 완료). 요일 분산으로 3개끼리는 안 겹침. | `tracker-monthly` 뒤, `07:35` 아침 종합뉴스 초안([brand.yaml](file:///Users/kim/projects/content-engine/brands/rentailor/brand.yaml#L51))·`07:50 channel-check` 앞. | **월 `07:05`에 `tracker-monthly`와 Claude+`#콘텐츠기획` 실제 중첩**. 오류·429는 0건([deep_weekly.log](file:///Users/kim/projects/content-engine/logs/deep_weekly.log)). |
| `07:08 vehicle-fix-post` | 로컬 SQLite(`proposals`) + `#시스템알림` ([vehicle_fix_cards.py](file:///Users/kim/projects/cadam/collect/price_crawler/vehicle_fix_cards.py#L300-L324)). ego·Supabase·LLM 없음. | 일 `00:23 vehicle-accuracy` 뒤. | 충돌 **없음** ([vehicle-fix-cards.log](file:///Users/kim/projects/cadam/logs/vehicle-fix-cards.log)). |
| `07:10 growth-collect` | Google API(GSC/YT/GA) + **ego lite(`naver_sa`)** + `growth.db` + 실패 시 `#마케팅` ([collect.py](file:///Users/kim/projects/cadam/check/growth/collect.py#L344-L357)). | 월 `08:20 growth-weekly` 앞. | `nsa failed`(화면 미열림/로그인, [growth_collect.log](file:///Users/kim/projects/cadam/logs/growth_collect.log#L26-L232)). 단, **07:10에 다른 ego lite 예약 작업이 없어** 시각 충돌 원인 아님. |
| `07:10 shorts-morning` | **Supabase `shorts_plans`** + `#콘텐츠기획` ([shorts_scripts.py](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L990-L1012)). ~8초 소요. ego·LLM 없음. | `21:00 shorts-auto-pick` 앞. `growth-collect`와 공유 자원 0개. | 충돌 **없음** ([shorts_morning.log](file:///Users/kim/projects/cadam/logs/shorts_morning.log)). |

### 구간 D: `Mon 08:20` (4개)
| 라벨 | 읽고 쓰는 대상 / 자원 | 의존성 | 실제 충돌·오류 로그 |
|---|---|---|---|
| `com.cadam.gpu-off-if-woken` | `/tmp/gpu-woke-by-job` → 로컬 `gpu-agent /m/off` ([gpu_off_if_woken.sh](file:///Users/kim/projects/content-engine/video/night/gpu_off_if_woken.sh#L8-L20)). | **강한 시간 의존**: `07:30~08:15` 끄기 금지 시간 직후([com.cadam.gpu-off-if-woken.yaml](file:///Users/kim/projects/cadam/docs/infra/jobs/com.cadam.gpu-off-if-woken.yaml#L4), `07:40 shorts-research-weekly` 뒤). | 충돌 **없음** ([gpu-off.log](file:///Users/kim/projects/content-engine/video/logs/gpu-off.log)). |
| `com.cadam.growth-weekly` | `growth.db` + **Claude(`ask_claude`)** + Discord `#마케팅` ([weekly.py](file:///Users/kim/projects/cadam/check/growth/weekly.py#L548-L554), [L889-L892](file:///Users/kim/projects/cadam/check/growth/weekly.py#L889-L892)). | `07:10 growth-collect` 뒤. | 충돌 **없음** ([growth_weekly.log](file:///Users/kim/projects/cadam/logs/growth_weekly.log)). |
| `com.cadam.rentailor-perf-weekly` | 로컬 JSON(`naver_perf`, `guardrail-test`) + `lead_attribution.md` → Discord `#콘텐츠기획` ([perf_report.py](file:///Users/kim/projects/content-engine/brands/rentailor/perf_report.py#L4-L12), [L274-L275](file:///Users/kim/projects/content-engine/brands/rentailor/perf_report.py#L274-L275)). LLM·ego·Supabase 없음. | `01:10 naver-perf-collect` 뒤. (12-09 신설, 첫 월요일 실행 전) | 로그 없음(미실행). |
| `com.sololab.report` | 로컬 JSON(`stats`, `duration`, `posts`) → Discord `#솔로연구소` ([stats.py](file:///Users/kim/projects/content-engine/brands/sololab/stats.py#L140-L241)). LLM·ego·Supabase 없음. | 전날 `23:50 sololab.stats` 뒤. | 로그 없음. |
- **판정**: 4개 작업의 LLM·ego·Supabase·Discord 채널이 모두 다름(`#마케팅`·`#콘텐츠기획`·`#솔로연구소`·없음), [discord_client.py](file:///Users/kim/projects/_shared/solo_common/discord_client.py#L46-L47)에 429 재시도 내장, 실제 충돌 로그 0건 → **전원 옮기지 말 것**.

### 구간 E: `09:00 ~ 09:12` (9개)
| 라벨 | 읽고 쓰는 대상 / 자원 | 의존성 | 실제 충돌·오류 로그 |
|---|---|---|---|
| `09:00 chazm-monthly` | **ego lite** + `cadam-web` push/스테이징 + 알림. 단, 09:00 기동 후 **`sleep $(( RANDOM % 3600 ))` (0~59분 랜덤 지터)** ([run_chazm_monthly.sh](file:///Users/kim/projects/cadam/collect/price_crawler/run_chazm_monthly.sh#L14-L15), [L279-L303](file:///Users/kim/projects/cadam/collect/price_crawler/run_chazm_monthly.sh#L279-L303)). | 12:20~12:50 `noon_guard` 회피 내장([L39-L46](file:///Users/kim/projects/cadam/collect/price_crawler/run_chazm_monthly.sh#L39-L46)). | 지터 설계상 09:00 이동 무의미. |
| `09:00 linear-diagnose` | Linear API + **Claude CLI(최대 5건×15분)** + `#시스템알림` ([linear_diagnose.py](file:///Users/kim/projects/cadam/check/monitoring/linear_diagnose.py#L2), [L155-L200](file:///Users/kim/projects/cadam/check/monitoring/linear_diagnose.py#L155-L200)). 09~21시 2시간 간격. | `08:05 daily-report`가 등록한 Linear 이슈 진단. | 충돌 **없음** ([linear_diagnose.log](file:///Users/kim/projects/cadam/logs/linear_diagnose.log)). |
| `09:05 doc-audit` (월) | 로컬 문서/코드 스캔 + Linear sync ([doc_audit.py](file:///Users/kim/projects/_meta/scripts/doc_audit.py#L35), [L307-L356](file:///Users/kim/projects/_meta/scripts/doc_audit.py#L307-L356)). ego·Supabase·Discord·LLM 없음. | 09:05 단독 실행. | 시각 충돌 **없음** ([doc_audit.log](file:///Users/kim/projects/_meta/logs/doc_audit.log)). |
| `09:07 danawa-sales` (06:10·09:07) | **Supabase REST(`car_sales_monthly`)** + **ego lite(`danawa`)** + 창고 PG `danawa_sales_monthly` ([collect_danawa.py](file:///Users/kim/projects/cadam/collect/api-hub/domestic/car-sales/collect_danawa.py#L62-L115), [scrape_danawa.py](file:///Users/kim/projects/cadam/collect/api-hub/domestic/car-sales/scrape_danawa.py#L39-L65)). | **`09:10 Day 5 monthly-roundup` 앞**이어야 함([monthly_roundup.py](file:///Users/kim/projects/content-engine/brands/rentailor/monthly_roundup.py#L5)). | **실제 타임아웃**: `2026-11-25 09:07` Supabase read timeout ([danawa_sales_cron.log](file:///Users/kim/projects/cadam/logs/danawa_sales_cron.log#L24), [collect_danawa.py](file:///Users/kim/projects/cadam/collect/api-hub/domestic/car-sales/collect_danawa.py#L67)). (12-02·04는 06:10 회차) |
| `09:07 log-ingestion-watch` | **Supabase Management API**(`analytics/endpoints/logs`, `database/query`) + `nightly_ok_supabaselog.txt` + guardrail shadow + 경고 시 `#시스템알림` ([log_ingestion_watch.py](file:///Users/kim/projects/cadam/check/monitoring/log_ingestion_watch.py#L66-L118), [L244-L247](file:///Users/kim/projects/cadam/check/monitoring/log_ingestion_watch.py#L244-L247)). | `08:05 daily-report`가 26시간 기준 스탬프 확인([daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L106)). | **실제 타임아웃**: `2026-11-25 09:07` `사진 사용량 확인 실패 — The read operation timed out` ([log_ingestion_watch.log](file:///Users/kim/projects/cadam/logs/log_ingestion_watch.log#L97)) — **`danawa-sales`와 동일 분·동일 타임아웃**. |
| `09:10 monthly-roundup` (매월 5일) | 창고 PG + **Supabase(`car_sales_monthly`)** + Naver API + **ego lite(`blog_images_hmg`)** + **Claude(`blog_refresh.write`)** + `#콘텐츠기획` ([monthly_roundup.py](file:///Users/kim/projects/content-engine/brands/rentailor/monthly_roundup.py#L147-L257), [blog_refresh.py](file:///Users/kim/projects/content-engine/brands/rentailor/blog_refresh.py#L84-L99)). | **`09:07 danawa-sales` 뒤**여야 함. 3분 간격은 다나와 실제 수집 시 ego lite·DB 쓰기/읽기 경합 위험. | 충돌 로그 **없음** ([monthly_roundup.log](file:///Users/kim/projects/content-engine/logs/monthly_roundup.log)). |
| `09:10 site-canary` (09:10·21:10) | **Playwright 헤드리스**(ego lite 아님) + `rentailor.co.kr` + 실패 시 `#시스템알림` ([site_canary.py](file:///Users/kim/projects/cadam/check/monitoring/site_canary.py#L219-L232)). | 없음. | 충돌 **없음** ([site-canary.log](file:///Users/kim/projects/cadam/logs/site-canary.log)). |
| `09:10 household-monthly` (매월 1일) | 로컬 `household/process/build.py` + `#시스템알림` 1줄 ([monthly_reminder.sh](file:///Users/kim/projects/household/ops/monthly_reminder.sh#L5-L6)). | 없음. | 충돌 **없음** (`~/Library/Logs/household-view.log`). |
| `09:12 stage-eval-dates` | 로컬 YAML 읽기 + 해당일만 `#콘텐츠기획` 1줄 ([stage_eval.py](file:///Users/kim/projects/cadam/check/stage_eval/stage_eval.py#L696-L708)). <1초, 단독 실행. | 없음. | 충돌 **없음** ([stage_eval.log](file:///Users/kim/projects/cadam/logs/stage_eval.log)). |

---

## 4. 시각 이동 제안 표 (전체 LaunchAgents 비겹침 검증 완료)

### ① 옮길 가치가 있는 작업 (실제 근거 기반)

| 우선순위 | 라벨 | 현재 시각 | 제안 시각 | 분리되는 자원 | 순서·전체 LaunchAgents 비겹침 검증 | 근거 (파일:줄) |
|---|---|---|---|---|---|---|
| **1 (권고)** | `com.cadam.log-ingestion-watch` | 매일 `09:07` | **매일 `09:17`** | **Supabase** (`09:07 danawa-sales`와 10분 분리) | 앞: `09:15 weekly-hygiene`(월), 뒤: `09:20 data-registry`(로컬) → **`09:16~09:19` 완전 공백**. `08:05 daily-report`까지 22시간 48분(<26시간 기준 충족). | [log_ingestion_watch.log](file:///Users/kim/projects/cadam/logs/log_ingestion_watch.log#L97), [danawa_sales_cron.log](file:///Users/kim/projects/cadam/logs/danawa_sales_cron.log#L24), [daily_report.sh](file:///Users/kim/projects/cadam/ops/daily_report.sh#L106) |
| **2 (권고)** | `com.blogengine.deep-weekly` (월)<br>`com.blogengine.deep-s1-thu` (목)<br>`com.blogengine.deep-s1-sat` (토) | 월·목·토 `07:05` | **월·목·토 `07:16`** | **Claude CLI · `#콘텐츠기획` · 창고 DB** (`07:03 tracker-monthly`, `07:05 terms-cellfix-post`, `07:10 shorts-morning`과 분리) | 앞: `07:10 growth-collect`·`shorts-morning`, 뒤: `07:30 audit`·`07:35` 종합뉴스 `draft_from` → **`07:11~07:29` 완전 공백**. `tracker-monthly` → `deep-*` 순서 유지. | [tracker_monthly.log](file:///Users/kim/projects/content-engine/logs/tracker_monthly.log), [deep_weekly.py](file:///Users/kim/projects/content-engine/brands/rentailor/deep_weekly.py#L52-L53), [brand.yaml](file:///Users/kim/projects/content-engine/brands/rentailor/brand.yaml#L51) |
| **3 (조건부 예방)** | `com.cadam.monthly-roundup` | 매월 5일 `09:10` | **매월 5일 `09:28`** | **ego lite · Supabase** (`09:07 danawa-sales` 완료 후 21분 여유 확보, `09:10 site-canary`와 분리) | 앞: `09:25 keyword-scan`·`data-scorecard-weekly`(월, 둘 다 ego·Claude·Supabase 미사용), 뒤: `09:35 stage-eval`(월) → **`09:26~09:34` 완전 공백**. `danawa-sales` → `monthly-roundup` 순서 유지. **(단, 현재까지 실제 충돌 로그는 0건 — 예방 목적)** | [monthly_roundup.py](file:///Users/kim/projects/content-engine/brands/rentailor/monthly_roundup.py#L5), [scrape_danawa.py](file:///Users/kim/projects/cadam/collect/api-hub/domestic/car-sales/scrape_danawa.py#L64), [run_daily.sh](file:///Users/kim/projects/keyword-scan/ops/run_daily.sh#L22-L69) |

### ② 옮기지 말 것 (유지)

| 구간 | 라벨 | 유지 사유 |
|---|---|---|
| `01:30` | `naver-perf-extra`, `icloud-backup` | 공유 자원 없음(ego lite vs Supabase/로컬 tar), 실제 충돌 로그 0건 (`naver-perf-extra` `01:30:55` 종료 후 `01:31:22` tar 시작). |
| `Mon 06:00` | `api-hub.blog-stats`, `api-hub.rental-industry`, `sitemap-scan`, `recall-collect`, `secondbrain.question-backlog` | `question-backlog`은 `05:50 wiki-embed`~`06:15 pipeline-watch` 사이 강한 의존; `blog-stats`는 29분 소요로 `06:35 data-health`·`06:10 danawa-sales` 사이 고정; 5개 간 공유 자원 충돌 로그 0건(`recall-collect` 12-02·03 522는 평일 외부 일시 장애). |
| `07:00~07:10` | `guardrail-board`, `topic-candidates`, `health-check`, `tracker-monthly`, `terms-cellfix-post`, `vehicle-fix-post`, `growth-collect`, `shorts-morning` | `guardrail-board`는 `06:50 guardrail-report`~`08:05 daily-report` 의존; `deep-*`만 `07:16`으로 빼면 `07:03 tracker-monthly`와 `07:05 terms-cellfix-post`·`07:10 shorts-morning` 충돌 해소; `growth-collect` `nsa failed`는 07:10 단독 ego 사용 중 발생한 외부 로그인/화면 이슈. |
| `08:05` | `daily-report` | 앞 작업 전체 집계 앵커이자 `09:00 linear-diagnose` 입력 생성자. |
| `Mon 08:20` | `gpu-off-if-woken`, `growth-weekly`, `rentailor-perf-weekly`, `sololab.report` | `gpu-off-if-woken`은 `07:30~08:15` 금지 시간 직후 의존; 4개 모두 LLM·ego·Supabase·Discord 채널이 겹치지 않고 충돌 로그 0건. |
| `09:00~09:12` | `chazm-monthly`, `linear-diagnose`, `doc-audit`, `danawa-sales`, `site-canary`, `household-monthly`, `stage-eval-dates` | `chazm-monthly`는 내부 0~59분 랜덤 지터; `danawa-sales`는 `monthly-roundup` 선행 작업이라 유지하고 `log-ingestion-watch`만 분리; 나머지는 실제 충돌 로그 0건·단독/이종 자원. |
