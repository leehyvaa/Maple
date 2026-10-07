# 탐험 결과 리포트의 처리 중 정체 수정

아래 Maker 검증은 develop 긴급 수정 시점의 작성자 기록이다. feature/live1 병합에서는 Maker를 실행하지 않았으며, 현재 통합 검증 범위는 Continuous_Review_Status.md의 develop 병합 절을 따른다.

## 확인한 문제

결과 리포트는 `OpenPendingSettlement`에서 처리 중 안내와 비활성 확인 버튼을 표시했다. 정산 요청의 제한 시간은 `ExpeditionPresentationUILogic`이 요청을 시작한 뒤에만 동작했다. 화면 열기와 요청 시작이 별도의 NAVIGATION 이벤트에 의존했기 때문에, 이벤트 전달·구독·요청 시작이 누락되거나 기존 요청 잠금에 막히면 화면만 열린 상태를 복구할 방법이 없었다. 실패 상태에도 본부 복귀 버튼이 없었다.

이번 수정은 코드에서 확인한 이 복구 공백을 해결한다. 사용자 환경에서 서버 응답이 지연된 최초 원인은 당시 로그가 없어 특정하지 않았다. 기존 `SendLegacyResult`도 공유 요청 ID를 전달하므로, 요청 ID가 항상 빠졌다는 판정은 하지 않는다.

## 수정한 동작

- 화면을 성공적으로 연 coordinator가 정산 요청을 바로 시작한다. 이후 NAVIGATION 이벤트가 다시 도착해도 기존 요청 대기 플래그로 중복 요청을 막는다.
- `ClaimResult`의 성공·인증 실패 응답에 원래 요청 ID를 명시한다.
- 리포트 화면 자체에서 10초를 센다. 요청이 시작되지 않았거나 응답이 없으면 처리 중을 끝내고 재시도와 오른쪽 위 닫기를 표시한다. 명시적인 정산 실패 응답이면 즉시 같은 복구 버튼을 표시한다.
- 재시도는 요청 잠금을 풀고 새 요청과 10초 대기를 시작한다. 성공한 응답을 받으면 실제 서버 영수증을 기존 최종 정산 화면에 표시한다.
- 닫기는 `OPEN_PRODUCT_HOME`으로 본부에 복귀한다. 서버 보상을 클라이언트가 추가 지급하거나 미확인 정산을 포기하지 않는다. 늦은 응답은 이전 요청 ID와 대기 상태로 격리해 닫힌 리포트를 다시 열지 않는다.
- 닫기 버튼은 기존 확인 버튼의 스킨을 사용하고 공통 클릭 효과음을 연결했다. UIBuilder로 버튼 1개를 추가하고 제목 영역을 480×60으로 줄여 닫기와 겹치지 않도록 했다. 나머지 기존 엔티티 38개는 구조 비교로 그대로 유지됨을 확인했다. 숫자 표기 변화는 builder 직렬화 결과다.

## 검증

호스트 회귀 23개 통과: 결과 라우트, 요청 누락, 화면 자체의 시간 제한, 닫기·본부 복귀, 재시도, 오래된 응답 격리, 정산 연출, 자동·수동 리그 결산 흐름. 실제 정산/브리지 코드를 실행하는 저장 회귀 2개도 통과했다. 실패 후 재시도와 중복 수령이 재저장·재지급으로 이어지지 않는 기존 정책을 확인했다. 네이티브 UI·RPC·저장 API는 해당 호스트 테스트에서 명시적인 포트다.

Maker MCP로 stop → refresh → build logs → play를 실행했다. 빌드 로그 1,359개 중 Error 0개, 런타임에서도 Error 0개였다. 클라이언트에 QA 요청 대기 상태를 설정해 실제 서버 지급 요청을 보내지 않은 상태로 `_UIScreenStateLogic:Navigate("SHOW_MANUAL_SETTLEMENT", payload)`를 실행했다. 이후 실제 프레임 갱신에 의한 10초 제한과 실제 닫기 버튼의 `ButtonClickEvent`를 확인했다.

```text
DE-QA RECOVERY_WAIT_STARTED mode=SETTLEMENT_PENDING timeout=10.0
DE-REWARD SETTLEMENT_RECOVERY run=qa-settlement-timeout-20261007 code=REQUEST_TIMEOUT
DE-QA RECOVERY_STATE mode=SETTLEMENT_RETRY remaining=0.0 root=true close=true owner=REWARD_SUMMARY claim=false
DE-REWARD SETTLEMENT_DISMISSED run=qa-settlement-timeout-20261007 target=OPEN_PRODUCT_HOME
DE-QA RECOVERY_STATE mode=IMMEDIATE_REWARD remaining=0.0 root=false close=false owner=PRODUCT_HOME claim=false
```

이 검증은 응답 누락 시 화면 복구를 실제 Maker에서 확인한 것이다. 게시 월드의 장시간 서버 지연과 실제 리그 보상 수령 전체를 재현한 것은 아니다. 확인 후 Play를 종료했다. LSP에서는 기존 Logic 타입 파라미터에 대한 unavailable 진단 3건이 남았으며 해당 선언은 이번 수정에서 바꾸지 않았다. Maker 실제 빌드에서는 Error가 없었다.

기획 문서는 `Architecture_Guide.md`, `StateMachine_Matrix.md`, `GDD_Appendices/16_UI_Implementation_Spec.md`를 함께 최신화한다.
