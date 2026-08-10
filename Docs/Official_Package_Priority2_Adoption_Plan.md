# MSW 공식 패키지 2순위 상세 도입 계획서

> 문서 상태: 구현 전 승인 기준안  
> 작성일: 2026-08-10  
> 대상 프로젝트: `C:/DungeonExplorers`  
> 공식 패키지 원본: `C:/레퍼런스자료/패키지`  
> 선행 기준: `Docs/Official_Package_Priority1_Adoption_AsBuilt.md`  
> 범위: 2순위 7개 패키지의 구조적 도입, 공식 샘플 UI의 적극적 재구성, 검증 및 레거시 정리 계획

---

## 0. 결론

2순위의 7개 패키지는 모두 도입 가치가 있다. 다만 패키지를 통째로 가져오는 방식은 현재 프로젝트 구조를 악화시킨다. 가장 좋은 형태는 공식 패키지의 도메인 규칙, 상태 전이, 데이터 직렬화 방식, 입력 패턴, 샘플 UI 구조와 RUID를 보존하면서 다음 다섯 개 경계 컨텍스트로 재구성하는 것이다.

1. **LiveOps**: Game Event + Global Config + GM Message
2. **Objectives**: Quest + Achievement
3. **General Mail**: 일반 우편과 첨부 보상
4. **Dialog**: 데이터 기반 대화와 선택지
5. **Operator Command**: 권한이 통제된 운영자 명령 콘솔

핵심 판단은 다음과 같다.

- 공식 패키지의 `PlayerDBManager`, 개별 `AdminLogic`, `Util`, `DateTime`, 직접 DataStorage 접근은 가져오지 않는다.
- 플레이어 데이터는 현재의 `PlayerDBManagerComponent` + `PersistenceDomainRegistryLogic` + `PersistenceUnitOfWorkLogic` 체계에 편입한다.
- 글로벌 데이터는 `SharedStoragePolicyData`를 거치는 전용 Storage Adapter 뒤에 둔다.
- 모든 서버 요청은 현재의 `GameRequestBridge*Logic` 패턴을 따른다.
- 모든 새 화면은 `UIScreenStateLogic:Navigate()` → `UIScreenCoordinatorLogic:Route()` 경로로만 연다.
- 공식 샘플 `.model` UI는 런타임 화면으로 복사하지 않는다. **ModelBuilder로 구조와 RUID를 추출한 뒤 UIBuilder로 정식 `.ui`를 다시 만든다.**
- 공식 샘플이 쓰는 레거시 `TextComponent`는 모두 `TextGUIRendererComponent`로 번역한다.
- 동적 목록은 1순위에서 도입한 `RecycleScrollView`를 우선 사용하고, 크기가 작고 상한이 명확한 보상 슬롯만 `GridView`를 유지한다.
- 기존 시장 우편함은 삭제하지 않는다. 일반 우편과 도메인은 분리하되, 표현 계층에서는 공식 Mail 샘플을 기반으로 하나의 탭형 우편함으로 통합한다.
- 1순위에서 보존하기로 한 미사용 UIComponent는 계속 남긴다.

구조상 권장 구현 순서는 다음과 같다.

```text
공통 기반
  └─ LiveOps
       └─ Gameplay Fact + Quest/Achievement
            ├─ General Mail
            ├─ Dialog
            └─ Operator Command
                 └─ 통합 검증 및 레거시 정리
```

LiveOps를 먼저 두는 이유는 이벤트 퀘스트, 기간 보상, 기능 중단 플래그가 뒤 시스템들의 공통 입력이 되기 때문이다. Command Console은 다른 시스템을 진단하는 도구이므로 마지막에 붙이는 편이 안전하다.

---

## 1. 도입 대상과 원본 고정

### 1.1 2순위 패키지 목록

| 경계 | 공식 패키지 | 원본 SHA-256 | 역할 |
|---|---|---|---|
| LiveOps | `game-event-package` | `201D8EA0987806887C653FF971B01B92B30AC67388D1D5AEFE27B2FAFDF3379D` | 이벤트 정의, 스케줄, Preview/Active/Grace/Close 상태 전이 |
| LiveOps | `global-config-package` | `8E7C6883AA195B5F404CC4339D45041694FA657C9702657972AE6F029143A722` | 런타임 글로벌 플래그와 클라이언트 동기화 |
| LiveOps | `gm-message-package` | `B3935DAA4637CD6F53896439F6FB8A01D3AB9831958DEC624881BC25D381E15C` | 예약 공지, 반복 표시, 상단 배너 |
| Objectives | `quest-achievement-package` | `D3B12D6AC279F3D92F03781122B1987652783400A2925B9D37F49F3542CD04FD` | 조건 기반 진행, 선행 조건, 반복 주기, 보상 |
| General Mail | `mail-package` | `D88FB509B4C4AA9BAF0501BD406439C801F077373EB1B90EC000B7297C663D7D` | 전체/개인 우편, 첨부, 만료, 회수, 수령 |
| Dialog | `dialog-package` | `056FD6E255412ABF8256144BCB0FAE6187E777BAF598D579E83BA94581ED8B80` | 타이프라이터, 화자, 초상화, 선택지, 스킵 |
| Operator Command | `command-package` | `9FDC3901C8C2AF054F708B32C04CA9F7C93B519268376CA4E24BEAC1BAB071C4` | 파싱, 히스토리, 자동완성, 클라이언트/서버 명령 분리 |

### 1.2 원본 보존 정책

구현 시작 시 `tools/msw/package_adoption_manifest.json`의 `packages` 아래에 2순위 섹션을 추가한다. 각 패키지에는 다음을 기록한다.

- 원본 상대 경로와 SHA-256
- 직접 이식한 파일
- 프로젝트 형식으로 포팅한 파일
- 제외한 파일과 제외 사유
- 공식 샘플 UI 모델 이름
- 샘플 모델 구조 지문과 RUID 추출 결과
- 프로젝트 로컬 패치 목록
- 검증한 공식 README 버전 또는 해시

원본 패키지는 참조 전용이다. 공식 패키지 폴더를 수정하거나 프로젝트 코드가 해당 절대 경로를 런타임에 참조하게 만들지 않는다.

---

## 2. 현재 프로젝트에서 반드시 보존할 구조

### 2.1 이미 확립된 기반

현재 프로젝트에는 2순위 패키지가 그대로 제공하지 못하는 다음 기반이 이미 있다.

| 현재 구조 | 보존 이유 | 2순위 패키지 적용 방식 |
|---|---|---|
| `PlayerDBManagerComponent` | 플레이어 전체 로드·부트스트랩·저장·Dirty 관리의 단일 소유자 | 패키지별 DBManager를 폐기하고 새 persistence domain만 등록 |
| `PersistenceDomainRegistryLogic` | 데이터셋 기반 도메인 등록, Encode/Decode/Hydrate/Collect의 단일 경계 | Quest, Achievement, GeneralMail, 선택 시 LiveOpsPlayer를 descriptor로 추가 |
| `PersistenceUnitOfWorkLogic` | 여러 도메인 변경을 원자적으로 커밋/롤백 | 퀘스트 보상, 우편 첨부 수령, 이벤트 보상에 반드시 사용 |
| `SharedEndgameStorageLogic` 및 Storage Policy | 글로벌 저장소 접근의 통제 지점 | LiveOps/Mail 전용 adapter를 같은 정책 계층에 추가 |
| `GameRequestBridgeComponent` + 분할 Bridge Logic | 인증, 요청 ID, 응답 envelope, 중복 방지의 기존 통신 규약 | 2순위 전용 bridge logic을 추가하고 패키지 RPC를 직접 노출하지 않음 |
| `UIPresentationEventBusLogic` | 서버 결과와 UI 표현을 분리 | 새 화면도 기존 envelope와 topic/action 규약 사용 |
| `UIScreenStateLogic` + `UIScreenCoordinatorLogic` | 화면 소유권과 세션 초기화의 단일 진입점 | 새 화면의 직접 `Open()` 진입 금지, Navigate action 등록 |
| `RecycleScrollView`, Toast, UIComponent, SimpleFantasy | 1순위에서 검증된 UI·자료구조 기반 | 공식 2순위 샘플 UI를 이 기반 위에서 다시 제작 |
| `canonical_ui_registry.json` | 프로덕션 UI와 참조 UI의 정본 | 새 UI와 builder를 등록하고 부트스트랩·멱등성을 감사 |

### 2.2 현재 확인된 구조적 공백

다음은 2순위 도입 전에 공통으로 해결해야 한다.

- 통합 운영자 권한 서비스가 없다.
- Quest/Achievement가 소비할 도메인 중립 `GameplayFact` 계약이 없다.
- LiveOps용 글로벌 저장소 포트와 revision/CAS 계약이 없다.
- 현재 `MailboxUI`는 시장 정산 알림 전용이며 첨부 보상, 발신자, 만료, 탭을 표현하지 못한다.
- `UIScreenStateLogic`에는 BASE와 MODAL만 있고, Dialog/Command처럼 기존 화면 위에 올라오는 차단형 overlay 소유권이 없다.
- 패키지 샘플들이 각자 `AdminLogic`, DB manager, 날짜 유틸을 포함하므로 그대로 합치면 권한과 시간의 출처가 여러 개가 된다.

---

## 3. 목표 아키텍처

### 3.1 전체 의존 방향

```mermaid
flowchart LR
    PKG[공식 패키지 코어·샘플] --> ACL[Package Anti-Corruption Layer]
    ACL --> DOM[Domain]
    DOM --> APP[Application]
    APP --> UOW[Persistence UoW]
    APP --> GSP[Global Storage Ports]
    BR[GameRequestBridge] --> APP
    APP --> BUS[Presentation Event Bus]
    BUS --> PRES[Presentation Logic]
    PRES --> UI[UIBuilder로 만든 .ui]
    EXIST[기존 게임 Application] --> OUTBOX[Gameplay Fact Outbox]
    OUTBOX --> OBJ[Quest/Achievement]
    OBJ --> UOW
```

