# ~/projects 폴더 규칙 (v1.7, 2026-11-13)

> 규칙 지도: [RULES_MAP.md](RULES_MAP.md) — 이 파일이 폴더·저장 위치 규칙의 원본이다.
> v1.2 (2026-11-11): 저장 위치 요약·파일명 언어 규칙 추가, 규칙 지도 연결.
> v1.3 (2026-11-13): 파일 데이터는 모두 데이터 창고 `~/projects/_data/<사업>/<종류>/<이름>` (§4) — 사장님 결정.
> v1.4 (2026-11-13): 3층 구조 — 엔진 층(`content-engine` 글·영상, `web-engine` 웹) · 사업 층(수집기·데이터 창구 = 데이터를 만드는 코드) · 데이터 창고. 사장님 결정, 근거 `cadam/docs/strategy/engines-and-business-folders-20261113.md`. 옮기는 중인 것은 §6 목록.
> v1.5 (2026-11-13): 폴더 이동 완료 반영(백업·로그 정리 스크립트 = `cadam/ops/`, 사이트 = `web-engine/cadam-web`), DATA_RULES v1.0 확정.
> v1.6 (2026-11-13): §0.1 새 폴더 만들 때 순서 추가 + 모든 세션 자동 점검 훅(`~/.claude/hooks/check_folder_rules.py`) 연결.
> v1.7 (2026-11-13): 지울 것 보관 장소를 `_archive/<날짜>/` 하나로 통일(`_trash`·`_meta/_trash`·`_meta/_archive`·`_meta/archive`·`_meta/tmp` 없앰), 이름 규칙·ERP 폴더 설명 갱신 규칙 추가, §0 새 프로젝트 문장 → §0.1 순서, §4.1 예외에 ERP `src/data` 추가, 홈 예외(`~/backups`·second-brain) 명시. 사장님 승인.

## 0. 저장 위치 요약
- 작업 산출물은 반드시 `~/projects/<프로젝트>/` 아래에 저장한다. 새 폴더 자리는 §0.1 순서로 고른다(새 최상위 폴더는 먼저 확인).
- 저장 금지 위치: 홈 루트 직속, `~/Downloads`, `~/Desktop`, `~/logs`, 도구 임시폴더(`/tmp`는 잠금 파일만 — `COLLECT_RULES.md`).
- 건드리지 않는 곳(도구가 관리): `~/.claude`, `~/.cursor`, `~/Library/Caches`, second-brain 볼트(`~/second-brain`, `~/second-brain-git` — 엔카 크롤러 launchd 기록도 여기), `~/.cadam-secrets`.
- 홈 루트에 남겨 두는 예외: macOS 기본 폴더(Documents·Pictures 등)·`Google Drive`. 그 밖의 홈 직속 폴더·파일은 위반. (옛 `~/backups/`는 2026-11-23 `_archive/2026-11-23/home-backups`로 옮김 — 사장님 승인)
- **데이터(수집 원본·이미지·작업 파일·백업)는 코드 폴더가 아니라 데이터 창고 `~/projects/_data/<사업>/<종류>/<이름>`에 둔다(§4).**
- 세션 인계 문서는 `~/projects/_meta/handoff/`. 위치가 모호하면 추측하지 말고 먼저 확인.
- **파일명 언어**: 거버넌스·문서 파일명은 한국어 허용. 코드·스크립트·데이터 파일명은 영어.

