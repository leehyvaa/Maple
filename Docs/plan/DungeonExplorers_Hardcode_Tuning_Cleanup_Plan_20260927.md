# DungeonExplorers 하드코딩 숫자 정리 계획서

- 작성일: 2026-09-27 (KST)
- 상태: **H0~H2 완료(2026-09-27), H3 이후 대기.** H3·H4는 의존 순환 해소 계획 P5·P6 이후에 착수한다. 진행 결과는 §8.
- 선행 문서: [Hardcode_Tuning_Exceptions](../Hardcode_Tuning_Exceptions.md), [DATA_EDIT_HERE](../../RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md), [Architecture Guide](../Architecture_Guide.md), [의존 순환 해소 계획](DungeonExplorers_Dependency_Cycle_Resolution_Plan_20260927.md), [DB 크레딧 구조 개편 계획](DungeonExplorers_DB_Credit_Structural_Redesign_Plan_20260925.md)
- 대상 검사: `audit_release::TUNING_CANDIDATE_REGRESSION::<global>` (현재 FAIL_OPEN, 실측 3473 / 기준선 143)

---

## 0. 결론 요약

1. **숫자가 많아진 원인은 실제 코드 증가다.** 과거 11개 시점의 코드에 당시 분류기와 현재 분류기를 각각 돌리면 결과가 거의 같다(차이 최대 약 40건). 기준선 143은 2026-08-07 실측과 같은 지표다. 그 뒤 `.mlua`가 277개에서 682개로 늘며 3473건이 됐다(§1).
2. **사용자 결정(2026-09-27)**
   - 라이브 운영 중 바꿀 법한 값은 코드에서 빼서 데이터로 옮긴다. 무엇이 해당하는지는 §2 기준으로 판단한다.
   - **연출·색상·UI 좌표는 코드에 둔다.** 튜닝 후보가 아니라 별도 분류로 세고, 문서에 정책으로 등록한다.
3. 결과적으로 3473건은 다섯 갈래로 정리된다.
   - 코드 유지 + 분류 정정: 연출·UI(약 1730), 플랫폼·프로토콜(약 230), 문자열·인코딩(약 190), 공학 안전 한계·알고리즘(수백)
   - 데이터 이관: 라이브 조절 밸런스·운영 정책
   - 코드에 박힌 콘텐츠 정의: 카탈로그로 이관
4. **목표: 기준선 143을 올리지 않고 게이트를 통과시킨다.** 통과 뒤에는 기준선을 실제 남은 수로 **내린다**(래칫).
5. **불변식:** 값 자체는 바꾸지 않는다(같은 숫자를 옮기기만 한다). 전투·리플레이 결정성 동일. DB 크레딧 변화 0. 이관 대상은 UserDataSet이라 DataStorage 크레딧을 쓰지 않는다. 새 DataStorage 기반 설정은 만들지 않는다(§5).

---

## 1. 실측 근거 (2026-09-27)

### 1.1 분류기 변경이 아니라 코드 증가

| 시점 | `.mlua` 수 | 당시 분류기 | 현재 분류기 |
|---|---:|---:|---:|
| 07-30 | 277 | 142 | 142 |
| 08-07 | 286 | 143 | 143 |
| 08-14 | 391 | 419 | 419 |
| 08-31 | 494 | 688 | 688 |
| 09-14 | 558 | 1497 | 1497 |
| 09-21 | 598 | 2940 | 2906 |
| 09-25 | 638 | 3399 | 3360 |
| 현재 작업트리 | 682 | — | 3473 |

- 증가폭이 가장 큰 구간은 09-14→09-21(+1409)이다. UI 대화면 배치(`UILargeScreenLayoutLogic` 117, `UIViewportLayoutLogic` 52), `SkillSourceCatalogLogic` 68, 문의 UI, 고유 스킬 진화 전투가 이때 들어왔다.
- `Hardcode_Tuning_Exceptions.md` 08-31 항목의 "서로 다른 두 지표를 비교"라는 서술은 이 실측과 맞지 않는다. H0에서 정정한다.

### 1.2 현재 3473건의 성격 (근사 분류, 경계 줄 ±수십)

