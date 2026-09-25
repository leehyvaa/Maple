# DungeonExplorers 라이브 콘텐츠 확장성 구현 개선 계획서

- 문서 버전: 1.0
- 작성일: 2026-09-23 (KST)
- 대상 저장소: `C:\DungeonExplorers`
- 코드 검토 기준 HEAD: `14a6978f5a1b0b3f6cddf068bacc7ae85f839d1d`
- 목적: 던전·몬스터·재료·장비·소모품·던전 기믹·고유 스킬·일반 스킬을 반복 추가할 때, 기존 게임과 저장 데이터를 훼손하지 않고 작은 범위의 데이터/동작 구현으로 확장할 수 있게 한다.
- 이 문서는 구현 지시서다. 아래 신규 파일·열·메서드·오류 코드는 **제안 계약**이며 이미 존재하거나 실행 검증을 통과했다는 뜻이 아니다.
- 검토 방식: 현재 소스·CSV·생성기·기존 테스트 경로를 읽어 작성했다. 이번 계획서 작성에서 제품 코드 수정, 테스트 실행, Maker 실행, 게시·배포는 하지 않았다.

## 0. 구현 에이전트에게 주는 최상위 실행 계약

### 0.1 최종 목표

현재 게임의 콘텐츠와 플레이 결과를 유지하면서 다음을 달성한다.

1. 기존 등급·테마에 던전을 더 넣을 때 생성기 안의 던전 목록을 수정하지 않는다.
2. 정상적인 N번째 몬스터와 대응 일반 스킬을 추가할 때 106 같은 고정 총개수를 수정하지 않는다.
3. 기존 동작을 재사용하는 고유 스킬 계열을 추가할 때 공통 전투 코드의 계열 ID 분기를 수정하지 않는다.
4. 새 재료·소모품이 등록·보유되어 있는데도 목록에 누락되는 일을 막는다. 기존 사용 동작을 재사용하는 소모품은 데이터와 표시 리소스로 추가한다.
5. 지원하지 않는 장비 옵션·스킬 동작·기믹은 제작/로딩 단계에서 정확한 위치를 포함한 오류로 거절한다.
6. 새 콘텐츠 추가, 획득 중단, 업데이트, 호환 가능한 롤백에서 소유 ID·수량·숙련도·진행 상태를 임의로 바꾸지 않는다.
7. 새 콘텐츠의 정의→검증→화면→획득→사용/전투→저장→재접속 연결을 격리된 추가 테스트로 증명한다.

**카탈로그 로드 성공만으로 완료 처리하지 않는다.** 원장에 등록됐다는 사실, 화면에 보인다는 사실, 실제 효과가 실행된다는 사실, 저장 후 복원된다는 사실은 각각 검증한다.

### 0.2 유지할 기획과 이번 작업의 비목표

| 반드시 유지할 것 | 이번 작업에서 하지 않을 것 |
|---|---|
| 몬스터 1종 ↔ 대표 일반 스킬 1개라는 현행 공유 스킬 모델 | 몬스터와 무관한 일반 스킬 체계나 1몬스터 다중 스킬 체계 신설 |
| 고유 스킬 계열당 5단계, 전승·승급·슬롯·MP 현행 규칙 | 6단계, 새 등급, 새 장비 슬롯, 새로운 전투 규칙 도입 |
| 기존 몬스터·스킬·장비 수치, 획득 확률, 경험치, 재화량 | 밸런스 임의 조정, 상한을 크게 올려 문제를 숨기는 수정 |
| 원장, 기존 UoW, 영수증, 요청 권한·중복 방지 | 별도 지갑/인벤토리/저장 시스템, 범용 관리자 우회 지급 |
| 실제 서버·월드·세션 수명은 MSW 책임 | 자체 계정 lease/TTL·세션 잠금·강제 소유권 인계 |
| 현재 출시 콘텐츠 ID와 호환 별칭 | ID 개명·재번호화·다른 뜻으로 재사용 |
| 기존 콘텐츠를 정식 업데이트로 전달하는 방식 | 실행 중 월드에 CSV를 즉시 주입하는 핫 리로드 서비스 |
| 기믹의 기존 효과 조합과 실제 실행 코드 | 범용 스크립트 언어/플러그인 엔진/원격 코드 실행기 |
| 폐기된 치료제·승급 가속권 등의 비활성 상태 | 목록 일반화를 핑계로 폐기된 콘텐츠 재노출·재판매·재사용 |

### 0.3 작업 허용 범위와 금지 사항

- 실제 구현은 이 계획의 해당 제품 코드, 데이터, 생성기, 테스트, 관련 정본 문서에 한정한다.
- Git 커밋·푸시·게시·배포·실계정 데이터 수정은 이 계획만으로 승인된 것으로 해석하지 않는다. 로컬 구현·검증·검토 가능한 결과까지 완성한다.
- 시작 시 `git status --short`, `git diff --stat`, `git rev-parse HEAD`를 확인한다. 계획 작성 당시 이미 수정돼 있던 두 파일은 타작업이므로 덮어쓰지 않는다.
  - `RootDesk/MyDesk/Operator/Catalog/OperatorAccountFieldCatalogLogic.mlua`
  - `RootDesk/MyDesk/Operator/Storage/OperatorOperationReceiptLogic.mlua`
- `AGENTS.md`와 실제 제공되는 MSW 스킬·빌더·검증 절차를 먼저 따른다. 도구가 없으면 없다고 기록하고 공식 엔진 실행을 했다고 주장하지 않는다.
- 새 `.mlua`의 등록 메타데이터와 새 `.userdataset`의 UUID는 프로젝트의 지원 저작 절차로 만든다. 기존 UUID와 배포된 codec alias 사전을 재작성하지 않는다.
- `Archive/`, `.ai-bridge/`, 기존 ReviewEvidence·스냅샷·테스트 원본은 수정하지 않는다. 새 증거는 새 경로에 기록한다.
- 실패를 없애기 위한 테스트 삭제·assertion 완화·고정 기대 개수 단순 증감·readiness 우회·성공 stub은 금지한다.
- 제품 데이터에 시험용 몬스터·던전·스킬·아이템을 남기지 않는다. 추가 콘텐츠는 격리 fixture/임시 입력으로 검증한다.
- 이 문서의 라인은 기준 HEAD의 위치다. 현재 코드가 달라졌으면 메서드와 실제 호출자를 찾아 같은 문제인지 확인한다. 이미 해결된 부분은 재구현하지 말고 근거와 테스트를 남긴다.

### 0.4 완료 보고의 필수 형식

각 작업은 `구현 완료 / 호스트 검증 완료 / Maker 미검증 / 차단 사유`를 따로 표시한다. “완료”라는 한 단어로 섞지 않는다. 최종 보고에는 실제 변경 파일, 데이터 의미 변화 여부, 실행 명령·종료 코드·테스트 개수, 미실행 항목, 남은 운영 승인 사항을 포함한다.

---

## 1. 현재 구현에서 확인된 사실과 목표 변경

아래 `.mlua` 경로는 `RootDesk/MyDesk/` 기준이다.

| ID | 확인한 현재 사실과 근거 | 목표 |
|---|---|---|
| F01 | `tools/msw/builders/generate_content_datasets.cjs:239–312,328–350`: 던전을 4등급×5테마 코드 배열에서 생성하고 그 집합으로 풀 FK를 검사 | 던전 정의를 정본 데이터로 이동; ID는 불투명 식별자로 취급 |
| F02 | `tools/msw/lib/audit_master_data.cjs:158–176`: 생성 결과와 현재 CSV의 차이를 실패 처리 | 검증을 제거하지 않고 새 정본으로 재생성 일치를 유지 |
| F03 | `Expedition/UI/ExpeditionDispatchUILogic.mlua:223–249`: 기존 등급 bucket은 고정, 각 bucket의 던전은 순회 | 기존 등급 내 추가 던전의 전체 노출 검증; 새 등급 자체는 비목표 |
| F04 | `Skill/Catalog/MonsterSkillCatalogLogic.mlua:15–26,76–78`: 몬스터와 스킬 1:1 관계 | 의도된 관계 유지; 실제 ID 집합으로 완전성 검증 |
| F05 | `generate_monster_skills.cjs:7–10`, `Data/Catalogs/DataSetManifestData.csv:186`: 106 고정 | 총개수 리터럴 제거; 정본에서 예상 개수 산출 |
| F06 | `UniqueSkillEvolutionCatalogLogic.mlua:12–38,51–81`, manifest:185: 50행·10계열 고정 | 계열 수는 데이터 기반, 5단계 및 필수 매개변수 검증은 유지 |
| F07 | `Combat/Domain/UniqueSkillEvolutionCombatLogic.mlua:80–92,384–429,682–703`: family 이름별 실행 분기 | 저장/표시 identity와 실행 behavior 분리 |
| F08 | `ExpeditionMaintenanceGrowthItemPolicyLogic.mlua:315–333,388–400`: 재료는 카탈로그 순회, 소모품은 특정 묶음만 추가 | 공통 보유 목록 생성 후 사용 가능성·전용 흐름 부가 |
| F09 | `ExpeditionMaintenanceActionControllerLogic.mlua:131–190`: 사용 종류별 명시적 분기 | 명시적 안전 분기는 유지하되 콘텐츠 ID와 사용 종류를 분리 |
| F10 | `EquipmentCatalogLogic.mlua:226–230,268–306`: 옵션 op 존재 검사보다 실제 요구 필드가 많음 | 전투/탐험 옵션별 타입·필수 필드·범위·소비자 검증 |
| F11 | `Character/Domain/CharacterDomainLogic.mlua:82–101,125–150`: 미해석 스킬을 기본/다른 스킬로 전환 | 알려진 과거 이관과 알 수 없는 현재/미래 ID 분리 |
| F12 | `CharacterDomainLogic.mlua:5–13`: 구 고유 스킬 이관이 현재 선택 풀을 사용; `SkillDefinitionCatalogLogic.mlua:412–433`도 현재 몬스터 풀에서 대체 | 콘텐츠 추가 전후 미완료 구형 이관의 결과가 달라지지 않도록 과거 정책을 고정 |
| F13 | `ManualExplorationRunDomainLogic.mlua:290–305`, `ExplorationFrozenLayoutSupportLogic.mlua:5–39,124–142`: 맵/배치 동결 보호 | 기존 보호 보존 |
| F14 | `DungeonEventLogic.mlua:112–147`, `DungeonCombatCatalogLogic.mlua:465–505`: 이후 이벤트/몬스터 후보는 현재 카탈로그 조회 | 부분 동결 정책을 명시하고 복구/버전/참조 실패를 검사 |
| F15 | `LiveAutoExplorationApplicationLogic.mlua:529–542`: 자동 탐험 envelope의 content/balance version을 현재 상수에서 구성 | 시작 당시 버전과 이후 사용 버전을 혼동하지 않도록 투영 수정 |
| F16 | `build_dungeon_hidden_boss_data.cjs:17–107,161–174,176–241`: ID별 문구·보스 목록과 여러 CSV 직접 쓰기 | 문구/보스 선택을 데이터로 이동; 작성 원본을 다른 생성기가 덮지 못하도록 소유권 정리 |
| F17 | `build_event_effect_data.cjs:139–171`: EventEffectData→선택지 효과 생성; 일반 생성기는 master/events의 배열도 사용 | 이벤트 선택지 효과는 한 정본에서만 생성 |

유지할 기반: `ResourceLedgerCatalogLogic`, `PersistenceUnitOfWorkLogic`, `ProjectReadinessLogic`, `ContentValidatorLogic`, 저장된 탐험 그래프, 현재 유효 스킬 ID를 보존하는 경로. 이들을 통째로 교체하지 않는다.

---

## 2. 목표 구조와 데이터 소유권

### 2.1 기본 흐름

```text
사람이 수정하는 정본
  → 부작용 없는 메모리 생성 계획
  → 타입/ID/FK/동작/리소스/호환성 검증
  → 변경 파일 목록·차이 보고
  → 명시적인 로컬 publish
  → Maker 반영·빌드·플레이 검증
  → 별도 승인된 배포

런타임: Catalog/Repository → 기존 Domain/Policy → 기존 Application/UoW → 기존 저장
화면: 서버의 공개 DTO + 공개 표시 Catalog → 목록/상세/전용 사용 흐름
```

이 문서의 생성기 `--publish`는 **로컬 파일 반영**이다. 게임 서비스 게시 승인이나 무중단 교체를 의미하지 않는다.

### 2.2 정본/산출물 소유권 계약

| 영역 | 사람이 편집할 정본 | 생성/소비 계약 |
|---|---|---|
| 던전 정의 | 신규 `master/dungeons.json` | `DungeonCatalogData.csv` 생성. 기존 두 가지 출력 순서는 명시적 순서 필드로 보존 |
| 몬스터 정의·조우 | 기존 `master/monsters.json` | `MonsterFullData`, `MonsterEncounterPoolData` 생성 유지 |
| 던전 몬스터 풀 | 기존 `master/dungeon_monster_pools.json` | `DungeonMonsterPoolData` 생성 유지 |
| 히든 보스 후보 | 신규 던전 정본의 `hiddenBossPool` | `DungeonHiddenBossPoolData` 생성. 현재 후보·가중치·이동력 그대로 이관 |
| 차원 보스 후보 | 기존 `DungeonDimensionalBossPoolData.csv` | 이번에는 직접 편집 정본으로 유지. 다른 생성기가 덮지 않음 |
| 봉인 A/B 문구 | 기존 `LocaleAdventureData.csv` | 던전 정본에는 문구 키만 기록. 문자열 복제 사전 제거 |
| 이벤트/선택지 메타데이터 | 기존 `master/events.json` | 이벤트·선택지 기본 열 생성 |
| 이벤트 선택지 효과 | 기존 `EventEffectData.csv` | 네 JSON 효과 열을 생성. master/events의 선택지 효과 배열을 독립 편집 원본으로 쓰지 않음 |
| 함정 효과 | 기존 `master/events.json`의 traps | 이벤트 선택지 효과와 구분하여 현행 소유권 유지 |
| 이벤트 풀 | 기존 테마 가중치·이벤트 선언 + 던전 정본 | 기존 선택 정책을 보존해 `EventPoolData` 생성; 던전 ID 문자열로 소속 판단하지 않음 |
| 몬스터 드롭 전체 | 기존 `MonsterDropData.csv` | **직접 작성 정본으로 통일.** 스킬/히든 생성기는 읽고 검증만 하며 전체 드롭을 재작성하지 않음 |
| 일반 스킬 | 기존 `master/monster_skills.json` | `MonsterSkillData` 생성. dropSummary는 드롭 정본에서 산출 |
| 고유 스킬 | 기존 `UniqueSkillEvolutionData.csv` | 직접 편집 유지; behaviorKey/generationEnabled 추가 |
| 장비 | 기존 `EquipmentCatalogData.csv`와 보조 표시·별칭 표 | 소유권을 새 장비 DB로 옮기지 않음. 필요한 기존 reference 동기화 유지 |
| 재료·소모품 보관 | 기존 `ResourceLedgerData.csv` | GOLD/WALLET/STACKABLE 물리 저장 위치의 단독 권위 |
| 아이템 표시 | 기존 `GrowthItemCatalogData.csv`, 로케일 | 이름·아이콘·설명·표시 분류의 단독 권위 |
| 아이템 사용 | 신규 `ItemUseData.csv` | 사용 종류와 기존 정책 참조. 지급·차감은 기존 원장/UoW |

