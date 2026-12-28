#!/bin/bash
# audit-agent.sh — 시스템 도메인 메타 감사 v1
# 설계 정본: ~/second-brain/wiki/system/감사-에이전트-설계.md
#
# "점검을 점검하는 자"(메타 감사). 개별 점검을 다시 돌리지 않고, 그 흔적(로그·산출물·지도)을
# 읽어 사각(거짓성공·무알림·로그정지·하트비트누락·중복알람·잔재·미커밋)을 매일 자동 포착한다.
#
# 2단계 구조(헬스체크와 동일 패턴):
#   1단계 = 결정론 쉘 판정(A1~A9), 항상 실행 / 2단계 = claude -p sonnet 리포트, 결함 있을 때만.
#
# launchd: com.cadam.audit, 매일 07:30 (헬스체크 07:00·사이트맵스캔 06:00 직후).
# 사용법: audit-agent.sh          (실운영: 디스코드 발송·Linear 이슈·상태기록 수행)
#         audit-agent.sh --dry-run (검증: 수집·판정·발송예정문구만 출력, 무발송·무이슈·무상태기록)

export LANG=en_US.UTF-8
HOME="${HOME:-/Users/kim}"

DRY_RUN=false
[ "$1" = "--dry-run" ] && DRY_RUN=true

TS=$(date '+%Y-%m-%d %H:%M:%S')
TODAY=$(date '+%Y-%m-%d')
HOUR=$(date '+%H')
NOW=$(date +%s)
UIDN=$(id -u)

AUDIT_DIR="$HOME/projects/_meta/audit"
LOG="$AUDIT_DIR/audit.log"
STREAK="$AUDIT_DIR/audit-streak.txt"   # A1: "label count" (연속 실패 카운트)
[ "$DRY_RUN" = false ] && mkdir -p "$AUDIT_DIR"

# ── 판정 노브(열린 결정 확정값) ─────────────────────────────
A1_STREAK_N=2       # A1: 예약잡 연속 실패 N회 이상이면 구조적 결함(외부 1회 장애 제외)
A4_CADENCE_MULT=15  # A4: mtime 정지 임계 = 주기 × 1.5 (정수연산 위해 ×10 스케일: 15/10)
A6_DUP_MAX=1        # A6: 동일 잡 하루 발신 이 값 초과(≥2)면 중복 의심

# 결함 누적: 한 줄 = "CODE|SEV|target|설명"
FINDINGS=""
add_finding(){ FINDINGS="${FINDINGS}$1"$'\n'; }

# ══════════════════════════════════════════════════════════════
# A1. 죽은 잡 탐지 — KeepAlive 상주 PID 없음(즉시) + 예약잡 연속 실패 N회
# ══════════════════════════════════════════════════════════════
# Coverage comes from the plists themselves (audit_jobs.py, 2026-11-13): every loaded job of ours —
# resident without process, scheduled job failing STREAK_N audits in a row (SIGTERM counts for scheduled jobs),
# and log age > 2 x schedule period (A4). Replaces the hand-written RESIDENT/SCHEDULED/check_frozen lists.
JOB_ARGS=(--streak "$STREAK"); [ "$DRY_RUN" = true ] && JOB_ARGS+=(--dry-run)
JOB_FINDINGS=$(/usr/bin/python3 "$HOME/projects/_meta/scripts/audit_jobs.py" "${JOB_ARGS[@]}" 2>&1)
# "REPEAT|..." = already reported, not run again since: Linear only, no second Discord message (2026-12-23)
REPEATS=""
while IFS= read -r f; do
  case "$f" in
    "") ;;
    "REPEAT|"*) REPEATS="${REPEATS}${f#REPEAT|}"$'\n' ;;
    *) add_finding "$f" ;;
  esac
done <<< "$JOB_FINDINGS"

