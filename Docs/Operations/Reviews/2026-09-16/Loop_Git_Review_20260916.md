# Loop 미커밋 변경 검토 — 2026-09-16

## 결론

게임 코드 네 곳의 변경은 유지한다. 기존 중복 처리·출석 저장 계약을 지키는 수정이며, 기획 의도를 바꿔서 롤백해야 할 항목은 발견하지 못했다. 추가 게임 코드 수정 0, 롤백 0. 기부 회귀의 두 시나리오가 서로 영향을 주던 테스트 구성만 보완했다.

검토 기준은 `feature/ui3`, HEAD `586f9cafd76a47c711dec1e42595803102bd21b6`, 시작 변경 15개(13 tracked + 2 untracked), 빈 index다. 검토 도중 시작 파일들의 SHA-256이 동일함을 확인했다. 시작 원문은 `C:/Users/k05n1/.codex/reviews/loop-git-20260916-1789510957444`에 보존했다.

## 의도와 구현 판정

| 변경 | 확인한 이유와 구현 경계 | 판정 |
|---|---|---|
| `EndgameApplicationSupportLogic.SupportDonateAlliance` | 완료된 개인 금융 영수증은 64개 기록 한도를 넘으면 정리되지만 공유 기부 지문은 남는다. 이전에는 같은 요청을 다시 보내면 지갑을 차감한 뒤 공유 측만 중복 처리했다. 새 가드는 개인 영수증이 없을 때 같은 공유 지문을 확인해 재차감을 막는다. 금액·연맹·회원이 다른 지문은 거절하고, 남아 있는 `DEBITED`의 확정 복구는 기존 경로로 진행한다. | 유지 |
| `PlayerResourceSupportLogic.SupportIsPinnedReceipt` | 공유 연맹전 수령 기록은 개인 저장 실패 복구를 위해 보상을 다시 반환한다. 현재 주의 개인 지급 영수증을 건수·바이트 정리에서 보호해야 재지급을 막는다. 공개 요청이 서버에서 현재 주를 선택하며 `GetUtcWeekIndex`와 새 가드의 `GetGameWeekIndex`는 같은 계산을 사용한다. 지난 주 기록은 정상 정리된다. 요청 전체의 계정 직렬화가 저장 대기 중 다른 작업의 정리를 막는다. | 유지 |
| `GameplayFactOutboxLogic.OnAccountLogin` | 목표 기능 비활성 중 쌓인 로그인 기록이 outbox 저장 한도에 닿으면, 새 기록 Append가 먼저 실패해 뒤의 Drain에 도달하지 못했다. 기존 기록을 먼저 처리해 공간을 만들고, 저장 결과가 불확실해 계정 로드를 차단했으면 새 기록 추가를 중단한다. bootstrap 중에는 `RequestReady=false`가 정상이므로 여기서 이 값까지 요구하지 않는 것도 맞다. | 유지 |
| `GameRequestBridgeObjectiveLogic.GetObjectives` | 출석 저장을 기다리는 사이 계정이 차단될 수 있다. 이후 로드·요청 준비 상태를 다시 확인하여 `LOAD_NOT_READY`를 반환하고 목표 스냅샷 생성을 중단한다. 저장 전에 발생하는 codec/크기 거절처럼 준비 상태가 유지되는 모든 실패를 해결하는 가드는 아니다. | 유지 |

관련 설계 문서 네 파일도 대조했다. API 실패 응답, Architecture의 기록 수명·복구 순서, 연맹 기부 설명이 코드와 일치한다. 최초 일반 탈출 보상 설명은 실제 `Resources.pendingRewards.firstNormalEscape`, `Resources.rewardClaims.FIRST_NORMAL_ESCAPE`, 선택 스킬·Inventory의 원자 저장에 맞춘 정정이다. 운영 Control/Status는 과거 Loop의 조사 기록이며, 그 안의 미구현·보류 후보를 이번 코드 변경으로 간주하지 않았다.

## 보완한 테스트

`alliance_donation_regression.py`의 기존 완료 영수증 정리 테스트는 **변경 금액의 충돌 요청 → 동일 요청 재시도** 순서였다. 변경 전 구현에서는 첫 충돌 요청이 `COMPENSATED` 영수증을 만들 수 있어, 다음 동일 요청의 재차감 경로를 가렸다.

- 원래 테스트는 완료·정리·재로드 직후 동일 요청부터 재전송하도록 수정했다.
- 변경 금액의 거절·개인/공유 추가 저장 0·원래 잔액/공헌도 보존은 별도 테스트로 분리했다.
- 변경 전 소스로 실행하면 이제 `replayed completed donation debited wallet again`에서 직접 실패한다. 현재 소스에서는 두 테스트 모두 통과한다.
- 테스트 README 설명을 갱신했다. 게임 구현을 추가 변경하지 않았으므로 기획문서의 추가 영향 없음.

## 검증

- 관련 회귀: 로그인 19 + 연맹전 7 + 보완 후 기부 6 = **32개 통과**.
- 변경 전/후 비교: 작업 파일을 되돌리지 않고 네 게임 파일의 `HEAD` 원문을 테스트 로더에만 주입했다. 대표 5개 테스트에서 현재 주 기록의 건수/바이트 정리, 기부 재차감, 출석 backlog 복구, 차단 뒤 잘못된 성공 응답이 각각 실패한다. 현재 소스에서는 통과한다. 오류 주입·JSON·Entity·native 저장은 Lua 5.4의 명시적 대역이다.
- 핵심 회귀 전체: `node tools/msw/tests/run_architecture_review.cjs --suite core` → **46/48 파일 통과**. 기부 테스트 분리 전 실행 결과이며, 분리 후 해당 파일의 6개를 다시 실행해 통과했다. 전체 suite 통과 판정은 아니다.
- 남은 두 실패 파일은 네 변경 게임 파일을 `HEAD` 소스로 바꾼 비교에서도 같다. `review2_request_lifecycle_regression.py:115`는 예외 문자열 숨김 assertion, `promotion_accelerator_deadline_regression.py`는 이미 `FEATURE_DISABLED`로 폐지한 승급 가속의 과거 동작을 기대한다. 이번 수정의 회귀로 분류하지 않는다.
- Maker: CoreVersion `26.7.0.0`, `map01`, `TileMapMode=0`. `stop → 로그 보존/clear → refresh → build/normal → play → normal → stop` 실행. 빌드 Error 0, Warning 16으로 기존 경고와 동일하다. refresh 변환 오류는 없었다.
- 실제 로그인에서 `DE-P2 FACTS_DRAINED count=1`, `DE-PH1 HOME_READY`를 확인했다. 별도 서버 스크립트는 **분리된 메모리 테이블**에 실제 Resource support를 호출하여 64개 후속 기록, 동일 보상 재시도, 바이트 정리, 지난 주 비보호를 검사했다. 결과: `DE-LOOP-AUDIT WAR_RECEIPT_PASS limit=64 balance=174 bytes=216 previousWeekUnpinned=true`.
- 위 Maker 검사는 기부 전체 RPC 및 native 저장 장애/재접속 통합 검증까지 포함하지 않는다. 그 실패·복구 경계의 근거는 로컬 회귀다. Maker는 edit 상태로 반환했다.

기존 15개 중 이번 검토가 추가 변경한 것은 기부 테스트와 테스트 README뿐이다. 본 보고서를 추가했다. 게임 소스·나머지 시작 변경·엔진 메타데이터는 보존했고, commit/staging/branch 전환/reset/clean은 수행하지 않았다.