`MonsterDropData` 정본 통일은 의도된 제작 절차 변경이다. 기존 `syncMonsterSkillDrops`의 역할별 기본 행 작성 기능이 필요하면 **명시적 초안 생성**으로만 남긴다. 일반 빌드 중 기존 확률·수량·등급 조건을 다시 계산해 덮지 않는다. 신규 몬스터는 해당 스킬북 행도 정본에 작성해야 하며 누락은 검증 실패다.

새 `master/` 파일은 `master/manifest.json`의 역할·해시·스키마 계약에 등록한다. 위임된 생성 함수 때문에 현재 감사의 단일 파일 문자열 검사와 어긋나면 실제 읽기 경로에 맞춰 검사 대상을 좁게 보완한다. 미등록 입력·생성 결과 일치 검증을 삭제하지 않는다.

### 2.3 생성기의 공통 계약

신규 제안 함수 `buildContentPlan(input)`은 파일을 쓰지 않고 다음 형태의 결과를 반환한다.

```text
{ outputs: Map<relativePath, UTF8 content>, diagnostics: [], counts: {}, sourceFiles: [] }
```

- `--dry-run`: 정본과 예상 결과의 차이 보고, 파일 쓰기 0, 유효한 변경 계획이면 exit 0.
- `--check`: 정본 검증 후 생성 대상에 차이가 있으면 exit 1. 전체 워킹트리 변경 0.
- `--staging-dir <dir>`: 로컬 대상 폴더에만 산출, 실제 카탈로그 디렉터리 변경 0.
- `--publish`: 메모리 계획 전체 검증 후 기존 `dataset_generation_support.cjs`의 반영 경로 사용.
- 인수 없음은 dry-run. 현재 인수 없는 실행이 쓰기인 스크립트는 이 계약으로 바꾸고 모든 호출자·문서를 함께 고친다.
- import만으로 실행/쓰기/로그 폭주를 일으키지 않는다. CLI 진입부를 `require.main === module`로 분리한다.
- 동일 파일을 여러 생성 함수가 서로 다른 내용으로 소유하면 실패한다. 합성 순서로 우연히 마지막 쓰기가 이기는 구조는 금지한다.
- 현재 helper는 파일별 교체와 예외 시 복원을 제공한다. 이를 OS 장애/프로세스 강제 종료까지 포함한 다중 파일 원자 교체라고 주장하지 않는다. Maker 반영과 배포는 `--check` 통과한 완성 묶음으로만 수행한다.
- MINIMUM 하한을 현재 결과에 무조건 맞춰 낮추지 않는다. EXACT 수가 늘어나는 것은 검증된 정본 증가에서 산출하되, 기존 ID 삭제 여부는 별도 호환성 비교로 검사한다.

---

## 3. 단계와 의존성

| 작업 | 선행 | 산출물 | 완료 조건 요약 |
|---|---|---|---|
| P00 기준선·범위 확정 | 없음 | baseline inventory·소유권 표·선택 테스트 결과 | 실제 현재 상태와 타작업을 구분 |
| P01 소유 ID·이관 보호 | P00 | 스킬 해석/이관 분리·호환성 감사 | unknown ID 무변경, 구형 이관 안정성 |
| P02 생성기 소유권·부작용 정리 | P00 | 순수 plan 함수·공통 CLI·드롭 정본화 | check 무쓰기, 반복 생성 불변 |
| P03 던전 추가 데이터화 | P02 | dungeons 정본·문구/보스 연결 | 같은 등급·테마의 추가 던전 end-to-end |
| P04 몬스터·일반 스킬 총개수 해제 | P01,P02 | 집합 검증·manifest 동기화 | N+1 추가, 누락/중복 거절 |
| P05 고유 identity/behavior 분리 | P01,P02 | behaviorKey·동적 계열 수·생성 자격 | 11번째 재사용 계열, 기존 전투 동등 |
| P06 아이템 목록·사용 확장 | P01,P02 | 공통 목록·ItemUseData·사용 adapter | 새 보유 소모품 노출 및 기존 효과 재사용 |
| P07 장비 옵션 계약 | P00 | 옵션별 검증·양쪽 소비자 커버리지 | 오타/필드 누락 거절, 기존 장비 동등 |
| P08 기믹 추가 계약 | P02,P03 | 지원 동작 일치 검사·기믹 저작 가이드 | 기존 효과 조합 추가 및 unknown 거절 |
| P09 진행 중 탐험·버전 의미 | P01,P03,P04,P05 | 부분 동결 정책·복구 경계·버전 투영 | old run + new content 복구 검증 |
| P10 통합 인수·문서·배포 준비 | P01~P09 | 통합 fixture·전체 결과·체크리스트 | 요구사항별 증거, 미검증 명시 |

P02와 P01, P07은 파일 소유권을 분리해 병렬 처리할 수 있다. `DataSetManifestData.csv`, `master/manifest.json`, `test_catalog.json`, `ProjectReadinessLogic`, 공통 생성기 진입점은 한 명이 최종 통합한다. 같은 파일을 여러 에이전트가 동시에 편집하지 않는다.

---

## 4. P00 — 기준선과 작업 증거

### 4.1 시작 작업

1. 현재 HEAD/status를 기록하고 관련 파일 해시를 수집한다. 기존 dirty 변경을 작업 전 사본으로 보존하되 수정하지 않는다.
2. 현재 던전·몬스터·스킬·장비·원장 ID 집합, 정렬 순서, 핵심 숫자 필드를 JSON으로 추출한다. 현재 행 수를 수동으로 적는 대신 실제 CSV를 파싱한다.
3. 생성 대상/직접 저작 표/호환 reference를 구분한다. 보조 생성기까지 읽어 누가 같은 파일을 쓰는지 기록한다.
4. `tools/msw/tests/test_catalog.json`과 `tests/README.md`에서 관련 회귀를 확인하고 선택 실행한다. 기존 실패와 이 작업의 신규 실패를 분리한다.
5. 기존 정상 콘텐츠의 대표 전투·획득·정산 입력과 결과를 보존한다. 실제 제품 메서드와 현재 CSV를 사용한 호스트 결과인지, Maker 결과인지 표시한다.

### 4.2 기준선 산출물

새 경로 예: `Docs/Operations/ReviewEvidence/<실제 작업일>/live-content-extensibility/<session>/`.

`baseline.json`에는 HEAD, 시작/종료 시각, 입력 파일 해시, ID 집합/순서, 선택 테스트 명령, exit, 실제 테스트 개수, 기존 실패, 타작업 파일을 기록한다. stdout/stderr 원문은 별도 보존한다. 비밀키·계정 원문·개인정보를 넣지 않는다.

호환성 ID 기준선은 개발 중 현재 자료라는 상태와 실제 게시된 자료라는 상태를 구분한다. 아직 게시하지 않은 콘텐츠를 `released`라고 표기하지 않는다. 검증 대상과 비교 기준을 같은 현재 데이터로 동시에 자동 갱신해 삭제 검사를 무력화하지 않는다.

---

## 5. P01 — 콘텐츠 ID·획득 중단·구형 이관·롤백 보호

### 5.1 최소 수정 위치

- `Character/Domain/CharacterDomainLogic.mlua`: `BackfillCharacterSkills`, `MigrateRetiredSlotSkills`, `ResolveDefaultUniqueSkillId`.
- `Skill/Catalog/SkillDefinitionCatalogLogic.mlua`: `ResolveRetiredSlotSkill`, 별칭 해석.
- `Skill/Catalog/UniqueSkillEvolutionCatalogLogic.mlua`, `MonsterSkillCatalogLogic.mlua`.
- `Skill/Domain/SkillProjectionDomainLogic.mlua`: 스킬북 ID 정규화.
- 실제 Characters/Inventory decode→migration→hydrate 호출부. 필요 시 `PlayerDBManagerComponent`의 기존 실패 전파 경계를 사용한다.
- 신규 제안: `Skill/Catalog/SkillCompatibilityCatalogLogic.mlua`, `Data/Catalogs/SkillCompatibilityData.csv` 및 등록 메타데이터. 대체 가능한 기존 호환 카탈로그가 있으면 그곳에 책임을 확장하고 중복 클래스를 만들지 않는다.

### 5.2 해석 순서

저장된 스킬은 다음 순서로 해석한다.

```text
카탈로그 준비 실패 → 전체 작업 실패, 기존 원문/저장 보존
현재 정의 존재 → 동일 ID 유지(획득 금지여도 소유 정의는 유지)
명시적 alias 존재 → 지정된 canonical ID로만 정규화
알려진 과거 ID + 버전 있는 이관 규칙 → 해당 구형 규칙 실행
빈 값 + 해당 과거 스키마의 공식 기본값 이관 → 검증된 기본값 규칙
그 밖의 비어 있지 않은 ID → CONTENT_REFERENCE_UNRESOLVED, 자동 재배정 금지
```

검증은 작업용 사본에서, 첫 파괴적 이관 이전에 한다. 앞 대원 몇 명을 바꾼 뒤 뒤 대원의 unknown에서 실패해 부분 사본을 게시하면 안 된다. 실패 시 기존 load/save 차단을 사용하고 정상 계정처럼 저장하지 않는다. 신규 캐릭터 생성의 정상 추첨과 저장 복구의 fallback은 다른 경로로 유지한다.

### 5.3 호환 데이터의 제안 열

`skillClass, sourceId, resolutionKind, targetId, migrationRuleId, maintainerNote`

- `skillClass`: `UNIQUE_FAMILY`, `UNIQUE_STAGE`, `SLOT`.
- `resolutionKind`: 직접 ID 별칭인 `ALIAS`, 기존 알고리즘을 적용하는 `LEGACY_POLICY`.
- ALIAS는 `targetId` 필수. 동일 ID, 순환, 모호한 중복, 다른 스킬 종류로의 암묵 변환은 거절한다.
- LEGACY_POLICY는 구현된 `migrationRuleId` 필수. 알 수 없는 문자열을 함수명으로 실행하지 않는다.
- stage alias는 계열/단계 의미를 명시적으로 보존한다. 단계 변화·다대일 보상 변환은 이번 범위 밖이며 별도 기획/이관 계약 없이는 등록하지 않는다.
- 기존 alias가 충분한 ID는 신규 표에 중복 정의하지 않는다. 진화형 고유 ID를 다루지 못하는 현재 공백만 보완한다.

### 5.4 구형 이관 결과가 후보 추가로 바뀌지 않게 한다

현재 구 고유 이관은 대원별 seed와 현재 고유 후보 풀, 구 일반 이관은 과거 종류/등급과 현재 몬스터 스킬 후보 풀에 의존한다. 단순히 unknown만 차단하고 후보 수를 늘리면 미이관 계정의 결과가 달라질 수 있다.

- P00에서 **기존 정책의 후보 순서와 필터 결과를 그대로 보존**한 호환 자료를 만든다.
- `LEGACY_UNIQUE_V1`, `LEGACY_SLOT_V1` 같은 이름은 제안이다. 해당 버전은 최초 고정된 후보 ID 순서와 기존 해시 입력·필터·중복 제외 규칙을 사용한다.
- 정상 신규 획득은 현재 활성 풀을 사용한다. 이관만 과거 풀을 사용한다.
- 알려진 과거 ID는 실제 과거/호환 카탈로그와 fixture에서 추출한다. 접두사가 비슷하다는 이유만으로 모든 미해석 ID를 과거 스킬로 인정하지 않는다.
- 현재 이미 이관된 ID는 다시 이관하지 않는다. 11번째 고유/107번째 몬스터가 생겨도 같은 구형 입력의 결과가 동일해야 한다.
- 반환 bool이 false일 때 “변경 없음”과 “해석 실패”가 혼동되지 않게 한다. 기존 public signature를 무리하게 바꾸기보다 선행 결과형 preflight를 추가하고 호출 사슬에서 실패를 전달한다.

### 5.5 정의 유지와 신규 획득 자격을 분리한다

- 고유: `UniqueSkillEvolutionData`에 제안 열 `generationEnabled`를 추가한다. 계열의 모든 단계에서 같은 값이어야 한다. 정의 조회는 포함, 신규 생성 후보만 필터한다.
- 일반: `master/monster_skills.json`과 생성 CSV에 제안 필드 `acquisitionEnabled`를 추가한다. 신규 선택·신규 드롭 결정에서 적용하되, 보유 스킬·스킬북 해석에서는 삭제하지 않는다.
- 몬스터 등장 중단은 출현 풀에서 제외한다. 정의와 대응 스킬의 1:1 집합은 보존한다.
- 장비는 기존 `dropEnabled`를 재사용한다. 신규 획득 중단을 `enabled=false` 또는 정의 삭제로 대체하지 않는다.
- 이미 확정된 보상/우편/구매 영수증의 이행은 새 획득 후보 추첨과 다르다. 확정 시점의 지급 약속은 기존 영수증·보상 본문을 존중한다. 현재 acquisition flag 때문에 이미 확정된 보상을 무조건 거절하지 않는다.
- 새 긴급 사용 차단 기능까지 공통 시스템으로 신설하지 않는다. 기존 운영 플래그가 소유한 경계는 유지한다.