# ══════════════════════════════════════════════════════════════
# A2. 거짓성공 탐지 — 성공 문자열 O 그러나 산출물 없음/mtime 안바뀜
# ══════════════════════════════════════════════════════════════
# 잡별 성공 기준선(성공 문자열 + 기대 산출물). 산출물 mtime이 오늘이 아니면 거짓성공.
# 형식: label|로그경로|성공정규식|산출물경로(mtime 오늘이어야)
mtime_epoch(){ [ -e "$1" ] && stat -f %m "$1" 2>/dev/null || echo 0; }
is_today(){ [ "$(date -r "$1" '+%Y-%m-%d' 2>/dev/null)" = "$TODAY" ]; }
check_false_success(){
  local label="$1" log="$2" ok_re="$3" artifact="$4"
  [ -f "$log" ] || return 0
  # 오늘 로그에 성공 문자열이 있는지(없으면 A2 대상 아님 — A1/A4가 다룸)
  # 2026-12-06: only today's lines count (both `date` default "Sun Dec  6 … 2026" and ISO "2026-12-06" stamps);
  #   before, an old success line plus a missing today folder raised a misleading A2.
  local today_c; today_c="$(LC_ALL=C date '+%a %b %e')"
  if tail -60 "$log" 2>/dev/null | grep -F -e "$today_c" -e "$TODAY" | grep -Eq "$ok_re"; then
    if [ -n "$artifact" ] && [ -e "$artifact" ]; then
      if ! is_today "$artifact"; then
        add_finding "A2|high|$label|로그엔 성공인데 산출물 mtime이 오늘 아님($(date -r "$artifact" '+%m-%d %H:%M' 2>/dev/null)) — 거짓성공 의심"
      fi
    elif [ -n "$artifact" ]; then
      add_finding "A2|high|$label|로그엔 성공인데 기대 산출물 없음($artifact) — 거짓성공 의심"
    fi
  fi
}
BK="$HOME/projects/_data/rentailor/backups/auto/$TODAY"   # data warehouse (was cadam/backups)
check_false_success "backup-cadam" "$HOME/projects/_data/rentailor/backups/auto/backup.log" "백업 완료|백업 성공" "$BK"
# 2026-12-07: guardrail jobs always exit 0 by design so they never block publishing; catch silent failures/crashes via A2.
GR_DIR="$HOME/projects/_data/rentailor/work/guardrail-test"
if [ "$HOUR" -ge 7 ]; then
  check_false_success "com.cadam.guardrail-report" "$HOME/projects/cadam/logs/guardrail-report.log" "wrote " "$GR_DIR/go_live_report.md"
  check_false_success "com.cadam.guardrail-board" "$HOME/projects/cadam/logs/guardrail-board.log" "^sent$" "$GR_DIR/board_latest.md"
  if [ -f "$HOME/projects/cadam/logs/guardrail-board.log" ] && tail -40 "$HOME/projects/cadam/logs/guardrail-board.log" 2>/dev/null | grep -F -e "$(LC_ALL=C date '+%a %b %e')" -e "$TODAY" -e "send FAILED" -e "[guardrail_board] crashed:" | grep -Eq "send FAILED|\[guardrail_board\] crashed:"; then
    if ! is_today "$GR_DIR/board_latest.md" || tail -5 "$HOME/projects/cadam/logs/guardrail-board.log" 2>/dev/null | grep -Eq "send FAILED|\[guardrail_board\] crashed:"; then
      add_finding "A2|high|com.cadam.guardrail-board|안전망 결재판 디스코드 발송 실패 또는 예외 종료 흔적(exit 0으로 가려짐)"
    fi
  fi
fi
if [ -f "$GR_DIR/shadow/$TODAY.jsonl" ]; then
  for gr_item in "guardrail_board:run" "judge_b:run"; do
    if grep -Fq "\"item\": \"$gr_item\"" "$GR_DIR/shadow/$TODAY.jsonl" 2>/dev/null; then
      add_finding "A2|high|com.cadam.${gr_item%:run}|오늘 안전망 작업($gr_item) 자체 실행 예외(unverified) 기록됨 — 로그 확인 필요"
    fi
  done
fi
# 주의(v1 한계): secondbrain.ingest 는 "처리할 파일 없음"도 정상 완료라 산출물 mtime 기준선이 불안정.
#   → ingest 는 A2에서 제외하고, "아예 안 돌았는지"는 A4(로그 정지)가 대신 커버한다. (성공기준선은 v2 과제)

