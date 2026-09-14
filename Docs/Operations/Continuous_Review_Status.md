# 연속 검토 상태

현재 판정과 다음 행동은 [Control](Continuous_Review_Control.md)을 따른다. 이 파일은 누적 이력이므로 필요한 문제 ID의 절만 읽는다. 문서 위치·기록 기준은 [운영 문서 안내](README.md)에 있다.

## 초기 종결 요약 — 2026-09-13 (누적 이력)

**`MAIL-CAMPAIGN-REVOKE-20260913`: 코드·로컬 검증 종결, 엔진 검증 대기. 전역 철회 후 계정 저장 실패·재접속 조회 장애를 거치면 철회 우편이 25 gold를 지급하는 반례를 재현했다. 최신 조회 실패를 필수 로그인 훅 실패로 전달하도록 최소 수정했다. 캠페인 11개 고유 사례·기존 로그인 11개 통과. 상세 전후 실행과 다음 행동은 아래 동명 절·Control을 따른다.**

**`MAIL-PERSONAL-ACK-20260913`: 코드·로컬 검증 종결, 엔진 검증 대기. 로컬 배송 저장 후 전역 ACK 실패 사이에 템플릿이 비활성화·제거되면 큐가 정리되지 않는 결함을 재현하고 영수증 검사 순서를 최소 수정했다. 새 회귀 8개·기존 우편 회귀 7개 통과. 최신 근거는 아래 동명 절과 Control을 따른다.**

**`MAIL-WORKING-COPY-NORMALIZATION-20260913`: 코드·로컬 검증 종결, 엔진 검증 대기. 우편 조회와 명령 사본의 구버전 정규화 차이를 최소 수정하고 전후 회귀 7개를 확인했다. 최신 근거와 다음 행동은 Control 및 아래 동명 문제 절을 따른다.**

**`UNSTAGED-REVIEW-20260913`: 완료(DONE). 시작 시 미스테이지/미추적 39개 파일의 변경을 검토하고 타당한 수정을 유지했다. 새 일반 탐험이 리그 정산 복구 근거를 덮는 누락을 보완하고 로컬 회귀 61개·Maker 서버 검사 10개를 확인했다. [최종 검토 보고서](Reviews/2026-09-13/Unstaged_Change_Review_20260913.md)의 저장 경계와 검증 범위를 따른다. stage·commit은 하지 않았다. 아래 과거 “다음 조사”를 동일 작업 재개 지시로 사용하지 않는다.**

**`NPC-CMD-NORMALIZATION-20260913`: 완료(DONE). NPC 명령 정규화 결함의 수정·로컬 회귀·Maker 서버 검증·문서 갱신을 마쳤다. 다음 루프의 진행 중 작업으로 이월하지 않는다.**

- 먼저 [현재 검토 제어 기록](Continuous_Review_Control.md)을 읽는다. 상세 근거는 [완료 보고서](Reviews/2026-09-13/NPC_Command_Normalization_Review_20260913.md)에 있다.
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
| [Unstaged_Change_Review_20260912.md](Reviews/2026-09-12/Unstaged_Change_Review_20260912.md) | 수동 보상 수령 후 별도 League UoW 저장 실패 시 `CLAIMED` run과 열린 경기의 조합으로 `LEAGUE_MATCH_ALREADY_OPEN`이 발생하는 회귀를 재현했고, `ApplyMatchSettlement`를 당시 HEAD와 동일하게 복원했다고 기록함 | 실패 뒤 상태 복원만 검사한 시험은 실제 재진입 가능성을 증명하지 못함. 재수정 시 claim → 정산 → 재진입 → ACK 전체 계약을 확인해야 함 |
| 같은 롤백 보고서 | 대상 일치 검사, ACK 저장·재시도, 충전 중복 방지는 유지. 최종 Maker 빌드 오류 0·경고 15, 호스트 검사 22묶음 중 21통과. 단일 호출 종합 진단은 시간 초과였고 후속 검사를 별도로 실행함 | 과거 측정이며 이번 HEAD의 빌드 성공이나 전체 검증 통과로 표기하지 않음 |
| [Exploration_Minigame_Review_20260912.md](Reviews/2026-09-12/Exploration_Minigame_Review_20260912.md) | 미니게임 입력 연결·한국어 문구 결함 수정, 중복 입력·오래된 콜백·화면 이탈 후 타이머 정리 등의 검증을 기록함 | 임시 클라이언트 활동으로 시험하고 서버 점수 전송 전에 차단했으므로 실제 계정의 보상 지급·저장까지 이어지는 종단 검증은 미수행 |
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
| `python -B tools/msw/tests/storage/login_hook_failure_regression.py` | 작업자 실행: 수정 전 11개 중 7개 assertion 오류로 exit 1 → 수정 후 11/11, exit 0. root가 최종 source·새 회귀 전문과 diff를 검토했다. |
| `python -B tools/msw/tests/storage/bootstrap_load_retry_regression.py` | root 실행: 수정 전 legacy 입력 4개 실패, exit 1 → 수정 후 6/6, 20개 입력 조합, exit 0. |
| `python -B tools/msw/tests/storage/review2_request_lifecycle_regression.py` | root 실행: 종료 뒤 대기 요청·FIFO·불확실 상태 격리 4/4, exit 0. |
| `node tools/msw/architecture_contract_regression.cjs` | 작업자 실행: exit 0, `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음. 전체 출시 게이트나 Maker 빌드 통과를 뜻하지 않는다. |
| `python -B tools/msw/tests/storage/persistence_architecture_regression.py` | 최초 root 실행: 10개 중 2개가 테스트 대역의 `Environment:IsMakerPlay()` 누락으로 중단. 작업자가 동일 오류 재현 후 fixture 2행만 보완하여 10/10, exit 0. |

기존 저장 회귀 중단의 네 조건: 성공 Load 응답을 처리하는 기존 두 테스트가 assertion 도달 전에 nil native method로 중단했고, 미변경 `GameRequestBridgeSupportLogic.ApplyResult`의 Maker 진단 분기 및 실제 `Environment.d.mlua` 선언과 대역의 누락을 대조했다. 해당 테스트의 `_prepare_load_bridge`에 Maker 진단 밖의 환경임을 명시하는 주석과 `Environment.IsMakerPlay = function() return false end`를 추가하여 원래 Load retry 소유권 assertion을 실행하도록 보완했다. 공통 harness와 게임 구현은 그대로이며 assertion을 약화하지 않았다. 이 실패는 이번 bootstrap 변경으로 생긴 게임 회귀가 아닌 기존 대역 누락이다.

#### 변경 파일·문서 영향

- 게임 코드: `RootDesk/MyDesk/Player/AccountLoginHookRegistryLogic.mlua`, `RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua`.
- 기존 진단 fixture: `RootDesk/MyDesk/Testing/ArchitectureContractFixtureLogic.mlua`의 실제 caller 한 줄.
- 새 회귀: `tools/msw/tests/storage/login_hook_failure_regression.py`, `tools/msw/tests/storage/bootstrap_load_retry_regression.py`.
- 기존 회귀의 native 대역 보완: `tools/msw/tests/storage/persistence_architecture_regression.py`.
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
| `python -B tools/msw/tests/exploration/minigame_projection_regression.py` | 이전 session terminal 회수: 6/6, exit 0. 회수 뒤 source 변경 없음. |
| `python -B tools/msw/tests/exploration/minigame_persistence_regression.py` | 두 production 수정이 함께 적용된 상태에서 root 재실행: 6/6, 1.800초, exit 0. 6개 메서드 내 9개 입력 조합. |
| `python -B tools/msw/tests/exploration/manual_command_response_regression.py` | 같은 최종 소스 조합 root 재실행: 6/6, 1.669초, exit 0. |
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
| `python -B tools/msw/tests/league/manual_claim_recovery_regression.py` | 5개 메서드·입력별 오류 7개 → 5/5, 1.705초, exit 0(`abd174`). 현재 CSV 점수, 최초/중복·same/new action, nil/forged DTO, incomplete settlement, owner/경기 식별, 기존 공개 범위를 검사했다. |
| `python -B tools/msw/tests/league/league_entry_recovery_regression.py` | 7개 메서드·오류 14개 → 7/7(18개 입력), 1.826초, exit 0(`928081`). 진행권 0, 기존 정산 Navigate, ACK 저장 실패의 exact rollback·재시도·저장본 hydrate·같은 ACK, 응답 유실 재구성, COMPLETE season의 ACK 전 rollover 보류, ACTIVE/AUTO/기존 pending/legacy MANUAL, 불일치 8종과 stale Start를 검사했다. |
| `python -B tools/msw/tests/league/review2_league_match_integrity.py` | 기존 10/10 → canonical guard 적용 뒤 fixture 부족 2개 오류 → fixture 보완 후 10/10, 1.657초, exit 0(`b0ed9d`). 기존 assertion은 유지했다. |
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

다음 구체적 후보는 **보스 처치 후 ABANDON_RUN 탐험 포기 → 신규 cargo의 캐릭터 경험치**다. 부록10의 포기 계약은 경험치 0%를 명시하지만 ComputeCargoExperience의 별도 보스 경험치 항에는 포기 검사 없이 처치·기여도를 읽는 경로가 있다. 실제 포기 전이가 기여도/처치 소유권을 소거하는지부터 authored-method probe로 확인 중이며 아직 결함 확정이나 source 변경을 하지 않았다. 일반 침략 실패·정상 탈출·원정대 XP로 범위를 확대하지 않는다.

### 탐험 포기 후 보스 캐릭터 경험치 잔존 수정 — 2026-09-12

- 위 후보 기록 이후 실제 재현·최소 source 수정·회귀 검증·문서 4개 반영까지 완료했다. 다음 문맥에서 이를 회수하고 현재 source·새 회귀 전문과 문서 diff를 확인했다. 재개 Git은 `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846`, tracked 21개·untracked 9개, 총 30개 경로였다(`1b1e21`, exit 0). 이전 변경과 미추적 파일은 모두 보존한다.
- 새 문맥의 지정 원문은 AGENTS → general → UI → platform → workspace → entity → authoring 순서로 읽고 scripting·verify-checklist·datastorage·Any·platform-maple을 로딩했다. scripting 출력의 347–499행 누락은 별도 read로 보완했으며 CoreVersion은 `26.7.0.0`이다. 원래 연속 검토 시작 시각과 종료 조건을 재설정하지 않는다.

#### 확정 결함과 수정의 네 조건

1. 발생 상황: 보스를 처치한 소대가 `ABANDON_RUN`으로 탐험을 포기하면 자원은 0이지만 일반·히든·자기 소대가 처치한 차원 보스의 캐릭터 경험치는 남았다. 부록10의 탈출 표와 탐험 포기 안내는 획득 자원 0%·경험치 0%를 명시한다.
2. 근거: 실제 `ManualExplorationCommandDomainLogic.ApplyCommand → ExecuteApplyCommandAction → BossContributionDomainLogic.ForfeitBossContributionOnExit → DimensionalInvasionDomainLogic.ApplyFailureLoss → SettlementLogic.BuildRewardCargo/BuildRecoveredWallet → ComputeCargoExperience`를 실행했다. 포기 전이는 `FINISHED_ESCAPE`, `exitCause=ABANDON_RUN`, `retainedRewardBp=0`을 기록하지만 이미 죽은 보스의 기여도와 차원 보스 처치 소유권은 보존한다. 기존 XP 산식에는 별도 보스 항의 포기 제외가 없었다. 현재 하급 CSV 기준 수정 전 일반 180·히든 420·차원 1,200(미침식/침식 각 1개)이 남는 assertion 오류 4개를 확인했다.
3. 개선: 신규 cargo를 만들 때 탐험 포기의 캐릭터 탐험 경험치를 보스 처치분까지 0으로 확정하여 기존 포기 계약과 실제 계산을 일치시킨다. 전투 기여도·처치 소유권 자체를 지우지 않는다.
4. 변경·검증 범위: `SettlementLogic.ComputeCargoExperience` 시작에 `party ~= nil and party.exitCause == "ABANDON_RUN"`이면 0을 반환하는 guard 한 줄과 설명 주석만 반영했다(diff 2행 추가·1행 제거). 새 actual-method 회귀의 포기 5사례·다른 종료 3사례·기존 cargo 보존 1사례로 검증했다. UI·계수·CSV·스키마·SettlementRuleVersion과 공통 기여도 포기 규칙은 변경하지 않았다.

#### 로컬 검증과 범위

| 검사 | 결과와 근거 |
|---|---|
| `python -B tools/msw/tests/exploration/abandon_run_experience_regression.py` 수정 전 | 5개 메서드·9개 사례 중 의도한 XP assertion 오류 4개, 8.273초, exit 1(`e86eae`, Core T3DX). 나머지 대조 사례는 통과했으며 setup 오류가 아니다. |
| 동일 새 회귀 수정 후 | 5/5 메서드·9개 사례 모두 통과, 8.274초, exit 0(`08d40b`, Core T3E5). baseline 뒤 테스트 변경 없이 production guard만 적용했다. |
| 새 회귀 파일 형식·최소 source diff | 225행·12,979bytes, AST/후행 공백/EOF 정상, scoped source diffcheck exit 0(T3E5). root가 최종 303행 source와 225행 회귀를 읽고 당시 검증된 diff와 대조했다. |
| `python -B tools/msw/tests/exploration/dimensional_invasion_review_regression.py` | 기존 8/8, 11.728초, exit 0. T3E6의 session 72981은 T3E7의 background terminal 출력으로 종료됐으며 재poll하지 않았다. |
| `node tools/msw/architecture_contract_regression.cjs` | guard 적용 뒤 `ok=true`, scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70, failures 없음, exit 0(`ccf92d`, Core T3E7). |

이번 재개에서는 Core T3DX/T3E5/T3E6/T3E7의 원래 출력과 terminal 결과를 직접 회수했다. 문맥 변경이나 문서 추가만을 이유로 이미 통과한 코드를 재시험하지 않았다. 전체 프로젝트 suite·출시 게이트·Maker 빌드 통과를 의미하지 않는다.

- 정상 중앙 게이트는 광석 경험치 70+일반 보스 180=250, 비상 탈출은 광석 35+일반 보스 180=215를 유지했다. 침식 지점 ROUTED 소대의 자기 차원 보스 1,200도 유지하여 모든 보존율 0 또는 `invasionCargoLost`에 포기 XP 규칙을 확대하지 않았음을 확인했다.
- 실제 `EnsureSettlement`는 기존 settlement/cargo 객체·JSON·COMPLETE 상태·적용 단계 기록을 그대로 반환했다. 이는 같은 객체에 기존 envelope를 구성한 로컬 불변성 시험이며 실제 저장본 재접속 시험이 아니다. 이미 생성된 cargo는 소급 재계산하지 않는다.
- 별도 `ExpeditionProgressionDomainLogic.ApplySettlement`의 COMPLETE 정산당 계정 원정대 XP는 이번 캐릭터 XP guard와 독립이다. 기존 지급 정책을 변경하거나 포기 전체에 새 계정 XP 정책을 만들지 않았다. legacy `injuryCause`만 있는 입력까지 범위를 넓히지 않았다.
- 실제 command 검증·copy/commit·trace, 공통 기여도 포기, 침략 손실, wallet/마나 교환 receipt, XP 산식·기여도 band와 EnsureSettlement를 실행했다. 보스 처치 상태는 fixture이며 전투 자체를 재생하지 않았다. native JSON, catalog 접근, graph/schema·environment update, 소대 식별, 무관한 progression item 추첨과 personality bonus는 명시적 port다.

#### 문서 반영과 다음 조사

- 부록05 `Formulas`와 부록09 `Character_Growth_Details`의 경험치 공식에 탐험 포기 예외를 명시했다. 부록12 `Progression_Economy_Master_Data`에는 포기 시 모든 보스 처치분을 포함한 캐릭터 XP 0을 명시하고, 기존 일반·강화·히든 보스 기여도 band와 차원 보스 실제 처치 소대의 100% 적용을 구분했다. 후자는 기존 구현 설명의 명확화이며 이번에 추가한 보상이나 밸런스 변경이 아니다. `Architecture_Guide`에는 신규 cargo 경계·전투 사실 보존·기존 cargo 불변성·계정 XP 독립성을 기록했다.
- 앞선 식별자 검색·문서 대조에서 GDD 본문, 부록10·16의 이미 올바른 포기 안내, StateMachine_Matrix, DATA_EDIT_HERE·ASSET_EDIT_HERE는 추가 변경이 필요하지 않았다. Archive/.ai-bridge와 과거 기록은 보존했다. 구조 파일·Environment·자동 생성 메타데이터 변경은 없다.
- 런타임 확인 필요: Maker refresh/typecheck/build/play/logs, 실제 보스 전투·포기 UI 입력·전체 캐릭터 지급·native 저장·재접속. 로컬 대역 통과를 실제 게임 또는 서비스 장애 검증으로 표시하지 않는다.
- 다음 독립 영역은 자동 탐험 경로 탐색·후보 평가의 반복 비용과 cache 수명이다. 이전 agent 기록은 caller 조사까지였고 완료 probe가 없어 현재 읽기 전용 작업자가 이어받았다. `ChooseNextNode`와 `TickStrategyPlan → FinishBtTick`의 cache 정리 차이만으로 결함을 확정하지 않고, 이후 encounter가 현재 소대·위치와 다른 route cache를 소비하는지 actual caller/probe로 확인한다.

탐험 포기 문서·source·회귀의 독립 최종 QA는 추가 수정이 필요한 문제 없이 끝났다(`4a61f4`, 읽기 전용; 재시험 없음). 기록 반영 후 전체 `git diff --check`, branch/HEAD/status/stat은 모두 exit 0(`0a4145`의 명령 1–5)이며 21 tracked·9 untracked, 98행 추가·30행 제거다. 같은 묶음의 기록 검사만 한국어 제목을 PowerShell stdin에 직접 넣은 비교에서 실패했고, 파일을 변경하지 않고 동일 제목을 Unicode escape로 전달한 검사는 350행·62,399bytes, 후행 공백·EOF·절 중복 없음으로 통과했다(`fc0c72`, exit 0). 파일 내용이나 게임 코드 실패가 아니며 전체 묶음을 모두 성공했다고 표시하지 않는다. commit/amend/push·staging·branch 전환·줄바꿈 정규화는 수행하지 않았다.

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

위 후속 조사에서 미확정이던 명령 정규화는 **NPC-CMD-NORMALIZATION-20260913 / DONE**으로 종결했다. 수정 후 로컬 NPC 회귀 5개와 Maker 서버 사례 13개가 통과했고 빌드 Error 0을 확인했다. [완료 보고서](Reviews/2026-09-13/NPC_Command_Normalization_Review_20260913.md)와 [제어 기록](Continuous_Review_Control.md)에 검증 범위·원문 지문·재검토 조건을 남겼다. 새 실패나 관련 계약 변경 없이 이 조사를 재개하지 않는다. 목표 캐시 활성화는 별도 보류 최적화로 구분했다.

### 우편 명령 사본 정규화 — MAIL-WORKING-COPY-NORMALIZATION-20260913 (2026-09-13 KST)

- 재개 Git은 `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, tracked/untracked 변경 0이었다. 기존 DONE 항목은 새 실패 근거 없이 반복하지 않았다. 누락 Contract는 현재 사용자 원문을 녹화 `2026-09-12-ff7f1ce9`에서 추출해 보존했다.
- 발생 조건: GeneralMail 저장본에 구 MSW epoch 밀리초, 배열형 mails 또는 생략된 delivered/claimed 원장이 남아 있다. 기존 Hydrate는 원문을 유지하고 ValidatePayload는 GetData 캐시만 정규화하므로 정상 로드 검사 뒤에도 raw 명령 사본이 남을 수 있다.
- 근거: `PlayerGeneralMailComponent.GetData/CreateWorkingCopy`, `GeneralMailLogic.DeliverTemplate/Read/Claim/ClaimAll`, `UtcSchedulePolicyLogic.NormalizePersistedUtcMs`를 대조했다. AccountMigrationLogic의 6개 이관 도메인에 우편이 없고 Registry의 Hydrate→Validate→Collect도 캐시 정규화 값을 원문에 게시하지 않음을 확인했다. 독립 읽기 검증 `/root/mail_contract_check`도 같은 경계를 확인했다.
- 수정 전 실제 authored-method 실행에서 만료 우편 Read/Claim 허용, 일괄 수령의 만료 경계 포함, 만료 legacy 우편 100개로 신규 배송 차단, 배열 인덱스를 영수증 키로 기록, 명령 사본의 배열 유지, 누락 claimed nil 접근을 확인했다. 초 단위 변환 가설은 정책 원문 확인 뒤 기각했다. 실제 정책은 offset `62135596800000`을 빼는 MSW epoch ms→Unix ms 변환이다.
- 최소 수정: 우편 Component의 기존 정규화 본문을 `NormalizeData(table resolved)`로 공유하고 GetData와 raw JSONDecode 기반 CreateWorkingCopy 양쪽에서 호출한다(소스 7행 추가·1행 교체). 조회와 명령의 해석을 맞추며 원문·읽기 캐시·독립 사본의 소유권과 기존 rollback은 유지한다. 만료 비교식·보상량·보존 기간·기획·엔진 API·데이터 값은 바꾸지 않았다.
- 검증: `python -B tools/msw/tests/economy/mail_working_copy_regression.py` baseline T38/`2f0882`는 7 methods 중 6에서 총 7 errors, 11.036s, exit 1. 수정 후 동일 테스트는 T3O의 background 37621 완료 결과에서 **7/7**, 11.080s, exit 0. 원문 rollback method는 baseline도 통과한 기존 보장 유지 검사다. native JSON 혼합 키의 실제 유실까지는 주장하지 않는다.
- 같은 T3O 묶음에서 architecture contract는 scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70 / failures 0, diffcheck도 exit 0. 완료 결과가 독립 작업자의 read 결과에 먼저 전달돼 root poll은 unavailable이었고, root가 세션 T3O 및 continuation으로 terminal 전체를 회수했다. 재시험하지 않았다.
- 회귀는 실제 우편 application·aggregate, UTC, resource ledger 분류·gold writer/receipt, UoW를 실행한다. 만료/경계/미만료/철회/기수령, 한도, 사본 격리, 정상 25 gold 1회 지급, 저장본 재hydrate·중복 요청, 저장 거절의 원문 복구·재시도를 확인했다. JSON·Entity 조회·clock·feature flag·template/catalog 준비·원자 저장 응답은 명시적 로컬 port다.
- 문서: Architecture_Guide의 현행 저장 소유권 계약에 우편 정규화를 명시했다. GDD 본문·부록·StateMachine·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE를 식별자로 검색·대조했고 추가 충돌 없음. 그 외 문서 영향 없음. 하위 에이전트의 diff/회귀 QA는 추가 결함 없이 완료했으며 파일 변경·테스트 독립 재실행은 없었다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. Maker refresh/typecheck/build/play/logs, native DataStorage/JSON, 실제 네트워크·재접속, 장비/stackable 지급은 확인하지 않았다. 사용자의 환경 예외에 따라 Maker 대체 조작을 탐색하지 않았다.
- 전후 실행·관련 SHA-256·입력/환경·port·제외 범위: [검증 증거](ReviewEvidence/2026-09-13/mail_working_copy_review_20260913.json). 재현은 [회귀](../../tools/msw/tests/economy/mail_working_copy_regression.py). 동일 소스/의존성/입력/환경이면 재사용하고 새 반례·관련 변경이 있을 때만 다시 연다.
- 다음 행동은 PersonalMailDeliveryLogic.Ingest의 로컬 우편 저장 성공 뒤 전역 ACK CAS 실패·재진입 경계 확인이다. 해당 경계는 이번 회귀에 포함되지 않는다. 연속 정체 0.

