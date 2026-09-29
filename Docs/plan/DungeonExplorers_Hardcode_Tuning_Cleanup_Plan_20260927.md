# DungeonExplorers 하드코딩 숫자 정리 계획서

- 작성일: 2026-09-27 (KST)
- 상태: **H0~H5 완료(2026-09-29).** 현재 결과와 검증 범위는 **§9.14**에 있다.
- 선행 문서: [Hardcode_Tuning_Exceptions](../Hardcode_Tuning_Exceptions.md), [DATA_EDIT_HERE](../../RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md), [Architecture Guide](../Architecture_Guide.md), [의존 순환 해소 계획](DungeonExplorers_Dependency_Cycle_Resolution_Plan_20260927.md), [DB 크레딧 구조 개편 계획](DungeonExplorers_DB_Credit_Structural_Redesign_Plan_20260925.md)
- 대상 검사: `audit_release::TUNING_CANDIDATE_REGRESSION::<global>` (최종 PASS_NEW, 실측 0 / 기준선 0; 시작 당시 3473 / 143)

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

---

## 9. H3·H4 재개 인계서 (2026-09-29 13:30 KST 작성)

> 이 절은 착수 당시 인계 기록이다. 현재 상태는 §9.14를 따른다. 작성 시점 HEAD는 `b1183ce5`(의존 순환 해소 마지막 커밋)다. 이 세션은 **제품 코드·CSV·master·감사기를 하나도 바꾸지 않은 상태로 끝났다**(초안 1개는 되돌리고 임시 폴더에 보관, §9.4-1).

### 9.1 시작 시점 실측 (2026-09-29, 작업트리 기준)

- `node tools/msw/inventory/hardcode_inventory.cjs --summary`: 695파일, **튜닝 후보 1495**, 표현 1327, 플랫폼 계약 426, 형식 164, 공학 한계 107.
- 원장 대조(`tools/msw/probes/tuning_candidate_ledger.cjs --check`): ok=true, matched 1918, **unmatched 106**(순환 해소 리팩터로 줄 원문이 바뀐 행). 1495건을 원장 판정으로 나누면 J6 750 · J7 276 · J8 116 · J4 125 · J3 126 · J5 25 · J2 16 · J1 10 · **원장에 없음 51**.
- **첫 작업: 원장을 현재 코드로 다시 만든다.** `node tools/msw/probes/tuning_candidate_ledger.cjs --write` → `--check`로 unmatched 0을 확인하고, 분포를 이 절의 표와 비교한다. 새로 생긴 51건은 판정 규칙(§2)으로 자동 분류되지만, `balance-or-game-rule`로 떨어진 신규 행은 직접 훑어 J1~J5 오판이 없는지 본다.
- 1495건 중 **병행 세션이 수정 중인 파일에 있는 것이 152건**, 나머지 1343건은 자유롭게 작업할 수 있는 파일에 있다(아래 §9.2 목록 기준).

### 9.2 병행 세션 충돌 규칙 (필수)

작성 시점에 다른 세션이 리그 보상·차원 결정·운영자 화면·시설·상점 작업을 진행 중이었다(`git status`에 파일 188개, 13:03까지 수정 흔적). 착수 시 `git status --porcelain`을 다시 보고 아래 원칙을 적용한다.

- **수정 중인 파일(`M`/`??`)은 건드리지 않는다.** 2026-09-29 13:30 기준 `.mlua` 목록: `Character/Catalog/{CharacterLifecycleCatalogLogic,CharacterProgressionRepositoryLogic}`, `Economy/Domain/DimensionCrystalSplitLogic`, `Endgame/*`, `Expedition/Policy/ExpeditionDispatchSelectionPolicyLogic`, `Expedition/Presentation/{ExpeditionMaintenanceActionController,ExpeditionPresentationSupport,HeadquartersLeaguePresenter}Logic`, `Expedition/UI/{ExpeditionMaintenanceLifecycleSupport,HeadquartersEnergyPurchaseUI,HeadquartersUI,MaintenanceDetailLayout}Logic`, `Exploration/Catalog/ExplorationRuleCatalogLoaderSupportLogic`, `Exploration/Domain/{DungeonEvent,ManualExplorationNodeDomain,ManualProgressionCargoSupport,ManualRewardSummaryDomain}Logic`, `Exploration/State/PendingJobSupportLogic`, `Exploration/UI/ManualExplorationEventPresentationSupportLogic`, `Facility/**` 8개, `Inventory/Catalog/InventoryOperationCatalogLogic`, `League/**` 16개, `Mail/{Application/GeneralMailLogic,Catalog/MailCatalogLogic}`, `Objectives/Application/ObjectiveProgressLogic`, `Operator/**` 11개, `Player/{Application/EnergyPurchaseApplicationLogic,PlayerResourceComponent,PlayerResourceSupportLogic}`, `Season/**` 10개, `Settlement/{Policy/SettlementRewardPolicyLogic,SettlementLogic,SettlementRewardSupportLogic}`, `Shared/Networking/GameRequestBridgeLeagueLogic`, `Shared/Presentation/{DimensionCrystalTooltipPresenter,PlayerClientSnapshotProjector}Logic`, `Shared/UIShell/Screen/{UILargeScreenLayout,UISafeContentLayout,UIScreenDismiss}Logic`, `Skill/Application/SkillEquipmentApplicationLogic`.
- 데이터: `DataSetManifestData.csv`, Locale CSV 6개, `ContentLocaleKeys.csv`, `RequestRateLimitData.csv`, `SettlementRuleData.csv`, `SkillSystemRuleData.csv`, 리그·상점·보상 CSV 다수, `master/dungeons.json`, `tools/msw/class_roles.csv`가 수정 중이었다. **`DataSetManifestData.csv`는 다른 행만 바뀌어 있으므로 필요하면 한 줄만 고치고(§9.6 H3-d), 나중에 자기 hunk만 스테이징한다.**
- `generate_content_datasets.cjs --check/--publish`는 **지금 실행 불가**다. 병행 세션의 Locale CSV 정렬 미완(`LOCALE_KEY_UNSORTED`)으로 로더가 먼저 실패한다. `--publish`는 병행 세션의 `EventChoiceData.csv`·`DungeonNodeData.csv` 편집을 덮을 수 있으므로 병행 작업이 끝나기 전에는 **절대 실행하지 않는다.** master를 고치면 CSV를 같은 값으로 직접 고치고 manifest 해시만 갱신한다(§9.5-3).
- **Maker는 공유 자원이다.** 13:21에 병행 세션이 이 세션의 Play에서 `EVSTONE PROBE` 스크립트를 실행했다. refresh·stop·clear_logs 전에 상대가 쓰고 있지 않은지 확인하고, 한 context에서 실행 중인 스크립트는 다른 스크립트가 들어오면 중단될 수 있다는 점을 전제로 짧게 나눠 실행한다.
- 커밋은 사용자가 요청할 때만 한다. 할 때는 경로를 지정해 스테이징하고, 공유 파일(`Architecture_Guide.md`·`tests/README.md`·`test_catalog.json`·`probes/README.md`·manifest)은 자기 hunk만 올린다.

