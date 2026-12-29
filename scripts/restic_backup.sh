#!/bin/bash
# Encrypted incremental backup using restic (policy finalized 2026-12-17).
# Architecture: External SSD (source) -> GPU PC D: (in-house copy) -> Google Drive (off-site copy).
# Never modifies existing icloud_backup.sh or launchd jobs until cutover (stage 10).
#
# Usage:
#   restic_backup.sh [--dry-run] <mode>
# Modes:
#   db              Dump all local Postgres DBs + Supabase REST export + SQLite snapshots + system manifest
#   wiki-copy       Copy the iCloud wiki vault next to the DB dumps so the general backups include its files
#   secrets-ssd     Backup secrets + household to external SSD secrets repo
#   secrets-gdrive  Backup secrets + household to Google Drive secrets repo
#   general-ssd     Backup Mac-internal code/config/wiki to external SSD general repo (never _data onto itself)
#   general-gdrive  Backup _data(no media) + politics-data + meokjul + owner-voice + code/wiki to Google Drive
#   general-gpu     Same general set to GPU PC D: (skips cleanly if GPU PC is offline)
#   media-gdrive    Weekly media + video/audio backup to Google Drive
#   media-gpu       Weekly media + video/audio backup to GPU PC D: (skips if offline)
#   daily           Run db -> wiki-copy -> secrets(ssd,gdrive) -> general(ssd,gdrive,gpu) -> prune
#   weekly-media    Run media(gdrive,gpu) -> prune
#   check           Run restic check (--read-data-subset=5%) on all reachable repos
#   secret-audit    Verify no secret-patterned filenames exist in latest general snapshots

set -u
export LANG=en_US.UTF-8
export PATH=/opt/homebrew/bin:/opt/homebrew/opt/postgresql@18/bin:/usr/bin:/bin:/usr/sbin:/sbin
export RESTIC_PACK_SIZE=64

HOME=/Users/kim
WH="/Volumes/NVMe2T/_data"
STATE="$WH/shared/work/restic-backup"
PG_DIR="$STATE/pg-dumps"
SQLITE_DIR="$STATE/sqlite-snapshot"
MANIFEST_DIR="$STATE/manifest"
WIKI_DIR="$STATE/wiki-vault"
LOG="$STATE/backup.log"
TODAY=$(date +%Y%m%d)

REPO_GDRIVE_GENERAL="rclone:gdrive:backup-restic/general"
REPO_GDRIVE_SECRETS="rclone:gdrive:backup-restic/secrets"
REPO_SSD_GENERAL="/Volumes/NVMe2T/backup-restic/general"
REPO_SSD_SECRETS="/Volumes/NVMe2T/backup-restic/secrets"
REPO_GPU_GENERAL="sftp:gpu-server:/D:/backup-restic/general"

PW_GENERAL='security find-generic-password -w -s restic-backup-general'
PW_SECRETS='security find-generic-password -w -s restic-backup-secrets'
RCLONE_OPT=(-o 'rclone.args=serve restic --stdio --drive-use-trash=false')

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN=1
  shift
fi
MODE="${1:-}"
[ -n "$MODE" ] || { echo "Usage: $0 [--dry-run] <db|wiki-copy|secrets-ssd|secrets-gdrive|general-ssd|general-gdrive|general-gpu|media-gdrive|media-gpu|daily|weekly-media|check|secret-audit>"; exit 2; }

mount | grep -q " on /Volumes/NVMe2T " || { echo "FAIL: /Volumes/NVMe2T not mounted"; exit 1; }
mkdir -p "$STATE" "$PG_DIR" "$SQLITE_DIR" "$MANIFEST_DIR"

log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
notify() {
  if [ -r "$HOME/.cadam-secrets/notify_discord.sh" ]; then
    ( source "$HOME/.cadam-secrets/notify_discord.sh" && notify_discord "$1" ) 2>/dev/null || true
  fi
}

# Atomic lock (stale after 12h)
LOCK="$STATE/.lock.d"
if [ "$DRY_RUN" -eq 0 ]; then
  if ! mkdir "$LOCK" 2>/dev/null; then
    if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +720 2>/dev/null)" ]; then
      rmdir "$LOCK"; mkdir "$LOCK" || exit 0
    else
      log "another restic_backup run is active, skip"; exit 0
    fi
  fi
  trap 'rmdir "$LOCK" 2>/dev/null' EXIT