의존 방향은 항상 바깥에서 안쪽으로 향한다.

- UI는 Application을 직접 변경하지 않는다. Bridge 또는 Presentation intent를 사용한다.
- Domain은 구체 UI 엔티티, DataStorage, `senderUserId`를 알지 않는다.
- Application은 패키지의 샘플 `PlayerDBManager`를 호출하지 않는다.
- Storage Adapter는 도메인 의미를 결정하지 않고 revision, CAS, retry, serialize만 담당한다.
- Quest/Achievement는 다른 도메인을 조회해 진행도를 역산하지 않는다. 커밋된 Gameplay Fact만 소비한다.

### 3.2 경계 컨텍스트별 소유권

| 경계 | 서버 정본 | 플레이어 정본 | UI 정본 |
|---|---|---|---|
| LiveOps | 이벤트 스케줄, 플래그, 공지 revision | 이벤트 개인 진행이 필요할 때만 `LiveOpsPlayer` | Event Board, GM Banner, Operations Admin |
| Objectives | 정의 카탈로그, 주기 정책 | Quest/Achievement progress 및 claim ledger | Quest/Achievement 통합 화면 |
| General Mail | 글로벌/개인 전달 원본, revoke 상태 | read/claim/expiry projection | 기존 Mailbox의 탭형 재설계 |
| Dialog | 대화 카탈로그 | 일시적 session만, 저장은 필요한 선택 결과만 해당 도메인에 위임 | 차단형 overlay dialog |
| Operator Command | 명령 registry, 권한, audit | 없음 | 운영자 전용 overlay console |

### 3.3 전역 불변조건

1. **직접 DataStorage 호출 금지**: 허용된 Storage Adapter 파일만 접근한다.
2. **플레이어 저장 주체 단일화**: 패키지별 Save/Load는 제거한다.
3. **모든 변경 요청은 idempotency key를 가진다.**
4. **보상 지급은 기존 Resource/Inventory Application과 같은 UoW에서 끝난다.**
5. **운영자 권한은 서버에서 매 요청마다 검사한다.** 클라이언트에서 버튼을 숨기는 것은 보안이 아니다.
6. **시간은 UTC 정본 하나만 사용한다.** 화면 표시만 로컬 포맷으로 변환한다.
7. **화면 진입은 Navigate action으로만 수행한다.**
8. **공식 샘플 UI는 구조·RUID 원본이지 런타임 정본이 아니다.**
9. **동적 정의를 추가해도 기존 플레이어 payload 해석이 깨지지 않아야 한다.**
10. **릴리스 빌드에서 디버그 버튼, F-key 관리자 진입, 무권한 명령 노출은 0건이어야 한다.**

---

## 4. 공통 패키지 이식 정책

### 4.1 무엇을 살리고 무엇을 바꿀 것인가

| 패키지 요소 | 판정 | 처리 |
|---|---|---|
| 상태 전이, 조건 판정, 반복 주기, 파서 | 적극 채택 | 프로젝트 namespace와 테스트 seam을 추가해 포팅 |
| 데이터 구조와 직렬화 의미 | 채택 | schema version, stable string code, migration을 추가 |
| 샘플 UI 계층과 RUID | 적극 채택 | ModelBuilder 추출 후 UIBuilder로 재구성 |
| 샘플의 `GridView` | 조건부 채택 | 소형·상한 고정 슬롯만 유지; 긴 목록은 RecycleScrollView |
| 샘플 `TextComponent` | 제외 | `TextGUIRendererComponent`로 변환 |
| 패키지별 `PlayerDBManager` | 제외 | 기존 `PlayerDBManagerComponent`에 domain descriptor 추가 |
| 패키지별 `AdminLogic` | 제외 | 공통 `OperatorAuthorizationLogic`으로 통합 |
| 패키지별 `Util`, `DateTime`, `CycleEnum` 중복 | 제외 | 프로젝트 공통 시간·유틸·주기 정책에 매핑 |
| 패키지의 직접 DataStorage 코드 | 제외 또는 adapter로 이동 | Storage Port 뒤에 재작성 |
| F3/F4/F9/F11 등 샘플 진입키 | 프로덕션 제외 | 운영자 권한이 확인된 Navigate action으로 대체 |
| 디버그 패널/샘플 데이터 | 제외 | fixture와 테스트 화면으로만 분리 |
| 패키지의 사용자별 오프라인 수정 도구 | 그대로 채택 금지 | 권한, CAS, 감사 로그가 있는 운영자 application으로 재설계 |

### 4.2 중복 의존성 차단 목록

도입 감사에서 아래 이름 또는 동등 역할이 패키지 하위에 새로 생기면 실패로 처리한다.

- `PlayerDBManager*`
- `AdminLogic`의 패키지별 복제
- `Util.mlua` 또는 프로젝트 `_UtilLogic`과 중복되는 GUID/문자열 함수
- 독립 `DateTimeLogic`, 독립 서버 시간 캐시
- 독립 `CycleEnum` 또는 서로 다른 daily/weekly 경계 계산기
- UI에서 직접 `_DataStorageService`를 호출하는 코드
- 클라이언트가 관리자 여부를 최종 판정하는 코드

### 4.3 MSW 파일 규칙

- 새 `.mlua`: `RootDesk/MyDesk/...`
- 새 `.model`: 필요한 엔티티 모델만 `RootDesk/MyDesk/Models/...`에 ModelBuilder로 생성
- 새 `.ui`: `ui/...`에 UIBuilder로 생성
- `.map`: 이번 범위에서는 원칙적으로 수정하지 않는다. NPC 연결이 필요할 때만 MapBuilder를 사용한다.
- `.codeblock`: 생성하거나 수정하지 않는다. Maker가 등록한다.
- `Global/`: 새 파일 생성 및 삭제 금지
- 패키지 샘플 `.model`: 참조로만 읽고 프로젝트 런타임 화면으로 직접 복사하지 않는다.

---

## 5. 공식 샘플 UI 활용 전략

### 5.1 샘플별 재사용 계획

| 공식 샘플 | 확인된 강점 | 프로젝트에서 재사용할 부분 | 제거·개선할 부분 |
|---|---|---|---|
| `UIGameEvent.model` | 이벤트 카드, 상태, 기간, 진입 버튼이 한 화면에 명확함 | 패널/종이 프레임, 이벤트 리스트 카드, 상태 배지, 날짜 아이콘, CTA 위치 | 샘플 F3 진입, 고정 목록, 레거시 텍스트 |
| `UIGMGameEventTool.model` | Schedule/User/Edit 탭, 표, 상세·추가·삭제 popup이 풍부함 | 탭형 운영 화면, schedule grid, detail/editor, timezone tooltip | 229개 자식의 거대 단일 트리, 중복 팝업, 직접 DataStorage |
| `UIGlobalConfigSetTool.model` | ID/Name/Value/Sync 표 구조가 단순하고 관리성이 좋음 | Flag 탭의 표, Load/Save/Reset 흐름 | 임의 문자열 값을 제한 없이 배포하는 구조 |
| `UIGMMessage.model` | 상단 공지 배너의 즉시 인지성 | 비차단형 상단 배너 구조와 장식 RUID | 화면을 직접 spawn하는 방식, world 부팅 시 1회 로드 제한 |
| `UIGMMessageTool.model` | View/AddModify/Delete와 시간 입력이 명확함 | Announcement 탭의 목록·편집·삭제 확인 | 별도 관리자 shell, 직접 저장, F11 진입 |
| `UIQuest.model` | 카테고리/목록/상세/보상/진행의 정보 구조가 완성도 높음 | Quest 탭의 기본 레이아웃을 거의 그대로 재구성 | Debug panel, 고정 GridView 목록, 레거시 텍스트 |
| `UIAchievement.model` | 부모/자식 업적, 진행도, 일괄 수령 구조가 좋음 | Achievement 탭, child info panel, progress, complete-all | Debug panel, 과도한 중첩, 긴 목록 GridView |
| `Model_UIMailBox.model` | 목록/본문/발신자/만료/첨부/수령이 한 화면에 들어옴 | 기존 `MailboxUI`의 전체 정보 구조를 이 샘플 중심으로 재설계 | 시장 우편과 일반 우편 구분 부재, 목록 virtualize 필요 |
| `Model_UIGMMailTool.model` | 대상 유저, 상세, 회수, 첨부 편집 흐름이 완성됨 | Operations Admin의 Mail 탭 | 별도 GM shell, 무권한 오프라인 수정 |
| `Model_UIDialog.model` | dim, 화자명, 본문, sprite/avatar 초상화, next, choices가 완비됨 | Dialog UI의 핵심 구조를 적극 재사용 | 이벤트 연결 누수 가능성, 고정 해상도, 키보드 중심 입력 |
| `UICommand.model` | 입력, 힌트, 실행, 후보 목록이 간결함 | Command Console의 compact shell | 결과 로그/권한 표시/감사 ID 부족, backslash 상시 진입 |

### 5.2 UI 변환 파이프라인

각 화면은 다음 절차로 만든다.