| 분류 | 약 건수 | 대표 예 | 처리 |
|---|---:|---|---|
| 연출·색상·UI 좌표·모션 | 1730 | `Color(0.65,…)`, `Vector2(1920,1080)`, 대화면 배치 좌표, 타이머 지연·스케일 | **코드 유지**, 표현 분류로 이동(§3.1) |
| 플랫폼·프로토콜 상수 | 230 | DataStorage 오류 코드 1000005, 4000바이트 크레딧 단위, 2^53−1, −1000000 센티넬 | 코드 유지, 프로토콜 분류로 이동(§3.2) |
| 문자열·바이트·인코딩 처리 | 190 | `string.sub(raw,3,6)`, 바이트 범위 128~192 | 코드 유지, 구조 분류로 이동(§3.2) |
| 그 외(187개 파일) | 1330 | 전투·탐험·챔피언스 계수, 저장 한계, 운영 정책, 코드 안 콘텐츠 정의 | 파일·줄 단위로 §2 판정 |

"그 외" 1330건의 폴더 분포: Shared 255, Exploration 248, Combat 184, Operator 135, Skill 110, Support 104, Champions 84, LiveOps 39, Mail 27, 기타.

---

## 2. 판정 기준 — 라이브 운영 중 바꿀 법한 값인가

값 하나마다 아래 순서로 판정한다. **먼저 맞는 규칙이 이긴다.**

| 순서 | 판정 | 해당 값 | 처리 |
|---|---|---|---|
| J1 | 연출 | 색·좌표·크기·폰트·연출 시간·easing·스케일·알파·흔들림, 클라이언트 표현 전용 타이밍 | 코드 유지(사용자 결정) |
| J2 | 플랫폼·프로토콜 | MSW 오류 코드, 크레딧 바이트 단위, 정수 한계, 센티넬, 시간 단위 변환(1000·60·86400000), 시간대 오프셋 | 코드 유지 |
| J3 | 알고리즘·형식 | 해시·체크섬 계수, 비트 연산, 문자열 위치, 버전 고정 결정성 계수, 코덱 별칭 규칙 | 코드 유지. 바꾸면 저장·리플레이 호환이 깨짐 |
| J4 | 공학 안전 한계 | payload·깊이·노드 수 상한, 재시도·가드 루프 상한, ID 길이 검증, 청크 수, 캐시 바이트 한도 | 코드 유지. 단 **DB 크레딧·저장 크기에 영향을 주는 한계**(세그먼트 임계, 인라인 본문 한도 등)는 이미 `PersistenceDomainData`/`SharedStoragePolicyData`에 있는 것과 중복이면 그 정책을 읽게 바꾼다(값 동일) |
| J5 | 테스트·Maker 전용 | 스모크 시드, Maker 시험 스냅샷 | 코드 유지, fixture 분류 |
| J6 | **밸런스·게임 규칙** | 피해·회복 계수, 확률·가중치, 보상·비용·가격, 성장 곡선, 등급·레벨 경계, 쿨다운·지속시간(전투 규칙), 붕괴·경고 턴, 기본 스탯, 매칭·점수 배율, 드롭률 | **이관**(§4) |
| J7 | **운영 정책** | 보관 일수·개수, 요청 간격·쿨다운·일일 한도, 첨부·수신자 상한, 분석 전송 주기, 페이지 크기(운영 화면), 캐시 만료 시간 | **이관**(§4) |
| J8 | **코드 안 콘텐츠 정의** | 던전·변이 목록, 직업 코드 표, 콘텐츠 개수 검증(`#pool.WEAPON ~= 11` 등) | **카탈로그로 이관**. 개수 검증은 manifest(`DataSetManifestData`)로 옮긴다 |

- 애매하면 J6·J7 쪽으로 판정한다. "운영자가 바꾸고 싶어 할 수 있다"가 기준이다.
- **예외:** 값이 저장된 run·리플레이의 해석에 쓰이는 경우(기존 저장본 재현에 필요한 계수)는 J3로 코드에 둔다. 새 규칙에만 쓸 값은 데이터로 옮기고, 구 규칙 버전의 값은 코드에 남긴다(버전 분기).