### 9.3 전투 결정성 기준값 (H3·H4 공통 비교 기준)

- 2026-09-29 13:21 Maker Play(현재 작업트리, build Error 0·Warning 46)에서 `_CombatDeterminismFixtureLogic`의 계약 검사 16개 전부 true. 시나리오별로 `RunBattle`을 2회씩 돌린 결과(스크립트 `H3FP`):
  - MIXED_ATTRIBUTES `PARTY:52:17:3:0:75:8:569:53:0:0:2:7:7:0:11` repeat=true cues=75
  - TEMP_REDUCTION `PARTY:52:15:3:0:75:8:544:44:0:0:2:7:7:0:11` repeat=true cues=75
  - BOSS `PARTY:63:19:3:0:84:8:869:57:0:0:2:9:9:0:11` repeat=true cues=84
  - MANY_UNITS·RIVAL·ZERO_HP_ENTRY: **수집 중에 세션 종료.** 스크립트는 Maker server_main에서 계속 돌고 있었으므로 normal 로그에서 `H3FP id=` 3줄을 찾는다. 없으면 같은 스크립트를 다시 돌린다(아래).
- 위 3개는 `tools/msw/fixtures/combat_expected_fingerprints.json`(v11)과 같다. 즉 순환 해소 리팩터 뒤에도 전투 결과가 그대로다.
- **주의: Maker의 `execute_script`에서 전투 1판이 약 30초 걸린다.** `RunDiagnostics()` 전체(12판+계약)는 6분 이상이다. 기다리지 않고 다음 스크립트를 넣으면 앞 스크립트가 중단된다(첫 시도가 그렇게 끊겼다). 시나리오별 스크립트:

```lua
local f = _CombatDeterminismFixtureLogic
for i, s in ipairs(f:BuildScenarios()) do
  local a = _HeadlessCombatLogic:RunBattle(s.snapshots, s.encounter, s.seed)
  local b = _HeadlessCombatLogic:RunBattle(s.snapshots, s.encounter, s.seed)
  log("H3FP id=" .. s.id .. " fp=" .. f:BuildFingerprint(a) .. " repeat="
    .. tostring(f:BuildFingerprint(a) == f:BuildFingerprint(b) and f:SameValue(a.cues, b.cues))
    .. " cues=" .. tostring(#(a.cues or {})) .. " ver=" .. tostring(a.simRuleVersion))
end
log("H3FP end")
```

- `node tools/msw/combat_regression.cjs`는 `SOURCE_PIN_PROPERTY_STALE`·`RUNTIME_LOG_STALE`로 실패하는 기존 상태다(소스 핀 b65abd…가 현재 소스 9767a7…와 다름). 지문 값 자체는 같다. H3-d·H4 전투 이관 뒤에는 ① 새 소스 핀을 `CombatDeterminismFixtureLogic.SourcePin`에 반영 ② Maker에서 6시나리오×2회 실행 ③ 로그를 `tools/msw/fixtures/combat_determinism_runtime.log`로 저장 ④ 기대 지문 파일의 `sourcePin`만 갱신(지문 6개는 불변이어야 함) 순서로 게시한다. 지문이 하나라도 달라지면 이관 실수다(값 동일 이관이 원칙).

### 9.4 H3 전체 순서

1. H3-a 변이(§9.5) → 2. H3-b 스킬 각인 개수(§9.6) → 3. H3-d 배치 칸 표(§9.7) → 4. H3-c 줄 단위 예외 등록기(§9.8) → 5. H3 검증(§9.9). H3-c는 H3-a·b·d 뒤에 남은 J8을 등록하므로 마지막에 한다.

- 초안 보관: 이 세션이 쓴 `MutationCatalogLogic.mlua` 재작성 초안은 `%TEMP%/de_h3/MutationCatalogLogic.draft.mlua`에 있고 저장소 파일은 HEAD로 되돌렸다. 초안은 §9.5의 설계를 담고 있으나 **정책 파일·CSV·테스트가 따라오지 않은 상태라 그대로 넣으면 빌드·런타임이 깨진다.** 참고용으로만 쓰거나 새로 쓴다(임시 폴더라 없을 수 있음).

### 9.5 H3-a 변이 던전·난이도 (J8 25 + J6 약 30)

**현재 구조(조사 결과).**
- 데이터는 이미 있다: `MutationDungeonData`(5행)·`MutationRotationData`(20행)·`MutationEncounterPoolData`(20행)·`MutationDifficultyOptionData`(20행)·`MutationRuleData`(3행). 원본은 `master/live_dungeon_catalog.json`의 `mutation` 객체(generator-input, manifest sha256 `ea4ec42e…`), CSV는 `generate_content_datasets.cjs`가 만든다. **다섯 표 모두 `serveronly=true`**다.
- `MutationCatalogLogic`은 `_GameDataRepositoryLogic:GetTable`(ServerOnly)로 읽는다. 따라서 **클라이언트에서는 카탈로그가 늘 비어 있고, 코드의 하드코딩 표가 실제로 쓰인다.**
  - `MutationSchedulePolicyLogic.RotationByDay`(요일별 개방 목록)와 `GetMutationDungeons()`의 5던전 목록 fallback.
  - `MutationDifficultyPolicyLogic.TierPoints`·`DefOptions`·`ResOptions`·`AtkOptions`와 `ComputeTotalScore`의 +3/+2/+2/+2, 보상 배율 fallback 5/3/4.
  - 클라이언트 호출처: `ExpeditionDispatchUILogic`(686·821·1256행 `IsDungeonOpenToday`, 716~735행 `NormalizeConfigMap/NormalizeConfig/ResolveThemeKey`), `ExpeditionDispatchRosterViewSupportLogic:369~375`(개방·점수·보상 요약), `MutationDifficultyEditUILogic:145·260~263`(기본값·점수·보상%).
