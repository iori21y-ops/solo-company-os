# 인계: 다나와 수집기 3개 → ego 브라우저 전환 (2026-12-08)

## 새 세션에 붙여넣을 메시지
> cadam에서 세션을 열고: "`~/projects/_meta/handoff/scratch/2026-12-08-danawa-browser-switch.md` 읽고 다나와 수집기 3개 브라우저 전환 진행"

## 배경 (확인된 사실)
- 다나와 점검(11-26~)은 끝났다. 12-08 브라우저(ego)로는 정상 열림.
- 사이트 개편: 주소가 바뀌어 옛 주소는 새 주소로 넘어감
  - `/auto/?Work=brand&Brand=303` → `/auto/brand?Brand=303`
  - `/newcar/?Work=record&Month=2026-11-00` → `/newcar/record?Month=2026-11-00`
  - 판매조건(`/newcar/?Work=sales&Brand=…`)·차종 상세(`/auto/?Work=model&Model=…`)는 미확인
- 프로그램 접속(requests, UA "Mozilla/5.0")은 HTTP 403. 같은 맥미니에서 브라우저는 열림 → 프로그램 접속 차단으로 판단.
- 사장님 결정(12-08): ① ego 브라우저 화면 읽기로 전환 ② 수집기 3개 한 번에 수정 ③ 고칠 때까지 ⛔ 알림 그대로. 규칙 반영: `_meta/governance/COLLECT_RULES.md` 다나와 줄(c5106ad) — 10초 이상 간격, 브라우저에서도 403·429·접속 확인 화면이면 중단, 우회 금지.

## 고칠 수집기 3개
1. **신차 감지·주간 점검** `cadam/collect/price_crawler/weekly_vehicle_check.py`
   - `fetch()`(약 108~130줄)가 requests 사용 → `~/projects/_shared/solo_common/ego_browser.py`의 `browser_page()`로
   - `models_on_sale()`이 "판매중인 신차" 글자로 구간을 자름 — 새 화면에서는 이 글자가 있음(12-08 확인). 그 아래 차종 목록 구조·차종 상세 페이지 구조는 새로 확인 필요
   - 재실행 표시 `_data/rentailor/collected/price_crawler/vehicle_check/catchup_pending`(2026-W50) 남아 있음 → 고친 뒤 정상 실행되면 자동으로 지워지는지 확인
   - 임포리스 `danawa_sync.py`(IL_CACHE 공유)도 같은 fetch를 쓰는지 확인
2. **판매실적** `cadam/collect/api-hub/domestic/car-sales/scrape_danawa.py`
   - 14일째 "11월 아직 없음"(zero_streak=14) — 실패를 "아직 없음"으로 읽는 것으로 의심. 12-08 브라우저로 11월 페이지를 열었을 때도 판매 표 글자가 보이지 않음(본문 2,462자, 표는 '조회' 버튼·자바스크립트로 불러오는 듯) → 표 불러오는 방식부터 확인
   - 고친 뒤: 실패(403·표 없음)와 진짜 "아직 없음"을 구분해 알림
3. **판매조건 보충** `cadam/collect/promo/promo_collector.py` (285줄 `DANAWA`)
   - 12-03부터 "no Danawa conditions parsed (layout changed?)"

## 지킬 것
- 요청 간 10초 이상, 403·429·접속 확인 화면이면 그 실행 중단(우회 금지)
- 코드 고치기 전 checkpoint 커밋, cadam push는 사장님 승인
- 각 수집기를 한 번 직접 실행해 결과 건수 확인 후 보고

## 곁가지 (별도)
- 12-08 아침 보고(daily_report.log): Linear 사용 한도 초과(USAGE_LIMIT_EXCEEDED)로 자동 오류 이슈가 안 만들어짐