## 0.1 새 폴더 만들 때 (모든 세션 공통)
폴더를 만들기 전에 위에서부터 차례로 맞는 자리를 고른다. 이미 있는 자리에 들어가면 새 폴더를 만들지 않는다.
1. 데이터(수집 원본·사진·작업 파일·중간 결과·백업)인가? → `_data/<사업>/<collected|media|work|backups>/<이름>` (§4.1). 애매하면 `work/`.
2. 글·영상을 만드는 코드인가? → `content-engine/` (새 브랜드 = `content-engine/brands/<이름>/`, §3)
3. 사이트·ERP 코드인가? → `web-engine/` (§3.1)
4. 두 사업 이상이 쓰는 코드인가? → `_shared/solo_common`
5. 한 사업의 데이터를 만드는 코드인가? → 그 사업 폴더의 표준 틀 자리(`collect/ process/ check/ facts/ db/ knowledge/ manual/ services/ ops/ docs/ logs/`, §2)
6. 규칙·인계 문서인가? → `_meta/governance/`, `_meta/handoff/`
7. 위 어디에도 안 맞는 새 사업·새 프로젝트 → `~/projects/<새이름>/`을 §2 표준 틀로 만든다. **새 최상위 폴더는 사장님께 이름·자리를 먼저 확인**한다.
- 이름 (영어 소문자만, 공백·한글·대문자 금지 — 사람이 보는 문서 파일명만 한국어 허용):
  - 프로젝트·엔진·브랜드·데이터 묶음 폴더 = 낱말을 `-`로 (`keyword-scan`, `content-engine`, `shorts-references`)
  - 파이썬 패키지·모듈 폴더(코드가 `import`하는 폴더) = 낱말을 `_`로 (`solo_common`, `terms_crawler`) — 파이썬은 `-`를 import할 수 없다
  - 앞에 `_`가 붙은 이름은 최상위 공용 폴더(`_meta`·`_shared`·`_data`·`_archive`)만. 새로 만들지 않는다
  - 날짜가 들어가면 `YYYYMMDD`(파일)·`YYYY-MM-DD`(보관함 날짜 폴더)
  - 이미 있는 폴더는 이 규칙 때문에 이름을 바꾸지 않는다(바꾸면 경로가 깨짐) — 새로 만드는 것부터 적용
- 코드 폴더 안에 `data/`·`temp`·`tmp`·`_scratch`·`_trash`·`archive` 금지(예외: 사이트·ERP 빌드 입력 `src/data`). 지울 것은 `_archive/<날짜>/`, 임시 파일은 `_data/<사업>/work/<이름>`.
- 표준 틀에 없는 폴더를 새로 두면 그 프로젝트 `CLAUDE.md`(또는 README) 폴더 지도에 한 줄 적는다.
- ERP 파일 화면 설명: 새 폴더 이름이 ERP `/monitoring/files` 설명표에 없으면 `web-engine/cadam-erp/src/folder-descriptions.json`에 `"폴더이름": {title, desc}`를 더한다(이름이 같으면 모든 사업에 같이 보이므로 공통 이름으로 설명). 반영하려면 ERP 재배포(`scripts/deploy.sh`) — 재시작이라 사장님 승인 후, 다른 일과 묶어서 한 번에.
- 자동 점검: 모든 세션의 `mkdir`·새 폴더 파일 쓰기를 훅 `~/.claude/hooks/check_folder_rules.py`가 본다. 홈 바로 아래·`~/Downloads`·`~/Desktop`·`~/logs`는 막고, 나머지 어긋남은 알림만 준다. 스크립트·예약 작업이 만드는 폴더는 보지 못한다. 끄려면 `~/.claude/settings.json`의 해당 훅 줄을 지운다.

> 목적: 블로그 엔진·데이터 창고·수집 인프라를 사업(브랜드)별로 같은 모양으로 두고, 새 형식(브랜드)을 폴더 하나 추가로 붙인다.
> 근거 조사: 2026-11-10 전체 인벤토리 (`~/projects/cadam/docs/strategy/blog-engine-and-folders-20261110.md` §1).

## 1. 최상위 구조