1. 공식 `.model`을 ModelBuilder `read`로 읽는다.
2. 자식 트리, RectTransform, Sprite RUID, ImageType, 버튼/입력/스크롤 컴포넌트를 구조 profile로 저장한다.
3. 원본 모델 해시와 구조 profile 해시를 adoption manifest에 기록한다.
4. 샘플의 UUID와 `TextComponent`는 폐기한다.
5. P1 SimpleFantasy와 `style-3-wood`의 panel/tab/close/tooltip RUID를 화면 역할별 token으로 매핑한다.
6. UIBuilder에서 새로운 UUID로 `.ui`를 생성한다.
7. 화면 로직의 property UUID는 UIBuilder의 `injectBindings`로만 주입한다.
8. builder를 두 번 실행해 두 번째 실행 diff가 0인지 확인한다.
9. `.ui` 원본과 canonical registry를 함께 갱신한다.
10. Maker refresh 후 실제 Navigate 경로로 화면 소유권과 런타임을 검증한다.

### 5.3 시각 품질 기준

공식 샘플을 가져왔다는 사실만으로 품질 통과로 보지 않는다. 각 화면은 아래 기준을 만족해야 한다.

- 1920×1080 기준으로 panel, title, tab, list, detail, action 영역의 계층이 명확할 것
- 모바일 safe area에서 닫기/수령/선택/실행 버튼이 잘리지 않을 것
- 터치 대상 최소 88px
- 본문, 보조 설명, 상태, 오류 문구가 시각적으로 구분될 것
- normal/hover/pressed/disabled/selected 상태가 공식 RUID 또는 일관된 tint로 표현될 것
- 긴 제목, 다국어 문자열, 0개/1개/최대 목록에서 겹침이 없을 것
- empty/loading/error/unauthorized/expired/claimed 상태를 별도 화면 상태로 가질 것
- 장식 sprite RUID가 비어 있으면 조용히 투명해지는 것이 아니라 audit에서 실패할 것
- player UI에 디버그 입력과 fixture 버튼이 없을 것
- 운영자 UI는 player UI보다 정보 밀도가 높아도 되지만, 표·편집·확인 popup의 단계는 분리할 것

### 5.4 공통 레이아웃 구상

#### Quest/Achievement

```text
┌────────────────────────────────────────────────────────────┐
│ 제목                     [Quest] [Achievement]        [X] │
├──────────────┬────────────────────────┬────────────────────┤
│ 카테고리     │ 목표 목록              │ 선택 목표 상세     │
│ Recycle list │ Recycle cards          │ 설명/기간/조건      │
│              │ 상태/진행바/보상 표시  │ reward grid         │
│              │                        │ [추적] [보상 수령]  │
└──────────────┴────────────────────────┴────────────────────┘
```

#### Unified Mailbox

```text
┌────────────────────────────────────────────────────────────┐
│ 우편함                 [일반 우편] [시장 알림]        [X] │
├──────────────────────┬─────────────────────────────────────┤
│ 우편 Recycle list    │ 발신자 / 만료 / 읽음 상태          │
│ unread badge         │ 제목                               │
│ selected state       │ 본문                               │
│                      │ attachment grid                    │
│                      │ [모두 받기/받기] 또는 [읽음 처리]  │
└──────────────────────┴─────────────────────────────────────┘
```

#### Dialog Overlay

```text
┌──────────── 기존 화면을 보존하는 dim overlay ─────────────┐
│                                                            │
│  [portrait/avatar]  화자 이름                               │
│                     타이프라이터 본문                       │
│                     [선택지 1] [선택지 2] ...              │
│                                      [다음/스킵]            │
└────────────────────────────────────────────────────────────┘
```

---

## 6. Phase 0 — 공통 기반과 안전 경계

### 6.1 목표

7개 패키지가 각자 인프라를 만들지 않도록 먼저 공통 시간, 운영자 권한, 글로벌 저장, 네트워크, UI 소유권을 만든다. 이 단계에서는 플레이어가 쓰는 기능을 노출하지 않는다.

### 6.2 운영자 권한

신규 `OperatorAuthorizationLogic`은 서버 전용 정본이다.

권장 역할:

- `VIEWER`: 상태 조회만 가능
- `LIVEOPS_EDITOR`: 이벤트/플래그/공지 편집
- `MAIL_OPERATOR`: 우편 발송/회수
- `COMMAND_OPERATOR`: 안전 명령 실행
- `SUPER_OPERATOR`: 위험도가 높은 변경 승인. 일반 운영에는 사용하지 않음

필수 메서드 계약:

```text
Authorize(userId, capability) -> { ok, code, role }
Require(userId, capability, requestId) -> fail-closed result
RecordAudit(actorUserId, capability, target, beforeHash, afterHash, requestId)
```

보안 원칙:

- allowlist 또는 역할 카탈로그를 읽지 못하면 전원 거부한다.
- 모든 민감 RPC에서 `senderUserId`를 기준으로 재검사한다.
- 클라이언트 payload의 actor ID는 신뢰하지 않는다.
- 운영자 변경에는 request ID, 대상, 변경 전후 hash, UTC 시각을 남긴다.
- 운영자 UI가 보이지 않는 것과 서버 권한은 별개다.

### 6.3 UTC와 주기 정책

하나의 공통 시간 포트에서 다음을 제공한다.

```text
NowUtcMs()
ParseUtc(text)
GetCycleId(policy, utcMs)
GetNextBoundary(policy, utcMs)
FormatForPresentation(utcMs, locale)
```

Game Event, GM Message, Quest/Achievement cycle, Mail expiry가 모두 이 포트를 사용한다. 패키지별 DateTime 로직을 복제하지 않는다. DST와 클라이언트 로컬 시각은 상태 판정에 사용하지 않는다.

### 6.4 글로벌 저장 포트

`SharedStoragePolicyData`에 최소 다음 논리 저장소를 추가한다.

| 논리 저장소 | 내용 | 동시성 정책 |
|---|---|---|
| `LIVEOPS_EVENT_SCHEDULE` | 이벤트 스케줄과 revision | CAS + revision |
| `LIVEOPS_CONFIG` | 제한된 런타임 플래그 | CAS + typed validation |
| `LIVEOPS_ANNOUNCEMENT` | 공지 일정 | CAS + revision |
| `GENERAL_MAIL_CATALOG` | 전체 우편과 revoke 상태 | CAS + append/update |
| `GENERAL_MAIL_DELIVERY` | 개인 대상 offline delivery queue/index | recipient partition + idempotency |
| `OPERATOR_AUDIT` | 운영자 작업 감사 로그 | append-only |

Storage Adapter의 책임:

- payload encode/decode와 schema version
- 최대 크기와 목록 상한
- revision 비교
- retry/backoff
- CAS 실패 코드 정규화
- 손상 payload 격리
- last-known-good snapshot
- 관측 로그

도메인 상태 전이와 권한 판정은 Adapter에 넣지 않는다.

### 6.5 UI 소유권 확장

현재 BASE/MODAL에 다음 두 종류를 추가한다.

- **Blocking Overlay**: Dialog, Command Console. 기존 화면 root는 보존하되 입력만 잠그고 overlay를 최상위에 표시한다.
- **Ambient Overlay**: GM Message banner. 화면 소유권을 가져가지 않고 비차단으로 표시한다.

권장 API:

```text
PushOverlay("DIALOG", returnContext)
PopOverlay("DIALOG")
ShowAmbient("GM_MESSAGE")
HideAmbient("GM_MESSAGE")
```

`CurrentLayer/CurrentScreen`을 덮어쓰기만 해서는 복귀 상태가 사라지므로 overlay owner stack 또는 명시적 parent owner snapshot을 둔다. 단, stack depth는 Dialog 내부 재진입을 금지해 1로 제한해도 된다.

새 진입 action 후보:

- `OPEN_EVENT_BOARD`
- `OPEN_OBJECTIVES`
- `OPEN_DIALOG`
- `OPEN_OPERATIONS_ADMIN`
- `OPEN_COMMAND_CONSOLE`

`OPEN_MAILBOX`는 기존 action을 유지하고 payload로 기본 탭만 선택한다.

### 6.6 네트워크 분할

현재 bridge 구조에 다음 logic을 추가한다.

- `GameRequestBridgeLiveOpsLogic`
- `GameRequestBridgeObjectiveLogic`
- `GameRequestBridgeGeneralMailLogic`
- `GameRequestBridgeDialogLogic` — 서버 선택 검증이 필요한 경우만
- `GameRequestBridgeOperatorLogic`

Mutation은 기존 `AuthorizeMutation`/`DispatchMutation`, read는 `DispatchRead`를 사용한다. 패키지의 RPC를 UI에서 직접 부르지 않는다.

### 6.7 Phase 0 산출물

- 2순위 package manifest
- 공통 Operator authorization + audit port
- UTC/cycle policy
- LiveOps/Mail global storage adapters
- Bridge 분할 skeleton
- UI overlay ownership
- 2순위 전용 정적 감사 스크립트 skeleton
- 샘플 UI 구조 profile 추출 스크립트 또는 builder 입력 데이터

### 6.8 Phase 0 완료 조건

- package hash 7개가 모두 manifest와 일치한다.
- 중복 DBManager/Admin/Util/DateTime가 0건이다.
- 비운영자 요청이 UI 노출 여부와 무관하게 서버에서 거부된다.
- CAS 충돌과 storage timeout이 표준 오류 코드로 귀결된다.
- Dialog/Command overlay를 열고 닫은 뒤 이전 화면 owner가 복원된다.
- Ambient banner가 현재 modal을 숨기거나 `CurrentScreen`을 바꾸지 않는다.

---

## 7. Phase 1 — LiveOps 통합

### 7.1 패키지별 채택 경계

#### Game Event

적극 채택:

- `Awaiting → Preview → Active → Grace → Close` 상태 전이
- 정의 데이터와 스케줄 데이터의 분리
- 상태 변경 callback 개념
- 사용자별 이벤트 데이터 구조
- 이벤트 목록/배너 UI 정보 구조

