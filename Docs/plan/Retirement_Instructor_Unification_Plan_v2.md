# 은퇴 = 교관 전환 고정 + 시설 포인트 도입 구현 계획서 v2

> 작성일: 2026-09-22  
> 상태: **기존 계획 검토 완료 / 구현 전 보강판**  
> 기준: `Retirement_Instructor_Unification_Plan.md` + 2026-09-22 현재 `C:\DungeonExplorers` 실제 코드 READ ONLY 대조  
> 원칙: 기존 기능을 불필요하게 재설계하지 않고, **단일 은퇴 계약·원자성·멱등성·레거시 저장 호환성**만 확실하게 보강한다.

---

## 0. 결론

기존 계획의 제품 방향은 유지한다.

1. 은퇴는 항상 교관 전환이다.
2. FACILITY / CURRENCY / RECORD 보상 선택은 제거한다.
3. 모든 정상 은퇴는 교관 생성과 동시에 시설 포인트를 지급한다.
4. 시설 포인트는 치료소·스카우트의 5→6 업그레이드부터 소모한다.
5. 교관 상세에서 원본 은퇴 대원의 공적 기록으로 진입할 수 있게 한다.
6. 정비하기 대원 목록의 `RETIRED` 필터는 제거한다.

다만 기존 계획 그대로 구현하면 안 되는 부분이 있다. 이번 v2에서 다음을 수정한다.

- **필수 수정 A — 카탈로그 로더 누락:** `LifecycleFacilityData.csv`에 `facilityPointCost` 열만 추가하면 현재 런타임은 값을 읽지 않는다. `CharacterProgressionRepositoryLogic:LoadLifecycleFacilityCatalog` 파싱·검증을 반드시 함께 수정한다.
- **필수 수정 B — 중복 스냅샷 필드 제거:** `BuildScoutJson`은 이미 `lifecycle` 전체를 복사하므로 `retirementContributions.totalPoints`가 클라이언트에 전달된다. 별도 최상위 `facilityPoints` 필드는 추가하지 않는다.
- **필수 수정 C — 시설 포인트 별도 멱등 영수증 제거:** 업그레이드 포인트 차감에 별도의 `appliedOps["facility-upgrade-points:..."]`를 만들지 않는다. 기존 시설 레벨 + `clientActionId` + PendingJobs/Resources UoW를 단일 멱등 경계로 사용한다.
- **필수 수정 D — 기존 대기 은퇴 작업 마이그레이션:** 과거 FACILITY/CURRENCY/RECORD 은퇴 작업은 전승 스킬을 저장하지 않았을 수 있다. 이를 새 교관 계약으로 바로 claim하면 빈 전승 스킬 교관이 생길 수 있으므로 active legacy RETIRE job을 명시적으로 정리한다.
- **필수 수정 E — 구 클라이언트 RPC 호환:** 새 UI가 더 이상 `RequestStartRetirementWithReward`를 쓰지 않더라도 RPC를 즉시 삭제하지 않는다. 전환 기간 동안 호환 shim으로 남겨 구 클라이언트가 구 보상을 생성하지 못하게 한다.
- **필수 수정 F — 저장본 의미 명시:** 기존 `retirementContributions.totalPoints` 값은 새 시설 포인트의 시작 잔액으로 **1:1 승계**한다. 기존 `facilityClaims/currencyClaims/recordClaims`는 역사 데이터로 남기되 새로 증가시키지 않는다.
- **필수 수정 G — stale UI history 정규화:** 저장된 화면 이력에 `galleryFilter="RETIRED"`가 남아 있어도 새 UI에서는 `ALL`로 복원한다.
- **필수 수정 H — 오류 시 무지급 보장:** 은퇴 포인트 룰을 읽지 못하면 0포인트로 조용히 은퇴시키지 않는다. 보상 계산 실패를 claim 실패로 처리하고 UoW 전체를 롤백한다.

---

# 1. 구현 계약

## 1-1. 최종 은퇴 계약

정상적인 신규 은퇴는 항상 아래 한 가지 결과만 가진다.

```text
RETIRE
  -> 전승 스킬 1개 필수 검증
  -> 은퇴 시점 공적 기록 스냅샷 보존
  -> 기존 소대/장비 연결 해제
  -> 교관 1명 생성
  -> 시설 포인트 1회 지급
  -> 활성 대원 목록에서 제거
  -> CHARACTER_RETIRE fact 1회 기록
```

신규 은퇴에서는 다음이 존재하지 않는다.

```text
FACILITY 보상 선택
CURRENCY 보상 선택
RECORD 보상 선택
은퇴 재화 번들
은퇴 결과 종류 순환 UI
retirementRecords 신규 쓰기
facilityClaims/currencyClaims/recordClaims 신규 증가
```

`retiredCareers`는 보상 종류가 아니라 **모든 은퇴의 공적 기록 아카이브**이므로 유지한다.

---

## 1-2. 시설 포인트 단일 진실 원천

