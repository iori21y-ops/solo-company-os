"""Draft Shorts scripts for each newly published blog post and send them to Discord #콘텐츠기획.

Shorts bring people in (awareness, brand search); the blog post holds the detail. For every post published in
the last N hours that has no shorts_plans row yet, Claude drafts 2–3 scripts from the final post text, each
built on a different number or twist from the post. Any script quoting a number that is not in the post is
dropped. The plan (score/hook from the topic candidate, scripts, UTM links) goes to `shorts_plans`, and a
reply goes to the day's candidate thread in #콘텐츠기획. The ERP 쇼츠 관리 screen (/clips) reads the table.

Link rule: docs/data-flow.md "쇼츠 → 블로그 연결 규칙".

Naver posts (owner 2026-11-12: WordPress keeps data pages only, news moved to the Naver 종합뉴스): published Naver posts of
content-engine (outbox/naver states, modes digest / deep / tracker) get plans the same way; the row has naver_key + naver_url and
no wp_post_id, and the Shorts link goes to the Naver post. This waits for the shorts_plans naver_key migration
(cadam/db/migrations/20261112_shorts_plans_naver_key.sql) — until the column exists, Naver posts are skipped.

Usage
  python3 ~/projects/content-engine/brands/rentailor/shorts_scripts.py --recent 24            # launchd (every 10 min)
  python3 ~/projects/content-engine/brands/rentailor/shorts_scripts.py --post-id 123 --dry-run # print only, no DB/Discord
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import os
import re
import subprocess
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

PROJECT_ROOT = Path.home() / "projects/cadam/core"   # moved to content-engine 2026-11-13; data/log root only, no code imported from it
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sources import DATA_DIR, get_supabase_config, get_wp_config  # noqa: E402 — also puts ~/projects/_shared on sys.path
from solo_common import discord_client as dc  # noqa: E402
from solo_common.codex_fallback import LLMCooldownError  # noqa: E402

KST = timezone(timedelta(hours=9))
CAND_DIR = Path.home() / "projects/_data/rentailor/work/content-engine" / "candidates"  # content-engine work files (moved 2026-11-10), read only
CHANNEL_NAME = "콘텐츠기획"
SITE = "https://www.rentailor.co.kr"
CARD_NEWS_CATEGORY = 3
MAX_FAILS = 18  # 10-min retries for ~3 h (outlasts a usage-limit window)
# 2026-12-10: a plan the checks keep rejecting (shape or numbers not in the post) rarely passes on retry
# (tracker-T-cpi-2026-11 failed 18 times in a row), so give up after 3 tries; other errors keep MAX_FAILS.
MAX_PLAN_FAILS = 3


def fail_limit(e: Exception) -> int:
    return MAX_PLAN_FAILS if "no usable plan" in str(e) else MAX_FAILS
CLAUDE_CLI = Path.home() / ".local/bin/claude"
UA = "cadam-shorts/1.0"

# Same shape as gate 1 of the my-shorts /shorts skill (episode.json), so a pick can start production directly.
# The plan rules (length, beats, hook/cover/scene rules) live in one file shared with /shorts gate 1.
MY_SHORTS = Path("/Users/kim/projects/content-engine/video")
EPISODES = Path.home() / "projects/_data/rentailor/work/content-engine/shorts-episodes"  # episode folders since 2026-11-23
RULES_FILE = MY_SHORTS / "pipeline/plan_rules.json"
RULES = json.loads(RULES_FILE.read_text(encoding="utf-8"))
BEATS = tuple(b for b, _ in RULES["beats"])
BEAT_SECS = tuple(sec for _, sec in RULES["beats"])
WITS = ("전제 받기", "빈칸", "100% 사실", "불리한 전제")  # plan_rules v3.1 wit techniques
# plan_rules v4.0 type library: the generator offers the core types (T1..T11); the special (S) and experiment (X)
# types and the legacy 7-beat A are the owner's call at gate 1, so a plan never picks them by itself.
FORMATS = RULES.get("formats", {})
FORMAT_ALIASES = RULES.get("format_aliases", {})
PICKABLE = [f for f in FORMATS if f.startswith("T")]

PROMPT = """당신은 렌테일러(장기렌터카 비교 플랫폼) 쇼츠 기획자입니다. 아래 블로그 글로 {length} 세로 쇼츠 기획을 {n}개 쓰세요.

[글 제목]
{title}

[글 본문]
{body}

[유형 라이브러리 — 터진 쇼츠 분석에서 뽑은 틀. 기획마다 유형 하나를 고르고 그 유형의 박자(beats)가 씬 표의 뼈대입니다]
{formats}

[모든 유형 공통]
{common}

[주제 신호 → 추천 유형(1순위, 2순위)]
{recommend}

규칙
- 기획마다 글 속의 서로 다른 포인트(숫자·반전·비교) 하나씩. 같은 내용을 반복 요약하지 마세요.
- 기획마다 유형(format)을 하나 고르되 기획끼리 서로 다른 유형으로, 글의 주제 신호에 맞는 추천 유형 중에서 고릅니다. [최근 편]의 유형(최근 2편)은 고르지 않습니다.
- scenes는 고른 유형의 beats 순서 그대로, 씬 수 = beats 수(반복 beat '항목'도 beats에 적힌 대로 1개 씬). 각 씬의 beat는 그 이름 그대로 쓰고, 씬 초는 beats의 초를 따릅니다. 첫 씬은 표지(0초 실사진), 마지막 씬은 행동(브랜드 엔딩)입니다.
- reference는 고른 유형의 기준 레퍼런스 id 중 하나(그 영상의 구조만 가져오고 사람·화면·문구는 쓰지 않습니다).
- 리스·할부는 언급하지 않습니다(장기렌트 기준).
- goal: target(누가 보나), action(하나만), sentence(한 문장).
{rules}
- 기획끼리도 wit 기법이 서로 달라야 합니다. wit은 {wits} 중 하나.

[최근 편 — 아래 wit 기법과 유형(최근 2편)은 고르지 말고, 두 번째 씬 첫 마디도 겹치지 마세요]
{recent}
- hooks 각 {{"type": "...", "text": "..."}}. scenes 각
  {{"beat": "...", "screen": "화면에 보이는 것", "ground": "photo|navy|L1|L2|L3|L4|gold", "fx": ["wipe"|"bw-photo", ...], "text": ["화면 글자", ...], "tts": "내레이션", "check": "이 씬이 할 일을 했는지 묻는 질문"}}.
- pinned_comment: 고정 댓글 한두 문장(링크 없이).
- 비하·단정·과장 금지.