```
~/projects/
  _meta/          공통 운영 OS: 규칙(governance/), 핸드오프(handoff/), 감사·점검 스크립트
  _shared/        공용 파이썬 라이브러리 패키지 `solo_common` (discord, notify, claude 호출, ego_browser, polite, config 로더,
                  창고 DB 접속, LLM 호출, 기사 본문 추출 — 두 프로젝트 이상이 쓰는 도구만)
  _data/          데이터 창고: <사업>/<collected|media|work|backups>/<이름> (§4) — 모든 파일 데이터
  _archive/       삭제 대기 보관함 — **지울 것을 두는 유일한 곳**: _archive/<YYYY-MM-DD>/<원래 경로 또는 묶음 이름>
                  + 날짜 폴더마다 MOVED.txt(무엇을·어디서·왜·언제 비울지). 7일간 문제 없으면 사장님 확인 후 비운다
                  보류 프로젝트도 여기로: _archive/paused-<이름>/ (+ README에 보류 날짜·재개 방법). `_paused/`는 2026-11-13 없앰
                  `_trash`·`archive`·`tmp`·`<날짜>-<설명>` 같은 다른 보관 폴더는 만들지 않는다(2026-11-13 모두 여기로 합침)
  ── 엔진 층: 사업이 없는 공용 생산 라인. 사업마다 다른 것은 brands/<브랜드>/ 설정만 ──
  content-engine/ 콘텐츠 엔진 — 글(blog)·영상(video) 두 라인, 모든 브랜드 공용 (§3). 옛 이름 blog-engine
  web-engine/     웹 묶음 — 사이트·ERP (§3.1). 임포리스 웹은 `imporis-web/`로 따로(2026-12-23)
  ── 사업 층: 그 사업의 데이터를 만드는 코드(수집기·점검·데이터 창구 facts_cli)와 문서 ──
  keyword-scan/   여러 사업이 쓰는 키워드 수집기(결과는 _data/shared)
  <사업>/          cadam = 렌테일러, import-lease = 임포리스, football-blog = 해외파 (재테크 money·자격증 cert는 2026-11-13부터 보류 → _archive/paused-*)
                  (폴더 이름은 바꾸지 않는다. 창고 이름과의 대응은 _data/README.md)
```
- 수집기는 **코드**라서 사업 폴더(git)에 둔다. 수집기가 만든 결과물만 데이터 창고로 간다. 창고에는 코드를 두지 않는다.

## 2. 사업(브랜드) 프로젝트 안의 모양 — 데이터를 만드는 코드 층