저장 필드 이름은 바꾸지 않는다.

```text
lifecycle.retirementContributions.totalPoints
```

코드·UI·문서상의 표시명만 **시설 포인트**로 통일한다.

정책:

- 기존 저장본의 `totalPoints`는 새 시설 포인트 잔액으로 1:1 승계한다.
- 새 별도 wallet key를 만들지 않는다.
- 새 최상위 snapshot 필드도 만들지 않는다.
- 서버 권위 값은 언제나 `lifecycle.retirementContributions.totalPoints` 하나다.
- 정규화 시 음수·비정수·비숫자 값이 소비 가능한 재화가 되지 않도록 비음수 정수로 방어한다.

---

## 1-3. 업그레이드 비용 계약

`LifecycleFacilityData.csv`의 **현재 레벨 row가 다음 레벨 비용을 뜻한다.**

따라서:

```text
row level=1 -> 1→2 비용
...
row level=5 -> 5→6 비용
...
row level=9 -> 9→10 비용
row level=10 -> 최대 레벨, 실제 업그레이드 없음
```

시설 포인트 비용 초안:

| 현재→다음 | 1→2 | 2→3 | 3→4 | 4→5 | 5→6 | 6→7 | 7→8 | 8→9 | 9→10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 시설 포인트 | 0 | 0 | 0 | 0 | 30 | 45 | 65 | 90 | 120 |

합계 350은 **밸런스 초안**이며 구현 완료 기준값이 아니다. 실제 은퇴 빈도와 성장 점수 분포를 `tools/msw/balance`로 측정한 뒤 조정 가능해야 한다.

---

# 2. 구현 전 가드

현재 프로젝트는 다른 작업의 수정이 존재할 수 있으므로 다음 순서가 필수다.

1. `git status --short` 저장.
2. 아래 대상 파일별 `git diff -- <file>` 저장.
3. 계획서의 과거 라인 번호로 패치하지 않고 **메서드/심볼 이름으로 다시 탐색**한다.
4. 다른 세션이 수정한 코드가 있으면 덮어쓰지 않는다.
5. UI는 raw JSON 수작업 편집보다 기존 UIBuilder/patch builder 경로를 사용한다.
6. 구현 중 git commit은 사용자가 별도로 요청하지 않는 한 하지 않는다.

핵심 대상:

- `CharacterLifecycleCatalogLogic.mlua`
- `CharacterProgressionRepositoryLogic.mlua`
- `FacilityTrainingPolicyLogic.mlua`
- `FacilityJobDomainLogic.mlua`
- `FacilityStatePolicyLogic.mlua`
- `FacilityStateDomainLogic.mlua`
- `PendingJobSupportLogic.mlua`
- `PendingJobComponent.mlua`
- `FacilityJobApplicationLogic.mlua`
- `GameRequestBridgeFacilityLogic.mlua`
- `FacilityScoutPolicyLogic.mlua`
- `PlayerClientSnapshotProjectorLogic.mlua` — **확인만 하고 facilityPoints 중복 필드 추가 금지**
- `FacilityManagementLifecycleSupportLogic.mlua`
- `FacilityClinicUILogic.mlua`
- `SkillChoiceUILogic.mlua`
- `MaintenanceDetailLayoutLogic.mlua`
- `MaintenanceInstructorLayoutLogic.mlua`
- `ExpeditionMaintenanceRosterPolicyLogic.mlua`
- `UIScreenHistoryStateLogic.mlua`
- 관련 CSV / locale / UI builder / 회귀 테스트

---

# 3. Phase 1 — 데이터와 로더를 먼저 맞춘다

## 3-1. `RetirementRewardRuleData.csv`

4행을 1행으로 축소한다.

```csv
rewardKind,sortOrder,isDefault,payoutMode,resultField,minimumReward,scoreDivisor,tokenMinimum,tokenScoreDivisor,lowOreMinimum,lowOrePromotionOffset,highOreMinimum,highOrePromotionOffset,rarePromotionThreshold,rareResourceAmount,enabled
INSTRUCTOR,1,true,SCORE_DIVISION,facilityPoints,10,20,0,0,0,0,0,0,0,0,true
```

의미:

```text
growthScore = 기존 성장 점수 공식 그대로
facilityPoints = max(10, floor(growthScore / 20))
```

`CharacterLifecycleCatalogLogic:LoadRetirementRewardRules`의 `requiredKinds`는 `INSTRUCTOR` 하나로 축소한다.

파서는 이번 작업에서 과도하게 재설계하지 않는다. `CURRENCY_BUNDLE` 파싱 지원이 내부에 남아 있더라도 데이터·UI·신규 서버 경로에서 더 이상 사용되지 않으면 기능 계약은 이미 단일화된다. 완전한 dead-code 삭제는 최종 cleanup 단계에서 참조 0을 확인한 뒤 수행한다.

## 3-2. `DataSetManifestData.csv`

```text
RetirementRewardRuleData minRows: 4 -> 1
```