- 값 대조(모두 일치 확인): CSV 요일표 = 코드 `RotationByDay`(평일 2개씩, 토·일 5개), 옵션 points = 코드 TierPoints(0/2/5/9)·불리언(보급3/함정2/회복2/라이벌2)·단계 points(0/1/2/3), effectValue = DefOptions/ResOptions(0/30/50/100)·AtkOptions(0/20/40/80), 규칙 5/3/4.

**할 일.**
1. `MutationRotationData`·`MutationDifficultyOptionData`·`MutationRuleData`의 `.userdataset`에서 `serveronly`를 `false`로 바꾼다(요일표·난이도 점수·보상%는 이미 클라이언트 UI에 표시되는 공개 값). `MutationDungeonData`·`MutationEncounterPoolData`는 서버 전용 유지. `generate_content_datasets.cjs`의 `queueMeta`는 기존 파일을 덮지 않으므로 생성기 수정은 불필요하지만, 새로 만들 때를 위해 세 표만 `serveronly:false`가 되도록 이름 목록을 받게 고치는 것을 검토한다.
2. `MutationCatalogLogic`: 공개 세 표를 `_DataService:GetTable`로 읽는 `EnsurePublicLoaded()`(양쪽 실행)와, 그것 + 던전·조우 표를 읽는 서버용 `EnsureLoaded()`로 나눈다. 공개 로더는 fail-closed로 검증한다(요일 1~7·정수 sortOrder, 옵션 `fieldId`별 `valueType` 고정표, 필드 누락·불리언 `ENABLED` 행 누락·`LEVEL_0..n` 공백·중복 기본값 거부, 필수 ruleId 목록 누락 거부). `GetRuleValue(id, fallback)`는 없애고 `GetRequiredRule(id)`(로드 실패 시 0 + `log_error`)와 `GetOption(fieldId, optionKey)`를 둔다. 던전·조우 getter에는 `@ExecSpace("ServerOnly")`를 붙인다. `OnBeginPlay`는 양쪽에서 돌게 하고 클라이언트는 공개 로드만 검사한다. `CatalogLogic` 이름이라 `DIRECT_DATA_SERVICE` 규칙에 걸리지 않는다.
3. `MutationRuleData`에 효과 규칙 6행을 **master JSON과 CSV 양쪽에** 같은 값으로 추가한다(생성기는 §9.2 이유로 실행하지 않음). 추가 후 `node -e "const c=require('crypto'),f=require('fs');console.log(c.createHash('sha256').update(f.readFileSync('master/live_dungeon_catalog.json')).digest('hex'))"`로 해시를 구해 `master/manifest.json`의 해당 항목 하나만 고친다(`refresh_master_manifest_hashes.cjs`는 병행 세션의 `master/dungeons.json` 변경까지 승인해 버리므로 쓰지 않는다). JSON은 LF·BOM 없음, CSV는 BOM+LF다. `MutationRuleData`는 manifest `MINIMUM 3`이라 manifest 행 수 수정은 불필요하다.

   | ruleId | unit | intValue | 현재 코드 위치 |
   |---|---|---:|---|
   | SUPPLY_SHORTAGE_START_SUPPLY | SUPPLY | 50 | `MutationDifficultyPolicyLogic.BuildEnvironmentMutation`, `ManualExplorationRunDomainLogic:404`, `AutoExplorationSimulationLogic:349` |
   | SUPPLY_SHORTAGE_MAX_SUPPLY | SUPPLY | 70 | `ManualExplorationRunDomainLogic:403`, `AutoExplorationSimulationLogic:348` |
   | TRAP_OVERLOAD_DAMAGE_BP | BP | 20000 | `BuildEnvironmentMutation` |
   | RECOVERY_REDUCTION_REST_HEAL_BP | BP | 5000 | `ManualExplorationPartyDomainLogic.ApplyRecoveryAttenuation`의 `math.floor(adjustedBp / 2)` → `math.floor(adjustedBp * 규칙 / MANUAL_BP_FULL)`(정수 입력에서 같은 값) |
   | RIVAL_BUFF_POWER_PERCENT | PERCENT | 125 | `ManualExplorationRunDomainLogic:408`, `AutoExplorationSimulationLogic:354` |
   | RIVAL_BUFF_MOBILITY_FLAT | FLAT | 1 | 같은 두 곳의 `(party.mobility or 1) + 1` |

4. `MutationSchedulePolicyLogic`: `RotationByDay` 속성과 5던전 fallback 목록을 지운다. `IsDungeonOpenToday`는 변이 던전이면 `_MutationCatalogLogic:GetOpenDungeonIdsForDay(day)`만 보고, 카탈로그를 못 읽으면 **닫힘(false)**. `GetOpenDungeonsToday`도 같다. `GetMutationDungeons/GetMutationDungeon`은 카탈로그 위임(서버). 요일 계산(`18000000`·`86400000`·`(dayNum + 3) % 7 + 1`)은 J2라 그대로 둔다. `GetDayName`은 숫자가 없으므로 유지.
   - **확인할 것:** fallback이 쓰던 locale key `ui.manual.mutation.dungeon.{forest,lava,snow,ruins,canyon}_{name,summary}` 10개는 이 파일 외에 참조가 없다(2026-09-29 grep). 참조를 없애면 `audit_localization`/`audit_release`가 고아 키로 실패할 수 있다. 결과를 보고 ① 키를 `LocaleAdventureData.csv`·`ContentLocaleKeys.csv`에서 지우거나(병행 세션이 이 두 파일을 수정 중이면 대기) ② 던전 표시 이름을 locale로 옮기는 별도 작업으로 넘긴다. CSV `displayName`이 한국어 원문이라는 점도 같이 기록돼 있다.
