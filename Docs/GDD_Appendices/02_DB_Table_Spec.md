# 부록 02. MSW 플레이어 저장 명세

> **기술 구현 최우선 계약:** [부록 18. Technical Design Document](18_Technical_Design_Document.md)
>
> 이 문서는 부록 18의 플레이어 영구 저장 규칙을 M1 구현 단위로 구체화한다. 다른 기획 문서, 기존 DB 표, master 또는 schemas 파일과 충돌하면 **부록 18을 우선**한다.

## 1. 범위와 최종 결정

M1은 별도 DBMS, 관계형 테이블, ORM, SQL, Blob 저장소를 사용하지 않는다. 플레이어 영구 데이터는 MSW 서버에서 다음 컨테이너를 통해 저장한다.

~~~lua
local profileCode = self.Entity.PlayerComponent.ProfileCode
local storage = _DataStorageService:GetUserDataStorage(profileCode)
~~~

- **ProfileCode**가 플레이어 저장 컨테이너의 식별자다.
- UserId는 현재 접속자 검증에만 사용하고 저장 컨테이너 key로 다시 넣지 않는다.
- DataStorage 호출은 모두 **@ExecSpace("ServerOnly")** 영역에서 수행한다.
- UI와 Client는 저장소를 직접 읽거나 쓰지 않는다.
- 정적 밸런스·캐릭터 템플릿·던전 그래프는 UserDataSet과 CSV에서 읽고, 플레이어 저장에는 해당 ID와 시작 시점 snapshot만 기록한다.
- JSON 인코딩과 디코딩은 **_HttpService:JSONEncode / JSONDecode**를 사용한다.
- Component 자체를 직렬화하지 않고 저장 전용 @Struct 또는 순수 table로 변환한다.

## 2. Stable key 원칙

DataStorage key 이름에는 schema 버전을 넣지 않는다. key는 서비스 기간 동안 안정적으로 유지하고, 버전은 payload 내부의 **schemaVersion**으로 관리한다.

| M1 stable key | 소유 Component | 내용 | Credit 목표 |
|---|---|---|---|
| **PlayerCore** | PlayerCoreDataComponent | 최초 생성, 튜토리얼, 계정 제한, 공통 버전 | JSON 4,000 bytes 이하 |
| **Characters** | CharacterDataComponent | 시작 캐릭터 3명과 최소 성장 상태 | JSON 4,000 bytes 이하 |
| **Squads** | SquadDataComponent | 3인 소대와 지침 | JSON 4,000 bytes 이하 |
| **ActiveRun** | ActiveRunDataComponent | 진행 중 Run, 결과 대기, replay 요약 | JSON 4,000 bytes 이하 |
| **Resources** | PlayerResourceComponent | M1 gold와 멱등 처리 기록 | JSON 4,000 bytes 이하 |

M1 login은 위 다섯 key를 정확히 한 번의 **BatchGetAndWait**로 요청한다. key가 한 번도 저장되지 않았다면 BatchGet 결과에서 해당 항목이 누락될 수 있으므로 nil을 정상적인 신규 데이터로 처리한다.

4,000 bytes는 엔진 hard limit이 아니라 DataStorage Credit 1단위를 목표로 한 설계 상한이다. payload가 이를 넘기 시작하면 먼저 불필요한 history와 replay cue를 잘라내고, 그래도 부족한 경우 부록 18을 갱신한 뒤 별도 stable key로 분리한다.

## 3. 공통 payload 규칙

모든 M1 payload는 다음 공통 필드를 가진다.

| 필드 | 타입 | 규칙 |
|---|---|---|
| **schemaVersion** | integer | JSON 구조 버전. M1은 1 |
| **dataVersion** | integer | 해당 domain의 권위 mutation마다 증가 |
| **updatedAtUtcMs** | integer | DateTime.UtcNow.Elapsed 기반 UTC epoch milliseconds |

추가 규칙:

- ID는 서버가 생성한 string을 사용한다.
- localization 문장 대신 message key와 template ID를 저장한다.
- 저장 JSON에 Entity, Component, function, 사용자 입력 원문을 넣지 않는다.
- 배열 순서는 의미가 있으면 명시적으로 유지하고, dictionary 순서를 checksum 근거로 사용하지 않는다.
- payload migration은 **v1 → v2 → v3**처럼 순차 pure function으로 수행한다.
- migration 또는 검증에 실패하면 LoadComplete를 false로 유지하고 저장을 금지한다.
- missing field는 현재 schema의 default로 보완하되, 잘못된 타입과 깨진 참조 ID는 조용히 덮지 않는다.

