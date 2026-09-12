# 연속 검토 상태

## 최신 판정 — 2026-09-13

**`UNSTAGED-REVIEW-20260913`: 완료(DONE). 시작 시 미스테이지/미추적 39개 파일의 변경을 검토하고 타당한 수정을 유지했다. 새 일반 탐험이 리그 정산 복구 근거를 덮는 누락을 보완하고 로컬 회귀 61개·Maker 서버 검사 10개를 확인했다. [최종 검토 보고서](Unstaged_Change_Review_20260913.md)의 저장 경계와 검증 범위를 따른다. stage·commit은 하지 않았다. 아래 과거 “다음 조사”를 동일 작업 재개 지시로 사용하지 않는다.**

**`NPC-CMD-NORMALIZATION-20260913`: 완료(DONE). NPC 명령 정규화 결함의 수정·로컬 회귀·Maker 서버 검증·문서 갱신을 마쳤다. 다음 루프의 진행 중 작업으로 이월하지 않는다.**

- 먼저 [현재 검토 제어 기록](Continuous_Review_Control.md)을 읽는다. 상세 근거는 [완료 보고서](NPC_Command_Normalization_Review_20260913.md)에 있다.
- 아래 2026-09-12의 환경 차단·NPC “미확정”·“다음 조사” 문구는 당시 이력이다. 이번 완료 범위의 현재 차단 사유나 재개 명령으로 사용하지 않는다.
- 목표 캐시 활성화는 별도 보류 최적화다. 명령 정규화 완료를 이유로 pending NONE 차단을 해제하거나 캐시 조사를 다음 필수 작업으로 자동 이월하지 않는다.
- 새 회귀 실패, 관련 명령 계약을 바꾼 코드 변경, 사용자의 구체적 재현이 있을 때만 해당 근거를 기록하고 이 항목을 다시 연다. 채팅·루트 변경이나 문맥 축약 자체는 재검토 사유가 아니다.

## 원래 목표와 작업 제약

- 대상: `C:\DungeonExplorers`. 사용자가 명시적으로 중단할 때까지 실제 결함과 유지보수 비용을 줄이는 검토를 이어간다. 검토 완료를 선언하기 위한 수정은 만들지 않는다.
- 범위: 책임 분리, 상태 소유권, 의존 관계와 결합도, 유지보수·확장성의 실질적 문제, 반복 계산·조회·할당, 캐시 오류, 자원·타이머 누수, 경계 조건, 중복 요청, 오래된 콜백, 실패 복구, 서버·클라이언트 상태 불일치, 구현과 현재 문서의 충돌 및 같은 프로젝트의 명백한 결함.
- 제외: UI 최적화와 외관·배치의 미세 조정, 취향에 따른 이름·형식 변경, 사소한 파일 분리, 불필요한 추상화·계층·패턴, 미래를 가정한 범용화, 측정 근거 없는 최적화, 임의의 새 기능·기획 의도·게임 밸런스 변경.
- 수정 전 반드시 문제 발생 상황, 코드 경로·재현·측정 근거, 개선되는 동작이나 유지보수 문제, 변경 범위와 검증 방법을 구체화한다. 부족한 후보는 가설로만 기록하고 분석·검증한다.
- 근거가 충분한 수정은 기존 승인 범위에서 진행한다. 기획 변경이나 새 승인이 필요한 후보는 보류하고 독립적인 검토를 계속한다. 이미 잘 구현된 부분은 새 근거 없이 다시 수정하지 않는다.
- `AGENTS.md`와 필요한 MSW Skills를 먼저 따른다. MSW 런타임 결과는 Maker MCP 호출과 실제 로그로 검증하고, 호스트 대역 시험·과거 로그·현재 런타임 결과를 구분한다.
- 구현 변경으로 충돌하는 현재 기획서·구조 문서·데이터 편집 문서를 같은 작업에서 최신화한다. `Archive/`와 `.ai-bridge/`는 변경하지 않는다.
- 기존 작업 트리 변경을 보존한다. `git commit`, `amend`, `push` 금지. 임의의 되돌리기·삭제 금지.

## 초기 상태 — 2026-09-12 (당시 기록)

**선행 환경 확인 후 대기. 코드 검토·수정·런타임 검증 완료 상태가 아니다.**

- 이번 기록 작성 전 브랜치: `feature/ui2`, 추적 브랜치보다 2개 커밋 앞섬.
- 기준 HEAD: `2c3c667075d8e500de66adf7736f255ee0de9846`.
- 시작 시 `git status --porcelain=v1` 출력 없음: 작업 트리 깨끗함.
- 이 파일은 시작 시 존재하지 않았다. 과거 보고서와 세션의 확인된 사실을 인계용으로 정리해 신규 생성한다.
- 루트 `AGENTS.md` 417행을 확인했다. `Docs/AGENTS.md`, `Docs/Operations/AGENTS.md`는 존재하지 않는다.
- 이 회차의 게임 코드·테스트·기획서 변경: 없음. 사용자 지정 작업 기록만 생성한다.

## 선행 조건과 차단 사유

`AGENTS.md`의 PROJECT CONTEXT는 분석·계획·검색·편집 전에 `msw-general`, `msw-ui-system` 및 Foundation 참조 `platform.md`, `workspace.md`, `entity.md`, `authoring.md`를 로드하도록 요구한다. Skill은 `Skill` 도구로 로드하며 로컬 경로를 추측해 읽는 대체 방식은 금지한다. 실제 조사 영역의 추가 domain Skill도 필요하다.

이번 대화에서 확인한 결과:

- 제공된 executor Skills 전체 페이지와 orchestrator Skills 목록에 필요한 MSW 패키지가 없다.
- 현재 호출 가능한 도구 목록에서 MSW Skill 호출 도구, 직접 노출된 Maker 도구, Chat On Steroids Plugins의 호출 도구를 찾지 못했다. 플러그인 검색 도구도 제공되지 않았다.
- Chat On Steroids Core 파일 읽기와 명령 실행은 정상이다. 이전 세션의 `CALLER_IDENTITY_REQUIRED`를 이번 회차의 장애로 재사용하지 않는다.
- 기존 `.builder-work/full-review-maker.cjs`를 읽었으며, `.codex/scripts/start-msw-maker-mcp.cjs`를 통해 MCP `initialize`, `tools/list`, `tools/call`을 수행하는 래퍼임을 확인했다. 이번 회차에서 이 래퍼를 실행하거나 Maker 연결·런타임 상태를 확인하지는 않았다. 따라서 Maker 서버 자체가 없거나 사용할 수 없다고 단정하지 않는다.
- 현재 막힌 선행 조건은 공식 MSW Skills의 로딩 경로이다. 설치 실패나 권한 거부가 확인된 것은 아니다. 지침 우회, 임의 설치, 설정·권한 변경을 하지 않았다.

## 확인한 이전 작업과 근거

아래는 **과거 기록을 읽어 확인한 내용**이다. 이번 HEAD의 코드·테스트·런타임을 재검증한 결과로 취급하지 않는다.

| 근거 | 확인한 내용 | 재개 시 주의점 |
|---|---|---|
| 세션 `2026-09-12-2c0503d3` | 당시 Core 신원 확인 실패로 저장소 접근과 실제 검토를 시작하지 못함 | 이번 회차에서는 접근 성공. 당시 실패를 현재 상태로 보고하지 않음 |
| 세션 `2026-09-11-963235e3` 및 `Meaningful_Code_Review_Followup_20260911.md` | Bridge 종료 경계, 강제 이동의 활동 상태 검사, 리그 정산 대상 검사와 저장 경계 등 후속 작업을 보고함 | 이후 롤백 기록이 존재하므로 이 세션의 최종 답변만으로 현재 동작을 판단하지 않음 |
| [Unstaged_Change_Review_20260912.md](Unstaged_Change_Review_20260912.md) | 수동 보상 수령 후 별도 League UoW 저장 실패 시 `CLAIMED` run과 열린 경기의 조합으로 `LEAGUE_MATCH_ALREADY_OPEN`이 발생하는 회귀를 재현했고, `ApplyMatchSettlement`를 당시 HEAD와 동일하게 복원했다고 기록함 | 실패 뒤 상태 복원만 검사한 시험은 실제 재진입 가능성을 증명하지 못함. 재수정 시 claim → 정산 → 재진입 → ACK 전체 계약을 확인해야 함 |
| 같은 롤백 보고서 | 대상 일치 검사, ACK 저장·재시도, 충전 중복 방지는 유지. 최종 Maker 빌드 오류 0·경고 15, 호스트 검사 22묶음 중 21통과. 단일 호출 종합 진단은 시간 초과였고 후속 검사를 별도로 실행함 | 과거 측정이며 이번 HEAD의 빌드 성공이나 전체 검증 통과로 표기하지 않음 |
| [Exploration_Minigame_Review_20260912.md](Exploration_Minigame_Review_20260912.md) | 미니게임 입력 연결·한국어 문구 결함 수정, 중복 입력·오래된 콜백·화면 이탈 후 타이머 정리 등의 검증을 기록함 | 임시 클라이언트 활동으로 시험하고 서버 점수 전송 전에 차단했으므로 실제 계정의 보상 지급·저장까지 이어지는 종단 검증은 미수행 |
| `git log -4` | `7d01a941` 제목에 던전 붕괴 기획 취소·차원 침략 기획 추가·미니게임 4종 개선이 명시됨. 이후 `c541f1c0`, `2c3c6670` 존재 | 커밋 제목은 변경 단서일 뿐 현재 구현 증거가 아님. 과거 붕괴 강제 이동 후보를 현재 미해결 결함으로 그대로 이월하지 않음 |

## 발견한 문제·수정·이번 회차 검증

- 새로 확정한 게임 결함: 없음. 필수 Skills를 로드하지 못해 현재 구현에 대한 분석·재현은 시작하지 않았다.
- 판정: **수정할 근거 없음 — 코드가 정상임을 검증했다는 뜻이 아니라, 이번 회차에 수정 조건을 충족하는 근거를 확보하지 못했다는 뜻이다.**
- 수행: 프로젝트 지침, Git 상태와 HEAD, 과거 세션, 기존 검토 보고서, 기존 Maker 호출 래퍼 확인 및 이 기록 생성.
- 미수행: 현재 코드의 결함 재현, 테스트 실행, 빌드, Maker refresh/play/execute_script/logs, 실제 저장·재접속 시험.
- 문서 영향: 게임 구현 변경이 없어 기획서·구조 문서·데이터 편집 문서 수정 없음. 기존 보고서를 소급 수정하지 않는다.

