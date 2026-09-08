# ChatGPT / Oracle 자연어 라우팅 — 상세 규정 (DungeonExplorers 전용)

> **이 문서는 `AGENTS.md`의 "ChatGPT / Oracle 자연어 라우팅" 절에서 분리된 전문(全文)이다.**
> `AGENTS.md`에는 **트리거 표와 필수 게이트만** 남아 있다. GPT/Oracle 모드를 실제로 실행하기
> 직전에 이 문서를 **반드시 Read** 한다. 트리거 판정은 `AGENTS.md`만으로 가능하지만,
> **실행 절차·제약·실패 처리는 이 문서에만 있다.**
>
> 분리 사유: `AGENTS.md`가 Claude Code의 메모리 파일 40,000자 제한을 초과했다(42,555자).

---

## 1. 웹 GPT 워크플로우 데이터 경로 (필수)

- `chatgpt-thinking-browser`, `chatgpt-pro-plan-handoff`, `web-multi-gpt`,
  `chatgpt-deep-research-browser` 등 웹 GPT / Oracle 플러그인이 생성하는 mission,
  request·response JSON, stage·workflow 상태, 결과 수확물, 감사 로그 등의 실행 데이터는
  **모두 `.ai-bridge/` 아래에 저장한다.**

이 규정은 `C:\DungeonExplorers`에서 사용자가 모드나 같은 뜻의 자연어를
명시적으로 요청했을 때 적용한다. 요청을 설명만 하지 말고 해당 설치 스킬을 사용해
즉시 실행한다. 모드가 언급되지 않은 일반 작업은 임의로 웹 GPT에 넘기지 않는다.

## 2. 호스트 Codex/CLI의 DevSpace 직접 사용 금지 (모든 모드)

> `AGENTS.md` 최상단 `HOST CODEX / DEVSPACE BOUNDARY (HIGHEST PRIORITY)` 절과 동일한 규정이다.
> 그쪽이 정본이며 항상 로드된다. 아래는 GPT 모드 맥락에서의 상세다.

- 이 금지는 일반 로컬 작업뿐 아니라 사용자가 GPT `direct`, `plan`,
  `review`, `edit`, `orchestrator`, `deep-research`, comprehensive 또는 Web
  Multi를 명시한 경우에도 동일하게 적용한다. 명시적 웹 모드는 Oracle
  제출을 허용할 뿐, 호스트 Codex가 `codex_apps.devspace.*`로 사전 조사하거나
  스킬·참고 문서를 로드하도록 허용하지 않는다.
- 호스트에 MSW `Skill` 도구가 없더라도 DevSpace로 대체하지 않는다. 웹
  워크플로우라면 해당 Foundation/domain 스킬 로드는 Oracle이 제출한
  ChatGPT 단계가 담당한다. 로컬 작업이라면 이용 불가능한 호스트 도구를
  정확히 보고하고 중단한다.
- Oracle 제출 상태가 호스트 실행 기록에 영속되기 전에 발생한
  `codex_apps.devspace.open_workspace/read/search` 호출은 규정 위반이며 그
  결과를 작업 근거로 사용하지 않는다.
- 사용자가 트리거 표의 GPT/Oracle 모드를 명시적으로 요청하지 않은 일반 코드 작업에서는
  `codex_apps.devspace.*`, `@DevSpace`, DevSpace MCP를 직접 호출하지 않는다.
- 로컬 Codex/CLI 에이전트는 프로젝트 파일을 로컬 파일 시스템의 검색·읽기·편집 도구로
  직접 처리한다. 스킬 및 참고 문서 로드도 DevSpace를 우회하지 않고 로컬에서 수행한다.
- DevSpace는 명시적인 GPT/Oracle 요청으로 Oracle이 웹 대화를 시작한 뒤, 해당 ChatGPT
  웹 대화가 `C:\DungeonExplorers`에 접근할 때만 사용한다.
- 이 제한은 Maker MCP나 MSW 공식 MCP 사용을 금지하지 않는다. 런타임·빌드·Maker 검증은
  기존 프로젝트 규정에 따라 해당 MCP를 계속 사용한다.

## 3. 제출 공통 규칙