---

## 3. 코드에 두는 값 — 분류기 정정 (게이트 우회 방지 포함)

### 3.1 표현 분류 신설 (`presentationNumberReferences`)

사용자 결정에 따라 연출·색상·UI 좌표는 튜닝 후보에서 뺀다. 다만 게임 규칙 숫자가 섞여 빠지지 않도록 규칙을 좁게 잡는다.

- **표현 식 패턴(어디서든):** `Color(...)`·`FromHexCode`·`.Color =`·`FontColor`의 인자, `Vector2/3/4(...)` 인자 중 UI 트랜스폼에 대입되는 것, `RectSize`·`anchoredPosition`·`OffsetMin/Max`·`UIScale`·`FontSize`·`Padding`·`Spacing`·`CellSize` 대입, 모션 파라미터 표(`duration`·`delay`·`fromScale`·`toScale`·`alpha`·`offset`·`easeKind` 키).
- **표현 계층 규칙:** `class_roles.csv`에서 `UI`·`UISHELL`·`PRESENTATION` 역할인 클래스의 숫자. 파일 이름이 아니라 등록된 역할 기준이다.
- **표현 계층이라도 튜닝 후보로 남기는 줄:** 비용·가격·보상·확률·경험치·레벨·에너지·재화·피해·HP 같은 게임 의미 토큰이 있는 줄. 또 서버로 보내거나 서버 결과와 비교하는 값.
- 표현 분류는 요약에 계속 **숫자로 보고**한다(숨기지 않음). 게이트는 걸지 않는다.
- `Hardcode_Tuning_Exceptions.md`에 "연출·색상·UI 좌표는 코드 유지"를 2026-09-27 사용자 결정으로 등록한다.

### 3.2 프로토콜·구조·공학 한계 분류 보강

- 지금 분류기의 예외 규칙은 특정 파일 이름에 묶여 있어서 새 저장·코덱 파일은 전부 튜닝 후보로 들어간다. 파일명이 아니라 **값·식 패턴**으로 판정하게 바꾼다.
  - 프로토콜: `1000002/1000004/1000005/1000006`과 DataStorage 결과 비교, `9007199254740991`·`2147483647` 한계, `-1000000` 초기값 센티넬, `4000`과 바이트 길이·`math.ceil` 결합(크레딧 단위), `SetSiblingIndex` 인자
  - 시간 단위: `1000·60·3600·86400·3600000·86400000` 곱·나눗셈, KST 오프셋 `32400000`
  - 문자열·바이트: `string.sub/byte/char/len/rep/format` 인자, 바이트 범위 비교
  - 공학 한계: `#x > N`/`depth > N`/`nodes > N`/`guard < N` 형태의 방어 검사로 `return false`·`error`·`ok=false`로 이어지는 줄
- 공학 한계로 분류한 값 가운데 운영자가 바꿀 만한 한도(수신자 1800명, 첨부 420000바이트 등)는 J7이다. 한계 분류로 빼지 않는다. 판정표(H1 원장)에 줄 단위로 적는다.

### 3.3 분류기 변경 검증 (속임수 방지)

- 분류기 변경 전후로 **튜닝 후보에서 빠지는 줄 전체 목록**을 뽑아 원장(§6 H1)과 대조한다. 빠진 줄은 모두 J1~J5 근거가 있어야 한다.
- 회귀 테스트(`tools/msw/tests/tooling/`에 추가)
  - UI 클래스 안의 `price = 1200`·`rewardGold = 300` 같은 줄은 튜닝 후보로 남는다.
  - 도메인 클래스의 `Color(...)` 표현 식만 표현 분류로 간다.
  - 파일 전체·메서드 전체 면제가 없다.
  - 새 파일에 넣은 밸런스 숫자가 튜닝 후보로 잡힌다.
- 기준선은 올리지 않는다.

---

## 4. 이관 — 어디로 옮기나

### 4.1 원칙

