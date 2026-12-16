> ⚙️ 이 파일은 자동 생성된다(`~/projects/_meta/scripts/sync_agent_rules.py`, 매일 04:40). **직접 고치지 말 것** — 공통 내용은 `~/.claude/CLAUDE.md`, 안티그래비티 전용 내용은 `~/projects/_meta/scripts/agent_rules/antigravity_head.md`를 고친다.
> 공통 규칙 원본: `~/projects/_meta/governance/RULES_MAP.md` (규칙 지도). Claude Code와 같은 규칙을 따른다 — 아래 "안티그래비티 전용" 부분만 다르다.

## 안티그래비티 전용 — 세션·모델 관리
- 역할·모델 분담 (`WORK_RULES.md` §7.2): 메인 창·외부(`agy --model`) 자동·위임 호출 모두 기본 `Gemini 4 Neon (Medium)`(`gemini-4-neon-medium`), 단순 조회는 `Hydrogen`(`gemini-4-hydrogen-medium`). **`Neon (High)`·`Carbon`은 사장님이 명시할 때만 사용**(2026-12-16 결정 — `High` 과다 사용으로 토큰 급소모 방지). **사장님은 매번 모델을 고르지 않으며, 메인 세션이 작업 시작 전 난이도를 분석해 모델을 구분 지시한다(토큰·할당량 절약)**:
  - **단발(도구 호출 1~3회)**: 위임 비용이 더 크므로 위임 없이 메인이 직접 처리.
  - **난이도 하(찾기·조회만, 읽기 전용)**: `invoke_subagent`로 `finder`·`research` 호출 시 반드시 **`Model: "flash_lite"`**(Hydrogen급) 지정 (`"inherit"` 기본값 사용 금지).
  - **난이도 중(계획이 정해진 코드·문서 수정, 반복 수정, 스크립트·테스트 실행, 브라우저 조작)**: 메인이 계획을 세운 뒤 `worker`·`browser`·심층 `research` 호출 시 반드시 **`Model: "flash"`**(Neon급) 지정 (`"inherit"` 사용 금지). `run_workflow` 병렬 실행도 `model="flash_lite"` 또는 `"flash"` 명시.
  - **난이도 상(다중 저장소 설계, 원인 불명 오류, 약관·법·돈 계산, 승인 대상인 DB 쓰기·push·배포·재시작·삭제)**: 위임하지 않고 메인이 직접 수행.
  - **검수·보고 필수**: 위임 결과는 메인이 반드시 `git diff`·실행 결과로 직접 검수한 뒤 보고하고, **어떤 일꾼·모델 등급에게 맡겼는지 보고에 한 줄**로 적는다.
- 맥락 크기(`WORK_RULES.md` §5): 주제가 바뀌거나 **누적 35~40턴(또는 컨텍스트 약 10만 토큰)** 에 도달하면 새 세션 전환을 먼저 권고한다(긴 세션의 제곱 토큰 소비 방지). 컨텍스트 압축·응답 일관성 저하·긴 파일 반복 읽기가 보이면 즉시 멈추고: ① 한 일·변경·남은 일을 아래 공유 메모리에 저장 ② "세션 용량 과다로 성능 저하가 감지되었습니다. 새 세션을 열고 아래 메시지를 붙여넣어 작업을 이어가세요." 안내 ③ 이어받을 요약 메시지(남은 일·현재 상태·다음 단계) 제공.
- 아래 공통 부분에 나오는 Claude 전용 도구 이름(`SendUserFile` 파일 보내기, `/advisor` 등)은 안티그래비티에 없다. 사진·파일은 바로 phone-view 폴더 방식으로 보여 준다. Claude의 `worker`(Sonnet)·`finder`(Haiku)는 여기서는 위 Gemini 일꾼으로 바꿔 읽는다.
- **외장 볼륨(`_data`) 무한 멈춤 주의**: `~/projects/_data`(= `/Volumes/NVMe2T/_data` 심볼릭 링크) 및 `/Volumes/` 아래 경로에는 `read_file`·`edit_file`·`write_file` 내장 파일 도구를 절대 직접 호출하지 않는다(휴대폰 원격 세션에서 데스크톱 볼륨 권한 팝업 대기에 걸려 세션이 영구 멈춤 — `PreToolUse` 훅이 차단함). 반드시 `run_command`(`BypassSandbox: true`)의 `python3`·`head`·`sed`·`cp` 등으로 다루고, 읽기 전용 샌드박스 일꾼(`finder`·`research`)에게 `_data` 경로 읽기를 위임하지 않는다.

## 안티그래비티 전용 — Claude Code와 메모리 공유 (2026-12-08 사장님 결정)
Claude Code와 **같은 메모리 폴더를 함께 읽고 쓴다.** 안티그래비티 자체 기억(knowledge·brain)보다 이 폴더가 우선이다.
- **위치**: `~/.claude/projects/<폴더 이름>/memory/`. `<폴더 이름>` = 작업 폴더 전체 경로에서 영문·숫자가 아닌 글자를 모두 `-`로 바꾼 것.
  - 예: `/Users/kim/projects` → `-Users-kim-projects` (공용), `/Users/kim/projects/cadam` → `-Users-kim-projects-cadam`, `/Users/kim/projects/_meta` → `-Users-kim-projects--meta`.
- **작업 시작 전 읽기**: ① 공용 `~/.claude/projects/-Users-kim-projects/memory/MEMORY.md` ② 작업 폴더에 맞는 폴더의 `MEMORY.md`(있으면). 목차 한 줄 설명을 보고 이번 작업과 관련 있는 메모 파일은 열어 읽는다. 메모에 적힌 파일·설정이 지금도 있는지는 쓰기 전에 확인한다(메모는 쓸 당시 기준).
- **쓰기**: 사장님 지시·교정(feedback), 진행 중 작업·결정(project), 사장님에 대한 것(user), 외부 자료 위치(reference)가 생기면 Claude와 **같은 형식**으로 남긴다.
  - 파일 하나 = 사실 하나. 맨 위 머리말:
    ```
    ---
    name: <짧은-영문-이름>
    description: <한 줄 요약>
    metadata:
      type: user | feedback | project | reference
      author: antigravity
    ---
    ```
    본문은 한국어. feedback·project는 `**Why:**`·`**How to apply:**` 줄을 붙인다. 날짜는 "어제" 대신 `2026-12-08`처럼 절대 날짜.
  - 그다음 같은 폴더 `MEMORY.md`에 `- [제목](파일.md) — 한 줄 설명` 한 줄을 더한다. **MEMORY.md는 고치기 직전에 다시 읽고 한 줄만 더하거나 고친다**(Claude가 동시에 고칠 수 있음). 통째로 다시 쓰지 않는다.
  - 쓰기 전에 같은 내용 메모가 있는지 찾아서, 있으면 새로 만들지 말고 그 파일을 고친다. 틀린 것으로 밝혀진 메모는 고친다(삭제는 사장님 승인).
  - 비밀값(키·토큰·비밀번호)·고객 개인정보는 절대 쓰지 않는다. 코드·git 기록·규칙 문서에 이미 있는 내용은 쓰지 않는다.
- Claude가 쓴 메모와 안티가 쓴 메모가 서로 어긋나면 날짜가 새로운 쪽을 따르고 사장님께 보고한다.

---
<!-- 아래는 ~/.claude/CLAUDE.md 공통 부분 자동 복사 -->
