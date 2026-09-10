> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GDD_Appendices/02_DB_Table_Spec.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 저장 구조 확장과 향후 소프트 리셋 준비

최초 작성 2026-09-08, 현재 저장 계약은 feature/ui `5f2e88ed` 기준으로 갱신했다. 아래 날짜가 명시된 검증 결과는 당시 기록이다. 이 변경은 저장 구조 보강이며 리셋 실행·메일 환급·초회 이벤트 재충전 기능을 추가하거나 실행하지 않는다.

## 1. 현재 저장 계약

- 기존 ProfileCode UserDataStorage의 13개 도메인 키를 유지한다. PlayerCore만 schema 1 → 2로 이관한다.
- `PlayerCore.resetEpoch`는 현재 0이다. 계정 식별자·영구 결제 정보와 진행도를 구분할 기준이며 이를 증가시키는 실행 경로는 없다.
- `paidCrystalLedger`는 schema 1이다. `receiptCount`, `totalBaseQuantity`, `totalBonusQuantity`, `totalGrantedQuantity`에 구매 당시 확정된 수량을 누적한다. 초회 2배의 추가 지급량도 bonus/total에 포함된다. 무료 보상·현재 잔액·재지급 보상은 이 구매 누계에 합산하지 않는다.
- `benefitEpoch`와 `firstPurchaseClaims["product:" .. productId]`는 상품별 초회 수령 상태다. 현재 epoch는 0이며 영구 영수증과 독립적이다. 향후 이벤트를 다시 열더라도 이전 영수증을 삭제해서는 안 된다.
- 신규 영수증은 `PaidCrystalV1:*` 건별 키로 영구 보존한다. 일반 autosave 목록과 `Resources.appliedOps` 정리 대상에 넣지 않는다. 건당 4,000 bytes, 키 100 bytes를 넘으면 저장 전에 거부한다.
- 영수증은 원래 `purchaseId`, `productId`, `ownerProfileCode`, `baseQuantity`, `bonusQuantity`, `grantedQuantity`, `firstPurchaseBonus`, `purchasedAtUtcMs`, `benefitEpoch`, `resetEpoch`를 보관한다. `purchasedAtUtcMs`는 플랫폼 주문 시간이 아니라 서버 지급 처리 시각이다(현재 콜백은 주문 시각을 제공하지 않음).
- 키는 V1 해시 두 개와 원본 ID 길이를 이용한 조회 인덱스다. 권위는 원본 ID/소유자/상품이 일치하는 영수증이며 해시가 충돌하거나 데이터가 손상되면 덮어쓰기·재지급 없이 거부한다. 키 생성 V1을 변경하거나 ID를 재사용하지 않는다.
- 빈 map도 MSW JSON에 저장할 수 있도록 `firstPurchaseClaims`와 `legacyReceipts`에 `schemaVersion=1` 표식을 둔다. 상품/영수증 키는 `product:`/`receipt:` 접두사를 사용해 메타데이터와 충돌하지 않는다.

## 2. 이전 계정 이관

`PaidCrystalLedgerLogic.MigrateCore`는 **Resources 마이그레이션/원장 정리 전에** 남아 있는 `worldshop-crystal:*` 영수증과 `worldshop-first:*` 표식을 읽는다. 영수증은 `PlayerCore.paidCrystalLedger.legacyReceipts`의 고정 보관분으로 복사한다. 신규 구매는 이 보관분을 늘리지 않는다. 알려지지 않은 기존 필드는 보존하며 같은 migration을 다시 실행해도 누계를 중복 합산하지 않는다.

이전 영수증의 수량이 손상되면 현재 상품 CSV로 추측하지 않고 로드를 중단한다. 새로 생성되는 계정은 `coverage=COMPLETE`, 기존 schema 1 계정은 `coverage=LEGACY_PARTIAL`이다. 기존 데이터에서는 과거 정리 과정으로 삭제된 영수증이 있는지 증명할 수 없기 때문이다. `LEGACY_PARTIAL`의 합계는 **확인 가능한 금액의 합계**이며 전체 과금액이라고 간주하면 안 된다. 이미 사라진 ID의 과거 중복 콜백도 현재 DB만으로는 판별할 수 없다. 출시 전/리셋 전 플랫폼 결제 로그와 대사해 누락된 증거를 복구하는 별도 운영 절차가 필요하다. 완전성 표식을 임의로 COMPLETE로 바꾸지 않는다.