모든 GPT/브라우저 제출 전에 `chatgpt-question-designer`를 먼저 사용한다. Pro 이외의 일반 모드
(`direct`, `plan`, `review`, `edit`, `orchestrator`, `deep-research`, comprehensive,
Web Multi-GPT)는 Oracle과 등록된 `@DevSpace`를 사용한다. 일반 제출의 작성란에는
`@DevSpace`와 `C:\DungeonExplorers` 아래의 절대 UTF-8 mission 경로만 둔다.

사용자가 `pro`·`프로`로 진행하라고 요청하면 **`chatgpt-pro-browser` 스킬의 Oracle Pro
경로를 사용한다.** 계획·검토·수정 등 작업 의도는 Pro 미션에 유지한다. 일반 GPT로 자동
전환하지 않는다. Pro는 `@DevSpace`나 앱을 사용하지 않고, 미션과 필요한 프로젝트 문맥을
호스트에서 정확한 파일 첨부로 준비한다. Pro가 프로젝트를 직접 읽거나 편집했다고 가정하지 않는다.
현재 설치된 스킬이 목록에 없으면 호스트 로컬 스킬 경로에서 확인한다.

이 문서의 모델 선택 규칙을 수정하거나 예시 문구를 인용하는 요청은 웹 제출 요청이 아니다.
실제로 웹 작업을 요청했을 때만 제출한다.

## 4. 사용자 요청에 따른 모델·추론 수준 선택

2026-09-08 사용자 지시로 기존 Pro 금지와 Pro→일반 GPT 강제 전환을 폐지했다.
모델 선택과 작업 의도는 별도로 해석한다. 아래 표현은 대소문자와 띄어쓰기를 정규화한다.

| 사용자 요청 | 호스트가 선택할 경로 / 인자 | 확인할 실행 계약 |
|---|---|---|
| `매우높음`, `매우 높음`, `xhigh`, `Very High`로 실행 | 작업 의도에 맞는 일반 모드, `--reasoning-level "Very High"` | `reasoning_level=Very High`, 일반 모델, `thinking_time=heavy` |
| `pro`, `프로`로 진행 / Pro에게 검토 요청 | `--mode pro`, 작업 의도는 첨부 미션에 기재 | `reasoning_level=Pro`, `transport=pro-attachment-only`, Pro 모델 |
| 모델·추론 수준 미지정 | 기존 작업 모드 유지, 일반 경로의 기본값 `Very High` | 이전 요청에서 명시한 선택이 같은 작업에 유효하면 그 선택 유지 |

`xhigh`와 `매우높음`은 자연어 별칭이다. 현재 설치된 CLI에는 그대로 넘기지 말고
`Very High`로 정규화한다. Pro는 일반 모델에 `--reasoning-level pro`를 붙이는 방식이
아니라 별도 `--mode pro` 경로다. 현재 설치 실행기는 Pro 계약에 `reasoning_level=Pro`,
`model=gpt-5.5-pro`, `thinking_time=heavy`를 사용한다. 이는 로컬 실행기 별칭이며,
계정에서 해당 Pro 모델을 실제 선택했다는 Oracle 증거를 확인해야 성공으로 인정한다.

호스트 정책 파일은 `%USERPROFILE%\.codex\policies\chatgpt-oracle.json`이다.
현재 값은 `allow_pro=true`, `regular_reasoning_level="Very High"`,
`comprehensive_reasoning_level="Very High"`다. 두 추론 정책은 독립 필드이며,
Pro 허용은 자동 Pro 선택을 뜻하지 않는다. 이 파일은 PC 공통 정책이므로 다른 프로젝트의
실행기에도 적용된다. 사용자가 지정한 경로가 차단되거나 계정에 없으면 정확한 원인을
보고하고 중단하며, 임의로 모델이나 추론 수준을 낮추지 않는다.

comprehensive·Web Multi 등 복합 워크플로에서도 명시한 선택을 무시하지 않는다.
현재 comprehensive의 `reasoning_policy_scope=comprehensive`는 `devspace` 전송만
허용하므로 **종합 모드 전체를 Pro로 실행하는 것은 현재 실행기에서 지원하지 않는다.**
이 조합은 제출 전에 제약을 알리고 중단한다. 종합 단계를 단일 Pro 호출로 바꾸거나,
Pro라고 보고하면서 일반 GPT로 실행하지 않는다. 다른 복합 모드도 Pro 지원을 확인한
경우에만 진행한다.

