# 클로드 코드 토큰 추가 절약 후보 (2026-12-13)

> 측정 = jsonl 첫 요청 usage와 도구 호출 횟수(실측). 추정 = 글자 수 × 0.37(영문)·0.75(한글) 환산. 설정은 아직 아무것도 바꾸지 않았다.

## 1. 현재 첫 요청 크기 (실측)
| 환경 | 토큰 |
|---|---|
| 데스크톱 Opus, 12-13 정리 전 | 약 12.4~13.1만 |
| 데스크톱 Sonnet, 정리 후(이 세션) | 8.7만 |
| 폰 원격(claude remote-control, Opus) | 7.2만 |
| CLI(Sonnet) | 6.0~6.2만 |
| 자동화 러너(`--setting-sources ""` 등) | 1.1~3.5만 |

## 2. 8.7만의 내역 (추정, 합계 약 8.5만)
시스템 프롬프트 1.1만 · 내장 도구 1.7만 · 앱 MCP 도구 상세(artifacts 0.7만, iOS 시뮬레이터 0.4만, 기타 0.4만) · 지연 도구 이름 1.3만 · 스킬 목록 1.1만(123개) · CLAUDE.md×2+MEMORY 1.15만 · MCP 안내 0.4만 · 에이전트 목록 0.24만.

## 3. 후보표
| # | 후보 | 절약(추정 한 쪽) | 부작용 | 되돌리기 |
|---|---|---|---|---|
| 1 | CLI·폰 세션의 Artifact 내장 도구 끄기 (`CLAUDE_CODE_DISABLE_ARTIFACT=1`) — 크기 3.78만 자 실측, 사용 36회 | 폰 7.2→약 6.2만, CLI 6.0→약 5.0만 (약 1만) | CLI에서 Artifact 못 씀(데스크톱은 별개). 효과는 로그인 만료로 실험 못 함 | env 줄 삭제 |
| 2 | 안 쓰는 내장 도구 거부(`permissions.deny`에 이름만): Workflow(0회)·ReportFindings(2회)·플러그인 추천 3종 | 약 0.4~0.6만 | 해당 기능 못 씀 | deny 줄 삭제 |
| 3 | iOS 시뮬레이터 `control` 도구 거부 (사용 0회, 1.06만 자) | 약 0.4만 | iOS 앱 작업 때 다시 켜야 함 | deny 줄 삭제 |
| 4 | 중복·미사용 커넥터 끄기: Linear 커넥터(4bcb990b, 플러그인과 중복, 18회만), Sentry(0회), Drive(0회), chrome-devtools(0회) | 약 0.4~0.6만 | 12-13 사장님이 일부 다시 켠 것이라 재확인 필요 | 앱에서 다시 켜기 |
| 5 | 안 쓴 로컬 스킬 `skillOverrides: off` (bak-cleanup·vercel-react-best-practices·paseo-committee/handoff/plugin/help·skill-check) | 약 0.1만 | 자동 인식 안 됨, 직접 호출은 가능 | 설정 줄 삭제 |
| 6 | MEMORY.md 끝난 일 11줄 → MEMORY_ARCHIVE.md 이동 | 약 0.1~0.2만 | 옛 주제는 보관 목차에서 찾아야 함 | 줄 되옮기기 |
| 7 | 앱 설정 `prompt_suggestions` 끄기 | 답마다 모델 요청 1회 덜(양 미측정) | 다음 말 추천이 안 뜸 | 앱에서 켜기 |
| 8 | 유지: `autoCompactWindow: 200000` | 실측: 210K 초과 턴 3,022→0, 평균 맥락 234K→150K | — | — |
| 9 | 유지: `SUBAGENT_MODEL=sonnet` | 단, Agent 호출에 model을 적으면 그쪽이 이김 | — | — |
| 10 | 자동화 러너 중 `~/projects`에서 뜨는 Paseo식(7.7~9.8만)에 `--strict-mcp-config` 등 | 건당 약 5만↓ | 해당 러너가 MCP 필요하면 깨짐 | 플래그 삭제 |

합계(1~6 전부): 데스크톱 약 1.3~1.8만, 폰·CLI 약 1.5~2만 절약 추정. 사장님이 건드리지 말라 한 Remote Control·조직 플러그인은 제외.

## 4. 실사용 횟수 근거 (전체 기록)
Workflow 0 · ReportFindings 2 · ListAgents 24 · ReadNotifications 109 · ScheduleWakeup 27 · AskUserQuestion 405 · Artifact 36 · Sentry 0 · Drive 0 · chrome-devtools 0 · iOS 시뮬레이터 0 · computer-use 1 · Gmail 약 13 · Vercel 약 20 · Linear(플러그인) 400+.

## 5. 검증 못 한 것
- Artifact·deny 효과: CLI 로그인(OAuth) 만료로 전/후 실험 못 함. `/login` 뒤 재측정 필요.
- 도구 거부가 컨텍스트에서 빠지는지는 공식 문서(서브에이전트 답변) 기준, 직접 확인 전.
- 어드바이저 호출 비용·prompt_suggestions 비용은 미측정.
- `block_dangerous_sql` 훅 matcher가 데스크톱 Supabase 커넥터 이름(`mcp__a96c02c7-...`)을 빠뜨린 건은 별건(이 작업 범위 밖).

## 후속 적용 결과 (12-13 저녁)
- 커넥터(Gmail·Drive·Linear 커넥터·Sentry·Vercel·Browser·Chrome·Computer use): 사장님이 + 메뉴에서 끔. 필요할 때만 세션에서 켜고 쓴 뒤 끄는 규칙을 `~/.claude/CLAUDE.md`에 추가(백업 `.bak-20261213-connectors`).
- 스킬 이력(세션 기록 5,061개 + 자동 작업): 조직 플러그인 7개·egm·claude-code-setup 사용 0회. 자동 작업은 `--setting-sources ""`라 플러그인을 안 불러옴. Hyperframes(12회)·Productivity(Linear 도구)는 유지.
- 제거: 조직 플러그인 7개(사장님이 + 메뉴에서 제거), egm·claude-code-setup(settings.json `enabledPlugins` false, 백업 `.bak-20261213-trim4`), chrome-devtools MCP(`~/.claude.json`, 백업 `.bak-20261213-devtools`). paseo-help 되살림(`.bak-20261213-trim3`).
- 재측정: 정리 후 새 데스크톱 세션 첫 요청 76,268 토큰(정리 전 같은 계열 87,062). 조직 플러그인·egm·chrome-devtools 사라짐 확인.
- 되돌리기: 위 백업 파일을 원래 위치로 복사. 조직 플러그인은 플러그인 디렉터리에서 다시 설치.