### 개인 우편 ACK 복구 — MAIL-PERSONAL-ACK-20260913 (2026-09-13 KST)

- 재개: `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 기존 미커밋 7개 파일을 인수·보존했다. 지침 12개 해시는 Control과 동일했으며 Foundation은 사용자 재개 예외로 복원, scripting/datastorage/verify/packages/any 원문을 필요한 범위로 로드했다. Contract §8·§9는 이번 실제 사용자 원문과 달라 해당 부분만 최신화했다. 현재 도구 목록에 `session_finish`는 없다.
- 정상 경계 확인: `Ingest`는 로컬 우편·배송 영수증 저장을 완료한 뒤 전역 CAS를 수행한다. 기존 영수증이 capacity 검사보다 앞서므로 일반 ACK 실패·재진입, 우편함 포화, 동시 pending 추가 자체로 중복 생성·유실이 생긴다는 가설은 코드와 로컬 실행 범위에서 배제했다. 로컬 영수증은 전역 256개 receipts 압축과 별개이며 삭제 경로를 찾지 못했다(압축 실행은 미검증).
- 확정 조건: 로컬 저장 성공 → ACK 3회 실패 → 템플릿 비활성화/제거/카탈로그 조회 불가 → 재진입. 기존 `GeneralMailLogic.DeliverTemplate`의 템플릿 검사가 영수증보다 먼저 실패해 이미 전달된 우편도 pending에 남고 64개 큐 한도에 계속 포함된다. `MailCatalogLogic.BuildCandidate`는 disabled를 정상 데이터로 허용한다. 중복 지급·우편 유실로 판정한 문제가 아니라 ACK 복구와 큐 용량 점유 결함이다.
- 최소 수정: `GeneralMailLogic.DeliverTemplate`의 로컬 영수증 확인을 템플릿 조회 앞으로 이동했다. 기존 feature/component/ID gate 및 신규 배송의 template/capacity 검사는 유지하고, 사본이 없는 경우 false를 반환한다. 영수증 확인은 새 우편 생성·내용 덮어쓰기·추가 계정 저장 없이 true를 반환하므로 `Ingest`가 기존 ACK를 완료한다. 환영 우편과 캠페인 호출자는 반환값을 사용하지 않으며 캠페인 철회는 별도 경로다.
- 전후 실행: `python -B tools/msw/tests/economy/personal_mail_ack_regression.py` baseline `25361`/`be9280`는 8 methods 중 retired-template의 disabled/removed/catalog_unavailable 3 subcases에서 assertion error, 21.689s, exit 1. 나머지 7 methods는 통과했다. 수정 후 동일 파일은 `8940`/`77f5be`에서 **8/8**, 21.985s, exit 0. GeneralMail 실제 변경 때문에 기존 `mail_working_copy_regression.py`도 **7/7**, 11.386s로 재검증했다. 같은 묶음의 architecture contract failures 0, diffcheck exit 0.
- 새 회귀는 authored Ingest·DeliverTemplate·Component·UoW·SharedStorage를 실행한다. 실제 CAS 실패 주입과 exact raw 비교 저장 port, 성공 ACK 응답 유실, 동시 추가 결과, full mailbox, 저장 거절 rollback, 신규 비활성 템플릿 차단을 확인했다. JSON·Entity·clock·catalog·account atomic save·global storage·retry wait는 로컬 대체다. 동시 Queue 호출 자체, 실제 reconnect/login, 엔진 스케줄링·write lock·불확실한 local commit은 검증하지 않았다.
- 문서: `Architecture_Guide.md`에 영수증 우선 ACK 복구 계약을 추가했다. GDD 본문·부록·StateMachine·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE 식별자 검색에서 추가 충돌은 없었다. 그 외 문서 영향 없음. 기존 정규화 코드·테스트·증거 JSON은 바꾸지 않았다.
- 독립 읽기 QA `/root/mail_ack_contract`는 합법적인 템플릿 퇴역, 영수증/호출자 계약 및 수정·회귀 포트의 비순환성을 확인했다. 파일 변경·테스트 재실행 없음. 원본 분석은 세션의 agent 결과이며 핵심과 검증 한계는 [검증 JSON](ReviewEvidence/2026-09-13/personal_mail_ack_review_20260913.json)에 인수했다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. Maker refresh/typecheck/build/play/logs·native 저장·실제 재접속은 미실행. 마지막 새 실행 결과 `77f5be`, 상태 지문 확인 `2026-09-12T18:58:10Z`. 관련 31개 파일 SHA-256과 전체 542 mlua 집합 지문은 위 JSON에 있다. 지문 차이는 관련 diff를 확인할 단서이며 무관한 변경만으로 완료 항목을 다시 열지 않는다.
- 다음 행동 하나: `GlobalMailCampaignLogic.Revoke → ReconcileCampaigns → SaveOnlineMail`에서 전역 철회 CAS 성공 후 온라인 계정 저장 실패·재요청/재접속 경계를 대조한다. 후보 ID `MAIL-CAMPAIGN-REVOKE-20260913`, 분석 전이며 결함으로 확정하지 않았다. 연속 정체 0.

### 전역 우편 철회 재접속 복구 — MAIL-CAMPAIGN-REVOKE-20260913 (2026-09-13 KST)

- 재개: `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 기존 미커밋 10개를 보존했다. Control의 다음 행동에서 시작했고 지침 12개 SHA-256은 `a58ec9`에서 동일 확인했다. Contract는 현재 실제 원문과 같아 변경하지 않았다. Foundation은 재개 예외로 복원하고 scripting/datastorage/verify/packages/any 원문을 로드했다. `session_finish`는 현재 도구에 없다.
- 정상 경계: 전역 CAS 실패는 온라인 우편을 바꾸지 않는다. 온라인 저장 busy는 철회 상태를 dirty로 유지하고, 실제 transaction 실패는 `BlockUnsafeSaves`로 기존 세션을 닫는다. 전역 조회가 정상인 재접속은 미수령 우편을 철회하고 dirty로 남긴다. 기수령 보상·영수증은 유지한다. 이 경계 자체를 새 결함으로 취급하지 않았다.
- 확정 조건: 전역 철회 CAS 성공 → 온라인 계정 저장 noncommit → 구 우편 bytes 재hydrate → 전역 조회 실패/오래된 캐시/손상 스키마. `LoadCampaigns`가 실패를 빈 레지스트리로 바꾸거나 `LoadCampaignState`가 stale 표시를 버려 필수 훅이 성공했다. 실제 `RunLogin → SupportFinalizeBootstrapSuccess`가 RequestReady를 열었고 실제 Claim이 25 gold를 지급했다. 새 회귀 baseline `89059`/`d55dc5`에서 10개 중 4개가 동일 지급 반례로 실패(17.639s, exit 1), 나머지 6개는 통과했다.
- 최소 수정: `GlobalMailCampaignLogic`의 정상/빈 결과에 stale을 보존하고 `DeliverActiveCampaigns`에서 상태 조회 결과를 직접 확인한다. 실패·stale은 원인 로그 후 예외로 기존 GLOBAL_MAIL hook pcall/LOGIN_HOOK_FAILED에 연결한다. 정상 NotFound와 기능 off는 기존처럼 허용한다. Register/Revoke/운영 목록 조회 계약은 바꾸지 않았다. 전역 조회 장애 시 해당 로그인 시도는 종료되며 자동 재시도를 새로 만들지 않는다.
- 전후 검증: 동일 10개 테스트 파일 SHA-256 `7a8b7157d71304c57b14861b300b102e106fdd1287fe9d62474f1a55d279aeaf`로 수정 후 10/10 통과(17.766s). 묶음 `89765`/`abbd78`에서 기존 login_hook_failure 11/11(1.654s), architecture 542 scripts / failures 0, diffcheck exit 0도 확인했다. terminal은 후속 Core patch 응답의 Background command results에 전달됐다.
- 독립 QA `/root/campaign_revoke_contract`가 제안한 stale 빈 캐시와 정확한 실패 코드 assertion을 보강했다. 변경된 기존 4개 + 신규 1개만 `7274`/`bb0739`로 재검증하여 5/5(9.016s). 나머지 6개 test method/setup과 production은 동일해 결과를 재사용한다. 최종 **11개 고유 캠페인 사례 모두 통과**이며 새 전체 11개 일괄 실행으로 표현하지 않는다.
- 실행 범위: authored Revoke/Get/CAS, GeneralMail·gold ledger·UoW, save coordinator의 dirty/atomic failure, 실제 GLOBAL_MAIL 등록·registry·DB 최종화. JSON/Entity/clock/template/catalog hydration/codec 수집/native 저장·timer는 명시적 로컬 port다. account transaction은 실제 noncommit 입력만 모델링했고, 나머지 로그인 hook은 no-op으로 격리했다. 전체 bootstrap/RPC/실제 재접속·published kick·MSW 예외 전파·native 동시 실행은 미검증이다.
- 문서: Architecture_Guide와 TDD 부록18에 최신 캠페인 조회 실패 전달·로그인 종료·정상 재접속 dirty 복구 계약을 추가했다. GDD 본문/나머지 부록/StateMachine 및 Data Markdown 식별자 검색에서 추가 충돌 없음. 기획·보상 정책 변경 없음.
- 지문: `e42ef9` / `2026-09-12T19:32:41Z`, 관련 37개 파일 및 전체 542 mlua 지문은 [검증 JSON](ReviewEvidence/2026-09-13/campaign_revoke_review_20260913.json). 이전 ACK 지문에서 달라진 관련 파일은 이번 수정한 GlobalMail/Architecture뿐이며, 완료된 ACK·우편 정규화 회귀를 불필요하게 반복하지 않았다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. 연속 정체 0. 다음 행동 하나는 `ObjectiveProgressLogic.ApplyClaim/ClaimAll`의 `ApplyCycleReset` 및 보상 저장 실패·재시도 경계를 대조하는 것이다(후보 `OBJECTIVE-CLAIM-CYCLE-20260913`, 분석 전). 기존 완료된 fact Drain/정산 전달 경계는 새 반례 없이 재개하지 않는다.

### 도메인별 주기와 보상 수령 — OBJECTIVE-CLAIM-CYCLE-20260913 (2026-09-13 KST)