### 5.6 호환성 검사 도구

신규 제안 `tools/msw/lib/content_compatibility.cjs`를 기존 감사/통합 생성기에 연결한다. 이전 기준선과 후보의 차이를 다음처럼 보고한다.

`ADDITION / PRESENTATION_ONLY / BALANCE_CHANGE / ACQUISITION_STOP / IDENTITY_BREAK / UNKNOWN_REFERENCE`

`IDENTITY_BREAK` 예: 소유 ID 삭제·재사용, 원장 store 변경, 명시 이관 없는 장비 슬롯 의미 변경, 기존 codec alias 재번호화. 표시 이름과 정상적인 밸런스 수치 차이를 무조건 identity break로 오판하지 않는다. 변경 종류 판정에 필요한 실제 필드와 예외는 문서화한다.

### 5.7 인수 테스트

| ID | 입력 | 기대 결과 |
|---|---|---|
| ID01 | 현재 고유/일반 ID를 가진 계정 | ID·숙련도·전승 출처 불변 |
| ID02 | 정의는 존재하고 신규 획득만 금지 | 보유 해석 유지, 새 후보에서 제외 |
| ID03 | 미등록 `unique_v2_...` / 일반 ID | 명시 오류, 랜덤/기본 재배정 0, 저장 0 |
| ID04 | 검증된 구형 ID | 기존 이관 결과와 동일 |
| ID05 | ID04 입력에 신규 계열/몬스터 추가 | 이관 결과 동일, 신규 획득 풀만 증가 |
| ID06 | alias 및 canonical 스킬북을 함께 보유 | 정의된 규칙에 따른 수량 보존, 두 번째 로그인 추가 합산 0 |
| ID07 | alias 순환/타입 불일치/존재하지 않는 target | 시작 검증 거절 |
| ID08 | 여러 대원 중 마지막 ID만 unknown | 앞 대원·Inventory까지 원본 유지 |
| ID09 | 새 ID 지급 후 호환 묶음을 포함한 롤백 후보 | 소유 ID 그대로 복원 |
| ID10 | 새 ID를 모르는 구 바이너리/자료로의 롤백 | 배포 전 호환성 실패. 낡은 바이너리가 새 동작을 이해한다고 주장하지 않음 |

---

## 6. P02 — 생성기 소유권과 공통 검증

### 6.1 수정 대상

`generate_content_datasets.cjs`, `generate_monster_skills.cjs`, `build_dungeon_hidden_boss_data.cjs`, `build_event_effect_data.cjs`, 관련 `builders/lib/`, `lib/audit_master_data.cjs`, `audit_canonical_dungeon_content.cjs`, `DataSetManifestData.csv`, `master/manifest.json`과 실제 호출자.

### 6.2 구현 순서

1. 각 스크립트의 읽기/쓰기/실행 진입부를 분리한다. 핵심 생성 함수는 입력 객체를 받아 결과를 반환한다.
2. 공통 CSV 파서와 `existingTextFormat`을 사용해 BOM·개행·인용·열 순서를 보존한다.
3. `MonsterDropData.csv`는 직접 저작 원본으로 고정한다. 히든 생성기의 전체 드롭 재구성과 스킬 생성기의 암묵 드롭 갱신을 제거한다. 현재 행을 삭제·재계산하지 않는다.
4. 대표 스킬북의 1:1 연결, BASE/HIDDEN 커버리지, 등급 조건, 확률·수량·침략 전용 계약은 현재 validator와 동일하게 검사한다.
5. 신규 선택지 목록을 먼저 메모리에서 만든 뒤 `EventEffectData`를 그 목록에 대해 검사하고 네 효과 JSON 열을 생성한다. 기존 출력 CSV에 아직 신규 choiceId가 없다는 이유로 실패하면 안 된다.
6. `master/events.json`의 **선택지** 효과 배열은 파생 reference로 전환하거나 제거해 독립 편집을 막는다. traps의 효과 배열과 혼동하지 않는다. 관련 schema·감사·문서를 같은 작업에서 수정한다.
7. 공통 완성 plan에서 manifest 자기 행 수, 신규 표 등록, EXACT 예상 수를 산출한다. MINIMUM 삭제 보호는 유지한다.
8. 동일 입력으로 두 번 실행해 두 번째 변경 0을 확인한다. 검사 명령은 출력 생성과 구별한다.

### 6.3 실패/인수 기준

- 드롭 한 행을 사람이 추가한 뒤 다른 생성기를 실행해도 그 행·확률·수량은 유지된다.
- 이벤트 효과를 한 정본에서 수정하면 모든 생성 경로가 같은 효과 배열을 산출한다.
- 모든 생성/검사 import와 `--check` 전후 전체 입력 해시가 같다.
- 잘못된 후반 입력 때문에 일부 파일만 먼저 수정되지 않는다. write 도중 정상 예외를 주입한 경우 helper의 복원 결과도 검사한다.
- 기존 콘텐츠를 그대로 이관한 첫 결과는 허용된 신규 열/명세 외에는 동일하다. 의미가 같아도 순서 변경은 RNG/이관 영향부터 검증한다.
- 실제 신규 정본 증가 없이 누락된 산출물에 맞춰 expected count를 낮추는 동작은 없어야 한다.

---

## 7. P03 — 던전 정본 데이터화와 전체 연결

### 7.1 신규 던전 정본의 계약

신규 `master/dungeons.json`의 최상위는 `{ "schemaVersion": 1, "dungeons": [...] }`이다. 항목의 필수 필드는 다음과 같다.

| 필드 | 타입/규칙 | 권위 |
|---|---|---|
| dungeonId | 비어 있지 않은 고유 string | 기존 영구 ID 그대로 |
| catalogOrder | 양의 고유 정수 | 현행 DungeonCatalogData 행 순서 |
| eventPoolOrder | 양의 고유 정수 | 현행 이벤트/봉인 풀의 별도 출력 순서 |
| grade, gradeOrder | 현재 지원 등급/순서 | 기존 데이터와 동일 |
| themeId | ContentThemeData의 canonical ID | 코드 고정 theme 배열 금지 |
| displayName, environmentSummary | 현재 문자열 | 표시용; 기존 로케일 연결 유지 |
| recommendedPower, nodeCount, durationMs | 기존 계약의 정수·범위 | 임의 재계산 금지 |
| nodeMapId | 실제 graph FK | graph nodeCount와 일치 |
| enabled | boolean | 신규 입장/노출 자격; 정의 삭제와 별개 |
| hiddenBossPool | `{monsterId,weight,mobility}` 배열 | 현재 후보를 그대로 복사 |
| hiddenSealLocaleKeys | A/B 각각의 기존 locale key | 문구는 LocaleAdventureData에만 존재 |

새 필드의 형식상 예시로 실제 게임 수치를 지어내지 않는다. 최초 JSON은 현재 CSV에서 추출하고 기존 문자열·숫자·순서를 대조한다. `CANYON`과 호환 ID의 `UNDERWATER`를 일괄 개명하지 않는다.

### 7.2 생성기 변경

- `dungeonGrades`, `dungeonThemes`, `legacyThemeOrder`의 콘텐츠 목록을 source 데이터 순회로 대체한다. 지원 등급의 의미/공식은 현행 규칙 카탈로그에 남긴다.
- 원본 테마명은 `ContentThemeData.aliasesCsv`와 canonical ID로 정규화한다. VOLCANO/LAVA, GLACIER/SNOW, UNDERWATER/CANYON 관계를 두 벌로 관리하지 않는다.
- 봉인 이벤트 ID가 기존 형식에서 파생되더라도 소속 확인은 명시적인 dungeonId 관계로 한다. substring includes와 dungeonId split으로 등급/테마를 추정하지 않는다.
- 기존 `messages`와 `CANONICAL_HIDDEN_BOSS`의 값을 새 정본/로케일로 이동한다. 스크립트 실행이 다른 로케일 키를 삭제하지 않게 한다.
- 새로운 던전에 필요한 모든 풀과 graph·표시 참조를 한 번에 검사한다. 첫 누락만 감추지 말고 보고서에는 가능한 독립 오류를 모아 제공한다.

### 7.3 런타임·화면 확인

`DungeonCatalogLogic/Loader/Parse`, `DungeonContentRepository*`, 서버 dungeon DTO, `ExpeditionDispatchUILogic` 및 실제 목록 렌더러, `LeagueDungeonSelectionPolicyLogic`을 추적한다.

- 기존 등급 bucket 내부의 모든 활성 던전을 순회한다.
- 카드 슬롯 수에 맞춰 끝을 자르지 않는다. 기존 스크롤/페이지 재사용으로 실제 전 항목 접근성을 증명한다.
- 선택 상태는 행 index보다 dungeonId로 유지한다. 재정렬·상세 닫기·재접속에서 다른 던전을 잘못 선택하지 않는다.
- 마지막 추가 던전의 서버 시작 요청에서 같은 dungeonId가 사용되는지 확인한다.
- 신규 grade를 기존 bucket에 억지로 넣거나 자동으로 하급 처리하지 않는다. 지원하지 않는 grade는 명시적으로 거절한다.

### 7.4 필수 테스트

`DUN01`: 같은 기존 등급·테마에 두 번째 던전 추가 → 코드 상수 변경 없이 생성/로드/목록/선택/시작 성공.

`DUN02`: underscore가 여러 개인 신규 ID 및 서로 접두사가 겹치는 두 ID → A/B 이벤트가 다른 던전에 섞이지 않음.

`DUN03`: monster/event/hidden/dimensional pool 각각 누락, graph FK 오류, nodeCount 불일치 → 해당 dungeonId와 원인 표시, 실제 카탈로그 반영 0.

`DUN04`: UI의 기존 한 화면 용량보다 많은 던전 → 마지막 항목까지 접근/선택 가능.

`DUN05`: 신규 던전 없이 기존 정본 이관 → 기존 모든 던전 ID·순서·후보·가중치·그래프 선택 동일.

`DUN06`: 이전 던전 비활성화 → 신규 선택은 제외되지만 기존 run을 다른 던전으로 바꾸지 않음.

---

## 8. P04 — 몬스터·일반 스킬의 임의 개수 추가

### 8.1 구현 계약

- 생성기의 `rows.length !== 106` 검사를 삭제하고 다음 두 집합을 대조한다.
  - MonsterFullData의 **보존된 전체 몬스터 정의 ID**.
  - MonsterSkill 정본의 monsterId.
- 길이만 같음을 검사하지 않는다. A가 빠지고 B가 중복된 같은 행 수도 거절한다.
- `skillId = skill_monster_<monsterId>` 규칙과 1:1 모델은 유지한다.
- 로더는 임시 maps를 완성·검증한 뒤 한 번에 게시한다. 중간 실패가 이전 valid cache를 부분 덮지 않게 한다.
- manifest의 MonsterSkill EXACT count는 검증된 정본에서 산출한다. 기존 ID 삭제 검사를 P01에서 별도로 적용한다.
- 패시브/상태/대상 선택의 지원 목록과 수치 상한은 유지한다. 총개수 해제와 실행 안전 상한 해제를 혼동하지 않는다.
- dropSummary는 현재 드롭 정본에서 읽어 생성한다. 실제 보상 판정은 여전히 서버 드롭 데이터가 소유한다.
- `acquisitionEnabled=false`는 신규 후보/획득 결정에서만 제외한다. 개수 일치 검사나 현재 소유 정의 조회에서 행 자체를 빼지 않는다.
- 일반 레벨업 후보, 스킬북 표시·습득·중복 보상·장착, 숙련도, 전승, 시연의 현재 경로에 새 유효 ID가 도달하는지 확인한다.
- 새 던전 전투 명세는 `bookSkillId = skill_monster_<monsterId>`를 명시한다. 몬스터 액티브는 플레이어 장착과 같은 `GetHeadlessSkill` 정의를 실행하고 패시브는 같은 효과를 modifier로 설치한다. 별도 `MonsterFullData.patterns`는 새 전투의 스킬로 실행하지 않는다. 기존 저장 run의 명세에는 새 필드를 소급 삽입하지 않아 원래 패턴을 유지한다.

### 8.2 리소스 검증

현재 animationclip 원본 매핑·중복 RUID·동일 프레임 집합 거절 규칙을 약화하지 않는다. 실제 107번째 콘텐츠의 고유 리소스 검증에는 실제 확인된 리소스가 필요하다. 호스트 fixture의 가짜 32자리 ID는 형식/연결 단위 시험용일 뿐 Maker 애니메이션 검증 근거가 아니다.

### 8.3 테스트

- `MON01`: N+1, N+3 정의·대응 스킬·드롭·표시 fixture 추가 → 정상 전체 연결.
- `MON02`: 동일 개수지만 한 monsterId 누락/중복 → 거절.
- `MON03`: 잘못된 skillId prefix/대상 FK/드롭 스킬 연결 → 거절.
- `MON04`: passive/status/selector 미지원, NaN/무한대/음수/상한 위반 → 거절.
- `MON05`: 획득 중단 후 기존 스킬과 스킬북·숙련도 보존; 신규 후보에서는 제외.
- `MON06`: 몬스터 사용과 플레이어 장착이 같은 스킬 정의를 읽음. 기존처럼 등록만 확인하고 실제 공유 실행을 확인하지 않은 채 완료 처리하지 않음.
- `MON07`: 현재 N개만으로 before/after 실행 → 드롭·스킬북 ID 및 정의는 동일하게 유지한다. 사용자 승인에 따라 새 전투에서 별도 몬스터 패턴을 공통 스킬북 실행으로 교체해 달라지는 수치·대상·RNG 소비는 의도된 차이로 기록한다. 기존 저장 run의 재개 결과는 별도로 동등성을 확인한다.

---

## 9. P05 — 고유 스킬의 계열 ID와 행동 분리

### 9.1 데이터·조회 계약

`UniqueSkillEvolutionData.csv`에 `behaviorKey`, `generationEnabled`를 추가한다. 기존 10계열은 `behaviorKey = 기존 familyId`로 초기화한다. 다른 필드·수치는 그대로 둔다.