- **기존 키-값 규칙표에 행을 추가하는 것을 우선한다.** 새 데이터셋은 기존 표에 의미상 맞지 않을 때만 만든다. 새 `.userdataset` 등록·Maker 인식·manifest 행이 추가로 필요하기 때문이다.
- 로더는 기존 카탈로그 패턴을 따른다: 원자 로드, 필수 키 누락 시 전체 로드 거부(fail-closed), 범위(`minValue/maxValue`) 검증, 클라이언트·서버 실행 공간 확인.
- **값은 그대로 옮긴다.** 조정은 이 계획 범위가 아니다(밸런스 작업 소관).
- 저장된 run·리플레이 재현에 쓰이는 값은 §2 끝의 예외 규칙(J3)대로 구 버전 값을 코드에 남긴다. 새 규칙만 데이터를 읽는다.
- 옮긴 키는 같은 작업에서 `DATA_EDIT_HERE.md` "무엇을 어디서 바꾸나" 표에 추가한다(AGENTS.md 문서 동반 규칙). 필요하면 GDD 부록의 수치 서술도 같이 고친다.

### 4.2 영역별 대상 (상위 파일 기준, 착수 시 원장으로 확정)

| 영역 | 대표 파일(그 외 후보 수) | 판정 | 받을 데이터 |
|---|---|---|---|
| 전투 계수 | `UniqueSkillEvolutionCombatLogic`(42), `UniqueSkillEffectPolicyLogic`(11), `MonsterSkillCombatLogic`(22)·`MonsterSkillPassiveLogic`(19)의 `statusSec + 3` 같은 가산값, `PlacementCombatManaLogic`(`MaxMp 3`, `DamageTakenGain 0.5`) | J6 | `CombatRuntimeRuleData`, 스킬 계수는 `SkillSystemRuleData`·`UniqueSkillEvolutionData` |
| 공유 보스 | `SharedBossEncounterDomainLogic`(42: 슬롯 3, `maxTicks 2400`, 기본 HP), `SharedBossCombatPolicyLogic`(22: 배치 표) | J6 / J8(배치 표) | `ExplorationNumericRuleData` 또는 공유 보스 전용 규칙표 |
| 변이 던전 | `MutationSchedulePolicyLogic`(28: 던전 목록·요일 계산), `MutationDifficultyPolicyLogic`(22: 단계별 percent/points) | J8 + J6 (요일 계산은 J2) | 변이 일정·난이도 카탈로그(신규 표 후보) |
| 탐험 환경 | `ManualExplorationRunEnvironmentSchemaSupportLogic`(붕괴 180턴, 경고 30/15턴), `DungeonExperienceLogic`(보너스 상한 2000bp), `AutoExplorationCombatLogic`·`PlayerRunStateSupportLogic`의 방어·저항 보정 | J6 (구 run 호환 분기는 J3 예외) | `ExplorationNumericRuleData` |
| 챔피언스·리그 | `ChampionsMatchRosterDomainLogic`(34: 기본 스탯·역할 배율), `ChampionsMatchDomainLogic`(18: 배율 100/110/120, 보관 20, 준비 시간), `LeagueTeamDomainLogic`(9: 스케일 공식 계수) | J6 | 기존 `Champions*Data` 규칙 계열, `LeagueRuleData` |
| 스킬 콘텐츠 | `SkillSourceCatalogLogic`(70: 직업 코드 100~500 표, 레벨 1~5 경계), `SkillEconomyCatalogLogic`(11: 개수 검증 37·11·13·9) | J8 | 스킬 출처 카탈로그 CSV, 개수 검증은 `DataSetManifestData` |
| 문의·운영 정책 | `SupportInquiryPolicyLogic`(7200초 창, 500묶음, 420000바이트), `SupportInquiryStorageLogic`(60초 간격, 첨부 18개), `SupportDiscordStorageLogic`(설정 캐시 300초, 대기 100건), `OperatorBulkMailLogic`(보관 7일, 수신자 1800), `OperatorDataExplorerLogic`(세션 600초·조회 간격 20/5초), `LiveOpsAnalyticsLogic`(전송 15초·시도 8회), `LiveOpsObservationLogic`(그룹 64·프로필 200) | J7 | `RequestRateLimitData`·`SharedStoragePolicyData`에 맞는 것은 그 표로, 나머지는 문의·운영 정책 표(신규 후보 1~2개) |
| 저장 한계 | `PersistenceTextKeyCodecLogic`(48), `ExplorationJournalCodec/StorageLogic`, `PersistenceRecordShapeCodecLogic`, `ExplorationCheckpoint*`, `LiveExplorationCheckpointStorageLogic`(세그먼트 12000, 인라인 49152), `SharedStorageLogic`(LKG 256·2MB) | 대부분 J3/J4. 크레딧·저장 크기 관련은 기존 정책표와 대조 | 이미 `PersistenceDomainData`/`SharedStoragePolicyData`에 있으면 그 값을 읽게 하고, 없으면 코드 유지 + 한계 분류 |
| 튜토리얼·기타 | `TutorialFlowLogic`(재시도·타임아웃), `PlayerSaveCoordinatorComponent`(checkpoint 30초·대기 0.05초) | J4 / J7 섞임 | checkpoint 간격은 `PersistenceRuntimePolicyData`(값 동일, 크레딧 영향 주의) |
| 전투 격자 좌표 | `PlacementCombatGridLogic`(`-516.2 + column*137.75 …`) | **확인 필요.** 화면 좌표만이면 J1(코드 유지). 사거리·거리 판정에 쓰이면 J6 | 판정 후 결정 |

