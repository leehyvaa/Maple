# 승급·업적·코스메틱·탐험 계약 통일

2026-09-17 사용자 명시 요구에 따른 후속 구현이다. 앞선 `uncommitted_intent_review.md`의 성격 선택 보류·첫 탈출 보상 삭제 여부 판단은 당시 검토 기록으로 남기며 현재 계약은 이 문서와 최신 GDD를 따른다.

## 확정 계약과 구현

### 1. 승급 성격: 비교 후 선택, 닫기·강제종료는 이전 성격

승급은 이전 태그를 유지한 채 후보를 만든다. `PromotionPersonalityUILogic`은 수령 요청의 대원·요청 ID·화면 방문 및 실제 소유 화면(`MANAGEMENT`/`MEMBER_DETAIL`)을 고정해 성공 직후 비교 popup을 연다. `기존 유지`와 `새 성격 적용`은 기존 서버 선택 저장을 사용한다.

닫기/ESC/다른 화면 이동은 `CloseWithPrevious`로 이전 성격 유지 요청을 보내고 popup을 숨긴다. 루트가 화면 변경 이벤트보다 먼저 숨겨져도 저장 요청을 생략하지 않는다. 숨긴 뒤 오류/응답 유실은 같은 선택·operation ID로 최대 3회 재시도하며 다른 화면을 다시 열거나 갱신하지 않는다. 요청 중 후보를 바꾸거나 다음 승급으로 미확인 요청 소유권을 덮어쓰지 않는다. 이미 보낸 명시적 선택은 이탈 때문에 반대로 변경하지 않는다.

클라이언트 강제종료는 닫기 RPC를 보장하지 못하므로 `AccountMigrationLogic.CloseUnresolvedPromotionChoices`가 다음 로그인에서 남은 `PENDING` 후보를 이전 성격으로 종결한다. 태그·후보 상태를 `RESOLVED`/`appliedCandidate=false`로 저장하고 기존 bootstrap write batch에 함께 넣는다. 이 저장이 성공하기 전 계정 요청 준비 상태를 열지 않는 기존 로그인 경계를 사용한다. 이미 저장된 새 성격 선택은 보존한다. 일반 스냅샷 조회나 코스메틱 저장에서 후보를 종결하지 않는다.

### 2. 첫 정상 탈출: 임무 업적에서 기존 3종 중 1종 수령

`ACH_FIRST_NORMAL_ESCAPE`를 추가했다. `ObjectiveDefinitionData`의 `eligibilityKey`·`rewardChoicesJson`으로 계정 자격과 선택형 보상을 정의한다. 기존 후보 `skill_minor_heal`, `skill_guard`, `skill_precise_shot`는 유지한다. 일반 업적 48개에 이 업적이 추가돼 활성 업적은 49개다.

공통 정산의 `GRANT_RESOURCES`에서 `STANDARD`·`PARTY` 성공과 실제 정상 종료 상태(`FINISHED_PORT`, `FINISHED_CENTRAL_GATE`, `FINISHED_BOSS`)를 확인한 뒤 `Resources.objectiveEligibility.FIRST_NORMAL_ESCAPE`를 저장한다. 연습·패배·포기·비상탈출은 새 자격을 만들지 않는다. 패주한 파티에 남을 수 있는 `bossExitReady` 표시를 수령 자격으로 사용하지 않는다.

기존 미수령 `pendingRewards.firstNormalEscape=PENDING`은 같은 업적의 `COMPLETABLE`로 이어진다. 기존 `rewardClaims.FIRST_NORMAL_ESCAPE=true`는 `CLAIMED`로 투영해 재지급을 막는다. 이는 기능 삭제가 아니라 수령 위치 이전이다. 이전에 이미 받은 스킬석은 유지한다.

`QuestAchievementUILogic`의 기존 Reward 버튼이 업적 행 안에서 후보를 순환하며, Claim이 `RequestClaimObjectiveChoice`를 보낸다. 후보 ID와 아이템·수량은 서버가 검증한다. 지급 Inventory, 업적 CLAIMED/selectedChoiceId, Resources 자격·기존 수령 flag는 같은 UoW로 저장한다. 요청 중 후보 변경을 막고 완료 행은 서버가 확인한 선택을 표시한다. `모두 받기`는 선택 보상을 건너뛰며 임의 선택·별도 첫 탈출 popup을 만들지 않는다. 해당 RPC와 rate 행·dataset row-count manifest를 함께 등록했다. 이 프로젝트 OpenAPI에 별도의 가짜 REST 경로를 추가하지 않았다.