- `familyId`: 소유·선택·전승·표시상의 계열 식별자.
- `stageSkillId`: 실제 단계 식별자. 기존 규칙과 ID 유지.
- `behaviorKey`: 구현된 행동 종류. 처음에는 현행 10종의 동작만 지원.
- `generationEnabled`: 신규 대원 생성 후보 자격. 보유 정의 조회와 무관.
- 각 계열은 stage 1~5 정확히 한 행씩. `sortOrder`는 양의 계열별 일관/고유 값이며 1~10 상한은 제거한다. gap을 허용하고 오름차순 정렬하면 나중에 비활성화 때문에 재번호화할 필요가 없다.
- `required[family]`를 행동 계약의 `required[behaviorKey]`로 이동한다. 아무 family 이름이나 지원되는 행동인 것처럼 취급하지 않는다.
- 정렬 키를 map index로 사용한 뒤 그대로 ipairs에 넘기지 않는다. sortOrder에 gap이 있어도 반환 후보 배열은 1부터 이어지는 dense array로 만든다. 정렬용 키와 배열 인덱스는 별개다.
- `GetIds()`의 기존 의미를 호출자별로 확인한다. 전체 정의 조회와 신규 생성 후보용 `GetGenerationIds()`를 분리하며, 명시된 호출자만 새 필터를 사용한다.
- 단계/계열 혼합, 중복 stage, 미지원 behavior, 필수 매개변수 누락은 카탈로그 전체 검증 실패다.

### 9.2 전투 코드 변경 범위

`UniqueSkillEvolutionCombatLogic`에서 조건 분기를 두 종류로 분류한 뒤 수정한다.

| 분기 종류 | 변경 |
|---|---|
| 능력치·시전·적중·주기·종료·사망·초과 회복 등의 행동 선택 | `rule.behaviorKey` 사용 |
| 저장 키·소유자·cue familyId·stageSkillId·전승 슬롯·설명·해금 | 기존 identity 유지 |

`rule.family` 전체 문자열 치환은 금지한다. 특히 per-owner/per-stage 상태 key를 behaviorKey로 바꾸면 같은 동작을 쓰는 서로 다른 계열이나 전승 단계가 상태를 공유하게 된다.

현행 명시적 branch 구조를 behaviorKey로 재연결하는 것이 첫 목표다. 검증된 동작들을 전부 새로운 플러그인 계층으로 옮기는 대규모 재작성은 하지 않는다. 새 고유 동작을 만들 때 필요한 hook 목록은 `initialize / cast / hit / tick / expire / death / cleanup` 중 실제 사용하는 것만 책임표로 남긴다.

### 9.3 동등성 테스트

- 기존 10계열×5단계를 실제 전투 처리로 비교한다. passive/active/mixed, 시작 효과, 적중, 지속 피해, 만료, 사망, 전승, 동시 보유, 공동 MP를 포함한다.
- 비교 대상: 대상 ID, 확정 피해/회복, HP/상태, 시전·예약 tick, 비용, RNG 호출 순서, 기여도, 종료 결과. 허용한 신규 진단 필드만 명시적으로 제외한다.
- 11번째 fixture 계열이 기존 behavior를 참조해 실행되되 기존 계열과 state·cooldown·stack·owner가 섞이지 않아야 한다.
- 11번째 계열의 identity가 다르므로 cue ID까지 동일해야 한다고 요구하지 않는다. 같은 행동 매개변수에 대해 전투 의미가 같은지 비교한다.
- 신규 계열은 제품 데이터에 남기지 않는다. 데이터 증가 없이 refactor한 상태에서 기존 추첨 결과가 그대로여야 한다.
- P01의 구형 이관 풀 고정 테스트를 반드시 함께 실행한다.

---

## 10. P06 — 재료·소모품 공통 목록과 데이터 기반 사용

### 10.1 목록 생성을 먼저 정상화한다

`ExpeditionMaintenanceGrowthItemPolicyLogic:BuildGrowthItemView`를 “현재 지원 기능별 pushSlot”에서 다음 순서로 바꾼다.

1. 공개된 표시 카탈로그와 실제 보유 wallet/stackables를 기준으로 itemId를 수집한다.
2. EXACT→가장 긴 PREFIX→FALLBACK 순서로 표시 정의를 찾는다. 현재 Resolve의 prefix 순회를 최장 일치로 보장하고 동률 중복은 로딩에서 거절한다.
3. 표시 가능한 양수 보유 항목만 category에 맞게 생성한다. 0개 항목·NONE 분류·명시적 폐기 항목은 기존 정책대로 숨긴다.
4. 원장의 저장 위치와 표시 quantitySource가 일치하는지는 서버에서 검증한다. 클라이언트가 ServerOnly 원장을 직접 읽지 않는다.
5. 생성된 각 항목에 별도로 use descriptor와 사용 가능성, 대상 필요 여부, 비활성 이유를 붙인다.
6. 최종 정렬은 sortOrder, itemId. 같은 아이템은 정확히 한 번 표시한다.

현재 특수 Append 메서드는 필요한 전용 상태만 보강하는 adapter로 남기거나 공통 보강 함수로 통합한다. 특수 adapter에 등록되지 않았다는 이유로 등록된 보유 아이템이 사라지면 안 된다.

`BuildGrowthItemView`의 character nil 조기 반환도 분리한다. 계정용 재료/변경권/파편은 선택 대원이 없어도 목록을 볼 수 있어야 한다. 대원이 필요한 사용 버튼만 비활성화한다.

### 10.2 사용 카탈로그 제안

신규 `Data/Catalogs/ItemUseData.csv`와 `Inventory/Catalog/ItemUseCatalogLogic.mlua`를 추가한다. 새 메타데이터와 readiness/manifest 등록을 포함한다.

필수 열:

`itemId, matchMode, useKind, targetKind, parameterSource, parameterKey, enabled, maintainerNote`

| 필드 | 허용 의미 |
|---|---|
| itemId/matchMode | EXACT 또는 승인된 동적 스킬북 PREFIX. 임의 정규식/코드 평가 금지 |
| useKind | 처음에는 현재 존재하는 사용 흐름만 등록: MASTERY, AWAKENING, ENGRAVING, SKILL_BOOK, FRAGMENT_EXCHANGE, DIMENSION_FRAGMENT, EXPEDITION_RENAME, NONE 등 |
| targetKind | ACCOUNT, CHARACTER, CHARACTER_SKILL_SLOTS, EQUIPMENT. useKind별 허용 조합 검증 |
| parameterSource | 구현된 소유 카탈로그를 가리키는 enum. 클래스명/메서드명 자유 입력 아님 |
| parameterKey | 그 소유 카탈로그의 실제 규칙 키/ID. 비용·효과 수치를 복사하지 않음 |
| enabled | 사용 연결 자격. false는 정의/잔액 삭제가 아님 |

초기 구현에서 MASTERY의 parameterSource는 `SKILL_SYSTEM_RULE`, parameterKey는 `MASTERY_STONE_EXP`로 고정된 참조 계약을 사용한다. NONE은 parameterSource도 `NONE`, parameterKey는 빈 값이다. 나머지 useKind의 source/key는 실제 기존 소유 카탈로그 메서드를 대조해 명시적으로 등록하며, 자유 문자열을 동적으로 호출하지 않는다.

`ResourceLedgerData.effectKind`를 범용 실행 엔진으로 확대하지 않는다. 현재 폐기된 HEAL_INJURY를 이 개선으로 다시 활성화하지 않는다.

### 10.3 이번 구현에서 반드시 완성할 데이터 재사용 사례

**숙련의 돌 MASTERY를 최초의 동일 효과 재사용 경로로 삼는다.** 이유는 현재 실제 구현이 있고, `GetStoneItemId`만 단일 ID로 고정돼 있으며 효과 수치는 기존 `MASTERY_STONE_EXP`가 소유하기 때문이다.

관련 실제 경로:

- `Skill/Policy/SkillMasteryProgressPolicyLogic.mlua`: `GetStoneItemId`, `GetStoneExp`, `PlanStoneSpend`, `ApplyStoneSpendPlan`.
- `Inventory/PlayerInventoryComponent.mlua`: `UseMasteryStones`.
- `Skill/Application/SkillEquipmentApplicationLogic.mlua:450–493`: 기존 UoW orchestration.
- `Skill/UI/SkillMasteryUILogic.mlua`, 실제 `RequestUseMasteryStones` Bridge/route.

구현은 다음을 만족한다.

1. 기존 `mastery_stone` 호출은 기존 의미 그대로 동작한다.
2. 사용 대상을 itemId로 받는 공통 내부 경로를 만든다. 서버가 ItemUseCatalog에서 MASTERY와 기존 규칙 참조를 확인하고, **요청한 그 itemId**를 차감한다.
3. 테스트용 두 번째 itemId는 같은 MASTERY 규칙을 참조한다. 원장·표시·사용 데이터만 추가해 같은 효과를 낼 수 있어야 한다. 새 숙련도 등급이나 보상 정책은 만들지 않는다.
4. 기존 숙련도 창에 itemId 문맥을 전달하고, 취소하면 차감하지 않는다. 여러 슬롯 분배·초과 경험치·환급 규칙은 그대로 둔다.
5. API 입력 호환이 필요하면 새 서버 RPC를 추가하고 기존 RPC는 기존 itemId를 지정하는 adapter로 유지한다. 플랫폼이 지원하지 않는 임의 optional RPC 인자를 가정하지 않는다.
6. 새 application이 필요하면 기존 application을 호출하지 않는다. 두 application은 공통 inventory/policy를 사용하고 UoW는 각 요청에서 한 번만 연다.
7. EXPEDITION_RENAME·ENGRAVING 같은 전용 편집형은 기존 화면/확인 흐름으로 이동한다. 현재 존재하지 않는 범용 사용 효과를 흉내 내지 않는다.

이 단계의 완료는 “임의의 새로운 소모 효과도 모두 데이터로 된다”가 아니다. **기존 MASTERY 동작을 신규 아이템이 데이터로 재사용하며, 나머지 기존 흐름의 연결과 표시도 보존된다**는 것이다. 새 효과는 새 useKind 처리기가 필요하다.

### 10.4 서버 실행 안전 계약

서버 입력은 itemId, 대상 식별자/슬롯 분배, 기대 버전, 요청 ID로 제한한다. 클라이언트가 useKind·경험치·가격·수량 효과·메서드명을 권위 있게 지정할 수 없다.

`권한/계정 준비 → 카탈로그 해석 → 기존 완료 영수증 확인 → 기대 버전/대상/잔액/잠금 검증 → 작업 계획 → 차감+효과+완료 표식 한 UoW → 저장 성공 → 응답`을 기존 요청 정책에 맞춰 구현한다. 검증 과정에서 정상 재시도보다 stale version을 먼저 거절하지 않도록 기존 멱등성 순서를 확인한다.

새 경로의 요청 ID가 다른 itemId/대상/분배로 재사용되면 성공 재생이나 추가 효과가 아니라 충돌로 거절한다. 필요한 입력 결합 정보는 기존 인벤토리 작업 영수증 구조에서 bounded하게 보관하고 별도 무한 영수증 DB를 만들지 않는다. 구형 boolean 영수증을 임의의 새 입력 결합 영수증처럼 해석하지 않는다.

### 10.5 테스트

| ID | 시험 | 기대 |
|---|---|---|
| ITEM01 | 신규 MATERIAL 양수 보유, 표시/원장 추가 | 목록·수량·이름·아이콘 표시, 저장 구조 변경 없음 |
| ITEM02 | 신규 CONSUMABLE 표시/보유만 추가, useKind=NONE | 누락 없이 표시, 사용 불가 이유 명시 |
| ITEM03 | 기존과 다른 itemId의 MASTERY | 데이터만 추가해 목록→기존 창→서버 효과→저장 성공 |
| ITEM04 | ITEM03 사용 후 | 요청한 아이템만 차감, mastery_stone 등 다른 잔액 불변 |
| ITEM05 | 대원 미선택/빈 roster | 계정 아이템 목록 표시; 대원용 사용만 거절 |
| ITEM06 | EXACT/PREFIX 겹침·여러 prefix | 최장 일치, 중복 슬롯 없음 |
| ITEM07 | store/quantitySource 불일치·사용 규칙 FK 오류 | 시작 검증 실패 |
| ITEM08 | 중복 요청/응답 유실/재로그인 재시도 | 차감·효과 1회 |
| ITEM09 | 같은 요청 ID에 다른 item/대상/분배 | 충돌, 추가 차감·효과 0 |
| ITEM10 | 저장 실패·부족 잔액·잠긴/은퇴 대원·잘못된 슬롯 | 잔액·숙련도·영수증 원복/불변 |
| ITEM11 | 창 닫기·취소·늦은 응답 | 잘못된 대상 적용·새 화면 덮기 없음 |
| ITEM12 | 폐기 치료제/가속권, 기본 0개 아이템 | 재노출·사용·판매·기본 지급 변화 없음 |

---

## 11. P07 — 장비 옵션의 명시적 계약

### 11.1 구현

신규 제안 `Inventory/Catalog/EquipmentOptionContractLogic.mlua` 또는 기존 동등 책임에 지원 op와 검증을 모은다. 카탈로그→도메인 역참조를 만들지 않는다.

1. 현재 EquipmentCatalogData의 모든 optionsJson을 파싱해 실제 op와 필드 집합을 추출한다.
2. 전투 소비자 `EquipmentCatalogLogic:ApplyOption`뿐 아니라 `BuildEquipmentExplorationModifiers`와 각 탐험 소비자를 확인한다.
3. op마다 필수 필드, 허용 추가 필드, 숫자 단위/range, enum, 소비 영역을 정의한다.
4. 카탈로그 로딩에서 JSON의 배열 구조, 각 원소 table, 정확한 op, 필수 필드/타입을 검증한다. object를 배열로 오인해 ipairs가 0회 실행되는 경우도 거절한다.
5. 알 수 없는 op를 masterOptions에 저장한 뒤 효과가 있는 척 통과시키지 않는다. 원인 포함 오류를 반환한다.
6. 현재 정상 옵션의 수치·중첩·반올림·소비 시점은 변경하지 않는다. 문서와 코드가 다르면 실제 현재 동작을 비교 기준으로 하고 발견된 별도 밸런스/기획 결함은 분리 보고한다.

