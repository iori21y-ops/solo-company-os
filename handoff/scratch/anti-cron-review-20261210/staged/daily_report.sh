#!/bin/bash
# 수정 이력: 2026-04-27 — launchd 대응 4가지 수정
#   1. HOME 명시 (launchd는 HOME 미설정)
#   2. /usr/bin/python3 절대경로 (launchd PATH 제한) — 2026-12-10: _shared/bin/python3 로 교체(외장 _data 권한), mount는 /sbin/mount
#   3. publish.log 절대경로
#   4. LANG 설정 + /usr/bin/curl (한글/이모지 인코딩)
export LANG=en_US.UTF-8
HOME=/Users/kim

DATE=$(date '+%Y-%m-%d')

DISK=$(df -h / | awk 'NR==2 {print $5}')
# External SSD (~/projects/_data is a symlink to it since 2026-12-05): a detached drive must be loud, not silent.
if [ -d /Volumes/NVMe2T ] && /sbin/mount | grep -q ' on /Volumes/NVMe2T '; then
  DISK_EXT="$(df -h /Volumes/NVMe2T | awk 'NR==2 {print $5}') (외장 SSD)"
else
  DISK_EXT="⚠️ 외장 SSD 연결 끊김 (/Volumes/NVMe2T 마운트 안 됨)"
fi

BLOG_COUNT=$(grep -c "발행 완료" /Users/kim/projects/content-engine/publishers/naver/publish.log 2>/dev/null || echo 0)

WPW=$(launchctl list | awk '$3=="com.cadam.wp-writer"{print $2}')
NAVER=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:3100 2>/dev/null)
OLLAMA=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:11434 2>/dev/null)

WPW_STATUS=$([[ "$WPW" == "0" ]] && echo "✅" || echo "❌")
NAVER_STATUS=$([[ "$NAVER" == "200" || "$NAVER" == "404" ]] && echo "✅" || echo "❌")
OLLAMA_STATUS=$([[ "$OLLAMA" == "200" ]] && echo "✅" || echo "❌")

# launchd 잡 헬스체크 — 미실행(PID '-') 잡 중 마지막 exit≠0 만 추출 (-15=SIGTERM 정상종료 제외)
# 2026-11-05 규약 점검: com.cadam 밖의 수집 잡(com.rentailor.recall-collect, com.importlease, com.kim.keyword-scan, com.user.secondbrain)도 본다
FAILED_JOBS=$(launchctl list | grep -E 'com\.(cadam|rentailor|importlease|user\.secondbrain|blogengine|solo|sololab)\.|com\.kim\.keyword-scan' | awk '$1=="-" && $2+0!=0 && $2+0!=-15 {printf "%s(exit %s)\n", $3, $2}')
if [ -n "$FAILED_JOBS" ]; then
  HEALTH="⚠️ launchd 실패 잡:
${FAILED_JOBS}"
else
  HEALTH="launchd: 전체 정상 ✅"
fi