PlayerCore의 64KiB 경고/128KiB 상한은 이전 30KiB 재화 원장에서 확장된 영수증 보관분을 수용하기 위한 한도다. 새 구매 이력은 별도 키로 증가하므로 PlayerCore에 전체 신규 이력을 모으지 않는다. 전체 영수증 내보내기는 같은 UserDataStorage의 키 목록에서 `PaidCrystalV1:*`를 수집하고 고정 legacy 보관분을 함께 합산한다. 자동 내보내기 도구는 이번 범위에 포함하지 않았다.

## 3. 저장·실패 처리

1. 로그인은 decode → 이전 결제 증거 보존 → domain migration → 모든 도메인 hydrate/의미 검증 → 최종 codec 인코딩 → 크기/20-key 제한 확인 → 변경 키의 단일 트랜잭션 순서다. 하나라도 실패하면 bootstrap 쓰기를 하지 않는다.
2. 일반 저장도 실제 payload의 스키마와 도메인 검증을 통과해야 한다. 일부 도메인의 `validate=false`라도 schemaVersion 일치는 필수다.
3. 구매 콜백은 RPC·월정액 타이머와 동일한 `RunAccountOperation` 경계 안에서 실행하고 영구 영수증을 먼저 조회한다. 첫 결제 성공은 Resources·PlayerCore·영수증의 3-key 트랜잭션으로 확정한다. 모든 키가 확인돼야 성공 ACK를 반환한다.
4. `WriteInProgress`는 실제 저장을, `OperationInProgress`는 외부 대기·UoW 종료까지의 계정 업무를 보호한다. 업무 중 autosave는 건너뛴다. hydrate의 LoadComplete/LoadSucceeded와 외부 요청의 RequestReady를 구분하고, 복구 저장·로그인 훅 이후에만 RequestReady를 연다. 종료 시 Closing으로 신규 작업을 막고 `FlushOnLeave`가 진행 중 작업을 최대 30초 기다린 뒤 dirty 집합을 재수집해 저장한다. timeout/실패는 기록한다. 서버 세션 내부 직렬화이며 분산 lease/CAS나 강제 종료의 저장 보장은 아니다.
5. 원자 저장의 오류·누락 ACK·예외는 저장 여부가 불확실할 수 있다. `BlockUnsafeSaves`가 LoadComplete/LoadSucceeded를 내리고 자동 저장을 중단한다. 게시 월드에서는 접속을 종료하고, 재접속 로드 후 영구 영수증으로 재처리 여부를 결정한다. 오래된 메모리 rollback 상태를 다시 저장하지 않는다.

## 4. 새 데이터 추가 시

- 아이템·스탯·저장 키·codec alias ID를 삭제 후 다른 의미로 재사용하지 않는다. 새 필드 기본값은 과거 데이터 migration에 명시하고, 캐릭터의 외형·성격·고유특성처럼 기존 값은 복사해 유지한다.
- 실제 스키마 변경은 component validator와 registry schemaVersion, 순차 migration, 구형/현재형/미래형/손상형 fixture를 함께 갱신한다. 미래 버전은 다운그레이드하지 않는다.
- 기존 TEXT_KEYS_3 alias 사전은 fingerprint가 저장 데이터에 들어가므로 기존 사전을 고치면 과거 payload 해독이 실패한다. 새 필드는 원래 키로 저장하거나, 필요 시 새 codec ID와 과거 decoder를 함께 추가한다.
- `PersistenceDomainData.lifecyclePolicy` 누락/오타는 등록 실패다. 이 분류는 검토 계약이며 리셋 실행 명령이 아니다.