최소 확정 예: STAT_FLAT은 `stat`이 지원된 스탯 키이고 `value`가 허용된 유한 숫자여야 한다. 다른 옵션의 부호/상한은 현재 게임 계약에서 추출한다. 모든 숫자에 일괄 0~10000을 적용하지 않는다. rate, percentage point, basis point는 구분한다.

### 11.2 테스트

`EQ01`: 기존 모든 옵션과 장비의 BuildInventoryItem 결과 before/after 의미 동일.

`EQ02`: 같은 기존 옵션 조합으로 신규 장비 템플릿 추가→드롭/보상 획득→창고 표시→장착→전투/탐험 적용→재접속.

`EQ03`: op 오타, STAT_FLAT.stat 누락/오타, string 숫자, NaN/무한대, 잘못된 element, 잘못된 배열 구조→정확한 templateId·option index·field 오류.

`EQ04`: 실제 탐험 전용 옵션을 정상 입력으로 허용하고 실제 탐험 결과까지 검사. ApplyOption에 없다는 이유만으로 거절하지 않음.

`EQ05`: dropEnabled=false인 과거 장비는 기존 소유/표시/장착을 유지하되 새 드롭에서 제외.

`EQ06`: 기존 저장 장비의 bonuses를 현재 카탈로그 수치로 자동 재생성하지 않음. 전체 소유 장비 재산출은 별도 기획 변경이다.

---

## 12. P08 — 기믹의 지원 계약과 새 효과 추가 절차

### 12.1 이번 범위의 구현

이벤트 효과, 환경 기믹, 노드 의미를 하나의 범용 시스템으로 합치지 않는다. 다음 세 경계를 각각 정리한다.

- 이벤트/함정 op: 기존 `builders/lib/event_effect_ops.cjs`와 실제 `DungeonEventLogic` 처리의 일치 검사.
- 환경: 현재 장애물/지진/안개 선언과 `ManualExplorationEnvironmentDomainLogic` 처리 계약 검사.
- 노드: 현재 nodeType↔handlerKind 매핑과 frozen layout 허용 의미의 일치 검사.

현재 중복된 허용 종류를 공유할 소규모 계약 함수/카탈로그를 둔다. 다만 호스트 JS와 mLua를 문자열 복사로 맞췄다는 것만으로 실행 연결을 증명하지 않는다. 각 지원 동작을 실제 메서드로 한 번 이상 실행하는 테스트를 추가한다.

### 12.2 필수 가드

- 신규 op가 선언에 있는데 실제 처리기가 없다면 `UNSUPPORTED_EVENT_OPERATION`으로 거절한다. 성공으로 기록하고 아무 효과도 없는 처리를 허용하지 않는다.
- runtime의 마지막 dispatcher도 미지원 op를 명시적으로 실패시킨다. 앞선 op가 작업용 사본을 바꾼 경우 상위 명령 실패 경로가 사본을 게시하지 않는지 확인한다.
- 잘못된 nodeType/handlerKind는 로더와 복구에서 거절한다. 기존 frozen 버전을 새 버전 목록으로 오해해 파괴적 정규화하지 않는다.
- 효과의 발동 조건을 콘텐츠 ID로 특별 취급하는 기존 코드를 찾는다. 예를 들어 지진 이벤트의 실행 가능 여부는 특정 eventId가 아니라 해당 이벤트의 검증된 효과/조건으로 판단하도록 좁게 옮긴다. 새 이름의 같은 지진 효과도 같은 사전 조건을 적용받아야 한다.
- `extraJson`이 op·필수 열·이미 작성한 값의 의미를 몰래 덮는 경우는 입력 충돌로 거절한다. 기존 정상 사용과 배열 중첩 표현을 먼저 확인한다.
- 확률 선택·효과 적용 순서·부작용 성공 시점을 기존대로 유지한다.

### 12.3 새 기믹 구현자가 따라야 할 체크리스트

`정의/매개변수 → 지원 계약 → 서버 실행 → 자동 탐험 대응 → 클라이언트 상태/설명 → 시작/종료/취소/복구 → 시험 등록`을 문서화한다. 기존 동작 재조합과 진짜 새 동작을 구분한다. 새 기능을 계획서 구현 중 임의로 발명하지 않는다.

### 12.4 테스트

- `GIM01`: 기존 효과를 조합한 새 이벤트→선택/비용/성공/실패/중대 실패 반영.
- `GIM02`: 새 eventId의 기존 지진 효과→기존 지진 중복/불가능 조건 동일.
- `GIM03`: 미지원 op/handler/필수 필드 누락→부작용 전에 거절 또는 작업용 사본 폐기.
- `GIM04`: 앞 op 성공 후 뒤 op 실패→정산/저장/실제 run 부분 변경 없음.
- `GIM05`: 같은 입력에서 수동과 자동의 효과 계약 동일; 자동이 신규 op를 무시하지 않음.
- `GIM06`: 진행 중 저장→재접속→만료/복구→중복 발동·효과 영구 잔존 없음.

---

## 13. P09 — 진행 중 탐험의 패치 정책과 버전 기록

### 13.1 기본 정책: 현재 부분 동결 동작을 보존한다

이번 개선의 기본 정책 이름은 제안 값 `LAYOUT_FROZEN_UNRESOLVED_LIVE_V1`이다.

| 대상 | 기본 정책 |
|---|---|
| 시작 때 확정된 graph/node/encounter 배치, 이미 저장한 대원 snapshot | 저장된 값 사용 |
| 이미 확정한 전투 결과·보상·선택지·예약 효과 | 저장된 결과/본문 및 해당 기존 계약 사용. 재추첨 금지 |
| 아직 선택하지 않은 다음 이벤트/몬스터 후보 | 현재 서버가 사용 중인 검증된 카탈로그 조회 유지 |
| 이미 별도 frozen policy가 있는 부상/회복/환경 등 | 그 기존 policy를 존중하며 live 값으로 덮지 않음 |

이 정책은 현재 부분 동결을 명시하는 것이며, 모든 미래 전투를 출발 시점으로 고정하는 새 모델이 아니다. “패치를 새 탐험부터만 적용”하는 전면 동결은 별도 요구가 생기기 전에는 구현하지 않는다.

### 13.2 버전과 실제 자료를 연결한다

- 기존 `contentVersion`, `balanceVersion`, `runRulesVersion`, `simRuleVersion`의 목적을 문서화한다. 단순 문자열 보관은 구버전 코드 실행 보장이 아니다.
- 신규 제안 `ContentBuildData.csv` 1행은 검증된 콘텐츠 묶음의 재현 가능한 `contentBundleId`와 지원 정책 식별자를 담는다. 기존 동등한 빌드 메타데이터가 있으면 재사용한다.
- 해시는 정렬된 입력 경로와 정규화된 의미 데이터에서 계산한다. 생성 시각·자기 해시 파일·출력 해시를 재귀적으로 포함하지 않는다. 동일 입력이면 동일 ID다.
- 신규 run에 시작 bundle ID를 기존 초기 저장과 함께 기록한다. 이를 위해 별도 주기 저장/원격 조회/카탈로그 전체 저장을 추가하지 않는다.
- 자동→수동 인계와 `BuildRun`은 저장된 시작 버전을 우선 사용한다. 현재 상수로 이전 시작 버전을 덮지 않는다.
- 과거 입력에 버전 근거가 없으면 `LEGACY_UNKNOWN`처럼 미상으로 표시한다. 현재 값을 과거 값으로 소급 대입하지 않는다.
- 이후 live 카탈로그에서 생성한 사건/전투에는 필요 최소한의 사용 bundle 근거를 기존 상세 기록에 동봉한다. 전투 판정·RNG·매 틱 저장량을 늘리지 않는다.

### 13.3 복구 실패 경계

기존 run이 필요로 하는 정의가 없어지는 배포는 호환성 감사에서 막는 것이 우선이다. runtime에서도 미해석 참조가 발견되면 명시 오류로 진행을 중단하고 원래 run/checkpoint/보상/영수증을 보존한다. 하급 숲·기본 몬스터·다른 스킬을 조용히 대신 넣어 복구 성공으로 만들지 않는다.

기존 엔진/전투에서 의도된 비복구 fallback까지 모두 삭제하지 않는다. **이전 저장의 콘텐츠 참조 누락을 정상 신규 기본값으로 오인하는 경로**만 보호한다.

### 13.4 호환 가능한 롤백

- R0: 현재 정본의 호환 기준선 및 reader 지원 상태 확보.
- R1: reader·명시 이관·오류 보존 경로를 먼저 준비한다. 아직 신규 의미를 쓰지 않는다.
- R2: 신규 정의와 작성 경로 검증 후 획득/입장을 허용한다. 실제 서비스 게시에는 별도 승인 필요.
- R3: 문제 시 신규 획득/입장을 중단하고, 이미 소유된 정의와 보상 이행은 유지한다.
- 롤백 후보는 새 소유 ID를 해석할 자료와 reader를 포함한 **호환 rollback build**여야 한다. 과거 Git commit으로 되돌리기만 해서는 안전이 보장되지 않는다.
- 새 behavior를 모르는 과거 바이너리에 정의 CSV만 더해 호환됐다고 판정하지 않는다. 호환 코드가 없으면 그 롤백을 차단하고 forward fix를 준비한다.
- 코드/CSV 배포 방식·월드 수명은 플랫폼의 실제 지원 범위에서 확인한다. 이 계획은 실행 중 모든 인스턴스 동시 교체를 가정하지 않는다.

### 13.5 테스트

`RUN01`: V1 run 저장→V2에 새 던전만 추가→기존 배치·보유·미확정 상태 복원.

`RUN02`: V1 run 저장→동일 던전의 미래 event/monster pool을 V2에서 변경→저장 배치는 동일, 이후 새 선택은 명시한 live 정책대로 동작.

`RUN03`: V1에서 이미 확정된 전투/선택지/보상→V2에서 재접속/재시도→재계산·재추첨·재지급 없음.

`RUN04`: 자동 시작→체크포인트→V2 복구→수동 인계→정산→시작 버전이 현재 상수로 바뀌지 않음.

`RUN05`: 정의 누락/미지원 policy/손상 참조→원래 payload·체크포인트·에너지·보상 보존, SAVE 성공 오표기 없음. 구현된 범위는 배치 버전 유무와 무관하게 미지원 nonempty `patchPolicyId`와 nil이 아닌 비문자열 policy를 `MigrateToCurrent`가 `RestorePayload` 전에 거절하는 것이다. 손상 layout·참조 거절은 아직 닫히지 않았고, `nodeLayoutVersion`이 없고 정책이 빈/`LEGACY_UNKNOWN`이면 기존 `layoutRecoveryRequired` 이관을 유지한다.

`RUN06`: 신규 부가 필드 없는 구형 run→미상 표기를 유지하면서 기존 지원 복구 수행.

`RUN07`: 현재 codec으로 저장/재로드→신규 필드 보존·크기 측정. 기존 alias 변경 없음; 지원하지 않는 형식이면 reader-first 새 버전 도입 후 재검증.

---

## 14. 오류 보고, 성능, 데이터 오염 방지

### 14.1 오류 결과의 제안 형식

```json
{
  "ok": false,
  "code": "EQUIPMENT_OPTION_FIELD_REQUIRED",
  "dataset": "EquipmentCatalogData",
  "row": 12,
  "entityId": "<실제 templateId>",
  "field": "optionsJson[2].stat",
  "message": "STAT_FLAT requires a supported stat key"
}
```

이 예시의 행 번호/ID는 설명용이다. 실제 보고는 파서의 행·필드에서 만든다. 운영자에게 원인을 찾을 정보를 제공하되 전체 계정 payload·비밀값을 로그에 넣지 않는다. 화면에는 로케일 오류 문구를 쓰고 서버 상세는 검토 로그에 둔다.

### 14.2 성능 계약

- 카탈로그는 로드 때 인덱스를 만들고 루프마다 `_DataService:GetTable`을 호출하지 않는다.
- 목록 렌더에서는 snapshot 한 번 취득 후 조회한다. 아이템 하나마다 전체 카탈로그 재복사 금지.
- 고유 행동 분리는 RNG 호출 수·예약 수·전투 tick 수를 증가시키지 않아야 한다.
- 모든 run에 전체 던전/몬스터/스킬 카탈로그를 저장하지 않는다.
- 새로운 아이템 추가로 기본 stackable key가 증가하는 기존 동작을 숨기지 말고 Inventory/Resources 실제 저장 바이트를 측정한다. 기능과 무관한 희소 저장 전면 개편은 하지 않는다.
- baseline N, 격리 2N 콘텐츠 입력에서 로드 시간·목록 생성 시간·catalog 조회 수·저장 바이트를 함께 기록한다. 모델 계정·입력 크기를 명시하고 실제 라이브 부하 결과로 포장하지 않는다.
- 기존 저장 warning/max 한도는 늘리지 않는다. 초과하면 필수 데이터와 추가 진단의 책임을 분리해 해결한다.

### 14.3 무변경 조건

최종 제품 데이터에는 새로운 플레이 콘텐츠를 남기지 않는다. 고유/일반 스킬의 기존 이름·매개변수·효과, 장비 능력치·가격·드롭 확률, 던전 보상·경험치, 계정 최초 지급은 기준선과 동일해야 한다. 허용 차이는 정본 위치, 신규 확장 열/메타데이터, 명시된 오류 처리 및 누락된 보유 소모품 표시/기존 사용 흐름 연결이다. 다만 사용자가 승인한 MON06 우선 조건에 따라, **새 몬스터 전투에서는 드롭 스킬북과 플레이어 장착이 같은 정의를 실행한다.** 기존 몬스터 별도 패턴을 이 정의로 교체하면서 달라지는 전투 수치·대상·RNG 소비는 의도된 변경으로 전후 차이를 기록한다. 이미 저장된 run은 시작 당시 전투 명세를 유지한다.

MON07 부분 실측(2026-09-24, Maker의 계정 저장 없는 합성 전투, 주황버섯 1개체·동일 파티/seed=12345): 신규 공통 스킬북 경로는 `skill_monster_mon_orange_mushroom` 3회 사용, 파티 피격 93, RNG 인덱스 64, cue 131개였다. 구형 저장 run 방식의 `leap` 명세는 5회 사용, 파티 피격 121, RNG 인덱스 70, cue 141개였다. 두 경우 모두 PARTY 승리다. 이는 의도된 차이의 한 표본이며 전체 106종 전후 비교를 대신하지 않는다.