변형:

- 패키지의 직접 GlobalDataStorage 호출을 `LiveOpsEventStorageAdapter`로 이동
- 신규 이벤트 데이터가 기존 사용자 payload 해석을 깨지 않도록 sparse map + schema version 사용
- 동적 이벤트 추가 시 접속 중 플레이어에게 revision event를 발행
- 상태 경계 스캔은 매 프레임 전체 순회하지 않고 P1 PriorityQueue로 다음 경계를 예약

제외:

- 패키지 `PlayerDBManager`
- F3/F4 진입
- 샘플 admin의 사용자 데이터 직접 수정

#### Global Config

적극 채택:

- 기본값 카탈로그
- 런타임 override
- 제한된 ClientSync
- 운영자 Load/Save/Reset 흐름

적용 범위는 아래처럼 제한한다.

- master kill switch
- 점검 모드
- 이벤트 일시 중단
- 상점/시장/우편 등 위험 기능 일시 중단
- 운영자 UI 노출 플래그

다음은 Global Config로 옮기지 않는다.

- 전투 수치
- 보상량
- 경제 비율
- 장비 능력치
- 카탈로그에 이미 존재하는 게임 밸런스 값

저장에는 패키지의 숫자 ID를 유지할 수 있으나, 프로젝트 코드는 의미 있는 key를 쓰는 typed facade만 호출한다.

```text
IsFeatureEnabled("general_mail")
IsMaintenanceMode()
CanUseTransferMarket()
```

클라이언트에는 UI 분기에 필요한 비민감 boolean만 동기화한다. 서버 판정은 항상 서버 정본을 다시 확인한다.

#### GM Message

적극 채택:

- 시작/종료/반복 간격/노출 시간
- UTC 예약
- 상단 배너 sample RUID와 레이아웃

개선:

- world 시작 시 1회만 읽는 방식 대신 revision polling/push로 갱신
- 공지 변경 시 접속 중 클라이언트에 projection 갱신
- UI entity spawn 대신 정적 `GMMessageBannerUI.ui` host 사용
- 공지 queue는 PriorityQueue로 다음 노출 시점을 예약
- 동시에 여러 공지가 활성화되면 priority와 tieKey로 결정론적 순서 보장

### 7.2 LiveOps 데이터 모델

#### 이벤트 정의

```text
eventId
definitionVersion
titleLocaleKey
descriptionLocaleKey
bannerRuid
entryAction
entryPayloadTemplate
previewPolicy
gracePolicy
isPlayerProgressRequired
```

#### 스케줄

```text
scheduleId
eventId
startAtUtcMs
previewAtUtcMs
activeEndAtUtcMs
graceEndAtUtcMs
revision
enabled
```

#### 글로벌 플래그

```text
configId
semanticKey
valueType
defaultValue
overrideValue
clientSync
revision
```

#### 공지

```text
messageId
localeKey 또는 locale별 payload
startAtUtcMs
endAtUtcMs
intervalMs
durationMs
priority
revision
```

모든 enum은 저장 시 ordinal이 아니라 stable string code를 사용한다.

### 7.3 LiveOps Application API

Player read:

```text
QueryVisibleEvents(player, requestId)
QueryEventDetail(player, eventId, requestId)
EnterEvent(player, eventId, clientActionId)
```

Server/internal:

```text
GetEventStatus(eventId, nowUtcMs)
IsFeatureEnabled(key)
ResolveActiveAnnouncements(nowUtcMs)
RefreshLiveOpsRevision(expectedRevision)
```

Operator:

```text
UpsertEventSchedule(actor, draft, expectedRevision, requestId)
UpsertGlobalFlag(actor, key, typedValue, expectedRevision, requestId)
UpsertAnnouncement(actor, draft, expectedRevision, requestId)
DeleteOrDisable*(...)
```

물리 삭제보다 disable을 기본으로 한다. 이미 참조된 ID는 재사용하지 않는다.

### 7.4 LiveOps UI

#### `LiveOpsEventBoardUI.ui`

`UIGameEvent.model`을 직접적인 시각 기준으로 사용한다.

- 상단: 제목, 활성 이벤트 수, 닫기
- 좌측/중앙: RecycleScrollView 이벤트 카드
- 카드: 공식 panel/paper RUID, 상태 badge, 기간, preview/grace 표현, 진입 버튼
- 우측 또는 하단 detail: 설명, 남은 시간, 참가 조건, CTA
- 상태 정렬: Active → Grace → Preview → Awaiting → Close
- Close 이벤트는 기본 숨김, history 필터에서만 표시

#### `GMMessageBannerUI.ui`

`UIGMMessage.model`의 top banner 구조와 RUID를 거의 그대로 재구성한다.

- 화면 owner를 바꾸지 않는 Ambient UI
- animation은 짧고 반복 노출 시 과도하게 튀지 않게 함
- 긴 공지는 marquee보다 2줄 clamp 또는 페이지 순환을 우선
- 클릭 action은 allowlist된 Navigate action만 허용

#### `OperationsAdminUI.ui` — 1차

세 개의 별도 공식 GM tool을 그대로 만들지 않고 하나의 shell로 통합한다.

탭:

1. Events
2. Flags
3. Announcements
4. Audit
5. Mail — Phase 3에서 추가

활용할 공식 구조:

- `UIGMGameEventTool`: schedule list, edit form, timezone tooltip, 추가/삭제 확인
- `UIGlobalConfigSetTool`: ID/Name/Value/Sync grid, load/save/reset
- `UIGMMessageTool`: View/AddModify/Delete

229개 자식의 거대 트리는 그대로 복사하지 않는다. 탭별 panel을 독립 builder 함수와 독립 presentation controller로 분리한다.

### 7.5 LiveOps 권장 파일 배치

```text
RootDesk/MyDesk/LiveOps/
  Domain/
    LiveOpsEventStateLogic.mlua
    LiveOpsSchedulePolicyLogic.mlua
    GlobalFlagDomainLogic.mlua
    AnnouncementDomainLogic.mlua
  Application/
    LiveOpsApplicationLogic.mlua
    LiveOpsOperatorApplicationLogic.mlua
  Infrastructure/
    LiveOpsEventStorageAdapterLogic.mlua
    GlobalFlagStorageAdapterLogic.mlua
    AnnouncementStorageAdapterLogic.mlua
  Presentation/
    LiveOpsEventBoardUILogic.mlua
    GMMessageBannerUILogic.mlua
    OperationsAdminLiveOpsUILogic.mlua
  Support/
    LiveOpsSerializationLogic.mlua

ui/
  LiveOpsEventBoardUI.ui
  GMMessageBannerUI.ui
  OperationsAdminUI.ui

tools/msw/builders/
  build_liveops_event_board_ui.cjs
  build_gm_message_banner_ui.cjs
  build_operations_admin_ui.cjs
```

### 7.6 LiveOps 완료 조건

- 다섯 상태의 모든 경계값 직전/정각/직후 테스트가 통과한다.
- world 재시작 없이 schedule/flag/message revision이 갱신된다.
- ClientSync가 금지된 key는 클라이언트 payload에 존재하지 않는다.
- 잘못된 value type, 과도한 duration, 역전된 기간은 저장 전에 거부된다.
- 비운영자의 모든 admin read/mutation이 거부되고 audit에 보안 이벤트가 남는다.
- 이벤트 카드가 0/1/30/100개에서 정상 동작하며 전체 entity 수가 목록 크기에 비례해 증가하지 않는다.
- 배너가 modal owner와 충돌하지 않는다.

---

## 8. Phase 2 — Gameplay Fact와 Quest/Achievement

### 8.1 핵심 설계 판단

Quest/Achievement 패키지는 매우 유용하지만, 기존 도메인의 내부 이벤트에 직접 연결하면 결합도가 폭증한다. 먼저 `GameplayFact`라는 안정된 공개 계약을 만든다.

기존 도메인은 "퀘스트를 1 올려라"라고 말하지 않는다. 다음과 같이 이미 일어난 사실만 발행한다.

```text
exploration.run.settled
combat.monster.defeated
combat.boss.defeated
character.level.gained
inventory.equipment.enhanced
inventory.item.dismantled
facility.job.completed
market.bid.placed
market.listing.completed
alliance.activity.completed
resource.currency.spent
session.login
dialog.choice.selected
```

Quest와 Achievement는 이 사실을 각자의 정의와 대조해 진행도를 계산한다.

### 8.2 Gameplay Fact 계약

```text
factId
subjectProfileCode
amount
dimensions              # itemId, rarity, dungeonId 등 제한된 key/value
occurredAtUtcMs
sourceOperationId
sourceFactOrdinal
sourceVersion
```

중복 키는 `sourceOperationId + sourceFactOrdinal`이다.

### 8.3 유실 없는 전달 순서

단순히 커밋 후 이벤트를 발행하면, 커밋과 발행 사이의 장애에서 진행도가 유실된다. 다음 outbox 패턴을 사용한다.

```text
기존 Application 명령
  1. 기존 도메인 변경
  2. 같은 UoW에 GameplayFact outbox record 추가
  3. UoW commit
  4. post-commit dispatcher가 outbox를 읽음
  5. Objectives UoW 시작
  6. dedupe ledger 검사
  7. Quest + Achievement 진행 반영
  8. Objectives commit
  9. outbox ack
```

outbox 재시도와 중복 전달은 허용하되 진행도 중복 증가는 허용하지 않는다. dedupe ledger는 무한히 커지지 않도록 cycle/보존 기간 기준으로 압축한다.

### 8.4 패키지 기능 채택

Quest:

- 선행 퀘스트
- 자동 수락 정책
- 수동 수락/포기
- 다중 조건
- 완료와 보상 수령 분리
- 반복 가능 퀘스트

