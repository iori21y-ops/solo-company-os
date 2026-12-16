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
- **3단계 결정(12-13)**: "추천대로" = 1① 2ㅇ 3ㅇ 4ㅇ 5① 6ㅇ
- **3단계 적용(12-13 20:43, 로컬 DB 행 단위)** — 스크립트 `cadam/collect/price_crawler/option_media_step3_20261213.py`(cadam 87e9d74), 사진 연결 `_data` adc36db, 백업·되돌리기 `_data/rentailor/backups/manual/media_step3_20261213_2043/`(rollback.sql)
  - GV90: 새 구매 화면(일반·네오룬 6인·네오룬 4인)에서 이름 맞는 공식 사진 14장 → 옵션 이름 17개 중 15개 사진(파퓰러 컬렉션 2개는 전용 사진 없음). 잘못 읽힌 이름 3개 고침: '개별 옵션'(195만)→'전륜·후륜 전자식 차동제한장치 (Dual e-LSD)', '개별 옵션 6인승'(300만)→'전동식 사이드 스텝', '4인승'(310만)→'뒷좌석 우드 플로어 (복사열 포함)'. 연결 파일에 옛 이름을 별칭(aliases)으로 넣어 월 수집 뒤에도 사진은 붙음
  - 스타리아 리무진 HEV(`the-new-staria-limousine-hybrid`): 빌트인 캠 사진만(스타리아 HEV와 같은 사진). 2열 플러쉬 글래스·트와일라잇 호라이즌 투톤은 현대 공식 페이지에 사진 없음 → 비움. 선루프 패키지(−90만) 제외
  - 트랙스: 공식 페이지에 5개 옵션 사진 없음(어댑티브 크루즈는 121px 아이콘뿐) → 비움
  - 카니발 하이리무진: 기아 가격표(12-01 기준)에 유료 옵션 있음 → 옵션 18줄 추가(9·7인승: 스마트 커넥트 & HUD+빌트인 캠 2 & BOSE 사운드 285만/301만, 프리미엄 팩 345만/355만(앞 옵션 필요) · 4인승: 프리미엄 팩 2 719만). 이름 같은 공식 사진 없음 → 옵션 탭은 아직 안 보임
  - 테슬라 3·BYD 5: 옵션 없음(해당 없음)
  - 점검 스크립트 `page_audit.mjs` 따옴표(11") 버그 고침
  - ⚠ 월 수집(`price_crawler.py`)은 차마다 trim_options를 통째로 지우고 다시 씀 → 다음 수집 때 GV90 이름 3개는 옛 이름으로 돌아가고(사진은 별칭으로 유지), 하이리무진 18줄은 사라짐. 근본 해결은 수집기(제네시스 가격표 파서·하이리무진 옵션) 수정 — 따로 할 일
- 3단계 운영 반영 db463c05(options) · 리디자인 options.json 동기화 18fb926a(미push) · :3005 재시작(12-13, launchd `com.cadam.web-preview` kickstart) → 옵션 탭 확인: GV90 15·스타리아 리무진 HEV 1·트랙스 2
- **다음: 4단계**(정면·후면 사진 45대)
- 3단계 후속 결정(12-13, "추천대로"): 1 ㅇ 수집기 수정은 별도 세션(crawler-option-names)에서 · 2 ① 네오룬 4인승 없는 옵션 줄은 수집기 수정 때 정리(지금 삭제 X, 그 세션에 전달) · 3 ㅇ 뒷좌석 컴포트 6인승 사진 공유 그대로
- **4단계 조사(12-13 21:50~)** — 45대 출처: A 정면·후면 정확 8(PV5 패신저·프라임·타스만·아이오닉 6 N·쏘나타 디 엣지 2(T2G·DN27로 고침)·폴스타 2), B 대각선 앞·뒤만 8(테슬라 3·트랙스·제네시스 GV90·GV60·G80 EV·GV70 EV 새 구매 화면), C 앞 대각선만 5(BYD 4·트레일블레이저), D 아르카나 2(저장소에 있음, 그림자), E 공식 컷 없음 22. 화면은 사진이 안 열리면 그 탭만 숨김(`angleOk`) → 앞만 있는 차도 코드 추가 없음
- **4단계 결정(12-13)**: 1 대각선 사진 넣음 · 2 BYD·트레일블레이저 정면 탭만 · 3 아르카나 그림자 지우기 시도(깨끗할 때만, 새 경로 `angles/arkana-v2`) · 4 제네시스 7종(G70·G70 SB·G80·G90·GV70·GV80·GV80 쿠페)만 공식 보도사진 시도, 나머지 15대 측면만
- ⚠ 리디자인 `CarsDetailClient.tsx`에 다른 작업의 미커밋 변경(세금 구간·납기 표시) 있음 → 정면·후면 등록 줄만 골라 커밋
- **4단계 적용 완료(12-13)** — 21대 정면 탭 추가(17대 정면·후면, 4대 정면만). 점검(`page_audit.mjs`, 결과 `_data/rentailor/work/media-audit-20261213/page_audit_after_step4.json`): 정면 61→82대 · 후면 61→78대
  - 정면·후면: PV5 패신저·PV5 프라임·타스만·아이오닉 6 N·쏘나타 디 엣지·디 엣지 HEV·폴스타 4·폴스타 3·테슬라 모델 3·Y·Y L·트랙스·아르카나·아르카나 가솔린(`angles/arkana-v2`, 그림자 지움)·GV90·GV70 전동화·G80 전동화
  - 정면만(`CAR_ANGLE_FRONT_ONLY`로 후면 탭 처음부터 숨김): 트레일블레이저·BYD 돌핀·씰·씨라이언 7
  - 측면만 남김 24대: 제네시스 8(G70·G70 SB·G80·G90·GV60·GV70·GV80·GV80 쿠페 — 보도사진이 번지거나 색·연식이 안 맞음, G90·GV60은 다시 볼 여지), 구성기에 없음 11(PV5 카고·카고 컴팩트·오픈베드·봉고 III·EV·하이리무진·넥쏘·스타리아 일렉트릭·리무진 HEV·포터 II·일렉트릭), KGM 2(무쏘·토레스 EVX 밴), BYD 아토 3(앞모습 색 불일치, `_work/step4/rejected/`)·씨라이언 6, 레이 EV
  - 커밋: 리디자인 f67374ef(등록 줄만, 남의 미커밋 변경 그대로) · cadam 02a26a3(수집기 4개·web-detail.md) — 둘 다 미push. :3005 재시작 1회(kickstart)
  - 업로드는 새 파일만(덮어쓰기 없음), 운영 코드는 이 slug를 몰라 운영 영향 없음. 운영 반영은 리디자인을 main에 합칠 때
  - 남은 정리: `_data/rentailor/media/collected-angles/_work/step4/{rembg_test,cand}/`·빈 `byd-atto-3/`·`/tmp/g4` (지워도 됨, 승인 후)
- **다음: 5단계**(스토리 영상)

### 5단계 진행 (2026-12-13 밤)
- 가진 원본(액티언·아토3·씨라이언6·아르카나) 눈검수 결과 전부 불합격(자막·빠른 컷·각주) → 새 수집 또는 슬라이드.
- 유튜브 차단 풀림(채널 목록 조회 7회 정상). 후보 16편을 `showroom_batch2_queue.json`에 추가(백업 `.bak-20261213`) → 12-14 00:15 자동 수집.
- 새 도구 `video/story/slideshow.py`(공식 사진 → 켄 번스 클립, 커밋 완료). 포터 시안 `work/content-engine/porter2-showroom-story-20261213/`, 폰 `phone-view/rentailor-story-step5-20261213/` — 사장님 OK 대기.
- 목록에 없음: 액티언·캐스퍼(가솔린)·모닝·봉고·돌핀(로드쇼만)·아토3(새 영상 없음) → 슬라이드 후보(캐스퍼·모닝은 카탈로그 사진 있음, 봉고는 기아 카탈로그 경로 필요, BYD는 결정 4로 비워 둠).
- 다음: 12-14 수집분 컷 시트 → 제작, 슬라이드 OK면 나머지 → video-stories.ts 연결 → :3005 재시작 → 6단계 감사.

### 5단계 진행 2 (2026-12-13 밤, 사장님 "진행해"로 슬라이드 방식 확정)
- 사진 슬라이드 4편 완성·연결: 포터2(+porter2-electric)·캐스퍼·모닝·액티언(+actyon-hybrid). 액티언 사진은 창고 car_option_images/actyon·actyon-hybrid(KGM 공식 사이트). 작업 폴더 _data/rentailor/work/content-engine/<차>-showroom-story-20261213/.
- 리디자인 커밋 ef46d124 (video-stories.ts + public/stories mp4 4개만, 다른 세션 미커밋 파일 손 안 댐, 미push). tsc 오류 0·check-consult-entry 통과. :3005 재시작 1회 → 6개 슬러그 200, mp4 206.
- 봉고3·봉고3-ev: 쓸 사진 없음(카탈로그 URL 없음, 가격표 PDF 큰 사진 1장) → 결정 6대로 비워 둠.
- 폰 확인: http://100.64.130.22:8765/rentailor-story-step5-20261213/ (4편 선택).
- 남은 일(12-14): 00:15 밤 수집 16편 로그 확인(content-engine/video/logs/showroom_clips.log) → 티볼리·무쏘·무쏘EV·캐스퍼EV·아르카나·씰라이언6·폴스타3 영상 제작(못 쓰면 슬라이드) → 연결 → :3005 재시작 1회 → 6단계 page_audit.mjs. BYD 돌핀·아토3는 영상 없으면 비움.

### 1단계 보충 — 빈 외관 색상 사진 (2026-12-13 밤, 사장님 "진행해")
- 빈 외관 색상 11개 중 10개 채움(로컬 DB 행 단위, 백업·되돌리기 `_data/rentailor/backups/manual/media_step1b_20261213_2310/` — before CSV·apply.sql·rollback.sql, 스크립트 `_data/rentailor/work/media-audit-20261213/fill_ext_step1b.py`)
  - 스타리아 리무진 HEV 6(크리미 화이트·캐스트 아이언 브라운·로버스트 에메랄드·어비스 블랙·투톤 2) — 현대 360 `US46`, 투톤은 `CRP-T`·`R8N-T`, 색상칩도 함께
  - 스타리아 일렉트릭 투톤 2 — 현대 360 `US41` `CRP-T`·`R8N-T`, 칩 함께
  - 스타리아 클래지 블루 펄 — 일반 스타리아(US30) 360에 이 색이 없어 스타리아 하이브리드(`US33`) 사진 사용(같은 차체·같은 색, 휠만 조금 다름)
  - GV60 마그마 오렌지 — 제네시스 구성기(shop/build/gv60-magma) 공식 사진, 배경(야외)을 지우고 다른 GV60 사진 크기에 맞춤, 칩 함께
- 남김 1: G70 그래파이트 에디션 세레스 블루 — 공식 사진은 서킷 배경 홍보 사진 1장뿐이고 앞 번호판(실제 번호)이 보여 보류(사장님 결정 대기)
- 반영: `car_publish.py kick` → 10분 뒤 자동 배포, 리디자인 colors.json 동기화는 배포 뒤
- 사장님 결정(12-13 밤, "추천대로"): G70 세레스 블루는 비워 둠 · :3005 재시작 1회 · 리디자인 bf73fb97(colors.json 동기화)은 다른 미push 커밋과 함께 나중에 push
- 운영 반영 확인: af30cf09 자동 배포 → 실사이트 4개 페이지에 새 사진 확인. 재점검 `page_audit_after_step1b.json`: 106대 모두 200, 사진 없는 외관 색상은 G70 1개뿐(11→1)

### 4단계 보충 2 — 제네시스·BYD 정면, 제네시스 내장 (2026-12-14, 상용차 제외)
- 제네시스 정면 6대 연결: G70(스포츠 본드 실버 매트)·G70 슈팅 브레이크(스포츠 우유니 화이트)·G80(기본형 태즈먼 블루)·G90(우유니 화이트)·GV70(스포츠 세레스 블루)·GV60(트롬소 그린; 후면도 올렸지만 야외 조명이라 측면보다 밝아 보여 리디자인 f123b187에서 후면 탭 숨김 — 결정 대기). 출처 = 제네시스 모델 페이지 색상별 투명 배경 앞 대각선 사진(배경 지우기 불필요), GV60 후면만 구성기(야외 배경 → 배경 지움). 측면 사진과 색·휠·연식 눈 비교 시트 `_data/rentailor/media/collected-angles/_work/step4b/genesis_new_check.png`
  - 업로드 `car-360/angles/<slug>/front.webp`(덮어쓰기 없음, 기존 파일 없었음). 스크립트 `cadam/collect/vehicle_images/oneoff/build_angles_genesis_mp.py`(cadam 3cd6795)
  - 리디자인 3f01e8ee(제네시스)·fd39c00e(씨라이언 6) — `CarsDetailClient.tsx`에서 내 줄만 커밋(다른 세션 미커밋 변경 그대로), 미push
- 남김: GV80·GV80 쿠페 — 모델 페이지 사진이 작고(회색 배경) 27년형이라 측면(휠 다름)과 연식이 안 맞음 → 측면만
- BYD 씨라이언 6 DM-i 정면 연결(타임 그레이, BYD 견적 화면 `build_my_car/sealion6/sealion6xh/time-grey_f.png`). **BYD 견적 화면에 색마다 정면(_f)·측면(_s) 사진이 있음**(이전 기록 "아테네 블루만"은 틀림). 후면은 BYD·쉐보레 모두 없음 → 돌핀·씰·씨라이언 7·트레일블레이저 후면 못 채움
- 아토 3: 우리 측면(청록)과 같은 색이 지금 견적 화면에 없음 → 보류(결정 대기: 측면을 공식 현행 색으로 바꾸고 정면 추가할지)
- 레이 EV: 우리 측면은 파랑인데 지금 색 목록(6색)에 파랑 없음. 오로라 블랙 펄 정면·후면·측면 고해상도는 `collected-angles/ray-ev/`에 있음 → 결정 대기(측면을 검정으로 바꾸고 앞뒤 추가)
- 무쏘: 공식 360·정면 사진 못 찾음 → 측면만
- 내장 4칸 채움(로컬 DB 행 단위, 960폭 webp, 배경 지우기 없음): G70 그래파이트 에디션(10302)·GV60 마그마 2(10364·10365)·GV80 쿠페 블랙(10423) — 모두 제네시스 모델 페이지 공식 사진, 이름 일치. 백업·되돌리기 `_data/rentailor/backups/manual/media_fill2_20261214_genesis_int/`(before·apply.sql·rollback.sql). **운영 반영(`car_publish.py kick`)은 승인 대기**
- 무쏘 EV 2칸·카니발 하이리무진 OFB 2칸: 앞 결정대로 비워 둠(공식 사진 없음)
- 재점검 `page_audit_after_fill2.json`: 정면 82→89, 후면 78→79(내장 수치는 배포 뒤 반영)
- 4순위 조사(옵션 목록): BYD 견적 화면 = 트림·색·내장만, 유료 옵션 없음 → 옵션 탭 없는 게 정상. 테슬라 = 유료 색상·향상된 오토파일럿(452만 2천 원)·FSD 월 구독(15만 원)이 유료 → trim_options에 넣을 수 있으나 월 수집이 통째로 지움 → 수집기에 테슬라 옵션 파서 추가가 근본 해결
- 비교 사진: http://100.64.130.22:8765/rentailor-media-fill2-20261214/
- 참고: 제네시스 정면 사진은 외관 색상 탭의 같은 색 사진과 같은 각도(앞 대각선)라 겹쳐 보일 수 있음 — 결정 대기
- 화면 확인은 :3005 재시작 뒤(지금은 코드·저장소만 확인 = 미검증). 리디자인 미push 커밋 133개(origin/main 기준)

### 사장님 결정 실행 (2026-12-14 00시, "추천대로 진행")
- 결정: 1 내장 운영 반영 ㅇ · 2 :3005 재시작 ㅇ · 3 리디자인 push 보류(정식 배포 때) · 4 cadam push ㅇ · 5 레이 EV 검정 교체 ㅇ · 6 GV60 후면 숨긴 채 · 7 아토 3 아틀란티스 그레이 ㅇ · 8 제네시스 정면 그대로 · 9 테슬라 옵션 수집기는 다음에 따로 · 10 작업 폴더 정리는 push 뒤
- 레이 EV: 측면 `kia-ray-ev-v2`(파랑) → `kia-ray-ev-v3`(기아 구성기 오로라 블랙 펄 ABP), 정면·후면 `car-360/angles/ray-ev/` 연결
- 아토 3: 측면 `byd-atto-3-v2`(청록) → `byd-atto-3-v3`(BYD 견적 화면 아틀란티스 그레이), 정면 `angles/byd-atto-3/front.webp`(정면만)
  - 리디자인 43dc9967(측면 파일 2개·vehicles.ts·CarsDetailClient 내 줄만), cadam 8e5ebf8(`build_side_swap_ray_atto.py`). 옛 v2 파일은 남겨 둠. **본 사이트(cadam-web)의 측면 사진은 그대로**(리디자인만 바뀜)
- cadam push 끝(a68e3f6..8e5ebf8, 10개 커밋)
- `car_publish.py kick` 00:30 → 자동 배포 대기. 배포 뒤 리디자인 colors.json 동기화 필요(내장 4칸이 리디자인에 보이려면)
- :3005 재시작 → 화면 캡처 확인: 레이 EV 측면·정면·후면, 아토 3·G70·GV60·씨라이언 6 측면·정면이 새 사진으로 뜸(`phone-view/rentailor-media-fill2-20261214/7_화면확인_3005_재시작후.png`)
- 재점검 `page_audit_after_fill3.json`: 정면 89→91, 후면(저장소 기준) 79→80 — 화면에 보이는 후면은 79(GV60 후면 숨김)
- 운영 반영 끝: 00:43 1ca125e1 자동 배포 → 리디자인 04858116(colors.json 동기화, split 실행). 재점검 `page_audit_after_fill4.json`: 106대 200, G70 13/13·GV60 9/9·GV80 쿠페 7/7. 동기화 직후 :3005가 잠깐 500(다른 세션이 lab 페이지 작업 중, `ComparisonHub` 없음) → 1~2분 뒤 정상
- 12-14 00:15 밤 영상 수집은 유튜브 403 차단으로 0편(대기 16편 그대로) → 스토리 영상 남은 11대는 다음 수집 또는 공식 사진 슬라이드

### 4단계 보충 3 — 제네시스 '내차 만들기' 조사 (2026-12-14 새벽)
- 확인: genesis.com/kr '내차 만들기'(구성기)는 6개 모델만(GV60·GV60 마그마·GV90·GV90 네오룬·eG80·eGV70). 내연기관 G70·G70 SB·G80·G90·GV70·GV80·GV80 쿠페는 BTO 화면(`models/.../bto.html`)뿐 — 색마다 **앞 대각선 1장만, 후면 없음**(API `wsvc/kr/api/v2/structure/data?key=btomodel&model=JU6B` 등).
- 렌더 서버(`live.genesis.solution-server.com`)에 내연기관 코드(IK·JU6·RS4·JX1 등 my24~27) 1회 시험 → 전부 실패(400/502). 최소 옵션 eG80 렌더는 차 일부만 나옴. **→ 내연기관 후면 5대는 못 채움, 측면+정면 유지**
- GV80·쿠페: BTO 27년형 사진은 휠(어두운 5스포크·쿠페 빨간 캘리퍼)이 측면과 다름 → 측면만 유지
- G70 BTO 색 목록에 세레스 블루 없음 → 비워 둔 그대로
- GV60: 구성기 이미지 API에 `backgroundTypeCode=studio` + 렌더 주소 `env=LE00n→SE00n` = 흰 배경 공식 스튜디오 렌더(rembg 불필요). 퍼포먼스 AWD(product 25121, 21인치 다크 메탈릭 그레이 휠 1종) 트롬소 그린 세트 측면·정면·후면 만듦: `_work/step4d/gv60set/{side,front,rear}.png`. 지금 측면(사진)이 렌더보다 회색빛(채도 0.24 vs 0.35)이라 섞으면 색이 달라 보임 → **결정 대기: 3장 세트 교체**(저장소 새 폴더 `angles/gv60-v2/` 비어 있음 확인, ANGLE_FILE_DIR 'gv60'→'gv60-v2', 측면 `genesis-gv60-v3.webp`)
- 스크립트 `oneoff/genesis_studio_render.py` (cadam c427bae, 미push). 비교 사진 `phone-view/rentailor-genesis-fill-20261214/`
- 바뀐 것 없음(업로드·코드 수정 0) → 점검 숫자 그대로(정면 91/106, 화면 후면 79)
- **사장님 결정 실행 (12-14, "추천대로")**: GV60 3장 세트 교체 — 측면 `public/cars/genesis-gv60-v3.webp`, 정면·후면 `car-360/angles/gv60-v2/`(새 폴더, 덮어쓰기 없음, `upload_angles.py gv60-v2`), `ANGLE_FILE_DIR` gv60→gv60-v2, `CAR_ANGLE_FRONT_ONLY`에서 gv60 뺌(후면 탭 보임). 리디자인 83b7fcb7(미push, 정식 배포 때). 옛 `angles/gv60/`·`genesis-gv60-v2.webp`는 남겨 둠. 본 사이트(cadam-web) 측면은 그대로
- :3005 재시작 → 화면 확인: 측면 v3·정면·후면 gv60-v2 뜸(`phone-view/rentailor-genesis-fill-20261214/5_화면_*.png`). 재점검 `page_audit_after_genesis5.json`(page_audit.mjs fileDir에 gv60 추가): 106대 200, 정면 91, 후면 저장소 80 = 화면 후면 79→80
- cadam c427bae·_meta c65b86d push 끝. 내연기관 후면 5대·GV80·쿠페는 측면(+정면)으로 마무리 결정

### 12-14 새벽 — 매장 영상(스토리) 6대 추가
- 00:15 밤 수집 YouTube 403 → yt-dlp 2026.10.21→2026.12.06 올리고 수동 실행, 16편 모두 받음
- 제작(작업 폴더 `_data/rentailor/work/content-engine/<slug>-showroom-story-20261214/`, 도우미 `story-step5b-20261214/`): 무쏘·아르카나·폴스타3 = 공식 영상, 무쏘EV·캐스퍼EV = 공식 사진 슬라이드, 티볼리 = 영상+사진 섞음. 아르카나 3장 안 숨은 장면 전환(13.5~13.7초) 빼고 다시 만듦
- 리디자인 커밋 27da4592(미push): video-stories.ts 6개 + 지도 7개(티볼리 터보는 티볼리와 같은 영상). 아르카나 가솔린은 하이브리드 문구라 연결 안 함
- :3005는 dev 모드라 재시작 없이 반영됨(재시작 안 함)
- 6단계 재점검 `page_audit_after_stories6.json`: 106대 200, 스토리 영상 93→100대, 영상 주소 실패 0. 영상 없는 차: 봉고3·봉고3 EV·아르카나 가솔린·BYD 돌핀·아토3·씰라이언6
- 남은 것: 토레스 마지막 장 "유지 관리까지 월 고정비에 담아" 문구(정비 미포함 원칙과 충돌, 사장님 결정 대기)·테스트 폴더 `_data/rentailor/work/ytdlp-test-20261214/` 삭제 여부·리디자인 push 보류
- 12-14 사장님 "추천대로": 캐스퍼EV 번호판 그대로(공식 홍보 사진, 기존 승인 영상과 같은 기준) · 영상 없는 6대 비워 둠 · ytdlp-test 폴더 삭제 끝 · 마지막 장 '정비 포함'처럼 읽히는 문구 6곳(토레스·GV70·필랑트 + 검색으로 찾은 셀토스·스타리아·PV5) 정비 빼고 고침 — 리디자인 2cf519ff 미push
