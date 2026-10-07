# 미스테이지 변경 검토 완료 — 2026-09-13

상태: **DONE / 검토·보완·검증·문서 반영 완료**. 기준은 `feature/ui2`, HEAD `2c3c667075d8e500de66adf7736f255ee0de9846` 위의 작업 트리다. 시작 시 tracked 수정 24개·untracked 15개, index는 비어 있었다. 사용자가 커밋할 변경의 타당성과 구현을 검토했으며 stage·commit·amend·push는 하지 않았다.

## 판정

| 변경 묶음 | 근거와 판정 |
|---|---|
| 수동 탐험 응답의 내부 `payloadJson` 제거 | **유지.** 내부 인계 문자열에는 전체 ActiveRun이 들어 있어 공개 projector를 우회한다. 응답용 복사본에서만 제거하며 저장 원본·바깥 응답 봉투·공개 run 계약은 유지한다. 성공·실패·legacy 응답 회귀 확인. |
| 미니게임 activity token·점수 단위·감각 보정 투영 | **유지.** 실제 producer가 만든 token/단위가 client projector에서 누락되어 보물상자 제출 거절·0점 제출이 발생한다. FARMING/TREASURE_CHEST에 필요한 필드만 허용하고 비공개 보상 정보는 차단한다. |
| 수동 리그 점수의 저장된 COMPLETE cargo 사용 | **유지.** 중복 claim의 축약 DTO는 cargo를 생략하므로 이를 점수 원본으로 쓰면 성과가 사라진다. 현재 run의 완료·경기 식별 검증과 공개 DTO 경계를 유지한다. |
| 리그 입장의 CLAIMED 경기 복구 | **유지 + 아래 결함 보완.** 동일 저장본의 입장·ACK 복구는 타당하지만, 다음 일반 탐험이 완료 run을 덮는 경계가 빠져 있었다. |
| 로그인 훅 실행 중 계정 실패 상태 재확인 | **유지.** 훅에서 저장 실패가 계정을 차단해도 뒤 훅·LOAD_OK로 진행하던 경로를 중단한다. Registry에는 호출자 조건 함수를 주입하여 저장 Component 의존을 추가하지 않는다. |
| LEGACY_BATCH_GET 읽기 재시도 | **유지.** 구 UserId 저장소의 일시적 일괄/페이지 읽기 실패만 현재 주소와 같은 제한 재시도에 포함한다. 크레딧 소진·상한·비읽기 오류는 종료한다. |
| 탐험 포기 시 보스 경험치 제외 | **유지.** 기존 부록 10 §탐험 포기는 자원·경험치 0을 명시한다. 신규 캐릭터 경험치만 0으로 만들며 보스 처치 사실·다른 탈출·기존 저장 cargo·계정 XP를 바꾸지 않는다. |
| 판단 종료 시 경로 캐시 폐기 | **유지.** 이동 전 위치·이전 소대·닫힌 통로의 경로를 다음 판단에서 사용하지 않도록 한 판단에 수명을 제한한다. NPC 목표 재사용 활성화와는 별개다. |
| NPC 명령 정규화 및 빌드 callback 보완 | **유지.** 같은 세션에서 이미 완료한 [NPC 검토](NPC_Command_Normalization_Review_20260913.md)의 소스와 검증 자산이 그대로임을 확인했다. 변경 없는 NPC 검토를 다시 시작하지 않았다. |
| 회귀 테스트·기획/구현 문서·연속 검토 기록 | **유지 + 현행 계약 갱신.** 기존 테스트의 timer 환경 격리와 COMPLETE settlement fixture 보완은 assertion을 약화하지 않는다. 실제 코드/대역/미검증 범위를 구분한다. 과거 루프의 차단·미완료 문구는 이력으로 남기고 최신 제어 기록에서 현재 판정을 명시한다. |

**롤백 대상 없음.** 검토한 production 변경은 실제 결함 또는 기존 기획 불일치에 근거가 있었다. 반복 분석이 있었다는 이유만으로 검증된 수정을 되돌리지 않았다. NPC 목표 캐시 활성화는 기존처럼 별도 보류하며 UI 최적화·기획/밸런스 변경은 추가하지 않았다.

## 보완한 결함 — 새 수동 탐험이 리그 복구 근거를 덮음

심각도: **P1 — 정산 유실·진행 차단 가능**. 리그의 이전 pendingMatch와 보상 지급이 끝난 CLAIMED run을 로드한 뒤, 리그 입장보다 먼저 일반 탐험을 시작하면 ActiveRun만 새 기록으로 저장된다. 리그 입장에서 메모리 복구를 먼저 했어도 League 저장 전에 새 탐험을 시작하면 같은 문제가 생긴다. 다음 로드는 이전 pendingMatch와 새 run의 조합이 되어 기존 완료 경기의 점수·결산을 복구할 수 없다. 이는 기존 루프 복구 수정에서 다루지 않은 경계이며, 그 수정이 새로 만든 회귀라고 단정하지 않는다.