Achievement:

- 다단계 업적
- 부모/자식 업적
- 반복 cycle
- 완료 일괄 수령

프로젝트 상태 코드는 아래처럼 정규화한다.

| 프로젝트 상태 | 패키지 의미 |
|---|---|
| `AVAILABLE` | Init/수락 가능 |
| `IN_PROGRESS` | Progress |
| `COMPLETED` | 조건 충족, 미수령 |
| `CLAIMED` | Stored/보상 처리 완료 |
| `EXPIRED` | 기간 종료, 더 이상 변경 불가 |

저장에는 enum ordinal 대신 문자열을 사용한다.

### 8.5 정의 카탈로그

권장 데이터 분리:

- `GameplayFactDefinitionData`
- `QuestDefinitionData`
- `QuestConditionData`
- `QuestPrerequisiteData`
- `AchievementDefinitionData`
- `AchievementStepData`
- `ObjectiveRewardData`
- `ObjectiveCyclePolicyData`

조건은 임의 mLua 표현식을 데이터에 넣지 않는다. allowlist된 operator만 허용한다.

```text
EQUALS
AT_LEAST
IN_SET
HAS_DIMENSION
SUM_AMOUNT
DISTINCT_COUNT
```

### 8.6 플레이어 persistence

`PersistenceDomainData`에 독립 descriptor를 추가한다.

- `Quests`
- `Achievements`
- 필요 시 `GameplayFactOutbox`

Quest와 Achievement를 분리하는 이유:

- 저장 크기와 dirty 주기가 다르다.
- Achievement는 장기 누적, Quest는 만료와 반복이 많다.
- 한쪽 payload 손상이 다른 쪽 전체를 막지 않는다.

다만 하나의 fact를 둘 다 소비할 때는 같은 Objectives UoW에서 커밋한다.

player component 권장:

- `PlayerQuestProgressComponent`
- `PlayerAchievementProgressComponent`
- `PlayerGameplayFactOutboxComponent`

DefaultPlayer/Player model에 붙일 때는 ModelBuilder snapshot 후 기존 component를 보존한 채 추가한다.

### 8.7 보상 처리

패키지의 reward callback에서 직접 아이템을 넣지 않는다.

```text
ClaimObjectiveReward
  ├─ 상태/버전/기간/claim ledger 검증
  ├─ 기존 Resource Application에 자원 지급 요청
  ├─ 기존 Inventory Application에 아이템 지급 요청
  ├─ Objective를 CLAIMED로 전이
  └─ 같은 UoW commit
```

- double-click과 재전송은 같은 `clientActionId`로 한 번만 지급된다.
- 인벤토리가 가득 찬 경우 부분 지급하지 않는다. 전체 실패 또는 명시적 overflow mailbox 정책 중 하나를 선택해 일관되게 처리한다.
- 최초 도입에서는 수동 claim을 기본으로 하고, auto-claim은 정의에 명시된 경우만 허용한다.

### 8.8 Quest/Achievement UI

새 `QuestAchievementUI.ui` 하나에 두 탭을 둔다.

Quest 탭은 `UIQuest.model`의 정보 구조를 강하게 재사용한다.

- category list
- objective card list
- title/description/기간
- 조건별 progress
- reward grid
- accept/abandon/claim/track 버튼

Achievement 탭은 `UIAchievement.model`을 강하게 재사용한다.

- category
- 장기 progress
- parent/child 단계 정보
- reward grid
- complete-all
- cycle remaining time

개선 사항:

- 공식 Debug panel은 제거한다.
- category와 content list는 RecycleScrollView로 교체한다.
- progress는 P1 `UIFilledProgressBar`를 사용한다.
- tab은 P1 compound/toggle 계열과 공식 wood selected/normal RUID를 결합한다.
- 완료 가능, 추적 중, 만료 임박 상태를 색·아이콘·텍스트로 중복 표현한다.
- 보상이 없는 목표에서도 레이아웃이 무너지지 않게 reward panel을 collapse한다.

### 8.9 권장 파일 배치

```text
RootDesk/MyDesk/Objectives/
  Domain/
    GameplayFactContractLogic.mlua
    QuestProgressDomainLogic.mlua
    AchievementProgressDomainLogic.mlua
    ObjectiveConditionEvaluatorLogic.mlua
    ObjectiveCyclePolicyLogic.mlua
  Application/
    GameplayFactDispatcherLogic.mlua
    ObjectiveApplicationLogic.mlua
  Persistence/
    ObjectiveSerializationLogic.mlua
  Presentation/
    QuestAchievementUILogic.mlua
    ObjectiveViewModelLogic.mlua

RootDesk/MyDesk/Player/
  PlayerQuestProgressComponent.mlua
  PlayerAchievementProgressComponent.mlua
  PlayerGameplayFactOutboxComponent.mlua

ui/QuestAchievementUI.ui
tools/msw/builders/build_quest_achievement_ui.cjs
```

### 8.10 기존 도메인 연결 순서

한 번에 모든 fact producer를 수정하지 않는다.

1. Exploration settlement
2. Character level/growth
3. Inventory enhancement/dismantle
4. Facility completion
5. Market completion
6. Alliance activity
7. Session/login
8. Dialog choices

각 producer는 다음 네 가지를 통과한 뒤 다음으로 넘어간다.

- 원래 command 결과가 변하지 않음
- rollback 시 fact가 남지 않음
- retry 시 objective가 한 번만 증가
- outbox 장애 후 재처리 가능

### 8.11 Objectives 완료 조건

- 조건 1개/다중 조건/선행/반복/부모-자식 업적이 모두 동작한다.
- UoW rollback 후 진행도가 증가하지 않는다.
- 같은 fact를 2회 전달해도 진행도가 1회만 증가한다.
- UTC daily/weekly 경계 직전·정각·직후가 일관된다.
- claim 중 Resource 또는 Inventory 실패 시 Objective 상태도 되돌아간다.
- 0/1/30/100개 목표에서 UI entity 수가 bounded다.
- Debug panel과 샘플 hotkey가 프로덕션에 없다.

---

## 9. Phase 3 — General Mail과 기존 우편함 통합

### 9.1 도메인 분리 원칙

현재 `MailboxUI`가 보여주는 것은 Transfer Market aggregate의 정산 알림이다. 이것은 일반 우편과 데이터 의미가 다르므로 합치지 않는다.

```text
TransferMarket Mailbox Domain ─┐
                              ├─ Unified Mailbox Presentation
General Mail Domain ──────────┘
```

- Market mail: 기존 `_TransferMarketApplicationLogic:QueryMailbox`와 `MarkMailRead` 유지
- General mail: 제목/본문/발신자/만료/첨부/수령/revoke를 새 도메인이 소유
- UI만 `일반 우편`과 `시장 알림` 탭으로 통합

### 9.2 패키지 기능 채택

적극 채택:

- 전체 우편
- 특정 플레이어 우편
- 예약/지연 전달
- 만료
- 읽음
- 첨부 아이템
- 개별/전체 수령
- 회수
- 최대 슬롯 정책

개선:

- 패키지의 "개인 우편 변경 후 재접속 필요" 제약을 제거한다.
- 온라인 유저에게 revision/presentation event를 보내 즉시 refresh한다.
- 오프라인 개인 우편은 recipient partition delivery queue에 적재하고 다음 로그인 때 player domain으로 ingest한다.
- 글로벌 우편은 매 플레이어 payload에 본문을 복제하지 않고 global catalog ID + player state만 저장한다.

### 9.3 데이터 모델

#### 글로벌/개인 우편 원본

```text
mailId
mailType                  # GLOBAL | TARGETED | SYSTEM
senderCode
titleLocaleKey 또는 localized payload
bodyLocaleKey 또는 localized payload
attachments[]
createdAtUtcMs
deliverAtUtcMs
expireAtUtcMs
revision
revokedAtUtcMs
```

#### 플레이어 projection

```text
mailId
sourceRevision
deliveredAtUtcMs
readAtUtcMs
claimedAtUtcMs
claimOperationId
state                     # UNREAD | READ | CLAIMED | EXPIRED | REVOKED
```

첨부는 `ItemBase`라는 광범위한 이름을 그대로 쓰지 않고 프로젝트의 Resource/Inventory 보상 표현으로 변환한다.

### 9.4 수령 트랜잭션

```text
ClaimGeneralMailAttachment
  1. mail 원본/revision/revoke/expiry 확인
  2. player projection과 claim ledger 확인
  3. Resource/Inventory 지급 계획 생성
  4. 같은 UoW에서 보상 지급 + CLAIMED 전이
  5. commit 후 UI projection event
```

필수 정책:

- 만료 정각부터 수령 불가
- 회수는 이미 수령한 보상을 되돌리지 않음
- 미수령 우편만 revoke 처리
- 부분 첨부 수령은 최초 범위에서 금지
- "모두 받기"도 우편별 idempotency key를 파생하고 전체 결과를 명확히 반환
- 슬롯 부족 시 전체 rollback 또는 명시적 overflow 정책 사용

### 9.5 Unified Mailbox UI

기존 `MailboxUI.ui`를 공식 `Model_UIMailBox.model`의 구조로 대폭 재설계한다. 단순 장식 교체가 아니라 정보 구조 자체를 개선한다.

공통 shell:

- General / Market 탭
- RecycleScrollView 목록
- 선택 상태
- unread badge
- loading/empty/error 상태
- refresh와 close

General 탭 detail:

- 발신자
- 제목과 본문
- 남은 만료 시간
- attachment bounded GridView
- Receive / Receive All
- claimed/revoked/expired 표시

Market 탭 detail:

- 현재 시장 알림의 title/message/sender/read 상태 유지
- attachment 영역 숨김
- 기존 `ReadMarketMail` 호출 유지

