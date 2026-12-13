# 새 세션 인계서 — 렌테일러 쇼룸 실사이트 디테일 반영 + 대표 차량 스토리 1편 정식 제작 (2026-12-09)

## 🔑 새 창 빠른 복귀 핀
- **지금 위치:** 토스식 앱 UI + 전용 슬라이드 쇼룸 + 4개 알약 탭 + 6컷 프로토타입 스토리가 들어간 `toss-showroom.html` 1차 완성·모바일(390×844) 검수 완료 (`[확인함]`). 사장님 평가: **"기본적인 건 마음에 듦"**.
- **이번 세션 미션:** ① **클로드(Paseo Claude)에게 먼저 물어보고 의논** → ② **현재 실제 렌테일러 사이트(`cadam-web`)의 콘텐츠·실데이터를 시안에 훨씬 더 디테일하게 반영** → ③ **대표 차량 1대의 '차량 스토리'를 사진 슬라이드 수준이 아니라 제대로 된 영상/모션 스토리로 1편 만들어 쇼룸에 탑재**.

---

## 1. 꼭 읽고 시작할 파일 (`[확인함]`)
1. 공유 메모리:
   - `~/.claude/projects/-Users-kim-projects/memory/MEMORY.md`
   - `~/.claude/projects/-Users-kim-projects/memory/project_cadam_web_redesign_20261208.md`
   - `~/.claude/projects/-Users-kim-projects/memory/feedback_video_directing.md` (`gpu-agent/docs/directing-lessons.md` 필독, 어색한 누끼+빛 합성·계산 바퀴 회전 합성 금지)
   - `~/.claude/projects/-Users-kim-projects/memory/feedback_video_fast_tempo.md` (3~4초 이상 정지 금지, 빠른 전환 0.25초, 늘어짐 방지)
   - `~/.claude/projects/-Users-kim-projects/memory/feedback_hide_collected_source_names.md` (다나와·엔카·KB·차즘 이름 고객 화면 노출 금지)
2. 현재 최신 시안 (수정 대상, 실 사이트 `cadam-web`은 승인 전 미수정):
   - `~/projects/_data/shared/media/phone-view/cadam-open-fashion-compare-20261208/toss-showroom.html`
   - 폰뷰 주소: `http://100.64.130.22:8765/cadam-open-fashion-compare-20261208/toss-showroom.html`
3. 실제 운영 사이트(`cadam-web`) 차량 상세 및 데이터 원본 (`CLAUDE.md` 먼저 읽고 조회):
   - `~/projects/cadam/CLAUDE.md` · `~/projects/web-engine/cadam-web/CLAUDE.md`
   - `~/projects/web-engine/cadam-web/src/app/cars/[slug]/page.tsx`
   - `~/projects/web-engine/cadam-web/src/app/cars/[slug]/CarsDetailClient.tsx`
   - `~/projects/web-engine/cadam-web/src/app/cars/[slug]/CarInsight.tsx` (실제 판매량 막대, 이런 분께 추천/장단점, 경쟁 라이벌 비교, 외·내장 컬러 칩/실사진, 중고 시세/감가, 리콜/보증 등)
   - `~/projects/web-engine/cadam-web/src/app/cars/[slug]/MakerOffers.tsx` (이달의 제조사 구매혜택·프로모션)
   - `~/projects/web-engine/cadam-web/src/components/rentailor/RtConsultSheet.tsx` (실제 공용 상담 시트 데이터 항목)
   - `~/projects/web-engine/cadam-web/src/data/market-rent-*.json` (실측 월 렌트료 데이터)
4. 이미 보유한 공식 차량 영상 클립·쇼츠 제작 자산 확인 경로:
   - `~/projects/_data/rentailor/media/shorts-clips/` 및 `~/projects/_data/rentailor/work/content-engine/clip-tests/` (현대·기아·제네시스 공식 인증 채널 클립 캐시 여부 확인)
   - `~/projects/content-engine/video/` (`my-shorts` 파이프라인 `clips.py`) 및 HyperFrames 스킬(`hyperframes`, `hyperframes-cli`, `media-use`)

---

## 2. 이미 확정되어 반드시 유지할 디자인·사업 규칙 (`[확인함]`)
- **색상:** 바탕 `#F7F8FA`, 카드 `#FFFFFF`, 서브칸 `#F4F5F7`, 본문 `#111827`, 보조글씨 `#636E7B`(명암비 4.75+ 통과), 메인 CTA 버튼만 `#0B4A3A` 그린, 선택 칩은 `#EDF7F3` 연그린+그린 테두리(검정 선택 칩·골드 버튼·딥그린 바탕 금지), 1위·절감 배지만 샴페인(`#FBF6EA`/`#8A6518`).
- **이미지·가독성:** 흰 배경 차 사진은 `mix-blend-mode: multiply` + `object-fit: contain` 유지, 전 화면 `14px` 미만 글자 금지, 두 손가락 확대 허용(`user-scalable=no` 금지).
- **가격 규칙:** 임의 계산식으로 만든 트림별·옵션별 월 렌트료 표기 절대 금지 (`display-price.ts` 실측 데이터만 사용, 다른 트림/옵션은 신차가 표시 + "AI 리포트에서 캐피탈사별 실측 안내").
- **상담 문구:** `"영업 전화 0통"` 금지 → 12-08 운영 방침인 **`"원하실 때만, 고른 시간에 한 번 연락드려요"`** 유지.

---

## 3. 새 세션 실행 순서
1. **실제 자산 조사 (`finder` `flash_lite` 등 활용):** `cadam-web` 차량 상세(`CarInsight`, `MakerOffers`, 외내장 컬러 사진, 라이벌 비교, 관련 가이드/블로그, 보증·보조금·감가 등급) 실데이터와 `_data/rentailor/media/` 안의 공식 차량 영상 클립 보유 현황을 먼저 확인한다.
2. **클로드에게 의논 (`paseo run --provider claude --mode plan`):** 조사한 실데이터 목록과 영상 클립 자산을 브리핑으로 넘겨 ① 토스식 직관성을 해치지 않으면서 쇼룸을 풍성하고 디테일하게 만드는 정보 설계(탭 내부 드릴다운·외내장 컬러 프리뷰·판매량/잔가/라이벌 비교·관련 칼럼 등)와 ② 대표 차량 1대 스토리 영상의 대본·컷 구성·제작 방식(공식 클립 + HyperFrames/HTML5 `<video>` mp4 렌더링 등)을 의논한다.
3. **대표 차량 스토리 1편 실제 제작 + 쇼룸 디테일 업그레이드:** 완성된 mp4(또는 고품질 실영상 결합 스토리)를 `phone-view` 폴더에 연결하고, 영상 파일을 새로 렌더링한 경우 `WORK_RULES.md` §3에 따라 `critic-submit.js` 감독관 검수까지 접수한다.
4. **`ego-browser` 모바일(390×844) 실화면 검수 후 사장님께 폰뷰 주소로 보고.**