## 보류 후보와 이유

| 후보 | 보류 이유 |
|---|---|
| 탐험 보상과 리그 진행 사이의 저장·재접속 복구 공백 | 과거 보고서상 잔여 위험. 현재 HEAD에서 재현하지 않았으며 앞선 UoW 변경은 오히려 재진입 회귀를 만들었음 |
| 미니게임 결과 제출부터 보상·저장까지의 중복·지연·실패 경계 | 최근 보고서는 클라이언트 입력·생명주기를 검증했으나 서버 제출과 저장을 포함한 종단 경로는 검증하지 않았음 |
| 자동 탐험 성능 경고 | 과거 보고서의 worst 596ms는 통제된 현재 HEAD 전후 비교가 아님. 현행 경로와 측정 조건 확인 전 최적화 근거로 사용하지 않음 |
| 붕괴 강제 이동 후 도착 처리 | 최근 커밋 제목에 붕괴 기획 취소가 있음. 현재 적용 여부부터 확인해야 하며 폐기된 기능을 복원하지 않음 |
| 과거 NPC_PROXY·공용 전투 엔진 서술 충돌 | 현재 코드·기획과의 대조가 필요함. 게임 규칙 변경으로 해결하지 않음 |

## 미검토 영역과 재개 순서

1. 정식 MSW Skill 제공 경로가 확보되면 Foundation과 필요한 domain Skills·참조를 로드한다. Git 상태와 이 기록 이후의 변경을 확인하고, 실제 Maker 호출 도구 또는 기존 래퍼의 현재 사용 가능성을 확인한다.
2. 첫 조사 대상은 최근 미니게임의 **결과 제출 → 서버 활동 식별·중복 처리 → 보상 확정·저장 → 응답 → 재접속/재요청** 경계다. 과거 검증에서 제외했던 종단 경로에 집중하고, 이미 검증한 입력·외관을 새 근거 없이 다시 수정하지 않는다. 정확한 호출부와 현재 저장 소유권을 읽은 뒤 검증 가능한 한 경계부터 조사한다.
3. 리그 claim·정산·ACK의 실제 재진입과 저장 실패 복구를 현재 구현에서 확인한다. 순서상 앞뒤 저장 결과와 클라이언트 성공 응답을 함께 추적한다. 기존 승인으로 가능한 버그 수정과 새 복구 정책이 필요한 후보를 구분한다.
4. 현재 차원 침략의 상태 소유권, 종료·이탈 뒤 콜백, 탐험과의 상호작용을 조사한다. 붕괴 관련 과거 후보는 현재 코드·기획에 남은 경우에만 다시 평가한다.
5. 자동 탐험은 현재 조건에서 병목을 측정한 뒤 반복 계산·캐시·자원 수명 문제를 판단한다. 그 뒤 다른 시스템 간 상호작용과 미확인 경계로 계속 확장한다.

각 회차는 확인 근거·수정 조건·변경 범위·검증 결과·미수정 이유·다음 대상을 이 문서에 남긴다. 선행 조건 차단을 전체 검토 완료로 표시하지 않는다.

## 웹 환경 예외 적용 후 실제 코드 검토 — 2026-09-12

- 위 선행 기록은 당시 확인 내용으로 보존한다. 현재 상태는 **로컬 지침 로딩 완료, 저장·복원 및 종료·재접속 경계 검토 진행 중**이다. 위의 Skill 연결 대기와 Maker 래퍼 확인 절차는 이번 사용자 지시로 대체되었으며 현재 재개 조건이 아니다.
- 연속 작업 시작 시각: 선행 기록에 정확한 시각이 없어 임의로 생성하거나 재설정하지 않는다. 이번 실제 코드 검토의 진행 확인 시각은 `2026-09-12 09:43:02 UTC`이다. 종료 조건은 사용자의 명시적 중단이며 종료 시각은 아직 없다.
- 환경: ChatGPT 웹 + Chat On Steroids Core. `C:\DungeonExplorers\.agents\skills`의 로컬 SKILL.md·관련 references를 직접 읽는다. MSW MCP와 Maker 제어 프록시를 탐색·호출하지 않는다. 가능한 로컬 검증을 수행하고 Maker 전용 확인은 `런타임 확인 필요`로 남긴다. `AGENTS.md` 자체는 변경하지 않는다.
- 기준 상태 재확인: 브랜치 `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`. 시작 시 기존 변경은 미추적 `Docs/Operations/Continuous_Review_Status.md` 하나이며 그 내용을 보존한다. 브랜치 전환·commit·amend·push·되돌리기는 수행하지 않는다.
- 필수 자료: 루트 AGENTS, msw-general·msw-ui-system SKILL, platform·workspace·entity·authoring, msw-scripting SKILL·datastorage·verify-checklist, Any_Parameter_Migration을 읽었다. map 확인용 builder-protocol·builder-protocol-map 및 platform-maple도 읽었다. `Environment/config`의 CoreVersion은 `26.7.0.0`; MapBuilder 읽기 API로 확인한 `map/map01.map`의 TileMapMode는 `0`이다. 구조 파일 변경은 없다.

### 검토 영역과 현재 근거

| 영역 | 현재 검토 상태·근거 |
|---|---|
| 상태 소유권·의존 관계 | PlayerBootstrapLogic가 플레이어별 도메인·저장 관리자·Bridge를 준비한다. PlayerDBManagerComponent는 load/hydrate/로그인 후처리, PlayerSaveCoordinatorComponent는 dirty 세대·쓰기·계정 작업 잠금을 소유한다. |
| 저장·복원·실패 복구 | ProfileCode 저장소와 UserId 구주소 이관, bootstrap 원자 커밋, 도메인별 hydrate, atomic/batch 완료 처리 및 로그인 훅을 추적 중이다. 과거 완료 판정을 현재 코드 검증으로 대신하지 않는다. |
| 서버·클라이언트 상태 | RequestLoad 및 ValidateCaller가 LoadComplete·LoadSucceeded·RequestReady를 확인한 뒤 서버 스냅샷을 전달하는 경로를 읽었다. 실제 네트워크 동기화는 미검증이다. |
| 요청·콜백·종료 수명 | OnUserLeave → ReleaseRequestState → FlushOnLeave와 Request queue 소유권, retry/autosave 타이머 정리를 읽었다. 실제 Maker 종료 순서는 미검증이다. |
| 비 UI 성능·자원 | 이번에는 저장 잠금·dirty 수집·저장 횟수 경계만 조사한다. 자동 탐험 등 다른 비 UI 성능은 미검토이다. |
| 구현·문서 일치 | Architecture_Guide의 저장·로그인·종료 계약을 관련 코드와 대조 중이다. |
| 연결된 미검토 영역 | 탐험·리그 claim/ACK, 미니게임 결과 제출·보상 저장, 차원 침략 종료 및 상호작용은 이후 조사 대상으로 유지한다. |

이 절 아래에 확정한 문제, 재현·검증 결과, 변경 파일, 미수정 후보와 다음 조사 대상을 추가한다. 이 단계에서는 게임 코드 수정과 Maker 런타임 검증을 완료했다고 주장하지 않는다.

### 문맥 재개 후 완료한 검토 묶음 — 2026-09-12