제출 전 `chatgpt_oracle_profiles.py resolve` 또는 dispatch `--dry-run`으로 선택 결과를
확인한다. 실제 제출 후에도 모델 선택 증거를 확인하며, 사전 검사만으로 웹 실행 성공을
주장하지 않는다. 이미 제출된 실행은 기존 모델·첨부·실행 ID를 유지해 정확히 복구한다.
새 작업에 agbrowse나 CodexPro 경로를 사용하지 말고, 이들은 기존 실행의 정확한 복구에만 사용한다.

## 5. `orchestrator` vs comprehensive 선택

`orchestrator`는 목표와 접근법이 확정되어 한 번의 웹 실행으로 끝낼 때 선택한다.
독립 계획 검토, 선택적 Web Multi 단계 또는 최종 결정론적 게이트가 필요하면
comprehensive를 선택한다. 같은 프로젝트의 웹 제출은 직렬화하고, ChatGPT 설정이나
앱 선택을 요청마다 자동 변경하지 않는다.

## 6. comprehensive 고정 단계 계약

comprehensive 신규 실행은 웹 단계를 `plan → review → implementation → final web audit`
4개로 고정한다. 4단계는 프로젝트를 수정하거나 웹 구현 단계로 되돌아가지 않고, 정적 결함·
확인한 증거·Maker 런타임 검증 시나리오·남은 위험을 로컬 호스트 에이전트에게 인계한다.

네 웹 단계는 각각 기존 아키텍처·의존성 방향 보존, 객체지향 책임·경계, 유지보수성, 확장성,
폴더·모듈 배치, 인접 코드의 코딩 컨벤션을 실제 프로젝트 경로·심볼·규칙 근거와 함께
검사해야 한다. 일반론적인 "문제없음"은 검증으로 인정하지 않으며, 각 단계 결과에 완전한
`[ARCHITECTURE_QUALITY_CHECK]` 근거 블록이 없으면 하네스가 해당 단계를 거부한다.

성공한 인계 결과는 `ok=true`, `status=local_handoff`, `task_complete=false`,
`local_fallback_allowed=true`, `local_followup_required=true`여야 한다. 이 경우에만 로컬 Codex가
인계문을 읽고 직접 프로젝트를 수정하며 Maker MCP 실기 검증과 재수정을 반복해 완료한다.

## 7. 인계 이후 로컬 빌드·런타임 검증 (필수)

`local_handoff`는 작업 완료가 아니다. 로컬 Codex는 수정 후 **msw-maker-mcp로 빌드와
실행을 직접 입증한 뒤에만** 완료를 보고한다. 인계 상태의 `runtime_verification`
(`codex.chatgpt.local-runtime-verification/v1`)에 이 순서가 기계 가독 형태로 박혀 오며,
`required_action`에도 같은 순서가 반복된다.

```text
maker_refresh_workspace → maker_logs(kind="build") → maker_play
  → maker_logs(kind="normal") → maker_stop
```

- `maker_logs(kind="build")`에 **Error 0건**이어야 한다. 에러가 있으면 무수정 baseline과 대조해
  이번 변경이 만든 것만 가린다. 기존 Info/Warning 오탐은 "무시"가 아니라 **지적**해야 한다.
- `maker_play` 후 변경된 기능 경로를 실제로 지나가며 `maker_logs(kind="normal")`에
  **귀속 가능한 런타임 에러가 없어야** 한다. 검증이 끝나면 `maker_stop`으로 편집 모드로 되돌린다.
- 오류가 나오면 로컬에서 고치고 **`maker_refresh_workspace`부터 전체를 다시 돌린다.**
  웹 워크플로로 되돌리지 않고, 오류가 남은 상태로 완료를 보고하지 않는다.