## 4. M1 payload 계약

아래 JSON은 필드 계약 예시다. 실제 starter template ID와 수치는 UserDataSet의 M1 행을 사용한다.

### 4.1 PlayerCore

~~~json
{
  "schemaVersion": 1,
  "dataVersion": 1,
  "updatedAtUtcMs": 0,
  "initialized": true,
  "tutorialState": "STARTED",
  "expeditionLevel": 1,
  "m1Limits": {
    "starterCharacters": 3,
    "squadCount": 1,
    "activeRunLimit": 1
  }
}
~~~

- M1에서 expeditionLevel은 1로 고정한다.
- initialized가 true인데 다른 필수 key가 없으면 partial initialization으로 판단하고 기본값을 다시 검증한 뒤 누락 key만 dirty 처리한다.
- 최초 계정 생성은 다섯 payload를 메모리에서 모두 만든 후 한 번의 BatchSetAndWait로 시도한다. PartialFailure이면 성공하지 못한 key만 dirty 상태로 남긴다.

### 4.2 Characters

~~~json
{
  "schemaVersion": 1,
  "dataVersion": 1,
  "updatedAtUtcMs": 0,
  "characters": [
    {
      "characterId": "character-guid-1",
      "templateId": "starter_guardian",
      "nameKey": "character.starter_guardian",
      "level": 1,
      "exp": 0,
      "potential": 75,
      "ability": 42,
      "stats": {
        "str": 1,
        "agi": 1,
        "int": 1,
        "vit": 1,
        "sense": 1,
        "luck": 1
      },
      "injuryState": "NONE",
      "status": "AVAILABLE"
    }
  ],
  "pendingLevelUps": []
}
~~~

- 신규 사용자는 UserDataSet의 starter 정의로 서로 다른 characterId를 가진 캐릭터 3명을 생성한다.
- M1은 캐릭터 기본 성장 정보만 저장한다. 장비, 스킬, 치료, 교관은 후속 key 계약을 추가하기 전까지 payload를 임의 확장하지 않는다.
- characterId 중복, 필수 stat 누락, 음수 level 또는 exp는 load validation 실패다.

### 4.3 Squads

~~~json
{
  "schemaVersion": 1,
  "dataVersion": 1,
  "updatedAtUtcMs": 0,
  "activeSquadId": "squad-guid-1",
  "squads": [
    {
      "squadId": "squad-guid-1",
      "nameKey": "squad.default_name",
      "directiveKey": "BALANCED",
      "memberCharacterIds": [
        "character-guid-1",
        "character-guid-2",
        "character-guid-3"
      ]
    }
  ]
}
~~~

- M1 소대는 정확히 3명의 서로 다른 보유 캐릭터로 구성한다.
- 부상 또는 이미 다른 active Run에 잠긴 캐릭터는 편성 mutation 단계에서 거절한다.
- memberCharacterIds 순서가 전열·중열·후열 순서다.
- activeSquadId와 모든 characterId는 load 후 Characters payload와 교차 검증한다.

### 4.4 ActiveRun

~~~json
{
  "schemaVersion": 1,
  "dataVersion": 1,
  "updatedAtUtcMs": 0,
  "runId": "run-guid-1",
  "ownerProfileCode": "server-only-profile-code",
  "version": 1,
  "state": "ACTIVE_WAITING_INPUT",
  "mode": "M1_MANUAL",
  "dungeonId": "dungeon_forest_01",
  "currentNodeId": "N01",
  "supply": 100,
  "simRuleVersion": "sim-1",
  "balanceVersion": "balance-1",
  "tick": 0,
  "rng": {
    "version": 1,
    "state": 1234567,
    "drawIndex": 0
  },
  "squadSnapshot": {
    "squadId": "squad-guid-1",
    "memberCharacterIds": [
      "character-guid-1",
      "character-guid-2",
      "character-guid-3"
    ]
  },
  "encounterPolicy": {
    "kind": "MONSTER_NODE_NPC_SQUAD",
    "countPerMonsterNode": 1,
    "realUserCount": 0
  },
  "recentActionIds": [],
  "replaySummary": [],
  "pendingResult": null
}
~~~