`MailboxUILogic`은 화면 shell과 tab 상태만 소유하고, source logic을 분리한다.

- `MarketMailboxSourceLogic`
- `GeneralMailboxSourceLogic`

이렇게 하면 UI 통합 때문에 TransferMarket domain이 General Mail에 의존하지 않는다.

### 9.6 Operations Admin의 Mail 탭

`Model_UIGMMailTool.model`에서 다음을 재사용한다.

- View/Add 탭 흐름
- target user 입력
- mail detail
- revoke/refresh
- attachment editor
- 삭제/발송 확인 popup

개선:

- actor와 target을 서버에서 다시 결정/검증
- 대상 유저 존재 여부와 payload 상한 검사
- dry-run preview
- 발송/회수 결과 audit ID 표시
- 대량 발송은 동기 loop가 아니라 job과 진행 상태로 표시

### 9.7 권장 파일 배치

```text
RootDesk/MyDesk/GeneralMail/
  Domain/
    GeneralMailDomainLogic.mlua
    GeneralMailClaimPolicyLogic.mlua
    GeneralMailDeliveryLogic.mlua
  Application/
    GeneralMailApplicationLogic.mlua
    GeneralMailOperatorApplicationLogic.mlua
  Infrastructure/
    GeneralMailCatalogStorageAdapterLogic.mlua
    GeneralMailDeliveryStorageAdapterLogic.mlua
  Presentation/
    GeneralMailboxSourceLogic.mlua
    OperationsAdminMailUILogic.mlua

RootDesk/MyDesk/Player/
  PlayerGeneralMailComponent.mlua

RootDesk/MyDesk/Market/UI/
  MailboxUILogic.mlua                # shell 역할로 축소
  MarketMailboxSourceLogic.mlua

ui/MailboxUI.ui                     # 기존 경로 유지, 구조 재제작
tools/msw/builders/build_mailbox_ui.cjs
```

### 9.8 General Mail 완료 조건

- online/offline 대상 우편이 중복 없이 도착한다.
- 접속 중 발송/회수 후 재접속 없이 목록이 갱신된다.
- 읽음, 수령, 만료, 회수 전이가 서로 역행하지 않는다.
- 이중 클릭과 RPC 재전송으로 보상이 중복되지 않는다.
- 시장 우편 기존 기능이 그대로 통과한다.
- General/Market 탭 전환 중 늦게 도착한 응답이 다른 탭을 덮지 않는다.
- 대량 목록에서도 RecycleScrollView의 물리 cell 수가 bounded다.

---

## 10. Phase 4 — Dialog

### 10.1 채택 범위

공식 Dialog 패키지는 비교적 독립적이고 저장소를 직접 쓰지 않으므로 2순위 중 이식 위험이 낮다. 다음을 적극 채택한다.

- 타이프라이터 출력
- Space/Next로 전체 문장 표시 후 다음 줄 진행
- 선택지
- 화자 이름
- Sprite portrait와 Avatar portrait
- `@Nick` 치환
- 강조 marker

### 10.2 프로젝트형 대화 계약

대화 카탈로그는 화면 문구를 직접 코드에 넣지 않는다.

```text
dialogId
lineId
sequence
speakerId
speakerNameLocaleKey
textLocaleKey
portraitType              # SPRITE | AVATAR | NONE
portraitRuidOrProfile
choiceSetId
nextLineId
flags
```

선택지:

```text
choiceId
textLocaleKey
nextLineId
commandId                 # allowlist된 application intent, 선택 사항
factId                    # dialog.choice.selected 발행용, 선택 사항
```

raw mLua 함수명이나 임의 expression을 데이터에 저장하지 않는다.

### 10.3 런타임 세션

`DialogSessionLogic`은 ClientOnly presentation session을 소유한다.

- 현재 dialog/line/choice 상태
- typewriter timer
- skip/next 입력 잠금
- portrait mode
- return owner context
- button/key handler connection

Dialog 종료 시 모든 timer와 connection을 정리한다. 공식 샘플의 직접 `ConnectEvent` 패턴은 connection handle을 저장하도록 보강한다.

선택이 게임 상태를 바꿀 때:

1. client는 choice ID만 보낸다.
2. server는 현재 가능한 dialog/choice인지 검증한다.
3. 해당 Application command를 실행한다.
4. commit 후 `dialog.choice.selected` fact를 outbox에 넣는다.
5. 결과를 받은 뒤 다음 line 또는 종료를 진행한다.

### 10.4 UI

`Model_UIDialog.model`의 구조를 가장 적극적으로 재사용한다.

- BackgroundDim/DialogDim
- speaker name
- script panel
- sprite/avatar portrait 두 host
- next button
- choice panel
- scroll arrows

프로젝트 개선:

- SimpleFantasy/Wood panel과 portrait frame 사용
- 선택지 목록은 소형 RecycleScrollView 또는 상한 고정 pool
- PC Space/Enter와 모바일 Next 버튼 동등 지원
- 문장 전체 표시와 다음 문장 이동을 한 번의 입력으로 동시에 처리하지 않음
- 배경 화면은 유지하되 입력을 차단하는 Blocking Overlay
- 긴 문장과 여러 언어에서 높이를 초과하면 page 단위로 진행
- 초상화 RUID가 잘못되면 빈 투명 화면 대신 기본 portrait와 경고 로그

### 10.5 1차 콘텐츠 연결

초기 연결은 영향이 작은 순서로 한다.

1. 정적 NPC/시설 안내
2. 기존 bond dialogue 카탈로그
3. 튜토리얼 안내
4. 선택 결과가 있는 대화
5. LiveOps 이벤트 안내

대화 기능이 생겼다는 이유로 기존 핵심 command를 Dialog 안으로 이동하지 않는다. Dialog는 intent를 전달하고 각 도메인이 실제 변경을 소유한다.

### 10.6 권장 파일 배치

```text
RootDesk/MyDesk/Dialog/
  Domain/
    DialogCatalogLogic.mlua
    DialogChoicePolicyLogic.mlua
  Application/
    DialogApplicationLogic.mlua
  Presentation/
    DialogSessionLogic.mlua
    DialogUILogic.mlua
    DialogTextFormatterLogic.mlua

ui/DialogUI.ui
tools/msw/builders/build_dialog_ui.cjs
```

### 10.7 Dialog 완료 조건

- next/skip/choice의 키보드·모바일 입력이 동일한 상태 전이를 만든다.
- overlay 종료 후 이전 BASE/MODAL owner와 입력 상태가 복원된다.
- UI를 닫은 뒤 timer와 event handler가 남지 않는다.
- 없는 line/choice/portrait/localization key는 안전하게 실패한다.
- 서버가 허용하지 않은 choice ID로 상태를 바꿀 수 없다.
- 대화 도중 다른 Navigate가 발생하면 dialog session이 정리된다.

---

## 11. Phase 5 — Operator Command Console

### 11.1 도입 목적

이 콘솔은 플레이어용 치트창이 아니라 운영자 진단과 제한된 운영 명령을 위한 UI다. 공식 패키지의 parser/history/autocomplete를 살리고, 권한·감사·명령 등록 정책은 프로젝트형으로 바꾼다.

### 11.2 채택 범위

적극 채택:

- backslash 기반 열기 개념
- Enter 실행, Esc 닫기
- history 탐색
- Tab autocomplete
- client/server command registry 분리
- 모바일 실행 버튼 구조

변형:

- 프로덕션에서는 backslash 입력만으로 열리지 않음
- `OPEN_COMMAND_CONSOLE` Navigate action은 권한 확인 후만 허용
- 서버 명령은 매 실행마다 서버 권한 재검사
- command reflection, eval, 임의 Logic method 호출 금지
- client/server namespace 충돌을 정적 감사에서 차단

### 11.3 명령 계약

명령은 typed descriptor로 등록한다.

```text
name
aliases
executionSide
requiredCapability
argumentSchema
isMutation
isPublishedBuildAllowed
handlerId
helpLocaleKey
redactionPolicy
```

초기 allowlist는 read-only 중심으로 한다.

```text
help
whoami
persistence.summary
persistence.validate
liveops.events
liveops.flags
liveops.messages
objectives.summary
mail.summary
catalog.readiness
fixture.status
ui.owner
```

`ui.navigate`가 필요하면 `UIScreenCoordinatorLogic`에 이미 등록된 안전 action allowlist만 허용한다. 새 action 문자열을 콘솔에서 임의 생성하지 않는다.

mutation 명령은 별도 capability와 Global Config flag가 모두 켜져 있을 때만 등록한다. 비밀, 전체 payload, 개인정보를 출력하지 않는다.

### 11.4 실행과 감사

```text
parse
  → descriptor resolve
  → argument type/length validation
  → capability check
  → published-build policy check
  → execute
  → redacted result
  → audit record
```

여러 줄 실행은 최초 도입에서는 비활성화하는 것이 좋다. 필요하면 줄별 원자 실행 + 첫 실패 중단 + 각 줄 audit ID를 요구한다.

### 11.5 UI

`UICommand.model`의 6개 핵심 노드를 바탕으로 compact overlay를 만든다.

- 입력 필드
- syntax/help hint
- 실행 버튼
- autocomplete candidate list
- history/result pane 추가
- execution side와 required role badge
- 마지막 audit ID
- 오류 code와 안전한 메시지

candidate는 적은 수면 GridView를 유지할 수 있다. result/history가 길어지면 RecycleScrollView를 사용한다.

### 11.6 권장 파일 배치

