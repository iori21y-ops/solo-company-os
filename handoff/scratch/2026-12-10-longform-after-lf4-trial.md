# 인계: 롱폼 자동 제작기 — LF4 시범 뒤 정비 (2026-12-10)

## 먼저 읽기
- 메모리 `project_auto_status_card_20261210.md` (맨 아래 '12-10 오후 롱폼' 줄들)
- 운영 메모 `content-engine/video/docs/roles/longform/auto.md`, 역할 지침 `docs/roles/longform/builder.md`
- 안티 답 `_data/rentailor/work/production-gpu-link-20261210/agy-a4~a7.md` (a7 = 정비 우선순위·위험 지적)
- 영상 작업 교훈 `cadam/services/gpu-agent/docs/directing-lessons.md`

## 상태
- LF4 비공개 업로드 완료: https://youtube.com/watch?v=HQVBSuQjpDY (회차 `_data/rentailor/work/content-engine/longform-plans/LF4/`, 최종 `video-paper/renders/lf4.mp4`). 총 약 $47. 공개는 사장님.
- 제작기 결함 12개 고침, my-shorts push 완료(83914e8까지, 다른 세션 story/ 커밋 3개 포함). cadam `30ab196`(judge_b 롱폼)은 미push — 사장님 직접(남의 미push 커밋 섞임).

## 사장님 결정 (12-10 "새 세션에서 계속 추천대로 승인")
1. push: my-shorts 완료. cadam은 사장님 직접.
2. 썸네일: LF4 썸네일 만들기(builder.md 'finish 썸네일' 규칙, `video/CLAUDE.md` 롱폼 썸네일) → 비공개 영상에 붙이기(`pipeline/youtube.py` set_thumbnail_jpg) + 최종 관문(gate_builder)에 썸네일 파일 확인 추가(없으면 업로드 전 멈춤).
3. 후속 정비(이 순서):
   ① 폰 API로 돌린 역할 재실행 비용(.role-*-run.json total_cost_usd)도 단계 예산에 합산 — 한 장부로.
   ② 렌더 임시 폴더를 외장(/Volumes/NVMe2T)으로 — 내장 여유 24GB라 LF4 fix 렌더가 workers 1로 3시간. hyperframes 임시 경로 설정 확인 후 builder.md 렌더 명령에 반영, 끝나면 임시 파일 정리.
   ③ '사장님 확정 사항' 목록 파일(회차별, 예: LF4 각주 '검증' 빼기)을 감독관 자동 고치기 메모(fix 루프 note)에서 거르기 — 확정 사항을 되돌리는 지적은 버림. 가능하면 감독관 프롬프트에도.
   ④ 완성본 받아쓰기 숫자 누락 경고 조건 좁히기(지금: 장면별 통과면 3개 이하 경고, `FULLMIX_MISS_MAX`) → 안티 권고: 장면별 원문 통과 + 파서 잡음(예 '칠십일만'→70)·발음 유사일 때만 경고.
   + 안티 a7 위험 지적 확인: #6 채택은 결과 json success 기준(영상 파일 아님) — 렌더 채택 시엔 ffprobe 길이 검사 추가 검토.
4. 격주 예약(plans.json auto·plist 등록)은 아직 안 함. 3번 끝낸 뒤 LF5를 사람 개입 0회로 1회 시범 → 그 결과 보고 켤지 여쭘.
- 그 뒤 2차 화면(결정함에 롱폼 멈춤 카드·원탭 재개·예산 게이지).

## 주의
- 시범 중 다른 세션이 gpu-agent 재시작 → 실행 중 역할 job 기록이 끊김(01244c3로 채택 가능). 롱폼 실행 중엔 재시작 피하기.
- 역할 AI 허용 목록(run-role.sh) 넓히기는 자동 모드 안전 검사가 막음 → 사장님 승인 받고 하나씩.
- 제작기 상태 파일 `.auto-state.json`은 직접 고치지 않는다.
