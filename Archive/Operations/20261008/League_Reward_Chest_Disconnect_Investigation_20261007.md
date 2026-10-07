# 리그 보상 상자 개봉 후 종료·접속 끊김 조사

작성일: 2026-10-07. 대상: 자동·수동 리그 결과의 보상 상자.

## 판정

**실제 게임 프로세스 종료 또는 접속 끊김의 최종 원인은 아직 확정하지 못했다.** 해당 사용자의 장애 시점 서버 로그나 크래시 덤프를 확보하지 못했고, Maker MCP의 Refresh·로그 조회도 `Maker is not running`으로 실패했다. 이 수정은 실제 종료를 재현하여 해결을 입증한 결과가 아니다.

다만 개봉 성공 이후 **표시 전용 획득 연출의 예외가 결산 진행을 중단하고, 잘못된 카드 상태가 프레임마다 오류를 반복하는 결함**은 생산 코드 메서드를 실행하는 로컬 테스트에서 재현했다. 이 오류 경로를 수정했다. 일반 Lua 예외가 곧바로 네이티브 프로세스 종료를 일으킨다고 단정하지 않는다.

## 문제가 있는 위치와 호출 순서

1. 서버 `LeagueApplicationLogic.PickRewardChest`가 선택 보상과 개봉 기록을 League·Resources UoW로 저장한다. `forceSave=false`여도 변경된 두 도메인은 원자 저장 대상이다. 성공 응답은 이 저장 이후에 내려온다.
2. 클라이언트 `LeagueMatchSettlementUILogic.OnRewardChestResult`가 확정된 결산을 보관하고 세 상자의 보상·선택 표시를 공개한다.
3. 이어 `RewardAcquireOverlayLogic.ShowDelayed(..., "LEAGUE_CHEST", 0.6)`를 호출한다. 기존 코드에서는 이 호출이 예외를 내면 아래의 자동 닫기 처리가 실행되지 않았다.
4. 공용 오버레이는 `Begin → Layout/SpawnCard → ApplyFrame`과 매 프레임 `OnUpdate → ApplyFrame`을 실행한다. 기존에는 카드 구성·초기 배치·프레임·건너뛰기에 예외 복구 경계가 없었다. 카드의 `CanvasGroupComponent`가 없어지면 `RewardAcquireCardPresenterLogic.ApplyCards`가 계속 같은 접근을 하며 오류를 반복할 수 있었다.

기존 상자 닫기 테스트는 성공 응답의 `slots={}`와 획득 연출 대역을 사용했다. 실제 보상 수량·아이콘·세 상자의 공개 및 연출 오류 경로를 확인하지 못하는 검증 공백이 있었다.

## 이번 수정

- 상자 결과 처리에서 획득 연출 호출을 보호한다. 표시 예외가 나도 서버 확정 결과를 유지하고, 요청 중 눌렀던 닫기 동작을 계속한다.
- `ShowDelayed`에서 카드 구성 오류를 잡아 `false`로 반환한다. 실패한 표시를 큐에 넣지 않는다.
- 오버레이의 갱신·건너뛰기 오류는 `AbortPresentation`으로 처리한다. 활성 상태를 제거하고 화면을 숨긴 뒤 생성된 카드를 정리한다. 같은 실패를 다음 프레임에 반복하지 않으며 다음 보상 연출은 계속 열 수 있다.
- 실패 단계(`BEGIN/FRAME/CLOSE/INPUT`), 표시 출처, 오류 타입, 카드 정리 성공 여부를 기록한다. 원본 오류 객체나 계정 저장 내용을 로그에 출력하지 않는다.
- 지급 코드·지급 확률·저장 원자성·중복 지급 방지 키는 변경하지 않았다.

기획 문서 `GDD_Appendices/11_Social_Endgame_Details.md`, `GDD_Appendices/16_UI_Implementation_Spec.md`에 연출 실패 시 실제 동작을 반영했다. 기존 게임 규칙은 유지한다.

## 접속 끊김과 구별해야 하는 서버 경로

`PlayerDBManagerComponent.BlockUnsafeSaves → HandleTerminalLoadFailure`는 배포 환경에서 `_UserService.KickUser(..., KickReason.WorldError)`를 호출한다. 저장 결과가 불확실하거나 계정 작업 중 예외가 발생하면 이 보호 경로로 접속이 종료될 수 있다.

