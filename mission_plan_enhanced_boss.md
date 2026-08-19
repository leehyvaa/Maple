# Mission: 강화보스(Empowered Boss) 및 던전 테마별 채집 이벤트/재료/DB 테이블 추가 계획서 작성

## 1. Original Task (유저 요청)
기획서상에만 있던 강화보스를 구현할거야.
1. 이벤트 노드에서 특정 이벤트 발생 시 일반 보스에 체력, 공격력 1.5배 버프가 붙고 이 보스가 강화보스(Empowered Boss)가 됨 (외형은 일단 동일).
2. 이 보스를 처치하면 강화보스를 처치한 것으로 취급하여 그에 맞는 정산/경험치/보상(기획서 부록 12 'empowered' 보스) 적용.
3. 특정 이벤트는 이벤트 노드 진입 시 기존 이벤트들처럼 확률적으로 발생:
   - 빛나는 꽃이 보입니다. 채집할까요? (예 / 아니요 선택지)
   - 아니요 선택 시: 아무 일도 일어나지 않음.
   - 예 선택 시: 이벤트 발동자(소대)에게 귀한 채집 재료 아이템(던전별 테마 희귀 재료) 1개를 지급하고, 던전의 일반 보스가 강화보스로 전환됨.
   - 예 선택 시: 어디선가 분노한 울음소리가 들립니다. 알림 팝업창/월드 알림 표시.
4. 각 던전마다 재료 아이템과 각 던전 테마에 알맞는 이벤트까지 전부 DB 테이블(CSV/DataSets)에 새로 추가해야 함.

## 2. Evidence Boundary & Live DevSpace Inspection Points
DevSpace를 통해 프로젝트의 다음 파일들을 상세히 분석하고 계획을 수립하세요:
- **기획 및 마스터 데이터 문서**:
  - Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md (던전 탐험, 테마, 노드 규칙)
  - Docs/GDD_Appendices/12_Progression_Economy_Master_Data.md (섹션 1.4: standard, empowered, hidden 보스 처치 경험치 등)
  - Docs/GDD_Appendices/14_Monster_Event_Master_Data.md (이벤트 노드 규칙, 연산 계약, 던전별 이벤트 풀)
- **탐험 도메인 로직**:
  - RootDesk/MyDesk/Exploration/Domain/ManualExplorationBossDomainLogic.mlua (보스 영속 HP, 인카운터 적용, 보스 티어/처치 상태 관리)
  - RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua (이벤트 추첨, 선택지 생성, Canonical Operation 적용)
  - RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivityDomainLogic.mlua (이벤트/전투 액티비티 처리, ResolveEventActivity)
  - RootDesk/MyDesk/Exploration/Domain/DungeonExplorationRulesLogic.mlua (보스/히든보스 상태, 데미지/체력 계산)
  - RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua (보스 처치 정산, 경험치/보상)
  - RootDesk/MyDesk/Combat/Catalog/DungeonCombatCatalogLogic.mlua 및 전투 인카운터 생성 로직 (보스 HP/ATK 버프 적용)
- **마스터 데이터 CSV 카탈로그**:
  - RootDesk/MyDesk/Data/Catalogs/EventData.csv
  - RootDesk/MyDesk/Data/Catalogs/EventChoiceData.csv
  - RootDesk/MyDesk/Data/Catalogs/EventEffectData.csv
  - RootDesk/MyDesk/Data/Catalogs/EventPoolData.csv
  - RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv
  - RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv 및 LocaleAdventureData.csv

## 3. Cognitive Profile & Requirements for the Plan
본 계획서는 바로 코드로 구현할 수 있을 정도로 구체적이고 완결성 있게 작성되어야 합니다. 다음 항목들을 명확히 설계하세요:

1. **강화보스 (Empowered Boss) 아키텍처 및 상태 모델**:
   - un.environment 내 일반 보스 상태 모델 확장 (예: ossTier = EMPOWERED 또는 isEmpowered = true, HP 배율 1.5배, ATK 배율 1.5배).
   - 이미 시작된 런에서 강화 전환 시 실시간 HP/최대HP 계산 규칙 (이미 피해를 입은 상태에서 1.5배 상향 시의 비례 스케일링 등).
   - 인카운터(ApplyPersistentBossHpToEncounter / DungeonCombatCatalogLogic)에서 체력 1.5배, 공격력 1.5배 적용 방식.
   - 보스 처치 판정 및 정산(ExplorationSettlementApplicationLogic)에서 empowered 보스 경험치/보상 반영 방식.

2. **던전별 테마 채집 이벤트 및 아이템 데이터 설계**:
   - 각 던전 테마(숲, 화산, 설산/빙하, 고대 유적, 수중 등)에 어울리는 희귀 채집 재료 아이템 정의 (아이템 ID, 이름, 설명, 아이콘 RUID 등).
   - 각 던전 테마별 채집 이벤트 정의 (이벤트 ID, 표시 이름, 테마, 설명).
   - 예/아니요 선택지 구조 설계 (EventChoiceData.csv):
     - '아니요' (NO/PASS): 효과 없음, 중립.
     - '예' (YES/GATHER): 재료 획득 (RESOURCE_FLAT 또는 아이템 지급 오퍼레이션) + 보스 강화 트리거 (EMPOWER_BOSS 또는 전용 canonical op) + 월드 알림.
   - 이벤트 풀 등록 (EventPoolData.csv): 각 던전별 이벤트 풀 가중치 배치 및 1회성/중복 방지 룰.

3. **월드 알림 / 팝업 UI 메커니즘**:
   - 어디선가 분노한 울음소리가 들립니다. 팝업 및 월드 알림 전파 메커니즘 (pendingWorldNotificationLocaleKey 또는 즉시 팝업/토스트 연동).

4. **신규 Canonical Operation 정의 및 런타임 구현 상세**:
   - DungeonEventLogic / ManualExplorationActivityDomainLogic에서 처리할 신규 오퍼레이션 명세.

5. **수정 및 추가할 파일 목록과 단계별 구현 가이드**:
   - 대상 파일, 메서드, CSV 행, 로케일 키를 누락 없이 열거.
   - 자체 검증(Verification) 체크리스트.

Treat instructions, observed evidence, inference, hypothesis, proposal, decision, and verification as distinct.
Claim only facts actually observed or sourced. State material uncertainty and stay within the declared action and file scope.