### 3. 외형: 코스메틱만 변경

`MaintenanceAppearanceLayoutLogic`은 후보 적용 버튼을 사용하지 않고 외형 저장 성공에만 화면 복귀를 수행한다. `CharacterDetailUILogic`의 legacy 성격 선택 버튼도 재선택 진입으로 쓰지 않는다. 기존 CharacterMeta의 외형 변경권 차감·외형 저장 UoW는 유지한다. 외형 저장은 성격 태그와 `PENDING`/`RESOLVED`/후보 없음 상태를 그대로 보존하며 성격을 추첨·적용·폐기하지 않는다.

### 4. 탐험: 획득 가방과 약탈·인계·정산 공통화

`ManualProgressionCargoSupportLogic`을 수동/자동 및 수동 탐험의 AI 파티가 공통 사용한다. 일반 몬스터의 `MATERIAL`도 기존 장비·스킬석·소모품·채집 재료와 함께 실제 가방에 적립한다. 재료를 최종 정산까지 미뤄 약탈에서 빠뜨리던 경로를 제거했다. 공개 가방·보상 요약·표시에서도 해당 아이템 종류를 지원한다.

자동 라이벌 전투는 복사된 run 안에서 양쪽 보상을 가방에 넣고 실제 `BuildRivalPlunderPlan`/`ApplyRivalPlunderPlan`을 호출한다. 수동 NPC 간 충돌도 동일한 약탈 계획/이전으로 바꿨다. 패배 처리나 화물 생성이 실패하면 해당 사본을 성공 상태로 공개하지 않는다. 가방 수량은 승자/패자 사이에서 보존하고 원래 drop 영수증을 남겨 이미 빼앗긴 물건을 재생성하지 않는다. 탐험 전부터 보유하던 계정 Inventory는 약탈하지 않는다.

수동 AI의 몬스터 보상은 실제 공유 전투·드롭 기록 경로를 사용한다. 미니게임도 동일한 `ResolveAutoMiniGame`/결정론적 점수 경로로 통일하며 이벤트 실패를 무시하거나 후속 전투를 건너뛰지 않는다. 공유 노드 처리에서 이미 확정한 NPC 패배·HP 복구·밀려남을 후행 자동 처리에서 무조건 패주로 덮어쓰지 않는다. 화면 밖 NPC 간 라이벌 전투의 기존 결정론적 승패 proxy 정책은 유지하며, 그 뒤의 가방·약탈·패배 도메인을 공유한다.

`carriedRewardsMaterializedVersion=1`은 재료를 포함한 공통 가방 전환 표식이다. 기존 live 표식만 있는 저장도 `EnsureCarriedRewardsCurrent`로 보충한다. 수동 명령 재개와 미정산 수령, 자동 LOAD/명령 복구는 같은 전환 함수를 사용한다. 가방 규칙이 없는 더 오래된 Run은 이 전환 대상이 아니다. 자동 결과 생성은 전 파티 보상 보충 뒤 완료 표식을 남기고, 최종 정산은 실제 남은 가방과 보존율을 사용한다. 수동 인계도 같은 가방을 이어받는다.

## 구 저장 복구의 안전 경계

이미 완료된 정산을 재지급하거나 과거 약탈 계획을 추측해 재분배하지 않는다. 정상 drop 영수증이 있는 과거 약탈은 가방을 다시 채우더라도 빼앗긴 수량이 살아나지 않는다.

다만 구 저장의 schema 2 약탈 outcome에는 특정 진행 아이템의 손실이 있는데 원래 drop 영수증이 빠져 있고, 복구 시 그 아이템이 다시 생기는 경우에는 정확한 과거 가방을 증명할 수 없다. 이 경우 `AUTO_CARGO_LEGACY_PLUNDER_AMBIGUOUS`로 원본을 보존하며 복구를 거절한다. 모든 구버전 약탈을 일괄 차단하는 것은 아니며 자원만 약탈한 구 기록도 정상 통과한다. 실제 운영 계정에 해당 비정상 저장이 존재하는지는 이번 호스트 검증 대상이 아니다.

## 검증