- 재개: `feature/ui2` / `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 기존 변경 14개 보존. `/dungeonexplorers` = `C:\DungeonExplorers` 확인. Control의 다음 행동에서 시작했고 지침 12개 SHA-256 동일(`b83332`), Contract는 현재 원문과 같아 보존했다. 이번 도구에는 session_finish가 있어 구현 후 최종 검증 전에 호출하여 HELD를 받았다.
- 정상 계약: Claim/ClaimAll은 보상·영수증·진행 상태를 UoW로 함께 저장한다. 저장 전 실패는 bytes·캐시 복구 후 재시도 가능하며, 실제 transaction 응답 불확실성은 SaveCoordinator가 readiness를 내려 차단한다. 후자는 읽기 전용 계약 확인이다. 일반 dirty 저장은 `PlayerSaveCoordinatorComponent.WriteDirtyAndWait`의 BatchSetAndWait 및 성공 key별 acknowledge라 주기 marker의 동일성을 보장하지 않는다. `UserDataStorage.d.mlua`의 Batch/Transact 반환 계약도 대조했다.
- 확정 입력·결과: QuestProgress의 주기는 현재, DAILY_REWARD_40은 CLAIMED, activity facts는 현재 게임일 50점이며 AchievementProgress.DAY만 이전인 유효 payload. 기존 ApplyCycleReset의 OR 조건이 현재 퀘스트까지 삭제하고 RefreshMilestones가 수령 가능 상태를 다시 만들어 500 gold를 재지급했다. Claim/ClaimAll × Unix/engine epoch에서 같은 반례를 얻었다. 불일치 상태를 직접 Hydrate했으며 native 부분 저장→재접속 전체를 재현했다고 주장하지 않는다.
- 수정: `ObjectiveProgressLogic.ApplyCycleReset`의 각 cycle에 resetQuests/resetAchievements를 계산하여 해당 도메인의 rows 삭제와 marker 갱신만 허용한다. 현재/미래 marker와 현재 수령 상태를 보존하며 정상 DAY/WEEK 경계·보상·카탈로그·스키마는 유지한다. 신규 API·저장 호출·게임 기획 변경 없음.
- 실행: 최초 harness 전체 method 로드의 ApplyConditionValue 변환 오류는 테스트 범위 문제로 처리하여 실제 사용하는 claim/projection method만 로드했다. baseline `52703`/`058d0f`에서 정상 3 methods 통과 및 재지급 4 subcases 실패(6.687s); 도메인 독립 method 추가 후 해당 method만 `84256`/`2c8e34`에서 4 subcases 실패(1.739s). 수정 후 최종 전체 `91925`/`30b6f2`: **5 methods / subtest 포함 12 scenarios 통과**, 8.258s. `44235`/`ae0874`: architecture 542 scripts / failures 0, diffcheck exit 0.
- 검증 범위: authored catalog CSV 로더·reset/projection/claim·ledger·payload·UoW 실행. 단건/모두 받기, 2 epoch, 반복 snapshot, 경계 직전/정각/새 날 보상, exact rollback·캐시 폐기·재시도·hydrate 후 중복 차단 확인. JSON/Entity/clock/catalog hydration/atomic save는 로컬 port. saveFails는 저장 전 거절이며 불확실 ACK는 실행하지 않았다. WEEK 및 주기형 업적은 합성 입력, 새 날 earned facts는 직접 공급했다. outbox 전달·native DataStorage·RPC·Maker refresh/typecheck/build/play/logs는 미검증.
- 문서: DB 명세 부록02에 도메인별 cycle marker 소유권을 추가하고 StateMachine_Matrix의 일일 초기화 조건을 구체화했다. GDD·Architecture·TDD·보상 부록·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE의 식별자 검색에서 추가 충돌은 없었다. 그 외 문서 영향 없음.
- 독립 읽기 QA `/root/objective_claim_contract`: UoW rollback·불확실 ACK 차단·Batch 부분성공과 수정 guard의 적용 범위, 테스트가 guard를 재구현하지 않음을 확인했다. 파일 변경/실행 없음. 결과는 [검증 JSON](ReviewEvidence/2026-09-13/objective_claim_cycle_review_20260913.json)에 저장했다. 이 JSON에 47개 관련 파일·전체 542 mlua 지문 및 실행/대체 경계가 있다(`2026-09-12T20:02:26Z`). 이전 캠페인 검증의 37개 파일은 모두 동일하여 기존 완료 회귀는 재사용했다.
- 판정: **종결(코드·로컬 검증), 엔진 검증 대기**. 연속 정체 0. 다음 행동은 ApplyClaim 자격 검사 전 공유 캐시 변경이 조기 반환 뒤 BuildSnapshot·저장에 미치는 영향의 추적이다. 이는 미확정 후보이며 이번에 수정한 도메인별 reset·완료된 rollback을 새 근거 없이 다시 조사하지 않는다.

### 거절된 수령의 캐시 계산 경계 — OBJECTIVE-CLAIM-CACHE-20260913 (2026-09-13 KST)

- 사용자가 앱의 도구 상세 포함 설정을 끈 뒤 지시한 Control의 다음 단위에서 재개했다. branch/HEAD 동일, 기존 19개 미커밋 변경 보존. 완료된 주기 reset·수령 rollback 회귀는 반복하지 않았다.
- 새 코드 근거: ApplyClaim은 공유 GetData→ApplyCycleReset→RefreshMilestones 뒤 OBJECTIVE_NOT_COMPLETABLE 등으로 Begin 전에 반환할 수 있다. 출석 처리 완료·pending 없음이면 GetObjectives의 OnAccountLogin/Drain도 게시하지 않고, 후속 BuildSnapshot은 이미 계산된 캐시에서 reset/refreshed=false로 Store를 생략한다. 이 경계는 UoW rollback으로 보호되는 것이 아니다.
- 판정: **선정한 진행 유실·오지급 가설 기각**. 조기 반환 전 변경은 기존 facts·진행 rows·core와 주기로 재구성되는 계산이다. 실제 수령 상태·보상 변경은 Begin 이후이며 두 progress Store와 Commit을 거친다. 새 fact의 정상 적용·기존 출석 receipt 보정에도 명시적 Store가 있다는 소스 계약을 대조했다. 모든 입력·저장 실패가 안전하다는 일반 증명으로 확대하지 않는다.
- 새 실행: `python -B tools/msw/tests/economy/objective_claim_cache_regression.py`, `95202`/`8d368c`, **3/3**, 5.735s, exit 0. 캐시에만 row가 생긴 미완료 거절→실제 OnAccountLogin/빈 Drain/BuildSnapshot의 Store 생략을 확인한 뒤 원본 재hydrate의 공개 snapshot과 비교했다. 후속 유효 수령·저장본의 facts/CLAIMED·재수령 차단, 새 날 자동 포인트 거절의 reset 재계산, legacy 출석+기존 receipt의 warm skip/cold UoW 보정도 확인했다.
- 테스트 범위: 기존 cycle 테스트의 setUp만 재사용하고 그 완료된 테스트들은 실행하지 않았다. production/harness 변경 없음. JSON·Entity·시각·catalog hydration·atomic save는 명시적 local port. snapshot 동등성은 모든 내부 필드·dirty 세대 동등성을 뜻하지 않는다. receipt 없는 신규 로그인·새 fact 전달·RPC/codec/native 저장·Maker refresh/typecheck/build/play/logs·실제 재접속은 미실행이다.
- 확인된 문서 불일치 수정: Architecture_Guide, 부록17 Runtime_Implementation_Contract, 부록18 TDD에 사본 API 제공과 전체 호출자 전환 완료를 구분하고 현재 ObjectiveProgressLogic의 파생 캐시/Store/UoW 경계를 적었다. 현재 구현 사실의 정정이며 기획 의도·코드 변경은 없다. GDD 본문·다른 부록·StateMachine·Data Markdown 검색에서 추가 충돌 없음.
- 독립 QA `/root/objective_claim_contract`는 캐시만 바뀐 실제 경로 및 테스트의 실제 메서드 실행을 확인했고 판정 범위를 공개 snapshot·선정된 facts/수령 상태로 제한했다. 작업자 파일 변경/실행 없음. 상태 지문과 한계는 [검증 JSON](ReviewEvidence/2026-09-13/objective_claim_cache_review_20260913.json)에 인수했다. 기존 47개 지문 중 45개 동일, 달라진 2개는 이번 문서이며 전체 542 mlua 지문은 동일하다. 첫 집계의 문자열 정렬 차이는 WindowsPath 정렬로 대조해 소스 변경이 아님을 확인했다.
- 연속 정체 0. 재개 조건은 durable 데이터에서 복원 불가능한 구체 입력 또는 파생 캐시만 소비하고 progress 게시를 생략하는 새 fact/보상 경로다. 다음 행동은 `SkillEquipmentApplicationLogic.DismantleEquipment → PlayerInventoryComponent.DismantleEquipment`의 장착/버전 검사·보상/저장 실패 경계 대조이며, 후보 `INVENTORY-DISMANTLE-COMMIT-20260913`는 아직 분석 전이다.
- 최종 확인: `df2ca6` diffcheck exit 0, `dc0ef5` 관련 53개 지문 일치·542 mlua 동일·Control 72행·총 22개 변경·staged 없음. session_finish HELD 뒤 후속 장비 분해 검토 지시를 수신했으며, 이 항목은 종결하고 해당 다음 단위로 진행한다.

### 장비 분해 거절·복원·재시도 — INVENTORY-DISMANTLE-COMMIT-20260913 (2026-09-13 KST)

- Control의 다음 단위를 후속 지시로 수행했다. branch/HEAD 동일, 직전 미커밋 22개 보존. any 규정 전문을 먼저 재조회했으며 타입 변경 없음. 기존 캐시/주기 완료 검사는 반복하지 않았다.
- 정상 경계의 새 근거: RequestDismantleEquipment(BridgeCharacter 362–373)는 caller/envelope/integer 검사 뒤 직렬화·인가 경로로 진입한다. Inventory 287–321의 분리된 사본에서 duplicate/action 일치 → version → 존재/귀속/잠금/장착 검사 후 330–343에서만 삭제·영수증을 게시한다. 슬롯 참조 또는 boundCharacterId 하나만 장착을 나타내도 거절한다. UoW 시작 이후여도 이 거절은 사본을 버리므로 참가 payload가 바뀌지 않는다.
- 보상·저장 실패: Application 529–555는 Inventory/Resources를 함께 UoW에 넣고, 지급 실패는 Rollback, Commit 실패는 UoW 98–102의 원문 복원을 거친다. SaveCoordinator 305–310의 native 오류/불완전 ACK는 DBManager 557–565로 readiness를 닫는다. 저장 전 확정 거절의 재시도는 실행했고, 불확실 native 저장 후 차단·실제 재접속은 소스 계약만 확인했다.
- 확정 결함: 정상 분해 원자 저장 후 다른 일반 재화 작업 64건이 분해 지급 receipt를 FIFO에서 제거한다(정책 CSV). Inventory는 최근 분해 50건 기준이라 같은 요청의 분해 receipt가 남는다. Inventory duplicate 응답의 rewards를 Application이 다시 AddWalletOnce에 전달해 추가 보상을 지급·저장했다. 동일 item/action의 version 검사가 duplicate 뒤인 것도 확인했다. 실제 AddGoldOnce로 eviction을 유발했으며 receipt를 직접 삭제해 만든 반례가 아니다.
- 최소 수정: SkillEquipmentApplicationLogic.DismantleEquipment의 거절 반환 조건에 `result.duplicate == true`를 추가(설명 주석 포함 +3/−1). 완료 분해는 기존 성공 결과만 반환한다. 최초 삭제·보상/영수증 원자 저장·실패 복원·금액·기획은 유지한다.
- 실행: 최초 fixture 준비의 정책 CSV 컬럼명 오류(`35841`/`425587`)는 앱 실행 전 오류로 구분해 실제 policyKey/numberValue로 고쳤다. 수정 전 `31427`/`aa56b3`: 5 methods 중 정상 4개 통과, eviction warm/reload 2 subcases가 재지급으로 실패, 7.456s. 동일 test SHA-256 `f5ffc8e1f6496bee5c09cfed610bf362d4b40b6099f5b1096d7bcbcff56e7e83`로 수정 후 `9023`: **5 methods/11 scenarios 통과**, 7.481s. 결과는 작업자 read `TAE`의 background 출력으로 먼저 전달돼 같은 기록의 continuation에서 회수했다. unavailable write_stdin 때문에 테스트를 재시작하지 않았다.
- 대조: stale version·슬롯 장착·bound 장착·잠금·각인 대기·귀속 거절 6사례, 같은 action/다른 장비 거절, wallet 범위 오류 후 장비 복원·재시도, 저장 전 실패의 양쪽 exact bytes/캐시 폐기·저장본 보존·재시도, eviction 후 warm/reload 재전송을 확인했다. `18643`/`f71b03` architecture 542 scripts/13 payloadOwners/30 screens/70 supportContracts/failures 0 및 diffcheck exit 0.
- 검증 한계: actual Application/Inventory/Resource writer/Support/UoW 본문을 실행했다. CSV 기반 catalog hydration·Entity·JSON·client snapshot·atomic storage는 local port이며 catalog loader 검증·full character payload는 제외했다. 64회 AddGoldOnce 후 Resources 1회 저장이며 64개 native transaction이 아니다. Maker refresh/typecheck/build/play/logs·RPC scheduling·native timeout/late commit/실제 재접속은 미실행이다.
- 문서: 경제 부록12 분해 규칙과 Architecture_Guide의 저장 계약에 완료 분해 재지급 차단을 반영했다. GDD 본문·다른 부록·StateMachine·관련 DATA_EDIT_HERE/ASSET_EDIT_HERE 식별자 검색에서 추가 충돌 없음. 기존 문서 hunk와 다른 미커밋 변경을 보존했다.
- 읽기 QA `/root/objective_claim_contract`: 수정/test의 필수 누락 없음, 별도 비원자 legacy 복구 계약 없음. 확인한 도입 버전 d3bd1f80도 saveAll 원자 저장이며 전체 과거 운영 데이터 검증으로 확대하지 않는다. 파일 변경/실행 없음. 전후 실행·한계·29개 관련 해시·전체 mlua 지문은 [검증 JSON](ReviewEvidence/2026-09-13/inventory_dismantle_review_20260913.json), 지문 시각 `2026-09-12T20:48:48Z`.
- 판정: **코드·로컬 검증 종결, 엔진 검증 대기**. 연속 정체 0. 다음 행동은 보호 정제 `ApplyEngravingRefine`의 비용 선차감·inventory duplicate·저장 실패 재시도 경계 확인(`ENGRAVING-REFINE-RETRY-20260913`, 분석 전). 새 관련 변경·반례 없이 이번 분해와 앞서 완료한 항목을 재개하지 않는다.
- 후속 최종 확인 `1c1567`: 관련 29개 해시 일치, 테스트는 baseline/수정 후 동일, 전체 542 mlua 중 직전 캐시 단위 이후 변경은 이번 SkillEquipmentApplicationLogic 하나뿐이다. 5개/11사례 결과를 재사용했다. Control 73행, 총 미커밋 26개, staged 없음, diffcheck exit 0. 완료 분해/영수증 식별자로 live GDD·Architecture·StateMachine·Data Markdown을 다시 좁게 대조했다. StateMachine의 공간 확보 후 정산 재개, starter 분해 금지, TDD 요청 guard, Data의 WALLET/보존 정책은 현재 구현과 일치해 추가 문서 영향 없음. 미래 계획·과거 기록은 변경하지 않았다.

### 보호 정제 완료 요청의 비용 재차감 — ENGRAVING-REFINE-RETRY-20260913 (2026-09-13 KST)

- Control의 다음 대상을 이어갔다. `/dungeonexplorers` = `C:\DungeonExplorers`, branch `feature/ui2`, HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 시작 미커밋 26개 보존. 지침 12개 해시를 `9bf136`으로 대조했고 동일 Foundation은 사용자 재개 예외로 복원했다. any 원문 선조회, 타입 변경 없음.
- 확정 조건: 보호 정제 완료 뒤 다른 일반 재화 작업 64건이 Resources의 `refine-protect:<action>`을 정리해도 Inventory의 완료 기록은 남는다. Application의 선차감→Inventory 중복 반환→goldResult.mutated 저장 순서 때문에 추가 10,000 메소와 대원 장비 버전이 반영될 수 있었다. 잔액 부족이면 완료 요청에 GOLD_LOW를 반환했다. 같은 ID의 비보호→보호 재전송도 정제 없이 비용을 차감했다.
- 근거: BridgeCharacter `RequestApplyEngravingRefine`→Support `RunRequest`/`DispatchMutation`→`ValidateCaller`는 소유권·입력·직렬화·속도만 검사해 완료 ID 재진입이 가능하다. InventorySupport `BuildApplyEngravingRefine`는 appliedOps를 버전보다 먼저 확인한다. ResourceSupport `SupportIndexAppliedOperation`과 정책 CSV는 일반 영수증 64개를 유지하고 해당 비용은 pin 대상이 아니다. UoW→DBManager→Coordinator→`UserDataStorage.TransactSetAndWait` 계약상 최초 정제/비용은 원자 저장이다.
- 최소 수정: `SkillEquipmentApplicationLogic.ApplyEngravingRefine`에서 Inventory 결과를 비용 앞에서 확인하고, 성공하되 mutated=false이면 즉시 반환한다. 신규 정제 비용 부족은 UoW rollback으로 Inventory도 복원한다. 기존 저장 실패 복원·정제석·보호 티어/금액은 유지했다. 기존 분해 hunk는 그대로 보존했다.
- 수정 전 실행 `33832`/`86d818`: 정상 3 methods 통과, 영수증 정리 warm/reload×충분/부족 잔액 4사례와 보호 옵션 변경 1사례가 실제 Lua assertion에서 실패, 7.786s. 앞선 `1019`는 fixture CSV 컬럼명 오류로 앱 동작을 실행하지 못한 준비 실패이며 결함 재현으로 세지 않는다.
- 수정 후 동일 test SHA-256 `10a142777582916a049b1eb828bbdc9d9c28ff8fc68ce0185590f8943bd31aeb`, `25332`: **5 methods/18 scenarios 통과**, 7.806s. 완료 출력은 세션 `2026-09-12-a6dc5efe`의 `T2Y` read background에 전달되어 session.read continuation으로 회수했다. 같은 배치 architecture는 542 scripts/13 payloadOwners/30 screens/70 supportContracts/failures 0, diffcheck exit 0. 완료된 이전 회귀는 반복하지 않았다.
- 검증 범위: 정상 보호/비보호·즉시 중복, 저장 전 실패와 모든 참여 payload exact bytes/저장본 보존·재시도, stale/잠금/각인대기/빈 소켓/정제석 부족/잘못된 소켓/없는 장비/골드 부족/저장 중 거절, 실제 AddGoldOnce 64회 뒤 재전송을 확인했다. 골드·정제석·각인 옵션/티어·장비 버전·저장/추첨 횟수를 대조했다.
- 관찰 가능한 순서 차이: 새 요청의 골드 부족은 Inventory 검사/추첨 뒤 복원되고, Inventory 오류가 함께 있으면 해당 오류가 먼저 반환된다. 완료 요청은 추첨하지 않는다. 상태/비용/정제 규칙 변경은 없다. local JSON/Entity/client snapshot/catalog hydration/atomic save와 결정적 RNG 입력을 사용했으며, 실제 native ACK·RPC·Maker refresh/typecheck/build/play/logs·재접속은 미실행이다. 64회 재화 메서드 후 Resources 1회 저장이며 native 거래 64회가 아니다.
- 문서: 성장 부록09·경제 부록12·Architecture_Guide에 원자 저장/완료 비용 차단/실패 복원을 반영했다. 다른 GDD·StateMachine·DATA_EDIT_HERE/ASSET_EDIT_HERE는 식별자 검색상 추가 충돌 없음. 기획·CSV·과거 기록 변경 없음. 독립 읽기 QA `/root/refine_contract_check`는 호출 도달/원자 저장 계약과 수정/회귀의 중대한 누락 없음을 확인했다. 파일 변경·테스트 실행은 주 에이전트만 수행했다.
- [검증 JSON](ReviewEvidence/2026-09-13/engraving_refine_review_20260913.json), 지문 시각 `2026-09-12T21:21:01Z`, 관련 38개 SHA-256과 전체 542 mlua 지문 기록. 직전 완료 지문을 복원 대조해 실제 source 변경은 Application 하나임을 확인했다. 정체 0. 코드·로컬 검증 종결/엔진 대기이며, 재개 조건은 관련 변경·새 반례·검증 결함이다. 다음 독립 후보는 `ExchangeSkillFragments` 비용/중복/저장 실패 경계(`SKILL-FRAGMENT-EXCHANGE-20260913`, 분석 전).
- 최종 대조 `778edb`: 관련 38개 지문 일치, 전체 542 mlua 동일, 전후 test 동일, 총 미커밋 29개 모두 미스테이지, diffcheck exit 0, Control 74행. session_finish HELD 이후 남은 검증·문서 정리를 완료했으며 후속 지시/RELEASED를 기다린다.

### 스킬 파편 교환 실패 경계 검토 — SKILL-FRAGMENT-EXCHANGE-20260913 (2026-09-13 KST)

- 기존 Control의 다음 대상을 이어갔다. 시작 branch `feature/ui2`, HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, 미커밋 29개 보존. `50523d` 지침 12개, `abbc25` 직전 관련 38개 및 전체 542 mlua 지문 동일. 게임 코드 수정 없음.
- 새 코드 근거: Application 107~144행→Inventory 366~406행은 완료 receipt를 버전/잔액보다 먼저 확인하고, 검증 후 인벤토리 작업 사본에 비용·스킬석·receipt를 함께 게시한다. UoW 70~104행은 실패 시 모든 참여 payload를 RestorePayload로 복원한다. Bridge FIFO는 완료 ID를 제거하지 않아 재전송이 실제 Application에 도달할 수 있다.
- 새 실행 `python -B tools/msw/tests/economy/skill_fragment_exchange_regression.py`, `6406`/`07cc81`: **4 methods/25 scenarios PASS, 6.188s**. 등급×정식/별칭 8, 거절 11, 저장 전 실패 복원/재시도 4, 완료 중복 즉시/재수화 2. 비용·지급·영수증·payload·held cache·저장 횟수로 가설을 기각했다. 실제 authored 본문을 실행하며 CSV hydration/JSON/Entity/snapshot/atomic save는 local port. native 불확실 ACK·RPC·coordinator dirty 재처리·Maker·실제 재접속 미실행. 중복 응답 code/version은 실행 assertion 밖이다.
- 문서 수정 전 근거: SkillGradeEconomyData.csv 2~6행, 경제 부록12 217·540~549행, 부록13 207행이 일반/희귀/영웅/전설 6/8/10/12 교환을 확정한다. 성장 부록09 453·1285행 두 곳만 일반~전설로 정정했다. 현재 동작 설명이며 기획·미래 계획·과거 기록은 변경하지 않았다. 역치환 검증 `3146e1`이 시작 SHA-256과 일치해 기존 정제 문구를 포함한 나머지 내용 보존을 확인했다.
- [검증 JSON](ReviewEvidence/2026-09-13/skill_fragment_exchange_review_20260913.json), `2026-09-12T22:41:41Z`/`c76582`: 관련 44개 해시, 542 mlua 지문과 시험 원문 동일성, 시작 변경 보존 기록. 25사례 실행을 재사용하고 전체 architecture/과거 회귀를 반복하지 않았다. 독립 읽기 QA `/root/fragment_contract_check`가 요청 도달·시험 판정 범위를 확인했으며 파일 수정/실행 없음.
- 판정: **코드 가설 기각, 문서 정정 종결**. 은퇴/출정 상태의 계정 교환 허용 여부는 명시 계약이 없어 임의 제한하지 않았다. 정체 0. 다음 독립 경계는 `UseMasteryStones`의 spends 입력·부분 실패이며, 이번 항목은 관련 변경·새 반례·검증 결함만 재개한다. session_finish HELD 후 문서 마무리 후속 지시를 수행했다.
- 최종 정합성 `85f064`/`2026-09-12T22:44:03Z`: 관련 44개 지문 일치, 시험 입력/하네스 변경 없음, Status 기존 내용의 prefix SHA-256 일치, 미커밋 31개·staged 없음·diffcheck 0·Control 75행. 후속 검사를 새로 실행하지 않고 동일 25사례 결과를 재사용했다.

### 숙련석 배치 소비의 후반 거절 — SKILL-MASTERY-SPEND-20260913 (2026-09-13 KST)

- 후속 지시로 Control의 다음 경계를 조사했다. 관련 diff `5512a2`는 기존 정제/분해 변경뿐이며 시작 미커밋 31개를 보존한다. 앞 교환/문서 항목의 시험·해시 검사를 반복하지 않았다.
- 가설: 첫 spend는 유효하고 뒤 spend가 잘못되면 앞 숙련도/돌 소비가 원본에 남는가. `PlanStoneSpend` 150~194는 모든 항목을 읽기 검증한 뒤 로컬 plan만 반환한다. `CoreSchemaLogic` 183~210은 비유한/소수 count와 sparse/object 목록을 막고, Policy는 합계·중복 슬롯·알 수 없는 key·빈/최대 슬롯을 적용 전에 거절한다.
- 호출/소유권 근거: UI Confirm 489~499→BridgeCharacter 199~210→Application 425~467→Inventory 463~502. Application의 character는 CreateWorkingCopy에서 온 분리된 초안이다. Policy ApplyStoneSpendPlan은 입력 table을 직접 변경하며 자체 rollback이 없지만, 유일한 Inventory 호출자는 전체 plan/잔액을 먼저 확인하고 적용 성공 뒤에만 차감·receipt·payload를 게시한다. Character 게시도 ok && mutated 아래에 있어 가정상의 후반 적용 실패가 원본에 남지 않는다. 참조 검색 `f9ae69`, 독립 검증 `d04feb`.
- 저장 실패/재전송은 UoW 47~104의 참여 payload 복원과 Inventory 473~475의 선행 완료 receipt로 판단했다. native 불확실 ACK는 Coordinator 305~310의 BlockUnsafeSaves 대상이며 일반 즉시 재시도로 간주하지 않는다. 이번 판정은 **코드·계약 분석만**이며 신규 Lua·회귀·Maker·엔진·실제 재접속 실행 없음. 앞 교환25사례를 숙련석 증거로 사용하지 않았다.
- **가설 기각, 코드·테스트 수정 없음, 문서 영향 없음**. 부록13 36~74·부록08 123~126·DATA_EDIT_HERE 26의 기존 숙련도 계약과 일치한다. 임의 plan/shared character를 넘기는 새 호출자·성공 전 게시 변경·새 반례/검증 결함이 재개 조건이다. catalog 초기 로드·native scheduling은 미확인이다.
- [코드 검토 JSON](ReviewEvidence/2026-09-13/skill_mastery_spend_review_20260913.json), `180056`/`2026-09-12T22:49:36Z`, 관련 18개 SHA-256과 한계를 저장했다. 독립 읽기 담당 `/root/fragment_contract_check`도 같은 범위의 기각 근거를 확인했으며 파일 변경/실행 없음. 정체0. 다음은 `UseInjuryRemedy`의 비용·치료·저장 실패/완료 재전송 경계이며 session_finish HELD 지시를 따른다.

### 회복제 비용·부상 저장과 재전송 — INJURY-REMEDY-RETRY-20260913 (2026-09-13 KST)

- HELD 후속 지시의 숙련석 저장 false/예외 경계는 직전 JSON의 UoW·Coordinator 근거를 재사용했다. 다음 회복제 경계로 이동했으며 시작 미커밋 32개 보존, 게임 코드·테스트·GDD 변경 없음.
- Application 471~524는 Resources 완료 receipt를 비용/부상 검사보다 먼저 확인한다. Resources Support 517~546은 전체 비용/잔액을 검증한 뒤에만 차감·receipt·payload를 생성한다. Application은 Resources/Characters의 기존 payload를 UoW로 잡은 뒤 약품 1개 차감·부상 NONE 게시·두 도메인 저장을 수행한다. 알려진 저장 거절은 비용·부상·receipt를 함께 복원한다. 보존 receipt 재전송과 알려진 실패 손실 가설은 **코드 근거로 기각**.
- 새 보존 경계: Resources Support 16~56/73~75/95~184, Component 29~101에서 일반 receipt는 FIFO 상한64 및 byte watermark로 정리된다. 회복제에는 별도 pin이 없고, 64는 최소 보존 보장이 아니다. 정리 후 새 동일 부상+약품 잔액이 있으면 오래된 요청도 새 치료로 처리될 수 있다. 현재 일반 이력 계약을 넘어서는 영구 멱등성 요구는 찾지 못했다.
- **정리 후 정책 보류**: 부족한 근거는 회복제 action ID에 요구되는 장기 보존 범위다. 대안은 일반 제한 보존 유지 또는 요구 확정 후 부상 세대 결합/완료 이력 보존이다. 영구 pin·스키마 추가는 기획/운영 정책 변화이므로 구현하지 않았다. 더 강한 계약, 보존 중 재차감 반례 또는 관련 코드 변경 시 재개한다.
- 문서 영향 없음: 경제 부록12 425~430은 경상/중상 각각 소형/대형 회복제 1개로 즉시 정상 상태가 되는 현재 구현과 일치한다. Architecture 720의 일반 FIFO/pin 설명은 과거 기록 그대로 유지했다. 새 Lua·회귀·Maker·native 저장·실제 재접속 실행 없음. 불확실 ACK는 Coordinator의 unsafe-save 차단 대상이며 로컬 복원이 실제 저장 결과를 확정하지 않는다.
- [코드 검토 JSON](ReviewEvidence/2026-09-13/injury_remedy_review_20260913.json), `1f3ddf`/`2026-09-12T22:55:49Z`, 관련 14개 SHA-256·조건·한계 저장. `/root/fragment_contract_check` 독립 읽기도 같은 일반 보존 정책을 확인했으며 파일 변경/실행 없음. 정체0. 다음은 `FacilityJobDomainLogic`의 이전 치료 작업 완료가 이후 부상을 변경할 수 있는지 확인한다.

#### 같은 문제 후속 — 요청 수명과 명시 보장 범위

- 새 caller 근거 `b17202`/`285372`: 유일한 authored 치료 RPC 호출은 MaintenanceActionController 125~141/200~201에서 매 동작 새 GUID를 생성한다. 회복제 ID를 pending에 보관하거나 재전송하는 호출자는 없다. 결과 처리 MaintenanceUI 1115~1167은 실패 표시 또는 새 Load 조회만 수행한다. Bridge의 자동 재시도는 Load/LOAD_NOT_READY 한정이며 LastClientActionId는 선언/대입 외 읽는 곳이 없다. 서버 FIFO는 처리/로그아웃 때 대기 closure를 제거하지만 만료 ID 증거를 저장하지 않는다. native 전송 수명은 미검증이다.
- 서버 수락 범위: 본인 Bridge·envelope·rate/queue·계정 준비·ID 길이8~80/제어문자 제외를 통과하고 receipt가 없으며, 소유 캐릭터가 존재·비은퇴·비출정이고 현재 부상과 약품 종류가 일치·잔액1개·UoW 준비 조건을 만족해야 새 처리가 가능하다. 성공 확정에는 commit도 필요하다. 요청 시각/부상 세대/expectedVersion 인수나 검사는 없다. 새 부상이라는 사실만으로 실패를 확정하지 않았다.
- 새 계약 근거: GDD03 25~34와 TDD18 390~402/1340은 동일 ID의 기존 결과/no-op을 명시한다. GDD02 195~196과 같은 상위 TDD18 2036은 일반 이력 정리를 명시한다. 따라서 앞 “영구 보장 요구 미확정”은 **중복 계약 부재가 아니라 정리 후 처리와 보장 범위를 연결한 규정의 부재**로 한정한다. GDD03 237~239의 자동 mutation 반복 금지·12초 화면 소유권은 서버 ID 만료 기간을 정하지 않는다.
- 판정: 보존 receipt 재전송은 명시 보장 안에서 무변경 처리한다. 정리 후 현재 부상 불일치는 거절한다. 정리 후 모든 현재 조건이 맞는 재처리는 보존된 증거 범위 밖이지만 일반 no-op 문구의 명시 예외도 아니다. 무조건 준수/위반 또는 무기한 보장으로 확정하지 않고 **계약 공백 보류**. 필요한 결정은 보장 경계와 경계 밖 stale 거절/재조회/새 처리 여부, 치료의 부상 세대 결합 필요성이다. 정책 확정·보존 중 반례·authored 장기 재시도 경로·관련 변경이 재개 조건이다.
- 동일 JSON `REQUEST_LIFETIME_CONTRACT`, `55cb88`/`2026-09-12T23:03:57Z`에 후속15개 SHA-256 및 독립 문서 검토를 저장했다. 코드·테스트·GDD 수정/새 실행 없음. 정체0. 저장 실패와 보존 중 재전송의 기존 근거는 재사용했고 다음 독립 시설 완료 경계로 이동한다.

### 이전 시설 치료와 뒤늦은 자동 정산 — INJURY-FACILITY-COMPLETION-20260913 (2026-09-13 KST)

- 앞 회복제 보존 계약은 보류하고 재독하지 않았다. `2fd156`에서 직전 JSON 유효·Control77행·미커밋33개·staged없음·문서 diffcheck0 확인. 시설/캐릭터 코드는 시작 diff없음. 관련 Skill Application에는 기존 정제/분해 변경만 있다.
- 요청 순서의 정상 시작 조건: 회복제로 injury가 NONE이 되어도 시설 job의 RUNNING/READY는 남는다. PendingJobComponent 230~263→CharacterData.GetEligibility→CharacterDomain 308~329가 이를 CHARACTER_JOB_LOCKED로 판정한다. 수동/자동 신규 출정의 preflight와 실제 시작 모두 이 검사를 사용한다. 취소된 옛 job은 ClaimJob에서 JOB_NOT_READY, 이미 수령한 job은 duplicate로 반환되어 이후 부상을 지우지 않는다.
- 새 반례: 먼저 출정한 자동 탐험이 즉시 정산 실패로 CLAIMABLE에 남은 상태다. auto는 snapshot.memberIds로 점유하고 runLockId를 설정하지 않는다. BridgeComponent 190~211·SettlementApplication 282~337은 archive 조회/시뮬레이션 실패 시 CLAIMABLE을 남길 수 있다. 수정 전 치료 시작의 Support→Domain은 runLockId와 lifecycle.jobs만 검사해 해당 대원에게 비용을 받고 치료 작업을 만들었다. 이후 회복제→자동 재정산의 부상 적용→READY 치료 claim은 characterId만으로 현재 부상을 지울 수 있다. 실제 native 실패/재정산 전체 실행은 하지 않았으며 이 연결은 조건부 코드 근거다.
- 수정 전 계약: GDD02 158~159는 탐험·치료의 충돌 mutation 금지와 PendingJobs/ActiveRun 점유 판정을 명시한다. GDD12 441은 치료 중 신규 탐험 금지, TDD18 667~677은 작업 잠금 및 claim 시 효과 적용을 규정한다. 독립 문서 검토도 같은 근거를 확인했다.
- 최소 수정: `PendingJobSupportLogic.SupportStartLifecycleJob`에 7행 추가. HEAL_LIGHT/HEAL_HEAVY이며 완료 lifecycle.appliedOps가 없는 요청에 기존 HasActiveJobForCharacter 검사를 적용해 비용/작업 생성 전에 기존 CHARACTER_BUSY로 거절한다. 완료 시작 ID는 기존 duplicate 경로를 유지한다. 다른 생애주기 종류·회복제 정책·job 형식·비용·시간은 변경하지 않았다.
- 실제 authored 회귀 `python -B tools/msw/tests/lifecycle/injury_facility_completion_regression.py`: 수정 전 `d04341`, 6 methods/20 scenarios 중 active-auto10사례가 `accepted: OK` assertion으로 실패, 나머지10통과(12.308s). 수정 후 root `34e3b7`/session59339 **20사례 전부 PASS,12.238s,exit0,lua_errors[]**. 완료 출력1366bytes는 `/root/fragment_contract_check`의 Support280~355/회귀파일 독립 read 끝에 전달됐고 원 JSON을 인수했다. 완료 chunk/정확한 호출 시각은 미제공. 결과가 root write_stdin에 없다는 이유로 재실행하지 않았다.
- 검증 범위: 경상/중상×active auto5상태 거절10, 정상·같은 시작 ID2, 타 대원/종료 auto4, 저장 전 실패 복원·재시도1, 회복제 결과 이후 시설 잠금1, 취소/완료 옛 job의 이후 부상 보존2. 실제 Application·PendingSupport·Domain·점유·원장·payload·UoW 본문을 실행했다. JSON/Entity/시간·CSV hydration·일부 미사용 catalog 준비 필드·snapshot·atomic save는 local port다. 하네스 의존성/CSV 읽기 초기 오류는 비교 전에 해결했고 게임 결함 증거로 세지 않았다.
- 문서 확인: GDD02 Characters에 현재 치료 점유 검사와 완료 시작 ID 재전송 설명1항목 추가. GDD 본문·09/12/18·Architecture·StateMachine·DATA/ASSET_EDIT_HERE 관련 서술은 추가 변경 필요 없음. 과거 기록/미래 계획을 소급 수정하지 않았다. Maker refresh/typecheck/build/play/logs·native archive/저장·RPC·실제 재접속 미실행.
- [검토 JSON](ReviewEvidence/2026-09-13/injury_facility_completion_review_20260913.json) `4bad49`/`2026-09-12T23:20:22Z`: 소스·하네스·CSV·문서49개 SHA-256, 전후 동일 시험 SHA `50fc306d…aba5d`, 기존 비대상25개 지문 일치. 독립 QA는 새 가드의 범위·완료 재전송·실제 본문 assertions를 확인했고 별도 실행/파일 변경 없음. 신규 시작 차단은 수정 완료, 엔진 검증 대기.
- **보류**: 이미 저장된 auto+치료 공존 상태의 취소·환불·완료 순서와 부상 세대 이관은 명시 복구 정책/실제 영향 데이터가 부족하다. 자동 데이터 정리는 하지 않았다. 실제 공존 저장본·복구 정책·새 우회 호출·native 반례·관련 변경 시 재개한다. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job 결합·비용·저장 실패/완료 재전송 검토다.
- 최종 확인 `834093`/`2026-09-12T23:23:53Z`: Support7행·GDD02 한 항목을 역치환한 해시가 각각 시작 상태와 일치, 시험 원문 동일, Control80행·변경36개·staged없음·diffcheck0. 뒤늦게 도착한 “수정 후 실행 중 검사 마무리” 후속 지시는 이미 전달된 session59339 완료 결과로 충족했다. 동일 회귀를 반복하지 않았으며 최종 판정·출력 위치를 Control에 정합시켰다.

## RELEASE-AUTO-OCCUPANCY-20260913 — 방출 진입점의 자동 미정산 점유 가설 기각

- `GameRequestBridgeMarketLogic.RequestReleaseCharacter` 한 진입점을 추적했다. Application180~220/302~329는 실제 PendingJobs를 GetEligibility에 전달해 예약 전에 검사하고, 예약 후에도 재검사한다. PendingJobs230~263의 CLAIMABLE/snapshot.memberIds 점유는 runLockId가 비어도 true다. 기존 치료20사례를 재실행하거나 방출 실행 증거로 사용하지 않았다.
- 하위 `CharacterData.RemoveForMarket`254~299는 버전·최소 로스터·runLockId·PendingJobs 점유를 제거 전에 검사한다. `PendingJobs.ReleaseCharacterLinks`267~293도 점유를 연결 변경 전에 검사한다. 신규 방출 대상의 제거/보상 경로는 차단된다. 단, 진입부 ReconcileReleaseOutbox는 과거 작업을 복구할 수 있으므로 진입 전체가 무변경이라는 주장은 하지 않는다.
- GDD09 1306의 탐험·치료 등 잠금 대원 방출 금지 및 GDD02 점유 계약과 일치한다. GDD07 279~285의 확정 후 연결 정리는 금지의 예외가 아니다. 독립 문서 검토도 같은 계약을 확인했다. **코드·계약 근거로 기각**, 새 가드·테스트·게임/GDD 변경 없음. native CAS·RPC·Maker 및 로컬 방출 실행은 미실행.
- [검토 JSON](ReviewEvidence/2026-09-13/release_auto_occupancy_review_20260913.json), `209444`/`2026-09-12T23:28:31Z`, 관련11개 SHA. 새 우회 호출·관련 변경·구체적 점유 대원 방출 반례만 재개한다. 정체0.
- 후속 사용자 지시로 다음 행동은 시장 예약 성공 후 재검사/로스터 제거 거절의 예약·대원 상태와 취소/복구/재시도 경계다. `22ba5c`에서 기존 Status에 같은 실패 경계의 종결 기록이 없음을 확인했다. 성장 정책 변경 및 승급 가속은 미검토로 남긴다.

## RELEASE-RESERVATION-FAILURE-20260913 — 예약 후 로스터 제거 거절과 복구

- `22ba5c`의 Status 검색에는 같은 pre-commit 거절의 종결 기록이 없었다. 이후 security_hardening_cases332~401과 과거 Security_Hardening117~118에서 인접한 로컬 저장 실패·고아 예약/미확정 ACK 복구 근거를 찾았다. 이를 재사용했으며 기존 전체 시험을 반복하지 않았다. 그 시험은 실제 RemoveForMarket의 버전 거절을 실행하지 않는다.
- 구체적 도달 입력: 다른 자격은 유효하고 action ID는 새 값이지만 expectedVersion만 오래된 요청이다. Application180~220은 버전을 받지 않으므로 313~320의 예약이 성공할 수 있고, 실제 CharacterData254~265가 VERSION_CONFLICT로 거절한다. Application260~264는 UoW payload를 복원하고 CANCEL_RELEASE를 시도한 뒤 원래 거절 코드를 반환한다. outbox 생성272/보상278/Commit284에는 도달하지 않는다.
- 예약 후 점유 재검사 거절321~325도 추적했지만, 같은 계정 RPC는 RunRequest FIFO·RunAccountOperation이 yield 전체를 직렬화한다. 일반적인 두 RPC의 점유 경합을 재현했다고 주장하지 않는다. 이번 확정 실패 조건은 stale version이다.
- 취소 성공은 실제 `DELETED` 상태와 character=nil이다(MarketLogic542~556). CANCELLED라는 상태는 이 경로에 없다. 취소 I/O/CAS 미확정이면 PENDING 또는 이미 DELETED일 수 있다. 두 상태 모두 시장 조회445~468·입찰503~507·만료 처리334~355에서 거래 대상이 아니므로 방출 미확정 대원이 활성화되지 않는다.
- 다음 안전한 owner reconciliation은 committed outbox에 없는 자기 PENDING만 지우고 listingOrder/appliedOps도 제거한다(700~734). 계정 로드 실패·쓰기 중에는 실행하지 않으며, 확정 outbox가 있으면 활성화한다. 로컬 Commit 응답 미확정286~288에서 임의로 취소하지 않는 기존 분기는 유지한다.
- **자산 일관성 가설 기각/소스·계약 근거**. StateMachine344~347, GDD02 241·GDD18 1927~1928, ReleaseRunbook173~176과 일치하며 게임·GDD 변경 없음. native CAS/RPC/재접속·Maker 및 이번 로컬 회귀는 미실행. 저장 장애 동안의 무조건적인 복구 완료는 주장하지 않는다.
- **정책 보류**: 취소 확정 ID는 live DELETED일 때 OPERATION_FINGERPRINT_CONFLICT, 퇴역 기록 후 OPERATION_ALREADY_TERMINAL이다. 미확정 취소의 고아 정리는 operation 인덱스도 지워 ID 재사용이 가능하다. 기존 문서가 실패 action의 재사용·응답 통일 방식을 정하지 않으므로 어느 쪽으로도 임의 변경하지 않았다. 명시 정책이나 구체적인 재시도 장애가 재개 조건이다.
- [검토 JSON](ReviewEvidence/2026-09-13/release_reservation_failure_review_20260913.json) `e16919`/`2026-09-12T23:37:18Z`: 최초16개 지문 및 GDD03 정확 경로 보완. 독립 문서 확인 결과 인수, 실행 테스트0·새 테스트0·게임 변경0. 기존 치료20사례와 방출 점유 기각은 보존했다. 정체0. 다음 행동 하나는 RequestSetGrowthPolicy의 CLAIMABLE snapshot/live 정산 계약 확인이다.

- 마감 확인 `9b13f5`/`2026-09-12T23:39:29Z`: Control83행·관련17개 지문·미커밋38개·staged없음·diffcheck0·기존 Status prefix 보존. 후속 저장 후 활성화 실패 요청은 같은 Application/Domain/회귀 소스17개 지문 일치 및 과거 보안 기록118/현재 cases220·227~228·373~401로 재사용했다. 실패 시 확정 로스터 제거·보상·outbox를 유지하고, 같은 listing ID의 PENDING→LISTED 또는 이미 LISTED를 ACK한다. 복구는 새 예약·보상·대원 복원을 호출하지 않는다. 신규/반복 실행 없음; native CAS·재접속 한계 유지. 세부는 같은 JSON의 COMMITTED_RELEASE_ACTIVATION_RECOVERY_REUSE. 지시대로 다음 미검토 성장 정책 경계로 이동했다.

## GROWTH-POLICY-AUTO-20260913 — 미정산 자동 대원의 성장 정책 설정

- 저장 후 방출 활성화 실패는 앞 재사용 기록으로 충족하고, Control의 미검토 preset 설정 한 진입점을 조사했다. BridgeCharacter92~104→GrowthApplication385~412→CharacterData424~453. 새로운 유효 action·현재 dataVersion·catalog preset·빈 runLockId이면 CLAIMABLE 점유에도 저장 가능하다. PendingJobs 검사 없음은 코드 사실이며 실제 RPC 실행은 하지 않았다.
- 이 setter는 growthPolicy·dataVersion·lastActionId만 바꾸고 현재 stats·offers·frozen dispatch는 변경하지 않는다. ClaimAuto316~337은 dispatchStorageKey의 frozen combatants로 기존 탐험을 계산한다. SettlementRewardSupport347~378/525~539와 RewardPolicy394~446의 XP 처리는 현재 roster에 XP·레벨·PENDING offer를 적용하며 growthPolicy로 스탯을 뽑지 않는다.
- 스탯 성장은 별도 RequestResolveLevelUp124~134→GrowthApplication125~170/175~233→GrowthLogic258~292에서 해당 요청의 policyKind와 현재 character/장비 context를 사용한다. MaintenanceGrowthPolicy301~345의 현재 caller도 character.growthPolicy.kind를 넘긴다. 기확정 offer는 기존 duplicate 분기로 처리된다. 해당 호출 추적 외 UI 변경/최적화는 없다.
- **소급 전투/XP 변경 가설은 기각**한다. preset 설정만으로 이전 frozen 전투나 XP 계산이 바뀐다는 근거는 없다. **CLAIMABLE 설정 허용·적용 시점은 정책 보류**: GDD09 981~1009·1045~1057·1073~1074는 성장 방침과 정산 전 선택을 설명하지만 CLAIMABLE 허용/금지나 출정 시 방침 고정을 직접 정하지 않는다. GDD03 130의 lock 문구는 소대 저장 규칙이며 성장 setter 계약으로 확장하지 않았다.
- 기존 동작 유지, 새 가드·snapshot 필드·게임/GDD·테스트 변경 없음. 독립 문서 확인도 직접 규정 부재를 확인했다. 명시된 성장 설정 수명/점유 정책, 기존 snapshot·stats 소급 변경 반례 또는 관련 소비원 변경 시 재개한다. custom/booster/skill-choice 전체 진입점 검토로 확대하지 않는다.
- [검토 JSON](ReviewEvidence/2026-09-13/growth_policy_auto_review_20260913.json), `1a54d9`/`2026-09-12T23:43:51Z`, 관련18개 지문. 소스·계약 분석만 수행, 신규/실행 테스트0. Maker/native 저장·RPC·재접속·전체 자동 시뮬레이션 미실행. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job/영수증 결합과 저장 실패/완료 재전송 확인이다.

## AUTO-LEVELUP-REPLAY-20260913 — 실제 레벨업 후 자동 경험치 재처리

- 이전 성장 설정 단위 최종 확인 `127f66`/`2026-09-12T23:45:52Z`: Control84행·두 JSON유효·변경39개·staged없음·diffcheck0·기존 Status prefix 보존. `bc59c3`에서 이번 실제 레벨업/checkpoint 순서의 기존 종결·회귀는 없었으므로 새 경계만 추적했다.
- 새 출정은 기존 pending offer를 거절한다(CharacterDomain317~318, PendingSupport206). 하지만 첫 STANDARD auto 정산에서 XP로 PENDING offer를 만들고 스킬5칸이 차 있으면 BLOCKED_USER_CHOICE가 발생한다. AutoApplication300~302는 job을 CLAIMABLE로 되돌리고 mutated=true를 반환하며, FinalizeResponse414~428은 이 변경을 commit한다. 저장 성공 시 XP·현재레벨·offer·experience receipt와 CLAIMABLE job이 함께 남는 분기다.
- 일반 RequestResolveLevelUp은 유효한 최저 PENDING offer를 실제 처리할 수 있다. GrowthApplication125~170/175~233·GrowthLogic146~174/258~292는 현재 캐릭터 사본으로 stats/ability/offer.result를 저장한다. RESOLVED는 pending count감소, SKILL_CHOICE는 계속 대기하며, 기존 RESOLVED/SKILL_CHOICE 요청은 추가 스탯 전에 duplicate 반환한다. 레벨 숫자는 이미 XP 단계에서 올린 상태다.
- 재정산은 frozen combatants에서 전투를 다시 계산할 수 있지만 현재 Characters를 그 사본으로 교체하지 않는다. 같은 job.runId→settlementId→experience ID를 사용하고, SupportGrantExperience355~374가 저장된 receipt를 확인해 XP·offer 재생성 전에 반환한다. 현재 레벨·stats·XP·남은 offers가 유지된다. 선택지가 남으면 다시 정산 대기, 해소되면 후속 단계를 진행한다. 다음 claim의 rollback snapshot도 레벨업 후 현재 payload다.
- 독립 원장 확인: CharacterPersistencePolicy root operation FIFO64와 resolved offer FIFO8은 별개다. 일반 레벨업은 NormalizeResolvedOffers만 수행하고 root operation을 추가하지 않으므로 이 순서만으로 XP receipt가 밀려나지 않는다. active-auto XP pin은 없으며 많은 별도 신규 mutation을 섞은 순서는 별도 실제 입력 근거가 필요하다.
- **선정 순서의 덮어쓰기·경험치/offer 중복 가설 기각**, TDD18 1114~1121/1143~1165 계약과 일치, 문서 영향 없음. 게임·테스트 변경0/실행0. 기존 growth_settlement_review_regression62~66의 Policy 대역은 실제 receipt 검증 근거에서 제외했다. Maker/native 저장·RPC·재접속·전체 auto 미실행; 로컬 저장 성공을 실제 측정으로 표현하지 않는다.
- [검토 JSON](ReviewEvidence/2026-09-13/auto_levelup_replay_review_20260913.json), `ab4869`/`2026-09-12T23:50:06Z`, 관련17개 지문. 재개 조건은 실제 지원 mutation 순서의 XP receipt 소실, frozen 캐릭터 덮어쓰기 변경, native/저장 반례다. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job/영수증 결합·실패/완료 재전송이다.

## LEVELUP-COMMIT-RETRY-20260913 — 표준 레벨업 저장 실패·동일 offer 재전송

- 이전 AUTO-LEVELUP-REPLAY는 `046f92`/`2026-09-12T23:52:10Z`에서 Control85행·JSON유효·변경40개·staged없음·diffcheck0·Status prefix 보존을 확인해 종결했다. `b59ffa`의 관련 diff없음 및 기존 기록에서 이번 저장 실패 경계는 별도임을 확인했다.
- GrowthApplication175~233은 현재 Characters 분리 사본을 얻고, 필요한 lifecycle 정규화는 별도 PendingJobs UoW로 먼저 처리한다. 성장 UoW 포착 뒤 GrowthLogic이 stats/ability/offer.result·state/count를 바꾸며, NormalizeResolvedOffers의 과거 완료 offer 삭제까지 같은 Characters 사본에 포함해 ReplaceData한다(126~170). level/XP는 이전 auto checkpoint에서 이미 적용한 값이다.
- 저장 호출은 UoW70~104→DBManager451~456→Coordinator209~239/243~319다. 저장 전 codec/크기 실패는 native 호출 전에 false를 반환한다. false 반환 시 UoW47~55가 성장 전 전체 Characters payload를 복원하고 RestorePayload480~484가 캐시를 무효화하므로 stats·ability·level/XP·offer 상태/count·삭제했던 완료 offer도 함께 돌아온다.
- native 오류/불완전 ACK는 ATOMIC_COMMIT_UNCERTAIN, Coordinator pcall 내부 저장 예외는 SAVE_EXCEPTION으로 manager readiness를 내리고 false를 반환한다. 정상 unwind는 같은 rollback에 도달한다. **메모리 복원을 영속 복원으로 간주하지 않는다**: 이미 저장됐을 가능성이 있어 후속 mutation/자동저장을 막고 새 로드가 필요하다. 엔진 terminal 처리/예외 후 continuation은 실행하지 않았고 무조건 정상 반환한다고 보장하지 않는다.
- 성공 후 동일 offer는 GrowthLogic146~174에서 RESOLVED/SKILL_CHOICE를 추가 stat gain 전에 duplicate로 반환한다. Application은 duplicate에서 게시/Commit하지 않는다. 표준 API의 중복 기준은 Growth로 전달되는 characterId+offerId이며 clientActionId 자체는 전달되지 않는다. 완료 offer가 보존 한도 뒤 정리된 경우 NOT_FOUND로 거절하므로 추가 성장/재소비하지 않는다.
- **검토한 정상 false 반환·성공 replay의 부분복원/중복 가설 기각**, native 불확실 결과와 재로드는 미검증 한계다. 게임·GDD·테스트 변경0/실행0, 문서 영향 없음. 기존 shared-save Status293~308은 인접 과거 근거로만 재사용했다. 독립 검토에서 growth_settlement_review_regression25~114는 ResolveSkillChoice와 Character/UoW 대역이며 Commit 항상성공/Rollback횟수만 확인하므로 이번 실제 payload 복원·예외 증거에서 제외했다.
- [검토 JSON](ReviewEvidence/2026-09-13/levelup_commit_retry_review_20260913.json), `a0c875`/`2026-09-12T23:57:03Z`, 관련11개 지문. read-only rg 묶음1회는 HTTP504로 결과가 없었고 재실행/성공판정하지 않았다. 파일 저장은 정상 완료했다. 재개 조건은 실제 false반환 뒤 복원 누락, 완료 offer 추가상승, 관련 guard/저장 변경, native 재접속 반례다. 정체0. 다음 행동 하나는 SupportAcceleratePromotionJob의 job/영수증 결합·실패/완료 재전송이다.

### LEVELUP-COMMIT-RETRY-20260913 — NATIVE_RELOAD_CONTRACT 후속

- 직전 `f5607f`/`2026-09-12T23:59:16Z`는 Control86행·JSON유효·변경41개·staged없음·diffcheck0·Status prefix 보존. 저장 전 실패/메모리 복원은 종결 상태로 두고, 동일 문제의 영속 단위·차단해제·재로드만 추가 조사했다.
- PersistenceDomainData3행은 Characters→CharacterDataComponent/CHARACTERS_TEXT_KEYS_3이다. 레벨·stats·선택지 상태/result/count가 같은 PayloadJson에 포함되고, TextKeyCodec25~121은 하나의 wrapper 문자열만 만든다. Registry294~319가 이 문자열 하나를 values[Characters]로 수집해 Coordinator의 단일 TransactSetAndWait에 넣는다.
- **부분 저장 가설 기각의 새 원문 근거**: 로컬 공식 `Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p692.md`718~720은 Transact가 모두 성공하지 않으면 모두 실패 처리하고 “요청 이전의 데이터를 유지”한다고 규정한다. `Environment/NativeScripts/Misc/UserDataStorage.d.mlua`100~103과 로컬 API p716도 Dictionary<string,string>/모든 요청 성공 계약에 일치한다. 같은 호출의 일부 key 또는 JSON 내부 stats/offer만 새 값으로 저장되는 모델을 이 계약에 적용하지 않는다.
- 실제 차단/해제: DBManager557~566의 세 flag false와600~606의 published KickUser 요청, Bridge ValidateCaller232~255의 requireLoad 검사. RequestLoad는 flag를 켜거나 bootstrap을 호출하지 않는다. 새 컴포넌트 OnBeginPlay→LoadAndBootstrap179~250/254~350에서 저장을 읽고 codec/migration/Hydrate·검증·필요 저장·run-lock repair·login hooks 후에만 RequestReady=true가 된다.
- 새로 읽은 완료 Characters 값의 RESOLVED/SKILL_CHOICE offer는 기존 pre-stat duplicate, 정리된 완료 offer는 NOT_FOUND로 추가 상승을 막는다. 미저장 이전 값이면 원래 stats와 PENDING이 한 값으로 남아 이후 정상 요청에서 한 번 적용된다. CharacterData.Hydrate10~13/480~497가 저장값과 캐시를 교체하며, current schema migration이 GrowthLogic을 다시 실행하지 않는다. 이 두 분기는 온전한 해당 값이 로드됐다는 조건의 코드 판정이다.
- **native 종단간 순서는 보류**: p692471~486은 TimedOut이 오래 걸린 요청의 오류라는 설명까지만 제공한다. commit취소·완료·반환 뒤 지연 commit과 재접속 read의 선후 관계는 확인한 원문에 없다. 따라서 timeout=무조건미저장 또는 지연commit이 실제MSW에서관측됨으로 쓰지 않는다. 앱의 보수적인 불확정 처리와 공식 보장을 구분한다.
- 재개 조건은 공식 timeout완료/read순서 규정 또는 허용된 native 장애·ACK유실·지연완료/재접속 실행 증거다. 전체 Characters와 동일offer 처리가 요구 조건을 만족하는지 그때 확인한다. 같은 코드 재독으로 이를 해소하지 않는다. 코드/GDD/시험 변경·실행0, Maker/native/KickUser/재접속 미실행, 문서 영향 없음.
- `3d61f6`/`2026-09-13T00:04:45Z`: 기존 JSON followup NATIVE_RELOAD_CONTRACT에 새 관련14개 지문·기존11개 소스 지문 일치와 공식 원문 SHA 인수. 독립 확인 `1f731d` 포함. 정체0. 다음 행동 하나는 승급 가속의 job/영수증 결합·실패/완료 재전송이다.

## 2026-09-13 KST — AUTO-SETTLEMENT-FINAL-RETRY-20260913 최종 저장 후 재전송

- 새 근거 `708620`/`2026-09-13T00:14:16Z`: [검토 JSON](ReviewEvidence/2026-09-13/auto_settlement_final_retry_review_20260913.json)에 실제 소스·저장 카탈로그·문서18개 SHA를 저장했다. 앞선 레벨업 native 후속 최종 확인은 `8cc01b`이며, 그 보류를 다시 조사하지 않았다.
- **REJECTED / 선택한 코드·계약 조건**: 최종 자동 정산은 PendingJobs 완료 마커와 보상·XP·fact의 변경된 참여 key를 함께 원자 저장한다. replay archive는 앞선 별도 저장이다. commit 이후 Drain/응답 처리의 실패는 주 정산 UoW를 되돌리지 않으며, 같은 current job 재요청은 SETTLEMENT/COMPLETE 분기에서 주 보상·XP 적용을 건너뛴다.
- 재로드 및 Refresh/Normalize/retention은 current COMPLETE를 보존한다. legacy BLOCKED/DISPATCHED 수리만 CLAIMABLE로 전이한다. 목적 슬롯 충돌 없는 일반 입력에 대한 판정이며, migration179~184의 legacy jobs.AUTO/current AUTO:<squad> 혼합 충돌은 실제 저장본·생성 경로가 확인될 때 재개한다. 이 입력이 현행 경로에서 생긴다고 단정하지 않는다.
- 중복 진입의 meta 정규화·archive 조회·리그 후속까지 모두 무변경이라고 확대하지 않았다. 선택한 주 보상 재지급/완료 마커 소실 가설만 기각했다. native timeout 완료와 재접속 읽기 순서는 기존 보류 유지.
- 게임·테스트·GDD 수정/테스트 실행0. 문서 영향 없음. Maker refresh/typecheck/build/play/logs 및 native 저장·응답 유실·예외·재접속 미실행. 독립 에이전트의 완료 상태 보존 경로 확인을 인수했고 변경·남은 행동은 없다.
- 다음: 후속 지시 우선, 없으면 SupportAcceleratePromotionJob의 job/영수증·비용·실패 재시도 경계. 같은 완료 조건의 반복 분석/재시험은 하지 않는다.


### AUTO-SETTLEMENT-FINAL-RETRY-20260913 — MIXED_LEGACY_JOB_INPUT 후속

- 실제 코드/역사 근거와 corrected probe `54964f`(worker session `2026-09-13-5a4b62b2` T1U), 2026-09-13T00:45:33Z, root검토 `b66243`를 기존 [auto 검토 JSON](ReviewEvidence/2026-09-13/auto_settlement_final_retry_review_20260913.json)의 followup에 보존했다. [5입력 probe](ReviewEvidence/2026-09-13/auto_mixed_job_migration_probe_20260913.json) SHA `643eab156580efdb4c2536c99c29c6a48a502ebacf7eeecbb9c6c7ec34c093cb`.
- canonical 목적지 충돌은 ID·완료상태 비교 없이 legacy우선. 같은ID current COMPLETE의 job내 XP receipt 소실, 반대방향 legacy COMPLETE 유지, 서로 다른unfinished ID는 currentjob 소실/legacy CLAIMABLE. root Pending receipt는 유지한다.
- jobs.AUTO의 prototype snapshot+canonical 입력은 SQUAD_ID_MIGRATION_CONFLICT/changed=false로 원본 보존/정규화 미실행. legacyonly 대조 정상. 다섯 입력 예외0; Resources/Characters는 실제 Hydrate 후 PayloadJson 전후 관측. facility포트 대체·synthetic XP표식은 명시하고 지급/bootstrap/native 실행으로 확대하지 않았다.
- 2038ca2f는 per-squad writer·legacy삭제 migration·로그인호출/저장을 함께 도입했다. 현재 writer/wholepayload bootstrap에서도 정상forward 혼합생성 경로를 찾지 못했다. 해독 가능한 신형payload를 구버전이 읽는 역행은 조건부 가능하나 실제 배포/피해본 미확인.
- **DEFERRED / 도달성·복구정책**: 실제 mixed저장본+버전/codec/배포경로와 job/보상/archive 보존정책이 재개 조건. 임의winner/병합/환불/archive복원 무수정. 옛 inlinejob은 dispatch archive가 없어 claim실패 가능하나 CLAIMABLE 취소 가능. nestedreceipt소실만으로 중복XP/영구취소불가를 입증하지 않았다.
- 혼합 단위 게임/GDD 수정 없음, 정상완료 재시도/기존 native순서 보류 유지. 초기probe의 다른4번입력/상수flag/실행설명은 실제입력·관측·원문실행으로 정정한 후 인수했다.

## 2026-09-13 KST — PROMOTION-ACCELERATOR-DEADLINE-20260913

- **확정 조건**: 실제 StartJob은 RUNNING+절대완료시각을 저장한다. READY반영은 GetLifecycle/RefreshJob의 별도경로인데 가속RPC·직렬화큐·Application은 선행 refresh하지 않는다. 완료시각과 같거나 지난 fresh요청도 이전 Support는 1장을 차감한 뒤 completeAt을 현재로 바꿨다.
- root 실제 Application/Pending/시설정규화·catalog/Resources/UoW probe `753ef3`에서 deadline offset -1/0은 ticket3→2·uses1·두key저장1회였다. 미래 대조 정상단축. [보고서](ReviewEvidence/2026-09-13/promotion_accelerator_deadline_review_20260913.json)에 입력·출력·inline script·소스해시 보존.
- 최소 수정은 PendingJobSupportLogic 차감 전 UTC/완료시각 검사. reacheddeadline은 기존 JOB_NOT_ACCELERATABLE로 거절, 적용된 요청의 job-ID결합/duplicate는 먼저 처리, 정상단축도 같은 admission시각 사용. 기존 치료7행·다른 미커밋 보존.
- [동일 회귀](../../tools/msw/tests/lifecycle/promotion_accelerator_deadline_regression.py) 수정전 `e234e6` 5methods/11scenarios 중 해당2조건만 실패8.758초 → 수정후 `69accd`/session40170 전체통과8.307초. 미래3경계+각성공재전송, 다른jobID, 저장false 뒤 두payload복원/1회소비, terminal3종/잔액부족 포함. 초기 하네스 Count누락은 fixture수정 후 결함증거에서 제외.
- GDD12 622행에 완료시각 이후 미소비와 영수증 보존 중 동일요청 미소비 명시. GDD본문/관련부록/Architecture/StateMachine/DATA_EDIT_HERE/ASSET_EDIT_HERE 확인, 다른충돌 없음. JSON/entity/clock/catalog/storage/snapshot은 로컬포트. Maker/native/실제RPC시간흐름 미실행.
- **DONE / 엔진 대기**, 정체0. 새코드/계약/반례 없이 같은 회귀 반복하지 않는다. 다음은 scout_instant_ticket 실제 소비경로와 늦은READY/비용경계, 후속지시 우선.

- 최종 무결성 `a90354`: 현재 보고서 source41개/probe12개 SHA 일치, 관련없는 시작dirty37개 보존, Support·GDD12 이번수정의 계산상 역적용으로 시작해시 일치, 기존 auto보고서 본문 bytes 보존, staged없음·diffcheck0·45개 미커밋 확인. 게임 회귀는 통과 이후 재실행하지 않았다.

## 2026-09-13 KST — SCOUT-INSTANT-DEADLINE-20260913

- **발생 조건**: StartJob이 저장한 RUNNING 스카우트의 완료시각이 지났지만 GetLifecycle이 아직 READY를 게시하지 않은 상태. 즉시완료 RPC·인증·요청 큐는 선행 refresh하지 않고 HandleInstantScout는 상태만 보고 티켓을 차감했다. 기존 ClaimJob은 그 뒤 RefreshJob에서 같은 만료 작업을 정상 수령한다. root와 worker-1이 도달 경로·시간만 단축 계약을 확인했다.
- [실제 본문 회귀](../../tools/msw/tests/lifecycle/scout_instant_deadline_regression.py) 수정전 `89682f`/13184 → `fb9e62`: 4methods/11scenarios 중 deadline -1/0×ticket0/3의4조건 실패7.931초. 잔액이 있으면 불필요한 차감, 없으면 RESOURCE_LOW_scout_instant_ticket로 수령 거절. 처음 실행의 대조군 오류코드 기대값 오기는 정정하고 전후 같은 테스트로 다시 확인했다.
- 최소 수정은 CharacterMetaApplicationLogic.HandleInstantScout의 차감 전 now<completeAt 검사와 동일시각 사용. 만료 작업은 티켓을 쓰지 않고 기존 수령 흐름으로 진행. CLAIMED·READY·용량검사·영수증·UoW 구조는 유지했다.
- 수정후 `a8a7dc`/13001 전체11사례 통과7.613초. 만료4조건은 Resources bytes 그대로 정상 수령/원래 deadline 유지. 미래1ms/1h·READY, 동일작업 성공재전송, 저장false 후6payload복원/재시도, 무기실패·로스터가득참·잔액부족 포함. 통과 이후 재실행 없음.
- App/Pending/Facility claim·refresh/Resources/Characters·Inventory payload/Outbox/UoW는 실제 본문. scout 캐릭터 생성·무기 생성 및 native/entity/JSON/clock/catalog/response/storage 포트는 대역으로 명시. Maker/native/실제RPC큐/확률·아이템 생성 검증은 미실행.
- GDD09 874행만 미소비/기존 수령을 명시. GDD본문·관련부록·Architecture_Guide·StateMachine_Matrix·DATA_EDIT_HERE·ASSET_EDIT_HERE의 관련 서술을 확인했고 다른 충돌 없음. 기존 GDD09 fragment 정정 및 기존 게임 변경 보존.
- [보고서](ReviewEvidence/2026-09-13/scout_instant_deadline_review_20260913.json)에 source50 SHA·실행·대역·시작45dirty 기준 저장. **DONE / 엔진 대기**, 정체0. 승급 PASS·혼합 DEFERRED·정상 current auto 재시도 종결은 유지. 다음은 다른 SCOUT job의 동일 operationId 재사용과 비용/receipt 결합 경계(미판정).
- 최종 보존 `ba8303`(2026-09-13T01:14:02Z): source50 SHA 일치, 비대상 시작파일42개·Status 기존 접두 보존, App/GDD09 이번변경만 계산상 역적용해 시작해시 일치. Control93행·미커밋48개·staged없음·diffcheck0·branch/HEAD 유지. 통과한 회귀 재실행 없음.

## 2026-09-13 KST — SCOUT-INSTANT-JOB-BINDING-20260913

- **확정 조건**: 미래 RUNNING 스카우트 A를 즉시완료한 뒤 같은 operationId로 B를 요청. wallet once는 기존 차감 영수증 때문에 OK/mutatedfalse인데 App이 B의 대기를 종료하고 수령까지 저장했다. 전역 요청ID 검사는 형식만, claim 영수증은 각 job 소유다.
- 실제 lv4 카탈로그2슬롯·5시간 입력의 [회귀](../../tools/msw/tests/lifecycle/scout_instant_job_binding_regression.py) 수정전 `73cd33`/57115에서 4methods/5scenarios 중 tickets1/3의2재사용조건 실패7.587초. 최초 lv1 두job probe의 slot0 상태는 도달성 근거에서 제외, 올바른 슬롯 입력으로 재현했다.
- 최소 수정은 HandleInstantScout의 성공 cost 결과가 mutatedtrue가 아니면 OPERATION_ID_REUSED로 기존rollback 분기에 전달하는3행. 새ledger/schema/migration 없이 기존receipt를 활용. 같은CLAIMED job은 선행반환, 만료/READY 무료수령은 비용블록을 건너뛴다.
- 수정후 `474d8d`/79322 동일5사례 전체통과7.496초. 다른job 거절 때6payload/대기시각/생성수/저장횟수 유지 및 원래job retry; 별도action 각각차감; B무기실패 복원 후재시도; B자연완료무료수령 확인. 기존 시간회귀는 setup/teardown만 사용했고 testmethods 재실행 없음.
- worker-1은 계약 및 제안한 최소가드의 정상경로 호환성을 독립읽기로 확인했다. 같은job 성공은CLAIMED, 정상실패는UoW복원하므로 지원되는 retry를 막는 반례 없음. 정상반환 밖 application예외·native불확실복구·receipt정리 뒤globalID영구성은 검증/보장하지 않는다.
- GDD09 875행에 retainedreceipt의 다른 대기작업 거절, 같은완료재전송/자연완료 보존 명시. 직전 GDD/Architecture/StateMachine/DATA/ASSET의 좁은 문서검토와 unchangedhash를 재사용, 다른충돌없음. 확률·무기생성/네이티브 포트는 대역, Maker/native/실제RPC 미실행.
- [보고서](ReviewEvidence/2026-09-13/scout_instant_job_binding_review_20260913.json)에 source52 SHA·전후실행·지원입력·보존기준 기록. **DONE / 엔진 대기**, 정체0. 기존 시간11PASS·승급PASS·혼합DEFERRED·auto종결 유지. 다음은 시설취소환불의 job/receipt/실패재시도 경계(미검토).
- 최종 보존 `888e06`(2026-09-13T01:30:48Z): source52 SHA 일치, 비대상45파일·Status 기존 접두 보존, 새가드3행/GDD09 한 항목만 계산상 역적용해 직전해시 일치. Control95행·미커밋50개·staged없음·diffcheck0·branch/HEAD 유지. 기존 PASS 재실행 없음.

## 2026-09-13 KST — LIFECYCLE-CANCEL-REFUND-BINDING-20260913

- **확정 조건**: 같은clientActionId로서로다른job취소 시 per-job Cancel은성공하지만 action기반refund store key가겹쳐 두번째환불을no-op로만듦. Support는refunded.ok이면CANCELLED를저장한다. worker도wallet전체/gold·stack일부지급누락의소스경로를독립확인.
- 정상lv4 2슬롯SCOUT·환불1ticket의 [동일회귀](../../tools/msw/tests/lifecycle/lifecycle_cancel_refund_regression.py) 최종5methods/5scenarios: 수정전 `2f5d3b`/13901 → `651700` 재사용/구형receipt경계2실패8.489초, 수정후 `29eb9d`/75836 전체통과8.503초. 처음4사례 뒤 옛clientID=새jobID 호환성대조1사례를추가하고게임수정전5사례재현했다.
- 수정은 SupportCancelLifecycleJob Grant의key1행을 lifecycle-job-refund:<server jobId>로변경. 새접두사는옛클라이언트입력namespace와분리. 같은CANCELLED작업은Grant전에반환하므로이전취소를재지급하지않는다. 취소별환불률/금액·승인정책·스키마변경없음.
- 통과범위: 서로다른2job환불, 같은job의같은/다른request미재지급, savefalse3payload복원/같은ID retry, 구형완료job+옛receipt/다른job환불, 옛clientID JOB_1000과새JOB_1000 충돌방지. 실제 FacilityApp/Pending/CancelJob/Ledger/Resources/UoW, native/entity/JSON/CSV/storage/snapshot대역. gold/stack실지급·Maker/native 미실행.
- GDD02 job별환불/terminal/원자저장항목과 Architecture관련문단을현재계약으로수정. 기존치료GDD02·Architecture다른수정보존. GDD09/12·본문·기술부록·StateMachine·DATA/ASSET 좁은확인/unchangedhash재사용, 다른영향없음.
- [보고서](ReviewEvidence/2026-09-13/lifecycle_cancel_refund_review_20260913.json) source39 SHA·전후실행·baseline보존. **DONE / 엔진대기**, 정체0. 과거이미환불누락된CANCELLED저장본복구는실제피해자료/중복없는보상정책필요로DEFERRED; receipt정리로미지급을추정해자동지급하지않음.
- 기존치료·승급·2scout회귀재실행없음, 혼합복구보류/정상auto종결/native순서보류유지. 다음은시설시작요청의다른kind/character와같은action 비용/outerreceipt순서(미검토).
- 최종 보존 `cf7f90`(2026-09-13T01:42:24Z): source39 SHA 일치, 비대상45파일·Status 기존 접두 보존. Support 환불key1행과 문서 두 곳의 이번 변경만 계산상 역적용해 직전해시 일치. 전후 test 동일, Control96행·dirty52개·staged없음·diffcheck0·branch/HEAD 유지, 통과 회귀 재실행 없음.

## 2026-09-13 KST — LIFECYCLE-START-RETAINED-RETRY-20260913

- **기각 / 소스·계약**: 정규화 후 보존된 lifecycle.appliedOps[clientActionId]가 true인 시설 시작 요청은 kind/character를 바꿔도 새 job이나 추가 비용을 만들지 않는다. 유효 규칙은 StartJob의155-156 duplicate → Support318-319 반환이며, job 생성과 비용 처리는 그 뒤다.
- 선행 CharacterMap은 detached copy를 읽고, 규칙 조회는 카탈로그/전달 lifecycle만 다룬다. invalid kind/없는 PROMOTE 대원은 JOB_KIND_INVALID로 먼저 거절될 수 있지만 비용은 없다. EnsureLifecycle의 구형 schema 정규화 저장은 가능하므로 전체 entry 무변경/동일응답 보장으로 확대하지 않는다.
- worker-1도 같은 경로와 선행 side effect를 읽기 전용 확인했다. [보고서](ReviewEvidence/2026-09-13/lifecycle_start_retained_retry_review_20260913.json), `a4dbbd` source15 SHA. 게임·테스트·GDD 수정 및 새 테스트 실행 없음, 문서 영향 없음. 기존 치료 회귀를 새 changed-kind 실행 결과로 주장하지 않는다.
- **종결**, 정체0. 다음은 실제 mutation으로 lifecycle 시작 영수증이 정리되고 Resources 비용 영수증은 남는 지원 경로의 도달성/최소 입력. 한도 크기만으로 버그 단정하지 않는다. Maker/native 및 기존 보류·종결 경계 유지.
- 최종 무결성 `7d8e99`(2026-09-13T01:47:51Z): 현재 source15·직전 취소 source39 동일, 이전 Status 접두 보존, Control94행, dirty53/staged없음/diff-check0/branch·HEAD 동일. 재개 `fc4596`에서도 상태53경로와 diff-check0 확인; 테스트 재실행 없음.

재전달된 `SCOUT-INSTANT-DEADLINE-20260913` 지시의 완료 여부만 대조했다. `4b8e11`/`085566`에서 test·harness 동일, 후속 App 요청결합3행을 메모리에서 제거하면 당시 수정 후 SHA가 정확히 재현되고 Support 차이는 취소 환불키1행뿐임을 확인했다. 현재 만료 RUNNING은 차감 블록을 건너뛰며 기존 claim으로 진입한다. 원 보고서의 동일11입력 실행(전 `89682f`4실패/7통과, 후 `a8a7dc`11PASS7.613s)과 대원수령/티켓보존·정상대기·재전송·실패복원 증거를 재사용하며 보고서를 다시 쓰거나 테스트를 반복하지 않았다. GDD09 완료시각 규정과 후속 요청결합 규정 유지, 새 게임·문서 변경 없음. 이는 완료상태 동기화이며 새 코드 검토 진척으로 세지 않는다. 다음 미검토 행동은 Control의 실제 분리 원장 영수증 정리 순서로 유지한다.

## 2026-09-13 KST — LIFECYCLE-START-RETAINED-RETRY-20260913 / EVICTED_START_RECEIPT

- **새 실제 도달성·비용 누락 확인**: 스카우트 시작(뽑기권3→2) 후 실제 교관 배정/해제64회와 같은 시작ID 요청은 JOB_2를 저장하면서 뽑기권2개를 유지했다. 64회 직후 보존된 외부 시작 receipt는 재시도 정규화에서 지워진다. 65회 뒤에는 저장된 lifecycle에서도 사라져 같은 결과가 발생한다.
- 생산자는 UI의 새 GUID 배정/해제→Bridge→App(PendingJobs/Characters UoW)다. 실제 반복 중 Resources bytes 불변을 확인했다. receipt를 직접 삭제하거나 크기만으로 도달성을 추정하지 않았다. ResourceLedger Spend는 잔액을 먼저 검사한 뒤 예전 lifecycle-cost:<action>:wallet receipt의 무차감 성공을 받고, Support가 신규 job을 게시한다.
- 당시 실행 `python -B tools/msw/tests/lifecycle_start_receipt_eviction_probe_20260913.py` (현재 [조사 도구](../../tools/msw/probes/lifecycle_start_receipt_eviction_probe_20260913.py)): `832cb6`/session13955→`cf3e5e`, 5입력, exit0/Lua오류없음. 다른 대조는 반복0회 기존job/no-save, 65회+새ID 신규job/티켓2→1, 65회+잔액0은 RESOURCE_LOW_scout_ticket/신규job없음. 이것은 결함 관측 실행이며 수정 후 PASS가 아니다.
- probe JSON SHA `0f66ab22dbd38f57c722596c263e11e9a76cf7b81c3acd7bb9953b09ce644f98`; 본문·하네스·입력74 SHA와 5개 actual output 보존. `bc2be9`2026-09-13T02:03:08Z 모두 동일. 실제 App/Pending/Facility/Character정규화/Resources/Ledger/UoW, JSON/entity/CSV/clock/snapshot/native저장 대역. 기존 교관·대원을 전제하며 교관 생성·실제RPC·스카우트 결과 지급은 미실행.
- worker-1은 동일 생산자와 65번째 게시 정리를 독립 소스 확인했다. 파일/테스트 변경 없음, sleeping. 선택적 마지막 git-status 요청은 tool-blocked였고 재시도하지 않아 그 검사 성공으로 기록하지 않는다.
- 기존 보고서에 후속 `EVICTED_START_RECEIPT`를 추가(`184822`), 원래 정규화 후 보존된 영수증 경계의 기각 결론은 유지한다. 게임/GDD 변경 없음; GDD09 신규 스카우트당 뽑기권1개 규정과 현재 결과 충돌. 다음 하나는 서버 jobId 비용결합의 기존저장 호환성·보존중duplicate·저장실패 복원 검토 및 최소 수정/동일입력 검증. 수정 미적용, 정체0.

### 같은 후속의 비용결합 수정·검증 완료

- **최소 수정**: PendingJobSupportLogic 비용 action1행을 `lifecycle-job-cost:<result.job.jobId>`로 변경하고 관련 설명주석을 정정했다. 보존된 lifecycle 시작receipt는 여전히 새job/비용 전에 반환한다. 정리 후 실제 새job을 만드는 기존 경로는 유지하되 각 job의 frozen cost가 고유한 영수증으로 차감된다. 이전 `lifecycle-cost:<action>:<store>`와 새 namespace가 겹치지 않는다.
- 독립 worker 소스 확인: 정상 nextSequence 단조증가, 비용실패/저장실패에서 job·sequence·참여receipt 동시복원, 비용0 RETIRE와 다중store 분류 유지. 실제 새 runtime 검증은 SCOUT에 한정하며 다른 종류를 실행PASS로 확대하지 않는다.
- 같은 `lifecycle_start_cost_binding_regression.py` SHA `d7535b2ada4a6df23df9fee420c75020b552f6ff1ede180668dc1ac07a0230ea`, harness `e599ff4f2b5bf18bc0b6c4a5c429e057c49fc27809ee816c75526e83405b516f`. 전 `2b3855`/4863→`e437b0`: 5methods/7scenarios중 의도4실패(64/65 무차감·실패후retry·legacyreceipt),3통과. 후 `d8f911`/19476, `d5002e`자동완료출력: **7/7PASS**, runner0.238s(하네스초기화 제외). 같은파일로 전후 실행했고 예상 savefalse 로그 외 Lua오류 없음.
- 회귀는 신규job1차감, 보존시duplicate무변경/no-save, 새ID정상차감, 잔액0 tentativejob복원, 저장false때4payload·영수증과 durable대역 복원/재시도1차감, 옛receipt보존을 확인했다. 자연64/65호출 입력은 영수증을 조작하지 않으며 별도legacy 호환fixture만 옛저장형식을 명시한다.
- GDD02 PendingJobs 및 Architecture ledger 설명 각1항목 갱신. `d5002e`의 GDD본문/09/12/17/18·StateMachine·DATA/ASSET 검색에서 추가 현재서술 충돌 없음. 게임기획·비용수치·UI·API/schema 변경 없음. 기존 치료/스카우트/승급/취소 변경·회귀는 보존, 불필요한 재실행 없음.
- 기존 보고서 implementation에 현재86 SHA(`3bccf4`02:11:37Z)·전후 결과·대역·한계 추가, `5aa51b` 저장. 원 probe는 pre 증거로 유지. 처음 worker가 선택적status 차단을 보고했으나 후속에서는 원문 근거를 확인하지 못해 그 주장을 검증에서 제외한다; root의 실제 Git 검사와 구분한다.
- **DONE / 로컬 검증 / 엔진 대기**. 과거 무차감job의 소급정산은 하지 않았으며 실제영향 저장본·복구정책이 있어야 별도재개한다. 다음 하나는 미검토 `SupportUpgradeLifecycleFacility` 비용처리/완료중복 순서. Maker/native/RPC 미실행, 정체0.
- 최종 `989648`02:15:35Z: source86·동일test·비대상49파일·원retained보고서·pre probe·Status접두 보존, dirty57/staged없음/diff-check0/branch·HEAD 동일, Control96행. 소스2개는 의도한 비용키/주석 변경만 역으로 제거하면 이전SHA 일치. 문서 추가전용 hunk를 빈줄로 역변환한 검증기 오류는 `16cd88`에서 수정해 두 문서의 이전SHA 일치를 확인했으며 실제 문서는 재수정하지 않았다.

## 2026-09-13 KST — FACILITY-UPGRADE-RETRY-20260913

- **확정 재현**: 실제 scout1→2(U), SCOUT Start/Cancel32쌍으로 Resources의 U비용receipt가 정리되고 lifecycle U는남는 입력에서 같은U의scout/clinic 재요청이 비용을다시차감하고level을유지했다. 반대입력인 실제교관배정/해제65회 뒤에는 lifecycle U만정리되고비용receipt는남아 다음레벨이무차감상승했다. 원장에직접넘침/삭제를주입하지 않았다. 시작/취소는서버RPC지원이며현재SCOUT UI의취소버튼을가정하지 않는다.
- **최소 수정**: 기존시설·최대레벨검사를유지한뒤 보존된lifecycle U를비용전에반환, 새비용은 `facility-upgrade-cost:<facility>:<current+1>`로구분. 기존원자저장/비용계산/레벨증가본체/API/schema 유지.
- 같은 회귀 SHA `69d3cddb023f34003fdb47da024ffdce6877245b93e0f59d11a9854414f029bd`, 하네스 `e599ff4f2b5bf18bc0b6c4a5c429e057c49fc27809ee816c75526e83405b516f`. 전 `1ee0d6`/session42456→`f221c9`:7methods/8scenarios중의도3실패/5통과. 후 `33130d`/55953→`6cac63`자동완료: **8/8PASS**, runner0.215s(초기화제외). 정상시설별비용·신규단계·잔액부족·잘못된시설·savefalse복원/retry1차감·최대레벨FACILITY_MAX유지 확인.
- 최초 `ce2ce1`/33323→`ad3100`은 CharacterLifecycle 카탈로그대역의 미사용readiness필드누락으로비용검증전에실패해 결함근거에서제외했다. 실제CSV probabilityScale과미사용branch대역을완성했다. 초기최대레벨OK기대는기존FACILITY_MAX보존으로좁혔고, 그 뒤 최종동일회귀 전후쌍만판정에썼다.
- 실제App/Pending/Facility/Character정규화/ResourceLedger/Resources/UoW 실행, JSON/entity/clock/snapshot/CSV/native저장대역 명시. worker-1 독립소스검토는양방향경로와목표레벨키호환성을확인하고기존max검사유지를권고했으며반영했다. 파일·시험변경없이sleeping.
- GDD02 및 Architecture 관련규정각1추가, `6cac63` GDD본문/09/12/17/18/StateMachine/DATA/ASSET 검색추가충돌없음. 테스트·소스·입력89SHA `c3f23b`02:24:49Z를 `facility_upgrade_retry_review_20260913.json`에기록. 기존미커밋/이전회귀보존, UI·비용수치·기획변경없음.
- **DONE / 로컬 검증 / 엔진 대기**. 과거피해복구는실제저장본과정책필요, 소급차감·환불하지않음. 다음하나는은퇴시작의자동미정산대원점유검사. Maker/native/실제RPC 미실행, 정상auto종결/혼합보류유지, 정체0.
- 최종 `6fbaf8`02:29:17Z: 현재source89/동일test/비대상53파일/Status접두 보존, 코드·문서2개 역검증 모두이전SHA일치, Control98행, dirty59/staged없음/diff-check0/branch·HEAD 동일. 새 검사 실패나 추가 회귀 실행 없음.

## 2026-09-13 KST — RETIREMENT-AUTO-OCCUPANCY-20260913 자동 탐험 대원 은퇴 시작

- 조건: 최대레벨·미해결성장없음·runLock빈 대원이 AUTO CLAIMABLE snapshot에 있을 때, 은퇴의 공통 시작 경로가 HEAL 전용 점유검사를 우회했다. GDD02:158 충돌 mutation 금지와 불일치. Claim/PrepareRetirementSnapshot에도 늦은 자동점유검사 없음은 source로 확인했다.
- 최소 수정: PendingJobSupportLogic299-304의 기존 guard에 RETIRE 추가 및 comment1행 수정. 보존 중 lifecycle.appliedOps 재전송 우회, 기존 치료 조건·비용·UoW는 유지했다.
- 같은 회귀5methods/10scenarios: 전 `0bcb7d`/24513→`1bd56a`에서 CURRENCY/FACILITY/RECORD/generic RETIRE의 4의도실패(`auto member retirement accepted: OK`), 나머지6통과. 후 `754836`/84154→`c13613` 자동출력은10/10PASS, runner0.007s(모듈준비제외). test SHA `2ab93518174cca0a031cfc2fc4bec2d46ccb352653cd33d36e4da8b8d36b35fc`.
- 점유 거절 payload4개불변/저장0회, 정상·다른대원·완료auto의 은퇴시작/보존중재전송, savefalse전체복원후1job, 기존수동잠금/최대레벨거절을 확인. 실제 App/Pending/Facility/Character/Resources/Ledger/UoW 및 실제CSV 최대레벨10을 사용했다.
- native JSON/entity/clock/catalogdelivery/snapshot/save는 로컬대역. 최소auto필드는 점유입력이며 전체bootstrap/simulation을 재현하지 않는다. 실제은퇴claim·대원삭제·보상·INSTRUCTOR생성/Maker/native는 미실행.
- worker-1 source독립확인: 유효INSTRUCTOR 및 선행검증통과한 retained시작은 새guard와양립. 기존 FindCharacter/reward/candidate가 duplicate보다 먼저이므로 claim뒤원래시작요청의 CHARACTER_NOT_FOUND 등은 그대로이며 전체entry무조건duplicate를 보장하지 않는다.
- GDD02:159만 치료·은퇴 점유/retained우회로갱신. GDD본문/09/12/17/18/Architecture/StateMachine/DATA/ASSET 관련검색 추가충돌없음. UI/API/schema/밸런스 변경없음.
- [검증 보고서](ReviewEvidence/2026-09-13/retirement_auto_occupancy_review_20260913.json): 소스90SHA `cfdffe`02:43:19Z, 보존기준 `180f6d`02:41:27Z. 과거auto+retire공존복구는 실제저장자료·정책확보까지DEFERRED. 다음 별도 미검토 경계는 은퇴claim cleanup/reward receipt/실패복원.
- 최종 `5dd285`02:46:11Z: 소스90/동일test/비대상56파일/Status접두 보존, Support와GDD02의 이번수정만역제거해 이전SHA일치. Control98행, dirty61/staged없음/diffcheck0/HEAD·branch동일. 보고서 SHA `164a2e2fc7615bb0f6fd065271c51dd1a2892fceadcf4dc6b75088ac396d765f`. 추가회귀 재실행없음.

## 2026-09-13 KST — RETIREMENT-CLAIM-RETRY-20260913 완료 은퇴 보상 재지급

- 실제 CURRENCY 은퇴시작/최초수령 후 SCOUT 시작·취소32쌍으로 일반 재화receipt64개를 추가하자 은퇴reward영수증은정리되고 CLAIMED job은보존됐다. 같은job의 같은/새action 재수령이 wallet을다시늘렸다. 직접receipt삭제없는 실제현재경로이며,32는깨끗한fixture기준/서버RPC지원이고 SCOUT UI 취소버튼은없다.
- 최소 수정: SupportClaimLifecycleJob에서 기존duplicate판정을 내부cleanup helper의 boolean grantWalletReward로전달. 완료중복은 wallet만생략하고 기존소대/장비unlink는유지했다. 최초CLAIMED와돈은6domain UoW로저장되며 정상savefalse·Stagefalse는원래READY로복원되어 첫수령재시도가가능하다. 기존comment의 중복지급을통한저장실패복구 설명도현재계약에맞췄다.
- 동일5methods/6scenarios: 전 `6b7ceb`/3201→`ad20e8`의 의도3실패/3통과가 후 `c1e557`/35572→`1e8d7e`자동완료에서6PASS. runner0.332s(준비제외), test SHA `41b080f065acb86a5aa9e92497ee75dab7b348a1e7f9a118b945b3305e197ff8`. 초기022871/95400a의 실제메서드선택누락은 결함증거에서제외했다.
- 즉시중복, 실제영수증정리후중복2종, 최초저장false/사실적재false의6payload복원후1지급, 명시적으로재도입한옛일반소대/장비링크정리유지를검증했다. 옛링크fixture는복구호환대조이며 정상발생경로의증거가아니다.
- 실제 App/Pending/Facility reward/Resources ledger/일반Squad·Inventory/UoW 수행. native JSON/entity/clock/catalogdelivery/storage 및 career NormalizeMeta/Reconcile, 빈specialformation, fact Stage/Drain은명시대역. 전체경력·특수편성·업적통합/Maker/native/RPC실행은미검증. worker-1은 job보존/원자실패복원/수정호환을source로독립확인했고시험·파일변경없음.
- GDD02·Architecture의수령원자성/중복재화억제설명추가. GDD본문/09/17/18/StateMachine/DATA/ASSET 관련검색추가충돌없음. 공개RPC/저장schema/밸런스/UI변경없음.
- [검증 보고서](ReviewEvidence/2026-09-13/retirement_claim_retry_review_20260913.json): 소스94SHA `39fab0`02:56:21Z,보존기준 `417a85`02:54:11Z. 과거중복지급또는비정상CLAIMED미지급복구는실제자료·정책필요DEFERRED; bounded영수증부재만으로미지급추론/재지급하지않음. 다음미검토는 승급시작 자동점유/성장상태 경계.

## 2026-09-13 KST — 네트워크 중단 후 호스트 재개·종결 확인

- 사용자 사진은 스카우트 즉시완료 조사 시작 시점이었다. 실제 저장 기록에는 `SCOUT-INSTANT-DEADLINE-20260913`의 로컬 11사례, `SCOUT-INSTANT-JOB-BINDING-20260913`의 로컬 5사례 통과 및 후속 작업이 이미 남아 있다. 현재 `HandleInstantScout`의 남은 시간 검사와 비용 영수증 재사용 거절 분기를 확인했다. 완료 시각이 지난 RUNNING/READY 작업은 티켓 소비 없이 기존 수령 경로를 사용한다.
- 실제 마지막 단위는 `RETIREMENT-CLAIM-RETRY-20260913`이다. 기존 로컬 6사례 통과 뒤 루프 최종 도구 `fba765`가 02:59:25Z에 소스 94개, 비대상 변경 57개, 동일 시험, 기존 Status 접두, 최소 변경 역검증 3개를 확인했다. 보고서의 `final_integrity_pending`도 이미 false였다. Control에 남은 “최종 보존 확인 대기”만 뒤처진 상태였다.
- 호스트에서 03:06:49Z에 보고서의 소스 94개 SHA-256과 현재 파일을 대조해 모두 일치, 비대상 변경 57개도 모두 일치했다. 시험 파일 해시와 기존 Status 접두 보존을 확인했고, branch `feature/ui2` 및 HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, staged 없음, `git diff --check` 통과도 확인했다.
- 이번 호스트 재개에서는 게임 코드·시험을 다시 수정하거나 통과한 시험을 반복하지 않았다. Control의 대기 문구를 완료로 고치고 이 종결 기록을 추가했다. 기획문서에 새 구현 영향은 없다.
- 판정은 **구현·로컬 검증·문서 종결 완료 / 엔진 검증 대기**다. 기존 회귀의 명시적 대역, native 저장·실제 RPC·재접속 및 전체 통합 미검증 범위를 그대로 유지한다. 이번 재개에서 Maker play/실제 저장 검증은 수행하지 않았다.
- 다음 루프는 사진이나 낡은 인계문의 대기 표현만으로 위 스카우트·은퇴 단위를 다시 시작하지 않는다. 새로운 반례 또는 관련 계약 변경이 있을 때만 재개한다. 기존 다음 조사 후보인 승급 시작 자동 점유/성장 상태 경계는 아직 미검토이며, 이번 중단 작업 마무리에서 새로 착수하지 않았다. commit/amend/push/staging/기존 변경 되돌리기 없음.


## 2026-09-13 KST — UNSTAGED-REVIEW-20260913 / LOOP-BATCH-2 사용자 요청 검토 완료

- 시작 시 미스테이지/미추적 63개(게임 소스 8, 기존 문서 9, 작업 계약 1, Python 18, JSON 27)의 의도·현재 구현·기존 재현 근거를 검토했다. branch `feature/ui2`, HEAD `2e885139870ca20ec8d9404ab6ffeb6e1a1aae58`, staged 없음이 기준이다. 앞선 39개 변경 검토와 별개다.
- 게임 동작 15건은 중복 비용·보상, 영수증 정리 후 요청 재사용, 자동 탐험 점유, 완료 시각, 우편/주기 정규화의 결함 수정으로 유지했다. 게임 소스 8개는 시작 원문과 같다. 전역 우편 조회 실패 시 로그인을 막는 운영 영향은 기존 필수 로그인 훅 계약과 일치하며 보고서에 명시했다.
- P2 보완: 조사 probe가 과거 수정 전 JSON을 덮어쓰지 않도록 기본 stdout, 명시적 새 파일 출력, 기존 경로 거절로 변경했다. 실제 CLI 3분기와 역사적 JSON 원문 보존을 확인했다. P3 보완: auto levelup 검토 기록의 resolved-offer FIFO를 대원별이 아니라 모든 대원이 공유하는 루트 `resolvedOfferOrder`로 정정했다. 원래 기각 결론은 유지한다.
- 관련 로컬 회귀 18개 스위트/105 unittest methods 모두 통과. Maker MCP refresh/build/play/logs에서 빌드 Error 0/Warning 15/Info 703, normal Error 0. 실제 주기 초기화 2그룹·우편 정규화 1그룹·은퇴 cleanup 분기 1그룹 통과. 마지막 그룹은 table 대역 3개를 사용했다. 15개 빌드 경고는 이번에 변경되지 않은 5개 소스에 있으며 시작 smoke에는 325ms 성능 경고 1개가 있었다. Maker는 stop 후 편집 모드로 복귀했다.
- 실제 로그의 accountPayloadUnchanged/storageCalls=0은 검증 probe의 범위이며 일반 Play 시작의 IO까지 없었다는 뜻이 아니다. 모든 수정의 실제 RPC·저장 장애·늦은 완료·재접속·다중 계정 경쟁·과거 손상 복구는 미검증이다. 이전 단위의 엔진 대기 전체를 완료로 바꾸지 않는다.
- [완료 보고서](Reviews/2026-09-13/Loop_Unstaged_Change_Review_20260913.md)와 [파일별 판정·실행 증거](ReviewEvidence/2026-09-13/loop_unstaged_review_20260913.json)에 상세 근거를 기록했다. 새 게임 변경이 없으므로 기획문서 추가 영향 없음. commit/amend/push/staging/branch 전환/기존 게임 변경 롤백 없음.
- 같은 63개 변경은 새 세션이라는 이유로 다시 검토하지 않는다. 새 관련 diff·구체적인 반례·판정을 뒤집는 실행 근거가 있을 때 해당 부분만 재개한다. 기존 다음 후보인 승급 시작 점유/성장 상태 경계는 이번 사용자 검토에서 착수하지 않았다.

## 2026-09-13 KST — 회귀 테스트·조사 도구·증거 위치 정리 완료

- 사용자 요청으로 이전 커밋의 자료까지 분류했다. 과거 증거 49개(기존 커밋 21개, 미커밋 28개)는 [ReviewEvidence](ReviewEvidence/README.md)의 날짜별 폴더로, 관측 Python 1개는 [tools/msw/probes](../../tools/msw/probes/README.md)로 이동했다. 증거·도구의 이동 전후 원문 SHA-256은 모두 같다. 원본 JSON 내부의 과거 경로·해시·실행 결과는 수정하지 않았으며 색인에서 옛 경로를 현재 위치로 연결한다.
- 테스트 폴더의 검증 코드·실행기·Maker 스니펫 60개와 남은 fixture 12개는 원문·경로를 보존했다. 직접 읽는 전투 로그·기대값과 기존 인벤토리 도구의 관리 스냅샷을 역사적 결과와 구분했다. 관련 문서 7개의 참조를 새 위치로 연결하고 tests/probes 사용 안내를 추가했다. 과거 Status의 실제 실행 명령은 당시 경로라고 표시하고 현재 도구 링크를 덧붙였다.
- 이동한 도구는 프로젝트 밖 작업 디렉터리에서도 5개 관측 입력을 실행했고, 기존 증거 경로 출력은 거절했다. 관련 시설 시작 비용 회귀 5개와 전투 fixture 회귀 통과, 변경한 문서 링크 94개 확인. RootDesk 아래 1,627개 파일의 시작 SHA-256과 현재 값 일치를 확인했다. 전체 회귀 및 Maker를 재실행한 결과로 확대하지 않는다.
- 게임 구현·테스트 판정·과거 검토 결론 변경 없음, 기획문서 영향 없음. 경로 이동이나 이 문서의 링크 갱신에 따른 해시 차이만으로 완료한 검토를 재개하지 않는다. commit/amend/push/staging 없음.

## 2026-09-13 — Operations 보고서 위치 정리

날짜별 보고서 8개를 `Reviews/`로 이동하고 [운영 문서 안내](README.md)에 상시 문서·재개 파일·과거 기록의 위치와 중복 기록 방지 기준을 연결했다. 본문 사실과 판정은 유지하며 상대 링크만 정정했다. 이 Status의 누적 내용은 보존하고 오래된 상단 요약을 현재 지시로 오인하지 않게 표시했다. 게임 구현 변경 없음, 기획문서는 부록 18의 보고서 링크만 갱신했다.

## 2026-09-13 — 사용자 지정 Loop 기록 경로 제한

Operations 상위 쓰기를 Contract·Control·Status 세 파일로 제한하는 사용자 지시를 Contract 상단에 추가하고 Control에 연결했다. 추가 산출물은 지정된 Reviews/ReviewEvidence/probes/tests 및 시스템 임시 폴더로 구분한다. Contract는 사용자 지시 변경 시에만 갱신하며, 매 턴 세 문서를 모두 수정하거나 새 보고서를 만들지 않는다. 기존 사용자 원문과 누적 기록을 보존했다. 이 변경은 문서상 작업 규칙이며 앱의 파일 접근 권한을 기술적으로 차단한 것은 아니다.


## 2026-09-13 사용자 요청: 테스트 기능별 폴더 정리 완료

58개 테스트·Maker 스니펫을 tests 아래 8개 기능 폴더로 이동했다. 경로 계산·교차 import·공통 도구 내부 호출·실행 목록·현재 문서 링크를 수정했다. 이동 전후 본문은 경로/import 수정 외 동일하며 Maker 5개는 바이트 동일하다. 전체 호스트 재실행 57/57, 외부 작업 폴더 도구 7/7, 데이터 생성 검사 8개(192 CSV), 이동 파일 문서 링크 67개 확인. 원본 증거·Archive·.ai-bridge는 유지하고 옛 경로는 [테스트 안내](../../tools/msw/tests/README.md)의 같은 파일명에서 찾는다. Maker 실전 재검증과 게임 소스 변경은 없다. 경로·해시 변경만으로 기존 DONE 판정을 다시 열지 않는다.

재검토: 이동 58개 본문 보존·현재 링크 67개·실행 목록 62개와 모든 선택 모드를 다시 확인했다. 목록에 등록하면 상위/다른 기능 폴더 배치를 허용하던 실행기 검증을 보완했다. 잘못된 폴더·누락·중복·실패 전파·Maker 제외 격리 시험과 도구 7/7 재실행 통과. 직전 전체 호스트 57/57 이후 게임 코드·회귀 본문 변경은 없으며 이번에는 전체 호스트를 다시 반복 실행하지 않았다.

### 2026-09-14 후속 기능 폐지에 따른 해석

위 2026-09-13 승급 가속 회귀와 다음 행동 기록은 당시 소스의 이력이다. 현재는 사용자 요청으로 승급 가속권 사용·판매를 폐지했고 `FacilityJobApplicationLogic.AcceleratePromotionJob`은 `FEATURE_DISABLED`를 반환한다. 예전 가속 경로를 다시 활성화하거나 당시 엔진 대기를 현행 기능의 미완료 구현으로 해석하지 않는다. 스카우트 즉시완료권은 별개로 유지한다.

## 2026-09-14 KST — PROMOTION-AUTO-OCCUPANCY-20260914 승급 시작 점유

- 조건·근거: 만렙/승급 가능·runLockId 빈 대원이 미정산 자동 snapshot에 포함되어도, SupportStartLifecycleJob 가드가 치료·은퇴만 포함해 승급 시작·비용 소비를 허용했다. 상위 RPC/계정 직렬화에는 별도 대원 점유 검사가 없고, 하위 StartJob은 lifecycle.jobs만 검사한다. GDD02 §5.1의 충돌 mutation 금지와 어긋난다.
- 최소 수정: PendingJobSupportLogic의 기존 guard에 PROMOTE 한 조건 추가. 같은 appliedOps 시작 ID 재전송은 기존 예외를 유지한다. 점유 중 비용/작업 생성 거절로 탐험과 승급의 동시 진행을 차단한다. 비용·밸런스·API·any 타입·schema·UI 변경 없음.
- 동일 신규 회귀 SHA `cff12d25992eaf20d5d031ff7ad1176e55004e2134ed44e8e038c49503f50a72`: 전 `97cfe7`은 5개 자동 상태에서 `occupied auto member promotion accepted: OK` 의도 실패, 기타9사례 통과. 후 `f380fb`은 **5methods/14scenarios 통과**. 정상/타 대원/SETTLEMENT·보존된 시작 재전송·저장false 복원 후1차감·기존 성장/수동 잠금·재화 부족 확인.
- 기존 은퇴 점유 회귀5methods/10scenarios도 통과. 치료 회귀는 현행 ClinicSlotPolicyLogic 로드 누락으로 정상 경로10사례가 중단되어, 실제 FirstFree/BuildSlots 로드1행 보완 후6methods/20scenarios 통과(`0d857b`, recording `2026-09-14-d30930c5` T3X·T3Y). assertion 약화·치료 production 변경 없음.
- 목록 검증을 막던 engraving_inheritance 회귀는 시작 HEAD에도 존재한 단독 미등록 파일(`313a93`)이었다. 파일 본문은 유지하고 test_catalog/README에 등록했다. 신규 승급 회귀도 등록; lifecycle --list 정상 종료(13항목). 전체 lifecycle/economy 실행이나 각인 기능 재검증 판정은 아니다.
- 소스/입력78개 전후 SHA는 support1개만 다름(10:16:47Z). [실행·지문 증거](ReviewEvidence/2026-09-14/promotion_auto_occupancy_20260914.json)에 환경, 전후 결과, 대역, 원인, 범위, 재개 조건 보존. 초기 fixture의 GOLD 색인/미처리 offer 누락(`850679`)은 수정 전후 근거에서 제외했다.
- 문서: GDD02 §5.1의 점유 설명에 승급 추가. GDD본문·부록·Architecture·StateMachine·Data Markdown 식별자 검색 추가 충돌 없음. Contract는 실제 지시와 같아 유지. Control은 현재 HEAD·결과·다음 행동으로 갱신.
- 한계: 실제 메서드를 Lua5.4로 실행했으며 JSON/Entity/clock/카탈로그 hydration/atomic 저장은 명시 대역이다. **이번 웹 단위의 Maker refresh/build/play/logs·엔진·실제 저장·재접속·전체 live auto/승급 수령 통합은 미실행**. 과거 공존 저장본 복구는 실제 자료·복구 정책 필요로 보류.
- **DONE / 엔진 대기**, 정체0. 독립 검증 `/root/promotion_guard_check`는 상위 가드 부재와 live auto 저장 경계 확인 후 종료, 파일 수정 없음. 다음 하나는 승급 완료의 현재 성장상태/overflowExp 계약·소비 경계 대조이며 시작 점유 재검토는 새 반례·관련 변경만 허용한다. 시작 작업 트리 깨끗함; commit/amend/push/staging/branch 전환/reset/clean 없음.

## 2026-09-14 KST — PROMOTION-OVERFLOW-CLAIM-20260914 승급 초과 XP 이월

- 근거: GDD12:90은 Lv10 초과 XP를 다음 승급 Lv1→2 필요량까지 보관해 승급 직후 적용한다. 실제 SettlementRewardPolicyLogic:394–446이 보관하지만 기존 FacilityJobDomainLogic:278–279가 수령 시 지웠다. 0→1승급 부분139 XP→0, 상한140 XP→Lv1 재현; 나머지3구간도 동일.
- 최소 수정: ClaimJob_HandlePromote에서 overflow를 새 exp로 옮기고, 신규XP0으로 기존 레벨업 변환기를 호출한다. 이미 정산한 슬롯 숙련도를 재지급하지 않으며 승급job namespace로 이전 정산/승급의 Lv2 offer와 분리한다. 기존 CLAIMED 중복 방어와 Characters/PendingJobs UoW 유지. 비용·밸런스·schema·UI 변경 없음.
- 같은 최종 회귀 SHA `e49cc6b62191cdabe161447a6a206c8545babc71d43d3034dabb0507247ec467` 전 `455bed/43eb44`: 이월17실패/기타5통과 → 후 `616f33/0b1e09`: **6methods/22scenarios 통과**. 실제 XP/슬롯숙련도 생산, 4승급×0/부분/상한/상한초과, 같은/다른 claim ID, 저장false/Stagefalse 복원·retry, 미완료 거절, 과거 RESOLVED offer 보존 확인.
- 91개 소스/입력 전후 SHA는 승급 수령 소스1개만 다름(10:37:10Z). [실행·지문 증거](ReviewEvidence/2026-09-14/promotion_overflow_claim_20260914.json). 최초 fixture의 미정규화 skillSlots와 JSON 키순서 의존 비교는 수정한 뒤 동일 최종 테스트로 전후 재확인했으며 결함 근거에서 제외했다.
- 문서: GDD 본문·09의 레벨 초기화 요약에 후속 이월을 명시, GDD12에 부분 XP/성장 선택/숙련도 미재지급 설명. Architecture·StateMachine·Data/Asset 편집 안내 추가 영향 없음. tests/lifecycle에 신규 회귀·catalog/README 등록, lifecycle --list 14항목 통과. 기존 공유 start/retire/heal 메서드와 입력은 바뀌지 않아 앞선 결과 재사용.
- 대역/한계: 실제 domain start로 job을 만들고 실제 Application claim/UoW/XP/mastery를 실행했다. 비용 차감은 직전 회귀 범위이며 여기서 재시험하지 않았다. CSV hydration·JSON·Entity·clock·personality 선택·outbox 저장/Drain·atomic 저장은 로컬 대역, 과거 RESOLVED offer는 명시 fixture다. **Maker/엔진/native 저장/재접속/성장 선택 전체 실행은 미검증**.
- **DONE / 엔진 대기**, 정체0. 독립 검증 `/root/promotion_guard_check`는 0XP·offer 소비/보존 호환 확인 완료, 파일 변경 없음. 과거 손실분 복구는 정확한 값과 복구정책 확보 전 보류. 다음 하나: 승급 성격 선택과 성장 선택의 저장 경계. 이전 단위 변경 유지, 금지 Git 작업 없음.