JSON 하나만 출력: {{"plans": [{{"format": "T2", "reference": "<기준 레퍼런스 id>", "wit": "...", "goal": {{"target": "...", "action": "...", "sentence": "..."}}, "hooks": [...], "cover": ["...", "...", "..."], "scenes": [...], "pinned_comment": "..."}}]}}"""


def rules_text(keyword: str) -> str:
    fill = {"{hook_types}": RULES["hook_types"], "{beat_names}": "·".join(BEATS), "{length}": RULES["length"],
            "{beat_secs}": ", ".join(f"{b} {sec}" for b, sec in RULES["beats"]), "{keyword}": keyword}
    out = []
    for r in RULES["rules"]:
        for k, v in fill.items():
            r = r.replace(k, v)
        out.append(f"- {r}")
    return "\n".join(out)


def formats_text() -> str:
    out = []
    for f in PICKABLE:
        spec = FORMATS[f]
        beats = ", ".join(f"{b} {sec}초" for b, sec in spec["beats"])
        refs = " / ".join(f"{r['id']}({r['title']}, {r['views']})" for r in spec.get("refs", []))
        notes = " ".join(f"· {n}" for n in spec.get("notes", []))
        out.append(f"- {f} {spec['name']} — 언제: {spec['when']} / 박자: {beats} / 기준 레퍼런스: {refs or '없음'} / 메모: {notes}")
    return "\n".join(out)


def common_text() -> str:
    return "\n".join(f"- {r}" for r in RULES.get("common", []))


def recommend_text() -> str:
    return "\n".join(f"- {sig}: {a}, {b}" for sig, a, b in RULES.get("recommend", []) if a in PICKABLE or b in PICKABLE)


def recent_episodes(k: int = 3) -> list[dict]:
    """Last k my-shorts episodes with narration (prepared or made): id, wit, first word of 공감 (훅 always opens with the model name)."""
    eps = sorted((int(m.group(1)), p) for d in (EPISODES, MY_SHORTS) for p in d.glob("rentailor-*/episode.json")
                 for m in [re.fullmatch(r"rentailor-(\d+)", p.parent.name)] if m)
    out = []
    for _, p in reversed(eps):
        card = json.loads(p.read_text(encoding="utf-8"))
        scenes = card.get("scenes", [])
        tts = {sc.get("beat"): (sc.get("tts") or "").strip() for sc in scenes}
        if not tts.get("훅"):
            continue
        fmt = card.get("format") or "A"
        second = (scenes[1].get("tts") or "").strip() if len(scenes) > 1 else ""  # 공감 in format A, the first item elsewhere
        out.append({"id": card.get("id", p.parent.name), "wit": card.get("wit") or "", "format": FORMAT_ALIASES.get(fmt, fmt),
                    "first": [second.split(" ")[0].strip(",.?!")] if second else []})
        if len(out) == k:
            break
    return out


def recent_text(recent: list[dict]) -> str:
    return "\n".join(f"- {e['id']}: 유형 {e['format']} / wit {e['wit'] or '기록 없음'} / 두 번째 씬 첫 마디 {', '.join(e['first']) or '-'}" for e in recent) or "- 없음"


LOG_TO_STDERR = False  # JSON modes (--pending-json / --pick-code) keep stdout machine-readable


def log(msg: str) -> None:
    print(f"[{datetime.now(KST):%Y-%m-%d %H:%M:%S}] {msg}", flush=True, file=sys.stderr if LOG_TO_STDERR else sys.stdout)


def sb_client():
    from supabase import create_client
    cfg = get_supabase_config()
    return create_client(cfg["url"], cfg["key"])


def compact(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s or "").lower()


def plain_text(html: str) -> str:
    text = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", html or "", flags=re.I)
    text = re.sub(r"<br\s*/?>|</(p|h[1-6]|li|tr|div)>", "\n", text, flags=re.I)
    text = htmllib.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", text)).strip()


def numbers_in(text: str) -> set[str]:
    """Numbers as written, commas dropped ('2,394' → '2394'); single digits ignored (counts like '3가지')."""
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text or "") if len(n.replace(",", "")) >= 2}


def unsupported_numbers(plan: dict, body: str) -> set[str]:
    """Digits shown on screen or in the comment that the post doesn't contain (tts spells numbers out, so it is skipped)."""
    said = " ".join([h.get("text", "") for h in plan.get("hooks", [])] + list(plan.get("cover", []))
                    + [plan.get("pinned_comment", "")]
                    + [" ".join(s.get("text", [])) + " " + s.get("screen", "") for s in plan.get("scenes", [])])
    return numbers_in(said) - numbers_in(body)


# Scope/emphasis words a plan may use only when the post says them (plan_rules v3.2); '전부'/'항상' stay prompt-only (common in empathy lines).
CLAIM_WORDS = ("전 차종", "전차종", "모든 차", "무조건", "누구나", "100%")


def unsupported_claims(plan: dict, body: str) -> set[str]:
    """Claim words anywhere in the plan (tts included) that the post doesn't contain."""
    said = json.dumps({k: plan.get(k) for k in ("hooks", "cover", "scenes", "pinned_comment")}, ensure_ascii=False)
    return {w for w in CLAIM_WORDS if w in said and w not in body}


def ask_claude(prompt: str) -> str | None:
    if not CLAUDE_CLI.exists():
        return None
    from solo_common.claude_cli import ask_cli

    return ask_cli(prompt, cli=CLAUDE_CLI, timeout=480)


def parse_json(raw: str | None) -> dict | None:
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def shorts_link(slug: str, post_id: int, n: int) -> str:
    q = urllib.parse.urlencode({"utm_source": "youtube", "utm_medium": "shorts",
                                "utm_campaign": f"wp{post_id}", "utm_content": f"s{n}"})
    return f"{SITE}/blog/{urllib.parse.quote(slug)}?{q}"


NAVER_STATES = Path.home() / "projects/_data/rentailor/work/content-engine/naver"   # content-engine Naver post states, read only
NAVER_MODES = ("deep", "guide", "tracker")  # guide added 2026-11-23 (shorts restart Q2); digest dropped 2026-12-02 (owner: too many alerts)
WP_SHORTS_CATEGORIES = (14, 5)  # 자료집, 차종 정보 only — tips/news posts get no Shorts plan (owner decision 2026-12-02)
DEFER_NOTIFY = False  # scheduled --recent drafts silently; the morning batch (--morning) posts up to MORNING_MAX to Discord
MORNING_MAX = 5


def naver_link(url: str, key: str, n: int) -> str:
    q = urllib.parse.urlencode({"utm_source": "youtube", "utm_medium": "shorts", "utm_campaign": key, "utm_content": f"s{n}"})
    return f"{url}?{q}"