- 증거 기준은 기존 규정과 동일하다 — 실제 MCP 호출 결과만 증거이며, 서사나 스크린샷은
  로그 내용의 증거가 아니다. UI 화면 진입은 `AGENTS.md`의 Navigate 규정을 그대로 따른다.

호스트는 인계 시점에 결정론적 게이트(`node tools/msw/audit_release.cjs`)를 자동 실행해
`handoff_local_gate`에 exit code와 출력을 남긴다. 이건 차단이 아니라 **증거**다 — 실패해도
소유권은 로컬로 이전되며 통과가 로컬 필수 작업으로 남는다. 이 프로젝트의 게이트는 이미
새 변경 없이도 실패하는 상태이므로(`COMBAT_REGRESSION_FAILED` 등), 반드시 **델타를 재어**
기존 실패를 내 회귀로 오판하거나 조용히 상속하지 않는다.

## 8. 고아 세션 자동 정리

Oracle 세션은 정확한 복구로 terminal이 입증되기 전에는 프로젝트 소유권을 유지한다. 때문에
Chrome이 중단되면(`Chrome window closed before oracle finished`) `submitted_unknown`
상태로 남아 이후 모든 제출이 `PROJECT_SESSION_STILL_LIVE`로 막힌다.

그러므로 **새 comprehensive 워크플로**는 시작 시점에 이 프로젝트의 기존 소유권을 자동으로
폐기하고 진행한다. 사용자가 별도 조치할 것은 없다.

- 범위는 이 프로젝트만이다. 다른 `project_root`를 소유한 세션은 건드리지 않는다
  (같은 리포 아래 샌드박스 세션 포함).
- 폐기된 세션은 삭제되지 않고 `session_authority=terminal`,
  `transport_status=abandoned`와 `abandoned` 기록(이전 권한·`result_harvested=false`)을
  남긴다. `mission.md` / `stdout.log` / `transcript.md`는 그대로 읽을 수 있다.
- 다른 워크플로가 잡은 stale scope 소유권도 같이 해제하고 `displaced_previous_scope`로
  기록한다. 실행 결과에는 `project_session_reset`이 리포트된다.

**이건 파괴적 동작이다** — 미회수 웹 답변이 있었어도 읽지 않고 버린다. 단 두 가지 안전장치가
있다 — **이미 호스트 상태가 있는 워크플로(재개·복구)는 정리를 수행하지 않고** 자기 세션을
보존하며, 정리는 이 프로젝트 밖으로 나가지 않는다. 특정 세션의 답변을 살리려면 새로
시작하지 않고 그 워크플로를 먼저 복구해야 한다.

## 9. 실패 처리 (필수)

comprehensive 실행이 `ok=false`, `attention_required`, `local_fallback_allowed=false` 중 하나를
반환하면 해당 작업을 즉시 중단하고 정확한 차단 원인을 보고한다. 이 실패 경로에서는 로컬
Codex가 구현·테스트·완료 보고를 대신하거나 새 워크플로를 만들면 안 된다. 명시적인
`local_handoff`만 웹 소유권을 로컬로 이전한다.

트리거 표의 모든 명시적 GPT 모드에서 Oracle 결과는 필수다. `ok=false`,
`attention_required`, 출력 미회수, 도구 시간 초과가 발생하면 정확한 실행 ID와 차단 상태를
보고하고 중단한다. 단, comprehensive의 검증된 `local_handoff`는 실패가 아니며 그 인계 이후의
구현·Maker 실기 검증·수정은 로컬 Codex가 소유한다. 그 외 실패를 로컬 작업으로 대체하거나
"웹 GPT를 사용했다"고 표시하면 안 된다.

## 10. 실행 환경 제약

`chatgpt_oracle_dispatch.py`와 `chatgpt_oracle_run.py recover`는 반드시 Codex/CLI의 직접
호스트 PowerShell에서 실행한다. `@DevSpace`, DevSpace `bash`, MCP 셸 안에서 Oracle을
실행하지 않는다. 실제 웹 실행의 호스트 호출 제한 시간은 최소 6,600초로 두거나 동등한
재개 가능한 호스트 프로세스를 사용한다. `@DevSpace`는 Oracle이 ChatGPT에 미션을 제출한
뒤 웹 대화 내부에서만 사용한다.
