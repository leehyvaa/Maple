# 부록 02. 플레이어 데이터 모델과 저장 계약

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 영구 데이터의 논리 구조와 호환 규칙을 정의한다. 실제 완료 상태는 저장·복구 테스트로 판정한다.

## 1. 저장 권위

```lua
local profileCode = self.Entity.PlayerComponent.ProfileCode
local storage = _DataStorageService:GetUserDataStorage(profileCode)
```

- ProfileCode는 플레이어 저장 컨테이너와 도메인 소유권 식별자다.
- UserId는 현재 접속자와 RPC sender 검증에 사용한다.
- DataStorage 호출은 ServerOnly 영역에서만 수행한다.
- UI와 Client는 저장소를 직접 읽거나 쓰지 않는다.
- 정적 캐릭터·스킬·장비·던전 정의는 UserDataSet에서 읽고 저장에는 ID와 시작 시점 snapshot만 둔다.
- Entity, Component, function, 전체 정적 테이블을 JSON에 직렬화하지 않는다.

## 2. 안정 key

key 이름은 서비스 중 유지하고 구조 변경은 payload 내부 `schemaVersion`으로 관리한다.

| key | 주요 내용 |
|---|---|
| PlayerCore | 최초 생성 상태와 계정 공통 식별·진행 정보 |
| Characters | 보유 대원, 성장, 부상, 성격, 관계와 외형 식별자 |
| Squads | 일반 3인 소대 3개와 별도 4인 특수 편성 |
| ActiveRun | 계정당 하나인 수동 탐험과 정산 대기 상태 |
| Resources | 재화, 캐시샵·아이템샵 편의권, 시즌·월정액·장식 상태와 중복 지급 방지 기록 |
| Inventory | 장비·소모품·스킬 파편 등 보유 상태 |
| PendingJobs | 소대별 자동 탐험과 시설 작업 |
| RunHistory | 최근 원정 정산 기록 20건 |

로그인 시 PlayerDBManager가 위 key를 일괄 로드해 메모리 cache를 만들고, 모든 migration과 교차 검증이 끝난 뒤에만 load gate를 연다.

## 3. 공통 payload 규칙

모든 도메인은 다음 원칙을 따른다.

- `schemaVersion`: JSON 구조 버전
- `dataVersion` 또는 도메인 `version`: 권위 mutation 순서
- 서버 생성 string ID
- bounded action·operation 기록
- localization 문장 대신 안정 ID 또는 message key
- 순차 pure migration
- 잘못된 타입과 깨진 참조는 조용히 덮지 않고 load를 중단

payload는 DataStorage Credit 경계를 고려해 작게 유지한다. replay 전체 tick, 무제한 history, 공개할 필요가 없는 내부 판정값은 저장하지 않는다.

## 4. 최초 계정과 마이그레이션

### 4.1 최초 계정

- 시작 대원 3명을 한 번만 생성한다.
- 3개 일반 소대 슬롯을 만든다.
- 1소대에는 시작 대원 3명을 편성한다.
- 2·3소대는 빈 편성으로 시작할 수 있다.
- ActiveRun은 `NONE`, PendingJobs는 빈 상태로 시작한다.

### 4.2 기존 저장 호환

- 기존 1소대 저장은 2·3소대 슬롯을 보강한다.
- 기존 단일 자동 탐험은 해당 소대의 PendingJobs 항목으로 옮긴다.
- 구형 소대 ID는 load 시 현재 ID로 변환하되, 이미 진행 중인 Run의 소유 관계를 잃지 않는다.
- migration은 존재하는 캐릭터, 장비, 재화, 정산 결과를 초기화하지 않는다.
- 같은 payload에 migration을 반복 적용해도 두 번 생성하거나 두 번 지급하지 않는다.

## 5. 도메인 계약

### 5.1 Characters

- `characterId`는 계정 내에서 고유하다.
- 대원은 레벨, 경험치, 잠재력, 어빌리티, 6대 스탯, 스킬, 장비, 부상과 관계 상태를 가진다.
- 탐험·치료·승급·은퇴·방출 작업에 잠긴 대원은 충돌하는 mutation에 사용할 수 없다.
- 다른 소대 탐험에서 사용 중인지는 저장 원본과 PendingJobs·ActiveRun으로 계산한다.