5. `MutationDifficultyPolicyLogic`: 네 속성 표를 지우고 카탈로그 옵션으로 계산한다.
   - `GetOptionPoints(fieldId, optionKey)`, `GetLevelPercent(fieldId, level)`(`LEVEL_<n>`의 `effectValue`) 메서드 추가. `ComputeTotalScore`는 tier·불리언(`ENABLED`)·단계 옵션의 points 합.
   - `NormalizeConfig`의 유효성 검사(`DefOptions[x] == nil` 등)는 `GetOption` 존재 여부로. 카탈로그가 없으면 기본값으로 정규화되고 `ValidateConfig`가 비기본 설정을 거부한다(fail-closed).
   - `ResolveEntryConfig` 첫 줄에 `if not _MutationCatalogLogic:EnsureLoaded() then return {ok=false, code="MUTATION_CATALOG_UNAVAILABLE"} end`(변이 던전일 때만). 코드는 `SystemTextData`/locale 문구가 필요한지 확인한다.
   - `GetExp/DropRate/MesoMultiplier` → `GetRequiredRule`. 효과 규칙 getter `GetSupplyShortageRule()`·`GetRivalBuffRule()`·`GetRestHealBp()` 추가.
   - 속성 표를 직접 읽는 외부 코드를 메서드 호출로 바꾼다: `AutoExplorationCombatLogic:195~199`, `PlayerRunStateSupportLogic:960~964`(둘 다 `.DefOptions[...]`·`.ResOptions`·`.AtkOptions` 읽음, 병행 세션 목록에 없음).
   - `ResolveEncounterGradeOrder`의 LOWER=1…HIGHEST=4는 H3에서 옮기지 않는다(원장 J6 2건, H4에서 `DungeonCatalogData.gradeOrder`로 해석하는 방안 검토).
6. 테스트 갱신:
   - `tools/msw/mlua_test_harness.py`의 `create_harness()`는 `MutationDifficultyPolicyLogic`·`MutationSchedulePolicyLogic`을 미리 올리지만 `MutationCatalogLogic`은 올리지 않는다. 카탈로그를 필수로 만들면 이 둘을 쓰는 다른 회귀가 깨지므로, 하네스에 CSV 기반 `_DataService` 포트(공개 세 표만)와 `MutationCatalogLogic` 로드를 추가한다(기존 `ExplorationNumericRuleData` 포트와 같은 방식). 하네스는 공유 파일이므로 `git status`로 병행 수정 여부를 먼저 확인한다.
   - `tests/exploration/mutation_catalog_boundary_regression.py`: `GetRuleValue`→새 API, `RotationByDay` 주입 사례 유지, 누락 시 거부 사례(필수 규칙 1개 삭제·레벨 공백·옵션 필드 누락)와 "카탈로그 없음 → 변이 던전 닫힘" 사례 추가.
   - `tests/exploration/mutation_entry_contract_regression.py:73`의 `AtkOptions[3].percent` 검사는 다른 여러 줄 속성으로 바꾸고, `GetLevelPercent('monsterAtk',3)==80` 검사를 추가한다.
   - `tests/exploration/mutation_gameplay_regression.py`도 같은 다섯 표를 읽으므로 실행해 본다.
7. 결과 예상: `MutationSchedulePolicyLogic` 28 → 3(J2만), `MutationDifficultyPolicyLogic` 22 → 약 4, 효과 위치 파일에서 추가 10여 건 감소.

### 9.6 H3-b 스킬 각인 개수 검증 (J8 6)

- `Skill/Catalog/SkillEconomyCatalogLogic.mlua`: 163행 `enabledCount ~= 37 or #poolBySlot.WEAPON ~= 11 or … ~= 13`, 114행 `enabledCount ~= 9 or totalProbabilityBp ~= 10000`, 93행 `rank > 9`, 376행 `for i = 1, 9 do`(등급 추첨 반복).
- manifest가 이미 `EngravingOptionPoolData 37 EXACT`, `EngravingRuleData 9 EXACT`를 소유한다. 코드 쪽은 "행 수는 manifest, 코드는 구조 불변식"으로 바꾼다: 풀은 슬롯 3종 각각 활성 1행 이상 + 비활성 없이 전 행 활성(현재 의미 보존: `enabledCount == 로드한 행 수`), 등급은 rank 1..N 연속·N = 로드한 행 수, 확률 합 = `BASIS_POINTS`(10000은 bp 척도, H2에서 J2). 376행 반복 상한은 로드한 등급 수로.
- 슬롯별 11/13/13이 다른 곳(UI 격자·각인 스크롤 상점 등)에서 전제되는지 `grep -r "EngravingOptionPool\|poolBySlot"`로 먼저 확인한다. 전제하는 곳이 있으면 그 개수도 데이터에서 파생시킨다.
- 테스트: `tests/economy/engraving_refine_regression.py`는 병행 세션이 수정 중이다. 새 사례는 별도 파일(예: `tests/economy/engraving_catalog_count_regression.py`)로 만들고 `test_catalog.json`·`tests/README.md`에 등록한다.

### 9.7 H3-d 배치 기본 칸·공유 보스 칸 (J8 20)

- 대상: `PlacementCombatGridLogic.DefaultCell`의 `{19,27,35,11,43}`/`{22,30,38,14,46}`, `SharedBossCombatPolicyLogic.BossAnchorCell`의 21과 `SlotAnchorCell`의 3×3 표.
- **주의: `DefaultCell`은 클라이언트에서도 불린다**(`Replay/PlacementCombatPresenterLogic.mlua:674`, cue에 cell이 없을 때). `CombatSpatialRuleData`와 `CombatSpatialCatalogLogic`은 ServerOnly다. 선택지:
  - (a) 서버 cue에 항상 `cell`이 있는지 확인하고(`HeadlessCombatResultLogic` SPAWN cue), 있으면 클라이언트 fallback을 제거한 뒤 서버만 데이터를 읽는다.
  - (b) 칸 표를 client-safe 표로 둔다.
  - (a)가 가능하면 (a)로 하고, 확인 근거를 이 절에 기록한다.
