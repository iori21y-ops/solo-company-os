# 새 세션 인계서 — 렌테일러 모바일 리디자인 시안(2차 실데이터·EV3 9:16 풀스크린 영상 완성 후 다음 단계) (2026-12-09)

## 🔑 새 창 빠른 복귀 핀
- **지금 위치:** `toss-showroom.html` 2차 고도화 및 **기아 EV3 `9:16` 풀스크린 실영상 스토리**까지 완성·모바일(`390×844` 및 아이폰 사파리 실제 표시 높이 `390×660`) 검수 완료 (`[확인함]`). 실제 운영 사이트(`~/projects/web-engine/cadam-web`)는 승인 전 원칙에 따라 코드 미수정 상태 (`[확인함]`).
- **핵심 왜:**
  1. **실측 데이터 단일화 (`assets/showroom-data.js`):** 임의 공식 계산을 일절 배제하고 `cadam-web`의 `market-rent-terms.json`(27개 조건) + `display-price.ts` 가산액 공식 + Supabase 실데이터(`maker_offers`·`info_articles`·`faqs`)를 파이썬 빌더로 병합해 1원 단위까지 실제 사이트와 일치시킴 (`[확인함]`). 비기준(상위) 트림 선택 시에는 `CarsDetailClient.tsx:524` 원칙대로 월 렌트료를 숨기고 `"선택 트림은 무료 AI 리포트로 실측 안내"` + 기준 트림 복귀 버튼을 노출함 (`[확인함]`).
  2. **차량 스토리 `9:16` 풀스크린 전환:** 처음에는 `4:5`(`1080×1350`) 카드 안에 `16:9` 영상을 넣었으나, 아이폰 사파리에서 상·하단 흰 영역과 회색 여백 때문에 실제 영상이 작게 보인다는 사장님 피드백(`"영상 화면이 가득차게 해줘"`)을 받아 **세로 `9:16`(`1080×1920` 마스터 / `720×1280` 스트리밍) `object-fit: cover` 100% 풀스크린 영상 + 상·하단 반투명 플로팅 글래스 컨트롤**로 전면 재렌더링·교체함 (`[확인함]`).

---

## 1. 작업 연속성 ("이어가는 중")
이 작업은 새 프로젝트가 아니라 2026-12-08~09부터 진행 중인 **렌테일러(`cadam-web`) 모바일 리디자인 미리보기 시안 고도화 작업의 연속**이다 (`[확인함]`).
- 1차 세션: 토스식 밝은 앱 UI + 전용 슬라이드 쇼룸 + 4개 알약 탭 + 6컷 사진 스토리 기본 골격 완성 → 사장님 `"기본적인 건 마음에 듦"` 확인 (`[확인함]`).
- 2차 세션(이번 세션): Paseo Claude Opus(`b24c3564`)와 설계 합의 후 실제 `cadam-web` 차량 상세 자산 전면 이식 + 기아 EV3 20초 실영상 스토리 제작 + 사장님 추가 지시(`"영상 화면이 가득차게 해줘"`)에 따른 `9:16` 풀스크린 재제작까지 완료 (`[확인함]`).

## 2. 마스터플랜 / 큰 그림 (왜 이걸 하는가)
비개발자 고객이 모바일에서 장기렌터카를 고를 때 긴 스크롤과 복잡한 표에 지치지 않도록 **토스식 직관적 탐색 경험(탭·바텀시트·비교함·풀스크린 영상 스토리)**을 제공하면서도, 렌테일러 실제 사이트가 가진 **깊이 있는 검증 데이터(27개 조건 실측 월액, 외·내장 실물 컬러, 직접 구매 세금·연료비 비교, 보험개발원 모델등급, 161개 지자체 전기차 보조금, 12월 제조사 구매혜택, 12개월 판매량 추이, 중고 시세, 보증·리콜·세대 계보, 경쟁차 비교·관련 가이드)**를 하나도 빠짐없이 깔끔하게 담아 프로덕션(`cadam-web`) 적용 전 완성도를 확정하기 위함이다 (`[확인함]`).

## 3. 관련 시스템 뼈대 및 이미 만든 자산 (`[확인함]`)
1. **최신 시안 및 데이터 번들 (`phone-view` 서비스로 즉시 열림):**
   - 폰뷰 URL: `http://100.64.130.22:8765/cadam-open-fashion-compare-20261208/toss-showroom.html` (`[확인함]`)
   - 메인 HTML/CSS/JS: `/Volumes/NVMe2T/_data/shared/media/phone-view/cadam-open-fashion-compare-20261208/toss-showroom.html` (`179KB`, `[확인함]`)
   - 실측 병합 데이터 번들: `/Volumes/NVMe2T/_data/shared/media/phone-view/cadam-open-fashion-compare-20261208/assets/showroom-data.js` (`181KB`, `window.SHOWROOM_DATA`, 10개 주력 차종 + 라이벌 7개 차종 실측 포함, `[확인함]`)
   - 라이벌 차량 썸네일 7종: `/Volumes/NVMe2T/_data/shared/media/phone-view/cadam-open-fashion-compare-20261208/assets/rivals/*.webp` (`kia-k8-hybrid-v2.webp`, `hyundai-staria-hybrid-v2.webp`, `hyundai-ioniq5-v2.webp`, `kia-ev6-v2.webp`, `genesis-gv70-v2.webp`, `hyundai-tucson-hybrid-v4.webp`, `kia-k5-hybrid-v2.webp`, `[확인함]`)
   - 기본 10개 차종 다각도·대표 이미지: `../cadam-web-redesign-20261208/assets/*.webp` 참조 (`[확인함]`)