### 4.3 J6/J7 이관 뒤에도 코드에 남는 숫자

`Hardcode_Tuning_Exceptions.md`의 기존 방식(정확한 파일·메서드·식·값 단위 예외 등록)으로 하나씩 등록한다. 파일·메서드 전체 면제는 금지한다.

---

## 5. 불변식과 검증

### 5.1 값·결정성

- 옮긴 값은 원래 코드 값과 **정확히 같다.** 원장에 "원래 줄 → 새 키 → 값"을 적고 호스트 테스트로 대조한다.
- 전투·리플레이 결정성 fingerprint가 이관 전후로 byte-identical이어야 한다. 기준값은 의존 순환 계획 P0에서 수집하는 것을 공유하고, 없으면 H0에서 수집한다.
- 카탈로그 로드 실패 시 동작이 조용한 기본값으로 떨어지면 안 된다. 기존 카탈로그처럼 로드를 거부하고, 시작 검증(`content_manifest_startup_regression`)에 포함한다.

### 5.2 DB 크레딧

- 이관 대상은 UserDataSet(`_DataService`)이다. DataStorage 크레딧을 쓰지 않는다.
- **라이브 즉시 반영(무배포 변경)이 필요한 값은 이번에 만들지 않는다.** 필요해지면 기존 `LiveOpsRuntimeCatalogSupportLogic` 방식(30초 조정, 개정 이벤트 시에만 재조회)에 합치는 별도 계획으로 한다. 요청마다 DataStorage를 읽는 설정은 금지한다.
- 저장 크기·청크·세그먼트 한계는 값을 바꾸지 않는다. 정책표로 옮기는 경우에도 값이 같은지 대조하고, 의존 순환 계획 §4.3의 크레딧 실측 게이트(FunctionGroup별 호출 수·바이트 증가 0)를 통과해야 한다.
- 카탈로그 조회를 매 프레임 루프 안에서 새로 하면 안 된다(`countHotPathCatalogLookups` 게이트). 필요한 값은 로드 시점이나 전투 시작 시 캐시한다.

### 5.3 기준선

- H4 이후 튜닝 후보가 143 이하가 되면 `TUNING_CANDIDATE_REGRESSION`을 정식 selector로 재검사해 통과를 확인한다.
- 통과 확인 뒤 `audit_baseline.json`의 `tuningNumberCandidatesExFixture`를 **실제 남은 수로 내린다.** 올리는 변경은 어떤 경우에도 하지 않는다.
- 143 아래로 못 내려가면, 남은 값을 줄 단위 예외로 등록하거나 추가 이관한다. 그 전까지 FAIL_OPEN을 유지한다.

---

## 6. 단계별 실행