- `CombatSpatialRuleData.csv`에 행 추가(값·min·max·note 형식). 예: `PARTY_DEFAULT_CELL_1..5`, `MONSTER_DEFAULT_CELL_1..5`, `SHARED_BOSS_ANCHOR_CELL`, `SHARED_BOSS_SLOT{1..3}_CELL{1..3}`(20행, 범위 1~56). `CombatSpatialCatalogLogic`이 manifest 행 수(`ManifestRows`)와 필수 ID를 검사하므로 필수 목록에 추가하고, **`DataSetManifestData.csv`의 `CombatSpatialRuleData` 행 `minRows` 29 → 49를 그 한 줄만 고친다**(§9.2).
- 그 밖의 칸 기하(`-516.2 + column * 137.75 …`, `CellCount 56`·`Columns 8`·`TeamColumns 4`)는 H1 판정대로 J6이지만 판 모양 자체다. H3에서는 옮기지 않고 H4 전투 계수 단계에서 판단한다(값 변경은 판 전체 재설계라 사실상 코드 유지 후보).
- `PresentationAnchor`의 `x=0.50,y=0.25`…는 원장에서 J6("positionMilli 입력")으로 판정했으나 **틀렸다.** 실제 `positionMilli`는 `cellResolver(cell)`에서 오고, 앵커는 `PlacementCombatPresenterLogic:704~706`의 화면 배치에만 쓰인다. H3-c 재판정에서 J1로 고치고 원장 판정 규칙(`FINDINGS`의 `x\s*=\s*0\.\d+` 행)을 삭제한다.
- 변경 후 §9.3 절차로 지문 6개 불변 확인.

### 9.8 H3-c 줄 단위 예외 등록기

- 계획 §4.3대로 "정확한 파일·메서드·원문·값"을 fixture에 등록하고, 분류기가 그 줄의 그 값만 `registeredExceptionNumbers` 버킷으로 옮긴다. 파일·메서드 전체 면제는 금지.
  - fixture 예: `tools/msw/fixtures/tuning_line_exceptions.json` — 항목마다 `file`·`method`·`value`·`occurrence`·`source`(공백 정규화 원문)·`judgement`(J1~J5)·`reason`·`registeredAt`.
  - `hardcode_inventory.cjs`는 기존 규칙 → H2 규칙 뒤, 튜닝 후보로 떨어지기 직전에만 대조한다.
  - 테스트: 원문이 바뀌면 등록이 풀려 다시 튜닝 후보가 된다 / 존재하지 않는 등록 항목(stale)은 실패 / J6~J8 판정 항목은 등록 거부 / 같은 줄의 다른 값은 영향 없음. 선택 게이트 입력 지문(`audit_release_select.cjs`의 TUNING 입력 목록)에 fixture를 추가한다.
- 등록 1순위: `Skill/Catalog/SkillSourceCatalogLogic.mlua`의 `GetCombatRule` 표와 `firstJobCode` 100~500(원장 J8 65·J6 4).
  - `DATA_EDIT_HERE.md`와 `SkillDefinitionCatalogLogic:ResolveRetiredSlotSkill`·`CharacterDomainLogic:BackfillCharacterSkills`에 따르면 `unique_first_job_*`는 로드 때 10계열로 전환되는 **은퇴 호환 정의**다. 남은 호출처(`PlacementCombatManaLogic:15·20`, `SkillDescriptionPresenterLogic:470`, `PresentationAssetCatalogLogic:404·424`, `SkillDefinitionCatalogLogic:332·356`, 배치 전투 presenter 2곳, `TestingFixtureRunnerLogic`)가 과거 저장 스냅샷·리플레이 해석용임을 확인한다.
  - 확인되면 §2 예외(J3 "저장본 재현용 옛 계수")로 판정을 바꿔 등록한다. 신규 획득 경로에서 이 표를 읽는 곳이 있으면 등록하지 말고 보고한다.
- 그 밖의 후보: 원장 J1~J5인데 H2가 못 옮긴 305건 중 코덱 내부 계수(`PersistenceTextKeyCodecLogic`·`ExplorationJournalCodecLogic` 등 J3 126)와 fixture 외 Maker 시험값(`SkillShowcaseUILogic` 12·`GameRequestBridgeMakerTestingSupportLogic` 9 등 J5 25). 등록은 H4가 끝난 뒤 남은 수를 보고 판단해도 된다.

### 9.9 H3 검증 (마친 뒤 한 번에)

1. `node --test tools/msw/tests/tooling/retained_number_patterns.test.cjs tools/msw/tests/tooling/codec_algorithm_numbers.test.cjs tools/msw/tests/tooling/incremental_release_audit_execution.test.cjs tools/msw/tests/tooling/dependency_cycle_ratchet.test.cjs`
2. `python -B tools/msw/tests/exploration/mutation_catalog_boundary_regression.py`, `mutation_entry_contract_regression.py`, `mutation_gameplay_regression.py`, 새 각인 개수 테스트, `python -B tools/msw/tests/storage/content_manifest_startup_regression.py`
3. `node tools/msw/audit_release.cjs`의 failures에 `MASTER_FILE_HASH`가 없는지 확인한다(`lib/audit_master_data.cjs`는 라이브러리라 단독 실행하지 않는다). `node tools/msw/audit_localization.cjs`로 고아 키를 확인한다.
4. 순환 래칫: 새 호출(`AutoExplorationCombatLogic`→`MutationDifficultyPolicyLogic` 등)이 SCC를 만들지 않았는지 `node tools/msw/probes/dependency_cycle_snapshot.cjs`로 확인(순환 0이 현재 상태).
5. Maker: refresh → build Error 0 → Play → normal 로그에 `DE-DATA MUTATION_*` 오류 없음 → `Navigate("OPEN_SQUAD_FORMATION")` 후 변이 던전 개방 표시·난이도 편집 점수 로그 확인(R1·R2 규칙) → server_main에서 `_MutationDifficultyPolicyLogic:ComputeTotalScore({monsterTier='HIGHEST',supplyShortage=true,trapOverload=true,recoveryReduction=true,physicalDef=3,magicRes=3,monsterAtk=3,rivalBuff=true})==27`, client에서 같은 값 로그 → §9.3 지문 6개.
6. `tuning_candidate_ledger.cjs --write`, `hardcode_inventory.cjs --summary`로 감소량 기록, §9.12 표 갱신.

### 9.10 H4 순서와 파일별 메모 (병행 세션 파일 제외)

값은 그대로 옮기고, 기존 규칙표에 행을 추가하는 것을 우선한다(§4.1). 영역마다 값 대조 테스트 → 원장 재생성 → Maker 확인. 괄호는 2026-09-29 기준 튜닝 후보 수.

