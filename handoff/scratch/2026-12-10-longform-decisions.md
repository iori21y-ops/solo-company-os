# 인계: 롱폼 자동 제작 결정 8건 → 1회 시범 (2026-12-10)

## 이어받기 전 읽기
- 메모리 `project_auto_status_card_20261210.md` (GPU 폰 화면 1차 = 4탭·결정함 완료·재시작·push 끝)
- 이전 인계서 `2026-12-10-gpu-screen-automation.md` (사장님 결정 5: 화면 1차 뒤 롱폼 결정 8건 한 번에 여쭘 → 1회 시범)

## 할 일
1. 롱폼 결정 8건 목록 만들기 — 문서에 정리된 목록 없음. 아래에서 모은다:
   - `content-engine/video/night/longform_auto.py` (관문·예산·재개 상태·카드·비공개 업로드)
   - `content-engine/video/docs/roles/longform/auto.md`
   - LF4 `questions.md` (롱폼 계획 폴더 `_data/rentailor/work/content-engine/longform-plans/LF4/`)
   - plist 사본 `night/com.cadam.longform-auto.plist` (월 01:00, 아직 등록 안 됨), plans.json에 auto 없음
2. 결정 8건을 메시지 하나에 번호+추천 답으로 여쭘 (결정 모아 묻기 규칙).
3. 답 받으면 1회 시범(실주행 0회 상태). 진행 중 개선안은 안티에게도 물음:
   `agy -p "도구·명령을 쓰지 말고 아래 글만 읽고 답하세요. …"` (헤드리스에서 명령 권한이 거부되므로 이 문구 필수), 질문·답 파일은 `_data/rentailor/work/production-gpu-link-20261210/`.
4. 2차 화면(롱폼 실주행 뒤): 결정함에 롱폼 질문·멈춤 카드+원탭 재개, 단계 예산 게이지. '못 돌림' 판정엔 [고치기] 대신 [검사 다시] 버튼.

## 상태 메모
- 쇼츠 33 공개 대기, 35는 음성 대조 오탐 1건만 남음 → 사장님이 폰 결정함에서 처리(버튼 실사용 미검증).
- 재시작은 승인 대상(launchd-restart 미리보기), push는 이번엔 사장님 승인으로 Claude가 함.