## 3-3. `LifecycleFacilityData.csv`

맨 뒤에 열을 추가한다.

```text
facilityPointCost
```

값:

```text
Lv1  0
Lv2  0
Lv3  0
Lv4  0
Lv5  30
Lv6  45
Lv7  65
Lv8  90
Lv9  120
Lv10 0
```

## 3-4. **누락되면 안 되는 로더 수정**

`CharacterProgressionRepositoryLogic:LoadLifecycleFacilityCatalog`에 반드시 추가한다.

```text
entry.facilityPointCost = tonumber(GetCell(..., "facilityPointCost"))
```

검증:

- nil 금지
- 0 이상
- 정수
- 모든 10개 row에 값 존재

이 작업 없이 CSV만 바꾸는 구현은 실패로 판정한다.

## 3-5. 로더 회귀

최소 검증:

- 정상 10행 로드 성공
- level 5 `facilityPointCost == 30`
- level 9 `facilityPointCost == 120`
- 누락/음수/비정수 값 로드 실패
- 기존 scout/clinic 비용 필드 값 불변

---

# 4. Phase 2 — 저장 상태 v5 마이그레이션과 레거시 은퇴 작업 정리

이 단계는 **실서비스 저장본이 하나라도 존재할 가능성이 있으면 필수**다.

현재 구 계약에서는 FACILITY/CURRENCY/RECORD 은퇴 작업을 시작할 때 전승 스킬을 선택하지 않아도 되었으므로 다음 형태가 저장되어 있을 수 있다.

```text
job.kind = RETIRE
job.state = READY
job.retirementRewardKind = CURRENCY/FACILITY/RECORD
job.legacySkillId = ""
```

새 계약에서 이런 작업을 그대로 claim하면 안 된다.

## 4-1. lifecycle schemaVersion 4 → 5

`FacilityStatePolicyLogic:CreateState/NormalizeState`의 lifecycle schema를 5로 올린다.

`PendingJobComponent:EnsureLifecycle`의 저장 마이그레이션 조건도 새 버전에 맞춘다.

```text
oldVersion < 5 -> normalize 후 dataVersion 증가 + payload 저장
```

## 4-2. active legacy RETIRE job 정리

v4→v5 정규화에서 `RUNNING` 또는 `READY` RETIRE 작업 중 아래 하나라도 해당하면 **obsolete job으로 취소**한다.

```text
retirementRewardKind == FACILITY/CURRENCY/RECORD
또는
legacySkillId == ""
```

이 프로젝트의 현재 RETIRE job은 duration 0, goldCost 0, item cost 없음, refundRate 1.0이므로 아직 claim되지 않은 작업을 취소해도 재화 손실이 없다.

규칙:

- `CLAIMED` 과거 job은 절대 다시 계산하지 않는다.
- `CANCELLED` 과거 job도 그대로 둔다.
- 이미 `INSTRUCTOR` + 유효 `legacySkillId`를 가진 READY job은 새 계약에서 계속 claim 가능하다.
- 취소된 legacy job의 활성 대원은 아직 roster에서 제거되지 않았으므로 새 UI에서 전승 스킬을 선택해 다시 은퇴할 수 있다.
- migration 로그에 jobId와 사유만 남긴다. 보상이나 임의 스킬을 자동 선택하지 않는다.

## 4-3. 기존 포인트·기록 승계

마이그레이션은 다음 데이터를 삭제하지 않는다.

```text
retirementContributions.totalPoints
retirementRecords
retirementRewardTotals.facilityClaims
retirementRewardTotals.currencyClaims
retirementRewardTotals.recordClaims
이미 생성된 instructors
```

`totalPoints`는 시설 포인트 잔액으로 1:1 승계한다.

`retirementRecords`는 `ReconcileRetiredCareers`의 구 저장본 이관 입력으로 계속 읽을 수 있어야 한다.

---

# 5. Phase 3 — 신규 은퇴 시작 계약 단일화

## 5-1. 신규 공식 API

공식 신규 경로는 이것 하나다.

```text
RequestStartRetirement(characterId, legacySkillId, clientActionId)
 -> FacilityJobApplicationLogic:StartRetirement
 -> PendingJobComponent:StartRetirementJob
 -> PendingJobSupportLogic:SupportStartRetirementJob
```

신규 내부 시그니처에서는 `retirementRewardKind`를 제거한다.

## 5-2. 전승 스킬은 항상 필수

`SupportStartRetirementJob`은 항상:

```text
BuildRetirementCandidate(character, legacySkillId)
```

를 수행한다.

실패 코드 예:

```text
LEGACY_SKILL_REQUIRED
LEGACY_TOP_GRADE_FORBIDDEN
LEGACY_SKILL_NOT_OWNED
LEGACY_SKILL_INVALID
```

검증이 성공한 뒤에만 RETIRE job을 만든다.

## 5-3. 전환 기간용 태그

v5 마이그레이션과 구 저장본 식별을 위해 첫 배포에서는 신규 job에 내부적으로 다음 값을 유지해도 된다.