1. **공유 보스** — `Exploration/Domain/SharedBossEncounterDomainLogic`(39), `Combat/Policy/SharedBossCombatPolicyLogic`(나머지 12), `Exploration/Domain/SharedBossClockSupportLogic`(8).
   - 이미 있는 행과 중복된 코드: `SHARED_BOSS_MAX_SLOTS=3`(`ExplorationNumericRuleData`) ↔ 코드 `property integer MaxSlots = 3`, `SHARED_BOSS_THREAT_SWITCH_NUMERATOR=110` ↔ `score * 100 > baseline * 110`, `SHARED_BOSS_MS_PER_DUNGEON_TICK=1000` ↔ 시계 `1000`.
   - 남은 값: `maxTicks 2400`(6곳), 기본 스탯 `attack 30/magic 30/defense 10/resist 10/maxHp 100`, 보스 손실 `loss = 5`, 보상 가중 `4000/3000/3000`, `score >= 0.1`, 시계 `maxGauge 299`·`ready 100`·`stepMs 50`·`guard < 20000`.
   - 받을 곳은 `ExplorationNumericRuleData`(MINIMUM이라 manifest 수정 불필요, `SHARED_BOSS_` 접두사).
   - `resourceScore = 1500` 등 `_ExplorationRuleCatalogLogic:GetInteger(...) or 1500` 형태는 fallback 삭제(fail-closed)만 하면 된다.
2. **전투 계수** — `Combat/Domain/UniqueSkillEvolutionCombatLogic`(17), `MonsterSkillCombatLogic`(13)·`MonsterSkillPassiveLogic`(11)(`statusSec + 3`, `thresholdBp or 3500`, `storeCapBp or 6000`, `curseBp or 1500`, `hp <= maxHp*.3` 등), `PlacementCombatManaLogic`·`CombatManaStateLogic`(둘 다 `MaxMp = 3`·`DamageTakenGain = 0.5`로 **중복**, 0.75초 재획득 간격), `HeadlessCombatEffectLogic`/`VitalEffectLogic`의 `thresholdBp or 3500`.
   - `SkillMasteryScalingLogic`(9)의 기본값 2000/6000/1500은 `DATA_EDIT_HERE.md`에 "미작성 기본값 2000/6000, 1500/3초, 3초"로 문서화돼 있다. `MonsterSkillCatalogLogic` 상한 표와 함께 `CombatRuntimeRuleData`(EXACT 104 → manifest 1행 수정 필요) 또는 `SkillSystemRuleData`(병행 수정 중) 중 하나로 옮긴다. 상한은 로더 검증 계약이라 J4 성격인지 H1 판정을 다시 본다.
   - `PlacementCombatGridLogic`의 `speedBp * 1.15`(추격 가속)도 이 단계.
   - 전투 파일은 모두 §9.3 지문 비교 대상이다.
3. **챔피언스** — `Champions/Domain/ChampionsMatchRosterDomainLogic`(34: 기본 스탯 1000/100/40/500, 역할 배율 1.5/0.8/1.3, `baseStat` 최소 5·`avgPower/10`, `defense*0.08`), `ChampionsMatchDomainLogic`(17: 전략 배율 100/110/120/130, 보관 20, 준비 시간 1000/60000, 보스 승 판정 `seed % 3`·`% 7`, 토큰 5개), `ChampionsBracketDomainLogic`(5: 기본 순위 6). 받을 곳 `Champions*Data`/`ChampionsRuleData`(manifest 모드 확인).
4. **탐험 환경·보상** — `ManualExplorationRunEnvironmentSchemaSupportLogic`(붕괴 180·경고 30/15·legacyPacing 100/10/5는 모두 v1 저장본 호환 J3로 코드 유지; 현행 v2는 이미 데이터 tick 규칙 사용), `ExplorationFrozenLayoutSupportLogic`(180/30/15 중복), `DungeonExperienceLogic`(보너스 상한 2000·반올림 5000), `DungeonExplorationRulesLogic`(8), `ManualExplorationRunDomainLogic`(나머지), `AutoExplorationDecisionLogic`, `ExplorationRuleCatalogLoaderLogic`(7: `50000`·`10000` 상한은 로더 계약이라 J4 재판정 후보). 받을 곳 `ExplorationNumericRuleData`.
5. **미니게임 표현(서버 점수에 영향)** — `ManualExplorationMiniGame{Timing,Hazard,Motion}Logic`(22·15·10). 서버가 `clientScore`로 받아 clamp하는 점수 식(`0.72 + 0.20 * accuracy`, 목표 범위 95~285, 판정 0.7/0.97)은 client-safe `ManualPresentationRuleData`로 옮긴다.
6. **문의·LiveOps·진단 운영 정책(J7)** — `Support/**`(Application 27·Discord 21·Inquiry storage 15·Policy 15·UI 15·CaseDiscord 9), `LiveOps/Application/{LiveOpsObservation,LiveOpsAnalytics}Logic`, `Shared/Common/DiagnosticLogLogic`, `Mail/Application/PersonalMailDeliveryLogic`, `Shared/Persistence/PlayerSaveCoordinatorComponent`(checkpoint 30초·대기 0.05·30초 제한).
   - 먼저 기존 `RequestRateLimitData`·`SharedStoragePolicyData`·`PersistenceRuntimePolicyData`에 같은 뜻의 행이 있는지 대조한다.
   - 없으면 운영 정책 표를 새로 만든다(예: `SupportPolicyData`, `LiveOpsPolicyData`: 새 `.userdataset`+CSV+manifest+`class_roles.csv` CATALOG+로더+스키마 테스트).
   - **manifest·`class_roles.csv`가 병행 수정 중이면 새 표 생성은 대기한다.**
   - `Operator/**`는 병행 세션 파일이라 제외.
7. **저장 한계 대조(J7 48, 값 변경 금지)** — `LiveExplorationCheckpointStorageLogic`(세그먼트 12000·인라인 49152는 이미 `GetLimit(name, fallback)` 구조), `ExplorationCheckpointStorageLogic`, `ExplorationJournalStorageLogic`, `SharedStorageLogic`(LKG 256·2MB), `AutoSnapshotRetentionLogic`. `PersistenceDomainData`·`SharedStoragePolicyData`에 같은 값이 있으면 그 값을 읽게 하고, 없으면 코드 유지 + 공학 한계(J4)로 재판정한다. 이 단계는 DB 크레딧 비교(`credit_connected_bootstrap_probe`, 의존 순환 계획 §9.4.4의 빠른 게이트)를 같이 돌린다.
8. **병행 세션 종료 후**: 시설·리그·상점·운영자·정산·`PlayerResourceSupportLogic`·`PlayerClientSnapshotProjectorLogic` 등 §9.2 목록 파일.