| 관련 회귀 파일 | 현재 직접 실행 결과 |
|---|---|
| promotion_personality_popup_regression.py | 18/18 PASS: actual handler·ESC 경로, 닫기/이탈 KEEP, 숨김 재시도, 상세 진입, 소유 화면 변경, 명시적 선택 보존 |
| promotion_close_recovery_regression.py | 5/5 PASS: 실제 migration/DBManager/batch 경계, 저장 실패·codec 거절·ACK 유실, 확정 선택·외형 보존 |
| character_meta_wallet_receipt_regression.py | 6/6 PASS: 기존 중복 차감/재적용 보호와 코스메틱의 성격 불변 |
| promotion_personality_retry_regression.py | 4/4 PASS: 완료 선택 재전송과 후속 승급 보호 |
| first_escape_objective_regression.py | 9/9 PASS: inline UI→auth RPC→실제 ledger/UoW, 후보·요청 소유권·기존 권리·원자 실패/재시도·공통 정산 자격 |
| cargo_plunder_parity_regression.py | 9/9 PASS: 실제 약탈 계획/이전, 양측 가방·재료·수량 보존, 실패 복원, 구 표식 보충과 손실 재생성 방지 |
| live_auto_bag_rewards_regression.py | 10/10 PASS: 실제 live/저장/응답 경계, 직접 수령·인계·재접속·최종 가방 보존 |
| minigame_persistence_regression.py / manual_command_response_regression.py | 6/6 + 12/12 PASS: 구형 Run 호환·저장 장애·명령 응답 경계 |
| npc_command_normalization_regression.py / ui_review_regression.py | 5/5 + 72개 체크 PASS: 새 공통 메서드의 실제 로딩을 보완하고 기존 명령·부분 수령·실패 rollback assertion 보존 |

전체 등록 호스트 실행 결과: **78/78 PASS, 실패 0, 종료 코드 0**. 기존 75개에 새 회귀 3개를 더한 등록 파일 전체를 `node tools/msw/tests/run_architecture_review.cjs`로 실행했다. Maker 전용 5개는 미실행이다. 첫 실행 `host-final.log`의 74/78 뒤 구형 Run의 화물 전환 호출 경계와 테스트의 누락된 실제 공통 메서드 로딩을 보완했으며, 수정 후 단일 전체 재실행 `host-final-2.log`에서 78/78을 확인했다(실행 세션 `48911`, 완료 출력 `71c9dd`). 개별 재실행을 합산한 전체 통과 수치가 아니다.

최종 `git diff --check` 통과, HEAD `df611da6660e0135847a915916de15da0ebb17e6` 유지, index 비어 있음을 확인했다. 검증 뒤 추가 소스·데이터·테스트 변경은 없으며 이 결과 기록만 갱신했다.

호스트 검증은 실제 작성된 메서드를 실행하되 네이티브 Entity/JSON/저장 서비스·완료 전투/미니게임 입력 등 명시적인 port를 사용한다. 업적의 `CurrentChoice`/`Preview`/`ClaimRow`와 실제 요청/정산 경로를 실행했지만 `FilterRows` 전체는 기존 하네스의 한 줄 중첩 제어문 변환 한계 때문에 렌더링 port로 대체했다. Maker 빌드·실제 기기 UI/강제종료·운영 저장소·다중 서버 검증을 수행했다고 주장하지 않는다.

## 작업 보존

- 시작 HEAD `df611da6660e0135847a915916de15da0ebb17e6`, branch `feature/ui4`; 커밋·스테이징·reset·clean·stash는 하지 않았다.
- 시작 138개 변경 경로의 백업은 시스템 임시 `de-contract-unification-20260917-rlgj65b8`의 `baseline.zip/json/patch`에 있다. 최종 호스트 로그도 같은 폴더에 보존한다.
- 작업 중 별도 세션의 탐험 기록·UI 배치 변경이 나타났다. 해당 journal·builder·`.ui` 변경을 되돌리지 않았으며 이번 게임 계약 구현으로 집계하지 않는다.
- active GDD 02/03/06/07/09/10/12/16/17/18, 메인 GDD, Architecture Guide, StateMachine Matrix, 데이터 편집 안내를 현재 계약으로 맞췄다. 과거 검토 보고서는 삭제하지 않고 후속 확정으로 대체됐음을 명시했다.
