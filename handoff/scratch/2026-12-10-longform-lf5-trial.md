# 인계: 롱폼 LF5 무개입 시범 (2026-12-10 밤)

## 먼저 읽기
- 메모리 `project_auto_status_card_20261210.md` 맨 아래 '12-10 오후 늦게 LF4 뒤 정비' 줄
- 운영 메모 `content-engine/video/docs/roles/longform/auto.md`(12-10 정비 내용 반영됨), `builder.md`
- 안티 8차 답 `_data/rentailor/work/production-gpu-link-20261210/agy-a8.md`
- 영상 교훈 `cadam/services/gpu-agent/docs/directing-lessons.md`

## 끝난 것 (my-shorts push 완료, origin e2ce6bd — 다른 세션 story 커밋 effdcd5·e7fe0b0 함께 올라감)
- LF4 썸네일을 비공개 영상 HQVBSuQjpDY에 붙임(`--thumb LF4`, 폰 보기 longform-LF4-20261210/thumbnail-lf4.jpg)
- 정비 4건 + 안티 보완: 실행 기록 합산 장부·회차 상한 $64·썸네일 제작기 촬영+관문 필수·확정 사항 거르기(owner-confirmed.json, 남은 지시 0이면 멈춤)·숫자 누락은 파서 잡음만 경고(나머지 장면 구간 재받아쓰기)·외장 TMPDIR(run-role.sh)·ffprobe 채택 검사·길이 하한 3분
- LF4 최종 관문 재실행 PASS (`--gates-only LF4 --stage builder`)

## 사장님 결정 (12-10 "전부 승인")
1. LF5 시범은 지금 바로 — 자료 역할이 최신 수집분으로 기준일 고정 (계획 메모의 "12월 중순 스냅숏 뒤"보다 우선)
2. LF5는 LF4와 같은 역할 분리 방식 + 전용 썸네일 (계획 메모의 build_video.py 재사용·0초 썸네일보다 우선)
3. 길이 하한 3분 — 반영·push 완료
4. my-shorts push — 완료

## 다음 할 일
1. 결정 1·2가 자료·작가 역할에 전달되게 한다: LF5 회차 폴더(첫 실행 때 자동 생성)에 `decisions-v1.md`를 먼저 만들어 1·2를 적는다(역할이 계획 메모를 따르지 않게). plans.json은 고치지 않는다(auto 표시는 격주 예약 결정 때).
2. `cd ~/projects/content-engine/video && nohup .venv/bin/python night/longform_auto.py --plan LF5 > logs/longform-auto-lf5-<날짜>.log 2>&1 &` — 사람 개입 0회가 목표. 멈추면 고치지 말고 멈춘 이유·단계·비용을 기록해 보고(개입하면 시범 실패로 기록).
3. 끝나면 완성 카드의 시범 요약 줄(장부 대조·썸네일·거른 지적·관문 경고) + 외장 임시 폴더 사용·정리 여부를 확인해 사장님께 보고 → 격주 예약 켤지 여쭘.
4. 처음 실제로 도는 경로(확인 대상): 외장 TMPDIR 렌더(--workers 기본), 임시 파일 정리, 확정 사항 거르기, 썸네일 제작기 촬영.

## 주의
- 시범 중 gpu-agent 재시작 금지(다른 세션에도). 
- 감독관 프롬프트에 확정 사항 주입은 보류(gpu-agent 수정·재시작 필요).
- cadam 30ab196(judge_b 롱폼)은 아직 미push — 사장님 직접. 로컬 코드로 시범엔 지장 없음.
