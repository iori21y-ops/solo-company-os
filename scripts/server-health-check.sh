#!/bin/bash
# 서버 자동 점검 스크립트 — 문제 있을 때만 디스코드 알림
# 실행: launchd 매일 07:00
# Long-lived token for headless `claude -p` (avoids shared OAuth refresh races, 2026-10-26)
[ -s "$HOME/.cadam-secrets/claude_oauth_token" ] && export CLAUDE_CODE_OAUTH_TOKEN="$(tr -d '[:space:]' < "$HOME/.cadam-secrets/claude_oauth_token")"  # new token file (2026-12-13; old claude-token.env revoked)

LOG_FILE="$HOME/projects/_meta/logs/health-check.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
PROBLEMS=""

# --- 1. 디스크 용량 (내장 / 90% 이상 경고) ---
DISK_USAGE=$(df -H / | awk 'NR==2 {gsub(/%/,""); print $5}')
if [ "$DISK_USAGE" -ge 90 ]; then
  PROBLEMS="${PROBLEMS}🔴 디스크 ${DISK_USAGE}% 사용 중\n　→ 로그·캐시 정리 필요\n"
fi

# --- 1-2. 외장 SSD (/Volumes/NVMe2T) — _data 심볼릭 링크 대상 (2026-12-05~) ---
if ! /sbin/mount | grep -q " on /Volumes/NVMe2T "; then
  PROBLEMS="${PROBLEMS}🔴 외장 SSD(/Volumes/NVMe2T) 연결 끊김 — 데이터 창고(_data) 전체 멈춤\n　→ 케이블·마운트 확인\n"
else
  EXT_USAGE=$(df -H /Volumes/NVMe2T | awk 'NR==2 {gsub(/%/,""); print $5}')
  if [ -n "$EXT_USAGE" ] && [ "$EXT_USAGE" -ge 90 ]; then
    PROBLEMS="${PROBLEMS}🔴 외장 SSD ${EXT_USAGE}% 사용 중\n　→ 로그·캐시·옛 백업 정리 필요\n"
  elif [ -n "$EXT_USAGE" ] && [ "$EXT_USAGE" -ge 80 ]; then
    PROBLEMS="${PROBLEMS}🟡 외장 SSD ${EXT_USAGE}% 사용 중\n　→ 로그·캐시·옛 백업 정리 권장\n"
  fi
fi

# --- 2. 메모리 사용률 (90% 이상 경고) ---
MEM_PRESSURE=$(memory_pressure 2>/dev/null | grep "System-wide memory free percentage" | awk '{print $NF}' | tr -d '%')
if [ -n "$MEM_PRESSURE" ] && [ "$MEM_PRESSURE" -le 10 ]; then
  PROBLEMS="${PROBLEMS}🔴 메모리 여유 ${MEM_PRESSURE}%만 남음\n　→ 불필요 프로세스 종료 또는 Ollama 모델 언로드 필요\n"
fi

# --- 3·4. claude-broker / OpenClaw checks removed 2026-11-13 (agent system retired, services disabled) ---

# --- 5. n8n checks removed 2026-11-13 (n8n retired 2026-11-10) ---

# --- 6. Ollama ---
if ! pgrep -f "ollama" > /dev/null 2>&1; then
  PROBLEMS="${PROBLEMS}🟡 Ollama 프로세스 없음\n　→ 복구: ollama serve &\n"
fi

# --- 7. Tailscale 연결 ---
TS_STATUS=$(tailscale status 2>/dev/null | head -1)
if [ $? -ne 0 ] || echo "$TS_STATUS" | grep -qi "stopped\|logged out"; then
  PROBLEMS="${PROBLEMS}🔴 Tailscale 연결 끊김\n　→ 복구: tailscale up\n"
fi

