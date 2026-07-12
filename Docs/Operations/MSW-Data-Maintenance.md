# MSW 데이터 유지보수 가이드

## 데이터 경계

- `RootDesk/MyDesk/Data/M1`, `Data/M2`의 `*.csv + *.userdataset` 쌍은 정적 마스터 데이터다.
- 플레이어별 진행 상태는 `UserDataStorage(ProfileCode)`의 8개 stable key에만 저장한다.
- 화면 문구는 LocaleDataSet에서 관리하고 서버 저장 데이터에는 번역 완료 문장을 넣지 않는다.
- 20Hz tick, RPC 인증, 페이지 순회 같은 알고리즘 계약은 코드에 둔다. 밸런스·운영 중 바뀌는 값만 CSV로 옮긴다.

## 중앙 접근점

`M2MasterDataRepositoryLogic`이 운영 마스터를 한 번 읽고 타입 변환, 중복 ID 검사, 캐시를 담당한다. 도메인 Logic은 `_DataService:GetTable()`을 반복 호출하거나 같은 값을 별도 테이블로 복제하지 않는다.

| 데이터셋 | 관리 대상 |
|---|---|
| `M2RuntimeRuleData` | 탐험 제한, 성장 공통, 연맹, 시즌 운영 수치 |
| `M2GrowthPolicyData` | 성장 정책별 주/보조 능력치 |
| `M2GrowthGradeData` | 교관 등급 기준, 추가 성장 확률, 전승 기본 확률 |
| `M2PotentialGrowthData` | 잠재력 구간별 승급 상승량 |
| `M2LevelGrowthData` | 레벨별 필요 경험치와 일반 스킬 확률 |
| `M2LifecycleFacilityData` | 시설 레벨별 정찰 성능과 업그레이드 비용 |
| `M2LifecycleJobData` | 치료·정찰·승급·은퇴 시간, 비용, 환불률 |
| `M2StarterRosterData` | 최초 캐릭터 인스턴스와 기본 소대 |
| `M2AutoDirectiveData` | 자동 탐험 목표·점수·강제 경로 정책 |
| `M2SettlementRewardData` | 승패별 보존율, 골드·경험치, 아이템과 수량 공식 |
| `M2InventoryBootstrapData` | 기본 용량, 초기 장비, 캐릭터별 초기 장착 슬롯 |
| `M2CombatSkillData` | 전투 주체별 스킬 타이밍과 타깃 규칙 |
| `M2CombatEffectData` | 스킬 효과 트리의 부모·분기·순서·수치 |
| `M2CombatEncounterData` | NORMAL/BOSS 조우별 몬스터 스펙과 스킬 참조 |
| `M2CombatFormulaData` | 피해·속성·치명타·이동·사거리 공식 계수 |

## 플레이어 저장 계약

Stable key는 `PlayerCore`, `Characters`, `Squads`, `ActiveRun`, `Resources`, `Inventory`, `PendingJobs`, `RunHistory`다. 로그인은 한 번의 `BatchGetAndWait`로 수행한다. `PlayerSaveCoordinatorComponent`가 key별 dirty/generation을 소유하며 저장 중 새 변경이 생기면 이전 callback이 그 변경을 clean으로 지우지 못한다.

저장 정책은 다음처럼 명시적으로 분리한다.

- 5분 주기 저장: 변경된 key만 `BatchSetAsync`. 진행 프레임을 막지 않고 성공한 동일 generation만 clean 처리한다.
- 사용자 퇴장: 변경된 key만 `BatchSetAndWait`. 세션 종료 전 마지막 저장을 기다린다.
- 최초 생성·스키마 확장·소유자 이전: 필요한 key 집합을 `TransactSetAndWait`로 원자 기록한다.
- 정산 claim, 자동 탐험 dispatch/claim, 연맹전 개인 보상처럼 복구 경계가 중요한 전이: 8-key `TransactSetAndWait`를 유지한다. 이는 Credit 절약보다 원자성이 우선인 명시적 예외다.
- 동일 데이터는 dirty가 아니므로 저장 호출 자체를 하지 않는다.

저장소 소유자는 `PlayerComponent.ProfileCode`다. 이전 빌드가 `UserId` 컨테이너에 저장한 5/8-key 프로필은 첫 로그인에서 ProfileCode 컨테이너로 한 번 복사한 뒤 정상 로드한다. 원본은 자동 삭제하지 않는다.

## 수정 절차

1. CSV 헤더 이름은 유지하고 값 또는 행을 수정한다.
2. ID 열은 중복되지 않게 하고 참조 ID는 대상 데이터셋에 실제로 존재하게 한다.
3. CSV와 동일한 basename의 `.userdataset` wrapper를 함께 유지한다.
4. Maker에서 Stop → Refresh → Build log 확인 → Play 순서로 검증한다.
5. 런타임에서 `M2-DATA MASTER_READY`, `M2-PH10 CONTENT_OK`, `M2-PH3 LOAD_OK`를 확인한다.

새 마스터를 추가할 때는 `M2ContentValidatorLogic.ExpectedCounts`와 `M2MasterDataRepositoryLogic.EnsureLoaded()`에 등록한다. 복합 전투 효과는 JSON 문자열 한 셀에 넣지 말고 `M2CombatEffectData`의 정규화된 노드로 추가한다. 누락된 필수 값에 코드 기본값을 몰래 추가하지 말고, 검증 실패로 서버 기능을 차단해 잘못된 라이브 데이터를 조기에 발견한다.