```text
RootDesk/MyDesk/Operator/
  Domain/
    OperatorCommandRegistryLogic.mlua
    OperatorCommandParserLogic.mlua
    OperatorCommandPolicyLogic.mlua
  Application/
    OperatorCommandApplicationLogic.mlua
  Presentation/
    OperatorCommandConsoleUILogic.mlua

ui/OperatorCommandConsoleUI.ui
tools/msw/builders/build_operator_command_console_ui.cjs
```

### 11.7 Command 완료 조건

- 비운영자는 UI route, server RPC, 직접 method 호출 시도 모두 거부된다.
- 등록되지 않은 명령과 인자가 fail-closed다.
- client/server command 이름 충돌이 0건이다.
- mutation 명령은 capability + feature flag 없이 등록되지 않는다.
- audit에서 원문 비밀/개인정보가 노출되지 않는다.
- autocomplete/history/result가 handler 누수 없이 동작한다.
- 릴리스 빌드에서 샘플 backslash/F-key 우회가 0건이다.

---

## 12. 구체적인 프로젝트 변경 목록

### 12.1 기존 파일 수정 예정

| 파일 | 변경 |
|---|---|
| `RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv` | Quests, Achievements, GeneralMail, FactOutbox descriptor 추가 |
| `RootDesk/MyDesk/Data/Catalogs/SharedStoragePolicyData.csv` | LiveOps, GeneralMail, OperatorAudit storage/retry/payload 정책 추가 |
| `RootDesk/MyDesk/Shared/UIShell/UIScreenStateLogic.mlua` | blocking/ambient overlay 소유권 추가, 새 root hide/reset 반영 |
| `RootDesk/MyDesk/Shared/UIShell/UIScreenCoordinatorLogic.mlua` | 새 Navigate action, reset/preserve 정책, mailbox 탭 payload |
| `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeComponent.mlua` | 필요한 경우 새 bridge facade surface만 추가 |
| `RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua` | 시장 전용 controller에서 unified shell controller로 축소 |
| `ui/MailboxUI.ui` | 공식 Mail 샘플 구조를 기반으로 전면 재제작 |
| `tools/msw/package_adoption_manifest.json` | 2순위 7개 provenance와 patch 기록 |
| `tools/msw/builders/canonical_ui_registry.json` | 신규 production UI와 builder suite 등록 |
| 기존 각 Domain Application | 성공한 command에 Gameplay Fact outbox 기록 추가 |

데이터셋 파일은 프로젝트의 기존 dataset authoring 절차를 따르고 임의 raw 구조 변경을 하지 않는다. `.ui`, `.model`, `.map`은 반드시 해당 builder를 사용한다.

### 12.2 신규 프로덕션 UI

| UI | 출처 샘플 | 역할 |
|---|---|---|
| `LiveOpsEventBoardUI.ui` | `UIGameEvent.model` | 이벤트 목록/상세/진입 |
| `GMMessageBannerUI.ui` | `UIGMMessage.model` | 비차단 공지 배너 |
| `OperationsAdminUI.ui` | 4개 GM tool sample | Events/Flags/Announcements/Mail/Audit 운영자 화면 |
| `QuestAchievementUI.ui` | `UIQuest.model`, `UIAchievement.model` | 통합 목표 화면 |
| `MailboxUI.ui` 재제작 | `Model_UIMailBox.model` | General/Market 탭형 우편함 |
| `DialogUI.ui` | `Model_UIDialog.model` | 대화 overlay |
| `OperatorCommandConsoleUI.ui` | `UICommand.model` | 운영자 명령 overlay |

### 12.3 canonical builder suite

최종적으로 아래와 같은 단일 진입점을 추가하는 것이 좋다.

```text
node tools/msw/builders/build_priority2_ui_suite.cjs
```

이 진입점은 다음을 수행한다.

1. package source hash 확인
2. sample structural profile 확인
3. 각 화면 builder 실행
4. UUID binding 주입
5. shared finalizer 실행
6. canonical registry completeness 확인
7. 두 번째 실행 diff 0 확인

P1 builder와 P2 builder를 합치는 것은 P2 안정화 후 별도 작업으로 한다. 처음부터 하나로 합치면 회귀 원인 분리가 어려워진다.

---

## 13. 단계별 실행 순서와 게이트

### Phase 0 — Foundation

- [ ] package manifest 확장
- [ ] shared dependency dedupe allowlist/denylist
- [ ] Operator Authorization/Audit
- [ ] UTC/Cycle policy
- [ ] LiveOps/Mail storage ports
- [ ] overlay ownership
- [ ] bridge skeleton
- [ ] priority2 audit skeleton

Exit gate: 인프라가 player 기능 없이 독립 검증됨.

### Phase 1 — LiveOps

- [ ] Game Event domain/state scheduler
- [ ] limited Global Config facade
- [ ] GM Message scheduler
- [ ] Event Board UI
- [ ] Banner UI
- [ ] Operations Admin LiveOps tabs
- [ ] revision refresh와 audit

Exit gate: 서버 재시작 없이 안전한 revision 반영, 무권한 0건.

### Phase 2 — Objectives

- [ ] Gameplay Fact contract/outbox/dedupe
- [ ] Quest domain/persistence
- [ ] Achievement domain/persistence
- [ ] reward UoW integration
- [ ] Quest/Achievement UI
- [ ] producer를 한 도메인씩 연결

Exit gate: rollback과 retry에서 진행/보상 중복 0건.

### Phase 3 — General Mail

- [ ] global/targeted mail storage
- [ ] player projection/persistence
- [ ] attachment claim UoW
- [ ] online push/offline ingest
- [ ] unified Mailbox UI
- [ ] Operations Admin Mail tab
- [ ] 기존 Market mailbox 회귀 검증

Exit gate: 일반/시장 우편이 UI만 공유하고 도메인은 분리된 상태로 모두 동작.

### Phase 4 — Dialog

- [ ] catalog/session/choice validation
- [ ] Dialog overlay UI
- [ ] static NPC/bond dialogue 연결
- [ ] handler/timer teardown
- [ ] mobile/keyboard parity

Exit gate: 종료 후 이전 화면과 입력 owner 완전 복원.

### Phase 5 — Command

- [ ] typed registry/parser/autocomplete
- [ ] role/capability/published policy
- [ ] read-only initial commands
- [ ] console UI
- [ ] redaction/audit

Exit gate: 모든 우회 경로 fail-closed, 임의 실행 0건.

### Phase 6 — 통합 안정화와 정리

- [ ] 전체 P2 audit
- [ ] Maker build/runtime verification
- [ ] storage failure injection
- [ ] 1920×1080/mobile safe-area QA
- [ ] localization/long-text QA
- [ ] 성능과 payload 상한 QA
- [ ] 레거시 및 샘플 진입점 제거
- [ ] As-Built 문서 작성

---

## 14. 검증 계획

### 14.1 정적 감사

새 `tools/msw/audit_priority2_adoption.cjs`에서 최소 아래를 검사한다.

- 7개 source hash
- manifest included/excluded/localPatches completeness
- 패키지별 DBManager/Admin/Util/DateTime 중복 0
- 허용되지 않은 직접 DataStorage 호출 0
- admin RPC의 authorization guard 누락 0
- mutation의 idempotency key 누락 0
- new UI의 canonical registry 누락 0
- `.ui` raw edit drift와 builder 멱등성
- sample hotkey/F-key/debug panel 문자열 0
- 레거시 `TextComponent` binding 0
- dynamic list의 비가상화 반복 생성 0
- command registry의 client/server collision 0
- GlobalConfig ClientSync allowlist 위반 0
- screen direct `Open()` 진입 callsite 0

기존 전체 `audit_release`의 선행 부채와 P2 회귀를 섞지 않는다. P2 전용 gate를 먼저 green으로 만들고, 전체 감사 결과는 baseline delta로 별도 기록한다.

### 14.2 Builder 검증

각 structured file은 해당 builder로만 변경한다.

- `.model`: ModelBuilder snapshot → patch/add → validate → write
- `.ui`: UIBuilder inspect/write/injectBindings → validate
- `.map`: 필요 시 MapBuilder만 사용

UI suite는 다음을 검증한다.

- 1차 실행 성공
- 2차 실행 diff 0
- production UI completeness
- reference-only UI가 production root로 노출되지 않음
- binding UUID가 실제 entity/component와 일치
- root default visible + child `ScreenRoot.Enable=false` 패턴

### 14.3 Maker 빌드·런타임 검증

각 phase마다 다음 순서를 실제 Maker MCP로 수행한다.

```text
maker_refresh_workspace
maker_logs(kind="build")
maker_play
maker_logs(kind="normal")
실제 Navigate action으로 화면 진입
maker_logs(kind="normal")
maker_stop
```

중요 규칙:

- `execute_script`의 `ok`만으로 성공 판정하지 않는다.
- 모든 execute 뒤 normal log를 확인한다.
- 화면 진입은 view `Open()` 직접 호출이 아니라 `_UIScreenStateLogic:Navigate(...)`를 사용한다.
- 진입 직후 owner log를 남긴다.

예시:

```lua
_UIScreenStateLogic:Navigate("OPEN_OBJECTIVES", "")
log("CHK layer=" .. tostring(_UIScreenStateLogic.CurrentLayer)
 .. " screen=" .. tostring(_UIScreenStateLogic.CurrentScreen))
```

Dialog/Command는 overlay owner와 parent owner를 모두 로그로 확인한다. GM banner는 owner가 변하지 않았음을 확인한다.

스크린샷은 화면이 전환되었는지와 큰 배치만 확인한다. 작은 텍스트, 수치, 선택 상태는 로그로 검증한다.

### 14.4 기능별 테스트 행렬

