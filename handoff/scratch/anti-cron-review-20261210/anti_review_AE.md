검토 결과입니다(읽기 전용 확인, F 제외). **A·C의 staged 사본이 07:37~07:41 사이 다른 세션의 수정분을 덮어쓰는 충돌**이 발견되어 그대로 `mv`하면 기능이 되돌아갑니다.

---

### 항목별 판정

| 항목 | 판정 | 핵심 사유 |
|---|---|---|
| **A. `daily_report.sh`** | **수정 후** | `staged` 사본(07:29)이 07:41 추가된 야간 감시 항목을 지움 |
| **B. ledger plist 2개** | **수정 후** | `rent_ledger_reload.py` 내부에 `/usr/bin/python3` 하드코딩 잔존 |
| **C. `shorts_scripts.py`** | **수정 후** | `staged` 사본(07:29)이 07:37 추가된 디스코드 무음(`silent`) 옵션을 지움 + 포기 정책 확인 필요 |
| **D. `auto-estimate-tick.sh`** | **그대로** | 응답 JSON·타 스크립트 의존 안전(단 **G와 반드시 동시 적용**) |
| **E. `shorts-picks` 5분 변경** | **수정 후** | 시간 의존 로직은 안전하나 사본 plist·인프라 작업 설명 동기화 필요 |
| **G. `manual.yaml` `job_quiet_ok`** | **그대로** | D 적용 시 26시간 공백 오경보 방지에 정확히 부합 |

---

### 상세 근거