```
<사업>/                (2026-11-13 표준 틀 — 새 사업은 처음부터 이 모양, 기존 사업은 단계적으로 옮김)
  CLAUDE.md  README.md
  collect/     ① 수집기 (외부 → 원본). 수집기 하나 = 폴더 하나 또는 파일 하나
  process/     ② 가공·변환·DB 적재 (원본 → DB)
  check/       ③ 점검·감시·보고 (품질·알림)
  facts/       ④ 데이터 창구 facts_cli.py — 엔진·웹이 이 사업의 숫자를 받는 유일한 입구
  db/          ⑤ 스키마·마이그레이션 SQL
  knowledge/   ⑥ 규칙·프롬프트·사람이 쓴 맥락 메모 (비밀 제외)
  manual/      (선택) 사람이 입력하는 원본 표 — git에 넣는다
  services/    ⑦ (있을 때만) 상시 실행 서버
  ops/         ⑧ 백업·정리·일일 보고 스크립트 + launchd/ (설치본과 같은 plist 사본)
  docs/        ⑨ 운영 문서
  logs/        ⑨ 실행 기록 (git 제외)
```
- 사업 폴더에 두지 않는 것: 데이터 → `_data/<사업>/`, 글·영상 코드 → `content-engine`, 사이트·ERP → `web-engine`, 두 사업 이상이 쓰는 코드 → `_shared/solo_common`, 임시 작업 파일 → `_data/<사업>/work/<이름>` (코드 폴더 안 `_scratch`·`temp` 금지).
- 기존 사업의 현재 모양(2026-11-13 표준 틀 완료): **cadam** = `collect/ process/ check/ facts/ db/ knowledge/ services/ ops/ docs/ logs/` + 예외 `core/`(실행 설정 `config/`·렌테일러 공용 모듈 `scripts/common` — 여러 폴더가 같이 쓰는 것만, 옛 `cadam-pipeline/`); **football-blog** = `football/{collect,process,check,content}/`(파이썬 패키지라 한 단계 아래) + `facts/`(④) + `ops/`(⑧, launchd·tools) — brain 페이지는 데이터라 `_data/football/work/football-blog/brain`; **import-lease** = `collect/ process/ check/` + 예외 `shared/`(datapaths·bizday·migrate_from_cadam) + `db/ ops/ logs/ docs/` — 파일끼리 이름만으로 import하므로 각 파일 맨 위 한 줄이 네 폴더를 `sys.path`에 넣는다(2026-11-13 옛 `crawler/`를 나눔), `public/cars`는 사이트용이라 유지; **keyword-scan**(공용 수집기) = `collect/`(코드+`profiles/`, 파일끼리 import하므로 한 폴더) + `ops/`(run_daily.sh·launchd). 분석표: `cadam/docs/strategy/engines-and-business-folders-20261113.md` §8.
- 데이터(수집 원본·캐시·내보내기)는 이 폴더가 아니라 `_data/<사업>/...`(§4). 숫자 데이터의 원본은 로컬 PostgreSQL.
- 글·영상을 만드는 코드는 `content-engine`, 사이트·ERP 코드는 `web-engine`에 둔다(사업 폴더에 두지 않는다).
- 수집기 출력 규칙은 `cadam/collect/COLLECTOR_CONVENTION.md`를 따른다: 숫자 → PostgreSQL, 맥락 → second-brain, 사이트 노출값 → Supabase.
- 다른 프로젝트 폴더를 `sys.path`에 넣지 않는다(다른 프로젝트의 코드를 import하지 않는다). 공용 코드는 `_shared/solo_common`만.
- 다른 사업의 데이터가 필요하면 아래 **세 가지 길**로만 읽는다:
  1. DB (Supabase, 로컬 PostgreSQL schema)
  2. 내보내기 파일 (데이터 창고 `_data/<사업>/` 아래 JSON 등 — 읽기만)
  3. **데이터 창구 명령** — 그 사업이 내놓는 명령 하나를 실행해 JSON 답만 받는다. 계산 규칙은 그 사업 코드에 그대로 둔다.
     예: `cadam/facts/facts_cli.py <함수이름>` ← `content-engine/brands/rentailor/sources.py`가 부름.
     창구의 함수 이름·반환 모양을 바꾸면 부르는 쪽도 같이 고친다. 진행 기록은 stderr, 답(JSON)은 stdout 한 줄.
- 실시간 외부 조회(API 호출)처럼 "데이터"가 아닌 작은 도우미 코드가 양쪽에 필요하면 `solo_common`으로 옮긴다. 당장 못 옮겨 사본을 만들면 §6 목록에 적는다.

## 3. 콘텐츠 엔진 (글·영상)