# Writing watchdog (content-engine brands/rentailor/watchdog.py, every 30 min, 2026-11-18): one line from its state file —
# last run, open problems, the Naver poll's heartbeat. Reads only; an empty answer becomes ❌ and never stops the report.
WATCHDOG=$(cd /tmp && /Users/kim/projects/_shared/bin/python3 /Users/kim/projects/content-engine/run.py rentailor watchdog --summary 2>/dev/null | tail -1)
[ -z "$WATCHDOG" ] && WATCHDOG="글쓰기 감시: ❌ 요약을 읽지 못함"
# Infra map one-liner (decision 2026-11-23-infra-map Q5): affected outputs, stopped jobs, ledger drift.
INFRA=$(cd /tmp && /Users/kim/projects/_shared/bin/python3 /Users/kim/projects/cadam/ops/infra_map/build.py --summary 2>/dev/null | tail -1)
[ -z "$INFRA" ] && INFRA="🗺️ 인프라 지도: ❌ 요약을 읽지 못함"
# Tier-1 5-min watchdog 24h roll-up (decision 2026-12-10 #4: night internal recoveries roll into the morning report).
TIER1=$(cd /tmp && /Users/kim/projects/_shared/bin/python3 /Users/kim/projects/cadam/check/monitoring/tier1_watch.py --summary-24h 2>/dev/null | tail -1)
[ -z "$TIER1" ] && TIER1="🛠️ 1급 감시(24시간): ❌ 요약을 읽지 못함"
# Guardrail one-liner (2026-12-07): active go-live switches, 07:00 board freshness, yesterday's guardrail AI budget.
GUARDRAIL=$(/Users/kim/projects/_shared/bin/python3 - <<'PYEOF' 2>/dev/null
import json, os, time
from datetime import datetime, timedelta, timezone
try:
    kst = timezone(timedelta(hours=9))
    now = datetime.now(kst)
    base = "/Users/kim/projects/_data/rentailor/work/guardrail-test"
    areas = ("naver", "sololab", "wp", "data", "shorts", "repair")
    on = [a for a in areas if os.path.isfile(f"{base}/switches/{a}.on")]
    sw = f"스위치 {len(on)}/{len(areas)} 켜짐" + (f"({','.join(on)})" if on else "(전부 그림자)")
    bf = f"{base}/board_latest.md"
    if os.path.isfile(bf):
        bm = datetime.fromtimestamp(os.path.getmtime(bf), kst)
        bd = f"결재판 ✅({bm:%H:%M})" if bm.date() == now.date() else f"결재판 ⚠️({bm:%m-%d %H:%M})"
    else:
        bd = "결재판 대기(첫 실행 전)"
    yday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    used = 0
    if os.path.isfile(f"{base}/llm_budget/{yday}.json"):
        used = int(json.load(open(f"{base}/llm_budget/{yday}.json", encoding="utf-8")).get("total", 0))
    print(f"🛡️ 안전망: {sw} · {bd} · 어제 AI {used}/80회")
except Exception:
    print("🛡️ 안전망: 확인 실패")
PYEOF
)
[ -z "$GUARDRAIL" ] && GUARDRAIL="🛡️ 안전망: 확인 실패"

# Diagnosis results received on KakaoTalk yesterday (KST): distinct members, test rows and non-sent excluded.
# Read-only REST call with the service key from core/config/.env; any failure becomes a one-line "확인 실패" and never stops the report.
DIAG=$(/Users/kim/projects/_shared/bin/python3 - <<'PYEOF' 2>/dev/null
import json, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
try:
    env = {}
    for line in open("/Users/kim/projects/cadam/core/config/.env", encoding="utf-8").read().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    kst = timezone(timedelta(hours=9))
    today = datetime.now(kst).replace(hour=0, minute=0, second=0, microsecond=0)
    q = urllib.parse.urlencode([("select", "member_id"), ("is_test", "eq.false"), ("alimtalk_status", "eq.sent"),
                                ("created_at", "gte." + (today - timedelta(days=1)).isoformat()),
                                ("created_at", "lt." + today.isoformat()), ("limit", "10000")])
    req = urllib.request.Request(env["SUPABASE_URL"].rstrip("/") + "/rest/v1/diagnosis_result_sends?" + q,
                                 headers={"apikey": env["SUPABASE_SERVICE_KEY"], "Authorization": "Bearer " + env["SUPABASE_SERVICE_KEY"]})
    rows = json.load(urllib.request.urlopen(req, timeout=15))
    print("🔔 진단 결과 받음(어제): %d명" % len({r["member_id"] for r in rows if r.get("member_id")}))
except Exception:
    print("진단 결과 받음: 확인 실패")
PYEOF
)
[ -z "$DIAG" ] && DIAG="진단 결과 받음: 확인 실패"