fi

gpu_online() {
  ssh -o ConnectTimeout=3 -o BatchMode=yes gpu-server "echo ok" >/dev/null 2>&1
}

restic_cmd() {
  local repo="$1" pw="$2"; shift 2
  if [[ "$repo" == rclone:* ]]; then
    restic -r "$repo" --password-command "$pw" "${RCLONE_OPT[@]}" "$@"
  else
    restic -r "$repo" --password-command "$pw" "$@"
  fi
}

# Failed steps, one line each, so the alert says where and why instead of only naming the log.
FAILS=""
fail_note() { FAILS="$FAILS
• $1"; }

# check_repo <name> <repo> <password command>: run restic check and note the reason when it fails.
# The output still goes to stdout as before; a copy is kept only long enough to read the reason from it.
check_repo() {
  local name="$1" repo="$2" pw="$3" out rc missing why
  out=$(mktemp "${TMPDIR:-/tmp}/restic-check.XXXXXX") || out=/dev/null
  restic_cmd "$repo" "$pw" check --read-data-subset=5% 2>&1 | tee "$out"
  rc=${PIPESTATUS[0]}
  if [ "$rc" -ne 0 ]; then
    missing=$(grep -oE '<data/[0-9a-f]+> does not exist' "$out" | sort -u | wc -l | tr -d ' ')
    if [ "$missing" -gt 0 ]; then
      why="읽어 본 조각 중 ${missing}개가 없음 (백업 손상)"
    elif grep -q 'contains damaged pack files' "$out"; then
      why="깨진 조각이 있음 (백업 손상)"
    elif grep -qE 'already locked|unable to create lock' "$out"; then
      why="다른 백업 작업이 잠그고 있어 점검 못 함"
    else
      why=$(grep -E '^(Fatal|error)' "$out" | tail -n 1 | cut -c1-150)
      [ -n "$why" ] || why="종료 코드 $rc"
    fi
    fail_note "$name: $why"
    log "check: $name FAILED rc=$rc — $why"
  fi
  [ "$out" = /dev/null ] || rm -f "$out"
  return "$rc"
}

# Common excludes for general repos (regenerable caches + all secret patterns)
GENERAL_EXCLUDES=(
  --exclude 'node_modules'
  --exclude '.next'
  --exclude '.next-prev'
  --exclude '.venv'
  --exclude 'venv'
  --exclude '__pycache__'
  --exclude '.turbo'
  --exclude '.cache'
  --exclude '.DS_Store'
  --exclude '*.pyc'
  --exclude '.git/objects/pack/*.tmp'
  --exclude "$HOME/projects/_data"
  --exclude "$HOME/projects/household"
  --exclude '/Volumes/NVMe2T/icloud-to-gdrive-20261211'
  --exclude '/Volumes/NVMe2T/backup-restic'
  --exclude '/Volumes/NVMe2T/_data/shared/work/icloud-backup'
  --exclude '/Volumes/NVMe2T/_data/shared/work/restic-backup/pg-dumps/*.partial'
  --exclude '.env'
  --exclude '.env.*'
  --exclude '*.pem'
  --exclude '*.key'
  --exclude '*.p12'
  --exclude '*secret*.json'
  --exclude 'client_secret*'
  --exclude 'credentials.json'
  --exclude 'token*.json'
  --exclude 'tokens.json'
  --exclude '*cookie*.json'
  --exclude 'storage_state*'
  --exclude 'discord_credential*'
  --exclude '.npmrc'
  --exclude '.netrc'
  --exclude 'cadam-naver/config.json'
  --exclude 'backups/auto/*/config.json'
)

DAILY_MEDIA_EXCLUDES=(
  --exclude '/Volumes/NVMe2T/_data/*/media'
  --exclude '*.mp4' --exclude '*.MP4'
  --exclude '*.mov' --exclude '*.MOV'
  --exclude '*.webm' --exclude '*.mkv'
  --exclude '*.wav' --exclude '*.WAV'
)

SECRET_FIND=(
  -name '.env' -o -name '.env.*' -o -name '*.pem' -o -name '*.p12'
  -o -iname '*secret*.json' -o -name 'client_secret*' -o -name 'credentials.json'
  -o -name 'token*.json' -o -iname '*cookie*.json' -o -name 'storage_state*'
  -o -name 'discord_credential*'
)

run_db() {
  log "db: start (dry_run=$DRY_RUN)"
  if [ "$DRY_RUN" -eq 1 ]; then
    log "db: [dry-run] would dump postgres DBs (cadam, cadam_bak, content_db, politics_channel_pilot), run supabase export if missing today, snapshot sqlite DBs, build manifest"
    return 0
  fi

  # db_rc: 1 when today's DB copies are missing or incomplete. On 2026-12-24 the data disk could not be read, all 4 dumps
  # and the Supabase export failed, and the run still reported "done" while uploading the copies of the day before.
  local db_rc=0

  # 1) Local PostgreSQL dumps (all user DBs)
  local dbs pg_ok=0 pg_fail=0
  dbs=$(psql -At -d postgres -c "SELECT datname FROM pg_database WHERE datistemplate = false AND datname <> 'postgres' ORDER BY datname;" 2>>"$LOG")
  for db in $dbs; do
    local out="$PG_DIR/${db}.dump" tmp="$PG_DIR/${db}.dump.partial"
    if pg_dump -Fc -f "$tmp" "$db" 2>>"$LOG" && pg_restore --list "$tmp" >/dev/null 2>>"$LOG"; then
      mv -f "$tmp" "$out"
      pg_ok=$((pg_ok + 1))
    else
      rm -f "$tmp"
      pg_fail=$((pg_fail + 1))
      log "db: pg_dump FAILED for $db"
    fi
  done
  log "db: postgres dumps ok=$pg_ok fail=$pg_fail"
  if [ "$pg_ok" -eq 0 ] || [ "$pg_fail" -gt 0 ]; then db_rc=1; fi

  # 2) Supabase REST export (reuse today's if icloud_backup already exported it)
  local sb_dir="$WH/rentailor/backups/auto/supabase/$(date +%F)"
  if [ ! -d "$sb_dir" ]; then
    local sb_res
    sb_res=$( set -a; source "$HOME/.cadam-secrets/secrets.env" >/dev/null 2>&1; set +a
              /usr/bin/python3 "$HOME/projects/_meta/scripts/supabase_rest_export.py" "$sb_dir.partial" 2>>"$LOG" )
    if [ $? -eq 0 ]; then
      mv "$sb_dir.partial" "$sb_dir"
      log "db: supabase export ok ($sb_res)"
    else
      rm -rf "$sb_dir.partial" 2>/dev/null || find "$sb_dir.partial" -type f -delete 2>/dev/null
      log "db: supabase export FAILED ($sb_res)"
      db_rc=1
    fi
  else
    log "db: supabase export already exists for today ($sb_dir)"
  fi

  # 3) Consistent SQLite snapshots
  find "$SQLITE_DIR" -type f -delete 2>/dev/null
  local sq_ok=0 sq_fail=0
  while IFS= read -r -d '' f; do
    local rel="${f#$WH/}"
    local out="$SQLITE_DIR/$rel"
    mkdir -p "$(dirname "$out")"
    if sqlite3 -readonly "$f" ".timeout 20000" ".backup '$out'" 2>>"$LOG" \
       && [ "$(sqlite3 "$out" 'PRAGMA quick_check;' 2>/dev/null)" = "ok" ]; then
      sq_ok=$((sq_ok + 1))
    # Fallback for frozen WAL-mode copies with no -wal sidecar (e.g. ledger.before-*.db):
    # read-only open fails, so retry as immutable — only when no WAL data and untouched for 60+ min.
    elif [ ! -s "$f-wal" ] && [ -n "$(find "$f" -mmin +60 2>/dev/null)" ] \
       && sqlite3 "file:$f?immutable=1" ".backup '$out'" 2>>"$LOG" \
       && [ "$(sqlite3 "$out" 'PRAGMA quick_check;' 2>/dev/null)" = "ok" ]; then
      sq_ok=$((sq_ok + 1))
      log "db: sqlite snapshot via immutable fallback: $rel"
    else
      sq_fail=$((sq_fail + 1))
      log "db: sqlite snapshot failed: $rel"
    fi
  done < <(find "$WH" \( -name .git -o -name media -o -path "$WH/shared/work/icloud-backup" -o -path "$WH/shared/work/restic-backup" \) -prune -o \
              -type f \( -name '*.db' -o -name '*.sqlite' -o -name '*.sqlite3' \) -print0)
  log "db: sqlite snapshots ok=$sq_ok fail=$sq_fail"
  # One locked file now and then is normal (fail=1 on ordinary days); none at all means the disk could not be read.
  if [ "$sq_ok" -eq 0 ]; then db_rc=1; fi

  # 4) System manifest
  find "$MANIFEST_DIR" -type f -delete 2>/dev/null
  brew bundle dump --file="$MANIFEST_DIR/Brewfile" --force >/dev/null 2>&1 || brew list --versions > "$MANIFEST_DIR/brew-list.txt" 2>/dev/null
  crontab -l > "$MANIFEST_DIR/crontab.txt" 2>/dev/null || true
  launchctl list | grep -E 'com\.(kim|cadam|solo|sololab|iori21y|blogengine|rentailor|importlease|user)' > "$MANIFEST_DIR/launchctl-list.txt" 2>/dev/null || true
  { sw_vers; python3 --version; node --version; restic version; rclone version | head -n 1; } > "$MANIFEST_DIR/versions.txt" 2>&1
  sed -E 's/^([^#]*(KEY|TOKEN|SECRET|PASSWORD|PASS)[A-Za-z_]*=).*/\1<REDACTED>/I' "$HOME/.zshrc" > "$MANIFEST_DIR/zshrc.redacted" 2>/dev/null || true
  log "db: manifest updated"
  [ "$db_rc" -eq 0 ] || log "db: FAILED — today's DB copies are missing or incomplete (see the db lines above)"
  return "$db_rc"
}

build_secret_list() {
  local list="$STATE/.secret-paths.txt"
  {
    [ -d "$HOME/.cadam-secrets" ] && echo "$HOME/.cadam-secrets"
    [ -d "$HOME/.ssh" ] && echo "$HOME/.ssh"
    [ -f "$HOME/.zshrc" ] && echo "$HOME/.zshrc"
    [ -d "$HOME/projects/household" ] && echo "$HOME/projects/household"
    [ -f "$HOME/projects/cadam-naver/config.json" ] && echo "$HOME/projects/cadam-naver/config.json"
    [ -f "$HOME/projects/cadam/services/cadam-naver/config.json" ] && echo "$HOME/projects/cadam/services/cadam-naver/config.json"
    find "$HOME/projects" -path "$HOME/projects/_data" -prune -o \
      \( -name node_modules -o -name .next -o -name .venv -o -name venv \) -prune -o \
      -type f \( "${SECRET_FIND[@]}" \) -print 2>/dev/null
  } | sort -u > "$list"
  echo "$list"
}

run_secrets() {
  local target="$1" repo="$2"
  local list; list=$(build_secret_list)
  local dry_flag=(); [ "$DRY_RUN" -eq 1 ] && dry_flag=(--dry-run)
  log "secrets-$target: start (paths=$(wc -l < "$list" | tr -d ' '), dry_run=$DRY_RUN)"
  restic_cmd "$repo" "$PW_SECRETS" backup \
    --files-from "$list" \
    --exclude "$HOME/.ssh/agent" \
    --tag "secrets" \
    ${dry_flag[@]+"${dry_flag[@]}"}
  local rc=$?
  rm -f "$list"
  log "secrets-$target: done rc=$rc"
  return $rc
}

# ~/second-brain is a symlink to the iCloud vault. restic stores a symlink as a link only, and under launchd restic
# itself hangs when it opens the vault (seen 2026-12-30), while /usr/bin/rsync can read it. So copy the vault here first.
# --inplace: rsync's temporary names cut long Korean file names in the middle of a character and fail.
# The vault holds a .env and similar; never copy secrets (same names as SECRET_FIND, plus key files).
WIKI_EXCLUDES=(
  --exclude .DS_Store --exclude .env --exclude '.env.*' --exclude '*.pem' --exclude '*.key' --exclude '*.p12'
  --exclude '*secret*.json' --exclude 'client_secret*' --exclude credentials.json --exclude 'token*.json'
  --exclude '*cookie*.json' --exclude 'storage_state*' --exclude 'discord_credential*' --exclude .npmrc --exclude .netrc
)
run_wiki_copy() {
  local vault; vault=$(/bin/realpath "$HOME/second-brain" 2>/dev/null)
  if [ "$DRY_RUN" -eq 1 ]; then log "wiki-copy: [dry-run] would copy $vault"; return 0; fi
  # An empty or half-loaded vault must not wipe the previous copy through --delete.
  if [ ! -s "$vault/index.md" ] && [ ! -s "$vault/wiki/index.md" ]; then log "wiki-copy: FAILED, no index.md in the vault"; return 1; fi
  mkdir -p "$WIKI_DIR"
  /usr/bin/timeout 900 /usr/bin/rsync -a "${WIKI_EXCLUDES[@]}" --inplace --delete "$vault/" "$WIKI_DIR/" 2>>"$LOG"
  local rc=$?
  log "wiki-copy: done rc=$rc files=$(find "$WIKI_DIR" -type f | wc -l | tr -d ' ')"
  return $rc
}

mac_internal_paths() {
  local items=(
    "$HOME/projects"
    "$HOME/Library/LaunchAgents"
    "$HOME/.claude/CLAUDE.md"
    "$HOME/.claude/settings.json"
    "$HOME/.claude/keybindings.json"
    "$HOME/.claude/skills"
    "$HOME/.claude/agents"
    "$HOME/.claude/commands"
    "$HOME/.gitconfig"
    "$HOME/.zprofile"
    "$HOME/.ssh/config"
    "$WIKI_DIR"
    "$MANIFEST_DIR"
  )
  local p
  for p in "${items[@]}"; do [ -e "$p" ] && echo "$p"; done
  find "$HOME/.claude/projects" -maxdepth 2 -type d -name memory 2>/dev/null
}

run_general_ssd() {
  local list="$STATE/.general-ssd-paths.txt"
  mac_internal_paths | sort -u > "$list"
  local dry_flag=(); [ "$DRY_RUN" -eq 1 ] && dry_flag=(--dry-run)
  log "general-ssd: start (mac-internal only, dry_run=$DRY_RUN)"
  restic_cmd "$REPO_SSD_GENERAL" "$PW_GENERAL" backup \
    --files-from "$list" \
    "${GENERAL_EXCLUDES[@]}" \
    --tag "general-mac" \
    ${dry_flag[@]+"${dry_flag[@]}"}
  local rc=$?
  rm -f "$list"
  log "general-ssd: done rc=$rc"
  return $rc
}

run_general_full() {
  local target="$1" repo="$2"
  if [ "$target" = "gpu" ] && ! gpu_online; then
    log "general-gpu: skipped (GPU PC offline)"
    return 0
  fi
  local list="$STATE/.general-full-paths.txt"
  {
    mac_internal_paths
    echo "/Volumes/NVMe2T/_data"
    [ -d "/Volumes/NVMe2T/politics-data" ] && echo "/Volumes/NVMe2T/politics-data"
  } | sort -u > "$list"

  local dry_flag=(); [ "$DRY_RUN" -eq 1 ] && dry_flag=(--dry-run)
  log "general-$target: start (dry_run=$DRY_RUN)"
  # Step 1: warehouse (excluding media & large AV) + politics-data + Mac code/wiki/DBs
  restic_cmd "$repo" "$PW_GENERAL" backup \
    --files-from "$list" \
    "${GENERAL_EXCLUDES[@]}" \
    "${DAILY_MEDIA_EXCLUDES[@]}" \
    --tag "general-daily" \
    ${dry_flag[@]+"${dry_flag[@]}"}
  local rc1=$?
  rm -f "$list"

  # Step 2: meokjul upload (9.6GB) + owner voice (121MB) — encrypted daily per policy §3
  local priv_media=()
  [ -d "/Volumes/NVMe2T/_data/meokjul/media/gpu-upload" ] && priv_media+=("/Volumes/NVMe2T/_data/meokjul/media/gpu-upload")
  [ -d "/Volumes/NVMe2T/_data/rentailor/media/owner-voice" ] && priv_media+=("/Volumes/NVMe2T/_data/rentailor/media/owner-voice")
  local rc2=0
  if [ "${#priv_media[@]}" -gt 0 ]; then
    restic_cmd "$repo" "$PW_GENERAL" backup \
      "${priv_media[@]}" \
      --tag "meokjul-voice-daily" \
      ${dry_flag[@]+"${dry_flag[@]}"}
    rc2=$?
  fi
  log "general-$target: done rc1=$rc1 rc2=$rc2"
  [ $rc1 -eq 0 ] && [ $rc2 -eq 0 ]
}

run_media() {
  local target="$1" repo="$2"
  if [ "$target" = "gpu" ] && ! gpu_online; then
    log "media-gpu: skipped (GPU PC offline)"
    return 0
  fi
  local paths=()
  local d
  for d in /Volumes/NVMe2T/_data/*/media; do
    [ -d "$d" ] && paths+=("$d")
  done
  local dry_flag=(); [ "$DRY_RUN" -eq 1 ] && dry_flag=(--dry-run)
  log "media-$target: start (dirs=${#paths[@]}, dry_run=$DRY_RUN)"
  restic_cmd "$repo" "$PW_GENERAL" backup \
    "${paths[@]}" \
    --exclude '.DS_Store' \
    --exclude 'phone-view' \
    --tag "media-weekly" \
    ${dry_flag[@]+"${dry_flag[@]}"}
  local rc=$?
  log "media-$target: done rc=$rc"
  return $rc
}

run_prune() {
  [ "$DRY_RUN" -eq 1 ] && { log "prune: [dry-run] skipped"; return 0; }
  log "prune: start"
  restic_cmd "$REPO_GDRIVE_GENERAL" "$PW_GENERAL" forget --tag "general-daily" --keep-daily 14 --keep-weekly 8 --keep-monthly 12 --prune >>"$LOG" 2>&1 || log "prune gdrive general-daily warn"
  restic_cmd "$REPO_GDRIVE_GENERAL" "$PW_GENERAL" forget --tag "meokjul-voice-daily" --keep-within 90d --prune >>"$LOG" 2>&1 || log "prune gdrive meokjul warn"
  restic_cmd "$REPO_GDRIVE_GENERAL" "$PW_GENERAL" forget --tag "media-weekly" --keep-weekly 4 --keep-monthly 6 --prune >>"$LOG" 2>&1 || log "prune gdrive media warn"
  restic_cmd "$REPO_GDRIVE_SECRETS" "$PW_SECRETS" forget --tag "secrets" --keep-daily 7 --keep-monthly 6 --prune >>"$LOG" 2>&1 || log "prune gdrive secrets warn"
  restic_cmd "$REPO_SSD_GENERAL" "$PW_GENERAL" forget --tag "general-mac" --keep-daily 14 --keep-weekly 8 --keep-monthly 12 --prune >>"$LOG" 2>&1 || log "prune ssd general warn"
  restic_cmd "$REPO_SSD_SECRETS" "$PW_SECRETS" forget --tag "secrets" --keep-daily 7 --keep-monthly 6 --prune >>"$LOG" 2>&1 || log "prune ssd secrets warn"
  if gpu_online; then
    restic_cmd "$REPO_GPU_GENERAL" "$PW_GENERAL" forget --tag "general-daily" --keep-daily 14 --keep-weekly 8 --keep-monthly 12 --prune >>"$LOG" 2>&1 || log "prune gpu general warn"
    restic_cmd "$REPO_GPU_GENERAL" "$PW_GENERAL" forget --tag "meokjul-voice-daily" --keep-within 90d --prune >>"$LOG" 2>&1 || log "prune gpu meokjul warn"
    restic_cmd "$REPO_GPU_GENERAL" "$PW_GENERAL" forget --tag "media-weekly" --keep-weekly 4 --keep-monthly 6 --prune >>"$LOG" 2>&1 || log "prune gpu media warn"
  fi
  log "prune: done"
}

run_check() {
  log "check: start"
  local rc=0
  check_repo "구글 드라이브 일반" "$REPO_GDRIVE_GENERAL" "$PW_GENERAL" || rc=1
  check_repo "구글 드라이브 비밀" "$REPO_GDRIVE_SECRETS" "$PW_SECRETS" || rc=1
  check_repo "외장 SSD 일반" "$REPO_SSD_GENERAL" "$PW_GENERAL" || rc=1
  check_repo "외장 SSD 비밀" "$REPO_SSD_SECRETS" "$PW_SECRETS" || rc=1
  if gpu_online; then
    check_repo "GPU PC 일반" "$REPO_GPU_GENERAL" "$PW_GENERAL" || rc=1
  fi
  run_secret_audit || { rc=1; fail_note "비밀 섞임 점검: 일반 백업에 비밀 파일 이름이 있음"; }
  # Check Google Drive total quota (alert if 20TB plan dropped or free < 20%)
  local about total_tb
  about=$(rclone about gdrive: 2>/dev/null || true)
  if [ -n "$about" ]; then
    log "check: gdrive quota: $(echo "$about" | tr '\n' ' ')"
    echo "$about" | grep -q "Total:   20 TiB" || notify "⚠️ 구글 드라이브 총 용량이 20 TiB가 아닙니다 — 구독 상태 확인 필요"
  fi
  log "check: done rc=$rc"
  if [ $rc -eq 0 ]; then
    notify "✅ restic 주간 무결성·비밀섞임 점검 통과 (오류 0)"
  else
    notify "❌ restic 주간 점검 경고/실패 (로그 $LOG)$FAILS"
  fi
  return $rc
}

run_secret_audit() {
  local re='(^|/)(\.env(\.[a-z0-9._-]+)?|[^/]*\.pem|[^/]*\.p12|[^/]*secret[^/]*\.json|client_secret[^/]*|credentials\.json|tokens?[^/]*\.json|[^/]*cookie[^/]*\.json|storage_state[^/]*|discord_credential[^/]*|\.npmrc|\.netrc|cadam-naver/config\.json)$'
  local hits
  hits=$(restic_cmd "$REPO_GDRIVE_GENERAL" "$PW_GENERAL" ls latest 2>/dev/null | grep -E "$re" | grep -v '\.env\.example$' || true)
  if [ -n "$hits" ]; then
    log "secret-audit: WARNING secret-like files found in general repo:"
    echo "$hits" | head -n 20
    return 1
  fi
  log "secret-audit: clean (0 secret-like files in general repo)"
  return 0
}

case "$MODE" in
  db)             run_db ;;
  wiki-copy)      run_wiki_copy ;;
  secrets-ssd)    run_secrets ssd "$REPO_SSD_SECRETS" ;;
  secrets-gdrive) run_secrets gdrive "$REPO_GDRIVE_SECRETS" ;;
  general-ssd)    run_general_ssd ;;
  general-gdrive) run_general_full gdrive "$REPO_GDRIVE_GENERAL" ;;
  general-gpu)    run_general_full gpu "$REPO_GPU_GENERAL" ;;
  media-gdrive)   run_media gdrive "$REPO_GDRIVE_GENERAL" ;;
  media-gpu)      run_media gpu "$REPO_GPU_GENERAL" ;;
  daily)
    rc=0
    db_failed=0
    run_db || { rc=1; db_failed=1; fail_note "DB 사본 만들기"; }
    run_wiki_copy || { rc=1; fail_note "위키 사본 만들기 (이전 사본으로 백업함)"; }
    run_secrets ssd "$REPO_SSD_SECRETS" || { rc=1; fail_note "외장 SSD 비밀 백업"; }
    run_secrets gdrive "$REPO_GDRIVE_SECRETS" || { rc=1; fail_note "구글 드라이브 비밀 백업"; }
    run_general_ssd || { rc=1; fail_note "외장 SSD 일반 백업"; }
    run_general_full gdrive "$REPO_GDRIVE_GENERAL" || { rc=1; fail_note "구글 드라이브 일반 백업"; }
    run_general_full gpu "$REPO_GPU_GENERAL" || { rc=1; fail_note "GPU PC 일반 백업"; }
    [ $rc -eq 0 ] && run_prune
    if [ $rc -eq 0 ]; then
      date '+%F %T' > "$STATE/last-success.txt"
      notify "✅ restic 일일 백업 완료 (드라이브·외장SSD·GPU)"
    elif [ $db_failed -eq 1 ]; then
      notify "❌ restic 일일 백업 실패 — 오늘 DB 사본(로컬 DB·Supabase·SQLite)을 새로 만들지 못했습니다. 파일 백업은 진행했지만 DB는 이전 사본일 수 있어요 (로그 $LOG)$FAILS"
    else
      notify "❌ restic 일일 백업 일부 실패 (로그 $LOG)$FAILS"
    fi
    exit $rc
    ;;
  weekly-media)
    rc=0
    run_media gdrive "$REPO_GDRIVE_GENERAL" || { rc=1; fail_note "구글 드라이브 미디어 백업"; }
    run_media gpu "$REPO_GPU_GENERAL" || { rc=1; fail_note "GPU PC 미디어 백업"; }
    [ $rc -eq 0 ] && run_prune
    [ $rc -eq 0 ] || notify "❌ restic 주간 미디어 백업 일부 실패 (로그 $LOG)$FAILS"
    exit $rc
    ;;
  check)          run_check ;;
  secret-audit)   run_secret_audit ;;
  *) echo "Unknown mode: $MODE"; exit 2 ;;
esac