```
content-engine/   (옛 이름 blog-engine, 2026-11-13 이름 변경)
  engine/         공통 단계: 대기열·상태, 자료 묶음, 초안, 검수, 재작성, 숫자 검증, 금액 표기, 중복 검사, 보류 스위치, 알림 (글·영상 같이)
  video/          영상 라인 공통: 이야기 검증(probe) → 구성 → 렌더(HyperFrames) → QA → 업로드, 기록·보류 (2026-11-13: 수동 쇼츠 작업 공간 = content-engine/video (옛 my-shorts, 자기 git), 자동 제작기 = brands/<브랜드>/video — 공통부 합치기는 쇼츠 과정 재설계 때)
  rules/          공통 규칙(common/)과 발행처별 형식 규칙(sites/<발행처>/) — 블로그별 규칙은 brands/<브랜드>/rules/ (지도: rules/README.md)
  publishers/     발행처: wordpress/, naver/, youtube/(영상), instagram/(추후)
  graphics/       표·그래프·카드 (blog_graphics), 설명 애니메이션 (explainer) — 실제 파일이 여기 있다(2026-11-10 `_shared`에서 되돌림)
  brands/
    <브랜드>/
      brand.yaml  채널(디스코드 채널·발행처·블로그 ID·카테고리), 일정, 보류 플래그 위치, 사용할 데이터 연결
      rules/      글쓰기·검수·재작성 규칙(브랜드 원본), kind/ 글 유형별 규칙, <발행처>/ 그 브랜드×발행처 전용 규칙, video/ 영상 규칙(plan_rules), CHANGELOG.md
      video/      그 브랜드 전용 영상 형식(make_*.py)
      sources.py  그 사업의 데이터 읽기(어댑터) — 데이터는 사업 프로젝트에 그대로 두고 읽기만
      topics.py   (선택) 글감 찾기
      (작업 파일은 여기 두지 않는다 → 창고 `_data/<사업>/work/content-engine/`, 코드는 `engine.outbox(brand)`로 경로를 얻는다)
  logs/           엔진 작업의 실행 기록 (git 제외)
  launchd/        엔진 작업의 launchd plist 원본 사본
  run.py          `run.py <brand> <command>` 하나로 실행
```
- 새 형식 추가 = `brands/<새이름>/` 폴더 하나(brand.yaml + rules/ + sources.py). 블로그만 하는 브랜드(money·cert·해외파)도 같은 모양이고, 영상은 나중에 `video/`만 더한다. 새 발행처 = `rules/sites/<발행처>/` + `publishers/<발행처>/`.
- 규칙 층: 두 블로그 이상이 글자 그대로 같이 쓰는 규칙만 공통·발행처 층으로 올린다. 층은 자동으로 합치지 않고, 지시문을 만드는 코드가 고른다.
- 브랜드마다 디스코드 채널을 하나 정해 그 브랜드의 글쓰기 알림은 전부 거기로(렌테일러 #콘텐츠기획, 해외파 #축구블로그).
- **무엇이 엔진 것이고 무엇이 사업 것인가**: 콘텐츠만 쓰는 파일(후보·초안·발행 상태·사진 작업·영상 회차·렌더)은 창고 `_data/<사업>/work|media/` 아래 엔진 이름 폴더. 홈페이지·ERP·수집기도 쓰는 자료(가격·시세·경기 기록·사진 원본)는 사업이 만든 창고 폴더에 두고 §2의 세 가지 길로 읽는다.

### 3.1 웹 묶음 (web-engine)
```
web-engine/
  cadam-web/      렌테일러 사이트 (Vercel이 GitHub에서 빌드 — 이 폴더의 push = 운영 배포).
  imporis-web/    임포리스 사이트 — 렌테일러와 분리해 따로 운영 (2026-12-23 사장님 결정, 옛 "렌테일러 사이트 안 구역" 결정을 대신함)
  cadam-erp/      ERP (이 맥에서 실행, scripts/deploy.sh — 재시작 승인 필요)
  _wt-car-publish/ _wt-rent-publish/   사이트 자동 반영용 작업 사본(지우지 않는다)
```
- 지금은 묶음 폴더일 뿐 공통 웹 코드는 없다. 두 사이트 이상이 같은 코드를 쓰게 되면 그때 `packages/`를 만든다.
- 실행 기록(로그)은 그 작업의 코드가 있는 프로젝트의 `logs/`에 둔다. 5MB 넘으면 주간 정리(`cadam/ops/cleanup_logs.sh`)가 줄인다.
- 공용 코드와 엔진 코드는 launchd가 쓰는 시스템 Python 3.9에서 돌아야 한다 (launchd 실행 방식은 WORK_RULES §8: `/bin/sh`로 감싸기).

## 4. 데이터 창고

### 4.1 파일 데이터 — `~/projects/_data` (2026-11-13)
```
_data/<사업>/<종류>/<이름>/
```
- 사업: `rentailor` · `imporis` · `football` · `shared`(여러 사업 공용). 새 사업은 영어 소문자 한 단어.
- 종류는 4가지만: `collected/`(수집기가 받아 온 원본) · `media/`(이미지·사진·영상·그래픽) · `work/`(프로그램 작업 파일·중간 결과·상태·보고서·로컬 DB·글 초안) · `backups/`(`auto/` 예약, `manual/` 일회성). 애매하면 `work/`.
- 이름: 그 데이터를 만드는 수집기·프로그램 이름 또는 묶음 이름(영어 소문자, `_`·`-`).
- 코드는 창고 경로를 직접 쓴다(코드 폴더 안 `data/` 금지). 이전 중 남긴 바로가기는 경로 교체 뒤 사업별로 지운다.
- 사람이 만든 작은 파일(설정·수동 연결표)은 창고 전용 git, 큰 사진·PDF는 git 밖.
- 예외: 사이트·ERP 빌드 입력 데이터(`web-engine/cadam-web/src/data`, `web-engine/cadam-erp/src/data`, 자동 반영 작업 사본 `web-engine/_wt-*/src/data` — 코드와 같이 빌드되므로 코드 폴더에 둔다), 세컨드 브레인 원문(읽기 전용).
- 안내: `~/projects/_data/README.md`.
- **맥 내장 디스크에 쌓지 않는다(2026-12-27 사장님 결정)**: 시험 화면 사진·렌더 중간 파일 같은 큰 임시 파일은 `/tmp`가 아니라 외장 `/Volumes/NVMe2T/tmp/<이름>`에 만든다(백업 안 함). 14일 지난 AI 대화 기록은 매일 06:10 `/Volumes/NVMe2T/ai-sessions`로 옮긴다(`_meta/scripts/archive_ai_sessions.py`, 비밀이 섞일 수 있어 `_data` 밖).

### 4.2 숫자 데이터

> 데이터 한 건을 어떻게 적고(카테고리·이용 등급·쓰는 곳), 언제 늘리고 줄이는지는 `DATA_RULES.md`(v1.0). 현황 화면은 인프라 지도 '데이터' 탭(`http://macmini:8795`, 만드는 코드 `cadam/ops/infra_map/data_map.py`).

- 숫자 데이터: 로컬 PostgreSQL 하나(현재 DB `cadam`). 사업마다 schema를 나눈다(`warehouse`=렌테일러, `data`=KOSIS, 해외파는 추후 `football`).
- 백업은 한 경로로: `cadam/ops/backup_cadam.sh` → `_data/rentailor/backups/auto/postgres/` (14일 매일 + 12주까지 일요일분) + iCloud 사본 주 1회 8개. 겹치는 백업은 없앤다. 백업 전체 규칙은 `SAFETY_RULES.md` §6.
- SQLite 등 옛 저장소는 이전이 확인되면 `_archive`로.

## 5. 정리·삭제 규칙

1. 다시 만들 수 있는 것(빌드 캐시 `.next`, `__pycache__`, 병합된 git worktree)은 바로 지운다. worktree는 `git worktree remove`.
2. 그 밖의 파일·폴더는 바로 지우지 않고 `_archive/<날짜>/원래경로`로 옮기고 그 날짜 폴더 `MOVED.txt`에 한 줄 적는다 → launchd·코드 참조가 없는지 확인 → 7일 뒤 목록을 사장님께 보여 주고 비운다.
3. 실행 중인 launchd가 가리키는 파일을 옮기면 같은 작업에서 plist도 고치고 다시 불러온다.
4. `rm -rf` 금지(전역 규칙). 비밀 파일(`.env`, `~/.cadam-secrets`, 발행 서버 `config.json`·쿠키)은 **옮기지도 복사하지도 않는다. 제자리에서 읽기만** 한다(읽는 쪽 코드에 그 경로를 적는다). 값은 화면·로그·git에 남기지 않는다.
5. 이동 전 해당 저장소에서 `checkpoint:` 커밋, 다른 세션의 미커밋 변경이 있으면 멈추고 보고.

## 6. 임시 연결·사본·남은 위반

- 이사할 때 남기는 임시 연결(폴더 링크, 옛 자리의 호환 파일), 어쩔 수 없이 만든 코드 사본, 아직 규칙을 어기는 곳은 전부 `~/projects/_meta/governance/COMPAT_LIST.md`에 적는다. 적지 않은 임시 연결은 만들지 않는다.
- 줄마다 **없애는 조건과 기한**을 적는다. 기한이 된 줄은 쓰는 곳 수를 다시 세어 0이면 없애고(삭제는 사장님 확인 후), 남아 있으면 기한을 새로 정한다.
- 2주마다 목록을 점검한다(다음 점검일은 목록 맨 위).