# --- 8-1. 월간 가격크롤러 수집 성공 검증 (매월 2~3일에만) ---
#   [2026-06-02 A안] 9722는 매월 1일 1회 실행 후 종료되는 배치 작업이므로 상시 포트 감시 제외.
#   대신 '이번 달 수집이 성공했는지'를 1일 다음(2~3일)에만 1회 검증한다.
DOM=$(date '+%d')
if [ "$DOM" = "02" ] || [ "$DOM" = "03" ]; then
  CRAWLER_LOG="$HOME/projects/cadam/collect/price_crawler/crawler.log"
  THIS_MONTH=$(date '+%Y-%m')
  if [ ! -f "$CRAWLER_LOG" ]; then
    PROBLEMS="${PROBLEMS}🔴 가격크롤러 로그 없음 (이번 달 수집 미실행 의심)\n　→ 수동 실행: bash ~/projects/cadam/collect/price_crawler/run_monthly.sh\n"
  else
    LOG_MONTH=$(date -r "$CRAWLER_LOG" '+%Y-%m')
    if [ "$LOG_MONTH" != "$THIS_MONTH" ] || ! tail -5 "$CRAWLER_LOG" | grep -q "월간 가격표 수집 끝"; then
      PROBLEMS="${PROBLEMS}🔴 이번 달(${THIS_MONTH}) 가격크롤러 월간 수집 실패/누락\n　→ 수동 실행: bash ~/projects/cadam/collect/price_crawler/run_monthly.sh\n"
    fi
  fi
fi

# --- 9. LaunchAgent 상태 ---
# com.cadam.discord-clipper removed 2026-12-23 (job turned off, channel gone)
for AGENT in com.cadam.audit; do
  if ! launchctl list 2>/dev/null | grep -q "$AGENT"; then
    PROBLEMS="${PROBLEMS}🔴 LaunchAgent ${AGENT} 미로드\n　→ 복구: launchctl load ~/Library/LaunchAgents/${AGENT}.plist\n"
  fi
done

# --- 10. broker log check removed 2026-11-13 (broker retired) ---