### 9.11 H5로 넘길 때

- H4 뒤 `audit_release.cjs --check TUNING_CANDIDATE_REGRESSION --subject "<global>" --state <상태표>`가 PASS면 `audit_baseline.json`의 `tuningNumberCandidatesExFixture`를 실측값으로 **내린다.**
- 143을 넘으면 §9.8 등록기로 J1~J5 잔여를 등록하거나 추가 이관한다. 기준선을 올리는 변경은 금지.

### 9.12 진행 기록 (다음 세션이 이어 적는다)

| 날짜 | 단계 | 튜닝 후보 | 비고 |
|---|---|---:|---|
| 2026-09-27 | H2 완료 | 1491 | §8 |
| 2026-09-29 | H3 착수 조사 | 1495 | 순환 해소 뒤 재측정. 코드 변경 없음. 지문 3/6 수집(§9.3) |
| 2026-09-29 | H3-a 구현·호스트 검증, Maker 대기 | 1440 | 기존 값 6개 이관·공개 카탈로그 통합. 호스트 42건 통과, 기준선 143 유지 |

### 9.13 이번 재개 상태 (2026-09-29)

- 🟡 H3-a: 공개 일정·난이도 옵션·보상/효과 규칙을 `EnsurePublicLoaded`로 원자 로드한다. 공개 세 표는 client-safe이며 던전·조우 표는 서버 전용을 유지한다. 중복 수치 표와 합성 던전·조우 fallback을 제거했고, 기존 값 그대로 master·CSV에 효과 규칙 6행을 추가했다. 서버 입장은 카탈로그 준비 실패를 거부한다. Maker 미검증이므로 단계 완료는 아니다.
- 원장 재생성 후 튜닝 후보 1495 → 1440, retained 판정 미대조 0·위반 0. 기준선 143은 유지한다.
- 호스트 검증: 공개 카탈로그 경계 9건, master/CSV 값·공개 범위 대조 1건, 입장·저장 계약 12건, 변이 게임플레이 9건, 시작 manifest 11건 통과(합계 42). 의존 순환 0. 이전 순환 해소로 바뀐 설정 도메인·권한 도메인·자원 델타 의존성을 테스트 하네스에 맞췄다.
- `audit_localization.cjs`는 FAIL: Economy/Operations locale 정렬, monster_info·crystal 키의 route 미등록, 상점 상품 source 불일치. 해당 CSV는 시작부터 수정 중인 병행 작업 영역이라 정렬/생성/삭제하지 않았다. 제거된 변이 fallback의 locale 키도 공유 CSV 정리 시 함께 검토한다.
- 문서: `Architecture_Guide.md`, 부록 16, `DATA_EDIT_HERE.md`에 공개 데이터 소유권과 편집 위치를 반영했다.
- 병행 작업 종료 여부를 질문한 상태다. §9.2의 Maker 충돌 방지를 위해 stop/refresh/play/clear_logs는 아직 호출하지 않았다. 로컬 수정은 Maker에 미반영이다.
- 남음: H3-a 고아 locale 정리·Maker 검증, H3-b/d/c, H4, H5. 완료나 게이트 통과로 판정하지 않는다.

### 9.14 최종 정리 (2026-09-29)

이 절이 현재 상태의 정본이다. §8~§9.13은 각 작성 시점의 경과 기록이며, 그 안의 미수집·대기·병행 작업 메모는 현재 작업 지시가 아니다.

| 단계 | 상태 | 최종 결과 |
|---|---|---|
| H0 기준 확보 | ✅ | 줄 단위 원장·기존 전투 지문 확보, 과거 지표 불일치 서술 정정 |
| H1 판정 | ✅ | 현행 retained 2,981건 모두 J1~J5 근거 일치, 미대조·위반 0 |
| H2 분류 | ✅ | 표현·플랫폼·형식·공학 한계를 구분. 파일/메서드 전체 면제 없음 |
| H3 콘텐츠 | ✅ | 변이 공개 투영·각인 행 수·전투 배치를 카탈로그/manifest로 이관 |
| H4 밸런스·운영 | ✅ | 전 영역 이관·호스트/화면 경로 확인, 최종 6종×2회 전투 지문·28개 계약 통과 |
| H5 게이트 | ✅ | 정식 selector PASS_NEW, actual=0 / limit=0. 기준선 143→0, 파일별 증가 경고 추가 |

#### 이관 결과와 유지한 계약

- 전투·공유 보스·탐험·마나석·챔피언스·리그·시설·계승·문의·운영 정책을 데이터로 옮겼다. 기존 정책에 같은 값이 있으면 중복 행을 추가하지 않고 재사용했다. 잘못된 가격/용량 fallback은 제거하고 정책 미준비 상태를 거부한다.
- 최종 주요 표: CombatRuntimeRuleData 127행, CombatSpatialRuleData 54행, ExplorationNumericRuleData 379행, ChampionsRuleData 55행, LeagueRuleData 34행, 공개 SupportPolicyData 41행·OperationsPolicyData 98행.
- 전투 격자 좌표 5개는 판정에 영향을 주므로 millipixel 정수로 이관했다. 56칸 모두 기존 좌표·positionMilli와 동일하다. 기본 배치 20칸도 데이터 소유이며, 판의 저장 인덱스·진영 형식은 유지한다.
- 치료 반올림 단위/최소 금액 100/100·가동 침대 5칸, 에너지 레벨 보상 100·구매 상한 1,000묶음, 비상탈출 보존 10종은 각각 기존 생애/자원/탐험 표에 연결했다. 가동 침대를 줄여도 기존 침대 인덱스의 치료 완료·취소는 유지된다.
- 계승은 공개 SkillGradeEconomyData·SkillSlotUnlockData를 원자 검증한다. 고유 스킬 네 단계 경계는 parametersJson의 기능 값으로, 보스 추가 스킬 등급은 BOSS_EXTRA_SKILL_GRADE_JSON으로 옮겼다. 현재 단계별 효과·등급 매핑은 유지했다.
- v1 붕괴/경고 턴, 구 frozen 우편/작업/리플레이 해석, 코덱·물리 조각 한계는 J3/J4 계약으로 남겼다. 연출·색상·UI 좌표는 사용자 결정대로 코드에 둔다.
- 최종 inventory: 697파일, 튜닝 후보 0, 개별 원문 예외 955, 표현 1,308·플랫폼 448·형식 163·공학 한계 107. 개별 예외는 파일·메서드·원문·값·순번이 모두 같아야 적용되며 stale/중복/J6~J8 등록은 실패한다.

