### 1. 적용 내역 사후 점검 결과

**문법 오류·자동화 흐름 파괴 위험 없음.** 다만 아래 **빠진 곳 1건(경미)** 발견.

- **커밋 9건** (`cadam` 5, `content-engine` 3, `cadam-erp` 1):
  - `daily_report.sh` (`8ca14df`), `rent_ledger_reload.py`·`ledger_confirm_rules.sh` (`4524d17`), `shorts_scripts.py` (`d397fce`), `auto-estimate-tick.sh` (`bee05cb`), `manual.yaml` (`399efa6`) 모두 문법·임포트·분기 조건 정상.
  - 특히 `auto-estimate-tick.sh`의 중첩 `case`는 [route.ts](file:///Users/kim/projects/web-engine/cadam-erp/src/app/api/notify/auto-estimate/route.ts) 응답 구조와 정확히 맞아 `report_exists`/`failed_before` 반복만 숨기고 단건 실패(`"ok":false`)·오류·신규 생성은 그대로 기록함.
- **LaunchAgents plist & `launchctl print`**:
  - 실제 수정된 plist는 **5개**이며(미수정 관련 plist `ledger-confirm-rules`·`daily-report`·`auto-estimate` 포함 총 8개 확인), 모두 **저장소 사본과 `diff` 일치 · `plutil -p` 정상 · `launchctl print` 등록/실행 파일/주기 일치**:
    - `com.cadam.ledger-confirm`: `_shared/bin/python3`, 매일 `14:20`
    - `com.cadam.rent-ledger-reload`: `_shared/bin/python3`, 월 `08:50`
    - `com.cadam.shorts-picks`: `run interval = 300 seconds`
    - `com.cadam.log-ingestion-watch`: 매일 `09:17`
    - `com.cadam.monthly-roundup`: 매월 5일 `09:28`
- **빠진 곳 1건 (경미)**:
  - [topic_selector.py](file:///Users/kim/projects/content-engine/brands/rentailor/topic_selector.py#L342-L348)의 `HELD_JOBS`에 `monthly-roundup`이 아직 옛 시각 `(9, 10)`으로 남아 있음(`("monthly-roundup", 9, 10, None, 5, "monthly_roundup.log")`).
  - 매월 5일 `09:10~09:28` 사이에 `글쓰기 보류/재개`가 겹칠 때만 `missed_jobs` 재실행 판정이 어긋남(09:10~09:27 재개 시 조기 실행, 09:11~09:28 보류 후 재개 시 누락). `(9, 28)`로 맞추면 됨.

---

### 2. `deep-*` 07:16 미적용 판단 의견

**타당함(동의).**
- [deep_weekly.py](file:///Users/kim/projects/content-engine/brands/rentailor/deep_weekly.py#L52-L53) 서브프로세스 타임아웃이 편당 25분(`timeout=1500`, 월요일은 최대 2편)이라 `07:16`으로 미루면 지연 시 [brand.yaml](file:///Users/kim/projects/content-engine/brands/rentailor/brand.yaml#L51) `draft_from: "07:35"` 아침 종합뉴스 A 초안(08:00 결재 목표)까지 여유가 30분→19분으로 줄어 Claude CLI·`#콘텐츠기획`·창고 DB가 실제로 겹칠 위험이 생김.
- 반면 현재 `07:05`의 `07:03 tracker-monthly` 중첩은 월초 일부 날짜 수초 수준이고 실제 오류·429가 0건이라, 지금 옮길 실익보다 리스크가 큼(추후 실제 오류 발생 시 `tracker-monthly`를 앞당기는 쪽이 안전).