| 영역 | 정상 | 경계 | 실패/공격 |
|---|---|---|---|
| Game Event | 5개 상태 순차 전이 | 각 UTC 경계 직전/정각/직후 | 역전 일정, 중복 ID, 오래된 revision |
| Global Config | typed flag 반영 | default/override/reset | type mismatch, 금지 ClientSync, storage timeout |
| GM Message | 예약/반복/우선순위 | 동시 공지, 긴 문구 | 삭제 중 표시, stale revision |
| Quest | 수락/진행/완료/수령 | 다중 조건, 반복, 선행 | rollback, duplicate fact, expired claim |
| Achievement | 누적/단계/일괄 수령 | cycle 경계, parent-child | 중복 claim, 손상 단계 |
| Mail | global/targeted/read/claim | offline, expiry, revoke, full slots | double-click, stale revision, unauthorized send |
| Dialog | typewriter/skip/choice | 긴 문장, portrait 없음 | invalid line/choice, route interruption |
| Command | parse/help/history | quoted args, candidate 0/1/N | unauthorized, unknown command, secret output |

### 14.5 목록 성능 기준

동적 목록은 최소 다음 데이터 크기로 시험한다.

- 0
- 1
- viewport보다 1개 많음
- 30
- 100
- package 상한 또는 프로젝트 정책 상한

검사 항목:

- 실제 cell entity 수
- 스크롤 중 binding 교체 정확성
- 선택 index가 recycle 후 다른 데이터에 남지 않음
- tab 전환 후 늦은 응답 무시
- close/reopen 후 handler 수 증가 없음
- locale 변경 후 visible cell만 즉시 갱신되고 나머지는 bind 시 갱신

---

## 15. 마이그레이션, 기능 플래그, 롤백

### 15.1 초기 상태

각 기능은 기본 OFF로 배포한다.

권장 bootstrap 순서:

1. GlobalConfig 자체는 정적 기본값으로 부팅
2. storage override 로드
3. LiveOps master 확인
4. 개별 feature flag 확인
5. player route 노출

GlobalConfig의 부팅 여부를 GlobalConfig flag가 결정하게 만들지 않는다.

### 15.2 기능 플래그

권장 의미 key:

- `liveops_enabled`
- `event_board_enabled`
- `gm_message_enabled`
- `objectives_enabled`
- `general_mail_enabled`
- `dialog_enabled`
- `operator_console_enabled`

저장용 숫자 ID가 필요하면 별도 카탈로그가 semantic key와 매핑한다. 코드에 숫자 literal을 흩뿌리지 않는다.

### 15.3 단계적 노출

1. 개발/운영자만 route 노출
2. read-only projection
3. shadow validation
4. 소수 fixture profile
5. 전체 player UI 노출
6. mutation/claim 활성화

Quest/Achievement는 처음에 fact를 기록만 하고 진행도 반영 결과를 shadow log로 비교할 수 있다. Mail은 먼저 read-only sample mail로 UI를 검증한 뒤 실제 claim을 연다.

### 15.4 롤백

- 기능 flag OFF로 route와 mutation을 차단한다.
- 저장된 새 schema는 삭제하지 않는다.
- reader는 이전 schema와 새 schema를 동시에 읽을 수 있게 유지한다.
- LiveOps schedule/flag는 last-known-good revision으로 되돌릴 수 있어야 한다.
- General Mail claim ledger는 롤백 시에도 삭제하지 않는다.
- 기존 Market mailbox path와 데이터는 General Mail 롤백과 무관하게 유지한다.
- UI rollback은 canonical builder의 이전 revision으로 되돌리되 데이터는 보존한다.

---

## 16. 레거시와 샘플 정리 계획

2순위가 안정화된 후 다음을 제거한다.

### 반드시 제거

- 공식 sample의 F3/F4/F9/F11/backslash 직접 진입
- sample debug panel과 테스트 버튼
- 패키지별 PlayerDBManager
- 패키지별 AdminLogic
- 직접 DataStorage를 쓰는 package UI/application
- 중복 Util/DateTime/Cycle
- 기존 Mailbox의 단일 시장 목록 전용 레이아웃 코드 중 unified shell로 대체된 부분
- 새 canonical 화면과 중복되는 임시 prototype UI
- 미사용 event connection과 timer

### 반드시 보존

- 기존 Transfer Market mailbox domain과 저장 데이터
- P1 공식 package core와 audit exemption
- P1에서 들여온 미사용 UIComponent
- SimpleFantasy 및 Wood reference-only UI
- package source hash와 구조 profile
- migration reader와 claim/dedupe ledger
- 운영 감사 기록

레거시 삭제는 다음 네 조건을 모두 충족한 뒤 한다.

1. 새 경로가 Maker build/runtime에서 검증됨
2. 기존 기능 회귀 테스트 통과
3. migration/rollback 경로 존재
4. `rg`/전용 audit로 callsite 0 확인

---

## 17. 주요 위험과 대응

| 위험 | 영향 | 대응 |
|---|---|---|
| 패키지 DBManager 병존 | 마지막 저장이 다른 데이터를 덮음 | persistence owner 단일화, 중복 class audit |
| LiveOps 직접 저장 경쟁 | schedule/flag 유실 | revision/CAS/storage adapter |
| 신규 이벤트 정의와 구형 payload 충돌 | 접속/저장 실패 | sparse map, schema version, default hydrate |
| Quest fact 이중 전달 | 진행/보상 중복 | outbox + dedupe ledger + idempotent claim |
| 우편 회수와 수령 경쟁 | 중복 보상 또는 잘못된 회수 | source revision 확인 + 같은 UoW claim |
| 관리자 UI 숨김을 권한으로 오인 | 치명적 운영 권한 노출 | 모든 RPC server authorization |
| 패키지 샘플 UI 통째 복사 | 현재 UIShell/테마와 충돌 | ModelBuilder profile → UIBuilder 재구성 |
| 샘플 GridView 대량 사용 | entity 폭증 | RecycleScrollView 적용 |
| Dialog가 기존 화면 owner를 잃음 | 닫은 뒤 빈 화면/입력 불능 | blocking overlay parent snapshot |
| GM banner가 modal을 덮음 | 조작 방해 | ambient layer, safe-area, owner 불변 |
| Command가 임의 코드를 실행 | 보안 사고 | typed allowlist registry, eval 금지 |
| GlobalConfig가 밸런스 저장소가 됨 | 카탈로그 정본 붕괴 | boolean/운영 플래그로 범위 제한 |

---

## 18. 최종 완료 정의

2순위 완료는 패키지 파일이 프로젝트에 존재하는 상태가 아니다. 아래를 모두 충족해야 한다.

### 구조

- [ ] 7개 공식 패키지가 manifest에 고정됨
- [ ] 5개 경계 컨텍스트와 기존 아키텍처의 의존 방향이 지켜짐
- [ ] 플레이어 persistence owner가 하나임
- [ ] 글로벌 저장 접근이 adapter로 제한됨
- [ ] 운영자 권한과 audit이 통합됨
- [ ] UI 진입이 Navigate 경로로 통일됨

### 기능

- [ ] LiveOps 상태/플래그/공지의 revision 갱신
- [ ] Quest/Achievement 진행·주기·보상
- [ ] 일반 우편 발송·읽음·수령·만료·회수
- [ ] 데이터 기반 대화·선택지
- [ ] 권한 통제된 명령 콘솔

### UI

- [ ] 7개 공식 sample UI 계열의 구조 또는 RUID 활용이 manifest에 증명됨
- [ ] Quest/Achievement/Mail/Dialog는 공식 sample 정보 구조를 실질적으로 사용함
- [ ] 운영자 UI는 공식 GM tool의 tab/grid/editor/popup 패턴을 사용함
- [ ] 긴 목록은 RecycleScrollView 사용
- [ ] 레거시 TextComponent 0
- [ ] PC/mobile/safe-area/long-text 상태 통과
- [ ] builder 2회 실행 diff 0

### 신뢰성·보안

- [ ] 보상과 수령의 중복 지급 0
- [ ] rollback 후 fact/progress 잔존 0
- [ ] 비운영자 admin/command 접근 0
- [ ] 민감 GlobalConfig client sync 0
- [ ] handler/timer 누수 0
- [ ] storage 장애에서 last-known-good 또는 명확한 fail-closed

### 검증·문서

- [ ] `audit_priority2_adoption` green
- [ ] Maker build Error 0 또는 기준 대비 신규 Error 0
- [ ] 실제 Navigate 기반 runtime 검증 통과
- [ ] 기능별 normal log와 owner log 증거 확보
- [ ] `Docs/Official_Package_Priority2_Adoption_AsBuilt.md` 작성
- [ ] 교체된 레거시와 제거하지 않은 호환 계층을 As-Built에 명시

---

## 19. 구현 착수 시 첫 작업 묶음

첫 구현 세션은 기능 코드를 많이 가져오는 세션이 아니라 안전 경계를 고정하는 세션이어야 한다.

권장 첫 작업 묶음:

1. `package_adoption_manifest.json`에 2순위 원본 7개 등록
2. P2 dependency denylist와 storage-call audit 작성
3. `OperatorAuthorizationLogic`과 fail-closed fixture 작성
4. 공통 UTC/cycle 정책 작성
5. LiveOps storage adapter skeleton 작성
6. `UIScreenStateLogic`에 blocking/ambient overlay 계약 추가
7. 공식 sample model의 구조 profile/RUID 추출 산출물 작성
8. `build_priority2_ui_suite.cjs` skeleton과 canonical registry 확장
9. Maker refresh/build/log로 기반만 검증

이 묶음이 green이 된 뒤에 Game Event 상태 머신을 붙인다. 이 순서를 지키면 나머지 패키지들이 중복 관리자, 중복 저장소, 중복 시간 로직을 다시 만들 가능성이 크게 줄어든다.

