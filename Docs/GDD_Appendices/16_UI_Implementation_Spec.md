# 부록 16. MSW UI 구현 명세

> **MSW 기술 구현 최우선 계약:** [18_Technical_Design_Document.md](18_Technical_Design_Document.md)
>
> 충돌 시 부록 18의 MSW/mLua 계약을 우선한다. 이 문서는 그 계약을 M1 화면과 Player Bridge 메시지 수준으로 구체화한다.

> 현재 탐험 진입 화면: **운영실 → 던전 등급/테마 → 대원 3명 → 수동/자동 방식**
> 현재 탐험 화면: **21노드 수동 지휘 / 자동 대기·완료·행동 요약 재생 / 정산**
> Home / Squad / 3-node Node / Result 네 화면은 M1 회귀 표시용이며 신규 탐험 진입에 사용하지 않는다.

---

## 1. MSW UI 권위 경계

| 대상 | 경로 | 계약 |
|---|---|---|
| UI 구조 | ui/*.ui | UIBuilder로만 생성·수정 |
| Client controller | RootDesk/MyDesk/UI/<Feature>/*.mlua | UI를 만지는 모든 method는 ClientOnly |
| Player Bridge | Player Entity의 GameRequestBridgeComponent | Server/Client mLua RPC |
| 정적 문구 | LocaleDataSet | ClientOnly LocalizationService로 해석 |

~~~text
ButtonClickEvent
  → ClientOnly ScreenUILogic
  → Local Player의 GameRequestBridgeComponent
  → Server RPC
  → senderUserId / owner / version / idempotency / action 검증
  → ServerOnly Run cache와 simulation
  → 대상 Client RPC
  → ClientOnly ScreenUILogic가 UI 갱신
~~~

- UI entity에 Server, ServerOnly, Sync를 두지 않는다.
- UI controller는 DataStorage를 직접 읽지 않고 서버도 UI entity를 참조하지 않는다.
- PlayerEntityAuthorityCheck를 Maker에서 true로 설정하고 Gateway도 senderUserId를 재검증한다.

## 2. UIBuilder와 Client lifecycle

- 기존 UI도 UIBuilder.read로 읽고 write로 저장한다.
- root는 UITransformComponent + UIGroupComponent + CanvasGroupComponent를 사용한다.
- 내부 묶음은 panel 또는 empty이며 중첩 UIGroup을 만들지 않는다.
- UIBuilder.write bind로 UI UUID를 mLua property에 주입한다.
- UI 접근 lifecycle, handler, helper마다 개별 ClientOnly annotation을 둔다.
- 표시 전환은 Enable, group fade는 CanvasGroupComponent.GroupAlpha를 쓴다.
- ButtonClickEvent handler와 timer ID를 저장하고 OnEndPlay에서 해제한다.
- Home 이외 group을 숨길 때 controller는 group 내부에 두지 않는다. NavigationUILogic 등 외부 ClientOnly Logic이 Enable을 전환한다.
- 기준 해상도는 1920×1080 중앙 원점이며 모바일 button은 최소 88×88 px이다.
- ActivePlatform과 safe area를 명시하고 ImageRUID를 비워 두지 않는다.

## 3. 공통 화면 상태

~~~text
CLOSED → LOADING → CONTENT
                 ├→ EMPTY
                 └→ ERROR

CONTENT → SUBMITTING → CONTENT
                     ├→ SUCCESS
                     └→ ERROR
~~~

- LOADING·SUBMITTING 동안 같은 mutation button을 비활성화한다.
- 재화 소비, Run 진행, 보상 확정은 optimistic update를 하지 않는다.
- ReceiveM1Result의 operation과 currentVersion을 확인한 뒤 화면을 갱신한다.
- timeout 뒤 mutation을 새 clientActionId로 자동 재전송하지 않고 snapshot을 먼저 조회한다.
- STALE_RUN_VERSION이면 최신 Run snapshot을 받아 선택 가능 상태를 다시 만든다.
- 서버는 messageKey를 보내고 Client가 현재 locale 문장으로 변환한다.

## 4. M1 화면 네 개

| 화면 | UI 파일 | Client controller | 책임 |
|---|---|---|---|
| Home | ui/HomeGroup.ui | UI/Home/HomeUILogic.mlua | bootstrap, 새 탐험, 이어하기 |
| Squad | ui/SquadGroup.ui | UI/Squad/SquadUILogic.mlua | NPC 3명 선택·순서 확정 |
| Node | ui/NodeGroup.ui | UI/Node/NodeUILogic.mlua | N01→N02→N03와 Client replay |
| Result | ui/ResultGroup.ui | UI/Result/ResultUILogic.mlua | 성공·실패, 보상 확정, 홈 복귀 |

### 4.1 Home

- data loading, content, error panel을 분리한다.
- 활성 Run이 없으면 새 탐험, 있으면 이어하기를 활성화한다.
- 새 탐험은 Squad, 이어하기는 Run 상태에 따라 Node 또는 Result로 이동한다.
- retry는 RequestLoad만 다시 호출한다.

### 4.2 Squad

- NPC candidate card와 선택 slot 1~3을 제공한다.
- Player avatar나 다른 User Entity를 전투 roster에 넣지 않는다.
- 중복 없는 NPC 세 명이 선택됐을 때만 확정할 수 있다.
- Client 전투력은 preview이며 서버가 소유·상태·중복·참가 가능 여부를 다시 검사한다.

### 4.3 Node

- N01 START, N02 MONSTER, N03 EXIT는 UIBuilder button으로 만든다.
- E01, E02는 LineGUIRendererComponent로 표시한다.
- DungeonNodeData의 uiX/uiY를 anchoredPosition으로 사용한다.
- availableActions에 없는 node는 상호작용할 수 없다.
- 행동마다 runId, expectedVersion, clientActionId를 보낸다.
- N02 전투 결과는 서버가 먼저 확정하고 Client는 replay cue만 재생한다.
- pause, speed, skip은 표시만 바꾸며 결과를 바꾸지 않는다.

### 4.4 Result

- 성공·실패 요약, NPC 최종 상태, 보상, Claim button을 표시한다.
- 저장 확인 전 보상을 확정된 것처럼 표시하지 않는다.
- 같은 Claim 재요청은 같은 결과를 반환한다.
- 실패나 timeout 뒤 서버 snapshot으로 button 상태를 다시 결정한다.

## 5. Player Bridge RPC 계약

| Client 의도 | GameRequestBridge Server method | 대상 Client result |
|---|---|---|
| 초기·복구 상태 | RequestLoad() | ReceiveM1Result |
| 소대 저장 | RequestSetSquad(squadId, memberIdsJson, directiveKey, expectedSquadVersion, clientActionId) | ReceiveM1Result |
| M1 Run 시작 | RequestStartRun(squadId, dungeonId, clientActionId) | ReceiveM1Result |
| 노드 선택 | RequestChooseNode(runId, targetNodeId, expectedVersion, clientActionId) | ReceiveM1Result |
| 보상 확정 | RequestClaimResult(runId, expectedVersion, clientActionId) | ReceiveM1Result |

Server method는 UI가 아닌 Player Entity Component에 두고 ExecSpace Server를 사용한다. result는 대응 Client method로 소유 사용자에게만 보낸다.

공통 result:

~~~text
ReceiveM1Result(
  operation,
  ok,
  code,
  messageKey,
  payloadJson,
  currentVersion
)
~~~

검증 순서:

1. senderUserId와 PlayerComponent.UserId가 같은지 확인한다.
2. Player data load gate를 확인한다.
3. runId의 ownerProfileCode와 PlayerComponent.ProfileCode를 확인한다.
4. clientActionId 중복을 확인한다.
5. expectedVersion을 확인한다.
6. 현재 state에서 action과 target을 검증한다.
7. ServerOnly 상태를 진행하고 runVersion·dirty generation을 올린다.
8. 대상 Client result를 보낸다.

## 6. 오류와 복구

| code | Client 처리 |
|---|---|
| OK | result 적용 |
| PLAYER_DATA_LOADING | Home loading 유지 |
| INVALID_OWNER | Home으로 이동하고 bootstrap |
| RUN_NOT_FOUND | ActiveRun 재조회 |
| INVALID_ACTION | snapshot 재조회 |
| STALE_RUN_VERSION | snapshot 재조회 |
| ACTION_ALREADY_APPLIED | 기존 result 사용 |
| SAVE_RETRYABLE | 확정 표시 금지, 상태 재조회 |
| DATA_RULE_INVALID | 시작 차단 |

messageKey는 ClientOnly LocalizationService가 번역한다. 개발 로그에는 ProfileCode, seed, 전체 저장 payload를 남기지 않는다.

## 7. 저장과 Claim

- PlayerDBManager가 로그인 때 한 번 BatchGet하고 메모리 cache를 제공한다.
- M1 Run은 UserDataStorage(ProfileCode)의 stable key ActiveRun 하나에 저장하며 runId는 payload 내부 필드다.
- 변경은 per-domain dirty flag와 SaveGeneration을 올린다.
- 평시에는 BatchSetAsync, UserLeaveEvent에는 BatchSetAndWait를 사용한다.
- successKeys에 있고 저장 당시 generation이 현재와 같을 때만 dirty를 해제한다.
- 실제 다중-key 원자성이 필요한 Claim에만 20 keys 이하 Transact 계열을 검토한다.
- 더 큰 정산은 작은 ActiveRun payload로 통합하거나 재개 가능한 단계로 나눈다.
- headless 20 Hz loop나 UI animation timer에서 DataStorage를 호출하지 않는다.

## 8. post-M1 기존 17화면 백로그

아래 17개는 Phase 11까지의 제품 목표다. Phase 16에서 이적시장과 우편함을 추가해 최종 화면 계약은 19개다.

| ID | 전체 제품 화면 | M1 처리 |
|---|---|---|
| UI-01 | 탐험대 홈 | Home 최소 구현 |
| UI-02 | 캐릭터 목록 | post-M1 |
| UI-03 | 캐릭터 상세 | post-M1 |
| UI-04 | 스카우트 영입 | post-M1 |
| UI-05 | 성장방침 설정 | post-M1 |
| UI-06 | 소대 편성 | Squad 최소 구현 |
| UI-07 | 장비 관리 | post-M1 |
| UI-08 | 교관 관리 | post-M1 |
| UI-09 | 던전 선택 | post-M1, M1 map 고정 |
| UI-10 | 자동 탐험 파견 | post-M1 |
| UI-11 | 자동 탐험 대기·완료 | post-M1 |
| UI-12 | 수동 탐험 노드맵 | Node 최소 구현 |
| UI-13 | 조우 선택 | post-M1, N02 자동 전투 |
| UI-14 | 전투·미니게임 | Node 안 Client replay만 |
| UI-15 | 정산·레벨업 | post-M1, 단일 Claim만 |
| UI-16 | 결과 리포트 | Result 최소 구현 |
| UI-17 | 치료소 | post-M1 |

승격 뒤에도 UIBuilder, ClientOnly controller, Player Bridge, messageKey, server authority 규칙은 바꾸지 않는다.

## 9. 검증

1. UIBuilder write와 UUID binding을 수행한다.
2. validate, write auto-lint, preview_ui_layout을 통과한다.
3. Maker가 play 중이면 stop하고 refresh한다.
4. build error가 0인지 확인한 뒤 play한다.
5. 네 화면 전환과 각 RPC의 positive log를 확인한다.
6. stale version, 중복 click, 재접속, 저장 실패를 재현한다.
7. runtime log를 수집하고 stop한다.

문서 변경만으로 runtime PASS를 주장하지 않는다.

## 10. 이적시장·우편함 UI 계약

- `M2TransferMarketUI`: 6개 매물 슬롯/페이지, 보유 메소, 캐릭터 상세, 남은 시간, 최소 입찰가, 증감·입찰 버튼을 제공합니다.
- `M2MailboxUI`: 8개 우편 슬롯, 제목/발신자/본문, 읽음 처리를 제공합니다. 빈 우편함은 비활성 슬롯과 EMPTY 문구로 표시합니다.
- `M2LifecycleUI`: 은퇴 버튼을 유지하고 별도 방출 버튼·서버 견적 확인창을 추가합니다. 확인창은 고정 방출 보상과 경매 시작가, 낙찰금 미지급, 7일 무입찰 삭제를 함께 알립니다.
- 모든 변이는 `GameRequestBridgeComponent`를 통과하며 Client는 성공 응답 전 소유권·재화를 확정 표시하지 않습니다.
- `M2UIScreenStateLogic`은 PRODUCT_HOME, TRANSFER_MARKET, MAILBOX, LIFECYCLE 중 하나만 modal owner로 유지합니다.
- `M2UIScreenContractData`는 UI-01~UI-19와 공통 6상태, 88px 최소 터치를 검증합니다.