상자 공개가 이미 보였다면 상자 지급뿐 아니라 뒤이어 발생한 `LEAGUE_SETTLEMENT_ACK`와 다른 저장 작업도 확인해야 한다. 접속 종료 보호를 제거하면 불확실한 계정 상태를 계속 저장할 수 있으므로, 이번 수정에서 해당 보호는 유지했다. 이 경로가 이번 신고의 원인이었다는 로그 증거는 아직 없다.

## 검증

- 수정 전 새 예외 주입 테스트 4개가 생산 메서드에서 오류로 실패했다: 상자 자동 닫기 중 연출 호출, 카드 구성, 입자 재생, 건너뛰기.
- 수정 후 실제 보상 3개가 있는 응답으로 공개 수량(`gold 30,000`)과 선택 강조, 자동 닫기 및 중복 응답을 확인한다.
- 깨진 카드 상태에서 갱신을 100회 호출해 실패 프레임 실행이 1회로 끝나고 입력이 복구되는지 확인한다. 배치 도중 두 번째 복제 실패 시 먼저 만든 카드도 정리되는지 확인한다.
- 정상 획득 카드 합치기·등장·닫기, 30장 제한, 다음 획득 연출, 기존 자동·수동 결과 전이 및 서버 지급 재시도/재접속 중복 방지를 함께 확인한다.
- 최종 로컬 회귀 **23개 통과**: 상자 UI 8개, 공용 획득 연출 7개, 자동·수동 결과 전이 3개, 서버 상자·보상 규칙 5개. 네이티브 UI·네트워크·저장 포트는 테스트 대역이다.
- 수정한 두 `.mlua`의 LSP 진단: 오류 0, 경고 0.
- **Maker 빌드·실제 플레이 검증은 미완료.** 네이티브 렌더러·입자·클라이언트 프로세스 장애는 로컬 Lua 테스트로 검증할 수 없다. Refresh 시 `.codeblock` 반영도 필요하다.

로컬 검증 명령(PowerShell, 설치된 Python + Lupa 사용):

```powershell
$env:PYTHONPATH = "$PWD/tools/msw/tests/ui;$PWD/tools/msw/tests/league"
$taskPython = 'C:/Users/djthe/AppData/Local/Programs/Python/Python313/python.exe'
& $taskPython -m unittest tools.msw.tests.ui.league_chest_close_regression tools.msw.tests.ui.recruit_reveal_regression.RewardAcquireOverlayRegression tools.msw.tests.ui.league_result_flow_regression
```

## 실제 환경에서 남은 확인

Maker를 실행하고 Refresh → build 로그 확인 → Play 순서로 검증한다. 화면 재현은 `_UIScreenStateLogic:Navigate`의 실제 경로를 사용한다. 자동·수동 각각 상자 선택, 선택 없이 닫기, 열기 요청 도중 닫기, 결과 확인을 수행한다. 재접속 후 보상 잔액과 개봉 기록도 비교한다.

장애 시점 로그를 다음 순서로 대조한다.

| 기록 | 의미 |
|---|---|
| `DE-LEAGUE REWARD_CHEST_OPENED` | 서버가 상자 지급·기록을 저장한 뒤 실행됨 |
| `DE-LEAGUE REWARD_CHEST_REVEALED` | 클라이언트가 확정된 내용을 공개함 |
| `DE-REWARD-FX BUILD_FAILED` / `PRESENTATION_ABORTED` | 이번에 추가한 표시 오류 복구가 실행됨 |
| `DE-PERSIST ACCOUNT_OPERATION_EXCEPTION` / `SAVE_EXCEPTION` | 계정 작업·저장 예외; reason으로 상자/ACK 구별 |
| `DE-PH3 ATOMIC_SAVE_FAILED` / `LOAD_TERMINAL` | 원자 저장 또는 접속 종료 보호 경로 확인 |

서버 종료 보호 기록 없이 프로세스가 종료됐다면 해당 시점 클라이언트 크래시 로그·덤프를 확인해야 한다. 네이티브 크래시나 실제 네트워크 단절은 이번 `pcall` 경계로 해결된다고 볼 수 없다.

## 후속 조사: 순위 반영 뒤 건너뛰기/확인에서 접속 종료

사용자 추가 확인: 보상 수령과 순위 변경은 정상이며, 그 뒤 건너뛰기를 누르면 서버 접속이 끊긴다. 조사 범위를 획득 연출에서 순위 화면의 액션 및 결산 ACK 저장으로 좁혔다. 실제 장애 시점 서버 오류 코드는 여전히 확보하지 못했다.

생산 ACK → UoW → 저장 코디네이터 메서드에 네이티브 저장 결과를 주입하여 다음 결함을 확인했다.