- **A — 수정 후**
  - `/sbin/mount` 존재 확인, `_shared/bin/python3`는 기존과 같은 CLT Python 3.9.6 심볼릭 링크이며 하위 스크립트([build.py:60](file:///Users/kim/projects/cadam/ops/infra_map/build.py#L60), [run.py:52](file:///Users/kim/projects/content-engine/run.py#L52))도 `sys.executable`로 전파되어 변경 방향 자체는 안전.
  - **충돌**: [daily_report.sh:111](file:///Users/kim/projects/cadam/ops/daily_report.sh#L111)에 07:41 추가된 `"supabaselog|Supabase 로그 사용량"`이 `staged/daily_report.sh`에서 빠져 있음 → 최신 원본에 다시 적용 필요.

- **B — 수정 후**
  - `_shared/bin/python3` 교체 자체는 패키지(`psycopg2`) 영향 없음.
  - **누락**: [rent_ledger_reload.py:26](file:///Users/kim/projects/cadam/check/golden/rent_ledger_reload.py#L26)에 `PY = "/usr/bin/python3"`가 고정되어 84행(`rent_baseline_load.py`, `_data` 기록)·91행(`ledger_confirm.py`, `_data` 접근) 실행 시 여전히 `/usr/bin/python3`를 씀 → `sys.executable`(또는 `_shared/bin/python3`)로 함께 수정 필요.
  - (참고: 같은 그룹 [ledger_confirm_rules.sh:9,12](file:///Users/kim/projects/cadam/check/golden/ledger_confirm_rules.sh#L9-L12)도 `/usr/bin/python3` 사용 중.)

- **C — 수정 후**
  - **충돌**: [shorts_scripts.py:719](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L719), [751-752](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L751-L752)에 07:37 추가된 `silent=...`(일반 접수 무음 알림)이 `staged/shorts_scripts.py`에서 사라짐 → 최신 원본에서 다시 패치 필요.
  - **24시간 쉬기 vs 3회 후 포기 추천 → `3회 후 포기(기존 처리)` 추천 (승인 문구와 다르므로 확인 후 반영)**
    - [shorts_scripts.py:254-262](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L254-L262)(`naver_posts`)와 [shorts_scripts.py:924-925](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L924-L925)(`process_recent`) 모두 최근 **24시간(`--recent 24`)** 글만 조회. 24시간 쉬면 다음 실행 때 이미 24시간 창 밖으로 빠져 사실상 영구 누락되며 DB에 `failed`도 안 남아 ERP `/clips`([ClipsClient.tsx:41](file:///Users/kim/projects/web-engine/cadam-erp/src/app/(shell)/clips/ClipsClient.tsx#L41))에 실패 표시가 안 뜸.
    - 3회 후 포기는 `shorts_plans`에 `script_status='failed'`를 남겨 재시도를 중단([shorts_scripts.py:297](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L297), [928](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L928))하면서도 ERP에 `대본 실패`로 보이고 수동 재실행이 가능. `no usable plan`([shorts_scripts.py:439](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L439))은 글 구조·숫자 탈락이라 하루 뒤 재시도 이득도 작음.

- **D — 그대로 (G와 동시 적용)**
  - [route.ts:66,80,100,107](file:///Users/kim/projects/web-engine/cadam-erp/src/app/api/notify/auto-estimate/route.ts#L66-L107)은 공백 없는 JSON(`"created":0`, `"ok":false`)을 반환 → 21행 분기는 `report_exists`·`failed_before` 반복만 거르고 `ok:false`·`curl_failed`·`query_failed`·`created>=1`은 모두 계속 기록.
  - `auto-estimate.log` 내용을 읽는 타 스크립트 없음(`infra_map`의 파일 수정 시각 감시만 존재 → G로 해결).
  - 36행 `_shared/bin/python3` 교체는 `_data`의 `summary-tries.json`을 다루는 [auto-estimate-summary.py:26](file:///Users/kim/projects/web-engine/cadam-erp/scripts/auto-estimate-summary.py#L26)과 잘 맞음(표준 라이브러리 + `solo_common`만 사용).

- **E — 수정 후**
  - 시간 의존 로직 안전: `poll_picks`([shorts_scripts.py:739](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L739))는 `discord_state.json`의 `last_seen_id` 이후 메시지를 최대 50건씩 읽고([discord_client.py:122](file:///Users/kim/projects/_shared/solo_common/discord_client.py#L122)), `poll_emoji_picks`([shorts_scripts.py:702-705](file:///Users/kim/projects/content-engine/brands/rentailor/shorts_scripts.py#L702-L705))는 최근 14일(`PICK_DAYS=14`, 543행)을 조회해 5분 주기와 무관. `infra_map` 허용 공백([build.py:145-150](file:///Users/kim/projects/cadam/ops/infra_map/build.py#L145-L150))도 26시간으로 변동 없음.
  - **추가 수정**: `~/Library/LaunchAgents` 외에 저장소 사본 [com.cadam.shorts-picks.plist:25](file:///Users/kim/projects/content-engine/launchd/com.cadam.shorts-picks.plist#L25)과 작업 설명 [batch3.yaml:118](file:///Users/kim/projects/cadam/docs/infra/jobs/batch3.yaml#L118)(`1분마다 확인`)도 함께 갱신. `shorts_scripts.py:1098` 주석은 C와 같이 최신 원본에서 반영.

- **G — 그대로**
  - `com.cadam.auto-estimate`는 [manual.yaml:310-320](file:///Users/kim/projects/cadam/docs/infra/manual.yaml#L310-L320)의 `job_logs`에 별도 로그가 없어 `auto-estimate.log`만 감시됨. [build.py:145-150,238-243,495-506](file:///Users/kim/projects/cadam/ops/infra_map/build.py#L238-L243)상 `interval:60`은 26시간 이상 로그 미갱신 시 노란색 오경보 발생.
  - [manual.yaml:324](file:///Users/kim/projects/cadam/docs/infra/manual.yaml#L324) `job_quiet_ok`에 `com.cadam.auto-estimate: null`을 넣으면 `crm-sheet-sync: null`(341행)처럼 공백 오경보만 끄고, 실제 종료 오류(`last_exit != 0`)는 [build.py:229-235](file:///Users/kim/projects/cadam/ops/infra_map/build.py#L229-L235)에서 그대로 빨간색 감지.