- Run 소유권은 서버에서 **ProfileCode + runId** 조합으로 검증한다.
- M1의 현재 Monster 노드는 서버가 만든 NPC 소대 1개와만 조우한다. 실사용자 상대는 0명이며 다른 사용자의 저장 데이터를 읽지 않는다.
- 전투 판정은 ServerOnly headless 20Hz simulation이며 native 물리 전투 결과를 저장하지 않는다.
- replaySummary에는 Client 시각 재생에 필요한 compact cue만 bounded 형태로 둔다. 전체 tick 위치와 full event log를 무제한 저장하지 않는다.
- recentActionIds는 최근 32개 clientActionId와 결과 code를 보관하는 bounded ring이다.
- Run이 없으면 ActiveRun key 자체를 삭제하지 않고 state가 NO_RUN인 최소 payload를 저장한다.

### 4.5 Resources

~~~json
{
  "schemaVersion": 1,
  "dataVersion": 1,
  "updatedAtUtcMs": 0,
  "balances": {
    "gold": 0
  },
  "appliedOperationIds": []
}
~~~

- balances의 모든 값은 0 이상의 integer다.
- appliedOperationIds는 최근 64개 operationId와 결과 code를 보관하는 bounded ring이다.
- 같은 operationId가 이미 적용됐다면 재화·경험치·보상을 다시 지급하지 않고 기존 결과를 반환한다.

## 5. PlayerDBManager load 계약

PlayerDBManagerComponent가 모든 영구 Component를 조정한다. 각 domain Component가 DataStorage를 직접 호출해서는 안 된다.

~~~text
Player Entity OnBeginPlay (ServerOnly)
  → PlayerComponent.ProfileCode 확인
  → 5개 stable key 수집
  → GetUserDataStorage(ProfileCode)
  → BatchGetAndWait 1회
  → DataStorageItemPages의 모든 page drain
  → key별 default Init 또는 JSONDecode
  → schemaVersion 순차 migration
  → domain validation
  → Characters ↔ Squads ↔ ActiveRun 교차 검증
  → 모든 단계 성공 후에만 LoadComplete = true
  → 신규 또는 migration 변경 key를 dirty 처리
~~~

- LoadComplete 이전의 Player Bridge mutation은 **LOAD_NOT_READY**로 거절한다.
- BatchGet error, page load error, JSON decode error, migration error가 하나라도 있으면 전체 load를 실패 처리한다.
- load 실패 상태에서는 periodic save와 logout save 모두 실행하지 않는다. 빈 default로 기존 저장을 덮어쓰는 것이 가장 위험한 실패다.
- RequestLoad RPC는 이 메모리 cache를 반환할 뿐 DataStorage를 다시 읽지 않는다.

## 6. Dirty·generation save 계약

각 stable key를 소유한 Component는 다음 상태를 가진다.

- **IsDirty**: 실제 값이 변경됐을 때만 true
- **SaveGeneration**: mutation마다 1 증가
- saveData[key]: 해당 시점에 직렬화한 JSON
- savedGenerations[key]: 해당 save 호출이 캡처한 SaveGeneration

저장 순서:

1. setter가 기존 값과 새 값을 비교한다.
2. 값이 달라졌을 때만 IsDirty를 true로 하고 SaveGeneration을 증가시킨다.
3. PlayerDBManager가 dirty key만 한 번의 BatchSet 호출 payload로 모은다.
4. 호출마다 새로운 savedGenerations local table을 만든다.
5. 응답의 successKeys에 key가 있고 savedGenerations[key]가 현재 SaveGeneration과 같을 때만 IsDirty를 false로 지운다.
6. 실패한 key 또는 save 진행 중 다시 변경된 key는 dirty 상태를 유지한다.

절대 금지:

- Serialize 직후 dirty를 먼저 지우기
- successKeys 확인 없이 모든 dirty 지우기
- Component property 하나에 마지막 serialized generation을 공유하기
- domain Component에서 SetAsync를 개별 호출하기
- 변경되지 않은 payload를 매 flush마다 다시 저장하기

## 7. 저장 시점과 호출 종류

| 시점 | 호출 | 규칙 |
|---|---|---|
| 최초 login | BatchGetAndWait | 5개 key 한 번, 모든 page 확인 |
| 신규 계정 최초 기록 | BatchSetAndWait | 기본 5개 key, successKeys 확인 |
| 중요한 checkpoint | BatchSetAsync | Run 시작·입력 정지점·결과 생성처럼 복구 가치가 큰 event |
| 안전망 autosave | BatchSetAsync | 약 300초 debounce, dirty key가 있을 때만 |
| UserLeaveEvent | BatchSetAndWait | 마지막 저장, 완료를 기다리고 errorCode 확인 |

