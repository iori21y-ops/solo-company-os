# 인계: 인프라 점검 보고서 후속 (2026-12-07)

> 원 보고서: Gemini가 쓴 `infra_maintenance_analysis.md` (12건 + 로드맵 12단계). 12-07 한 세션에서 실측 검증 → 수정 → push·배포까지 끝냄.
> 새 세션은 이 파일과 메모리 `project_infra_report_fixes_20261207.md`를 먼저 읽는다.

## 현재 상태 (12-07 12시 기준, 모두 push 완료)
- 보고서 12건 전부 처리·실측 확인. 틀린 지적 3건(사장님 목소리 폴더 이미 제외, auto-estimate 보호 옵션 있음, stage_eval 75% 불일치는 이미 0%)은 고칠 것 없음.
- 사이트(cadam-web) 배포 확인: 이메일 발송 끔(`EMAIL_ENABLED=1`이면 다시 켜짐), DB 저장 실패 시 디스코드 알림, 개인정보처리방침 v1.8(Resend 삭제).
- ERP 재시작 완료(외장 SSD 경보 EXT_SSD_*, telegram.ts → discord.ts).
- 새 예약 작업 2개 등록·로드: `com.cadam.gpu-off-if-woken`(매일 06:40·10:30·14:30, 월 08:20), `com.cadam.gpu-weekly-check`(월 08:05).
- 공용 라이브러리: 디스코드 재전송 큐 `~/.cache/solo_common/discord_retry.jsonl`, LLM 동시 한도 1시간 쿨다운 `~/.cache/solo_common/llm_cooldown.json`.

## 남은 일 (우선순위 순)
1. **12-08 07시 이후 첫 실작동 확인**
   - `grep wake ~/projects/content-engine/video/logs/shorts-research.log | tail -3` → 04:10에 gpu-agent로 깨웠는지
   - `tail ~/projects/content-engine/video/logs/gpu-off.log` → 06:40 "off ok"(또는 거절 사유)
   - 아침 리포트(08:05)에 외장 SSD 사용률 줄이 나오는지
2. **12-14(월) 08:05 GPU 주간 점검 첫 실행 확인** — `~/projects/_data/rentailor/backups/gpu-server/2026-12-14/summary.md`. 
   - GPU 서버에 `C:\ComfyUI\user\default\workflows`가 없어 워크플로 백업 0개 → 실제 저장 위치 찾아 `cadam/services/gpu-agent/scripts/weekly-check.js`에 반영.
   - `GPU_MemLog` 작업이 12-06 만료 예정인데 아직 돎 → 끌지 사장님께 확인(예약 작업 끄기 = 승인).
3. **위키 챗봇(com.user.secondbrain.wiki-chat) python3 실행기 통일** — 상주 서버라 재시작 필요(승인). 나머지 18개는 12-07 처리.
4. **LLM 쿨다운 처리 확대(선택)** — 지금은 `shorts_scripts.py`만 쿨다운을 "건너뜀"으로 처리. `nr_draft.py`·`deep_weekly.py` 등은 쿨다운 중 실패로 셀 수 있음.
5. **실전 미검증** — 디스코드 재전송 큐·LLM 쿨다운은 흉내 시험만 통과. Linear 한도 오류 문자열 `USAGE_LIMIT_EXCEEDED`가 실제 응답과 같은지 미확인(다음 한도 때 `linear_alert` 로그 확인).
6. **작은 정리**
   - `cadam/docs/infra/jobs/batch4.yaml`의 옛 `com.cadam.gpu-agent "(꺼짐)"` 항목 삭제(gpu-agent.yaml이 덮어써서 화면은 정상).
   - ERP 상태 화면(/health)은 내장 디스크만 표시 — 외장 SSD 줄 추가는 선택.
   - 알림 셸 경로(`notify_discord.sh`)는 HTTP 코드를 안 줘서 설정 오류도 재전송 큐에 쌓였다가 24시간 뒤 버려짐.

## 12-07 오후 후속 처리 (사장님 "전부 ㅇ")
- 1번: 12-08 07:10 이 세션으로 확인 알림 예약(send_later). 12-07 미리 확인 — 새 작업 2개 로드·정상, 10:30 gpu-off "no marker, skip"(설계대로), 04:10은 수정 전이라 옛 wakeonlan.
- 2번 일부: GPU 서버 `GPU_MemLog` 끔(Disabled, gpu-run.js). 기록 D:\gpu-metrics\mem-log.csv(1.6MB·17,325줄) 보존. 워크플로 경로는 12-14 점검 때.
- 3번 끝: wiki-chat plist → `_shared/bin/python3`(같은 3.9.6), 원본 백업 `_data/shared/backups/launchagents/20261207/`, 재로드·200 응답 확인.
- 4번 끝(미push): content-engine 645db11 — nr_draft(wp 대기·종합뉴스·가이드)·deep_weekly(사전 확인+자식 출력 표시) 쿨다운 시 건너뜀. 남은 빈틈: number_block.web_vouch가 쿨다운도 "검색 실패"로 삼킴, 종합뉴스 여러 편 중 뒤 편이 쿨다운이면 자동 재시도 안 됨, deep 자식 출력에 쿨다운 문구가 실제로 찍히는지 미확인.
- 5번: batch4.yaml 옛 항목 삭제(cadam 커밋), notify.py는 스크립트 stderr의 HTTP 코드로 000·429·5xx만 재전송 큐(_shared 커밋), ERP /health 외장 SSD 줄(cadam-erp 830a9d8) — **ERP 반영(`sh scripts/deploy.sh`)은 자동 안전 검사가 막아 사장님 직접**.
- push 완료(12-07): content-engine 645db11·feb9638(web_vouch도 쿨다운 통과) · cadam 135de8d · cadam-erp 830a9d8 · _shared db43368. ERP 화면 반영(deploy.sh)만 사장님 직접.

## 결정 끝난 것 (다시 묻지 않기)
- 옛 `cadam/collect/telegram_clipper/` 폴더: 옛 토큰 `.env`가 있어 AI가 옮길 수 없음 → 그대로 둠(지우려면 사장님 직접). 인프라 지도는 이 폴더를 무시.
- `cadam/docs/ISSUES.md` 남은 열린 이슈 6건: 옛 기록으로 둠. 지금 이슈는 Linear(REN).
- 감독관 검수 복사본(critic/*/fix): 현재 0개, cleanup_logs가 14일 지난 것 개수만 기록(삭제 안 함).

## 새 세션에 붙여넣을 메시지
```
인프라 보고서 후속 이어서. ~/projects/_meta/handoff/20261207_infra_report_followup.md 읽고 '남은 일' 1번(12-08 첫 실작동 확인)부터 확인해서 결과 알려줘. 결정 필요한 건 한 번에 모아서 물어봐.
```