# ══════════════════════════════════════════════════════════════
# A3. 무알림(silent) 탐지 — 잡 실패(exit≠0)인데 스크립트에 알림 발신 코드 없음
# ══════════════════════════════════════════════════════════════
# 형식: label|스크립트경로 — 종료코드≠0인데 스크립트가 notify_discord/tg_notify 미보유면 무알림 사각
check_silent(){
  local label="$1" script="$2"
  local st; st=$(launchctl list 2>/dev/null | awk -v l="$label" '$3==l{print $2}')
  [ -z "$st" ] && return 0
  [ "$st" = "0" ] || [ "$st" = "-15" ] || [ "$st" = "143" ] && return 0
  if [ -f "$script" ] && ! grep -Eq "notify_discord|tg_notify|sendDiscord|discord.com/api|notify_failure|from lib.notify|from .notify|lib.section7" "$script"; then
    add_finding "A3|med|$label|잡 실패(종료코드 $st)인데 스크립트에 알림 발신 경로 없음 — 무알림 사각"
  fi
}
check_silent "com.rentailor.recall-collect" "$HOME/projects/cadam/collect/recall/recall_collect.py"
check_silent "com.cadam.encar-crawler-v2" "$HOME/projects/cadam/collect/crawl/scrape_encar.py"

# ══════════════════════════════════════════════════════════════
# A5. 하트비트 누락 — 당일 헬스체크 하트비트(heartbeat/ALL OK) 흔적 없음
# ══════════════════════════════════════════════════════════════
HC_LOG="$HOME/projects/_meta/logs/health-check.log"
if [ "$HOUR" -ge 7 ]; then   # 헬스체크는 07:00 실행 → 감사 07:30부터 판정 (HOUR>=7)
  if [ -f "$HC_LOG" ] && grep -q "^\[$TODAY" "$HC_LOG" 2>/dev/null; then
    if ! grep -E "^\[$TODAY.*(heartbeat sent|ALL OK)" "$HC_LOG" >/dev/null 2>&1; then
      add_finding "A5|high|health-check|당일 헬스체크 기록은 있으나 하트비트/ALL OK 신호 없음"
    fi
  else
    add_finding "A5|high|health-check|당일($TODAY) 헬스체크 실행 흔적 없음 — 헬스체크 또는 알림 파이프라인 사망 의심"
  fi
fi

# ══════════════════════════════════════════════════════════════
# A6. 중복 알람 — 동일 잡 하루 발신 횟수 임계 초과
# ══════════════════════════════════════════════════════════════
DR_LOG="$HOME/projects/cadam/logs/daily_report.log"
if [ -f "$DR_LOG" ]; then
  # daily_report.log 는 "요일 월 일 HH:MM:SS ... 전송 완료" 형식 → 어제 발신 수 카운트
  # (일일 리포트는 08:05 실행, 감사는 07:30 → 당일분은 항상 0이라 어제분을 센다)
  DR_CNT=$(grep "$(date -v-1d '+%b %e')" "$DR_LOG" 2>/dev/null | grep -c "전송 완료"); DR_CNT=${DR_CNT:-0}
  if [ "$DR_CNT" -gt "$A6_DUP_MAX" ]; then
    add_finding "A6|low|daily-report|어제 리포트 ${DR_CNT}회 발신(임계 ${A6_DUP_MAX} 초과) — 중복/수동재실행 의심"
  fi
fi

# ══════════════════════════════════════════════════════════════
# A7. 잔재 파일 — .bak plist 잔존 (주 1회: 월요일에만 판정)
# ══════════════════════════════════════════════════════════════
if [ "$(date '+%u')" = "1" ]; then
  BAK_CNT=$(ls -1 "$HOME/Library/LaunchAgents/" 2>/dev/null | grep -c "\.bak"); BAK_CNT=${BAK_CNT:-0}
  if [ "$BAK_CNT" -gt 0 ]; then
    add_finding "A7|low|LaunchAgents|.bak plist 잔재 ${BAK_CNT}개 — 정리 필요"
  fi
fi

