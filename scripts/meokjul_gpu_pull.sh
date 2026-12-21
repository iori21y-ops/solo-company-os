#!/bin/bash
# Nightly pull of GPU PC D:\meokjul\upload (incl. subfolders) -> Mac _data/meokjul/backups/auto/gpu-upload
# so the data warehouse holds a copy. launchd: com.kim.meokjul-gpu-pull (00:50).
# Rewritten 2026-12-15 (owner decision): changed files only (size or mtime differs), no temp folder,
# NEVER deletes anything on the Mac. Failure -> "FAIL" in the log + Discord via notify_discord (never "OK").
# 2026-12-22 (owner decision): PC off -> wake it through gpu-agent, copy, then ask gpu-agent to power it off again, but only
# when this run woke it. /m/off refuses while the PC is in use; the 06:40 com.cadam.gpu-off-if-woken job then takes over.
# gpu-upload is a symlink to _data/meokjul/media/gpu-upload, which has a .no-cloud-backup marker, so the 01:30
# iCloud archive does not carry ~10GB every day (icloud_backup.sh only honours the marker inside <business>/media).
set -u
export LANG=en_US.UTF-8
export PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin
DEST="$HOME/projects/_data/meokjul/backups/auto/gpu-upload"
LOG="$HOME/projects/_data/meokjul/backups/auto/gpu-upload.log"
REMOTE='gpu-server'
RROOT='D:/meokjul/upload'
mkdir -p "$DEST"
log() { echo "$(date '+%F %T') $*" >> "$LOG"; }
fail() { log "FAIL: $*"; source "$HOME/.cadam-secrets/notify_discord.sh" && notify_discord "❌ 먹줄 GPU 업로드 폴더 복사 실패: $* (로그 $LOG)"; exit 1; }
WORK="$(mktemp -d "$(dirname "$LOG")/.pull-work.XXXXXX")"   # small lists only, same disk as the log (not the Mac system disk)
WOKE=0
GPU_AGENT="http://127.0.0.1:3199"
agent_post() { curl -sS -m "$3" -X POST -H 'X-GPU-UI: 1' -H 'Content-Type: application/json' -d "$2" "$GPU_AGENT$1" 2>&1; }
cleanup() {
  ssh -O exit -o ControlPath="$CP" "$REMOTE" >/dev/null 2>&1
  rm -f "$WORK"/*; rmdir "$WORK" 2>/dev/null
  [ "$WOKE" = 1 ] && log "power-off request (this run woke the PC): $(agent_post /m/off '{"confirm":true}' 60 | tr '\n' ' ' | cut -c1-300)"
  return 0
}
trap cleanup EXIT
CP="/tmp/mjpull-%C"
SSHO=(-o BatchMode=yes -o ConnectTimeout=15 -o ControlMaster=auto -o ControlPath="$CP" -o ControlPersist=120)
export DEST REMOTE RROOT CP WORK

# 0) wake the PC when it is off (up to 5 min)
pc_up() { ssh -n -o BatchMode=yes -o ConnectTimeout=8 "$REMOTE" 'echo up' 2>/dev/null | grep -q up; }
if ! pc_up; then
  resp="$(agent_post /m/wake '{}' 15)"
  if echo "$resp" | grep -q '"sent":true'; then
    WOKE=1; log "PC off, wake sent via gpu-agent"
  elif ! echo "$resp" | grep -q '"alreadyOn":true'; then
    fail "GPU PC 깨우기 요청 실패: $(echo "$resp" | tr '\n' ' ' | cut -c1-200)"
  fi
  ok=0
  for _ in $(seq 1 30); do sleep 10; if pc_up; then ok=1; break; fi; done
  [ "$ok" = 1 ] || fail "GPU PC를 깨웠지만 5분 안에 응답 없음"
fi

# 1) remote listing: size<TAB>mtime-epoch<TAB>relative path (slashes forward)
PS='$ProgressPreference="SilentlyContinue";[Console]::OutputEncoding=[Text.Encoding]::UTF8;$r="D:\meokjul\upload";$n=$r.Length+1;Get-ChildItem -LiteralPath $r -Recurse -File -Force -ErrorAction SilentlyContinue|ForEach-Object{"{0}`t{1}`t{2}" -f $_.Length,[DateTimeOffset]::new($_.LastWriteTimeUtc).ToUnixTimeSeconds(),$_.FullName.Substring($n).Replace("\","/")}'
ENC="$(printf '%s' "$PS" | iconv -f UTF-8 -t UTF-16LE | base64 | tr -d '\n')"
timeout 600 ssh "${SSHO[@]}" "$REMOTE" "powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand $ENC" > "$WORK/remote.raw" 2>>"$LOG" || fail "GPU PC 파일 목록 실패 (GPU PC 꺼짐 또는 ssh 문제)"
LC_ALL=C grep -aE $'^[0-9]+\t[0-9]+\t.' "$WORK/remote.raw" > "$WORK/remote.tsv"
TOTAL=$(wc -l < "$WORK/remote.tsv" | tr -d ' ')
[ "${TOTAL:-0}" -gt 0 ] || { [ -s "$WORK/remote.raw" ] && fail "GPU PC 목록 형식 오류"; log "OK new=0 changed=0 remote=0 (upload folder empty)"; exit 0; }

# 2) changed = missing locally, or size differs, or mtime differs by more than 2 s
/usr/bin/python3 -I - "$WORK/remote.tsv" "$DEST" "$WORK/changed.lst" <<'PY' || fail "목록 비교 실패"
import os,sys
tsv,dest,out=sys.argv[1:4]
n=0
with open(tsv,encoding='utf-8') as f, open(out,'wb') as o:
    for line in f:
        line=line.rstrip('\r\n')
        try: size,mt,rel=line.split('\t',2)
        except ValueError: continue
        p=os.path.join(dest,rel)
        try:
            st=os.stat(p)
            if st.st_size==int(size) and abs(int(st.st_mtime)-int(mt))<=2: continue
        except FileNotFoundError: pass
        o.write(rel.encode('utf-8')+b'\0'); n+=1
print(n)
PY
CHANGED=$(tr -cd '\0' < "$WORK/changed.lst" | wc -c | tr -d ' ')

# 3) fetch changed files (6 in parallel over one ssh connection); .part then rename so a cut-off never leaves half a file
get_one() {
  rel="$1"; dst="$DEST/$rel"; part="$dst.part"
  mkdir -p "$(dirname "$dst")" || { echo "$rel" >> "$WORK/failed.lst"; return; }
  esc="$(printf '%s' "$rel" | sed 's/[][*?\\]/\\&/g')"   # scp globs remote names: escape [ ] * ? \
  if scp -p -q -o BatchMode=yes -o ConnectTimeout=15 -o ControlPath="$CP" -- "$REMOTE:$RROOT/$esc" "$part" 2>>"$WORK/scp.err" && mv -f "$part" "$dst"; then :; else echo "$rel" >> "$WORK/failed.lst"; rm -f "$part"; fi
  return 0
}
export -f get_one
: > "$WORK/failed.lst"
if [ "$CHANGED" -gt 0 ]; then
  timeout 14400 xargs -0 -n1 -P6 bash -c 'get_one "$1"' _ < "$WORK/changed.lst" || fail "받기가 중간에 멈춤 (시간 초과 또는 오류)"
fi
FAILED=$(wc -l < "$WORK/failed.lst" | tr -d ' ')
if [ "$FAILED" -gt 0 ]; then
  head -3 "$WORK/scp.err" 2>/dev/null >> "$LOG"
  fail "$FAILED/$CHANGED 파일 받기 실패 (원격 $TOTAL개)"
fi
log "OK new=$CHANGED remote=$TOTAL"