- 재개 직후 Git 직접 확인: `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, 기존 미추적 파일은 이 기록 하나였다. 이전 작업자는 현재 협업 목록에 없었고 인계문에서 위임했던 코드·테스트 변경도 실제 작업 트리에 없었다. 위임 사실을 완료로 계산하지 않고 아래 재현·구현을 수행했다.
- AGENTS → msw-general → msw-ui-system → platform → workspace → entity → authoring 순서로 원문 문맥을 복원했다. msw-scripting·datastorage·verify-checklist, Any_Parameter_Migration 및 platform-maple도 전문을 읽었다. 큰 scripting 출력은 잘림을 확인하고 충분한 출력량으로 전문을 다시 받았다. CoreVersion `26.7.0.0` 재확인. map 값은 위 회차의 MapBuilder 확인 근거를 이어받았으며 이번 재개에서는 map을 새로 읽거나 변경하지 않았다.
- 원래 시작 시각·종료 조건은 위 기록 그대로다. 이번 묶음 완료를 프로젝트 전체 검토 완료나 사용자 중단으로 취급하지 않는다.

#### 확정 결함 1: 로그인 훅의 저장 실패 뒤 성공 처리 재개

1. 발생 상황: 출석 `LOGIN_FACT` 저장의 `TransactSetAndWait`가 실패하거나 전체 성공 key를 반환하지 않으면 coordinator가 `BlockUnsafeSaves("ATOMIC_COMMIT_UNCERTAIN")`를 호출한다. 기존 Registry는 callback 예외만 검사하므로 뒤 로그인 훅을 계속 실행했고, Finalize는 autosave를 등록하고 `RequestReady=true` 및 `LOAD_OK`로 진행했다.
2. 근거: 실제 authored `SupportFinalizeBootstrapSuccess → RunLogin → GameplayFactOutboxLogic.OnAccountLogin → Append → Stage → PlayerGameplayFactOutboxComponent.Store → SaveDomainsAtomicAndWait → PlayerSaveCoordinatorComponent` 경로를 실행하고 native storage를 `1000001,nil`로 대역했다. 새 11개 회귀 중 7개가 Lua assertion 실패(`FAILED (errors=7)`)로 종료했다. 핵심 실패는 `terminal login reopened RequestReady`였다. 나머지 정상·필수 훅 누락·일반 예외·기존 fixture 경로는 통과했다.
3. 개선: 최초 terminal 실패 이유와 로드 실패 상태를 유지하며 뒤 훅, autosave 재등록, 모순된 성공 로그를 중단한다. 이 결함만으로 실제 계정 데이터 유실이나 외부 요청 gate 전체 우회를 증명한 것은 아니다. 외부 요청은 별도로 `LoadComplete`·`LoadSucceeded`도 검사한다.
4. 변경·검증 범위: `RunLogin(owner, canContinue)`에 필수 계속 실행 조건을 전달하고 처음 실행 전 및 각 훅 완료 뒤 확인한다. DBManager가 owner/manager 유효성과 `LoadComplete`·`LoadSucceeded` 판정을 소유한다. 정상 bootstrap의 `RequestReady=false`는 실패 조건이 아니다. Finalize는 이미 실패/무효화된 상태를 새 `LOGIN_HOOK_FAILED`로 덮지 않는다. 실제 두 번째 caller인 `ArchitectureContractFixtureLogic.VerifyLoginHooks` 한 줄도 같은 계약에 맞췄다.

직접 Registry에서 DBManager를 조회하는 안은 `tools/msw/role_dependencies.csv`의 REGISTRY→COMPONENT 금지에 맞지 않아 적용하지 않았다. caller의 조건 callback만 전달하여 역할 허용 목록과 Registry의 Component/Application 비의존성을 유지했다. 새 `any canContinue`는 기존 callback 관례에 따른 인수이며 구체 타입 이관 작업이 아니다.

`login_hook_failure_regression.py` 수정 후 11/11 통과. 첫 출석 atomic 실패, 불완전 ACK, 정상 순서·readiness, 마지막 훅 실패, 일반 예외, terminal 뒤 예외의 원래 이유 보존, 필수 훅 누락, 조건 callback 누락/false, owner/manager 무효화, 기존 fixture의 정렬·등록 교체·복원을 검사했다. 후속 메일 3개는 부작용 카운터 대역이며 실제 메일 통합 검증은 아니다.

#### 확정 결함 2: 구 UserId 저장소 읽기만 재시도에서 누락

1. 발생 상황: ProfileCode 주소에 계정이 없어 UserId 구주소를 조회하는 동안 최초 일괄 조회나 다음 페이지 조회가 일시 실패하면 즉시 terminal 처리됐다. 같은 native 오류가 현재 주소에서 발생하면 재시도가 예약됐다.
2. 근거: 실제 `LoadAndBootstrap → LoadBootstrapStoragePayloads → PersistenceBootstrapWriteBatchLogic → MasterDataValueLogic.ReadStoragePages → FailLoad`를 실행했다. leaf는 `LEGACY_BATCH_GET_*`를 반환하지만 `FailLoad`는 `BATCH_GET_*`만 허용했다. native `UserDataStorage`·`DataStorageItemPages` 정의와 datastorage 참조의 `1000004=TimedOut`, `1000005=ResourceExhausted`를 확인했다. 새 6개 테스트 메서드(20개 입력 조합)의 수정 전 실행은 legacy 최초/페이지 timeout·타이머 예약 실패·retry callback 조합 4개가 실패했다.
3. 개선: 기존 `PersistenceRuntimePolicyData`의 저장소 읽기 재시도를 현재 주소와 구주소에 동일하게 적용한다. 정책 CSV의 총 시도 3회·기본 대기 2초·jitter와 크레딧 소진 예외를 변경하지 않는다.
4. 변경·검증 범위: `FailLoad.retryable`에 `LEGACY_BATCH_GET_` prefix 한 줄만 추가했다. 새 회귀는 실제 현재 13개 domain key와 legacy 5개 key를 CSV에서 읽는다. legacy key는 `PlayerCore`, `Characters`, `Squads`, `ActiveRun`, `Resources`다. 크레딧 소진, 시도 상한, 대기 0, 타이머 예약 실패, 부분 계정/해석/저장 오류의 비재시도와 callback의 ID clear·실제 bootstrap 재진입을 검증했다.

`bootstrap_load_retry_regression.py` 수정 후 6/6 통과(20개 입력 조합). 타이머·storage/page·backoff 경계는 명시적 대역이며 실제 서비스 장애나 엔진 스케줄링 결과가 아니다.

#### 로컬 검증 결과 및 테스트 환경 보완

| 명령 | 결과·근거 |
|---|---|
| `python -B tools/msw/tests/login_hook_failure_regression.py` | 작업자 실행: 수정 전 11개 중 7개 assertion 오류로 exit 1 → 수정 후 11/11, exit 0. root가 최종 source·새 회귀 전문과 diff를 검토했다. |
| `python -B tools/msw/tests/bootstrap_load_retry_regression.py` | root 실행: 수정 전 legacy 입력 4개 실패, exit 1 → 수정 후 6/6, 20개 입력 조합, exit 0. |
| `python -B tools/msw/tests/review2_request_lifecycle_regression.py` | root 실행: 종료 뒤 대기 요청·FIFO·불확실 상태 격리 4/4, exit 0. |
| `node tools/msw/architecture_contract_regression.cjs` | 작업자 실행: exit 0, `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음. 전체 출시 게이트나 Maker 빌드 통과를 뜻하지 않는다. |
| `python -B tools/msw/tests/persistence_architecture_regression.py` | 최초 root 실행: 10개 중 2개가 테스트 대역의 `Environment:IsMakerPlay()` 누락으로 중단. 작업자가 동일 오류 재현 후 fixture 2행만 보완하여 10/10, exit 0. |

기존 저장 회귀 중단의 네 조건: 성공 Load 응답을 처리하는 기존 두 테스트가 assertion 도달 전에 nil native method로 중단했고, 미변경 `GameRequestBridgeSupportLogic.ApplyResult`의 Maker 진단 분기 및 실제 `Environment.d.mlua` 선언과 대역의 누락을 대조했다. 해당 테스트의 `_prepare_load_bridge`에 Maker 진단 밖의 환경임을 명시하는 주석과 `Environment.IsMakerPlay = function() return false end`를 추가하여 원래 Load retry 소유권 assertion을 실행하도록 보완했다. 공통 harness와 게임 구현은 그대로이며 assertion을 약화하지 않았다. 이 실패는 이번 bootstrap 변경으로 생긴 게임 회귀가 아닌 기존 대역 누락이다.

#### 변경 파일·문서 영향

- 게임 코드: `RootDesk/MyDesk/Player/AccountLoginHookRegistryLogic.mlua`, `RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua`.
- 기존 진단 fixture: `RootDesk/MyDesk/Testing/ArchitectureContractFixtureLogic.mlua`의 실제 caller 한 줄.
- 새 회귀: `tools/msw/tests/login_hook_failure_regression.py`, `tools/msw/tests/bootstrap_load_retry_regression.py`.
- 기존 회귀의 native 대역 보완: `tools/msw/tests/persistence_architecture_regression.py`.
- 현재 구현 계약 최신화: `Docs/Architecture_Guide.md`, `Docs/GDD_Appendices/17_Runtime_Implementation_Contract.md`, `Docs/GDD_Appendices/18_Technical_Design_Document.md`, `Docs/StateMachine_Matrix.md`, `Docs/Operations/Release_Runbook.md`.
- 수정 식별자로 `GameDesignDocument.md`, 전체 `GDD_Appendices/*.md`, Architecture/StateMachine 및 실제 데이터 편집 문서 2개를 검색했다. 부록 02/03의 일반 gate 서술은 현재 구현과 충돌하지 않아 유지했다. GameDesignDocument·DATA_EDIT_HERE·ASSET_EDIT_HERE에는 추가 문서 영향 없음. 미구현 계획, `Archive/`, `.ai-bridge/`, AGENTS, 구조 파일, 자동 생성 메타데이터는 변경하지 않는다.

#### 보류한 경계·런타임 한계

| 후보 | 확인 사실과 미수정 이유 |
|---|---|
| retry 대기 중 퇴장 | actual `FailLoad → FlushOnLeave` 대역에서 Closing=true, 대기 0회, false 반환, retry ID 유지. 이어 actual `OnEndPlay`를 호출하면 대역 timer가 제거되고 ID 0. pending retry가 drain 조건에 없다는 사실만으로 실제 퇴장 순서의 결함을 확정하지 않는다. |
| timer callback/AndWait의 파괴 뒤 재개 | 작업자의 stdin `python -B -` 조건부 시험은 exit 0. ClearTimer 전에 이미 dequeue된 callback이 파괴 뒤 실행한다고 가정하면 `DEAD_WRITE:LoadRetryTimerId`; BatchGetAndWait가 파괴 뒤 재개한다고 가정하면 `DEAD_READ:FailLoad`. Lua coroutine은 host 스케줄링 대역에서만 사용했다. native 문서는 이 순서의 발생·취소를 보장하지 않아 추가 production 수정은 보류했다. |
| batch 저장 실패와 atomic 불확실 결과 정책 차이 | atomic 실패는 계정 차단, dirty batch는 성공 keys/세대 ACK 후 미완료 dirty 유지. native timeout의 late commit 순서 및 실제 데이터 손실 재현이 없어 정책을 통째로 바꾸지 않았다. |
| disconnect/reconnect 이벤트 | native UserDisconnectEvent·UserReconnectEvent는 별도로 존재하지만 프로젝트 handler 없음 자체는 결함이 아니다. 일시 연결 끊김과 완전 UserLeave를 같은 사건으로 단정하지 않는다. |

런타임 확인 필요: Maker refresh/typecheck/build, 실제 storage timeout·late completion, published kick 후 continuation, UserLeave와 entity 제거 순서, timer 취소·진행 중 callback, 실제 최초 접속·재접속 및 메일 후처리 통합. 사용자가 금지한 Maker/MSW MCP·호스트 프록시는 탐색·실행하지 않았다. 계정 잠금·쓰기 잠금·세대 ACK의 기존 방어는 새 근거 없이 변경하지 않았다.

#### 다음 구체적 조사 대상

다음은 서버 미니게임 **TRAP → SITE 활동 token 교체 또는 SITE 보상 반영 → MANUAL_COMMAND 저장 실패 → 재접속/재전송** 경계다. 작업자가 아래 실제 경로까지 식별했으며 아직 이 실패 경계를 재현하거나 결함으로 확정하지 않았다.

- 진입: `GameRequestBridgeExplorationLogic.RequestManualCommand` → `ManualExplorationApplicationLogic.ManualCommand`의 ActiveRun UoW → `PlayerRunStateSupportLogic.SupportApplyManualCommand` → `ManualExplorationCommandDomainLogic.ExecuteMiniGameCommand` → `ManualExplorationActivityDomainLogic.ResolveMiniGameActivity` / 보물상자의 `TreasureChestUnlockSupportLogic.ResolveMiniGame`.
- 확인할 값: `activityToken`, `phase`, party 보상, `lastActionId`, `version`. TRAP 성공은 token을 교체하고 SITE 성공은 party 보상을 반영한다. 저장 실패 시 이 값들이 같은 이전 snapshot으로 복원되는지, 저장 성공 뒤 응답만 잃은 재전송이 추가 보상 없이 같은 상태로 수렴하는지부터 검사한다.
- `ManualCommand`는 commit 실패 시 SAVE_FAILED로 바꾸고 성공 데이터·보상 요약을 비우며, 성공 후에만 `FinalizeImmediateCandidate`를 호출한다. 이 기존 방어를 읽고 실제 효과부터 확인한다.
- 이후 미검토: 리그 claim→정산→재진입→ACK, 차원 침략 종료·탐험 상호작용, 자동 탐험의 현재 조건 병목 측정. UI 최적화·외관은 계속 제외한다.