# ══════════════════════════════════════════════════════════════
# A8. 지도 노드 이상 — 인프라 스캔 결과 문제 노드 + 라우트 급변
# ══════════════════════════════════════════════════════════════
INFRA_JSON="$HOME/projects/_meta/sitemap/scan-infra-latest.json"
if [ -f "$INFRA_JSON" ]; then
  # summary에 strict 문제 수가 있으면 표기(설계상 판정 로직은 scan-map.js가 산출)
  PROB=$(msg="$INFRA_JSON" /usr/bin/python3 -c '
import json,os,sys
try:
    d=json.load(open(os.environ["msg"]))
except Exception:
    print(""); sys.exit()
s=d.get("summary",{})
probs=[n for n in d.get("nodes",[]) if str(n.get("judge",""))=="alert" and str(n.get("status","")) not in ("up","loaded","ok","n/a")]
print(len(probs))
' 2>/dev/null)
  if [ -n "$PROB" ] && [ "$PROB" -gt 0 ] 2>/dev/null; then
    add_finding "A8|med|sitemap-infra|인프라 지도 alert 노드 ${PROB}개 — 상태 이상"
  fi
fi
# 라우트 급변: 오늘 diff의 added+removed 합이 임계(30) 초과면 비정상 배포/삭제 의심
DIFF_JSON="$HOME/projects/_meta/sitemap/scan-diff-$(date '+%Y%m%d').json"
if [ -f "$DIFF_JSON" ]; then
  CHG=$(msg="$DIFF_JSON" /usr/bin/python3 -c 'import json,os;d=json.load(open(os.environ["msg"]));print(len(d.get("added",[]))+len(d.get("removed",[])))' 2>/dev/null)
  if [ -n "$CHG" ] && [ "$CHG" -gt 30 ] 2>/dev/null; then
    add_finding "A8|low|sitemap-route|오늘 라우트 변경 ${CHG}건(임계 30 초과) — 대량 배포/삭제 확인"
  fi
fi

# ══════════════════════════════════════════════════════════════
# A9. 미커밋 산출물 누적 (주 1회: 월요일) — 리마인드용, 알람 아님
# ══════════════════════════════════════════════════════════════
if [ "$(date '+%u')" = "1" ]; then
  UNCOMMITTED=$(git -C "$HOME/projects/_meta" status --short 2>/dev/null | grep -vc "^$"); UNCOMMITTED=${UNCOMMITTED:-0}
  if [ "$UNCOMMITTED" -gt 15 ]; then
    add_finding "A9|low|_meta|미커밋/미추적 파일 ${UNCOMMITTED}개 누적 — 커밋 여부 검토(리마인드)"
  fi
fi

# ══════════════════════════════════════════════════════════════
# 결과 처리
# ══════════════════════════════════════════════════════════════
FINDINGS=$(printf '%s' "$FINDINGS" | grep -v '^$' || true)
FCOUNT=$(printf '%s\n' "$FINDINGS" | grep -c '|'); FCOUNT=${FCOUNT:-0}
REPEATS=$(printf '%s' "$REPEATS" | grep -v '^$' || true)
RCOUNT=$(printf '%s\n' "$REPEATS" | grep -c '|'); RCOUNT=${RCOUNT:-0}


# 채널·토큰
SECRETS="$HOME/.cadam-secrets/secrets.env"

# ── 2단계: 요약 리포트 문구 작성 (결함 있으면 claude, 없으면 정형문) ──
if [ "$FCOUNT" -eq 0 ] && [ "$RCOUNT" -gt 0 ]; then
  SUMMARY="🔎 [감사] ⚠️ 새 결함 없음 · 이미 알린 실패 ${RCOUNT}건은 재실행 대기 — $TS"
elif [ "$FCOUNT" -eq 0 ]; then
  SUMMARY="🔎 [감사] 이상 없음 (A1~A9 통과) — $TS"
else
  # 결함 목록 텍스트
  FLIST=$(printf '%s\n' "$FINDINGS" | awk -F'|' '{printf "  [%s/%s] %s: %s\n",$1,$2,$3,$4}')
  CLAUDE_BIN="/Users/kim/.local/bin/claude"
  # Long-lived token for headless `claude -p` (avoids shared OAuth refresh races, 2026-10-26)
  [ -s "$HOME/.cadam-secrets/claude_oauth_token" ] && export CLAUDE_CODE_OAUTH_TOKEN="$(tr -d '[:space:]' < "$HOME/.cadam-secrets/claude_oauth_token")"  # new token file (2026-12-13; old claude-token.env revoked)
  ANALYSIS=""
  if [ "$DRY_RUN" = false ] && [ -x "$CLAUDE_BIN" ]; then
    PROMPT="너는 1인 기업 서버 감사팀장이다. 아래 시스템 감사 결함을 대표에게 보고하는 형식으로 2000자 이내 한국어로 요약하라. 형식: 한줄 종합판단(심각도) → 항목별(무엇을 놓쳤나→영향→권고). 결함마다 대상 이름을 목록에 적힌 그대로 쓰고 하나도 빼지 마라. 목록에 없는 원인·숫자는 쓰지 말고, 원인이 안 적혀 있으면 '원인 미확인'과 확인할 곳을 적어라. 감사 시각 $TS.
결함 목록:
$FLIST"
    ANALYSIS=$(printf '%s' "$PROMPT" | PYTHONPATH="$HOME/projects/_shared" /usr/bin/python3 -B -m solo_common.claude | sed 's/\x1b\[[0-9;]*m//g')
    # A summary that drops a finding is worse than the plain list: every target name must be in it
    while IFS='|' read -r _ _ target _; do
      [ -n "$target" ] && [[ "$ANALYSIS" != *"$target"* ]] && { ANALYSIS=""; break; }
    done <<< "$FINDINGS"
  fi
  if [ -n "$ANALYSIS" ]; then
    SUMMARY="🔎 [감사] 결함 ${FCOUNT}건 — $TS"$'\n'"$ANALYSIS"
  else
    SUMMARY="🔎 [감사] 결함 ${FCOUNT}건 감지 — $TS"$'\n'"$FLIST"
  fi
fi

# ── dry-run: 출력만 ──
if [ "$DRY_RUN" = true ]; then
  echo "════════ 감사 에이전트 DRY-RUN ($TS) ════════"
  echo "[1단계 결정론 판정] 결함 ${FCOUNT}건"
  if [ "$FCOUNT" -gt 0 ]; then printf '%s\n' "$FINDINGS" | awk -F'|' '{printf "  - [%s/%s] %s: %s\n",$1,$2,$3,$4}'; else echo "  (없음 — A1~A9 통과)"; fi
  echo
  echo "[이미 알린 실패(디스코드 재발송 안 함)] ${RCOUNT}건"
  [ "$RCOUNT" -gt 0 ] && printf '%s\n' "$REPEATS" | awk -F'|' '{printf "  - [%s/%s] %s: %s\n",$1,$2,$3,$4}'
  echo
  echo "[#시스템알림 발송 예정 문구]"
  echo "----------------------------------------"
  printf '%s\n' "$SUMMARY"
  echo "----------------------------------------"
  echo
  echo "[Linear 이슈 등록 대상(A1~A5, A10)]"
  printf '%s\n' "$FINDINGS" | grep -E '^A([1-5]|10)\|' | awk -F'|' '{printf "  [감사 %s] %s — %s\n",$1,$3,$4}'
  echo
  echo "[검증] dry-run: 실발송·카드생성·상태기록 모두 생략됨"
  exit 0
fi

# ── 실운영: 상태기록 + 요약발송 + 카드생성 ──
# (A1 streak is written by audit_jobs.py)
# Findings → Discord now. No findings → stamp only; the 09:00 daily report shows it ("야간 작업") and
# marks ❌ when the stamp is missing or stale, so it still works as the audit heartbeat (2026-11-16)
source "$SECRETS" 2>/dev/null
if [ "$FCOUNT" -gt 0 ]; then
  source "$HOME/.cadam-secrets/notify_discord.sh"
  notify_discord "$SUMMARY"
fi
printf '%s\n' "$SUMMARY" | head -1 | sed 's/^🔎 \[감사\] //' > "$HOME/projects/cadam/logs/nightly_ok_audit.txt"

# Linear: one issue per actionable finding; closed automatically once the finding disappears (never blocks the audit)
# (already-reported failures are included, otherwise their issue would close while the job is still failing)
printf '%s\n%s\n' "$FINDINGS" "$REPEATS" | /usr/bin/python3 -c '
import json, sys
items = []
for line in sys.stdin:
    p = line.rstrip("\n").split("|", 3)
    if len(p) == 4 and p[0] in ("A1", "A2", "A3", "A4", "A5", "A10"):
        # REN-244 #13: one issue per job (p[2] = launchd label) — join an open job-tagged `data:` issue or a legacy `launchd:`/`audit:` one
        items.append({"key": f"audit:{p[0]}:{p[2]}", "job": p[2], "merge": True,
                      "aliases": [f"launchd:{p[2]}"] + [f"audit:A{n}:{p[2]}" for n in (1, 2, 3, 4, 5, 10)],
                      "title": f"[감사 {p[0]}] {p[2]}",
                      "body": f"일일 감사(audit-agent.sh, 매일 07:30)에서 발견: {p[3]}"})
print(json.dumps(items, ensure_ascii=False))
' | /usr/bin/python3 "$HOME/projects/_shared/solo_common/linear_alert.py" sync "audit:" >> "$LOG" 2>&1 || true

echo "[$TS] audit done — findings=$FCOUNT repeats=$RCOUNT" >> "$LOG"