def naver_plain(body: str) -> str:
    """Naver draft markup → plain text: link/photo marks out, {{강조:…}} kept as text."""
    text = re.sub(r"\[\[[^\]]*\]\]", " ", body or "")
    text = re.sub(r"\{\{강조:([^}]*)\}\}", r"\1", text)
    text = re.sub(r"https?://\S+", " ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def naver_supported(sb) -> bool:
    try:
        sb.table("shorts_plans").select("naver_key").limit(1).execute()
        return True
    except Exception:  # noqa: BLE001 — column not there yet (migration not applied)
        return False


def naver_posts(hours: int) -> list[dict]:
    since = (datetime.now(KST) - timedelta(hours=hours)).isoformat(timespec="seconds")
    out = []
    for p in sorted(NAVER_STATES.glob("*.json")) if NAVER_STATES.exists() else []:
        try:
            st = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if st.get("status") == "published" and st.get("mode") in NAVER_MODES and st.get("naver_url") and (st.get("published_at") or "") >= since:
            out.append(st)
    return out


def process_naver(st: dict, sb, dry_run: bool = False) -> str:
    key, url, title = st["key"], st["naver_url"], st["title"]
    body = naver_plain(st["body"])
    scripts = draft_scripts(title, body, st.get("keyword") or title)
    codes = next_codes(sb, len(scripts)) if not dry_run else [f"S?{i}" for i in range(1, len(scripts) + 1)]
    for i, (s, code) in enumerate(zip(scripts, codes), 1):
        s.update(n=i, code=code, link=naver_link(url, key, i), blog_url=url)
    plan = {"wp_post_id": None, "naver_key": key, "naver_url": url, "blog_slug": key, "title": title,
            "scripts": scripts, "script_status": "generated", "script_error": None}
    if dry_run:
        print("\n\n".join(format_discord(plan)))
        return "dry-run"
    sb.table("shorts_plans").upsert(plan, on_conflict="naver_key").execute()
    if DEFER_NOTIFY:
        return "generated (notice deferred to morning batch)"
    try:
        mid = notify(plan, None)
        if mid:
            sb.table("shorts_plans").update({"discord_message_id": mid, "scripts": plan["scripts"]}).eq("naver_key", key).execute()
    except Exception as e:  # noqa: BLE001 — the plan is saved; Discord is best effort
        log(f"{key}: discord failed: {e}")
    return "generated"


def process_recent_naver(sb, hours: int) -> None:
    if not naver_supported(sb):
        return
    posts = naver_posts(hours)
    if not posts:
        return
    done = {r["naver_key"] for r in (sb.table("shorts_plans").select("naver_key").in_("naver_key", [p["key"] for p in posts]).execute().data or [])}
    from solo_common.evidence_body import MIN_FACT_NUMBERS, fact_numbers
    fails_path = DATA_DIR / "shorts" / "fails.json"
    fails = json.loads(fails_path.read_text()) if fails_path.exists() else {}
    for st in posts:
        if st["key"] in done:
            continue
        nums = fact_numbers(naver_plain(st["body"]))
        if len(nums) < MIN_FACT_NUMBERS:
            log(f"{st['key']}: skipped — key numbers {len(nums)} < {MIN_FACT_NUMBERS}")
            continue
        try:
            log(f"{st['key']}: {process_naver(st, sb)}")
            fails.pop(st["key"], None)
        except LLMCooldownError as e:  # Claude and Codex both limited: skip this run, not a failure of the post
            log(f"{st['key']}: skipped — {e}")
            break
        except Exception as e:  # noqa: BLE001
            n = fails.get(st["key"], 0) + 1
            fails[st["key"]] = n
            log(f"{st['key']} failed ({n}): {e}")
            if n >= fail_limit(e):
                sb.table("shorts_plans").upsert({"wp_post_id": None, "naver_key": st["key"], "naver_url": st["naver_url"], "blog_slug": st["key"],
                                                 "title": st["title"], "script_status": "failed", "script_error": str(e)[:300]},
                                                on_conflict="naver_key").execute()
                fails.pop(st["key"], None)
        fails_path.parent.mkdir(parents=True, exist_ok=True)
        fails_path.write_text(json.dumps(fails, indent=1))


def find_candidate(title: str, published: datetime) -> tuple[dict | None, dict | None]:
    """The picked Discord candidate this post came from (keyword in title), with its day's state."""
    t = compact(title)
    for d in (published, published - timedelta(days=1), published - timedelta(days=2)):
        p = CAND_DIR / f"{d:%Y-%m-%d}.json"
        if not p.exists():
            continue
        state = json.loads(p.read_text(encoding="utf-8"))
        for it in state.get("items", []):
            if it.get("status") in ("selected", "auto_selected") and (
                    compact(it.get("keyword")) in t or compact(it.get("title")) == t):
                return it, state
    return None, None


def wiki_background(title: str, keyword: str) -> str:
    """Wiki context for the post (owner 2026-11-14): why it matters / common confusion, for hooks and empathy lines.
    Same code the blog writers use (wiki_context); numbers are already masked there and the number check below still
    drops any on-screen digit the post itself does not contain. SHORTS_WIKI_BG=0 turns it off."""
    if os.environ.get("SHORTS_WIKI_BG", "1") == "0":
        return ""
    try:
        from datetime import date
        import wiki_context as wc
        root = wc._root()
        if not root:
            return ""
        # 2026-12-03 owner: same wiki pages + warehouse data-flow lines the WordPress writer gets ('shorts' profile, numbers masked)
        bg = wc.writer_context(keyword or title, title, numbers="mask", today=date.today(), profile="shorts", head=False)
        if bg:
            return bg[:2600]
        text = f"{title} {keyword}"
        toks = {x for x in re.split(r"[\s·,/()\[\]'\"“”‘’?!.~…]+", text) if len(x) >= 2}
        toks |= {re.sub(r"(리콜|장기렌트|렌트|가격|할인|출시|시승기|중고)$", "", x) for x in toks}
        return wc.context_for(toks, title, date.today(), root)[:1200]
    except Exception as e:  # noqa: BLE001 — background is optional; the script is drafted from the post anyway
        log(f"  wiki background skipped: {e}")
        return ""


# Rentailor = domestic cars + Tesla; imports belong to Imporis (owner, 2026-11-23 after S43 GLB / S44 BYD plans).
IMPORT_WORDS = ("수입차", "수입 ", "벤츠", "메르세데스", "BMW", "아우디", "폭스바겐", "볼보", "폴스타", "BYD", "비야디", "씨라이언", "돌핀", "아토3",
                "렉서스", "토요타", "도요타", "혼다", "포르쉐", "MINI", "미니 쿠퍼", "랜드로버", "재규어", "링컨", "캐딜락", "지프", "푸조",
                "포드", "마세라티", "페라리", "람보르기니", "벤틀리", "롤스로이스", "지커", "샤오미", "GLB", "GLC", "EQE", "EQS", "EQA", "EQB", "iX", "Q4", "Q8")
IMPORT_RULE = ("\n\n[주인공 차 제한] 렌테일러는 국산차(현대·기아·제네시스·KGM·르노코리아·쉐보레)와 테슬라만 다룬다. "
               "수입차(벤츠·BMW·아우디·볼보·폴스타·BYD·렉서스 등)를 주인공·표지·훅·목표로 삼은 기획은 만들지 마라. "
               "글에 국산차 이야기가 없으면 기획 수를 줄여도 된다.")


def import_words(p: dict) -> list:
    """Import-car words in the plan's cover, hooks and goal (the parts that pick the hero car)."""
    text = " ".join([" ".join(p.get("cover") or []), " ".join(h.get("text", "") for h in p.get("hooks") or []),
                     json.dumps(p.get("goal") or {}, ensure_ascii=False)])
    return [w for w in IMPORT_WORDS if w in text]


def draft_scripts(title: str, body: str, keyword: str, n: int = 2) -> list[dict]:
    """Shorts plans in the /shorts gate-1 shape, plus the flat fields the ERP and Discord show (hook, beats, caption)."""
    recent = recent_episodes()
    banned = {e["wit"] for e in recent[:2] if e["wit"]}
    banned_formats = {e["format"] for e in recent[:2]}
    prompt = PROMPT.format(n=n, title=title, body=body[:12000], length=RULES["length"], rules=rules_text(keyword),
                           wits=" / ".join(WITS), recent=recent_text(recent), formats=formats_text(),
                           common=common_text(), recommend=recommend_text()) + IMPORT_RULE
    bg = wiki_background(title, keyword)
    if bg:
        prompt += ("\n\n[위키·데이터 흐름 맥락 — 시청자가 왜 궁금해하는지·흔한 오해·최근 흐름을 이해하는 배경용. 공감 대사·훅의 각도에만 참고하고, "
                   "화면 숫자·사실 주장은 위 글 본문에 있는 것만 쓴다. 위키에만 있는 새 사실을 대본에 넣지 마라]\n" + bg)
        log(f"  wiki background {len(bg)} chars")
    raw = ask_claude(prompt)
    data = parse_json(raw)
    if not data or not isinstance(data.get("plans"), list):
        raise RuntimeError("no plans in model output")
    kept = []
    for p in data["plans"]:
        scenes = p.get("scenes") or []
        fmt = p.get("format")
        if fmt not in PICKABLE or fmt in banned_formats:
            log(f"  drop plan (format {fmt!r} not pickable or used in the last 2 episodes {sorted(banned_formats)})")
            continue
        beats = FORMATS[fmt]["beats"]
        if len(p.get("hooks") or []) < 1 or len(scenes) != len(beats) or len(p.get("cover") or []) != 3:
            log(f"  drop plan (shape: hooks={len(p.get('hooks') or [])} scenes={len(scenes)} (format {fmt} wants {len(beats)}) cover={len(p.get('cover') or [])})")
            continue
        ref_ids = [r["id"] for r in FORMATS[fmt].get("refs", [])]
        if p.get("reference") not in ref_ids:
            p["reference"] = ref_ids[0] if ref_ids else None
        for sc, (beat, _) in zip(scenes, beats):
            sc["beat"] = beat
            sc["text"] = [t for t in (sc.get("text") or []) if t]
        if p.get("wit") not in WITS or p["wit"] in banned:
            log(f"  drop plan (wit {p.get('wit')!r} missing or used in the last 2 episodes {sorted(banned)})")
            continue
        imp = import_words(p)
        if imp:
            log(f"  drop plan (import car {imp}): {p['hooks'][0].get('text')}")
            continue
        claims = unsupported_claims(p, body)
        if claims:
            log(f"  drop plan (claim words not in post: {sorted(claims)}): {p['hooks'][0].get('text')}")
            continue
        bad = unsupported_numbers(p, body)
        if bad:
            log(f"  drop plan (numbers not in post: {sorted(bad)}): {p['hooks'][0].get('text')}")
            continue
        p["pinned_comment"] = (p.get("pinned_comment") or "").strip() or f"{title} — 자세한 내용은 렌테일러 블로그에서 확인하세요."
        p["hook"] = p["hooks"][0].get("text", "")
        p["caption"] = " / ".join(p["cover"])
        p["beats"] = [{"sec": sec, "line": f"[{sc['beat']}] {' / '.join(sc['text'])} — {sc.get('tts', '')}"}
                      for sc, (_, sec) in zip(scenes, beats)]
        kept.append(p)
    if not kept:
        raise RuntimeError("no usable plan (shape or numbers not in the post)")
    return kept


def next_codes(sb, count: int) -> list[str]:
    """Pick codes S1, S2, … are global (unlike day-scoped B codes) so a late reply still finds its plan."""
    top = 0
    for r in (sb.table("shorts_plans").select("scripts").execute().data or []) if sb else []:
        for s in r.get("scripts") or []:
            m = re.fullmatch(r"S(\d+)", s.get("code") or "")
            top = max(top, int(m.group(1))) if m else top
    return [f"S{top + i}" for i in range(1, count + 1)]


def format_discord(plan: dict) -> list[str]:
    code = f"{plan['candidate_code']} " if plan.get("candidate_code") else ""
    head = [f"🎬 {code}발행됨 → 쇼츠 기획 {len(plan['scripts'])}개", f"   {plan['title']}"]
    if plan.get("shorts_score") is not None:
        head.append(f"   쇼츠 점수 {plan['shorts_score']}")
    codes = " 또는 ".join(f"`{s['code']}`" for s in plan["scripts"])
    head.append(f"   만들 기획 메시지 아래 {PICK_EMOJI}를 누르거나 번호로 답해 주세요 (예: {codes}) → 제작 카드가 준비되면 Claude에서 `/shorts`")
    msgs = ["\n".join(head)]
    for s in plan["scripts"]:
        lines = [f"**{s['code']}** 훅: \"{s['hook']}\""]
        lines += [f"   다른 훅({h.get('type', '')}): \"{h.get('text', '')}\"" for h in s.get("hooks", [])[1:]]
        lines.append(f"   표지: {s.get('caption', '')}")
        lines.append(f"   목표: {s.get('goal', {}).get('sentence', '')}")
        if s.get("format"):
            ref = f" · 기준 https://youtube.com/shorts/{s['reference']}" if s.get("reference") else ""
            lines.append(f"   유형: {s['format']} {FORMATS.get(s['format'], {}).get('name', '')}{ref}")
        if s.get("wit"):
            lines.append(f"   위트: {s['wit']}")
        lines += [f"   {sc['beat']}: {' / '.join(sc.get('text', []))}" for sc in s.get("scenes", [])]
        msgs.append("\n".join(lines))
    return msgs


def notify(plan: dict, state: dict | None) -> str | None:
    cid = (state or {}).get("channel_id") or dc.find_channel(CHANNEL_NAME)
    if not cid:
        log(f"#{CHANNEL_NAME} channel not found — skip Discord")
        return None
    reply_to = ((state or {}).get("posts") or [None])[0]
    first = None
    for i, text in enumerate(format_discord(plan)):
        msg = dc.send(cid, text, reply_to=reply_to if i == 0 else None)
        first = first or msg.get("id")
        if i and msg.get("id"):  # one message per plan: the bot's ✅ under it is the pick button (owner 2026-11-23)
            plan["scripts"][i - 1]["discord_msg_id"] = msg["id"]
            try:
                dc.react(cid, msg["id"], PICK_EMOJI)
            except Exception as e:  # noqa: BLE001
                log(f"{plan['scripts'][i - 1].get('code')}: pick emoji failed: {e}")
    return first


def process_post(post: dict, sb, dry_run: bool = False) -> str:
    pid = post["id"]
    title = plain_text(post["title"]["rendered"])
    slug = urllib.parse.unquote(post["slug"])
    body = plain_text(post["content"]["rendered"])
    published = datetime.fromisoformat(post["date"]).replace(tzinfo=KST)
    cand, state = find_candidate(title, published)
    # Not from a Discord candidate: the post's slug is its target search phrase ("투싼가격" → "투싼가격")
    keyword = (cand or {}).get("keyword") or re.sub(r"-\d+$", "", slug).replace("-", " ")

    scripts = draft_scripts(title, body, keyword)
    codes = next_codes(sb, len(scripts)) if not dry_run else [f"S?{i}" for i in range(1, len(scripts) + 1)]
    for i, (s, code) in enumerate(zip(scripts, codes), 1):
        s.update(n=i, code=code, link=shorts_link(slug, pid, i), blog_url=f"{SITE}/blog/{urllib.parse.quote(slug)}")
    plan = {
        "wp_post_id": pid, "blog_slug": slug, "title": title,
        "candidate_date": f"{published:%Y-%m-%d}" if cand else None,
        "candidate_code": (cand or {}).get("code"),
        "shorts_score": (cand or {}).get("shorts_score"),
        "shorts_hook": (cand or {}).get("shorts_hook"),
        "data_ok": (cand or {}).get("data_ok"),
        "scripts": scripts, "script_status": "generated", "script_error": None,
    }
    if dry_run:
        print("\n\n".join(format_discord(plan)))
        return "dry-run"
    sb.table("shorts_plans").upsert(plan, on_conflict="wp_post_id").execute()
    if DEFER_NOTIFY:
        return "generated (notice deferred to morning batch)"
    try:
        mid = notify(plan, state)
        if mid:
            sb.table("shorts_plans").update({"discord_message_id": mid, "scripts": plan["scripts"]}).eq("wp_post_id", pid).execute()
    except Exception as e:  # noqa: BLE001 — the plan is saved; Discord is best effort
        log(f"post {pid}: discord failed: {e}")
    return "generated"


def wp_posts(params: dict) -> list[dict]:
    wp = get_wp_config()
    r = requests.get(wp["url"].rstrip("/") + "/wp-json/wp/v2/posts",
                     params={"_fields": "id,date,slug,title,content,categories", "status": "publish", **params},
                     auth=(wp["user"], wp["password"]), headers={"User-Agent": UA}, timeout=60)
    r.raise_for_status()
    return r.json()


PICK_EMOJI = "✅"
PICK_DAYS = 14
PICK_RE = re.compile(r"(?<![A-Za-z0-9])[Ss]\s?(\d{1,4})(?!\d)")  # never matches topic_selector's B codes


def find_script(sb, code: str) -> tuple[dict | None, dict | None]:
    for row in sb.table("shorts_plans").select("id,wp_post_id,naver_key,title,scripts").execute().data or []:
        for s in row.get("scripts") or []:
            if s.get("code") == code:
                return row, s
    return None, None


def prepare_episode(row: dict, script: dict, auto: bool = False) -> str:
    """Create the my-shorts episode card for this plan (stage plan, gate 1 pre-filled); returns the episode id."""
    payload = {"code": script["code"], "title": row["title"], "wp_post_id": row["wp_post_id"], "naver_key": row.get("naver_key"),
               **{k: script.get(k) for k in ("format", "reference", "wit", "goal", "hooks", "cover", "scenes", "pinned_comment", "link", "blog_url")}}
    if auto:
        payload["auto"] = True   # shorts.py prepare appends " (auto)" to the history note; the night run still sees "Discord pick"
    r = subprocess.run([str(MY_SHORTS / ".venv/bin/python"), "pipeline/shorts.py", "prepare"], cwd=MY_SHORTS,
                       input=json.dumps(payload, ensure_ascii=False), capture_output=True, text=True, timeout=300)
    m = re.search(r"prepared (\S+)", r.stdout)
    if r.returncode != 0 or not m:
        raise RuntimeError(f"shorts.py prepare failed: {(r.stderr or r.stdout)[-300:]}")
    return m.group(1)


def pick(sb, row: dict | None, script: dict | None, code: str, auto: bool = False) -> str:
    """Prepare the episode card for one picked plan (by S-code reply or ✅ under its message); returns the reply line."""
    if not script:
        return f"❓ {code}: 없는 쇼츠 기획 번호"
    if script.get("episode"):
        return f"ℹ️ {code}: 이미 준비됨 → {script['episode']}"
    try:
        ep = prepare_episode(row, script, auto=auto)
    except Exception as e:  # noqa: BLE001
        log(f"{code}: prepare failed: {e}")
        script["episode_failed"] = True  # no retry every minute; an S-code reply still retries
        sb.table("shorts_plans").update({"scripts": row["scripts"]}).eq("id", row["id"]).execute()
        return f"⚠️ {code}: 제작 카드 준비 실패 — 로그 확인 필요"
    script["episode"] = ep
    script.pop("episode_failed", None)
    sb.table("shorts_plans").update({"scripts": row["scripts"]}).eq("id", row["id"]).execute()
    log(f"{code}: prepared {ep}")
    guard_pick(row, script, auto=auto)
    return f"✅ {code} 제작 카드 준비 → {ep}\n   Claude(my-shorts 폴더)에서 `/shorts` 입력하면 기획 확인부터 이어집니다"


# ---- guardrail trial (2026-12-07): the owner's Shorts decisions, for the Day 7 verdict-vs-decision table ----------------
# Picking a plan = approve (its sibling scripts of the same post = reject). Shorts have no reject button: a plan sent in the
# morning batch and not picked by the next morning = expired (a later pick still logs approve; Day 7 reads the last one).
# Local ledger only (guardrail-test/shorts_decided.json) — nothing is written to Supabase.
GUARD_SINCE = datetime(2026, 12, 7, tzinfo=KST)   # plans sent before the trial are never counted
GUARD_EXPIRE_H = 20                               # 07:10 batch → next 07:10 sweep


def _guard_seen_path() -> Path:
    return Path(os.environ.get("GUARDRAIL_DIR", str(Path.home() / "projects/_data/rentailor/work/guardrail-test"))) / "shorts_decided.json"


def _guard_seen() -> dict:
    try:
        return json.loads(_guard_seen_path().read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _guard_mark(code: str, decision: str, by: str | None = None, **extra) -> None:
    from solo_common import guardrail
    guardrail.record_decision("shorts", f"shorts:{code}", decision, by=by or ("expiry" if decision == "expired" else "owner"), **extra)
    seen = _guard_seen()
    seen[code] = decision
    p = _guard_seen_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")


def msg_time(mid) -> datetime | None:
    """A Discord message id (snowflake) → when it was sent."""
    try:
        return datetime.fromtimestamp(((int(mid) >> 22) + 1420070400000) / 1000, tz=KST)
    except (TypeError, ValueError):
        return None


def guard_pick(row: dict, script: dict, auto: bool = False) -> None:
    try:
        if auto:   # unattended pick: ledger row by="switch" so the go-live report never counts it as owner agreement
            from solo_common import guardrail_switch
            guardrail_switch.decision("shorts", f"shorts:{script['code']}", "auto", title=row.get("title"), row_id=row.get("id"), why="auto-pick")
            return   # not in shorts_decided.json and no sibling "reject" rows: those are owner-only facts
        seen = _guard_seen()
        if seen.get(script["code"]) != "approve":
            _guard_mark(script["code"], "approve", title=row.get("title"), row_id=row.get("id"))
        for s in row.get("scripts") or []:
            if s is not script and s.get("code") and not s.get("episode") and s["code"] not in seen:
                _guard_mark(s["code"], "reject", title=row.get("title"), row_id=row.get("id"), why="sibling picked")
    except Exception as e:  # noqa: BLE001 — a ledger never costs the caller
        log(f"guardrail pick skipped: {type(e).__name__}: {e}")


def guard_expiry(rows: list, now: datetime | None = None) -> list:
    """[(code, row)] of plans sent since GUARD_SINCE, at least GUARD_EXPIRE_H hours ago, never picked and not logged yet (pure)."""
    now = now or datetime.now(KST)
    seen = _guard_seen()
    out = []
    for row in rows:
        scripts = row.get("scripts") or []
        if any(s.get("episode") for s in scripts):
            continue
        for s in scripts:
            t = msg_time(s.get("discord_msg_id"))
            if s.get("code") and t and t >= GUARD_SINCE and now - t >= timedelta(hours=GUARD_EXPIRE_H) and s["code"] not in seen:
                out.append((s["code"], row))
    return out


def guard_expiry_sweep(sb) -> None:
    try:
        since = (GUARD_SINCE - timedelta(days=1)).isoformat()
        rows = sb.table("shorts_plans").select("id,title,scripts").gte("updated_at", since).execute().data or []
        for code, row in guard_expiry(rows):
            _guard_mark(code, "expired", title=row.get("title"), row_id=row.get("id"), window=f"{GUARD_EXPIRE_H}h")
    except Exception as e:  # noqa: BLE001
        log(f"guardrail expiry sweep skipped: {type(e).__name__}: {e}")


def pending_plans(sb) -> list[dict]:
    """Plans a phone user can still start: recent rows, scripts generated, nothing uploaded, no sibling already picked."""
    since = (datetime.now(timezone.utc) - timedelta(days=PICK_DAYS)).isoformat()
    rows = (sb.table("shorts_plans").select("id,wp_post_id,naver_key,title,scripts,script_status,youtube_ids,updated_at")
            .gte("updated_at", since).order("updated_at", desc=True).execute().data or [])
    out: list[dict] = []
    for row in rows:
        scripts = row.get("scripts") or []
        if row.get("script_status") != "generated" or row.get("youtube_ids") or not scripts:
            continue
        if any(s.get("episode") for s in scripts):  # a sibling was already picked -> skip the whole row
            continue
        for s in scripts:
            if not s.get("code"):
                continue
            hooks = s.get("hooks") or []
            hook = (hooks[0].get("text") if hooks and isinstance(hooks[0], dict) else None) or s.get("hook") or ""
            fmt = s.get("format") or ""
            cover = s.get("cover") or s.get("caption") or ""
            if isinstance(cover, list):
                cover = " / ".join(str(c) for c in cover)
            scenes = [{"beat": sc.get("beat", ""), "screen": sc.get("screen", ""), "text": sc.get("text") or [], "tts": sc.get("tts", "")}
                      for sc in (s.get("scenes") or [])]
            out.append({
                "code": s["code"], "row_id": row["id"], "title": row.get("title") or "", "format": fmt,
                "format_name": FORMATS.get(fmt, {}).get("name", "") if fmt else "",
                "hook": hook, "cover": cover, "goal": (s.get("goal") or {}).get("sentence", ""),
                "scene_count": len(scenes), "scenes": scenes, "updated_at": row.get("updated_at"),
                "blog_url": s.get("blog_url") or "", "episode_failed": bool(s.get("episode_failed")),
            })
    return out


def poll_emoji_picks(sb, cid: str, owner: str) -> None:
    """Owner clicked the ✅ the bot put under a plan message (plans from the last PICK_DAYS days, not yet prepared)."""
    since = (datetime.now(timezone.utc) - timedelta(days=PICK_DAYS)).isoformat()
    rows = sb.table("shorts_plans").select("id,wp_post_id,naver_key,title,scripts").gte("updated_at", since).execute().data or []
    for row in rows:
        for script in row.get("scripts") or []:
            mid = script.get("discord_msg_id")
            if not mid or script.get("episode") or script.get("episode_failed"):
                continue
            try:
                if not dc.owner_reacted(cid, mid, PICK_EMOJI, owner):
                    continue
            except Exception as e:  # noqa: BLE001
                log(f"{script.get('code')}: reaction check failed: {e}")
                continue
            line = pick(sb, row, script, script["code"])
            try:
                dc.send(cid, line, reply_to=mid)
            except Exception as e:  # noqa: BLE001
                log(f"pick reply failed: {e}")


def poll_picks(sb) -> None:
    """Owner replies like `S5` in #콘텐츠기획 → prepare that plan's /shorts episode and reply (like B-code topic picks)."""
    path = DATA_DIR / "shorts" / "discord_state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(path.read_text()) if path.exists() else {}
    cid = state.get("channel_id") or dc.find_channel(CHANNEL_NAME)
    if not cid:
        return
    if not state.get("last_seen_id"):  # first run: start from now, never act on old history
        latest = dc.call("GET", f"/channels/{cid}/messages?limit=1") or []
        state.update(channel_id=cid, last_seen_id=latest[0]["id"] if latest else "0")
        path.write_text(json.dumps(state))
        return
    owner = state.get("owner_id") or dc.owner_id()
    state["owner_id"] = owner
    for msg in dc.messages_after(cid, state["last_seen_id"]):
        state["last_seen_id"] = msg["id"]
        path.write_text(json.dumps(state))  # persist first so a crash can't prepare twice
        if msg["author"].get("bot") or msg["author"]["id"] != owner:
            continue
        lines = []
        for code in dict.fromkeys(f"S{n}" for n in PICK_RE.findall(msg.get("content", ""))):
            row, script = find_script(sb, code)
            lines.append(pick(sb, row, script, code))
        if lines:
            try:
                dc.react(cid, msg["id"])
                dc.send(cid, "\n".join(lines), reply_to=msg["id"])
            except Exception as e:  # noqa: BLE001
                log(f"pick reply failed: {e}")
    poll_emoji_picks(sb, cid, owner)


CHANNEL_UPLOADS = "UUf3-xRL0ytlQm8ilgoq3bOw"  # uploads playlist of youtube.com/@렌테일러 (UCf3-xRL0ytlQm8ilgoq3bOw)
LINK_RE = re.compile(r"utm_campaign=wp(\d+)(?:[^\s]*?utm_content=s(\d+))?")
NAVER_LINK_RE = re.compile(r"utm_campaign=((?:digest|deep|guide|tracker)-[\w.-]+?)(?:&[^\s]*?utm_content=s(\d+)|[\s&]|$)")


def detect_uploads(sb) -> None:
    """Match new channel uploads to posts by the script link in the description (utm_campaign=wp{id}&utm_content=s{n})
    and add the video ID to that post's plan, so embed_pending puts it in the post — no ERP input needed."""
    from sources import get_env
    r = requests.get("https://www.googleapis.com/youtube/v3/playlistItems",
                     params={"part": "snippet,contentDetails", "playlistId": CHANNEL_UPLOADS, "maxResults": 50,
                             "key": get_env("YOUTUBE_API_KEY")}, timeout=30)
    r.raise_for_status()
    found: dict[int, list[tuple[int, str]]] = {}
    titles: dict[str, str] = {}
    for v in r.json().get("items", []):
        desc = v["snippet"].get("description") or ""
        m = LINK_RE.search(desc) or NAVER_LINK_RE.search(desc)
        if m:
            vid = v["contentDetails"]["videoId"]
            post = int(m.group(1)) if m.re is LINK_RE else m.group(1)   # WP post id, or a Naver state key
            found.setdefault(post, []).append((int(m.group(2) or 99), vid))
            titles[vid] = v["snippet"].get("title") or ""
    if not found:
        return
    try:
        register_clips(sb, titles)
    except Exception as e:  # noqa: BLE001 — the blog embed below must still run
        log(f"clip registration failed: {e}")
    wp_ids, naver_keys = [k for k in found if isinstance(k, int)], [k for k in found if isinstance(k, str)]
    rows = (sb.table("shorts_plans").select("id,wp_post_id,youtube_ids,script_error")
            .in_("wp_post_id", wp_ids).execute().data or []) if wp_ids else []
    if naver_keys and naver_supported(sb):
        rows += [{**r, "wp_post_id": r["naver_key"]} for r in (sb.table("shorts_plans").select("id,naver_key,youtube_ids,script_error")
                                                                .in_("naver_key", naver_keys).execute().data or [])]
    for row in rows:
        have = row.get("youtube_ids") or []
        new = [vid for _, vid in sorted(found[row["wp_post_id"]]) if vid not in have]
        if not new:
            continue
        patch = {"youtube_ids": have + new, "embedded": False, "updated_at": datetime.now(timezone.utc).isoformat()}
        if (row.get("script_error") or "").startswith("embed:"):
            patch["script_error"] = None  # new video → retry the embed
        sb.table("shorts_plans").update(patch).eq("id", row["id"]).execute()
        log(f"post {row['wp_post_id']}: found uploaded shorts {new}")


def register_clips(sb, titles: dict[str, str]) -> None:
    """List each public script-linked Short on the home and 렌트가이드 tabs (info_articles, content_type clip).
    Same shape as the clips added by hand in /admin/info; a video already listed (any link form) is left alone."""
    # 2026-11-05 (REN-99): one ilike query per video every 10 minutes → videos already confirmed are remembered
    # locally, and the rest are checked with a single query of YouTube links.
    cache_p = DATA_DIR / "shorts" / "registered_clips.json"
    try:
        known = set(json.loads(cache_p.read_text()))
    except (OSError, ValueError):
        known = set()
    todo = {v: t for v, t in titles.items() if v not in known}
    if not todo:
        return
    links = [r.get("link_url") or "" for r in (sb.table("info_articles").select("link_url")
                                               .eq("source_type", "youtube").limit(2000).execute().data or [])]
    for vid, title in todo.items():
        if any(vid in u for u in links):
            known.add(vid)
            continue
        title = re.sub(r"\s*#shorts\b", "", title, flags=re.I).strip()
        sb.table("info_articles").insert({
            "title": title, "link_url": f"https://youtube.com/shorts/{vid}", "source_type": "youtube",
            "content_type": "clip", "category": "car", "access": "free", "is_active": True, "display_order": 0,
        }).execute()
        log(f"clip listed on the site: {vid} {title}")
        known.add(vid)
    cache_p.parent.mkdir(parents=True, exist_ok=True)
    cache_p.write_text(json.dumps(sorted(known)))


EMBED_START, EMBED_END = "<!-- rt-shorts -->", "<!-- /rt-shorts -->"


def embed_block(title: str, video_ids: list[str]) -> str:
    frames = "\n".join(
        f'<iframe src="https://www.youtube.com/embed/{v}" width="315" height="560" title="{htmllib.escape(title)} 쇼츠 {i}" '
        f'loading="lazy" allowfullscreen></iframe>' for i, v in enumerate(video_ids, 1))
    return f"{EMBED_START}\n<h3>이 글의 쇼츠</h3>\n{frames}\n{EMBED_END}"


def embed_pending(sb) -> None:
    """Put uploaded Shorts (video IDs entered in the ERP) at the end of their WP post; replaces an earlier block."""
    rows = (sb.table("shorts_plans").select("id,wp_post_id,title,youtube_ids,script_error")
            .eq("embedded", False).neq("youtube_ids", "{}").not_.is_("wp_post_id", "null").execute().data or [])   # Naver rows: no WP post
    wp = get_wp_config()
    base, auth = wp["url"].rstrip("/") + "/wp-json/wp/v2/posts", (wp["user"], wp["password"])
    for r in rows:
        if (r.get("script_error") or "").startswith("embed:"):
            continue  # failed before; the ERP clears this when the IDs change
        pid = r["wp_post_id"]
        try:
            post = requests.get(f"{base}/{pid}", params={"context": "edit", "_fields": "content"}, auth=auth,
                                headers={"User-Agent": UA}, timeout=60).json()
            raw = re.sub(re.escape(EMBED_START) + r"[\s\S]*?" + re.escape(EMBED_END), "", post["content"]["raw"]).rstrip()
            res = requests.post(f"{base}/{pid}", json={"content": raw + "\n\n" + embed_block(r["title"], r["youtube_ids"])},
                                auth=auth, headers={"User-Agent": UA}, timeout=60)
            res.raise_for_status()
            if "youtube.com/embed/" not in res.json()["content"]["rendered"]:
                raise RuntimeError("WP removed the iframe (account lacks unfiltered_html?)")
            sb.table("shorts_plans").update({"embedded": True, "updated_at": datetime.now(timezone.utc).isoformat()}) \
                .eq("id", r["id"]).execute()
            log(f"post {pid}: embedded {len(r['youtube_ids'])} shorts")
        except Exception as e:  # noqa: BLE001
            log(f"post {pid}: embed failed: {e}")
            sb.table("shorts_plans").update({"script_error": f"embed: {str(e)[:280]}"}).eq("id", r["id"]).execute()


def verify_embeds(sb) -> None:
    """Self-heal: other jobs (blog_refresh, blog_images) rewrite the whole post body and drop the Shorts block.
    For each plan marked embedded, check the post still has every video; if not, mark it pending so
    embed_pending puts the block back in the same run."""
    rows = (sb.table("shorts_plans").select("id,wp_post_id,youtube_ids")
            .eq("embedded", True).neq("youtube_ids", "{}").not_.is_("wp_post_id", "null").execute().data or [])
    if not rows:
        return
    wp = get_wp_config()
    base, auth = wp["url"].rstrip("/") + "/wp-json/wp/v2/posts", (wp["user"], wp["password"])
    for r in rows:
        pid = r["wp_post_id"]
        try:
            post = requests.get(f"{base}/{pid}", params={"context": "edit", "_fields": "content,status"}, auth=auth,
                                headers={"User-Agent": UA}, timeout=60).json()
            if post.get("status") != "publish":
                continue  # merged/unpublished by blog_refresh — nothing to restore
            raw = post["content"]["raw"]
            if EMBED_START in raw and all(v in raw for v in r["youtube_ids"]):
                continue
            sb.table("shorts_plans").update({"embedded": False, "updated_at": datetime.now(timezone.utc).isoformat()}) \
                .eq("id", r["id"]).execute()
            log(f"post {pid}: shorts block missing (post rewritten) — re-embedding")
        except Exception as e:  # noqa: BLE001 — one bad post must not stop the others
            log(f"post {pid}: embed check failed: {e}")


def process_recent(hours: int) -> int:
    global DEFER_NOTIFY
    DEFER_NOTIFY = True
    sb = sb_client()
    try:
        poll_picks(sb)
    except Exception as e:  # noqa: BLE001 — never block script drafting
        log(f"pick polling failed: {e}")
    try:
        detect_uploads(sb)
    except Exception as e:  # noqa: BLE001 — never block script drafting
        log(f"upload detection failed: {e}")
    try:
        verify_embeds(sb)
    except Exception as e:  # noqa: BLE001 — never block script drafting
        log(f"embed check failed: {e}")
    try:
        embed_pending(sb)
    except Exception as e:  # noqa: BLE001 — never block script drafting
        log(f"embed step failed: {e}")
    try:
        process_recent_naver(sb, hours)
    except Exception as e:  # noqa: BLE001 — WP posts below must still run
        log(f"naver plans failed: {e}")
    after = (datetime.now(KST) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")
    posts = [p for p in wp_posts({"after": after, "per_page": 20})
             if set(p.get("categories") or []) & set(WP_SHORTS_CATEGORIES)]
    if not posts:
        return 0
    done = {r["wp_post_id"]: r for r in (sb.table("shorts_plans").select("wp_post_id,script_status,script_error")
                                         .in_("wp_post_id", [p["id"] for p in posts]).execute().data or [])}
    fails_path = DATA_DIR / "shorts" / "fails.json"
    fails_path.parent.mkdir(parents=True, exist_ok=True)
    fails = json.loads(fails_path.read_text()) if fails_path.exists() else {}
    skipped_path = DATA_DIR / "shorts" / "skipped_no_numbers.json"
    skipped = json.loads(skipped_path.read_text()) if skipped_path.exists() else {}
    from solo_common.evidence_body import MIN_FACT_NUMBERS, fact_numbers
    for p in posts:
        if p["id"] in done or str(p["id"]) in skipped:
            continue
        # REN-92: a post without key numbers makes a dull Shorts (episodes 15·16) — leave it out of planning
        nums = fact_numbers(plain_text(p["content"]["rendered"]))
        if len(nums) < MIN_FACT_NUMBERS:
            skipped[str(p["id"])] = {"title": plain_text(p["title"]["rendered"]), "numbers": sorted(nums),
                                     "at": datetime.now(KST).isoformat(timespec="seconds")}
            skipped_path.write_text(json.dumps(skipped, ensure_ascii=False, indent=1))
            log(f"post {p['id']}: skipped — key numbers {len(nums)} < {MIN_FACT_NUMBERS}")
            continue
        try:
            log(f"post {p['id']}: {process_post(p, sb)}")
            fails.pop(str(p["id"]), None)
        except LLMCooldownError as e:  # Claude and Codex both limited: skip this run, not a failure of the post
            log(f"post {p['id']}: skipped — {e}")
            break
        except Exception as e:  # noqa: BLE001
            n = fails.get(str(p["id"]), 0) + 1
            fails[str(p["id"])] = n
            log(f"post {p['id']} failed ({n}): {e}")
            if n >= fail_limit(e):  # give up: record it so the ERP shows the failure and we stop retrying
                sb.table("shorts_plans").upsert({
                    "wp_post_id": p["id"], "blog_slug": urllib.parse.unquote(p["slug"]),
                    "title": plain_text(p["title"]["rendered"]), "script_status": "failed",
                    "script_error": str(e)[:300]}, on_conflict="wp_post_id").execute()
                fails.pop(str(p["id"]), None)
        fails_path.write_text(json.dumps(fails, indent=1))
    return 0


def morning_batch(days: int = 2, dry_run: bool = False) -> int:
    """Send at most MORNING_MAX Shorts plans (two scripts per post) to Discord in one go; the rest are never sent."""
    sb = sb_client()
    if not dry_run:
        guard_expiry_sweep(sb)   # yesterday's batch first: plans nobody picked → 'expired' in the guardrail ledger
    since = (datetime.now(KST) - timedelta(days=days)).isoformat(timespec="seconds")
    rows = (sb.table("shorts_plans").select("id,wp_post_id,naver_key,title,scripts,shorts_score,candidate_code,discord_message_id")
            .eq("script_status", "generated").is_("discord_message_id", "null").gte("updated_at", since).execute().data or [])
    rows = [r for r in rows if r.get("scripts")]
    rows.sort(key=lambda r: (r.get("shorts_score") or 0), reverse=True)
    picks = rows[:MORNING_MAX]
    if not picks:
        log("morning batch: nothing to send")
        return 0
    cid = dc.find_channel(CHANNEL_NAME)
    if not cid:
        log(f"#{CHANNEL_NAME} channel not found — skip Discord")
        return 1
    head = f"🎬 오늘의 쇼츠 추천 {len(picks)}건 (후보 {len(rows)}건 중) — 만들 기획 아래 {PICK_EMOJI}를 누르거나 번호로 답해 주세요"
    if dry_run:
        print(head)
    else:
        dc.send(cid, head)
    for r in picks:
        plan = {"title": r["title"], "candidate_code": r.get("candidate_code"), "shorts_score": r.get("shorts_score"), "scripts": r["scripts"][:2]}
        msgs = format_discord(plan)[1:]  # skip the per-post header; one message per script
        first_id = None
        for i, script_msg in enumerate(msgs):
            text = (f"📝 {r['title']}\n" if i == 0 else "") + script_msg
            if dry_run:
                print(text, "\n")
                continue
            msg = dc.send(cid, text)
            first_id = first_id or msg.get("id")
            r["scripts"][i]["discord_msg_id"] = msg.get("id")
            try:
                dc.react(cid, msg["id"], PICK_EMOJI)
            except Exception as e:  # noqa: BLE001
                log(f"{r['scripts'][i].get('code')}: pick emoji failed: {e}")
        if not dry_run and first_id:
            sb.table("shorts_plans").update({"discord_message_id": first_id, "scripts": r["scripts"]}).eq("id", r["id"]).execute()
    # plans not picked today stay unsent; mark them so they are not carried into tomorrow's batch
    for r in rows[MORNING_MAX:]:
        sb.table("shorts_plans").update({"discord_message_id": "skipped-not-top5"}).eq("id", r["id"]).execute()
    log(f"morning batch: sent {len(picks)} of {len(rows)}")
    return 0


# ---- auto pick (2026-12-09 owner decision: "production is automatic, only publishing needs approval, one per day") -------
def owner_picked_today(today: str | None = None) -> list[str]:
    """Episode ids with a "Discord pick" history note dated today — owner picks and earlier auto picks alike (a rerun does nothing)."""
    today = today or datetime.now(KST).date().isoformat()
    out = []
    for f in sorted(EPISODES.glob("rentailor-*/episode.json")):
        try:
            card = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if any("Discord pick" in str(h.get("note")) and str(h.get("date", ""))[:10] == today for h in card.get("history") or []):
            out.append(f.parent.name)
    return out


def auto_pick_candidates(rows: list, today: str | None = None) -> list:
    """[(row, script)] best first: plans sent in this morning's batch and not started yet, by shorts_score desc then sent order.
    Skipped: rows not generated / with script_error, scripts already prepared or failed to prepare, scripts without scenes."""
    today = today or datetime.now(KST).date().isoformat()
    out = []
    for row in rows:
        if row.get("script_status") != "generated" or row.get("script_error") or row.get("youtube_ids"):
            continue
        if any(s.get("episode") for s in row.get("scripts") or []):
            continue
        for s in row.get("scripts") or []:
            t = msg_time(s.get("discord_msg_id"))
            if not (s.get("code") and t and t.date().isoformat() == today):
                continue
            if s.get("episode_failed") or not s.get("scenes") or not s.get("goal") or not s.get("hooks"):
                continue
            out.append((row, s))
    out.sort(key=lambda rs: (-(rs[0].get("shorts_score") or 0), int(rs[1].get("discord_msg_id") or 0)))
    return out


def auto_pick(dry_run: bool = False) -> int:
    from solo_common import guardrail_switch
    on = guardrail_switch.is_on("shorts")
    if not on:
        if not dry_run:
            log("auto-pick: shorts switch is off — nothing done")
            return 0
        print("[shorts switch is OFF: a live run would do nothing; showing what it would choose]")
    done = owner_picked_today()
    if done:
        log(f"auto-pick: already picked today ({', '.join(done)}) — nothing to do")
        return 0
    sb = sb_client()
    since = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    rows = (sb.table("shorts_plans").select("id,wp_post_id,naver_key,title,scripts,script_status,script_error,youtube_ids,shorts_score")
            .gte("updated_at", since).execute().data or [])
    cands = auto_pick_candidates(rows)
    if not cands:
        log("auto-pick: no eligible plan from this morning's batch")
        return 0
    row, script = cands[0]
    print(f"auto-pick: {len(cands)} eligible; top = {script['code']} {row['title']} (score {row.get('shorts_score')}, format {script.get('format')}, "
          f"{len(script.get('scenes') or [])} scenes)")
    for r, s in cands[1:4]:
        print(f"   next: {s['code']} {r['title']}")
    if dry_run:
        print("[dry-run] no episode, no ledger row, no Discord message")
        return 0
    msg = pick(sb, row, script, script["code"], auto=True)
    log(f"auto-pick: {msg}")
    if not script.get("episode"):
        return 1
    cid = dc.find_channel(CHANNEL_NAME)
    if cid:
        dc.send(cid, f"🤖 오늘 선택이 없어 추천 1위를 자동으로 골랐어요: {row['title']} — 오늘 밤 02:30 제작, 완성되면 공개 여부만 물어볼게요. 다른 걸 원하면 번호로 골라 주세요.")
    else:
        log(f"#{CHANNEL_NAME} channel not found — notice skipped")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recent", type=int, help="process posts published in the last N hours")
    ap.add_argument("--post-id", type=int, help="process one post")
    ap.add_argument("--dry-run", action="store_true", help="with --post-id: print only, no DB/Discord")
    ap.add_argument("--morning", action="store_true", help="send the daily Shorts recommendations (max 5) to Discord; with --dry-run prints only")
    ap.add_argument("--auto-pick", action="store_true", help="if the owner picked nothing today, start the top plan of this morning's batch (21:00 launchd); with --dry-run prints only")
    ap.add_argument("--picks", action="store_true", help="only handle Discord S-code picks (launchd every 5 min)")
    ap.add_argument("--naver-key", help="plans for one published content-engine Naver post (outbox/naver/<key>.json); --dry-run prints only")
    ap.add_argument("--pending-json", action="store_true", help="print plans not yet turned into an episode as a JSON list (read-only)")
    ap.add_argument("--pick-code", help="prepare the episode for one plan code (same as the Discord check-mark pick); prints one JSON line, no Discord")
    args = ap.parse_args()
    global LOG_TO_STDERR
    if args.pending_json:
        LOG_TO_STDERR = True
        print(json.dumps(pending_plans(sb_client()), ensure_ascii=False))
        return 0
    if args.pick_code:
        LOG_TO_STDERR = True
        code = args.pick_code.strip().upper()
        sb = sb_client()
        row, script = find_script(sb, code)
        msg = pick(sb, row, script, code)
        ep = (script or {}).get("episode")
        print(json.dumps({"ok": bool(ep), "code": code, "episode": ep, "message": msg}, ensure_ascii=False))
        return 0 if ep else 1
    if args.naver_key:
        st = json.loads((NAVER_STATES / f"{args.naver_key}.json").read_text(encoding="utf-8"))
        # live: one post's plans to shorts_plans + Discord (pilot runs, 2026-11-23); --recent stays the scheduled path
        print(process_naver(st, None, dry_run=True) if args.dry_run else process_naver(st, sb_client()))
        return 0
    if args.auto_pick:
        return auto_pick(dry_run=args.dry_run)
    if args.morning:
        return morning_batch(dry_run=args.dry_run)
    if args.picks:
        poll_picks(sb_client())
        return 0
    if args.post_id:
        posts = wp_posts({"include": args.post_id})
        if not posts:
            print("post not found")
            return 1
        print(process_post(posts[0], None if args.dry_run else sb_client(), dry_run=args.dry_run))
        return 0
    return process_recent(args.recent or 24)


if __name__ == "__main__":
    sys.exit(main())