- OnUpdate, frame, combat tick, 1초 미만 timer에서 DataStorage를 호출하지 않는다.
- 저장은 event-driven이 기본이고 300초 autosave는 유실 범위를 줄이는 안전망이다.
- empty saveData이면 DataStorage 호출 자체를 생략한다.
- Logout 때 진행 중인 Async 저장과 겹칠 수 있으므로 각 호출이 독립 savedGenerations snapshot을 가진다.
- UserLeaveEvent에서 UserId가 해당 Player Entity의 PlayerComponent.UserId와 같은지 확인한 뒤 timer를 정리하고 BatchSetAndWait를 호출한다.

## 8. 오류 처리

| errorCode | 처리 |
|---:|---|
| 0 | 성공 key만 generation 비교 후 dirty 해제 |
| 1000002 NotFound | 단일 Get의 신규 key. BatchGet에서는 누락 항목으로 처리 |
| 1000004 TimedOut | bounded backoff 또는 다음 event flush에 재시도 |
| 1000005 ResourceExhausted | 비용 설계 버그. 호출 빈도와 payload 크기부터 수정 |
| 1000006 PartialFailure | failedKeys = inputKeys − successKeys, 실패 key만 dirty 유지 |
| 기타 | log_error 후 load gate 유지 또는 저장 재시도 |

로그에는 feature, operation, errorCode, key 수, payload byte 구간만 남긴다. ProfileCode, 전체 저장 JSON, seed, token은 출력하지 않는다.

## 9. Version·CAS·정산

- **schemaVersion**은 JSON 구조 migration용이다.
- **dataVersion**은 PlayerCore, Characters, Squads, Resources domain mutation 순서다.
- **ActiveRun.version**은 RequestChooseNode와 RequestClaimResult의 expectedVersion 비교용이다.
- stale expectedVersion이면 상태를 변경하지 않고 최신 version과 snapshot 요약을 반환한다.
- cross-instance 충돌 가능성이 있는 ActiveRun 전이는 필요할 때 **UpdateAndWait(expectedRawString, newRawString)**를 사용한다.
- UpdateAndWait payload는 50,000 bytes 미만이어야 하지만 M1은 4,000 bytes 목표를 유지한다.
- 보상 claim은 operationId, appliedOperationIds, pending claim step으로 재개 가능하게 만든다.
- 서로 다른 사용자 저장소 사이의 ACID transaction을 주장하지 않는다.
- Transact 계열은 같은 UserDataStorage의 20개 이하 key에 정말 원자성이 필요할 때만 사용하며 Batch보다 Credit이 2배라는 점을 고려한다.

## 10. 정적 데이터와 후속 논리 사전

기존 관계형 테이블 목록은 런타임 schema가 아니라 후속 domain을 분리하기 위한 **논리 데이터 사전**으로만 취급한다.

| 후속 domain | MSW 구현 방향 | M1 상태 |
|---|---|---|
| 장비·인벤토리 | Inventory key 또는 공식 Inventory package 확장 | 제외 |
| 스카우트·치료·승급 | PendingJobs stable key + UTC deadline | 제외 |
| 스킬·교관 | Characters 분리 key 재설계 | 제외 |
| 정산 history | bounded RunHistory / Settlement key | 제외 |
| 연맹·랭킹 | GlobalDataStorage / SortableDataStorage 별도 계약 | 제외 |
| 마스터·밸런스 | UserDataSet + CSV | 최소 행만 포함 |
| 번역 | LocaleDataSet + ClientOnly LocalizationService | 최소 오류·UI key 포함 |

후속 기능을 추가할 때 기존 5개 payload에 무제한 중첩하지 않는다. 접근 빈도, 원자성, 4KB Credit 경계를 검토한 후 부록 18과 이 문서를 먼저 갱신한다.

## 11. M1 검증 기준

다음 증거가 모두 있어야 저장 구현을 PASS로 판정한다.

- 신규 사용자: 5개 default 생성, 시작 캐릭터 3명, 3인 소대 positive log
- 재접속: 같은 characterId, squadId, resource, ActiveRun version 복원
- load 실패: LoadComplete=false이며 save 호출 0회
- unchanged session: autosave DataStorage 호출 0회
- partial save: successKeys만 dirty 해제
- save 중 mutation: generation 불일치 key가 dirty 유지
- duplicate operationId: 보상 1회만 적용
- stale Run version: 상태·재화 변경 없음
- UserLeaveEvent: BatchSetAndWait errorCode와 success key 수 확인
- Maker와 Private Release에서 ProfileCode 기반 저장 분리 확인