```text
job.retirementRewardKind = "INSTRUCTOR"
```

이 값은 더 이상 **사용자 선택값이 아니라 호환성 태그**다.

legacy active job이 존재하지 않음을 검증한 뒤 최종 cleanup에서 필드 자체를 제거할 수 있다.

## 5-4. 구 RPC compatibility shim

`RequestStartRetirementWithReward`와 `StartRetirementWithReward`는 새 UI에서 사용하지 않지만 첫 배포에서 즉시 삭제하지 않는다.

전환 동작:

```text
rewardKind == INSTRUCTOR
    -> StartRetirement로 위임
rewardKind == FACILITY/CURRENCY/RECORD/기타
    -> ok=false, code=RETIREMENT_RULE_CHANGED, mutated=false
```

절대로 구 rewardKind를 실제 보상으로 지급하지 않는다.

구 클라이언트가 더 이상 존재하지 않거나 개발 빌드라 호환 창이 필요 없다는 것이 확인된 뒤 shim을 삭제한다.

---

# 6. Phase 4 — 은퇴 claim = 교관 + 시설 포인트

## 6-1. 보상 계산을 파괴적 변경보다 먼저 한다

`ClaimJob_HandleRetire` 진입 직후 먼저 단일 보상 룰을 검증·계산한다.

권장 결과:

```text
{
  ok = true,
  schemaVersion = 1,
  kind = "INSTRUCTOR",
  growthScore = ...,
  facilityPoints = ...
}
```

룰 누락/파싱 실패 시:

```text
ok=false
code=RETIREMENT_REWARD_RULE_MISSING
```

으로 claim을 중단한다.

**0포인트로 조용히 진행하지 않는다.**

## 6-2. 정상 claim 순서

보상 계산 성공 이후:

1. 최소 roster 인원 재검증.
2. 기존 교관 배정 해제.
3. 캐릭터의 run/instructor/loyalty/favorability 정리.
4. `INST_<characterId>` 교관 생성.
5. `retirementContributions.totalPoints += reward.facilityPoints`.
6. `retirementRewardTotals.instructorClaims += 1`.
7. `job.result = reward`.
8. `state.retired[characterId] = true`.
9. active characters에서 제거.
10. 기존 Claim UoW 안에서 소대·장비 해제, retirement snapshot reconciliation, objective fact stage까지 성공한 뒤 commit.

중간 어느 단계라도 실패하면 PendingJobs/Characters/Squads/Inventory/Resources/Outbox 전체가 이전 상태로 돌아가야 한다.

## 6-3. 제거되는 신규 분기

신규 claim에서 제거:

```text
FACILITY branch
CURRENCY branch
RECORD branch
walletReward 생성/지급
retirementRecords 신규 쓰기
facilityClaims/currencyClaims/recordClaims 증가
```

## 6-4. `SupportApplyRetirementCleanup`

신규 v5 RETIRE job에는 wallet reward가 존재하지 않으므로 `grantWalletReward`와 `AddWalletOnce("retirement-reward:...")` 경로는 제거한다.

단, 이 삭제는 **Phase 2의 legacy active job 정리가 먼저 보장된 뒤** 수행한다.

## 6-5. 레거시 카운터 정규화

신규 `CreateState`는 다음만 새로 만들면 된다.

```text
retirementRewardTotals = {
  schemaVersion = 1,
  instructorClaims = 0
}
```

그러나 `NormalizeState`는 기존 저장본의 아래 필드를 강제로 nil 처리하지 않는다.

```text
facilityClaims
currencyClaims
recordClaims
```

역사 데이터는 비파괴 유지한다.

---

# 7. Phase 5 — 시설 포인트 소비를 기존 UoW에 통합

## 7-1. 서버 비용 조회

`FacilityStateDomainLogic`에 추가:

```text
GetFacilityUpgradePointCost(facility, currentLevel)
```

규칙:

- `scout`, `clinic`만 허용.
- 최대 레벨이면 nil.
- 그 외에는 현재 레벨 row의 `facilityPointCost` 반환.
- 1→5 구간은 0.
- 5→6부터 양수.

`FacilityLogic` facade에도 동일 위임 메서드를 추가한다.

## 7-2. **별도 포인트 appliedOps를 만들지 않는다**

기존 계획의 다음과 같은 별도 영수증은 도입하지 않는다.

```text
facility-upgrade-points:<facility>:<targetLevel>
```

이유:

- 시설 업그레이드 자체가 이미 lifecycle `clientActionId` 영수증을 가진다.
- wallet debit은 target level 기반 `SpendWalletOnce` 영수증을 가진다.
- 포인트와 시설 레벨은 같은 PendingJobs aggregate 안에 있다.
- 별도 point receipt를 만들면 두 멱등 체계의 만료 시점이 달라져 오히려 복잡해진다.

## 7-3. 안전한 실행 순서

`SupportUpgradeLifecycleFacility`:

```text
1. EnsureLifecycle
2. facility/current/max 검증
3. lifecycle.appliedOps[clientActionId] duplicate 조기 반환
4. wallet costs 조회
5. facilityPointCost 조회
6. totalPoints >= facilityPointCost 사전 검증
7. SpendWalletOnce(... targetLevel ..., walletCosts)
8. UpgradeFacility(lifecycle, facility, clientActionId)
9. UpgradeFacility 성공 + non-duplicate일 때만 totalPoints -= facilityPointCost
10. dataVersion 증가 / payload 생성
```

7 이후 8/9에서 실패하면:

```text
ok=false
mutated=false
```

를 반환하여 `FacilityJobApplicationLogic`의 기존 PendingJobs+Resources UoW가 wallet 변경까지 롤백하게 한다.

포인트를 **UpgradeFacility 성공 전에 영구 차감하지 않는다.**

## 7-4. 부족 코드

```text
FACILITY_POINTS_LOW
```

조건:

```text
pointCost > 0 and totalPoints < pointCost
```

실패 시:

- 시설 레벨 불변
- wallet 불변
- facilityPoints 불변
- appliedOps 불변
- 저장 시도 없음 또는 변경 없음

---

# 8. Phase 6 — 클라이언트 비용 projection

## 8-1. 최상위 `facilityPoints` 필드 추가 금지

`BuildScoutJson`의 `lifecycle`에는 이미 `retirementContributions.totalPoints`가 포함되어 있고, `BuildFacilityJson`은 `BuildScoutJson` 결과를 재사용한다.

따라서 다음은 하지 않는다.

```text
result.facilityPoints = ...   // 추가 금지
```

서버·UI 모두 이것을 사용한다.

```text
snapshot.lifecycle.retirementContributions.totalPoints
```

## 8-2. `facilityUpgrades`에 비용만 추가

`FacilityScoutPolicyLogic:BuildClientScoutRuleSnapshot`에서 기존 wallet 비용 table이 nil이 아닐 때:

```text
costs.facilityPoints = GetFacilityUpgradePointCost(facility, lv)
```

최대 레벨은 기존처럼 업그레이드 quote 자체가 nil이어야 한다.

## 8-3. `FacilityClinicUILogic:Costs`

기존 4종 wallet 비용 표시 뒤 시설 포인트가 양수일 때만 별도 줄을 표시한다.

예:

```text
시설 포인트 42 / 30
```

문구는 locale key를 사용한다.

## 8-4. `Affordable`

현재 generic `pairs(costs)`로 wallet을 조회하는 방식에 `facilityPoints`를 그대로 넣으면 `wallet.facilityPoints`가 없어서 항상 실패할 수 있다.

따라서 명시적으로 분리한다.

```text
wallet 4종 -> snapshot.wallet에서 비교
facilityPoints -> snapshot.lifecycle.retirementContributions.totalPoints에서 비교
```

---

# 9. Phase 7 — 치료소·스카우트 상단 시설 포인트 칩

## 9-1. 공용 화면 1개에만 추가

치료소와 스카우트가 `ui/FacilityManagementUI.ui`를 공유하므로 `ScreenRoot/Window` 아래 공용 chip 1개를 만든다.

예:

```text
FacilityPointChip
  ThemeIcon
  Label
  ValueText
```

기존 `home-ref-icon-facility` 자산 재사용을 우선한다.

## 9-2. 값 채움

`FacilityManagementLifecycleSupportLogic:SupportRender`에서:

```text
points = (lifecycle.retirementContributions or {}).totalPoints or 0
```

를 `ValueText`에 기록한다.

`ALL`/`SCOUT` 두 모드 모두 노출한다.

## 9-3. 레이아웃

- `UILargeScreenLayoutLogic:PrepareReferenceChrome`의 시설 화면 분기와 충돌하지 않게 배치.
- 제목/닫기 버튼과 겹치지 않음.
- 4자리/5자리 이상 숫자에서도 잘리지 않도록 best-fit 또는 충분한 폭 적용.
- UIBuilder + nine-slice 정책 검사를 통과해야 한다.

---

# 10. Phase 8 — 은퇴 화면 보상 선택 제거

## 10-1. UI 노드

`SkillChoiceUI`:

- `Retirement/Reward` 삭제.
- `Confirm` 중앙 정렬.
- 후보 10개 + Confirm만 이벤트 바인딩.
- Reward 순환 버튼과 상태 제거.

## 10-2. `SkillChoiceUILogic`

삭제/정리:

```text
RetirementRewardKinds
RetirementRewardIndex
RetirementRewardKind
RetirementRewardLabel
CycleRetirementReward
Reward 렌더링
rewardKind별 Confirm 분기
```

`SubmitRetirementMode`는:

```text
SelectedSkillId == "" -> LEGACY skill 선택 안내
그 외 -> RequestStartRetirement(... SelectedSkillId ...)
```

만 수행한다.

Confirm 활성 조건:

```text
self.SelectedSkillId ~= ""
```

## 10-3. 카피

최종 안내 의미:

```text
은퇴하면 교관이 되며 시설 포인트를 획득합니다.
교관에게 전승할 스킬을 하나 선택하세요.
```

이번에 수정하는 문자열은 새 한국어 하드코딩 리터럴로 넣지 말고 locale key로 관리한다.

---

# 11. Phase 9 — 대원 갤러리 RETIRED 필터 제거

## 11-1. 삭제 대상

`ExpeditionMaintenanceUI.ui`:

```text
Gallery/Filter3
Gallery/Filter3/Selected
```

`MaintenanceDetailLayoutLogic`:

```text
필터 목록 -> ALL / AVAILABLE / INJURED
BuildMembers의 RETIRED branch 삭제
retiredCareers를 갤러리에 병합하는 루프 삭제
Filter3 enable/render 참조 삭제
```

## 11-2. **삭제하지 않는 것**

대원 상세 기록 화면 내부의:

```text
MemberChrome/Record/Activity/Active
MemberChrome/Record/Activity/Retired
```

는 갤러리 필터가 아니라 공적 기록 scope 전환이므로 그대로 둔다.

## 11-3. stale history 방어

`UIScreenHistoryStateLogic`에서 단순히:

```text
Filter = state.galleryFilter or "ALL"
```

로 복원하지 않는다.

허용값을 검증한다.

```text
ALL / AVAILABLE / INJURED -> 그대로
그 외, 특히 RETIRED -> ALL
```

과거 navigation history가 남아 있어도 빈 목록 화면이 되지 않아야 한다.

---

# 12. Phase 10 — 교관 상세에서 은퇴 전 공적 기록 열기

## 12-1. 조회 helper

`ExpeditionMaintenanceRosterPolicyLogic`에 순수 조회 helper 추가:

```text
FindRetiredCareer(characterMetaSnapshot, characterId)
```

대상 데이터는 우선:

```text
_CharacterDetailUILogic.Snapshot.retiredCareers
```

이다.

교관의 연결 키:

```text
instructor.sourceCharacterId
```

## 12-2. 교관 Detail/Record 버튼

`Gallery/Instructors/Detail/Record` 추가.

상태:

- `sourceCharacterId == ""` -> 비활성
- character meta snapshot 미도착 -> 로딩/비활성
- 해당 retired career 존재 -> 활성
- meta snapshot 도착 후 MANAGEMENT rerender에서 자동 갱신

## 12-3. 클릭

```text
UIScreenStateLogic:Navigate(
  "OPEN_MEMBER_DETAIL",
  { characterId = item.sourceCharacterId, tab = "RECORD" }
)
```

`CharacterDetailUILogic:Open`은 이미 fresh meta snapshot을 요청하고, 대상 ID가 `retiredCareers`에 있으면 `CareerScope="RETIRED"`로 전환하는 기존 경로를 재사용한다.

## 12-4. `SelectedCharacter` fallback

은퇴 필터가 제거된 뒤에는 `self.Members`에 retired career가 들어오지 않으므로 다음 fallback이 필요하다.

```text
active FindCharacter 실패
 -> FindRetiredCareer(_CharacterDetailUILogic.Snapshot, selectedCharacterId)
```

이 fallback이 있어야 상세 shell의 제목/retired 판정이 기록 화면과 일치한다.

---

# 13. Phase 11 — locale와 문서

## 13-1. locale

신규/유지 필요 키:

- 시설 포인트 표시명
- 시설 포인트 보유/필요 비용 문구
- 시설 포인트 부족 사용자 메시지
- 은퇴 = 교관 + 시설 포인트 안내
- 전승 스킬 필수 안내
- 필요하면 `RETIREMENT_RULE_CHANGED` 사용자 메시지

구 `ui.skillchoice.010~013`, `035~043` 등은 **코드/UI/문서 참조가 0임을 검색으로 증명한 뒤** 삭제한다.

먼저 사용처를 제거하고, 그 다음 locale key를 정리한다. 키를 선삭제하지 않는다.

## 13-2. 문서

기존 계획의 문서 목록을 유지하되 의미를 다음으로 통일한다.

```text
은퇴 선택 보상 4종 -> 삭제
은퇴 -> 교관 + 시설 포인트
공적 기록 -> 모든 은퇴에서 보존
시설 포인트 -> Lv5→6부터 scout/clinic 업그레이드 추가 비용
retirementContributions.totalPoints -> 레거시 저장 키, 사용자 명칭은 시설 포인트
```

Archive와 과거 evidence는 소급 수정하지 않는다.

---

# 14. Phase 12 — 테스트 보강

## 14-1. 데이터/카탈로그

추가해야 할 검증:

1. `RetirementRewardRuleData` 1행 로드 성공.
2. default kind = INSTRUCTOR.
3. INSTRUCTOR reward가 `facilityPoints`를 계산.
4. `LifecycleFacilityData.facilityPointCost` 파싱 성공.
5. negative/missing/noninteger point cost 거부.
6. manifest minRows=1 통과.

