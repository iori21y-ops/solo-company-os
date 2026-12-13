# 차량 상세 이미지·스토리 영상 채우기 계획 (2026-12-13)

목표: 리디자인 시안(`web-engine/cadam-web-redesign`, `redesign/toss-v1`, `:3005`)의 차량 상세 페이지 106대 모두에
대표각도(측면·정면·후면)·외관·내장·옵션 사진과 스토리 영상이 빠짐없이 보이게 한다.

## 출발점 (12-13 점검 결과)
- 점검 결과 원본: `~/projects/_data/rentailor/work/media-audit-20261213/page_audit.json` (점검 스크립트 `page_audit.mjs`, 페이지 HTML을 읽고 주소마다 열리는지 확인, DB 키 불필요)
- 106대 중 51대 완비, 55대 하나 이상 빠짐

| 항목 | 빠진 수 | 대상 |
|---|---|---|
| 정면·후면 | 45대 | 제네시스 12, 테슬라 3, BYD 5, 폴스타 2, 쉐보레 2, PV5 5, 쏘나타 디 엣지 2, 스타리아 일렉트릭·리무진 하이브리드, 넥쏘, 포터 2, 카니발 하이리무진, 레이 EV, 봉고 2, 타스만, 아이오닉 6 N, 아르카나 2, 토레스 EVX 밴, 무쏘 |
| 외관 사진 깨짐 | 7대 | GV90 16/16, 스타리아 리무진 하이브리드 6/6, 스타리아 일렉트릭 2, 스타리아·봉고 III·G70·GV60 각 1 |
| 내장 색상 없음 | 3대 | 아이오닉 6 N, 포터 II, 포터 II 일렉트릭 |
| 내장 사진 없음 | 11대 | GV90 7/7, 카니발 하이리무진 4/4, 스타리아 리무진 HEV 2/2, 넥쏘·EV6 GT 1/1, 무쏘 EV 3/4, GV60 2/9, PV5 패신저 1/3, G70·GV80 쿠페·G70 슈팅 브레이크 각 1 |
| 옵션 사진 없음 | 12대 | 스타리아 리무진 HEV, 카니발 하이리무진, GV90, 테슬라 3, BYD 5, 트랙스 크로스오버 |
| 스토리 영상 없음 | 19대 | 캐스퍼 2, 포터 2, 모닝, 봉고 2, 아르카나 2, 티볼리 2, 액티언 2, 무쏘 2, 돌핀, 아토 3, 씨라이언 6 DM-i, 폴스타 3 |

## 기존 도구 (새로 만들지 말고 이것부터)
- 정면·후면: `cadam/collect/vehicle_images/oneoff/collect_angles.py`·`collect_angles_kia.py`·`upload_angles.py`(덮어쓰기 없음). 등록은 `CarsDetailClient.tsx`의 `CAR_ANGLE_FRAMES`/`CAR_ANGLE_FILE_SLUGS`. 제외 이유 기록: `cadam/docs/web-detail.md` 246~253줄
- 외관·내장 색상 사진: `cadam/collect/price_crawler/` — `color_parser.py`·`kia_catalog_interiors.py`·`swatch_import.py`·`byd_colors.py`·`tesla_images.py`·`car_db_sync.py`
- 옵션 사진: `option_media_sync.py`(계획 모드 기본, `--apply`가 쓰기)·`option_media_cards.py`
- 빈칸 목록: `car_db_gaps.py`(읽기 전용)
- 스토리 영상: `content-engine/video/story/`(build.py·upscale.py), 수집 허용 채널 `COLLECT_RULES.md` §3, 연결 `cadam-web-redesign/src/lib/rentailor/video-stories.ts`. 진행 기록은 메모리 `project_story_video_gpu_upscale.md`(10차 후보 = 위 19대)
- 영상 작업 전 `cadam/services/gpu-agent/docs/directing-lessons.md` 필독

## 단계
1. **깨진 외관 사진 7대 (가장 먼저, 작음)** — 깨진 주소를 저장소(Storage)에 실제 파일이 있는지 대조 → 경로 오타면 DB 주소만 고침, 파일이 없으면 제조사 컨피규레이터에서 다시 받기. GV90·스타리아 리무진 HEV는 전부 깨져 경로 규칙 문제일 가능성 큼(미확인)
2. **내장 사진 14대** — 기아·현대·제네시스 컨피규레이터/카탈로그에서 색상별 실내 사진 수집(`kia_catalog_interiors.py` 방식), 포터·아이오닉 6 N은 내장 색상 자체를 먼저 등록
3. **옵션 사진 12대** — 테슬라·BYD·쉐보레는 공식 홈페이지 옵션 사진을 `option_media_links.json`에 이름 연결 → `option_media_sync.py` 계획 모드로 확인 → 승인 후 `--apply`
4. **정면·후면 45대** — 제외 이유별로: (가) 공식 컨피규레이터 있는 차(기아 PV5·타스만·봉고·카니발 하이리무진, 현대 넥쏘·스타리아·포터, 쉐보레)는 기존 수집기에 한 줄씩 추가, (나) 이전에 막혔던 차(제네시스·테슬라·BYD·폴스타·무쏘)는 공식 보도자료·홈페이지 사진에서 정면·후면 컷을 골라 흰 배경 800×600으로 맞춤, (다) 기본 사진과 색이 다른 차(레이 EV·쏘나타 디 엣지)는 측면 사진도 같은 색으로 교체 검토
5. **스토리 영상 19대** — 유튜브 403 이후 쿨다운 확인 → 허용 채널에서 하루 몇 편씩 천천히 수집 → 기존 파이프라인(컷 검출·RIFE·웹 16:9) → `video-stories.ts` 연결. 깨끗한 공식 영상이 없는 차(포터·봉고·캐스퍼 등)는 결정 3 참고
6. **재점검** — `page_audit.mjs`를 다시 돌려 106대 전부 빠짐 0 확인, 결과를 이 문서에 적음