추가 호스트 회귀 `monster_book_effect_delivery_regression.py`는 현행 106종 모두를 동일한 합성 파티/seed의 실제 전투 루프에서 구형 패턴과 신규 스킬북 경로로 각각 실행해 ID별 승패·피격·HP·MP·RNG·시전 횟수를 기록했다. active 93종과 passive 13종을 포함하며, 승패 4종·피격 74종·HP 87종·RNG 78종·시전 횟수 94종에서 차이가 났다. 짧은 합성 전투라 모든 장기 효과나 Maker 애니메이션의 검증은 아니다.

---

## 15. 통합 검증 설계와 정확한 실행 방식

### 15.1 기존 테스트를 재사용한다

다음은 작성 시 실제 존재를 확인한 경로다. 구현 시작 시 현재 위치와 실행 계약을 다시 확인한다.

```powershell
python -B tools/msw/tests/storage/content_manifest_startup_regression.py
python -B tools/msw/tests/exploration/monster_skill_regression.py
python -B tools/msw/tests/exploration/monster_skill_scheduler_regression.py
python -B tools/msw/tests/exploration/monster_skill_duration_regression.py
python -B tools/msw/tests/lifecycle/level_up_monster_skill_regression.py
python -B tools/msw/tests/lifecycle/unique_selection_inheritance_regression.py
python -B tools/msw/tests/exploration/inherited_unique_combat_regression.py
python -B tools/msw/tests/ui/skill_retirement_regression.py
python -B tools/msw/tests/exploration/frozen_session_schema_regression.py
python -B tools/msw/tests/lifecycle/retired_remedy_regression.py
```

수정한 메서드의 필요한 의존성을 실제 하네스에 로드한다. 제품 메서드를 성공 stub으로 바꾸지 않는다. 테스트의 고정 총개수 assertion은 현재 fixture의 결과 검증인지 확장 자체를 막는 계약인지 구분한다. 기본 콘텐츠 106/50을 보존하는 fixture assertion은 유지할 수 있지만, 확장 가능한 전체 로더의 상한으로 쓰면 안 된다.

### 15.2 신규 집중 테스트 파일 제안

기존 테스트로 충분한 사례는 거기에 추가한다. 아래 이름은 아직 없는 **신규 제안**이다.

| 경로 | 포함 요구사항 | 등록 그룹/중요도 |
|---|---|---|
| `tests/storage/content_identity_compatibility_regression.py` | ID01~ID10, 부분 이관 원본 보호 | storage/core |
| `tests/tooling/content_generation_extensibility.test.cjs` | 무쓰기·단일 소유권·N+1·정본 일치·중도 실패 | tooling/tool |
| `tests/exploration/dungeon_catalog_extension_regression.py` | DUN01~DUN06의 서버 경로 | exploration/core |
| `tests/ui/dungeon_extension_visibility_regression.py` | 전 항목 노출·선택 ID·상세 복귀 | ui/feature |
| `tests/exploration/unique_behavior_extension_regression.py` | 10×5 동등성·11번째 행동 재사용·상태 격리 | exploration/core |
| `tests/economy/consumable_use_catalog_regression.py` | ITEM03~ITEM10·원자 차감 | economy/core |
| `tests/ui/owned_item_catalog_visibility_regression.py` | ITEM01/02/05/06/11/12 | ui/feature |
| `tests/economy/equipment_option_contract_regression.py` | EQ01~EQ06 | economy/core |
| `tests/exploration/gimmick_extension_contract_regression.py` | GIM01~GIM06 | exploration/core |
| `tests/exploration/content_patch_resume_regression.py` | RUN01~RUN07 | exploration/core |

실제 경로 앞에는 `tools/msw/`를 붙인다. 모든 신규 파일을 `tools/msw/tests/test_catalog.json`에 `file/group/priority/purpose`로 등록하고 README를 업데이트한다. `tests/` 바로 아래에 무분류 파일을 추가하지 않는다.

### 15.3 통합 추가 fixture

같은 격리 데이터 묶음에 다음을 넣는다.

- 기존 등급·테마의 추가 던전 1개.
- 기존 동작을 쓰는 몬스터와 대응 스킬 1쌍.
- 기존 behavior를 재사용하는 고유 계열 1개/5단계.
- 기존 옵션을 조합한 장비 1개.
- 재료 1개, 기존 MASTERY를 재사용하는 소모품 1개.
- 기존 op 조합의 이벤트 1개와 그 풀 연결.

정의만 복사한 가짜 성숙 계정으로 전체 흐름 검증을 대체하지 않는다. 시작 계정은 기존 정식 bootstrap을 사용하고 신규 항목 지급은 격리된 서버 보상/시험 경로로 실행한다. native IO/clock/resource가 포트이면 결과에 명시한다. fixture는 라이브 콘텐츠나 실제 리소스 검증으로 간주하지 않는다.

통합 순서: bootstrap→목록→던전 선택→전투/이벤트→획득→정산→창고→아이템 사용/장착→저장→cold 재로드→동일 요청 재시도→기존 run 복구. 각 단계에서 앞 단계의 실제 결과를 다음 입력으로 사용한다.

### 15.4 단계별 명령

기존 생성기의 현재 지원 명령:

```powershell
node tools/msw/builders/generate_content_datasets.cjs --dry-run
node tools/msw/builders/generate_monster_skills.cjs --check
node tools/msw/audit_canonical_dungeon_content.cjs
```

P02 구현 이후에는 공통 `--check` 계약으로 검사한다. 아직 지원하지 않는 `--check`를 기존 도구에 전달하고 성공했다고 보고하지 않는다. dry-run의 exit 0은 생성 차이가 없다는 뜻이 아니므로 changed 목록을 함께 확인한다.

그룹 검증:

```powershell
node tools/msw/tests/run_architecture_review.cjs --suite economy --list
node tools/msw/tests/run_architecture_review.cjs --suite storage
node tools/msw/tests/run_architecture_review.cjs --suite lifecycle
node tools/msw/tests/run_architecture_review.cjs --suite exploration
node tools/msw/tests/run_architecture_review.cjs --suite ui
node tools/msw/tests/run_architecture_review.cjs --suite tooling
```

통합 마감 때 관련 코드 편집을 멈춘 뒤:

```powershell
node tools/msw/tests/run_architecture_review.cjs --suite core
node tools/msw/audit_release.cjs
node tools/msw/tests/run_architecture_review.cjs
```

기능 검사를 편집마다 전체 반복 실행하지 않는다. 집중 회귀→관련 그룹→최종 전체 순서로 진행한다. 마지막 전체 실행 중 소스가 변하면 시작/종료 해시를 기록하고 영향을 받은 범위만 재검증한다. 명령의 실제 종료와 전체 결과를 회수한 뒤 완료 판정한다.

### 15.5 Maker/실제 반영 검증

호스트 통과와 별개다. 지원되는 도구가 있는 환경에서 Stop→Refresh→Build log→Play→normal log와 `PROJECT_READY`를 확인한다. UI 진입은 프로젝트가 요구하는 실제 Navigate 경로를 사용한다.

격리된 시험 환경에서 추가 항목의 화면 노출, 대상 선택, 실제 애니메이션, 사용 후 수량/효과, 재접속, 자동→수동 인계를 검증한다. 도구 전달 성공만으로 화면/저장 성공을 주장하지 않는다. 불가능한 검증은 `NOT_RUN`으로 남기되 로컬 구현과 가능한 회귀는 끝낸다. 실계정 지급·게시·배포는 별도 승인 없이 하지 않는다.

---

## 16. 앞으로 콘텐츠를 추가하는 사람의 작업 절차

### 16.1 새 던전

`master/dungeons.json` 행→실제 graph/기존 graph 재사용→몬스터 풀→차원 보스 풀→이벤트/히든 후보→A/B 로케일 키→선택/맵/로딩 리소스→check→노출/출발/복구 시험. 지원된 기존 grade/theme만 쓰는 추가에 공통 제품 코드를 수정하지 않는다.

### 16.2 새 몬스터와 대표 일반 스킬

`master/monsters.json`→외형/로케일→등장 풀→`master/monster_skills.json`→실제 검증된 전용 스킬 리소스→`MonsterDropData`의 BASE 및 필요한 HIDDEN 행→check→몬스터 실행/스킬북 획득/플레이어 장착/재접속. 개수 상수 수정 없음.

### 16.3 새 고유 계열

5단계 정의·behaviorKey·필수 매개변수·generationEnabled·표시→check→신규 생성/단계 선택/전승/전투 상태 격리. 기존 behavior 재사용이면 전투 ID 분기를 추가하지 않는다. 새 behavior면 별도 행동 구현과 전용 회귀를 추가한다.

### 16.4 새 재료

원장 store/category/초기량→표시 카탈로그/로케일→획득처→기존 사용처의 규칙 연결→보유 목록/비용 미리보기/차감·재접속. 기존 플레이어에게 지급하지 않을 항목의 initialAmount는 0으로 시작한다. 현재 Inventory 이관은 누락된 key에 initialAmount를 채우므로 새 key에 양수 초기량을 주면 기존 계정에도 반영될 수 있다. 이번에 추가하는 시험 외 신규 항목은 명시적 지급 승인 없이는 0을 유지하고 기존 계정의 미승인 지급 0을 검사한다.

### 16.5 새 장비

EquipmentCatalog→필요 alias·EquipmentData·Visual·로케일 및 기존 reference→dropEnabled와 실제 획득처→옵션 계약 검사→장착/전투/탐험/분해/재접속. 새 슬롯/새 op는 별도 구현이다.

### 16.6 새 소모품

원장→표시→ItemUseData의 지원 useKind와 기존 parameter 참조→획득처→목록/전용 대상 선택→서버 사용→차감/효과/실패 복원/재시도. 신규 목록용 ID 분기와 기존 효과용 ID 분기를 추가하지 않는다.

### 16.7 새 기믹/이벤트

기존 효과 재조합이면 메타데이터·EventEffectData·풀·로케일을 작성한다. 새 op/환경/노드 종류이면 지원 계약, 실제 서버 처리, 자동 처리, 화면 상태, 저장/취소/복구, 전용 회귀를 함께 추가한다. 미구현 종류를 데이터에 먼저 등록해 성공처럼 통과시키지 않는다.

---

## 17. 정본 문서 갱신과 인계 산출물

관련 구현이 바뀐 부분만 다음 문서를 갱신한다.

- `Docs/Architecture_Guide.md`: 정본→생성→검증→실행 책임, 새 catalog/application의 의존 방향.
- `Docs/GDD_Appendices/02_DB_Table_Spec.md`: 새 부가 필드/ID 호환/실제 저장 변경이 있는 부분.
- `Docs/GDD_Appendices/13_Skill_Equipment_Master_Data.md`: behavior/옵션/아이템 사용 계약.
- `Docs/GDD_Appendices/14_Monster_Event_Master_Data.md`: 몬스터-스킬 관계, 드롭 정본, 이벤트 효과 권위.
- `Docs/GDD_Appendices/15_Dungeon_Map_Data_Spec.md`: 던전 정본, 추가 절차, 부분 동결.
- `Data/Catalogs/DATA_EDIT_HERE.md`, `ASSET_EDIT_HERE.md`: 사람이 실제로 수정할 파일과 금지된 산출물 수정.
- `Docs/Operations/Live_Content_Update_Runbook.md` (신규 제안): check·시험·승인·획득 중단·호환 rollback 절차.
- `tools/msw/tests/test_catalog.json`, `tests/README.md`: 실제 새 검사 등록.

최종 인계에는 다음 표를 작성한다.

| 요구사항 | 구현 파일/메서드 | 테스트 ID | 명령/exit/개수 | 증거 경로 | Maker 상태 |
|---|---|---|---|---|---|
| F01~F17 및 P01~P09 | 실제 값 | 실제 값 | 실제 값 | 실제 값 | PASS/NOT_RUN/FAILED |

추가 첨부: 생성 전후 ID 집합 diff, 허용된 CSV 열/메타데이터 diff, 기존 전투 동등성 결과(MON06으로 의도적으로 달라진 새 몬스터 전투는 전후 차이표), 미해석 ID/저장 실패의 원본 보존 결과, fixture가 제품 데이터에 남지 않았다는 검사, Git 최종 status, 미완료 목록.

---

## 18. 최종 완료 게이트

다음 모두를 충족해야 이 계획의 **로컬 구현·호스트 검증 완료**라고 보고한다.

- [ ] 던전 생성기의 4×5 콘텐츠 목록 의존이 제거되고 같은 grade/theme의 추가 던전이 코드 변경 없이 연결된다.
- [ ] 106/10/50 총개수 상한이 사라졌지만 1:1/5단계/필수 매개변수/리소스 완전성은 유지된다.
- [ ] 고유 identity와 behavior가 분리되고 기존 10×5 행동의 동등성이 증명된다.
- [ ] 구형 이관의 후보 풀을 신규 콘텐츠 증가가 바꾸지 않는다.
- [ ] 알 수 없는 소유 스킬 ID를 임의 기본값으로 바꾸지 않으며 부분 이관/저장이 없다.
- [ ] 보유 재료/소모품이 목록에서 누락되지 않고 폐기 콘텐츠는 부활하지 않는다.
- [ ] 신규 itemId가 기존 MASTERY 동작을 데이터로 재사용하며 요청한 아이템만 정확히 차감한다.
- [ ] 재시도·저장 실패·다른 입력의 동일 요청 ID 사용이 검증됐다.
- [ ] 장비 전투/탐험 옵션의 지원·필수 필드·타입 검증이 실제 소비자와 일치한다.
- [ ] 이벤트/기믹 지원 선언과 실제 실행이 일치하고 미지원 동작이 성공 처리되지 않는다.
- [ ] 진행 중 탐험의 부분 동결 정책, 시작/사용 버전, 참조 실패 원본 보존이 확인됐다.
- [ ] 생성기는 단일 정본·check 무쓰기·반복 생성 불변·명시 publish를 지킨다.
- [ ] 신규 테스트가 정식 실행 목록에 등록되고 집중/관련/최종 전체 결과가 회수됐다.
- [ ] 기존 데이터 수치와 보상·RNG·소유 정보의 허용 외 변경이 없다.
- [ ] 시험 콘텐츠·임시 파일·비밀정보가 제품 데이터에 남지 않았다.
- [ ] 관련 정본 문서와 실제 실행 명령이 최신화됐다.
- [ ] Git 커밋·게시·실계정 쓰기를 하지 않았으며 별도 승인 사항을 표시했다.