#### 검증

- 정식 선택 감사는 먼저 actual=0 / limit=143으로 통과한 뒤 기준선을 내렸다. 마지막 소스 변경 후 NEEDS_RECHECK 사유를 기록하여 **actual=0 / limit=0, PASS_NEW**로 새로 실행했다. 과거 PASS_REUSED를 최종 실행 근거로 쓰지 않았다. 파일별 경고 0.
- **최종 Maker 17:44:10~17:50:38**: 6종×2회 모두 기존 지문·전체 cue 일치, 계약 28개 true, dropped=0, SUMMARY ok=true. 빌드 Error 0·Warning 48, 런타임 Error 0. 실행 전후 `sourcePin=0149e3b57ea62df701e4802d9ce873a58700021ec989b6ee1a55d26f8f14af4a` 동일, `combat_regression.cjs` PASS. 기대 지문 값은 유지하고 실제 로그와 소스 메타데이터만 갱신했다. 직전 실행 중 다른 작업의 표현 리소스 CSV 변경을 발견하여 그 실행을 최종 근거로 쓰지 않았고, 사용자 파일 수정 중지 확인 후 최신 리소스로 재검증했다. Maker는 stop하여 편집 모드로 복귀했다.
- Maker Navigate: 치료소 OPEN_LIFECYCLE → MODAL/LIFECYCLE, 리그 OPEN_LEAGUE_ENTRY → MODAL/LEAGUE_ENTRY의 TRANSITION_DONE·OWNER_INVARIANT_OK·서버 응답 OK를 확인했다. 이후 별도 조회에서 clinicSlots=5/action5=true, rosterSize=3/required=3/candidates=12, energyMaxBundles=1000을 확인했다. 계승 1·4 허용/5 비허용, 서버 우편 100·영수증 256·타임아웃 12·치료 100/100/5·보스 RARE/EPIC/LEGENDARY/ULTIMATE도 확인했다.
- 앞선 Navigate 검증: 변이 편집 점수 27·공격 80, 챔피언스 명단 9/기본 HP 1000·공격 100·방어 40, 문의 화면 진입, 미니게임 화살 6초/피격2/점수60 및 자물쇠 무입력5회/점수0·submitted=false. 표현 내용의 시각 판독을 주장하지 않는다.
- 호스트: 분류/정확한 예외/파일 경고/증분 실행 23건, 정책 경계 9건, 운영 정책 5건, 문의 정책 5건, 각인 카탈로그 5건, 치료소 19건, 시작 manifest 11건 통과. 전투 격자 5건·기본 전투 4건·고유 효과 8건·계승 방어 피해 8건·계승 전투 6건, 리그 2+7+10건, 챔피언스 4건, 탐험 3+12+4건, 마나석 변경 전 실제 함수 528개 입력 대조도 통과했다.
- 저장 자원 고갈 회귀는 30건 중 우편 fixture의 누락된 정책 의존성을 수정했고, 나머지 29건 및 해당 1건 재실행이 통과했다. 지연 fact drain·영수증·정제·은퇴/치료 재시도 테스트도 현행 의존성으로 검증했다. 제품 동작을 테스트 기대값에 맞추어 바꾸지 않았다.
- 순환 의존·상호 의존은 0. 새로 도입한 반복 카탈로그 조회 2개는 루프 밖으로 이동하고 경계/호출 횟수 테스트로 확인했다. 전체 hot-path 감사의 나머지 8개는 HEAD에도 동일한 ManualExplorationRunDomainLogic·AutoExplorationSimulationLogic 각 4개이며 이번 이관의 증가분은 0이다.

#### DB 크레딧 불변식의 근거와 범위

이관은 UserDataSet과 메모리 캐시만 사용한다. DataStorage 호출 지점은 전후 92개로 동일하며, 호출 시점·저장 키·수명·업무 영수증 정책을 새로 설계하지 않았다.

- 문의 500묶음 동일 입력의 실제 변경 전/후 함수 대조: Get 3회/12,705바이트, BatchGet 1회/403,882바이트, TransactSetByInfo 1회/416,652바이트로 동일(최종 재실행 값).
- 변경 전 저장·운영 소비자 소스를 임시 입력으로 재사용하여 최초 접속 13개 도메인과 정상 dirty flush를 비교했다. QuestProgress·AchievementProgress·GameplayFactOutbox의 지연 저장을 포함해 **계산 Get 45 / Set 21 / Delete 0, native 호출 23회**가 전후 같고, 도메인 내용·물리 레코드 10개의 내용/바이트 크기도 같았다. 정상 flush 비용 Set 1·호출 1도 양쪽에 포함했다. 호스트 JSON 키 순서는 고정했고 envelope 키 순서 차이는 내용/UTF-8 크기를 별도로 대조했다.
- 이는 통제된 호스트 포트의 비용/내용 비교이며 게시 월드의 실제 청구 계측은 아니다. 별도 credit_full_flow_probe --actual-lifecycle는 현재 LOGIN fact의 지연 저장과 맞지 않는 “첫 로그인 직후 dirty 없음” 전제에서 중단됐다. 그 도구나 전체 출시 감사를 PASS로 보고하지 않는다.

#### 문서·재발 방지

계획서, Hardcode_Tuning_Exceptions.md, DATA_EDIT_HERE.md, Architecture_Guide.md, 부록 08·16, 테스트 목록을 실제 소유권·편집 위치·검증 범위와 맞췄다. Archive·.ai-bridge와 다른 작업의 GameCatalog/표현 리소스는 변경하지 않았다. 일회성 소스 복사본·대조 로그는 시스템 임시 폴더에만 두었고, 재사용하는 전투 로그/기대 지문·원장·경계 fixture와 회귀 테스트만 기존 저장소 위치에 남겼다.

전체 출시 감사는 이 작업의 통과 판정과 구분한다. 앞서 확인한 넓은 몬스터 회귀의 7개 실패는 이관 전 상수를 복원해도 같았으며, UI 소유권 테스트 일부에는 별도 리팩터 후 하네스 의존성 누락이 남아 있다. 이 작업의 완료는 위 범위의 데이터 이관·동작 보존·튜닝 게이트에 한정한다.