## 지켜야 할 것
- 외관·내장·옵션 사진은 수파베이스 DB·저장소에 쓰는 일 → **운영 사이트에도 바로 반영**됨. 단계마다 백업·행 단위 수정, DB 쓰기는 사장님 승인(차종 데이터 오류 수정은 11-29 상시 승인 범위)
- 정면·후면·스토리 연결 코드는 리디자인 브랜치에만 커밋, `cadam-web` main push 금지(= 배포)
- `cadam-web-redesign`에 다른 세션의 미커밋 변경(`options.css`, `RtConsultSheet.tsx`) 있음 — 건드리지 않음
- 수집처 이름은 글·사이트에 노출 금지, 유튜브는 허용 채널만·무작위 대기

## 사장님 결정 (새 세션 시작 때 답 받기)
1. 순서: 1→2→3→4→5 (사진 먼저, 영상은 쿨다운 맞춰 병행) — 추천 ㅇ
2. 공식 정면·후면 사진을 끝내 못 구하는 차: ① 측면만 두기(지금처럼) ② AI로 정면·후면 생성 — 추천 ① (실제와 다른 차 모양 위험)
3. 깨끗한 공식 영상이 없는 차의 스토리: ① 공식 사진으로 움직이는 슬라이드 영상 ② 영상 없이 둠 ③ AI 생성 영상 — 추천 ①
4. 사진 DB 반영 시점: ① 단계마다 바로(운영 사이트도 즉시 좋아짐) ② 다 모은 뒤 한 번에 — 추천 ①

## 진행 기록
- 결정 답(12-13): 1 ㅇ, 2 ①, 3 ①, 4 ①
- **1단계 완료**(외관 깨짐 7대) — 운영 반영 c3c13647
- **2단계 완료**(내장 사진) — 2단계 결정: 1 ㅇ 2 ① 3 ① 4 ① 5 ㅇ
  - A 3줄(EV6 GT·PV5·무쏘 EV)·D 2줄(아이오닉 6 N·포터 II 일렉트릭 내장색 추가, 수집기 `color_parser.py` WEB_ONLY_COLORS, cadam 커밋 cfbd0ec 미push) → 운영 fc086931
  - C 13줄(GV90 7·하이리무진 코튼 베이지 2·넥쏘 1·스타리아 리무진 HEV 2·G70 슈팅 브레이크 버건디 1) → 운영 0c9871d2. 백업·되돌리기: `_data/rentailor/backups/manual/media_step2c_20261213_1952/`
  - 비워 둠: 하이리무진 OFB 2줄(공식 사진 없음), G70 그래파이트·GV60 마그마 2·GV80 쿠페 블랙(한정판, 컨피규레이터에 없음·보도사진 미검색), 무쏘 EV 954·10256(결정), 사이버트럭(범위 밖)
  - 리디자인 브랜치 동기화 커밋 ef05f44b·22a9a635(미push)
- **남은 것**: 3단계 옵션 사진 12대(계획 모드 조사 → 결정 한 번에) → 4 → 5 → 6
- **:3005 개발 서버 재시작 승인 대기** — 메모리에 데이터를 들고 있어 재시작해야 새 사진이 보임(PID 2551, 다른 세션이 켠 서버)
- 작업 요령: 로컬 DB `psql -d cadam`(행 단위 `where id=X and image_path is null`), 업로드는 price_crawler 폴더에서 `.env` 불러온 뒤 `color_config._path_for(src+"#plain","webp")`·`_put`, 내장은 rembg 쓰지 말고 960폭 webp. 반영은 `car_publish.py kick`(10분 조용하면 자동 배포, `status -n 2`로 확인). 리디자인 동기화: `git checkout origin/main -- src/data/car/colors.json src/data/car/fuel.json` → 커밋 → `node scripts/split-car-data.mjs`
- **3단계 조사(12-13, 읽기만)** — 사장님 결정 대기
  - 옵션 탭 = `trim_options`(option·package) 중 `image_url` 있는 행만 보임. 테슬라 3·BYD 5·카니발 하이리무진은 옵션 행 자체가 0 → 사진만으로는 못 채움
  - 점검표의 그랜저 HEV·코나·K8·K8 HEV·K9 '0'은 점검 당시 오류(지금 정상). 트랙스는 2/7 보이는데 옵션 이름 `11"` 따옴표 때문에 점검 스크립트가 0으로 읽음 → 6단계 전 `page_audit.mjs` 고칠 것
  - GV90: 제네시스가 새 구매 화면(`/kr/ko/shop/build/gv90`, 자료 `commerce-api.auto-hmg.com/.../configurator`)으로 바뀌어 기존 수집기(`GENESIS_MDEL`)에 없음. 화면엔 패키지 이름 전부 있음 → 브라우저로 패키지 사진 수집 가능성 높음(미확인). DB 옵션 이름 중 '개별 옵션'·'4인승'·'개별 옵션 6인승'은 가격표 읽기 오류 의심
  - 스타리아 리무진 HEV: '빌트인 캠 2 Plus, 증강현실 내비게이션'은 스타리아 라운지 HEV에 같은 이름 공식 사진 있음. '선루프 패키지'는 −90만(빼기 옵션) → 사진 제외
  - `option_media_sync.py --apply`는 option_media·vehicle_features 표 전체를 지우고 다시 넣음 → 대상 차만 행 단위로 하는 방식 제안
  - 로컬 `tesla-*/feature`·`byd-*/feature` 폴더는 메뉴 그림이라 쓸 수 없음