실제 `ManualExplorationApplicationLogic.StartRun`·`PreflightStartRun`·UoW와 저장본 reload를 실행하는 회귀에서 두 순서 모두 결산 유실 assertion이 실패했다. 새 run 생성 자체는 명시적 대역이다. 저장 실패 시험도 새 run 생성까지 진행하여 보존 순서가 잘못됐음을 확인했다.

`LeagueApplicationLogic.PreserveClaimedRunBeforeDispatch`를 추가하고 새 수동 탐험의 사전 검증과 외부 라이벌 조회 사이에서 호출한다. 현재 CLAIMED run에 연결된 pendingMatch는 기존 `SettleMatch`로 복구하고, 현재 runId의 미확인 결산을 `League` 키로 저장한 뒤 ActiveRun 교체를 허용한다. 이미 메모리에서 복구된 결산도 포함한다. 실패하면 새 run을 만들지 않고 완료 run과 dirty 결산을 유지한다. 네이티브 저장 결과가 불확실하면 기존 계정 차단·재접속 재로드 규칙을 따른다. 그 뒤 탐험 저장이 실패해도 먼저 보존한 결산은 유지된다.

보상 claim이나 리그 입장에 동기 저장을 붙인 것이 아니며, 보상 전체와 리그 전체를 한 트랜잭션으로 합치지 않았다. 무효 출정은 사전 검증에서 끝난다. AUTO·다른 진입 action의 새 수동 경기·이미 ACK한 결과는 재정산하거나 추가 저장하지 않는다.

## 검증

- 이번 변경 검토에서 로컬 Python 회귀 **8종 61개 메서드 통과**: 응답 6, 미니게임 투영 6, 미니게임 저장 6, 수동 claim 복구 5, 리그 입장/다음 출정 복구 13, 기존 리그 무결성 10, persistence architecture 10, 포기 경험치 5. 리그 13개에는 이번에 추가한 6개 메서드와 입력별 대조 사례가 포함된다.
- 같은 세션의 앞선 NPC 종결에서 NPC 5·판단 캐시 4·로그인 훅 11·bootstrap 재시도 6개가 통과했다. 해당 production·테스트 소스가 변하지 않아 이 **26개는 이전 실행 근거를 재사용**했다.
- 아키텍처 계약 검사 통과: scripts 542 / payloadOwners 13 / registeredScreens 30 / supportContracts 70.
- Maker Refresh → build → play → 서버 실행 → normal/build logs → stop 수행. 최종 빌드 **Error 0 / 기존 Warning 15**, 총 719 로그.
- Maker 서버 검사 **10개 통과**: 미니게임 공개 필드 2종, 내부 저장 문자열 차단, 포기 XP, 리그 준비 상태, 실제 보존 메서드의 저장 gate 실패 시 CLAIMED 유지, 단일 라운드 복구, 저장 cargo 점수, 재시도 중복 채점 방지, 원본 메모리 상태 복원. 최종 normal 로그 **Error 0 / Warning 0**. 실제 계정 상태를 잠시 사용하는 fixture는 외부 요청·계정 작업을 잠그고 저장 load gate를 닫았으며, 원래 payload·readiness·dirty 세대를 복원했다. 이 fixture의 DataStorage 호출은 0이다.
- 최초 Maker 스니펫의 projector 메서드명 오기(`ProjectActivity`)를 실제 `ProjectClientPendingActivity`로 정정했다. production 결함이 아니며 최종 검사는 깨끗한 로그에서 다시 완료했다.

실제 네트워크 timeout·프로세스 강제 종료·재접속, UI 클릭을 통한 전체 플레이는 이 검토에서 시험하지 않았다. 저장 성공/실패와 reload 조합은 로컬 대역 시험이며 Maker의 저장 gate 실패 검사와 구분한다. 기존 리그 입장/Run 생성의 2단계 장애 경계는 이 작업의 완료 범위에 포함하지 않는다.

## 문서와 다음 루프

이번 보완은 Architecture Guide, 부록 03·11·17·18, StateMachine Matrix와 현재 연속 검토 제어/상태에 반영했다. 이전 루프의 나머지 문서 변경은 구현과 일치하여 유지했다. 현재 소스 해시·실행 증거는 [검증 JSON](../../../../../Docs/Operations/ReviewEvidence/2026-09-13/unstaged_change_review_20260913.json), Maker 재현 스니펫은 [runtime fixture](../../../../../tools/msw/tests/maker/unstaged_change_review_runtime_20260913.lua)에 있다.

`UNSTAGED-REVIEW-20260913`과 `NPC-CMD-NORMALIZATION-20260913`은 새 관련 증거가 없으면 **건너뛴다**. 새 세션·모델 변경·문맥 축약·과거 인계문의 미완료 표현은 재개 사유가 아니다. 이 완료는 검토한 미커밋 변경 범위에 대한 판정이며 프로젝트 전체 무결성이나 출시 승인 판정은 아니다.
