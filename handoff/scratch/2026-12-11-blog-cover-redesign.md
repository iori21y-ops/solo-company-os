# 인계서 — 블로그·썸네일 표지 전면 재설계 (2026-12-11)

## 사장님 지시 (12-11)
- "현재 블로그 쪽 표지 제작이 너무 마음에 들지 않아. 검수하고 전체적으로 다 바꾸고 싶어. 안티에게 물어보고 진행해."
- 썸네일·블로그 표지 제작에 **이디어그램 4.6**을 붙인다.

## 지금까지 한 것
- 현재 표지 경로 조사 끝 (코드는 전부 PIL·HTML 템플릿, AI 없음):
  - 네이버 정사각형 `content-engine/brands/rentailor/cover_card.py` (1080×1080, A/B/C 스타일, `add_cover`, 호출 `nr_loop.py:696-699`)
  - WP 대표 이미지 `wp_cover.py` (1200×675, 노란 글자 카드 `draw` / 흰 바탕 차+어두운 띠 `draw_photo`, /info 140% 확대 안전 영역 x171~1028·y96~578, `sync_site_thumb`)
  - 차 사진이 없는 WP 글 `blog_cards.py` (HTML→Playwright 1200×630)
  - 실제 보도사진 대표 이미지 `blog_images.py` (`process_post`)
  - 사이트 가이드 `web-engine/cadam-web/scripts/render-guide-covers.py`
  - 쇼츠·롱폼 썸네일은 `video/` 쪽(HyperFrames·headless Chrome)
  - 규칙: `brands/rentailor/rules/images.md` (:16-39, **:69 AI 차·로고·글자 금지**, :124, :133-138), `rules/deep/cover_card.md`
  - 조사 중 발견: `wp_writer.run_images()`가 `--clean-noncar` 없이 불러서, 차 사진 없는 글에 표지가 안 붙을 수 있음 (미확인)
- 검수 시트: `_data/rentailor/work/gpu-studio/ideogram46/current_covers_sheet.jpg`
  - 문제: 모든 표지가 같은 노란 단색 카드 → 목록에서 구별 안 됨. 흰 바탕 차를 오려 붙여 스티커처럼 보임. 글과 무관한 차. 베이지 HTML 카드는 대비가 약함. 세 코드의 모양이 제각각.
- 안티(Gemini 4 Neon) 의견 요지 — 사장님 확인 전, 아직 결정 아님:
  1. **배경·장면은 이디어그램, 글자·숫자·로고는 코드(HTML/Playwright, Pretendard)로 얹기.** 숫자를 정확히 맞추고, 11분 걸리는 매직 프롬프트를 피하고, 안전 영역을 정밀하게 지키기 위함. 이디어그램이 직접 쓰는 글자는 사람이 검수하는 단발 쇼츠 썸네일에만.
  2. 글 유형 4가지:
     - ① 차종 글: 공식 front34 사진을 매거진 화보 배경으로 편집. 역광 제외.
     - ② 데이터·숫자 글: 차 없이 주제에 맞는 무드 배경.
     - ③ 가이드·팁 글: 공용 무드 배경 6~8종을 미리 만들어 둠.
     - ④ 뉴스 글: 실제 보도사진 우선, 보도사진은 AI 편집 금지.
  3. 브랜드: 딥그린(#0B4A3A·#10201B) 위주, 노란색은 강조에만 10~15%.
  4. GPU 폴백 3단계: 미리 만든 배경(`_data/rentailor/media/cover-scenes/`, 30~40차종×2~3장 + 테마 8종) → 실시간 생성(매직 프롬프트 끔, 90초 제한) → 새 코드 템플릿.
  5. 순서: **시안 10장(4유형 × 네이버·WP 각 1장 + 160px 축소본·140% 크롭본 + 폴백 2장)을 phone-view로 사장님 승인** → images.md :69·:124·§0.1·§7-5 개정 → 배경 미리 만들기 → 세 코드를 렌더러 하나로 합치기 → 5~10편 시범 2주 비교.
  6. images.md :69 개정 문구 제안: "AI로 처음부터 그린 차량·로고·글자·숫자 이미지, 실제 차체를 변형한 이미지는 쓰지 않는다. 단, 표지 용도에 한해 ① 제조사 공식 차량 원본 사진의 차체·로고를 그대로 둔 배경·조명 편집 ② 차·로고·글자가 없는 무드 배경 생성은 허용한다(글자·숫자·로고는 코드로만 얹고, 보도사진은 AI 편집 금지)." — **규칙 변경은 사장님 승인 필요**
  7. 자동 QA: 숫자 대조, 규격·안전 영역 확인, 디스코드 승인 알림에 160px·140% 미리보기 첨부.

## 이디어그램 쓰는 법 (이미 준비됨)
- 폰 메뉴 "Ideogram 4.6 · 사진 편집" 동작 확인 (12-11, 37초).
  - API: `POST http://127.0.0.1:3199/m/make` (`X-GPU-UI: 1`), engine `ideogram-edit`. 사진은 먼저 `/m/photo-upload`로 올린다.
- 글→그림은 아직 폰 메뉴가 없음. 시험 스크립트로만 가능:
  - `cadam/services/gpu-agent/scripts/ideogram46/build_jobs_misc.py` `t2i_graph`
  - `run_test.ps1` (GPU 잠금 사용, 시험용 ComfyUI `D:\comfy-test` :8189)
- 시험 결과·교훈: gpu-agent `docs/directing-lessons.md` §1 (이디어그램 두 항목)

## 다음 할 일
1. 시안 10장 제작 → phone-view 폴더 → 사장님 승인
2. 승인 뒤: images.md 개정 → 배경 미리 만들기 → 렌더러 통합 → 시범 적용

## 주의
- 숫자는 글 자료에서만 가져온다.
- 차를 처음부터 그리지 않는다.
- 수집처 이름(다나와·엔카·KB)은 표지에 쓰지 않는다.
- content-engine에 다른 세션의 미커밋 변경이 있음 (`content_plan.yaml`, `run.py`) — 건드리지 말 것.