## 14-2. 은퇴 시작

- valid legacy skill -> READY RETIRE 생성.
- empty skill -> `LEGACY_SKILL_REQUIRED`, 무변경.
- 5등급 -> 거부.
- busy/run-locked/auto occupied 기존 방어 유지.
- 동일 clientActionId immediate retry -> 새 job 생성 없음.
- save failure -> job/receipt/resource 전부 원복.

## 14-3. 은퇴 claim

`retirement_claim_retry_regression.py`를 새 계약으로 재작성한다.

반드시 확인:

```text
교관 정확히 1명 생성
sourceCharacterId 정확
legacy skill/level 정확
facilityPoints 정확히 1회 증가
wallet 완전 불변
retirementRecords 신규 entry 없음
instructorClaims +1
active character 제거
squad/equipment 연결 제거
retiredCareers 보존
CHARACTER_RETIRE fact 1회
```

재시도:

- immediate duplicate -> 포인트 재지급 없음.
- 오래된 receipt eviction 후 duplicate -> 재지급 없음.
- first claim save failure -> 6개 domain + outbox + 포인트 원복 후 재시도 1회 성공.
- reward rule missing -> 은퇴/교관/포인트 모두 무변경.

## 14-4. legacy v4→v5 migration

별도 회귀 추가:

- READY CURRENCY + empty skill -> CANCELLED.
- READY FACILITY + empty skill -> CANCELLED.
- READY RECORD + empty skill -> CANCELLED.
- READY INSTRUCTOR + valid skill -> 유지.
- CLAIMED legacy job -> 불변.
- 기존 `totalPoints` -> 동일 값 보존.
- 기존 `facilityClaims/currencyClaims/recordClaims` -> 값 보존.
- migration 후 신규 StartRetirement 가능.

## 14-5. stale client shim

- WithReward(INSTRUCTOR, valid skill) -> 신규 StartRetirement와 동일.
- WithReward(CURRENCY/FACILITY/RECORD) -> `RETIREMENT_RULE_CHANGED`, 무변경.
- 신규 UI 코드에는 WithReward 호출 0건.

## 14-6. 시설 업그레이드

`facility_upgrade_retry_regression.py`에 추가:

- 1→2, 2→3, 3→4, 4→5: point debit 0.
- 5→6: 30 차감.
- 6→7: 45 차감.
- 부족 -> `FACILITY_POINTS_LOW`, wallet/level/points 불변.
- wallet 부족 -> point/level 불변.
- save failure -> wallet/points/level 모두 원복.
- immediate duplicate -> 2중 차감 없음.
- lifecycle receipt eviction 뒤 실제 다음 level upgrade -> 해당 다음 level 비용 1회 차감.
- max level 기존 `FACILITY_MAX` 계약 유지.
- scout/clinic 모두 동일 point cost 적용.

## 14-7. UI/상태

- ALL 화면 상단 시설 포인트 표시.
- SCOUT 화면 상단 동일 표시.
- 5→6 비용 팝업에 보유/필요 포인트 표시.
- 부족 시 Confirm disabled.
- RETIRED gallery filter 노드/참조 0.
- stale history `RETIRED` -> `ALL`.
- 은퇴 Reward 버튼/순환 UI 0.
- 교관 Record 버튼 -> 원본 retired career RECORD.
- meta snapshot 도착 전 nil access 없음.
- locale/audit release 통과.

---

# 15. 구현·배포 순서

**커밋 단위와 배포 단위를 구분한다.**

## Stage A — 호환성 기반 먼저 준비

1. facilityPointCost loader 지원.
2. lifecycle v5 normalization/migration.
3. stale WithReward compatibility shim.
4. 신규 은퇴 start/claim 계약.
5. 관련 서버 회귀.

이 단계는 구 클라이언트가 구 보상을 새로 만들지 못하도록 서버에서 막으면서도 RPC 자체가 사라져 깨지지 않게 한다.

## Stage B — 데이터 + 소비 + UI를 같은 릴리스로 묶는다

1. RetirementRewardRuleData 1행.
2. LifecycleFacilityData facilityPointCost.
3. 시설 포인트 업그레이드 소비.
4. 비용 projection/affordability.
5. 시설 포인트 chip.
6. 은퇴 UI 단일화.
7. RETIRED 필터 제거.
8. 교관 공적 기록 버튼.
9. locale/docs.

서버만 먼저 배포해서 UI가 구 보상 선택을 계속 노출하는 상태, 또는 UI만 먼저 배포해서 서버가 구 계약을 요구하는 상태를 만들지 않는다.

## Stage C — cleanup

아래 조건을 모두 확인한 뒤에만 구 compatibility 코드를 완전히 지운다.

```text
active legacy RETIRE job 0
신규 UI WithReward 호출 0
지원 대상 구 클라이언트 0 또는 개발 빌드라 호환 불필요
전체 회귀 green
```