### 다음 문맥의 재개 확인 — 2026-09-12

- 직전 묶음의 마지막 root `git diff --check`는 exit 0이었다. 이번 재개에서도 직접 재확인하여 exit 0이며, LF→CRLF 안내만 있었다. 브랜치 `feature/ui2`와 HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`는 동일하고 기존 tracked 수정 9개·untracked 기록 및 새 회귀 2개, 총 12개 경로를 보존했다.
- AGENTS와 지정 Foundation 원문·scripting·verify-checklist·datastorage·Any·platform-maple을 복구했다. 처음 AGENTS와 General 합산 출력의 잘림은 충분한 출력량으로 전문 재취득했다. `Environment/config`의 CoreVersion `26.7.0.0` 확인. 시작 시각을 재설정하지 않았으며 이전 31개 통과 회귀를 문맥 변경만으로 재실행하지 않았다.
- 현재 조사: 서버 미니게임 저장 실패 rollback 및 성공 저장 후 응답 유실·재전송. 직전 bootstrap 묶음은 구현·로컬 검증·문서 최신화 완료 상태이며, 아래에는 이번 새 근거만 추가한다.

### 미니게임 저장·응답·공개 activity 검토 완료 — 2026-09-12

- 재개 기준 직접 확인: `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, tracked 수정 11개와 untracked 6개, 총 17개 경로. 이전 bootstrap 12개 경로와 미니게임 source 2개·새 회귀 3개를 보존했다. 원래 시작 시각·종료 조건은 재설정하지 않는다.
- 지정 순서의 Foundation 원문과 scripting·verify-checklist·datastorage·Any·platform-maple을 다시 로딩했다. entity 합산 출력의 누락 177–201행은 별도로 읽었다. CoreVersion은 `26.7.0.0`; map은 새로 읽거나 수정하지 않았다. 이전 작업자는 협업 목록에 없으므로 현재 파일로 작업을 회수했다.
- 이전 projection 작업의 미종료 Core session `11405`는 재개 첫 원문 읽기에서 terminal 결과가 자동 반환됐다. `minigame_projection_regression.py` 6/6, 9.911초, exit 0이며 미수신 결과를 추정하지 않고 회수했다. source diff, 최종 production 2개 파일과 새 테스트 3개 전문을 root가 확인했다.

#### 확정 결함과 최소 수정의 네 조건

| 결함 | 발생 상황·근거 | 개선과 변경·검증 범위 |
|---|---|---|
| 전체 ActiveRun 저장 문자열의 응답 노출 | `SupportBuildManualCommandResult`가 만든 `domainResult.payloadJson`을 Component가 상태 반영에 사용한 뒤 Application `Result()`의 JSON-safe copy에도 남겼다. primitive string 내부의 ownerProfileCode·seed·상대 snapshot·숨겨진 지도·trace는 projection을 거치지 않았고 `SAVE_FAILED`에서도 남을 수 있었다. 수정 전 response 회귀 6개 중 4개 메서드의 입력에서 총 5개 assertion failure 발생. | `ManualExplorationApplicationLogic.Result()`의 응답용 복사본에 `safe.payloadJson = nil`만 추가했다(주석 포함 2행). 내부 result와 저장 bytes, 바깥 response `payloadJson` 및 정상 공개 DTO를 유지하면서 성공·실패 응답의 private 저장 문자열을 제거한다. 정상/실패/legacy ChooseNode/false 보존/encode fallback 6개 회귀로 검증. |
| 보물상자 활동 token 누락 | `TreasureChestDomainLogic.CreateUnlockActivity`는 token을 생성하지만 `ProjectClientPendingActivity`는 FARMING token만 전달했다. 실제 creation→projection→parser 대역에서 원본 token은 성공하고 공개 token은 빈 값으로 거절됐다. | 공개 token 허용 종류에 TREASURE_CHEST를 포함했다. actual creator→JSON projection→client Complete→server parser 회귀가 정상 token 제출과 empty/stale token 거절을 확인한다. EVENT/NONE/UNKNOWN의 기존 공개 범위는 유지한다. |
| 미니게임 점수 단위·감각 보정 누락 | FARMING/TREASURE_CHEST의 creator는 `displayUnits`와 `senseModifierBp`를 만들지만 projection이 누락했다. 실제 timing/Complete 대역에서 scoreMax=0, FARMING speed=1, 입력 83의 제출은 `token:MINING:0` 또는 `:LOCKPICK:0`이었다. | 같은 projection 메서드에서 `senseModifierBp`와 `displayUnits.basisPointsPerPercent`·`minigameScoreMax`만 새 table로 전달한다. 정상 83점·상하한 clamp·감각 속도 보정·private field 차단·원본 table 비별칭을 검증한다. 소비처 없는 requiredStat/senseValue와 claimToken·함정 정의·원본 판정 입력은 공개하지 않는다. 밸런스/CSV/UI 외관 변경 없음. |

Projection 회귀의 수정 전 결과는 6개 중 Lua assertion 오류 5개, 무관 activity 범위 보존 1개 통과였다. 수정 후 6개 모두 통과했다. 두 projection 결함은 같은 기존 메서드의 diff 7행 추가·1행 제거(6행 순증) 범위로 처리했으며 새 계층·API·구조 파일을 만들지 않았다.

#### 기존 저장·중복 방어 확인 — production 변경 근거 없음

`RequestManualCommand → ManualCommand → ApplyManualCommand → SupportApplyManualCommand → ResolveMiniGameActivity → UoW → PlayerSaveCoordinatorComponent`를 추적했다. 새 `minigame_persistence_regression.py`는 actual command/token 검증, TRAP→SITE token 교체, SITE 상태 반영, detached working copy, canonical payload 교체, UoW rollback, atomic ACK·dirty 세대 처리, 독립 새 Component hydrate 후 같은 action 재전송을 실행한다.

- timeout·불완전 ACK·native exception 대역에서 canonical payload의 이전 bytes를 정확히 복원하고 캐시를 폐기했다. atomic 불확실 결과는 후속 저장/요청을 차단하고 account/write lock을 해제했다.
- 저장 전 codec 실패는 native write 0회였으며 준비 상태를 유지해 같은 action을 안전하게 재시도했다.
- 저장은 반영됐지만 ACK를 잃은 대역에서는 메모리가 rollback되더라도 저장된 새 bytes를 독립 Component에 hydrate한 뒤 같은 action이 추가 저장·해소·지급 없이 중복 처리됐다. TRAP/SITE 모두 검사했다.
- SITE 성공 뒤 응답 유실 재전송도 보상을 다시 적용하지 않았다. 같은 action의 duplicate 검사가 version conflict보다 먼저 실행되며, 새 action의 이전 version과 오래된 token은 각각 거절했다.

보상 크기 60·bundle, schema codec, native JSON/storage, graph/world·NPC/combat advance, 일부 projection/summary 및 freeze/claim/cooldown port는 명시적 대역이다. 실제 밸런스 산식 전체, 실제 DataStorage 장애·재접속·게임 화면을 검증했다는 뜻이 아니다. 위 시험 범위에서 기존 rollback·duplicate·token 순서를 바꿀 근거는 없었다.

#### 최종 소스 조합 로컬 검증

| 검사 | 결과 |
|---|---|
| `python -B tools/msw/tests/minigame_projection_regression.py` | 이전 session terminal 회수: 6/6, exit 0. 회수 뒤 source 변경 없음. |
| `python -B tools/msw/tests/minigame_persistence_regression.py` | 두 production 수정이 함께 적용된 상태에서 root 재실행: 6/6, 1.800초, exit 0. 6개 메서드 내 9개 입력 조합. |
| `python -B tools/msw/tests/manual_command_response_regression.py` | 같은 최종 소스 조합 root 재실행: 6/6, 1.669초, exit 0. |
| `node tools/msw/architecture_contract_regression.cjs` | root 실행: `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0. |

새 Python 테스트는 합계 18개 메서드가 통과했다. 이전 bootstrap 관련 31개 통과 검증은 보존하며 문맥 변경만으로 반복하지 않았다. targeted architecture 통과는 전체 출시 게이트나 Maker 빌드 통과가 아니다.

테스트 작성 중 두 실패는 게임 결함과 구분한다. 첫 persistence 실행의 0개 테스트/setUpClass 실패는 common harness의 multiline compound assignment 변환 한계였다. 보상 크기 산식만 명시적 fixture로 경계화하고 production/common harness는 변경하지 않았다. 이어진 캐시 검사 7개 오류는 Lua table 재인코딩의 JSON key 순서를 bytes로 비교한 시험 오탐이었다. 캐시 내용만 의미적 JSON equality로 고쳤으며 canonical rollback bytes의 정확한 동일성 검사는 유지했다.

#### 문서와 보존 범위

- 이번 문서 보강: `17_Runtime_Implementation_Contract.md`의 public activity·private response, `03_API_List.md`의 내부/바깥 payloadJson 구분, `16_UI_Implementation_Spec.md`의 token·점수·감각 소비, `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`의 서버 DTO 소유권.
- `GameDesignDocument.md`, 전체 GDD appendices, Architecture/StateMachine, DATA_EDIT_HERE/ASSET_EDIT_HERE를 변경 식별자와 소비 필드로 대조했다. Architecture의 privacy·DTO 소유권, TDD §12.8, StateMachine의 token·bounded submit은 기존 계약과 일치해 추가 수정하지 않았다. GDD 본문·그 밖의 부록·ASSET_EDIT_HERE는 추가 영향 없음.
- League의 바깥 `StartRun payloadJson.run` 해석은 그대로다. 기존 bootstrap 문서·source·test hunk와 untracked 기록을 보존했다. Archive/.ai-bridge·AGENTS·Environment·구조 파일·자동 생성 메타데이터는 변경하지 않았다. commit/amend/push·branch 전환·stash/reset/clean 없음.

#### 런타임 한계와 다음 경계

Maker refresh/typecheck/build/play/logs, 실제 미니게임 입력·보상·저장·재접속, 실제 storage timeout·late commit·ACK 유실은 런타임 확인 필요다. 사용자가 금지한 Maker/MSW MCP·호스트 proxy/wrapper를 탐색하거나 호출하지 않았다.

다음 조사 대상은 수동 탐험 `ClaimManual → GameplayFactOutbox.Drain → League SettleMatch/ApplyMatchSettlement → ACK → load/reentry`다. `ClaimManual`의 7domain UoW에 League가 없고 `PlayerLeagueComponent.Store`가 payload 교체·dirty 표시만 한다는 현재 코드를 확인 중이다. 이 사실만으로 유실을 확정하지 않으며, `CLAIMED` + 저장된 pendingMatch의 재진입·중복 claim 및 ACK 복구를 함께 검증한다. 과거 별도 League UoW가 만든 재진입 회귀를 그대로 재도입하지 않는다. 이후 차원 침략의 종료·탐험 상호작용과 자동 탐험의 현재 병목 측정을 이어간다.

미니게임 묶음 문서 반영 뒤 `git diff --check`는 exit 0이었다(LF→CRLF 안내만). tracked 수정 14개·untracked 6개, 총 20개 경로이며 새 source 변경은 앞서 확인한 두 파일뿐이다. 이 시점 검증 명령 묶음은 모두 terminal exit 0으로 끝났다. 이어지는 League 조사는 아래에 별도 기록한다.

### 수동 League 정산·저장본 입장 복구 검토 — 2026-09-12

- 직전 문맥에서 아래 League 구현·회귀와 관련 문서 6개 patch까지 완료했고, 이 연속 기록 추가와 문서 최종 diff 확인은 남아 있었다. 이번 재개에서 실제 Git 상태를 확인했다: `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, tracked 수정 17개·untracked 8개, 총 25개 경로(`db9c77`, exit 0). 인계의 예상 집계와 일치하며 기존 bootstrap·미니게임·League 변경을 모두 보존했다.
- 지정 순서로 AGENTS와 Foundation 원문을 읽고 scripting·verify-checklist·datastorage·Any·platform-maple을 로딩했다. General 합산 출력의 174–241행과 datastorage 394–399행 누락은 별도 read로 보완했다. CoreVersion `26.7.0.0`; 구조 파일은 읽거나 변경하지 않았다. 시작 시각·종료 조건은 위 기록 그대로 유지한다.
- 이전 agent는 현재 협업 목록에 없었다. Core 기록 `2026-09-12-3eb177ff`에서 직전 실행의 terminal 결과를 회수했으며, 문맥 변경을 이유로 성공한 suite를 반복하지 않았다. 이 세션 메타데이터의 시작 시각을 원래 연속 작업 시작 시각으로 대체하지 않는다.