| 단계 | 범위 | 작업 | 완료 조건 |
|---|---|---|---|
| **H0** 기준 확보 | 도구·문서 | ① 현재 튜닝 후보 전체를 줄 단위 원장으로 고정(파일·줄·값·식) ② 전투·리플레이 fingerprint 기준값 ③ `Hardcode_Tuning_Exceptions.md` 08-31 서술 정정과 사용자 결정 등록 | 원장 fixture, 기준값 확보. 제품 코드 무변경 |
| **H1** 판정 | 원장 | 1330건(그 외)과 경계 줄에 J1~J8 판정·근거·대상 데이터 키를 적는다. 애매한 값은 J6/J7로 둔다 | 모든 줄에 판정. 판정 분포 보고 |
| **H2** 분류기 정정 | `hardcode_inventory.cjs` + 테스트 | §3.1·§3.2 규칙 추가, §3.3 회귀 테스트, 빠지는 줄 목록과 H1 판정 대조 | 빠진 줄 전부 J1~J5 근거 일치. 기존 버킷 결과 외 변화 없음 |
| **H3** 콘텐츠 정의 이관 | J8 | 변이 던전 목록, 스킬 출처 직업 코드, 콘텐츠 개수 검증을 카탈로그·manifest로 | 로드 실패 시 거부 동작, 시작 검증 통과, 동작 동일 |
| **H4** 밸런스·운영 정책 이관 | J6·J7 | 영역별(전투 → 공유 보스 → 탐험 → 챔피언스·리그 → 스킬 → 문의·운영 → 저장 정책 대조)로 이관 | 영역마다 값 대조 테스트, fingerprint 동일, 해당 Navigate·서버 경로 실측, 빌드 Error 0, `DATA_EDIT_HERE.md` 갱신 |
| **H5** 게이트·재발 방지 | 감사 | 정식 selector 재검사, 기준선 하향. 새 파일이 튜닝 후보를 늘리면 바로 드러나도록 파일 단위 래칫(경고부터)을 추가 | 튜닝 후보 ≤ 143, 기준선 = 실측으로 하향, 문서 최신화 |

### 6.1 공통 절차

- `.mlua` 수정 전 `msw-scripting` 규칙과 `verify-checklist.md`를 적용한다.
- CSV 수정 전 `DATA_EDIT_HERE.md` 규칙(EXACT 표의 `minRows`, locale key, `.userdataset` 메타 불변)을 따른다.
- 파라미터 타입을 바꾸면 `Any_Parameter_Migration.md` §3의 빌드 에러 델타를 실측한다.
- Maker refresh → build Error 0 → play → 해당 Navigate 경로 → normal 로그 → stop.
- 카탈로그를 새로 만들면 `class_roles.csv`(CATALOG 역할) 등록, manifest 행 추가, 호스트 스키마 테스트 추가.

### 6.2 다른 계획과의 순서

- **의존 순환 해소 계획과 같은 `.mlua`를 많이 건드린다**(공유 보스, 전투 엔진, UI 셸, 저장 계층).
  - H0~H2는 도구·문서만 바꾸므로 언제든 진행할 수 있다.
  - H3·H4는 해당 영역의 순환 해소 단계(P5 도메인, P6 저장)가 끝난 뒤 진행한다. 같은 파일을 두 작업이 동시에 바꾸면 결정성·크레딧 비교의 원인을 분리할 수 없다.
- 병행 밸런스 작업(아이템·스킬 수치 보정)이 같은 CSV를 수정 중이면 그 표는 뒤로 미룬다. 시작 시 `git status`로 확인한다.
- DB 크레딧 개편 계획과는 섞지 않는다. 이 계획은 저장 관련 값을 바꾸지 않는다.

---

## 7. 이번 작성의 근거와 한계

- 확인한 것
  - 과거 11개 커밋 시점의 코드에 당시·현재 분류기를 각각 실행했다(저장소 밖 임시 추출).
  - 현재 3473건을 식 패턴으로 근사 분류하고 상위 45개 파일의 대표 줄을 확인했다.
  - 기존 규칙표 형식(`ruleId`/값/범위 열)과 `DATA_EDIT_HERE.md`의 데이터 위치 표를 읽었다.
  - LiveOps 런타임 카탈로그의 조정 주기(30초)를 확인했다.
  - 데이터 폴더에 현재 병행 수정이 없음을 확인했다(`git status` 0건).
