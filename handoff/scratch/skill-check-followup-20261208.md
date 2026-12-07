# 스킬 점검 후속 — 새 세션 인계 (2026-12-08)

> 새 세션에 아래 "붙여넣을 메시지"를 그대로 붙여넣는다. 배경: 메모리 `project_skill_check_rollout`, 결정표 `~/projects/_data/shared/work/skill-check/decisions-20261208.md`, 보고서 6개의 '최종 적용 결과' 칸.

## 이미 끝난 것 (12-08)
- 결정표 7단계 전부 적용·시험, 보고서마다 최종 결과 칸.
- gpu-agent 재시작 완료(PID 94450, :3199 응답 정상) → viaSonnet 새 방식 반영됨.
- push 완료: _shared 187df02 · _meta fbb535e(+다른 세션 db4e7eb 함께) · content-engine 72c8ae4 · my-shorts 8e9b9e3 · gpu-agent b325672 · cadam-erp 42b54e0 · cadam-doc 8de4d43(노션 동기화 실행됨).
- cadam-erp는 push만 했고 deploy.sh는 안 돌림 — 바뀐 것이 빌드 안전장치·문서뿐이라 반영(재시작) 필요 없음.

## 남은 일 (순서대로)
1. **cadam-web push(=즉시 배포)** — 8278d508(문서·.gitignore) + 다른 세션 UI 개편 b648b8a2(12-08 01:55)가 함께 올라감. 먼저 사장님께 UI 개편 확인 여부를 묻고 → `git pull --rebase origin main` → `npm run build` 통과 → push → `npx vercel ls`. 빌드를 새로 안 하면 push 훅이 막는다(정상).
2. **비밀값 교체(사장님 승인 끝)** — 12-08 세션 기록에 찍힌 2개.
   - WP 앱 비밀번호: 사장님이 WP 관리자 → 사용자 → 프로필 → 애플리케이션 비밀번호에서 옛 것 폐기·새로 발급 → 새 값을 쓰는 `.env`(cadam/core/config/.env 등 `WP_APP_PASSWORD` 쓰는 곳 — 이름만 grep, 값 출력 금지)에 사장님이 넣거나 승인 받고 수정(.env 수정은 이제 묻기 규칙).
   - 텔레그램 봇 토큰: 사장님이 BotFather `/revoke` → 새 토큰 → 같은 방식으로 .env 갱신. 쓰는 곳이 아직 있는지 먼저 확인(이름만 grep).
   - 교체 뒤 해당 작업 1회 정상 동작 확인.
3. **남은 자동 claude -p 호출 좁히기** (E1과 같은 기준: `--tools` + `--permission-mode dontAsk` + `--strict-mcp-config`, Read 쓰면 `--tools Read`+`--add-dir`, 호출처별 실제 1건 시험)
   - cadam `collect/api-hub/domestic/rental-industry/fetch_rental_industry.py` 319·365줄 (opus, Read로 그림 조각 읽기)
   - cadam `check/monitoring/linear_diagnose.py` 149줄·`linear_approval.py` 447줄 (30·40턴 — 지금 어떤 도구를 쓰는지 transcript로 먼저 확인, 진단에 Bash가 필요하면 허용 목록으로 좁힘)
   - `content-engine/video/docs/roles/longform/run-role.sh` (이미 dontAsk, `--tools`만 빠짐 — allowedTools와 같은 도구 목록으로)
   - football-blog 리포 직접 호출 7곳 — 운영 보류 중이라 재개 때 함께(지금은 기록만 해도 됨)
   - 도구 확인: `python3 ~/projects/_meta/skills/14-skill-check/scripts/inventory.py <폴더>`가 빠진 호출을 file:line으로 보여 줌
4. **사장님 확인**: 폰 :3199 쇼츠 버튼 1회(재시작·스킬 보관 뒤 정상인지).
5. **12-15경**: `~/projects/_archive/20261208-video-skills` 비울지 사장님께 확인(MOVED.txt).

## 주의
- 전역 설정(`~/.claude/settings.json`·`hooks/**`) 수정은 이제 묻는다(G7). `.env` 읽기·수정도 묻는다.
- `_data`는 외장 디스크 심볼릭 링크 → `~/projects/...` 경로 규칙이 안 걸림, 외장 경로 규칙 따로 있음.
- 비밀 파일은 diff·cat·sed로 열지 않는다(12-08 가리기 실패로 찍힘). 확인은 `grep -c` 개수만.

## 붙여넣을 메시지
```
스킬 점검 후속: ~/projects/_meta/handoff/scratch/skill-check-followup-20261208.md 읽고 '남은 일' 순서대로 진행. 1번 cadam-web push는 UI 개편(b648b8a2) 확인 먼저 물어보고, 2번 비밀값 교체는 내가 할 단계와 네가 할 단계를 나눠 안내, 3번은 호출처마다 실제 1건 시험 후 커밋(push는 승인 후).
```