#### 확정 결함 1: 축약된 중복 claim 응답에 의한 성과 점수 누락

1. 발생 상황: 수동 탐험의 claim 원자저장은 완료됐지만 League pendingMatch가 열린 상태에서 claim을 재요청하면, 실제 `ClaimManual` duplicate 분기는 공개 run·gold·reportFacts를 반환하면서 cargo는 생략한다. 기존 `SettleMatch`는 이 응답을 그대로 `BuildRunSummary`에 넘겨 자원·토큰 성과를 0으로 계산했다.
2. 근거: 실제 `ClaimManual → ResumeAll → CommitRunClaim → UoW commit → 저장 bytes → 독립 Component Hydrate → duplicate ClaimManual → SettleMatch` 회귀를 구성했다. 현재 CSV의 자원 계수 120·토큰 계수 200에서 자원 60·토큰 3의 성과 성분 7,200·600이 중복 경로에서 0·0으로 바뀌었다. 이는 두 성분의 누락이며 실제 전체 점수·게임 순위 측정은 아니다. 수정 전 5개 메서드의 입력에서 Lua assertion 오류 7개(`0111bb`, exit 1)가 발생했다.
3. 개선: 최초 claim, 같은/새 action의 중복 claim, 저장본 입장 복구가 동일한 완료 cargo로 채점된다. claim DTO가 nil이거나 임의 cargo를 포함해도 canonical 점수는 바뀌지 않는다. public duplicate 응답에 cargo를 새로 추가하지 않는다.
4. 변경·검증 범위: `LeagueApplicationLogic.SettleMatch`에 outer/inner CLAIMED와 COMPLETE settlement·cargo table 조건을 추가하고, 기존 `BuildClientRun(run)` 투영과 `run.settlement.cargo`로 요약 입력을 만든다. 기존 owner/runId·소대·던전·최초 시작 action·대원 순서 검증은 유지한다. raw run을 직접 전달하지 않아 기존 공개 combat에 없던 rivalDefeatCount 성분을 임의로 추가하지 않는다. 새 actual-method 회귀 5개가 통과했다.

#### 확정 결함 2: claim 저장 후 League 반영 유실 시 명시적 입장 복구 누락

1. 발생 상황: `ClaimManual`의 7domain 원자저장에는 League가 없으며 `PlayerLeagueComponent.Store`는 payload 교체·dirty 표시만 한다. 따라서 claim 저장 성공 뒤 League dirty 상태를 저장하기 전에 종료되면, 저장본에는 열린 MANUAL pendingMatch와 CLAIMED run이 함께 남을 수 있다.
2. 근거: 실제 이전 League bytes와 완료 ActiveRun bytes를 독립 Component에 hydrate한 probe에서 `BeginMatch`는 `LEAGUE_MATCH_ALREADY_OPEN`, ACK는 `LEAGUE_SETTLEMENT_NOT_PENDING`을 반환했다(`d87383`, exit 0). 기존 entry 응답은 열린 경기를 다시 시작하려고 하므로 완료 정산으로 연결되지 않았다. canonical 점수 수정 후 입장 복구 수정 전의 새 회귀는 7개 메서드에서 Lua assertion 오류 14개(`832618`, exit 1)를 확인했다.
3. 개선: 명시적 리그 입장 조회가 정확히 같은 저장된 완료 run을 기존 pendingSettlement로 재구성하여 기존 정산 화면과 ACK로 이어진다. 진행권 0장에서도 가능하며 보상 지급·진행권 소비·run 생성은 반복하지 않는다. 저장 전 응답 유실로 다시 hydrate해도 동일 settlement ID·점수를 재구성하고 최종 라운드 반영은 한 번이다.
4. 변경·검증 범위: `LeagueApplicationLogic.GetEntryOptions`에서 active MANUAL pendingMatch와 CLAIMED run을 확인하고 `EnsureSeason` 전에 같은 `SettleMatch`를 호출하는 10행만 추가했다. 실패를 그대로 반환하고 성공 뒤 League data를 다시 읽는다. 실제 entry bridge·account operation·공개 projection·기존 UI 분기와 Navigate·ACK/UoW를 결합한 새 7개 회귀(18개 입력 조합)로 검증했다. 별도 즉시 League 저장이나 보상+League 단일 트랜잭션은 추가하지 않았다.

기존 HOME `GetSnapshot`은 복구를 실행하지 않는다. 직접 보낸 오래된 Start 요청은 복구 전 `LEAGUE_MATCH_ALREADY_OPEN`, 복구 후 ACK 전 `LEAGUE_SETTLEMENT_PENDING`을 유지하며 ticket/run을 바꾸지 않는다. 다시 명시적으로 entry를 조회하면 정산으로 연결된다. 다른 run·미완료 cargo를 현재 편성이나 history로 추측 복구하거나 UI 자동 갱신을 새로 만드는 변경은 하지 않았다.

#### 로컬 회귀 결과와 fixture 보완