# Nightly jobs that no longer post an "OK" message (2026-11-16): each writes logs/nightly_ok_<name>.txt when it
# finishes. Missing or older than 26h (seo = weekly job, 8 days) → ❌, so a job that silently stopped running still shows up here.
# GPU clips stamp (written by content-engine/video/night/gpu_night.sh) is checked only while com.cadam.gpu-night is loaded,
# so an intentionally uninstalled job does not show ❌ every morning.
GPUNIGHT_PAIR=""
launchctl list 2>/dev/null | grep -q com.cadam.gpu-night && GPUNIGHT_PAIR="gpuclips|GPU 영상 조각 수집"
NIGHTLY=""
for pair in "icloud|iCloud 백업" "backup|카담 백업" "health|서버 점검" "audit|감사" "chat|챗봇 정리" "seo|SEO 주간 점검|700000" ${GPUNIGHT_PAIR:+"$GPUNIGHT_PAIR"}; do
  key="${pair%%|*}"; rest="${pair#*|}"; name="${rest%%|*}"; maxage=93600; [[ "$rest" == *"|"* ]] && maxage="${rest#*|}"; f="/Users/kim/projects/cadam/logs/nightly_ok_${key}.txt"
  if [ -f "$f" ] && [ $(( $(date +%s) - $(stat -f %m "$f") )) -lt "$maxage" ]; then
    line=$(head -1 "$f" | cut -c1-120)
    case "$line" in *❌*|*⚠️*) mark="⚠️" ;; *) mark="✅" ;; esac
    NIGHTLY="${NIGHTLY}${mark} ${name} $(date -r "$f" '+%H:%M') — ${line}
"
  else
    NIGHTLY="${NIGHTLY}❌ ${name} — 기록이 너무 오래됨 (안 돌았을 수 있음)
"
  fi
done

MSG="📊 카담 일일 리포트 (${DATE})

🌙 야간 작업:
${NIGHTLY}

📝 블로그 누적 발행: ${BLOG_COUNT}개
💾 디스크 사용률: ${DISK} / ${DISK_EXT}

🖥️ 서버 상태:
글쓰기 엔진(wp-writer): ${WPW_STATUS}
cadam-naver: ${NAVER_STATUS}
Ollama: ${OLLAMA_STATUS}

${HEALTH}
${TIER1}
${WATCHDOG}
${INFRA}
${GUARDRAIL}
${DIAG}"

source "$HOME/.cadam-secrets/notify_discord.sh"
notify_discord "${MSG}"

# Linear: one open issue per failed launchd job, auto-closed once the job exits 0 again (never blocks the report)
launchctl list | grep -E 'com\.(cadam|rentailor|importlease|user\.secondbrain|blogengine|solo|sololab)\.|com\.kim\.keyword-scan' \
  | awk '$1=="-" && $2+0!=0 && $2+0!=-15 {print $3 "\t" $2}' \
  | /Users/kim/projects/_shared/bin/python3 -c '
import json, sys
LABELS = [("chazm", "차즘"), ("encar", "엔카"), ("promo", "프로모션"), ("price-crawler", "가격·약관"),
          ("terms", "가격·약관"), ("gwp1", "GWP-1"), ("keyword-scan", "키워드"), ("importlease", "다나와")]
items = []
for line in sys.stdin:
    job, code = line.rstrip("\n").split("\t")
    # REN-244 #13: one issue per job — join an open `data:` (job-tagged) or legacy `audit:` issue instead of opening another
    items.append({"key": "launchd:" + job, "job": job, "merge": True,
                  "aliases": [f"audit:A{n}:{job}" for n in range(1, 6)],
                  "title": "[예약 작업 실패] " + job,
                  "body": f"일일 리포트(daily_report.sh, 매일 08:05)에서 마지막 실행 실패 발견: exit {code}\n\n"
                          f"로그 위치: launchctl print gui/$(id -u)/{job} 의 stdout/stderr path",
                  "labels": [lab for sub, lab in LABELS if sub in job],
                  "project": "임포리스" if "importlease" in job else "렌테일러"})
print(json.dumps(items, ensure_ascii=False))
' | /Users/kim/projects/_shared/bin/python3 "$HOME/projects/_shared/solo_common/linear_alert.py" sync "launchd:" \
  >> /Users/kim/projects/cadam/logs/daily_report.log 2>&1 || true


echo "$(date): 일일 리포트 전송 완료" >> /Users/kim/projects/cadam/logs/daily_report.log