2. **기아 EV3 `9:16` 풀스크린 20초 실영상 스토리 자산:**
   - HyperFrames 작업 폴더: `/Volumes/NVMe2T/_data/rentailor/work/content-engine/ev3-showroom-story-20261209/` (`index.html`, `hyperframes.json`, `assets/video/c*.mp4` 무자막 공식 클립 10개, `assets/audio/*.mp3`, `[확인함]`)
   - 고화질 마스터(`1080×1920`, `9:16`, 30fps, 20.0초, `15MB`): `/Volumes/NVMe2T/_data/rentailor/work/content-engine/ev3-showroom-story-20261209/renders/ev3-story-1080.mp4` (`critic-submit.js` 감독관 검수 큐 키 `x-20261209054259-keq` 접수 완료, `[확인함]`)
   - 모바일 빠른 탐색용 스트리밍(`720×1280`, `-g 15`, `+faststart`, `-18.2 LUFS` 음량 보정, `3.7MB`): `/Volumes/NVMe2T/_data/shared/media/phone-view/cadam-open-fashion-compare-20261208/assets/ev3-story.mp4` (시안에서 `assets/ev3-story.mp4?v=916`으로 연결, `[확인함]`)
3. **공유 메모리 및 규칙 원본:**
   - `~/.claude/projects/-Users-kim-projects/memory/MEMORY.md` 및 `project_cadam_web_redesign_20261208.md` (`[확인함]`)
   - `~/.claude/projects/-Users-kim-projects/memory/feedback_video_directing.md` · `feedback_video_fast_tempo.md` · `feedback_hide_collected_source_names.md` (`[확인함]`)
   - 실제 사이트 참조 원본(읽기 전용): `~/projects/web-engine/cadam-web/src/app/cars/[slug]/{page.tsx,CarsDetailClient.tsx,CarInsight.tsx,MakerOffers.tsx}`, `src/lib/rentailor/display-price.ts`, `src/data/market-rent-terms.json`, `src/data/car/*.json` (`[확인함]`)

## 4. 이번 세션 완료 흐름과 검수 결과 (`[확인함]`)
1. **10개 차종 실측 가격 교정 (`2026-12-08` `60개월·연 1만km·선납 30%` 기준):**
   - 그랜저 HEV `325,909원` · 쏘렌토 HEV `266,652원` · 카니발 `291,555원` · 팰리세이드 HEV `376,728원` · G80 `466,792원` · GV80 `535,600원` · 싼타페 HEV `304,624원(연 1.5만km 특가)` · EV3 `213,370원` · 모델 Y `455,105원` · 아반떼 HEV `266,185원` (`[확인함]`).
2. **상세 쇼룸 4탭 + 하단 레일 + 2단계 상담 시트 구현:**
   - `트림·컬러`(외장 컬러 칩 실사진 교체, 비기준 트림 월액 숨김, 추천 대상/장단점, 내장 컬러 실내 프리뷰)
   - `비용·절세`(선납 0/20/30% 비교, 법정 취득세·자동차세 계산, 월 예상 연료비/충전비, 보험개발원 26단계 모델등급 바, 전기차 161개 지자체 보조금 바텀시트)
   - `혜택·시세`(12월 제조사 구매혜택 `신차 현금·할부 기준 · 렌트료 별개` 명시, 12개월 판매실적 SVG+원형 포인트 차트, 수집처 이름을 숨긴 연식별 중고 시세 표)
   - `제원·안심`(8칸 핵심 제원, 보증기간, 소비자24 리콜 건수·내역, 세대 변천 계보, 차량별·공통 FAQ)
   - 탭 하단 `비슷한 차와 한눈에 비교` 가로 레일 + `관련 가이드·리포트` 요약 바텀시트 + 상담 시트 내 조건/운전자 연령 `[변경]` 인라인 토글 (`[확인함]`).
3. **모바일 브라우저(`ego-browser`) 실화면 검수 통과:**
   - 인라인 JS 문법 오류 `0건`, `14px` 미만 글자 `0건`, 금지 출처명(다나와·엔카·KB차차차·차즘) `0건`, 이미지 깨짐 `0건` (`[확인함]`).
   - `.phone-viewport`에 `overflow-x: clip` 적용 및 `scrollIntoView` → `heroCarRail.scrollTo` 교체로 모바일 가로 밀림(`scrollLeft: 0`) 원천 차단 (`[확인함]`).
   - EV3 풀스크린 영상 스토리: `390×844` 및 아이폰 사파리 주소창 포함 뷰포트 `390×660` 양쪽에서 영상 영역 `100%` 밀착(`x:0, y:0`) 및 상·하단 플로팅 UI와 영상 내 자막/스펙 카드 간 겹침 `0건` 확인 (`[확인함]`).