| 검사 | 수정 전·수정 후와 확인 범위 |
|---|---|
| `python -B tools/msw/tests/manual_claim_recovery_regression.py` | 5개 메서드·입력별 오류 7개 → 5/5, 1.705초, exit 0(`abd174`). 현재 CSV 점수, 최초/중복·same/new action, nil/forged DTO, incomplete settlement, owner/경기 식별, 기존 공개 범위를 검사했다. |
| `python -B tools/msw/tests/league_entry_recovery_regression.py` | 7개 메서드·오류 14개 → 7/7(18개 입력), 1.826초, exit 0(`928081`). 진행권 0, 기존 정산 Navigate, ACK 저장 실패의 exact rollback·재시도·저장본 hydrate·같은 ACK, 응답 유실 재구성, COMPLETE season의 ACK 전 rollover 보류, ACTIVE/AUTO/기존 pending/legacy MANUAL, 불일치 8종과 stale Start를 검사했다. |
| `python -B tools/msw/tests/review2_league_match_integrity.py` | 기존 10/10 → canonical guard 적용 뒤 fixture 부족 2개 오류 → fixture 보완 후 10/10, 1.657초, exit 0(`b0ed9d`). 기존 assertion은 유지했다. |
| `node tools/msw/architecture_contract_regression.cjs` | 두 production 메서드 수정 후 `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0(`c39e37`). |

새 League 회귀는 12개 메서드이고 기존 관련 회귀는 10개다. 미니게임 새 18개와 합치면 두 묶음의 새 회귀는 30개이며, 전체 프로젝트 테스트 통과를 뜻하지 않는다. 위 네 실행은 이번 재개에서 Core 기록의 T2KR/T2LK/T2LF/T2LN으로 원래 terminal 출력까지 회수했다. 현재 source diff는 당시 검증된 두 메서드와 동일하다.

기존 `review2_league_match_integrity.py`의 수동 fixture 2곳은 실제 ResumeAll처럼 `run.settlement`에 동일 COMPLETE table을 붙이지 않고 별도 settlementResult만 CommitRunClaim에 넘겼으며, runState 대역에 BuildClientRun port도 없었다. 동일 table과 최소 projection port를 fixture에 보완하여 실제 preceding 단계 계약을 맞췄다. guard를 약화하거나 assertion을 삭제하지 않았다. 새 actual projection·점수 회귀는 별도로 유지한다. 새 manual 회귀의 첫 0개 테스트/setUpClass 실패는 CSV 컬럼을 ruleId로 잘못 읽은 fixture 오류였고 실제 ruleKey로 수정했다. 이 둘은 production 결함으로 계산하지 않는다.

#### 변경 파일·문서와 검증의 한계

- League production 변경은 `RootDesk/MyDesk/League/Application/LeagueApplicationLogic.mlua` 한 파일의 `SettleMatch`·`GetEntryOptions`뿐이다(현재 757행). 새 회귀는 `manual_claim_recovery_regression.py`·`league_entry_recovery_regression.py`, 기존 fixture 보완은 `review2_league_match_integrity.py`다.
- 현재 설명을 맞춘 문서는 Architecture_Guide, StateMachine_Matrix, 부록 03_API_List·11_Social_Endgame_Details·16_UI_Implementation_Spec·18_Technical_Design_Document의 6개다. 이번 재개에서 최종 diff와 실제 경계를 대조했고, TDD의 RequestClaimResult 한 행은 CLAIMED duplicate 수용과 canonical 점수 입력을 명시하도록 추가 보완했다. 이전 bootstrap·미니게임 hunk는 보존했다.
- 변경 식별자 검색에서 GDD 본문, 부록 01·02·07·17, DATA_EDIT_HERE의 League catalog/계수 정책, ASSET_EDIT_HERE는 추가 변경이 필요하지 않았다. 스키마·점수 계수·RUID·balance는 바꾸지 않았다. Archive/.ai-bridge·과거 검토 보고서도 그대로다.
- native JSON/storage, deterministic 단일 reward 단계·지급 크기, catalog 접근, character meta·outbox delivery, manual graph projection, season round math/다음 시즌 생성, auth/FIFO admission·UI entity 등은 각 suite의 명시적 대역이다. account operation과 UoW·실제 선택된 authored 메서드를 실행했지만 실제 네이티브 서비스 장애·전체 게임 UI·접속 종료를 재현한 것은 아니다.
- 런타임 확인 필요: Maker refresh/typecheck/build/play/logs, 실제 claim·League 입장·ACK·프로세스 종료/재접속, native DataStorage timeout·late commit, 불확실 ACK 뒤 published kick과 continuation 순서. entry suite의 boolean save 실패는 실제 불확실 ACK 검증으로 표시하지 않는다.

#### 다음 독립 조사

성공한 `ClaimManual`의 `SETTLEMENT_ACK → GameplayFactOutbox.Drain`에서 Quest/Achievement/Outbox 저장이 실패하거나 ACK가 불확실해 manager를 차단한 뒤, 같은 요청의 League 정산·snapshot·성공 응답이 어떤 상태를 전달하는지 확인한다. 이전 agent의 마지막 기록 T2M0–T2M2는 관련 source와 기존 fixture의 읽기/검색만 하고 중단됐으며 새 probe 결과는 없었다. 해당 미완료 조사를 현재 읽기 전용 작업자에게 회수했다. 이미 저장된 CLAIMED·COMPLETE cargo와 명시적 entry 복구가 이 경계도 수렴시키는지부터 검증하며, void Drain 뒤 성공 반환이라는 source 형태만으로 데이터 손실을 단정하지 않는다. 이후 차원 침략 수명·종료·탐험 상호작용과 현재 자동 탐험 병목을 이어간다.

League 문서·이 기록 추가 후 전체 `git diff --check`, branch/HEAD/status/stat 직접 확인은 모두 exit 0(`2da8cb`)이다. tracked 17개·untracked 8개, 총 25개 경로와 동일 HEAD를 확인했다. tracked diffstat은 87행 추가·28행 제거이며 untracked 기록·회귀 파일은 별도 status로 확인했다. 두 Python 파일의 LF→CRLF 안내는 오류가 아니며 줄바꿈 정규화는 하지 않았다.

### Claim 저장 성공 뒤 objective Drain 실패 경계 — 2026-09-12

**판정: 추가 production 수정 근거 없음.** 발생 상황과 후속 성공 응답은 확인했지만, 아래 모델에서 잘못된 지급·objective 중복·League 점수 손실을 재현하지 못했다. 이미 저장된 claim을 실패로 바꾸거나 readiness가 내려간 뒤 응답을 일괄 생략하는 변경의 이득도 입증되지 않았다.

- `ClaimManual`의 source fact는 ActiveRun/보상과 같은 UoW에 저장된다. `GameplayFactOutboxLogic.Drain`은 Quest·Achievement 진행과 Outbox pending 제거·receipt 추가를 별도 한 UoW로 저장한다. 실패하면 이 세 participant를 원래 bytes로 rollback한다.
- timeout/불완전 ACK는 `ATOMIC_COMMIT_UNCERTAIN`, native 예외는 `SAVE_EXCEPTION`으로 manager의 load/readiness를 내린다. 후속 `ValidateCaller`는 `LOAD_NOT_READY`, 직접 새 `RunAccountOperation`은 `PROFILE_NOT_LOADED`이며 autosave는 추가 저장하지 않는다. 저장 전 codec 실패는 readiness를 유지한다.
- 같은 `RequestClaimResult`의 이미 저장된 claim은 성공으로 남고 League 메모리 반영·snapshot 생성이 이어진다. source의 실제 전체 snapshot DTO에는 Quest·Achievement·Outbox가 포함되지 않는다. 이 사실과 이미 저장된 claim 값만 확인했으며 전체 snapshot 내용을 통합 검증했다고 해석하지 않는다.

읽기 전용 작업자가 기존 manual claim fixture를 확장한 197행 `python -B -` probe를 실행했다. Core `T3BW`, chunk `be2b6e`, 2.3731초, exit 0이며 root가 정확한 명령과 끝까지의 terminal 출력을 회수했다. 영구 테스트나 source를 새로 쓰지 않았다.

| Drain 실패 대역 | claim 포함 최초 native 시도 수 | Drain 후 readiness | 독립 hydrate 뒤 추가 Drain 저장 | 최종 objective count |
|---|---:|---|---:|---:|
| native 호출 전 codec 실패 | 1 | true | 1 | 1 |
| timeout, 이전 objective 저장본 | 2 | false | 1 | 1 |
| 저장 완료 후 ACK 유실 | 2 | false | 0 | 1 |
| 성공 code지만 ACK key 누락, 이전 저장본 | 2 | false | 1 | 1 |
| native 예외, 이전 저장본 | 2 | false | 1 | 1 |

5개 모두 최초 보상 지급 1회(gold 20→25), 저장된 CLAIMED 유지, objective exact rollback, 반복 Drain·중복 claim의 추가 지급/저장 없음, request/account/write 소유권 해제를 확인했다. 독립 hydrate 후 old League pendingMatch를 entry에서 복구하여 동일 settlement ID, resource 7,200·token 600, round 2로 수렴했고 별도 즉시 League 저장은 없었다. 불확실한 4개 변형에서는 차단 상태의 추가 Drain/account operation/autosave가 native write를 늘리지 않았다.

actual 실행 범위는 claim bridge·auth/gate·account operation·claim/commit·Stage/Drain·ApplyFactRecord·objective 3개 Component·UoW·manager/coordinator·League 정산/entry와 기존 공개 run·점수 계산이다. native JSON/DataStorage, caller identity/FIFO admission, 지급 크기·replay archive·character meta, 일부 catalog·season round math·objective cycle/milestone는 대역이다. objective catalog는 빈 목록이며 DUNGEON_CLEAR fact 증가를 검사했다. snapshot은 실제 delegation/cache/signature 뒤의 BuildJson을 gold/activeRun 대역으로 제한했다. 재hydrate 뒤 readiness는 시험에서 true로 설정했으므로 실제 bootstrap/login 전체 검증이 아니다. 저장 완료+ACK 유실 모델도 실제 late commit이나 published KickUser 뒤 entity 제거 순서를 증명하지 않는다. Maker·실제 서비스 장애·재접속 확인은 계속 보류한다. implementation 변경이 없어 기획문서 추가 영향은 없으며 이 기록만 갱신한다.

### 차원 침략 수명·전투 정지·종료 경계 1차 확인 — 2026-09-12

현재 `DimensionalInvasionDomainLogic`, 이동/충돌·node battle 해소, dungeon tick/gauge, closure timeout·강제 퇴장·정산 손실 경로와 문서를 대조했다. 상주 timer/callback을 추가로 소유하는 구조가 아니라 run의 elapsedTicks와 encounter 상태가 진행을 소유한다. 기존 `dimensional_invasion_review_regression.py`는 보상·교환 관련 8개 메서드이며, 이번에 필요한 수명 경계를 추가로 검사하기 위해 root가 별도 stdin probe를 실행했다.

`python -B -`, Core `T3CN`, chunk `6f715f`, 2.0640초, exit 0: 아래 5개 시나리오 그룹이 모두 통과했다.

1. 침식은 진행 중 FARMING activity와 deferred choice를 해제하면서 이미 시작된 MONSTER battle·그 claim token과 frozen graph를 보존한다. 같은 노드 중복 침식은 revision을 다시 늘리지 않는다.
2. 실제 `PrepareActionGauge → AdvanceDungeonTick → Advance → ApplyMoveAndResolveCollision → SupportHandleDimensionalBossNode`에서 첫 침략 전투가 열린 tick 1에 즉시 중단한다. 같은 gauge 준비를 반복해도 추가 tick이나 pending battle 교체가 없다.
3. 실제 node/boss 승리 해소는 차원 결정 1개만 기록하고 pending battle을 해제한다. 같은 해소 재호출은 중복 지급하지 않는다. 보스 사망 후에도 침식은 계속되며 한 번의 interval에서 새 노드가 다시 연쇄 확산하지 않는다.
4. 이동해 온 침략자는 이미 진행 중인 일반 battle이나 rival encounter를 덮어쓰지 않는다.
5. closure를 먼저 처리하여 침식 지점의 강제 패주만 보존율 0으로 표시하고 일반 지점의 기존 보존율은 유지한다. TIMEOUT 뒤에는 침식을 더 진행하지 않는다.

probe는 위 authored 도메인 메서드를 실행했으며 native JSON, catalog 접근, graph lookup, battle key, boss session clock/HP/replay, 보상 wallet 쓰기·보스 기여도 포기·schema 보완 일부는 명시적 port다. 실제 전투 시뮬레이터·전체 command→save 또는 Maker 화면·재접속 검증이 아니다. 이 범위에서 추가 production 수정 근거는 없었다.

경험치 계약도 별도로 읽었다. 부록05·12는 최종 회수 자원/아이템 경험치와 보스 처치 경험치를 별도 항으로 정의하고, 침략 손실은 지갑·장비·아이템 보존율 0%로 명시한다. 부록10의 침략자 보스 경험치는 기존 티어 규칙을 유지한다. 따라서 invasionCargoLost만으로 보스 경험치나 별도 COMPLETE 정산당 원정대 XP를 모두 0으로 바꾸는 변경은 근거 부족으로 하지 않는다.

다음 구체적 후보는 **보스 처치 후 ABANDON_RUN 원정 포기 → 신규 cargo의 캐릭터 경험치**다. 부록10의 포기 계약은 경험치 0%를 명시하지만 ComputeCargoExperience의 별도 보스 경험치 항에는 포기 검사 없이 처치·기여도를 읽는 경로가 있다. 실제 포기 전이가 기여도/처치 소유권을 소거하는지부터 authored-method probe로 확인 중이며 아직 결함 확정이나 source 변경을 하지 않았다. 일반 침략 실패·정상 탈출·원정대 XP로 범위를 확대하지 않는다.

### 원정 포기 후 보스 캐릭터 경험치 잔존 수정 — 2026-09-12

- 위 후보 기록 이후 실제 재현·최소 source 수정·회귀 검증·문서 4개 반영까지 완료했다. 다음 문맥에서 이를 회수하고 현재 source·새 회귀 전문과 문서 diff를 확인했다. 재개 Git은 `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, tracked 21개·untracked 9개, 총 30개 경로였다(`1b1e21`, exit 0). 이전 변경과 미추적 파일은 모두 보존한다.
- 새 문맥의 지정 원문은 AGENTS → general → UI → platform → workspace → entity → authoring 순서로 읽고 scripting·verify-checklist·datastorage·Any·platform-maple을 로딩했다. scripting 출력의 347–499행 누락은 별도 read로 보완했으며 CoreVersion은 `26.7.0.0`이다. 원래 연속 검토 시작 시각과 종료 조건을 재설정하지 않는다.