Maker/실제 배포 검증이 남았으면 위 완료 표현 뒤에 **“Maker/배포 검증 미완료”**를 반드시 붙인다. 장기·대량 실측을 하지 않았다면 그 성능·운영 안정성까지 검증했다고 확대하지 않는다.

### 18.1 2026-09-24 검토 상태

위 완료 게이트는 아직 닫히지 않았다. MON06은 신규 몬스터 명세의 `bookSkillId`가 실제 전투에서 플레이어와 동일한 스킬북 정의를 사용하도록 수정했다. 호스트 회귀에서 106종 조립·실행, 신·구 저장 명세 분리, 106종의 짧은 합성 전투 전후 차이를 확인했다. Maker Refresh/Build/Play 후 계정 저장 없는 주황버섯 합성 전투 1건은 실행했으나, 추가 107번째 리소스의 실제 Maker 애니메이션과 실계정·배포는 미검증이다. 기존 10계열×5단계는 기준 커밋 `14a6978f`의 전투·카탈로그 코드와 각각 241틱 동안 피해·회복·HP/MP·RNG·전승·기여도를 비교해 50건 일치를 확인했다. 격리된 원장 N/2N 모델 계정의 로드·목록·조회 수와 Inventory/Resources 저장 바이트도 측정했으나 라이브 부하나 전체 계정 payload는 아니다.

ITEM05 호스트 경로: 빈 roster의 `SupportRender`는 `GROWTH_ITEMS`에서 반환하지 않고 `SupportRenderGrowthItems` → `BuildGrowthItemView` → 그리드/상세 프레젠터로 계정 MATERIAL/CONSUMABLE을 만든다. 대원이 필요한 사용은 `disabledReason=CHARACTER_REQUIRED`이며 사용 버튼과 `UseSelectedGrowthSlot`이 요청을 보내지 않는다. 2026-09-24 Maker Stop→Refresh→Build(오류 0, 경고 43)→Play에서 `OPEN_MANAGEMENT` 전환 완료·MODAL/MANAGEMENT 소유권을 확인했다. 클라이언트 메모리의 빈 roster fixture로 `mastery_stone=3` 소비품 슬롯 표시, `CHARACTER_REQUIRED`, 사용 버튼 비활성 및 `dimension_crystal_fragment=7` 재료 슬롯 표시를 확인하고 원래 스냅샷을 복원했다. 사용/지급 RPC는 호출하지 않았다. 그러나 Play 도중 프로젝트의 `PERIODIC_5M_SERIALIZED` 자동저장이 `keys=1`로 1회 성공했으므로 **실계정 쓰기 없음이라고 주장할 수 없다**. 이를 감지한 뒤 Play를 중단했다. `GrantStarter`의 `AddWalletOnce` 인자는 `scout_ticket`·`scout_instant_ticket`뿐이며 폐기 치료제/가속권 판매 메서드는 제품에 없다.

RUN07 격리 호스트 회귀는 현재 `ACTIVE_RUN_TEXT_KEYS_4` codec에서 시작 버전·bundle/policy 6필드의 encode/decode·cold JSON 재로드 보존과 기존 alias 1,207개의 전후 불변을 확인했다. 모델 run 논리 371B·저장 439B이며 실제 대형 run 용량·DataStorage 저장 검증은 아니다.

RUN05 호스트 회귀는 `nodeLayoutVersion` 유무와 무관하게 미지원·비문자열 policy를 원본 JSON·체크포인트·에너지·보상 영수증을 바꾸지 않고 거절하며, nil/빈 값/`LEGACY_UNKNOWN` 구형 이관을 보존한다(10/10 통과). 손상 layout·참조와 실제 bootstrap/저장 경로는 별도 미검증이다.

EQ 추가 호스트 회귀는 실제 `EquipmentCatalogLogic:EnsureLoaded`·`ValidateCatalog`를 현재 72개 enabled 장비 행에 실행한 뒤 전부 `Get`·`BuildInventoryItem`으로 생성했다(장비 파일 13/13 통과). 별도 호스트 시험은 72개 Inventory JSON 왕복과 슬롯별 대표 3개 장착·재로드·전투 보너스를 다룬다. 기준 커밋 대비 72개 전수 옵션 의미 동등성과 `dropEnabled=true` 52개의 장착·재접속·전투/탐험 결과 전수 비교는 아직 아니다.

DUN 추가 던전의 호스트 회귀는 6/6 통과했다. 새 회귀는 실제 서버 `RequestStartRun` 입구에서 스쿼드 검증, 에너지 10 차감·run 잠금, `MANUAL_DISPATCH` 저장, `enabled=false` 후 기존 run의 cold `Hydrate`·동결 배치 유지와 신규 시작 거절을 확인한다. 테스트 계정·저장소·그래프는 호스트 포트/격리 fixture이므로 Maker의 실제 서버·DataStorage 검증으로 확대하지 않는다. 다중 행 `+=`를 처리하도록 호스트 mLua 추출기를 보완하고 경계 회귀도 추가했다.

별도 격리 테스트 계정이 없어 사용자는 추가 Maker Play 검증을 보류했다. Maker 항목과 계획서 전체 완료 판정은 미완료로 둔다.

이번 확장 집중 회귀, 두 생성기의 `--check`와 던전 정본 감사는 통과했다. 관련 그룹, `run_architecture_review.cjs --suite core`, 인자 없는 전체 실행 및 `audit_release.cjs`는 종료 코드 1이므로 통과했다고 보고하지 않는다. 2026-09-24 재실행 시 전체 회귀는 217개 파일 중 176개 통과·41개 실패였고, 릴리스 감사는 1,726건 실패였다. 병행 진행 중인 크레딧/저장소 변경의 실패와 기존 전투·연맹·UI·아키텍처 실패를 이번 확장 회귀 통과와 구분한다. 자동 시작→실제 체크포인트→V2 cold 복구→수동 인계의 RUN04 전체 연결, Maker 추가 리소스 애니메이션 및 전체 회귀/감사 통과는 여전히 미완료다. 실제 미사용 파란 달팽이 `mob/0100101.img`의 stand/move/hit/die animationclip은 Maker에서 각각 1/4/1/3프레임으로 로드됐으나, 107번째 몬스터의 전체 조립·재생 검증은 아니다. 소스가 병행 변경되는 동안 얻은 전체 결과를 고정된 최종 스냅샷으로 보지 않는다. 커밋·게시·수동 실계정 쓰기는 하지 않았지만, 위 Play 세션에서 주기 자동저장 1회가 발생했다.

ITEM05 수정 후 재실행한 UI 그룹은 26/27(기존 live-auto 가방 1건 실패), lifecycle 그룹은 19/23(캐릭터 원장·출정 비용·승급 관련 4건 실패)으로 exit 1이다. 릴리스 감사 실패 건수는 수정 전후 모두 1,726건이며 수정한 UI 로직에 걸린 위반 건수는 21건으로 증가하지 않았다. 집중 UI/폐기 아이템 회귀는 각각 5/5 통과했다.

RUN05 보강 후 재실행한 exploration 그룹은 40/51 파일 통과·exit 1이다. 이 그룹의 확장 집중 파일(MON06/MON07, 던전, 10×5 고유 스킬, 기믹, 진행 중 run)은 통과했고, 전투 표시·침략·변이 등 다른 파일 11개는 실패했다. 이 결과도 병행 수정 중인 작업 트리의 호스트 실행이며 Maker 또는 고정 릴리스 스냅샷 검증은 아니다.

**2026-09-24 작업 중단 시점:** 사용자 요청으로 Cursor CLI 후속 작업을 중지했다. 추가 던전의 `RequestStartRun`·비활성화 후 cold 복구 호스트 회귀는 6/6 통과했다. 별도로 `content_patch_resume_regression.py`에 RUN04 실제 자동 시작→체크포인트 저장·cold 로드→수동 인계→정산을 잇는 테스트를 추가했으나, 마지막 실행에서 필요한 호스트 의존성 연결을 보완하던 중 중단되어 **이 새 테스트의 통과는 확인되지 않았다**. 따라서 기존 10/10 결과를 수정된 테스트 파일 전체의 최종 결과로 간주하지 않는다. `run_architecture_review.cjs --suite core`와 `audit_release.cjs`를 다시 실행했으며 둘 다 exit 1이었다. core 실행 중에도 작업 트리가 변경되어 고정된 최종 스냅샷 결과는 아니다. 신규 코드를 더 수정하거나 검증을 재개하지 않았고, 격리 계정 부재로 추가 Maker Play도 보류했다. 재개 시 RUN04 테스트의 실패 원인과 호스트 의존성 연결을 마무리한 뒤 해당 파일·core·전체 실행·릴리스 감사를 **동일한 고정 소스 상태에서** 다시 회수하고, Maker/배포 항목은 별도 검증 가능 조건에서 닫아야 한다. 이 중단 기록은 완료 판정이 아니며 18장의 체크박스는 그대로 미완료다.

**2026-09-24 직접 재개 중간 상태:** RUN04의 기존 테스트는 실제 자동 출발 후에도 `runRulesVersion`만 남고 나머지 시작 버전이 `LEGACY_UNKNOWN`이 되어도 통과하는 허점이 있었다. `AutoExplorationSimulationLogic:CreateInitialLiveSession`이 첫 체크포인트 전에 전투·run 규칙·밸런스·콘텐츠·bundle·patch policy의 시작 값을 기록하도록 수정했다. RUN04 호스트 테스트는 V2 상수로 바꾼 뒤 cold 로드→수동 인계→정산 완료→정산본 JSON cold 재시도에서 시작 버전 유지와 gold 7의 1회 지급을 요구한다. 호스트 DataService·DataStorage와 합성 정산 화물은 포트이며 Maker 결과가 아니다. `content_patch_resume_regression.py` 11/11, `frozen_session_schema_regression.py` 9/9, 추가 던전 6/6, MON06/07 3/3, live 자동 체크포인트 32/32는 exit 0이다. MON06의 기존 별도 패턴과 공통 스킬북 전투 차이는 §14.3의 106종 합성 비교값 그대로 유지한다. 두 생성기 `--check`는 변경 출력 없이 exit 0이고 던전 정본 감사도 exit 0이다. 관련 그룹은 economy 15/19, storage 55/66, lifecycle 19/23, exploration 수정 후 45/51, ui 25/27, tooling 18/28로 모두 exit 1이다. 진단용 core는 105/133·exit 1, 릴리스 감사는 실패 1,722건·exit 1이다. 인자 없는 전체 실행은 병행 생성된 미등록 `exploration_command_boundary_regression.py`를 발견하고 테스트 실행 전 exit 1로 중단됐다. core 실행 도중 코드·테스트 입력 SHA-256이 `42354449…67310f5b`에서 달라지고 신규 소스 파일도 추가됐으므로 이 결과를 고정 소스 검증으로 취급하지 않는다. 소스 병행 변경이 끝난 뒤 관련 그룹·core·전체·감사를 재실행해야 하며, 18장의 완료 체크는 유지한다. 별도 격리 계정이 없으므로 Maker Play는 재개하지 않았다.

**2026-09-25 고정 호스트 검증 및 현재 작업 트리 경계:** 병행 수정 중인 원본을 보존하기 위해 `6f8fdda7` 기반 시스템 임시 Git worktree에 당시 미커밋 파일, 공식 `.agents/skills`, `SourceAssets`를 복사했다. 10,084개 작업 파일의 복사 전·후 및 전체 실행 후 SHA-256은 모두 `c38b3e7e9461b70aead1e6a190a21728f6460bfb5d23a4f94b30d1c44634d805`였다. 원본은 복사 뒤에도 전투·변이·저장소 소스가 병행 변경됐으므로 아래 전체 수치는 **복사 시점 스냅샷**의 결과다. 현재 원본에서는 후속 분리로 시작 버전 기록 위치가 `AutoExplorationSimulationLogic:CreateInitialLiveSession`으로 옮겨졌고, 그 경로의 RUN04 집중 파일을 다시 실행해 11/11·exit 0을 확인했다. 원본의 최신 전체 검증은 아직 아니다.

| 고정 스냅샷 명령 | 결과 |
|---|---|
| `python -B tools/msw/tests/exploration/content_patch_resume_regression.py` | 11/11, exit 0; 실제 자동 시작→체크포인트→V2 cold 로드→수동 인계→합성 화물 정산→cold 재시도에서 시작 버전·gold 1회 지급 확인 |
| `node tools/msw/builders/generate_content_datasets.cjs --check` / `generate_monster_skills.cjs --check` / `audit_canonical_dungeon_content.cjs` | 모두 exit 0; 변경 출력 없음, 20개 던전·106개 몬스터 정의 |
| `run_architecture_review.cjs --suite economy` / `storage` / `lifecycle` | 15/19, 55/66, 19/23; 모두 exit 1 |
| `run_architecture_review.cjs --suite exploration` / `ui` / `tooling` | 46/52, 26/28, 18/28; 모두 exit 1 |
| `run_architecture_review.cjs --suite core` / 인자 없는 전체 | 106/134, 183/221; 둘 다 exit 1 |
| `node tools/msw/audit_release.cjs` | 실패 1,722건, exit 1 |

전체 로그는 프로젝트 밖 `%TEMP%/de-live-content-20260924/complete-*.log`와 `frozen-{economy,storage,lifecycle}.log`에 보관했다. 전체 러너에서 `content_identity_compatibility`, `content_generation_extensibility`, `equipment_option_contract`, `consumable_use_catalog`, `content_extensibility_acceptance`, `monster_book_effect_delivery`, `dungeon_catalog_extension`, `unique_behavior_extension`, `gimmick_extension_contract`, `content_patch_resume`, `owned_item_catalog_visibility` 파일은 각각 exit 0이었다. 실패 38개 파일은 저장·크레딧/replay, 연맹·우편·캠페인, 캐릭터 수명주기·리그, 자동 step 상한·취소·미니게임·침략·변이, 운영자 양식·live 자동 가방으로 나뉜다. 기존 §18.1에 기록된 실패와 병행 저장소/운영자 변경을 구분하되, 기준 HEAD와 동일 조건의 전후 실행이 없어 개별 실패 전부의 발생 시점을 단정하지 않는다. 이번 확장 집중 파일의 신규 실패는 확인되지 않았다.