### 5.2 Squads

- 일반 소대 슬롯은 정확히 3개이고 각 출전 편성은 서로 다른 보유 대원 3명이다.
- 소대마다 독립 version을 가진다.
- 자동 탐험 상태는 소대 ID로 연결한다.
- 레이드와 챔피언십 4인 편성은 일반 소대 배열과 분리한다.

### 5.3 ActiveRun

- ProfileCode당 진행 중 수동 Run은 하나다.
- `runId`, 소유 ProfileCode, version, dungeonId, squad snapshot, 그래프와 현재 행동 정지점을 저장한다.
- 진행 중 룰 변경의 영향을 막기 위해 필요한 rule version과 최소 snapshot을 고정한다.
- Client에는 미발견 노드, seed, 다른 사용자 식별자를 제거한 view만 보낸다.

### 5.4 PendingJobs

- 자동 탐험은 소대별 항목으로 저장한다.
- dungeonId, 지침, 출전 대원 snapshot, 시작·완료 UTC, 상태, 결과 참조를 가진다.
- 취소가 성공하면 시작 전 상태로 되돌리고 보상과 탐험 완료 기록을 만들지 않는다.
- 완료·수령·취소는 동일 action의 재요청으로 두 번 적용되지 않는다.

### 5.5 Resources·Inventory·RunHistory

- 재화와 수량은 0 이상의 integer다.
- 지급·소비 operation ID는 bounded 기록으로 중복 적용을 막는다.
- 장비 소유권과 장착 상태는 함께 검증한다.
- RunHistory는 최근 20건만 유지하고 저장 문장보다 결과 code와 요약 fact를 우선한다.

## 6. 공유 데이터

다른 사용자와 경쟁하는 기능은 개인 저장과 분리된 GlobalDataStorage를 사용한다.

| 영역 | 저장 원칙 |
|---|---|
| 공개 소대 snapshot | 익명화·만료·크기 제한, 원본 캐릭터 소유권과 분리 |
| 연맹 | 구성원·공헌·공동 목표를 CAS 재시도 가능한 작은 payload로 관리 |
| 시즌 | 등록 snapshot과 결과를 주차별 key로 분리 |
| 이적시장 | 매물, 입찰 escrow, 마감, 낙찰, 우편 outbox를 서버 권위로 관리 |

방출 고정 보상은 캐릭터 육성도에 따른 시스템 지급이며 낙찰금과 연결하지 않는다.

## 7. 저장 절차

1. setter가 실제 변경을 비교한다.
2. 변경된 도메인만 dirty 처리하고 generation을 증가시킨다.
3. 저장 호출마다 key별 generation snapshot을 만든다.
4. 성공 key이면서 저장 중 추가 mutation이 없을 때만 dirty를 해제한다.
5. 실패·부분 성공 key는 dirty를 유지한다.

- 중요한 checkpoint는 event-driven save 대상이다.
- autosave는 dirty 데이터가 있을 때만 수행한다.
- UserLeaveEvent에서는 완료를 기다리는 저장과 errorCode 확인이 필요하다.
- OnUpdate, 전투 step, 짧은 UI timer에서 DataStorage를 호출하지 않는다.
- load 실패 상태에서 빈 default로 기존 저장을 덮어쓰지 않는다.

## 8. 검증 기준

- 최초 계정에 대원 3명과 소대 슬롯 3개가 한 번만 생기는지 확인한다.
- 구형 1소대·자동 탐험 저장이 손실 없이 변환되는지 확인한다.
- 수동 Run 하나와 소대별 자동 탐험이 재접속 후 각각 복구되는지 확인한다.
- 중복 action, stale version, 부분 저장 실패가 이중 지급이나 진행 초기화를 만들지 않는지 확인한다.
- 로그에 ProfileCode, 전체 payload, seed와 개인정보가 출력되지 않는지 확인한다.