#### 확정 결함과 수정의 네 조건

1. 발생 상황: 보스를 처치한 소대가 `ABANDON_RUN`으로 원정을 포기하면 자원은 0이지만 일반·히든·자기 소대가 처치한 차원 보스의 캐릭터 경험치는 남았다. 부록10의 탈출 표와 원정 포기 안내는 획득 자원 0%·경험치 0%를 명시한다.
2. 근거: 실제 `ManualExplorationCommandDomainLogic.ApplyCommand → ExecuteApplyCommandAction → BossContributionDomainLogic.ForfeitBossContributionOnExit → DimensionalInvasionDomainLogic.ApplyFailureLoss → SettlementLogic.BuildRewardCargo/BuildRecoveredWallet → ComputeCargoExperience`를 실행했다. 포기 전이는 `FINISHED_ESCAPE`, `exitCause=ABANDON_RUN`, `retainedRewardBp=0`을 기록하지만 이미 죽은 보스의 기여도와 차원 보스 처치 소유권은 보존한다. 기존 XP 산식에는 별도 보스 항의 포기 제외가 없었다. 현재 하급 CSV 기준 수정 전 일반 180·히든 420·차원 1,200(미침식/침식 각 1개)이 남는 assertion 오류 4개를 확인했다.
3. 개선: 신규 cargo를 만들 때 원정 포기의 캐릭터 탐험 경험치를 보스 처치분까지 0으로 확정하여 기존 포기 계약과 실제 계산을 일치시킨다. 전투 기여도·처치 소유권 자체를 지우지 않는다.
4. 변경·검증 범위: `SettlementLogic.ComputeCargoExperience` 시작에 `party ~= nil and party.exitCause == "ABANDON_RUN"`이면 0을 반환하는 guard 한 줄과 설명 주석만 반영했다(diff 2행 추가·1행 제거). 새 actual-method 회귀의 포기 5사례·다른 종료 3사례·기존 cargo 보존 1사례로 검증했다. UI·계수·CSV·스키마·SettlementRuleVersion과 공통 기여도 포기 규칙은 변경하지 않았다.

#### 로컬 검증과 범위

| 검사 | 결과와 근거 |
|---|---|
| `python -B tools/msw/tests/abandon_run_experience_regression.py` 수정 전 | 5개 메서드·9개 사례 중 의도한 XP assertion 오류 4개, 8.273초, exit 1(`e86eae`, Core T3DX). 나머지 대조 사례는 통과했으며 setup 오류가 아니다. |
| 동일 새 회귀 수정 후 | 5/5 메서드·9개 사례 모두 통과, 8.274초, exit 0(`08d40b`, Core T3E5). baseline 뒤 테스트 변경 없이 production guard만 적용했다. |
| 새 회귀 파일 형식·최소 source diff | 225행·12,979bytes, AST/후행 공백/EOF 정상, scoped source diffcheck exit 0(T3E5). root가 최종 303행 source와 225행 회귀를 읽고 당시 검증된 diff와 대조했다. |
| `python -B tools/msw/tests/dimensional_invasion_review_regression.py` | 기존 8/8, 11.728초, exit 0. T3E6의 session 72981은 T3E7의 background terminal 출력으로 종료됐으며 재poll하지 않았다. |
| `node tools/msw/architecture_contract_regression.cjs` | guard 적용 뒤 `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0(`ccf92d`, Core T3E7). |

이번 재개에서는 Core T3DX/T3E5/T3E6/T3E7의 원래 출력과 terminal 결과를 직접 회수했다. 문맥 변경이나 문서 추가만을 이유로 이미 통과한 코드를 재시험하지 않았다. 전체 프로젝트 suite·출시 게이트·Maker 빌드 통과를 의미하지 않는다.

- 정상 중앙 게이트는 광석 경험치 70+일반 보스 180=250, 비상 탈출은 광석 35+일반 보스 180=215를 유지했다. 침식 지점 ROUTED 소대의 자기 차원 보스 1,200도 유지하여 모든 보존율 0 또는 `invasionCargoLost`에 포기 XP 규칙을 확대하지 않았음을 확인했다.
- 실제 `EnsureSettlement`는 기존 settlement/cargo 객체·JSON·COMPLETE 상태·적용 단계 기록을 그대로 반환했다. 이는 같은 객체에 기존 envelope를 구성한 로컬 불변성 시험이며 실제 저장본 재접속 시험이 아니다. 이미 생성된 cargo는 소급 재계산하지 않는다.
- 별도 `ExpeditionProgressionDomainLogic.ApplySettlement`의 COMPLETE 정산당 계정 원정대 XP는 이번 캐릭터 XP guard와 독립이다. 기존 지급 정책을 변경하거나 포기 전체에 새 계정 XP 정책을 만들지 않았다. legacy `injuryCause`만 있는 입력까지 범위를 넓히지 않았다.
- 실제 command 검증·copy/commit·trace, 공통 기여도 포기, 침략 손실, wallet/마나 교환 receipt, XP 산식·기여도 band와 EnsureSettlement를 실행했다. 보스 처치 상태는 fixture이며 전투 자체를 재생하지 않았다. native JSON, catalog 접근, graph/schema·environment update, 소대 식별, 무관한 progression item 추첨과 personality bonus는 명시적 port다.

#### 문서 반영과 다음 조사

- 부록05 `Formulas`와 부록09 `Character_Growth_Details`의 경험치 공식에 원정 포기 예외를 명시했다. 부록12 `Progression_Economy_Master_Data`에는 포기 시 모든 보스 처치분을 포함한 캐릭터 XP 0을 명시하고, 기존 일반·강화·히든 보스 기여도 band와 차원 보스 실제 처치 소대의 100% 적용을 구분했다. 후자는 기존 구현 설명의 명확화이며 이번에 추가한 보상이나 밸런스 변경이 아니다. `Architecture_Guide`에는 신규 cargo 경계·전투 사실 보존·기존 cargo 불변성·계정 XP 독립성을 기록했다.
- 앞선 식별자 검색·문서 대조에서 GDD 본문, 부록10·16의 이미 올바른 포기 안내, StateMachine_Matrix, DATA_EDIT_HERE·ASSET_EDIT_HERE는 추가 변경이 필요하지 않았다. Archive/.ai-bridge와 과거 기록은 보존했다. 구조 파일·Environment·자동 생성 메타데이터 변경은 없다.
- 런타임 확인 필요: Maker refresh/typecheck/build/play/logs, 실제 보스 전투·포기 UI 입력·전체 캐릭터 지급·native 저장·재접속. 로컬 대역 통과를 실제 게임 또는 서비스 장애 검증으로 표시하지 않는다.
- 다음 독립 영역은 자동 탐험 경로 탐색·후보 평가의 반복 비용과 cache 수명이다. 이전 agent 기록은 caller 조사까지였고 완료 probe가 없어 현재 읽기 전용 작업자가 이어받았다. `ChooseNextNode`와 `TickStrategyPlan → FinishBtTick`의 cache 정리 차이만으로 결함을 확정하지 않고, 이후 encounter가 현재 소대·위치와 다른 route cache를 소비하는지 actual caller/probe로 확인한다.

원정 포기 문서·source·회귀의 독립 최종 QA는 추가 수정이 필요한 문제 없이 끝났다(`4a61f4`, 읽기 전용; 재시험 없음). 기록 반영 후 전체 `git diff --check`, branch/HEAD/status/stat은 모두 exit 0(`0a4145`의 명령 1–5)이며 21 tracked·9 untracked, 98행 추가·30행 제거다. 같은 묶음의 기록 검사만 한국어 제목을 PowerShell stdin에 직접 넣은 비교에서 실패했고, 파일을 변경하지 않고 동일 제목을 Unicode escape로 전달한 검사는 350행·62,399bytes, 후행 공백·EOF·절 중복 없음으로 통과했다(`fc0c72`, exit 0). 파일 내용이나 게임 코드 실패가 아니며 전체 묶음을 모두 성공했다고 표시하지 않는다. commit/amend/push·staging·branch 전환·줄바꿈 정규화는 수행하지 않았다.

### 자동 탐험 판단 캐시 수명 수정 — 2026-09-12

- 재개 기준은 같은 `feature/ui2` / HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`다. 직접 Git 확인은 tracked 21개·untracked 10개, 총 31개 경로와 tracked 98행 추가·30행 제거였다(`6f86f1`, exit 0). 이전 source·문서·회귀를 보존했다. 지정 Foundation 원문과 scripting·verify·datastorage·Any·platform-maple을 로드했고 CoreVersion `26.7.0.0`을 확인했다. 원래 시작 시각·종료 조건은 그대로다.
- 이전 작업자는 현재 협업 목록에 없었다. 기존 새 회귀는 실제 196행·3 methods였고 production은 미수정이었다. Core T49D의 기존 baseline과 T48H의 지진 probe를 회수한 뒤, 미완성 네 번째 회귀만 새 작업자에게 이어 맡겼다.

#### 확정 결함과 수정의 네 조건