| 현재 도메인 | 정책 | 향후 처리 시 주의 |
|---|---|---|
| PlayerCore | PRESERVE | 계정 식별자·영구 결제 누계/증거 보존 |
| Characters | SELECTIVE | characterId·외형·성격·고유특성 보존; 성장·스킬·능력치 변환은 별도 규칙 필요 |
| Resources | SELECTIVE | 재화 외 설정·권리·진행 정보가 섞여 있으므로 통째 삭제 금지 |
| Inventory | RESET | 장비 참조를 가진 Characters/진행 중 선택 상태도 함께 처리해야 함 |
| PendingJobs | SELECTIVE | `lifecycle.instructors`와 관련 교관 메타데이터 보존; 작업/배치 상태 별도 처리 |
| ActiveRun / GameplayFactOutbox | DRAIN | 진행/보상/전달 중 작업을 먼저 종료 또는 정산 |
| Squads / RunHistory / QuestProgress / AchievementProgress / GeneralMail / League | REVIEW | 정책 확정 전 자동 삭제 불가 |

## 5. 실제 리셋을 구현할 때 남은 작업

현재는 계정/도메인/이력 구분만 준비했다. 전체 계정·오프라인 계정 적용, 점검 중 쓰기 차단, 리셋 ID별 진행 원장, 실행 전 원본 백업과 복구 리허설, 변환 dry-run/참조 검증, 중단 후 재개, 우편 재지급의 중복 방지는 별도 구현해야 한다. 현재 마이그레이션에 별도 영구 백업 생성기는 없다.

사용자가 제시한 잠재력 상한 90·어빌 총합 50 재분배·성장/스킬 초기화·외형/성격/고유특성/교관 보존은 향후 변환 규칙으로 적용한다. 새 스탯이 생겼을 때 분배 대상도 명시해야 한다. 과금 환급은 잔액 대신 검증된 누적 **실지급량**을 기준으로 계산하고, 환급 우편은 다시 과금 누계에 더하지 않는다.

계정의 13개 키만 대상으로 삼으면 충분하지 않다. `TransferMarketStorageLogic`의 이적시장 보관·정산, `SharedEndgameStorageLogic`의 별도 개인/공용 스냅샷, `PersonalMailDeliveryLogic`의 배송 큐와 `GlobalMailCampaignLogic`의 전역 우편도 점검 대상으로 포함한다. 이전 우편/진행 작업이 리셋 뒤 재화를 되살리지 않도록 구 epoch의 보상 전달 정책을 먼저 확정해야 한다.

## 6. 검증 방법

- 정적 계약: `node tools/msw/audit_worldshop_entitlement_adapter.cjs`.
- Maker 서버의 `_PersistenceEvolutionFixtureLogic:Run()`은 실제 domain/codec/migration을 합성 데이터로 검증한다. 결제/계정 저장 API는 호출하지 않는다.
- `_PersistenceEvolutionFixtureLogic:RunBootstrapFailureCases(owner)`는 실제 bootstrap/validator를 가짜 storage에 연결해 잘못된 payload와 용량 초과가 쓰기 0회로 끝나는지 검사한다. 테스트 동안 계정 저장 gate를 내리고 원본 payload를 복구한다. 실제 플랫폼 결제·네트워크 timeout 시험은 아니다.
- 모든 `maker_execute_script` 뒤 normal 로그에서 각 scenario의 `passed=true`와 DONE의 `failed=0`을 확인한다. `INVALID_CORE`에서는 의도한 `DE-PERSIST PAYLOAD_INVALID` 한 건을 별도로 구분한다.

2026-09-08 Maker 검증: domain/codec/migration 11건과 bootstrap 실패 주입 2건, 총 13건 통과. `TRIM_THEN_REPLAY`, `LEGACY_ONCE_AND_PARTIAL`, `UNKNOWN_FIELD_ROUNDTRIP`, `INVALID_CORE_ZERO_WRITES`, `OVERSIZE_CORE_ZERO_WRITES` 모두 `passed=true`를 기록했다. 실패 주입 후 `loadedAfter=true`를 확인했다. 정상 재접속은 `BOOTSTRAP_VALIDATED domains=13`, `BOOTSTRAP_WRITES transacts=0`, `LOAD_OK keys=13`으로 반복 migration 쓰기가 없음을 확인했다. Maker build Error 0, 기존 Warning 15. 전체 `audit_release.cjs`는 전투/UI/현지화 및 기타 별도 감사 항목 실패로 전체 통과 상태가 아니다.