그 다음:

- `RequestStartRetirementWithReward` 삭제
- `StartRetirementWithReward` 삭제
- `retirementRewardKind` compatibility tag 삭제 가능 여부 검토
- 미사용 reward kind helper/branch 삭제
- zero-reference locale key 삭제

---

# 16. 런타임 검증

정적 회귀만으로 완료 처리하지 않는다.

## 16-1. Maker 준비

```text
stop
refresh
build logs error 0
play
normal logs 확인
```

## 16-2. 은퇴 실제 경로

1. 은퇴 가능 대원 선택.
2. `OPEN_RETIREMENT` Navigate.
3. Reward 선택 UI가 없는지 확인.
4. 전승 스킬 미선택 시 Confirm 불가.
5. 허용 스킬 선택 후 StartRetirement.
6. claim.
7. 로그와 상태에서 다음 확인:
   - 교관 생성
   - 원본 대원 제거
   - 시설 포인트 정확 증가
   - wallet 불변
   - 공적 기록 생성
   - duplicate claim 무지급

스크린샷만으로 수치 성공을 판정하지 않는다. 서버 상태/로그/회귀 증거를 같이 확인한다.

## 16-3. 시설 업그레이드

- scout 4→5: point 불변.
- scout 5→6: point 정확 차감.
- clinic 5→6: point 정확 차감.
- 부족한 계정: Confirm 비활성 + 강제 RPC에서도 서버 거부.
- 저장 실패 재현 회귀: wallet/point/level 원복.

## 16-4. 교관 기록

```text
정비하기
 -> 교관 탭
 -> 교관 선택
 -> Record
 -> OPEN_MEMBER_DETAIL
 -> RECORD / RETIRED scope
```

원본 `sourceCharacterId`와 열린 `retiredCareers.characterId`가 같아야 한다.

## 16-5. 필터

대원 갤러리에는:

```text
전체 / 출정 가능 / 부상
```

3개만 존재해야 한다.

과거 화면 이력에서 `RETIRED`가 복원돼도 새 화면에서는 `ALL`로 안전하게 바뀌어야 한다.

---

# 17. 완료 기준

다음이 모두 충족되어야 구현 완료다.

- [ ] `RetirementRewardRuleData`가 INSTRUCTOR 1행이고 startup/catalog 검증 통과.
- [ ] `facilityPointCost`가 CSV뿐 아니라 런타임 loader에 실제 파싱됨.
- [ ] 신규 은퇴에서 rewardKind 선택 입력이 없음.
- [ ] 신규 은퇴는 valid legacy skill이 없으면 시작 불가.
- [ ] 정상 claim 1회당 instructor 1 + facilityPoints 1회.
- [ ] walletReward 지급 0.
- [ ] retirementRecords 신규 쓰기 0.
- [ ] 기존 retiredCareers 보존 경로 정상.
- [ ] 기존 totalPoints 잔액 1:1 보존.
- [ ] legacy READY/RUNNING 비호환 RETIRE job 안전 정리.
- [ ] claimed legacy history 비파괴.
- [ ] 시설 업그레이드 5→6부터 point 소비.
- [ ] point 부족/지갑 부족/save failure에서 부분 차감 0.
- [ ] duplicate/retry에서 point 이중 차감 0.
- [ ] BuildScoutJson/BuildFacilityJson에 중복 facilityPoints source 없음.
- [ ] 치료소·스카우트 상단 chip이 같은 authoritative 값을 표시.
- [ ] RETIRED gallery filter 제거 + stale history fallback.
- [ ] 교관 Record가 `sourceCharacterId`의 retired career를 연다.
- [ ] LSP error 0.
- [ ] `audit_release.cjs` 통과.
- [ ] 관련 단위/회귀 테스트 통과.
- [ ] Maker build/runtime 로그 error 0.
- [ ] 전체 회귀에서 기존 scout/clinic/promotion/instructor/retired-career 경로 회귀 없음.

---

# 18. 이번 v2에서 의도적으로 하지 않는 것

- `retirementContributions.totalPoints` 저장 키 개명.
- 새 wallet 재화 추가.
- 신규 시설 포인트 전용 DB domain 추가.
- 신규 은퇴 기록 화면 제작.
- retired career 데이터 중복 저장.
- 신규 아트 제작.
- 시설 포인트 비용의 최종 밸런스 확정.
- 기존 CLAIMED 은퇴 결과 소급 변환.
- 사용자 선택 없이 전승 스킬 자동 추정/자동 선택.

---

# 19. 최종 구현 원칙 한 줄 요약

**은퇴의 사용자 선택지는 전승 스킬 하나만 남기고, 서버에서는 교관 생성과 시설 포인트 지급을 하나의 원자적 은퇴 계약으로 처리하며, 시설 포인트는 기존 lifecycle 저장 필드를 단일 진실 원천으로 사용해 5→6 시설 강화부터 기존 UoW 안에서만 차감한다.**
