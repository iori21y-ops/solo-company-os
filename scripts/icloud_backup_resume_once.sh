#!/bin/bash
# Temporary (2026-12-16): the owner paused com.solo.icloud-backup for at most 3 days.
# Runs every 5 minutes. Turns the backup back on when the iCloud -> Google Drive copy is complete,
# or at 2026-12-19 00:50 KST at the latest, then switches itself off. Deletes nothing.
set -u
JOB=com.solo.icloud-backup
SELF=com.solo.icloud-backup-resume-once
DOM="gui/$(id -u)"
PLIST="$HOME/Library/LaunchAgents/$JOB.plist"
COPYLOG=/Volumes/NVMe2T/icloud-to-gdrive-20261211/copy-filtered.log
LOG="$HOME/projects/_meta/logs/icloud-backup-resume-once.log"
DEADLINE=$(TZ=Asia/Seoul date -j -f '%Y-%m-%d %H:%M:%S' '2026-12-19 00:50:00' +%s)
NOW="${TEST_NOW:-$(date +%s)}"
log() { echo "$(date '+%F %T') $*" >> "$LOG"; }

reason=""
if [ "$NOW" -ge "$DEADLINE" ]; then
  reason="deadline"
elif [ -r "$COPYLOG" ]; then
  # Only the latest run of the copy script counts.
  awk '/=== RESUME START/{d=0} /=== ALL DONE:/{d=1} END{exit !d}' "$COPYLOG" && reason="copy complete"
else
  log "copy log not readable, waiting for the deadline"; exit 0
fi
[ -z "$reason" ] && { log "waiting (copy not complete, before deadline)"; exit 0; }

launchctl enable "$DOM/$JOB"
launchctl print "$DOM/$JOB" >/dev/null 2>&1 || launchctl bootstrap "$DOM" "$PLIST" 2>>"$LOG"
if launchctl print "$DOM/$JOB" >/dev/null 2>&1 && ! launchctl print-disabled "$DOM" | grep "\"$JOB\"" | grep -q disabled; then
  log "BACKUP ON again ($reason)"
else
  log "FAILED to turn the backup on ($reason), retrying in 5 minutes"; exit 1
fi
[ -n "${TEST_NOW:-}" ] && exit 0
launchctl disable "$DOM/$SELF"
launchctl bootout "$DOM/$SELF"