| §18 게이트 순서 | 이번 호스트 근거 | 아직 닫지 못한 범위 |
|---:|---|---|
| 1 | 추가 던전 회귀 6/6 | 새 리소스의 Maker 선택·출발 |
| 2 | 106종·확장 생성기 check와 N+1 fixture | 107번째 실제 Maker 조립·애니메이션 |
| 3 | 기존 10×5 호스트 동등성 및 새 behavior 재사용 회귀 | 새 전투 Maker 재생 |
| 4 | 고정 구형 이관 풀 호환 회귀 통과 | 실제 계정 재접속 |
| 5 | 미해석 소유 ID 거절 호스트 회귀 통과 | 실제 저장 실패 복구 |
| 6 | 보유 재료·소모품 목록/폐기 회귀 통과 | 격리 계정에서 실제 화면·저장 재확인 |
| 7 | 신규 ID의 MASTERY 재사용·정확한 차감 회귀 통과 | 실계정 사용은 금지 상태 |
| 8 | 요청 재시도·저장 실패·ID 충돌 호스트 회귀 통과 | native DataStorage 확인 |
| 9 | 장비 카탈로그/옵션 계약 호스트 회귀 통과 | 52개 드롭 장비의 장착·재접속·전투/탐험 전수 |
| 10 | 기믹 지원 계약 호스트 회귀 통과 | 실제 Maker 이벤트 연출·복구 |
| 11 | RUN04 시작 버전·정산 멱등성 통과 | 손상 layout/참조의 전체 bootstrap·저장 보호, Maker cold 복구 |
| 12 | 두 생성기 check 무쓰기·정본 감사 통과 | 실제 publish는 별도 승인 전 금지 |
| 13 | 신규 테스트 등록과 그룹/core/전체 결과 회수 | 그룹·core·전체 exit 1 해결 및 최신 원본 재실행 |
| 14 | 스냅샷의 106종 MON06 의도된 차이 기록 | 병행 변경 후 전체 데이터·RNG·보상 차이 재감사 |
| 15 | 격리 fixture 사용, 대상 정본 check 무변경 | 최신 원본의 시험 데이터·비밀정보 전수 확인 |
| 16 | 이 계획서와 테스트 README 갱신 | 병행 수정된 설계 정본과 최신 코드 재대조 |
| 17 | 이번 재개에서 커밋·게시·Maker Play·의도적 실계정 쓰기 없음 | 앞선 Play 자동저장 1회 사실 유지; Maker 재개 조건 필요 |

2026-09-25 현재 원본의 추가 읽기 전용 확인은 RUN04 파일 11/11·exit 0, 두 생성기 `--check` 및 던전 정본 감사 모두 exit 0·변경 출력 없음이다. 다만 원본의 인자 없는 전체 러너는 새 병행 테스트 `mutation_catalog_boundary_regression.py`가 아직 정식 목록에 없어 `--list`부터 exit 1이고, 전투·변이·저장소 코드도 스냅샷 이후 계속 변경됐다. 최신 원본의 전체 통과 수를 위 스냅샷 수치로 대체하지 않는다.

현재 원본의 `monster_book_effect_delivery_regression.py`도 3/3·exit 0이다. 106종의 공통 스킬북 실행은 유지되며 구형 별도 패턴 대비 승패 4종·피격 74종·HP 87종·RNG 78종·시전 횟수 94종의 합성 전투 차이가 재현됐다. 이는 사용자 결정에 따른 의도된 차이지만 Maker의 실제 스킬·드롭·애니메이션 검증은 아니다.

Maker/배포 검증과 계획서 전체 완료는 계속 미완료다. 별도 격리 계정 또는 자동저장이 절대 실계정에 닿지 않는 시험 환경, 그리고 병행 소스 변경이 끝난 최신 원본이 확인돼야 Stop→Refresh→Build→Play·저장/재접속·추가 리소스 연출 검증을 재개할 수 있다.

### 18.2 호스트 회귀·릴리스 감사 상세 판독(2026-09-25 고정 스냅샷)

**집계 단위와 적용 범위:** 아래 수치는 §18.1의 SHA-256 `c38b3e7e9461b70aead1e6a190a21728f6460bfb5d23a4f94b30d1c44634d805`로 고정한 복사본에서 나온 것이다. `run_architecture_review.cjs`의 221은 개별 단언이나 게임 장애 수가 아니라 실행 대상 **테스트 파일 수**이고, 38은 그중 exit 1인 **파일 수**다. 한 파일에는 여러 검증이 들어갈 수 있다. `audit_release.cjs`의 1,722는 게임 장애 수나 실패 테스트 수가 아니라 전체 소스·데이터를 훑어 위치·키·의존 관계별로 누적한 **감사 지적 항목 수**다. 두 숫자를 더하거나 같은 종류의 실패로 취급하지 않는다. 이 기록만으로 플레이 정상 여부를 보증하거나 1,722개의 독립적인 런타임 결함이 있다고 주장할 수 없다.

| 실행 범위 | 통과/전체 테스트 파일 | 실패 파일 | 종료 코드 |
|---|---:|---:|---:|
| `node tools/msw/tests/run_architecture_review.cjs --suite economy` | 15/19 | 4 | 1 |
| `--suite storage` | 55/66 | 11 | 1 |
| `--suite lifecycle` | 19/23 | 4 | 1 |
| `--suite exploration` | 46/52 | 6 | 1 |
| `--suite ui` | 26/28 | 2 | 1 |
| `--suite tooling` | 18/28 | 10 | 1 |
| `--suite core` | 106/134 | 28 | 1 |
| 인자 없는 전체 실행 | 183/221 | 38 | 1 |

전체 실행 요약의 실패 파일 38개를 **경로별로만** 묶으면 다음과 같다. 폴더 분류는 원인·심각도 또는 이번 확장 변경에 대한 귀책 판정이 아니다. 파일명은 모두 `tools/msw/tests/<폴더>/` 아래의 상대명이다.

| 폴더 | 실패 수 | 실패 파일 |
|---|---:|---|
| `storage` | 11 | `live_release_safety_regression.py`, `live_inline_checkpoint_credit_regression.py`, `replay_segment_credit_regression.py`, `active_run_codec_credit_regression.py`, `storage_credit_observation_regression.py`, `storage_credit_integration_regression.py`, `storage_credit_exhaustion_regression.py`, `manual_replay_retention_backlog_regression.py`, `manual_replay_retention_failure_regression.py`, `run_history_codec_capacity_regression.py`, `login_hook_failure_regression.py` |
| `tooling` | 10 | `credit_connected_dispatch_regression.py`, `persistence_candidate_probe_regression.py`, `credit_connected_account_regression.py`, `credit_connected_settlement_regression.py`, `credit_connected_takeover_regression.py`, `credit_connected_retention_regression.py`, `credit_connected_lifecycle_regression.py`, `credit_full_flow_regression.py`, `credit_authored_exploration_flow_regression.py`, `credit_mature_account_regression.py` |
| `exploration` | 6 | `live_auto_step_budget_regression.py`, `takeover_cancel_regression.py`, `minigame_persistence_regression.py`, `dimensional_invasion_review_regression.py`, `mutation_gameplay_regression.py`, `gameplay_architecture_regression.py` |
| `economy` | 4 | `alliance_war_claim_regression.py`, `alliance_donation_regression.py`, `campaign_revoke_regression.py`, `personal_mail_ack_regression.py` |
| `lifecycle` | 4 | `character_meta_wallet_receipt_regression.py`, `lifecycle_start_cost_binding_regression.py`, `promotion_auto_occupancy_regression.py`, `promotion_close_recovery_regression.py` |
| `ui` | 2 | `operator_form_payload_regression.py`, `live_auto_bag_ui_regression.py` |
| `league` | 1 | `league_entry_recovery_regression.py` |

반면 이 전체 실행에 포함된 `content_patch_resume_regression.py`(RUN04), `monster_book_effect_delivery_regression.py`(MON06), `content_extensibility_acceptance_regression.py`, `dungeon_catalog_extension_regression.py`, `unique_behavior_extension_regression.py`, `gimmick_extension_contract_regression.py` 등 §18.1에 적힌 확장 집중 파일은 exit 0이었다. RUN04 파일의 11/11은 시작 버전 보존과 합성 정산 gold 7의 중복 지급 방지를 호스트 포트에서 확인한 결과이며, Maker의 실제 DataStorage·재접속 증거가 아니다. 전체 러너의 `makerNotRun`에는 Maker용 Lua 스크립트 5개가 별도로 남아 있고, 이는 221개 호스트 파일의 통과 수에 포함되지 않는다.

| `node tools/msw/audit_release.cjs`의 지적 접두사 | 건수 | 집계 의미 |
|---|---:|---|
| `CODE_TEXT_LITERAL` | 779 | 코드의 직접 문자열 사용 위치(줄 단위) |
| `PRESENTATION_COPY_ORPHAN` | 333 | 생성된 UI 문구 키 중 감사기가 데이터 참조를 찾지 못한 키 |
| `ROLE_DEPENDENCY` | 158 | 역할 간 허용되지 않은 직접 의존 관계 |
| `METHOD_LINE_BUDGET` | 147 | 메서드 길이 예산 초과 |
| `MUTUAL_DEPENDENCY` | 95 | 양방향 의존 관계 |
| `CLASS_LINE_BUDGET` | 74 | 클래스 길이 예산 초과 |
| 그 밖의 34개 접두사 | 136 | 로케일·RUID·UI·계층 규칙 및 하위 감사/회귀 실패 표식 등 |
| **합계** | **1,722** | **exit 1; 릴리스 감사 미통과** |

상위 여섯 접두사가 1,586건으로 전체의 약 92%를 차지한다. 건수가 큰 규칙은 한 파일의 여러 줄 또는 여러 키를 각각 세므로 숫자만으로 사용자 영향이나 수정 우선순위를 매길 수 없다. 나머지에는 하위 회귀 실패를 한 건으로 표시하는 접두사도 있으므로 감사 실패를 모두 문구·스타일 문제로 축소하지 않는다. 앞선 2026-09-24 기록의 감사 1,726건과 이번 1,722건은 **서로 다른 작업 상태**의 결과다. 4건 감소의 원인이나 각 지적의 신규/기존 여부를 이 차이만으로 판정하지 않는다. 기준 HEAD와 동일한 환경·동일한 러너 목록의 전후 결과가 없어 38개 실패 파일도 `신규 회귀 / 기존 실패 / 병행 변경`으로 개별 확정하지 못했다. 각 파일의 실패 단언·호출 경로·동일 조건 기준 결과를 확인해야 한다.

**다음 검증 순서:** (1) 병행 수정이 멈춘 원본의 파일 목록·SHA-256을 고정하고 새 테스트의 러너 등록 오류를 먼저 해결한다. (2) 실패 파일 한 개를 단독 재현해 실패 단언과 소스 경로를 기록하고, 이번 계획 범위의 결함이면 수정 직후 그 파일과 인접 집중 회귀를 다시 실행한다. (3) 관련 그룹을 통과시킨 뒤 core→인자 없는 전체→릴리스 감사를 동일 소스에서 실행하고, 감사 항목은 접두사·소유 파일·영향별로 분류한다. (4) 고정 기준선과 비교할 수 없는 항목은 발생 시점을 미확정으로 남긴다. 호스트 exit 1을 exit 0으로 기재하지 않으며, Maker Play·실계정 쓰기는 §18.1의 격리 조건이 갖춰지기 전에는 재개하지 않는다. **현재 원본의 최신 전체 검증과 계획서 18장 완료 판정은 여전히 미완료다.**

## 19. 에이전트용 시작 프롬프트

```text
C:\DungeonExplorers에서 아래 계획서를 읽고 실제 구현·검증을 진행해라.
Docs/plan/DungeonExplorers_Live_Content_Extensibility_Implementation_Plan_20260923.md

계획서는 기존 동작을 보존하는 콘텐츠 확장성 개선 계약이다. 단, 사용자 승인에 따라 §8의 MON06 공통 스킬 실행은 §14.3의 몬스터 전투 무변경 조건보다 우선한다.
현재 저장소와 AGENTS.md를 먼저 확인하고 P00부터 진행해라.
이미 해결된 항목은 중복 구현하지 말고 현재 근거와 회귀로 확인해라.

몬스터 1종=대표 일반 스킬 1개, 고유 계열당 5단계, 보상·MP·전승 규칙을 유지해라. 신규 몬스터 전투의 별도 패턴→공통 스킬북 전환에 따른 밸런스 차이는 §14.3 예외로 기록해라.
기존 원장/UoW/codec/영수증/진행 중 탐험 보호를 재사용하고 106·10·50 총개수 고정만 제거해라.
정본/생성물 소유권, 소유 ID 호환과 구형 이관 안정성, 소모품 실제 사용 연결을 빠뜨리지 마라.
신규 표·메서드 이름은 계획서의 제안이며 동등한 기존 책임이 있으면 재사용해라.
미지원 기능을 성공 stub으로 덮거나 테스트·검증기·저장 한도를 완화하지 마라.
신규 콘텐츠 증명은 격리 fixture로 하고 시험 데이터를 제품 카탈로그에 남기지 마라.
타작업 dirty 파일·원본 증거·Archive·과거 codec alias를 덮어쓰지 마라.

P01~P09를 단계별 집중 회귀로 검증하고 P10에서 관련 그룹과 최종 전체 결과를 회수해라.
실행 명령·exit·실제 테스트 수·stdout/stderr·입력 해시·미실행 범위를 남겨라.
호스트 검증을 Maker/배포 검증으로 포장하지 마라.
Git 커밋/푸시/서비스 게시/실계정 쓰기는 하지 마라.
최종 보고는 요구사항별 구현 파일·테스트·증거·남은 검증을 표로 작성해라.
```
