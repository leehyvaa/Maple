# 미스테이지 변경 검토 — 2026-09-12

검토 기준은 HEAD `0817cb54c7f1036d8a9c494d42e9e1f0ebfb8af6` 대비 스테이지에 올라가지 않은 변경이다. 시작 시 추적 파일 15개(게임 스크립트 10개 포함), 새 보고서·테스트 10개를 확인했다. 기존 두 검토 보고서의 결론을 그대로 채택하지 않고 실제 호출·저장·재진입 경로, 테스트 본문, 변경 전후 실행 결과를 대조했다.

## 판정 및 롤백

**P1 — 수동 리그 보상 수령 뒤 추가 정산 저장이 실패하면 리그 재진입이 막힌다.**

대상은 `LeagueApplicationLogic:ApplyMatchSettlement`에 추가된 League UoW이다.

1. `GameRequestBridgeExplorationLogic:RequestClaimResult`는 먼저 `ClaimManual`을 실행한다. 보상과 ActiveRun이 이미 `CLAIMED`로 확정된다.
2. 새 `ApplyMatchSettlement`가 별도 League 저장을 시도하다 실패하면 League만 복원한다. 이때 `pendingMatch.active=true`, `pendingSettlement.active=false`가 된다.
3. Bridge는 League 실패를 경고로만 남기고 기존 ClaimResult 성공을 클라이언트에 보낸다.
4. 다시 리그에 들어가면 실제 `ResolvePendingMatchResume`는 `CLAIMED` 상태를 허용하지 않아 `LEAGUE_MATCH_ALREADY_OPEN`으로 거부한다. 결산 확인(ACK) 경로도 없다.

저장 실패를 주입한 호스트 실험에서 실제 `CommitRunClaim`, `SettleMatch`, `ApplyMatchSettlement`, `ResolvePendingMatchResume` 본문을 실행했다. JSON·저장소 등 엔진 경계는 명시적 대역이다. 운영 계정의 저장 실패를 직접 유발한 시험은 아니다.

| 같은 수동 수령 이후 조건 | HEAD | 검토 입력 | 롤백 후 |
|---|---|---|---|
| ActiveRun | CLAIMED | CLAIMED | CLAIMED |
| 진행 중 경기 | false | true | false |
| 결산 확인 대기 | true | false | true |
| 다음 경로 | 결산 확인 가능 | LEAGUE_MATCH_ALREADY_OPEN | 결산 확인 가능 |

기존 새 테스트는 `pendingMatch.active`가 복원됐다는 것만 보고 재시도 가능하다고 판정했다. 실제 재진입 함수와 이미 수령된 run을 연결하는 검사가 빠져 있었다. 후속 보고서의 기존 장애 복구 한계 언급과 별개로, 이 변경은 정상 수령 뒤 별도 저장 실패로 막히는 경로를 추가한다.

**조치:** `ApplyMatchSettlement` 메서드 전체를 HEAD와 동일하게 복원했다. 같은 파일의 `SettleMatch`·`SettleAutoMatch` 대상 검사, `AcknowledgeSettlement`의 저장 및 재시도, `RechargeTicket`의 원자 저장·중복 방지는 유지했다. 다른 메서드 본문은 이 롤백 직전과 동일함을 확인했다.

폐기한 UoW 동작만을 전제로 한 새 테스트 4개와 전용 도우미를 제거하고, 실제 수동 claim → 재진입 판정 → ACK 저장 실패 → ACK 재시도를 잇는 회귀 1개로 교체했다. 새 회귀는 롤백 전 `completed manual claim became stuck: LEAGUE_MATCH_ALREADY_OPEN`으로 실패했고 롤백 후 통과했다. 해당 테스트 파일의 최종 10개는 모두 통과했다.

## 유지한 변경

