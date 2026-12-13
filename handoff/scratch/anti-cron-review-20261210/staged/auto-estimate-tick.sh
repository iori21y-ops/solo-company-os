#!/bin/sh
# Auto estimate reports — launchd com.cadam.auto-estimate calls this every 60 seconds (report creation is throttled to 300 s inside).
# 1) route creates published estimate reports for new consultations (does nothing unless the ENABLED file exists)
# 2) summary script adds the AI 3-line summary to auto reports that have none (off the critical path)
# Logs only when something happened, so the 60 s loop does not fill the log.
set -e
# 2026-12-04: the site kicks /api/notify/auto-estimate?id=... right after each consultation is saved (cadam-web consultation route),
# so this poll is only a safety net for missed kicks: at most once per 300 s (was every 5 s; night DB stalls on the free tier).
RSTAMP=/tmp/auto-estimate-route.last
NOW=$(date +%s)
LAST=$(stat -f %m "$RSTAMP" 2>/dev/null || echo 0)
if [ $((NOW - LAST)) -ge 300 ]; then
  touch "$RSTAMP"
  ENV_FILE="/Users/kim/projects/web-engine/cadam-erp/.env.local"
  COLLECTOR_SECRET=$(grep -E '^COLLECTOR_SECRET=' "$ENV_FILE" | head -1 | cut -d= -f2-)
  [ -n "$COLLECTOR_SECRET" ] || { echo "[$(date -u +%FT%TZ)] COLLECTOR_SECRET empty" >&2; exit 1; }
  RES=$(curl -s --max-time 100 -X POST -H "x-collector-secret: $COLLECTOR_SECRET" http://localhost:3001/api/notify/auto-estimate || echo '{"ok":false,"error":"curl_failed"}')
  case "$RES" in
    *'"skipped":"disabled"'*) exit 0 ;;
    *'"candidates":0'*|*'"skipped":"busy"'*) ;;
    *'"created":0'*) case "$RES" in *'"ok":false'*) echo "[$(date -u +%FT%TZ)] $RES" ;; esac ;;  # 2026-12-10: report_exists/failed_before repeats are not logged (log grew to 17 MB)
    *) echo "[$(date -u +%FT%TZ)] $RES" ;;
  esac
fi
# Report creation above runs only when 300 s have passed; the summary below always reaches its own 60 s throttle.
# summary runs in the background (2026-12-01): the Claude CLI call must not hold up the next report-creation tick.
# mkdir lock = one summary run at a time (a lock older than 10 min is treated as stale); the job plist has AbandonProcessGroup so the child survives.
LOCK=/tmp/auto-estimate-summary.lock
# 2026-12-04: summary at most once per 60 s. Running it every 5 s re-read the last 24 h of quote_reports (offers/conditions JSON)
# ~17k times a day and is the prime suspect for the free-tier DB stalling every night since 12-02. Report creation above is throttled to once per 300 s (separate stamp), independent of this one.
STAMP=/tmp/auto-estimate-summary.last
if [ -f "$STAMP" ] && [ -z "$(find "$STAMP" -maxdepth 0 -mmin +1 2>/dev/null)" ]; then exit 0; fi
touch "$STAMP"
if [ -d "$LOCK" ] && [ -n "$(find "$LOCK" -maxdepth 0 -mmin +10 2>/dev/null)" ]; then rmdir "$LOCK" 2>/dev/null || true; fi
if mkdir "$LOCK" 2>/dev/null; then
  ( /Users/kim/projects/_shared/bin/python3 /Users/kim/projects/web-engine/cadam-erp/scripts/auto-estimate-summary.py || echo "[$(date -u +%FT%TZ)] summary script failed" >&2; rmdir "$LOCK" 2>/dev/null || true ) &
fi