1. 발생 상황: `TickStrategyPlan → FinishBtTick`이 이전 소대·출발점의 `cachedOwnRoutes`와 당시 열린 통로의 `cachedEdgeIndex`를 남겼다. 이동 후 다음 조우, 도착 시 상대 소대 조우 선택과 지진 뒤 목표 경로 재조회가 오래된 값을 읽었다.
2. 근거: 현재 CSV의 `GRAPH_39_LOWER`에서 N17(보스까지 3 edge) → N34(2 edge) 이동 뒤에도 3으로 판정했다. actual-method probe T48B/`a6e9d8`에서는 TREASURE 행동이 ATTACK이었고 기존 ClearDecisionCaches만 개입하면 COOPERATE로 바뀌었다. 최종 회귀는 실제 `PrepareSquadEncounter`의 상대 선택도 같은 오류로 확인했다. T48H/`618548`의 5-node 지진 대조에서는 통로 닫힘 뒤 첫걸음 B 대신 C, 복원 뒤 C 대신 B가 맞지만 잔류 index는 이전 값을 반환했다.
3. 개선: 다음 경로·조우 조회가 현재 소대 위치·상태·통로를 반영한다. 한 번의 판단 안에서 경로 테이블을 공유하는 기존 최적화와 전략 목표 `currentObjectiveNodeId`는 유지한다. AI 점수·보스 근접 기준·밸런스·데이터는 바꾸지 않는다.
4. 변경·검증 범위: `AutoExplorationDecisionLogic.FinishBtTick`의 `run.legalPathParty = nil` 뒤에 기존 `self:ClearDecisionCaches(run)` 호출과 이유 주석 2행만 추가했다. 새 회귀는 이동 소대·상대 조우, WAIT 종료와 판단 중 공유, 지진 통로 닫힘·복원을 검증한다. cache owner/generation 계층·새 native API·production coroutine을 추가하지 않았다.

#### 로컬 검증 결과

| 검사 | 결과·근거 |
|---|---|
| 기존 3 methods baseline 회수 | T49D / `02f542`: 의도한 assertion 오류 3개, tests 5.317초, exit 1. |
| 최종 4 methods / 5 cases baseline | T51O / `f8667d`: 기존 3개와 통로 닫힘·복원 2개의 의도한 assertion 오류, tests 8.604초, exit 1. root가 정확한 terminal 결과를 회수했다. |
| 동일 파일 수정 후 | T528 / `39108c`: 4/4 methods·5 cases 모두 통과, tests 8.725초, exit 0. 최종 baseline 이후 테스트를 변경하지 않았으며 root가 terminal 결과를 회수했다. |
| 아키텍처 계약 | root 실행 `036149`: scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0. |
| 새 회귀 파일 형식 | 작업자 T523 / `e1cb93`: 268행·18,997 bytes·4 methods, AST/후행 공백/EOF 정상, exit 0. 최종 SHA-256 `c70cc7bc11451e2352ec129e513385b6713378843f94d3b90b73a394f089a67f`(T52B / `ba6c01`). |

- 이동 뒤 실제 조우는 보스 거리 2, `ATTACK=0 / COOPERATE=20 / RETREAT=15`, 행동 COOPERATE이며 상대의 `rivalChoice`도 COOPERATE다. WAIT 판단 안에서는 `ownRouteTables=1`, `perCandidateFullSearch=0`을 유지하고, 종료 뒤 5개 임시 캐시를 비운다. 지진 두 사례는 전략 목표 E를 유지하면서 첫걸음 C/B를 현재 통로에서 구한다.
- 중간 T51K / `b15221`의 dynamic 사전 대조 2개 오류는 fixture 문제였다. 발견 정보가 없는 최소 NPC의 `legalPathParty`를 사전 경로 대조 전에 설정해 경로를 막았다. T51M에서 실제 Finish 직전으로 옮겼고 최종 baseline은 두 경우 모두 예상한 stale-index assertion에서 실패했다. 이 중간 오류를 production 결함으로 세지 않는다.
- 39-node 회귀는 총 4소대 구조 중 P/R 두 소대만 ACTIVE다. 전체 4소대 성능 실측이 아니다. 지진 회귀는 synthetic 5-node·nil pending fixture다. 선택된 authored tick/finish·weighted pathfinding·simulation step·move/relocation·encounter preparation/score와 지진/목표 재사용을 실행한다. scheduler admission, 전략 leaf 한 개, native catalog/JSON, command 바깥 검증·gauge debit, sensing/appearance/trace projection, encounter 적용은 명시적 port다. 전체 BT leaf 선택·전투·저장·재접속·native CPU 성능 검증은 아니다.

#### 문서와 다음 조사

- 부록06 `Auto_Exploration_AI` 경로 비용 절에 현재 소대 위치·통로 기준과 이전 판단 route의 다음 조우 재사용 금지를 명시했다. 부록18 `Technical_Design_Document` §13.2에는 한 판단 동안 공유, Finish에서 폐기, 전략 목표 유지와 다음 이동 재계산을 기록했다. 기존 TDD의 bootstrap·League hunk는 보존했다.
- 수정 식별자와 관련 경로·캐시 설명을 GDD 본문/appendices·Architecture·StateMachine·DATA_EDIT_HERE/ASSET_EDIT_HERE에서 대조했다. 위 두 문서 외 추가 영향 없음. state/RPC/UI·데이터 값·스키마·priority queue 선택·구조 파일은 변경하지 않았고 Archive/.ai-bridge도 그대로다.
- 런타임 확인 필요: Maker refresh/typecheck/build/play/logs, 실제 전체 전략·게임 진행·전투·native 성능·저장/재접속. 사용자가 제외한 Maker/MSW MCP·proxy/wrapper를 탐색하거나 실행하지 않았다.
- 별도 다음 후보는 `SupportTryReuseNpcStrategyObjective`의 pending presence 검사다. 초기화와 schema가 남기는 `{kind="NONE"}`도 차단하여 정상 목표 재사용을 막는지 조사 중이다. 작업자 T52A / `685128`의 39-node·active NPC 1개·3명령 대조는 같은 경로에서 전략 tick 3회/ownRouteTables 3회와 idle NONE만 무시한 대조의 1회/1회를 확인했다. source 수정은 아직 하지 않았으며, 이 재사용을 활성화할 때 미발견 경유지와 생존 조건을 보존하는지 추가 검증한다.

자동 탐험 캐시 수정의 독립 읽기 전용 QA는 추가 수정이 필요한 문제 없이 끝났다(작업자 보고; source/docs diff `34498f`, cache 소비 검색 `de0142`·`61b969`, 테스트 재실행 없음). 명령·진단 확정 뒤 run의 임시 cache 참조만 폐기하고 전략 목표는 유지한다. AttachDecisionContext의 이동 전 진단 시점 보존은 source 대조 결과이며 새 회귀의 trace port를 실제 trace 실행 검증으로 표시하지 않는다.

직전 root 최종 검사 T53S / `b34190`은 전체 6개 명령이 모두 exit 0이었다. branch/HEAD는 동일하고 tracked 23개·untracked 10개, 총 33개 경로 및 tracked 104행 추가·30행 제거다. 새 자동 탐험 회귀 268행·18,997bytes·4 methods의 AST/후행 공백/EOF와 위 SHA-256 일치를 확인했고, 당시 이 기록은 385행·69,567bytes였다. 이번 재개에서도 정확한 원래 명령과 terminal 출력을 회수했으며 Git 6명령(`663dc9`)에서 같은 상태와 diffcheck 성공, 루트 AGENTS만 존재함을 재확인했다. 성공한 auto/architecture suite는 문맥 변경만으로 재실행하지 않았다.

### NPC 목표 재사용 안전 조건 후속 조사 — 2026-09-12

- 지정 원문 Foundation과 scripting·verify·datastorage·Any·platform-maple을 복원했다. CoreVersion은 `26.7.0.0`이며 원래 시작 시각·종료 조건은 유지한다. 이전 작업자는 현재 협업 목록에 없고 기록상 후속 조사는 읽기·검색 뒤 중단되어, 미완료 생존 판단 및 명령 정규화 조사를 서로 다른 읽기 전용 작업자에게 이어 맡겼다.
- root가 T52A / `685128`의 정확한 script와 terminal 결과를 회수했다. actual 초기 생성·schema는 pendingEncounter/pendingActivity에 NONE을 유지하고 실제 command copy/commit 뒤에도 유지됐다. 현재 39-node·active NPC 1개·3명령의 경로 N34→N42→N21은 동일하되 current는 Tick/ownRouteTables 3/3, idle NONE만 일시 무시한 대조는 1/1이었다. 선택 전략 leaf 한 개와 native·주변 도메인 port를 사용한 논리 호출수이며 실제 CPU 개선율이 아니다.
- T539 / `6fe18d`의 정확한 script와 terminal도 회수했다(2.4055초, exit 0). synthetic 6-node에서 첫 이동 후 N34의 목표 N21에 대해 current full Tick은 알려진 경로 N02를 선택하지만 idle NONE만 허용한 재사용은 미방문 N01을 경유했다. 같은 실제 DijkstraFirstStepForRun에 legalPathParty를 지정하면 N02, 지정하지 않으면 N01이었다. 정상 NONE 상태에서 이미 발생한 게임 오류로 확대하지 않으며, 재사용 활성화만으로 잠재 오류가 드러나는 근거다.
- 판정: NONE presence 검사만 바꾸는 production 수정은 하지 않는다. fog 관찰자와 실제 forced-survival 판단을 보존하는 최소 범위를 확인한다. 별도로 현재 NPC command normalization이 도달 가능한 탈출 등 BT 명령을 MOVE/WAIT로 바꾸는지는 아직 미확정이며 actual caller→판단→명령 적용 재현을 진행한다. 이 절 시점 NPC source·영구 회귀 변경 없음.

### NPC 명령 정규화 종결 — 2026-09-13

위 후속 조사에서 미확정이던 명령 정규화는 **NPC-CMD-NORMALIZATION-20260913 / DONE**으로 종결했다. 수정 후 로컬 NPC 회귀 5개와 Maker 서버 사례 13개가 통과했고 빌드 Error 0을 확인했다. [완료 보고서](NPC_Command_Normalization_Review_20260913.md)와 [제어 기록](Continuous_Review_Control.md)에 검증 범위·원문 지문·재검토 조건을 남겼다. 새 실패나 관련 계약 변경 없이 이 조사를 재개하지 않는다. 목표 캐시 활성화는 별도 보류 최적화로 구분했다.