- 한계
  - §1.2와 §4.2의 건수는 근사다. 줄 단위 확정은 H1이다.
  - `PlacementCombatGridLogic` 좌표의 용도, 저장 한계 중 기존 정책표와 겹치는 항목은 착수 시 확인한다.
- 임시 분석 산출물은 저장소 밖(`%TEMP%\de_review\`)에 있고 저장소에 추가하지 않았다.


---

## 8. 진행 상태

### H0~H2 (2026-09-27 완료)

도구·문서만 바꿨다. `.mlua`·CSV·`audit_baseline.json`·상태 JSON은 그대로다. Maker는 다른 세션의 Play 중이어서 건드리지 않았다.

| 항목 | 결과 |
|---|---|
| H0-① 원장 | `tools/msw/fixtures/tuning_candidate_ledger.json` (3473건, 파일·메서드·줄·값·같은 줄 안 순번·원문). 생성·대조 도구 `tools/msw/probes/tuning_candidate_ledger.cjs` |
| H0-② 전투·리플레이 기준값 | **미수집.** `combat_regression.cjs`가 `SOURCE_PIN_PROPERTY_STALE`·`RUNTIME_LOG_STALE`로 실패한다(커밋된 09-26 로그의 sourcePin이 현재 소스와 다름). Maker 실행이 필요한데 다른 세션이 사용 중이었다. H3 착수 전 P0(D4) 기준값을 쓰거나 그때 수집한다 |
| H0-③ 문서 | `Hardcode_Tuning_Exceptions.md` 08-31 "두 지표 비교" 서술 정정, 사용자 결정 등록 |
| H1 판정 | J1 1269 · J2 445 · J3 309 · J4 237 · J5 27 · **J6 772 · J7 298 · J8 116**. 미판정 0 |
| H1 확인 사항 | `PlacementCombatGridLogic` 격자 x가 `unit.positionMilli`로 들어가 전투 거리 판정에 쓰인다 → J6(이관). 기본 배치 셀 표는 J8 |
| H2 분류기 | `tools/msw/lib/retained_number_patterns.cjs`를 기존 규칙 뒤(튜닝 후보로 떨어지던 자리)에만 연결. 튜닝 후보 3473 → **1491**. 표현 1290 · 플랫폼 계약 426 · 문자열·바이트 형식 158 · 공학 한계 108 |
| H2 대조 | 옮겨진 1982건 전부 원장 J1~J5(미대조 0). 기존 6개 버킷 구성원 전후 동일. 파일 전체·메서드 전체 면제 없음 |
| H2 회귀 | `tests/tooling/retained_number_patterns.test.cjs` 6건 통과. 분류기 약화 변형 4종 모두 검출. 기존 `codec_algorithm_numbers`·`incremental_release_audit_execution`·`ui_structure_review` 테스트 통과 |
| 선택 게이트 | `audit_release::TUNING_CANDIDATE_REGRESSION::<global>` = FAIL_OPEN `actual=1491 limit=143`. 입력 지문에 새 분류 모듈과 `class_roles.csv` 추가 |

H3·H4 착수 시 참고:

- 원장의 J6 772·J7 298·J8 116이 이관 대상 전체다(1186). 게이트 실측 1491과의 차이 305는 원장에서 J1~J5로 판정했으나 H2가 좁게 잡아 옮기지 않은 줄이다. 대부분 거부 문구가 같은 줄에 없는 payload·식별자 길이 비교(J4 128), 코덱 내부 계수·저장 형식 버전·해시 계수(J3 126), fixture 외 폴더의 Maker 시험값(J5 25)이다. 이관이 끝난 뒤에도 143을 넘으면 이 줄들을 §4.3처럼 줄 단위 예외로 등록하거나 분류 규칙을 좁게 추가한다.
- `storage-limit-compare-with-policy-table`로 판정한 J7 48건은 §4.2 "저장 한계" 행대로 기존 정책표와 대조만 한다. 값은 바꾸지 않는다.
- 코드를 옮기면 같은 변경에서 `tuning_candidate_ledger.cjs --write`로 원장을 다시 만든다.