# --- 11. rentailor.co.kr 접근 ---
HTTP_CODE=$(curl -sL -o /dev/null -w '%{http_code}' --max-time 10 https://rentailor.co.kr 2>/dev/null)
if [ "$HTTP_CODE" != "200" ]; then
  PROBLEMS="${PROBLEMS}🔴 rentailor.co.kr 응답 ${HTTP_CODE}\n　→ Vercel 대시보드 확인: https://vercel.com/dashboard\n"
fi

# --- 13. 로그 파일 크기 (100MB 이상 경고) ---
LARGE_LOGS=$(find "$HOME/projects/_meta" "$HOME/projects/cadam/logs" "$HOME/projects/cadam/services/gpu-agent/logs" "$HOME/projects/content-engine/logs" "$HOME/projects/content-engine/video/logs" -name "*.log" -size +100M 2>/dev/null)
if [ -n "$LARGE_LOGS" ]; then
  PROBLEMS="${PROBLEMS}🟡 100MB 초과 로그 파일 발견\n　→ 확인: find ~/projects/_meta ~/projects/cadam/logs ~/projects/cadam/services/gpu-agent/logs ~/projects/content-engine/logs ~/projects/content-engine/video/logs -name '*.log' -size +100M\n"
fi

# --- 결과 처리 ---
RESULTS_FILE="$HOME/projects/_meta/logs/health-check-latest.txt"
FIXES_FILE="$HOME/projects/_meta/logs/health-check-fixes.sh"

if [ -n "$PROBLEMS" ]; then
  # 1) 원시 데이터 저장
  echo -e "TIMESTAMP=$TIMESTAMP\n\n$PROBLEMS" > "$RESULTS_FILE"

  # 2) 복구 명령어만 별도 저장 (승인 시 실행용)
  echo -e "$PROBLEMS" | grep "→ 복구:" | sed 's/.*→ 복구: //' > "$FIXES_FILE"

  # 3) 봇 토큰 / 채널 준비
  BOT_TOKEN=$(grep '^DISCORD_BOT_TOKEN=' "$HOME/.cadam-secrets/secrets.env" 2>/dev/null | head -1 | cut -d= -f2 | tr -d "'" | tr -d '"')
  # 죽은 HEALTH_CHECK_CHANNEL_ID → 시스템알림 채널(secrets.env)로 교체 (2026-07-12)
  CHANNEL_ID=$(grep '^DISCORD_SYSTEM_CHANNEL_ID=' "$HOME/.cadam-secrets/secrets.env" 2>/dev/null | head -1 | cut -d= -f2 | tr -d "'" | tr -d '"' | tr -d ' ')

  # 4) Claude에게 분석 요청
  PROMPT="너는 1인 기업의 서버 관리팀장이다. 아래 서버 점검 결과를 대표에게 보고하는 형식으로 작성해라.

형식:
📊 **종합 판단** (한줄 — 심각도 상/중/하)
📋 **항목별 분석** (각 항목: 문제 → 원인 추정 → 서비스 영향 → 권고 조치)
🔧 **즉시 복구 권고** (자동 복구 가능 항목 목록)

2000자 이내로 작성해.

점검 시각: $TIMESTAMP
점검 결과:
$(echo -e "$PROBLEMS")"

  ANALYSIS=$(printf '%s' "$PROMPT" | PYTHONPATH="$HOME/projects/_shared" /usr/bin/python3 -B -m solo_common.claude | sed 's/\x1b\[[0-9;]*m//g')

  # 5) 분석 결과 디스코드 전송 (2026-12-10: Claude 한도·토큰 오류로 ANALYSIS가 비어도 원시 점검 결과를 반드시 즉시 전송)
  if [ -n "$ANALYSIS" ]; then
    # "❌" head: a server problem needs the owner, so it rings by day under the shared ring policy (2026-12-14)
    MSG_BODY=$(printf "❌ **[서버 자동점검] 문제 감지 (%s)**\n%s" "$TIMESTAMP" "$ANALYSIS")
  else
    MSG_BODY=$(printf "🚨 **[서버 자동점검] 문제 감지 (%s)**\n_(Claude 요약 호출 실패 — 원시 점검 결과를 그대로 보고합니다)_\n\n%b" "$TIMESTAMP" "$PROBLEMS")
  fi

  SENT=false
  if [ -n "$MSG_BODY" ] && [ -n "$BOT_TOKEN" ] && [ -n "$CHANNEL_ID" ]; then
    TMPFILE=$(mktemp)
    printf '%s\n' "$MSG_BODY" > "$TMPFILE"
    PAYLOAD=$(TMPFILE="$TMPFILE" python3 << 'PYEOF'
import json, os, sys
with open(os.environ["TMPFILE"]) as f:
    content = f.read().strip()[:1900]
body = {"content": content}
try:  # shared ring policy (night mute 23-08 unless critical); policy trouble never blocks the alert
    sys.path.insert(0, os.path.expanduser("~/projects/_shared"))
    from solo_common import alert_policy
    if alert_policy.force_silent(content):
        body["flags"] = 4096
except Exception:
    pass
print(json.dumps(body))
PYEOF
    )
    rm -f "$TMPFILE"

    if [ -n "$PAYLOAD" ]; then
      HTTP=$(curl -s -w '%{http_code}' -o /dev/null \
        -H "Authorization: Bot $BOT_TOKEN" \
        -H "Content-Type: application/json" \
        -d "$PAYLOAD" \
        "https://discord.com/api/v10/channels/$CHANNEL_ID/messages")
      [ "$HTTP" = "200" ] && SENT=true
    fi
  fi
  if [ "$SENT" = "false" ] && [ -f "$HOME/.cadam-secrets/notify_discord.sh" ]; then
    ( source "$HOME/.cadam-secrets/notify_discord.sh" && notify_discord "$MSG_BODY" ) && SENT=true || true
  fi

  # 6) 웹훅 fallback 제거 (2026-07-12) — 평문 웹훅 URL 폐기, 디스코드 봇 API로 단일화

  echo "[$TIMESTAMP] ALERT (bot=$SENT, claude=$( [ -n "$ANALYSIS" ] && echo true || echo false ))" >> "$LOG_FILE"

  # Linear: one open issue while problems persist (refreshed each run); closed on the next ALL OK
  echo -e "$PROBLEMS" | /usr/bin/python3 -c '
import json, sys
body = "서버 자동점검(매일 07:00)에서 발견된 문제:\n\n" + sys.stdin.read().strip()
print(json.dumps([{"key": "health:problems", "title": "[서버 자동점검] 문제 감지", "body": body}], ensure_ascii=False))
' | /usr/bin/python3 "$HOME/projects/_shared/solo_common/linear_alert.py" sync "health:" >> "$LOG_FILE" 2>&1 || true
else
  # Linear: close the health issue if one is open
  echo "[]" | /usr/bin/python3 "$HOME/projects/_shared/solo_common/linear_alert.py" sync "health:" >> "$LOG_FILE" 2>&1 || true
  # OK → no Discord message (2026-11-16). The heartbeat moved into the 09:00 daily report
  #   (cadam/ops/daily_report.sh "야간 작업"), which marks this check ❌ when its stamp is missing or stale,
  #   and whose own arrival proves the alert path is alive.
  echo "[$TIMESTAMP] ALL OK" >> "$LOG_FILE"
fi
printf '%s\n' "$([ -n "$PROBLEMS" ] && echo "⚠️ 문제 있음 — 07:00 알림 보냄" || echo "정상")" > "$HOME/projects/cadam/logs/nightly_ok_health.txt"