1. 기존 저장 코디네이터는 크레딧 부족(`1000005 ResourceExhausted`)이고 성공 키가 0개인 명시적 저장 거절도 `ATOMIC_COMMIT_UNCERTAIN`으로 차단했다. 배포 환경에서는 앞에서 설명한 KickUser 경로로 접속이 종료된다. 이번에 이 결과 조합의 리그 ACK만 UoW 복원 후 재시도 가능 상태로 유지하도록 바꿨다. 실제 신고의 오류 코드가 1000005였다고 확정하는 것은 아니다.
2. `AcknowledgeSettlement`의 이미 확인된 동일 결산 재전송은 성공했지만, 다시 `Store`하여 버전과 저장 요청 수를 증가시켰다. 병합 후에는 이전 ACK와 ID가 일치하고 대기 결산과 미지급 시즌 보상 outbox가 모두 없을 때 추가 UoW·시즌 보상 전달·저장 없이 `duplicate=true`와 빈 시즌 보상 목록을 반환한다. 미지급 outbox가 남으면 기존 보상 UoW를 재시도하여 지급 권리를 보존한다.
3. 일반 라운드 ACK로 League만 변할 때도 운영 이력을 동봉한 Transact를 사용했다. League 한 키·재화 이력 변화 0·영수증 없음인 ACK는 기존 검토된 한 키 Batch 경로로 저장 비용을 줄인다. 시즌 보상이나 탐험 헤더가 합류하면 기존 원자 Transact를 유지한다.

공식 근거는 `msw-search`의 API/문서 Retriever로 확인한 [UserDataStorage](https://maplestoryworlds-creators.nexon.com/en/apiReference/Misc/UserDataStorage), [DataStorage 오류 코드](https://maplestoryworlds-creators.nexon.com/en/docs?postId=692), [저장 사용 한도와 크레딧](https://maplestoryworlds-creators.nexon.com/en/docs?postId=1045)이다. 크레딧 부족은 호출 한도 초과이며 Transact는 Batch의 두 배 크레딧을 소비한다. 저장 모드는 클라이언트가 지정하지 않는다.

시간 초과·일부 저장·예외·성공 ACK 누락, 거절 코드인데 성공 키가 있는 모순된 응답, 리그 ACK 이외의 업무 저장에는 기존 보호를 유지한다. 재시도 중복 보상과 미확정 저장 덮어쓰기를 방지한다.

`STANDINGS_SKIP` 로그는 애니메이션을 최종 상태로만 넘기는 분기이며 서버 ACK를 보내지 않는다. 연출 종료 뒤 버튼 확인 분기는 `STANDINGS_CONFIRM`, 서버 전송은 `SETTLEMENT_ACK_SENT`로 구분한다. `SETTLEMENT_ACK_SAVE_REJECTED`는 이번에 추가한 크레딧 부족 복구, `SETTLEMENT_ACK_ALREADY_APPLIED`는 추가 저장 없는 중복 ACK다.

검증은 `tools/msw/tests/league/league_ack_persistence_regression.py`의 생산 메서드 통합 테스트로 일반 ACK·거절 후 복원/재시도·시즌 보상 원자 저장·재전송·재접속 후 중복 ACK·불확실 저장 보호를 확인한다. `league_result_flow_regression.py`에 순위 건너뛰기가 ACK를 보내지 않는 검사를 추가했다. 저장 크레딧 통합 테스트의 네이티브 포트에는 생산 `IncludeBufferedExploration`이 요구하는 사실 도메인 키 3개를 보충했다.

최종 로컬 검사 49개 중 48개 통과: ACK 통합 7개, 자동·수동 결과/건너뛰기 4개, 상자 UI 8개 및 저장 통합/감사 29개. 전체 저장 관측 감사 1개(`test_all_current_native_io_calls_have_fail_open_observation`)는 SharedStorageBatchLogic·OperatorConnectionStorageLogic·ChampionsSeasonPartStorageLogic의 네이티브 호출 9곳에 관측이 없어서 실패했다. 검사 대상 `.mlua`를 수정 전 `develop` 원본으로 읽도록 바꿔 같은 9곳의 실패를 재현했다. 이 기존 감사 실패는 별도 미해결이며 전체 감사 통과를 주장하지 않는다. 수정한 스크립트 3개는 LSP 오류 0·경고 0이다.

Maker MCP는 후속 조사에서도 `Maker is not running`으로 실패했다. 실제 플레이에서 신고한 접속 종료가 해소됐다는 판정은 보류하며, 사용자 환경의 Refresh와 장애 시점 오류 코드 확인이 남는다.