## 5. 판단이 바뀐 부분과 추론 근거 (`[확인함]`)
- **스토리 영상 비율·레이아웃 변경 (`4:5` 카드형 → `9:16` 풀스크린 + 반투명 플로팅 HUD):**
  - 당초 `16:9` 원본 클립 해상도 보존과 밝은 `#F7F8FA` 톤 일치를 위해 `1080×1350`(`4:5`) 밝은 카드 중앙에 영상을 배치했으나, 실제 아이폰 사파리 화면에서는 상·하단 브라우저 바까지 겹치며 실제 주행 영상 면적이 작고 답답해 보였음 (`[확인함]`).
  - 이에 `1080×1920`(`9:16`) 세로 전체 화면에 원본 1080p 클립을 채우고 GSAP 수평 패닝(`margin-left: -1707px` + `x` 이동)으로 차체 잘림 없이 역동감을 살렸으며, 영상 내부 자막 안전영역(`top: 292px`, `bottom: 405px`, `left/right: 104px`)을 계산해 짧은 사파리 화면(`390×660`)에서도 플로팅 버튼과 절대 겹치지 않게 해결함 (`[확인함]`).

## 6. 반드시 지킬 비즈니스·디자인 제약 (`[확인함]`)
- **실 사이트 보호:** 사장님 명시 승인 전까지 `~/projects/web-engine/cadam-web` 코드는 절대 수정·배포(push)하지 않는다.
- **확정 디자인 토큰 유지:** 쇼룸·홈 바탕 `#F7F8FA`, 카드 `#FFFFFF`, 서브칸 `#F4F5F7`, 본문 `#111827`, 보조글씨 `#636E7B`, 메인 CTA `#0B4A3A`, 선택 칩 `#EDF7F3`, 1위·선납절감 배지만 샴페인(`#FBF6EA`/`#8A6518`). 전 화면 `14px` 미만 폰트 금지, 흰 배경 차량 사진 `mix-blend-mode: multiply` 유지, `user-scalable=no` 금지 (`[확인함]`). (단, 풀스크린 실영상 스토리 플레이어 `.is-video-mode` 내부만 영상 몰입을 위한 다크 글래스 플로팅 오버레이 사용)
- **도메인 고지 원칙:** 비기준 트림 임의 월 렌트료 계산 금지 · 월 렌트료 `정비 미포함` 표기 · 전기차 `보조금 반영(지역별 상이)` 안내 · 제조사 구매혜택 `신차 현금·할부 구매 기준 · 장기렌트 월 렌트료와 별개` 표기 · 수집처 이름(다나와·엔카·KB차차차·차즘) 노출 금지 · 상담 안내 문구 `"원하실 때만, 고른 시간에 한 번 연락드려요"` 유지 (`[확인함]`).

## 7. 새 세션 첫 행동 지침 (3~4단계)
1. 공유 메모리(`MEMORY.md`, `project_cadam_web_redesign_20261208.md`)와 이 인계서(`~/projects/_meta/handoff/projects/20261209_showroom_phase3_handoff.md`)를 먼저 읽는다.
2. 사장님께서 말씀하시는 다음 진행 방향을 확인한다 (예: ① 폰에서 직접 써보신 뒤 추가 UI·스토리 미세 피드백 반영, ② 나머지 인기 차종 쏘렌토·그랜저·카니발 등도 `9:16` 풀스크린 실영상 스토리로 확대 제작, ③ 데스크톱/태블릿 반응형 레이아웃 설계, ④ 시안 확정 후 실제 `cadam-web` 프로덕션 반영 계획 수립·그릴미 등 — 결정 사항이 여러 개면 반드시 **한 메시지에 번호+추천 답으로 모아서** 질문).
3. 실제 `cadam-web` 코드 수정이나 배포가 포함되는 단계로 넘어갈 때는 작업 전 반드시 사장님 승인과 `cadam-web/CLAUDE.md` 규칙 및 체크포인트 커밋 절차를 지킨다.
4. 화면·영상 변경 후에는 반드시 `ego-browser` 모바일 실화면 검수(+ 새 영상 렌더링 시 `critic-submit.js` 접수) 후 폰뷰 주소로 보고한다.

---

## 환경 및 모델 분담 메모
- 작업 루트: `~/projects` (`/Volumes/NVMe2T/_data` 접근·`ego-browser`·`critic-submit.js`·Supabase `query.py`는 샌드박스 밖 실행 필요)
- 폰뷰 주소: `http://100.64.130.22:8765/cadam-open-fashion-compare-20261208/toss-showroom.html`
- 모델 분담(`WORK_RULES.md` §7.2): 단순 파일·클립 조회는 `finder`(`Model: "flash_lite"`), 계획이 확정된 반복 코드/문서 수정은 `worker`(`Model: "flash"`), 다중 리포 설계·가격/세율/약관·실 사이트 반영·최종 검수는 메인 세션 직접 수행 후 보고에 위임 등급 한 줄 명시.