- Champions 리플레이의 party 맵 `schemaVersion`을 소대 객체처럼 순회하지 않도록 처리.
- 전투 효과 판정에서 장비 사거리를 기존 타깃·충돌 판정과 일치시킴.
- 붕괴 강제 이동에서 실제 활동·소대 조우·전투 참가 상태를 검사.
- 살아 있는 히든 보스의 체력 비율에 boolean 대신 수치를 제공.
- 성장 스킬 선택 중 환급 실패 시 부분 적용을 복원.
- 정찰 선호도 변경의 지연 초기화 부수 변경을 저장/복원 경계에 포함.
- 리그 충전 재요청의 중복 지급 차단, 리그 시즌 기록의 숫자 순 정렬.
- 서버 요청 대기 중 제거된 Bridge 접근을 막아 대기열 정리 유지.
- 정규 소대 입력의 누락·잘못된 대원 목록을 저장 전에 거부.
- 테스트 하네스의 실제 엔진 `_T` 필드와 세션 종료 정리 검사, 관련 집계 등록.

이 변경들에서 추가로 확정한 기능 회귀는 없다. UI 파일·표시 연출 변경은 이번 검토 입력에 없다.

## 최종 검증

- `node tools/msw/tests/run_architecture_review.cjs --lua-deps .builder-work/ui-review-deps`: 22개 묶음 중 21개 통과. 실패 1개는 `BOUNDARY_BACK_REFERENCE:ExpeditionMaintenanceGridPresenterLogic->ExpeditionMaintenanceUILogic`이며, HEAD 본문을 읽도록 한 독립 기준 검사에서도 동일하게 재현했다.
- `node tools/msw/audit_release.cjs`: HEAD 578 → 검토 입력 579 → 롤백 후 578개 위반. 리그 클래스 755/750줄 초과 항목은 롤백 후 사라졌다. 기존 Champions/Squad 클래스 길이 초과는 변경으로 각각 5줄/3줄 늘어난 상태이며, 기존 구조·지역화 등 위반을 해결했다고 표시하지 않는다. 기준 검사는 작업 파일을 바꾸지 않고 수정된 추적 파일의 읽기만 `git show HEAD:<path>`로 대체했다.
- Maker Refresh 후 최종 빌드: 오류 0, 경고 15.
- 롤백 뒤 Maker 서버에서 실제 `ApplyMatchSettlement`를 복사한 시즌 데이터와 비저장 출력 포트로 실행: 라운드 17 → 18, pendingMatch=false, pendingSettlement=true, 실제 계정 payload 변화 없음. 해당 실행 구간 오류 0. 이는 영구 저장 장애를 포함한 운영 환경 통합 검사는 아니다.
- 검토 입력의 엔진 기능 진단: 228개, 실패 0. 이어 성능 검사까지 한 호출에서 실행한 전체 진단은 10초 제한으로 중단됐다. 이후 별도 호출로 남은 검사를 수행했다: 자동 탐험 12개 표본 정상, 재현성 일치, worst=596ms·sum=5128ms; Champions 6인 정상, 881ms. 자동 탐험은 기존 240ms 경고 기준을 초과하며, 통제된 HEAD 전후 벤치마크는 아니므로 이번 패치의 성능 회귀라고 단정하지 않는다. 전체 진단의 단일 호출 성공으로 보고하지 않는다.
- `git diff --check` 통과. 커밋·스테이징 없음. Maker는 검증 종료 후 정지.

## 문서 및 남은 한계

`Docs/Architecture_Guide.md`와 `Docs/GDD_Appendices/11_Social_Endgame_Details.md`의 정산 저장 설명을 실제 롤백 결과에 맞게 수정했다. 대상 일치 검사와 ACK의 저장·재시도 설명은 유지했다. 앞선 두 검토 보고서는 당시 작업 기록으로 보존하며, 현재 적용 상태는 이 보고서를 따른다.

이 롤백은 탐험 보상과 리그 진행의 저장을 하나의 트랜잭션으로 합치지 않는다. 기존 프로세스 종료·재접속 사이의 복구 공백, 붕괴 강제 이동 후 도착 처리 누락, 전역 구조 검사 부채 및 자동 탐험 성능 경고는 남아 있다. 정산 내구성을 다시 강화하려면 수동 CLAIMED run의 재정산 진입과 Bridge/UI 재시도 계약까지 함께 마련해야 한다.

근거 파일은 `.builder-work/review3-manual-claim-recovery-probe.py`, `review3-manual-claim-recovery-result.json`, `review3-before-rollback/`, `review3-host-final-20260912.log`, `review3-release-{head,final}-20260912.json`, `review3-maker-evidence-20260912.json`에 보존했다.
