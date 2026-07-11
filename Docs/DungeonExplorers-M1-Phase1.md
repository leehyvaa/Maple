# DungeonExplorers — M1 Phase 1 상세 계획

> Parent docs: `GameDesignDocument.md`, `GDD_Appendices/01_MVP_Scope.md`, `GDD_Appendices/18_Technical_Design_Document.md`
> As-built prerequisite: `Archive/As-built.md`의 M1 Phase 0 완료 상태
> Phase 목표: 신규 Player가 고정 3인 소대로 `Start → Monster → Exit`를 완주하고, ServerOnly 20Hz 결과를 Client가 재생한 뒤 골드 1종을 1회 claim하여 Home으로 돌아오는 최소 playable vertical slice를 완성한다.
> **Skills to reference (this Phase)**: `msw-general`(+ platform-maple, dataset, builder-protocol, entity), `msw-ui-system`(+ ui-fundamentals, ui-hierarchy, component-api, layout-recipes, runtime-patterns), `msw-scripting`(+ datastorage, verify-checklist), `msw-packages`(PlayerData/Resource 후보), `msw-search`, 필요 시 `msw-combat-system`(native Attack→Hit는 사용하지 않음).

## 상태 체크리스트

> 상태: ⬜ 미착수 · 🟡 구현됨(미검증) · ✅ 검증됨

- ✅ UserId 5-key load와 최초 고정 캐릭터 3명·소대 1개 bootstrap
- ✅ M1 Player Bridge 5개 RPC와 sender/ownership/state/version guard
- ✅ `ownerProfileCode + runId` ActiveRun과 N01→N02→N03 state transition
- ✅ NPC-only 20Hz headless 전투와 같은 seed 결정성
- ✅ bounded compact combat cue와 ClientOnly 시각 replay(평타·스킬·피격·사망·HP)
- ✅ Home/Squad/Node/Result 4개 Maple-style UI와 loading/content/error/submitting 상태
- ✅ 조립형 avatar 3종의 Squad 전신·Home 얼굴 crop
- ✅ gold 100 단일 claim과 Home 복귀
- ✅ Maker E2E `refresh → build → play → 실제 버튼 입력 → 시각 replay → claim`
- ✅ 최종 clean restart/stop (runtime Error 0, `map01` edit mode 복귀)
- ✅ 첫 진입 N02 건너뛰기 방지, 5Hz 권위 좌표 + 60Hz 화면 보간, 무경직 전투, 공식 엘리니아 맵·투사체·1회성 사망·발밑 HP Maker 회귀 검증
- 🟡 최종 화면 미감·전투 손맛 사용자 재확인

## 의존성 순서

1. PlayerData package README와 현재 TDD의 5-key generation 계약 충돌을 재검토한다.
2. PlayerDBManager와 5개 payload cache/bootstrap을 먼저 구현한다.
3. Bridge의 RequestLoad/SetSquad/StartRun을 연결한다.
4. ActiveRun state machine과 3노드 이동을 만든다.
5. pure headless combat과 회귀 probe를 만든다.
6. replay cue와 ClientOnly ReplayDirector를 연결한다.
7. UIBuilder로 네 화면을 만들고 UUID binding한다.
8. Claim과 골드 반영을 연결한 뒤 전체 E2E를 검증한다.

## Task 1 — UserId DataStorage load와 신규 bootstrap

- **Goal**: Player 입장 시 `PlayerCore`, `Characters`, `Squads`, `ActiveRun`, `Resources`를 한 번의 `BatchGetAndWait`로 읽고 신규 사용자에게 3명/1소대를 정확히 한 번 생성한다.
- **Required systems**: `PlayerDBManagerComponent`, domain cache Components, `_DataStorageService:GetUserDataStorage(PlayerComponent.UserId)`, `_HttpService:JSONEncode/Decode`. `ProfileCode`는 저장소 주소가 아니라 도메인 소유권 검증에 사용한다.
- **Data**: Phase 0의 `M1CharacterData`를 allow-list 원본으로 사용한다.
- **Done**: `LoadComplete`는 전체 성공 뒤에만 true; 신규 3명·1소대 positive log; load 실패 시 save 0회.
- **Dependencies**: Phase 0.

## Task 2 — Player Bridge 5 RPC

- **Goal**: `RequestLoad`, `RequestSetSquad`, `RequestStartRun`, `RequestChooseNode`, `RequestClaimResult`와 `ReceiveM1Result`를 canonical signature로 구현한다.
- **Required systems**: Player Entity `GameRequestBridgeComponent`, `_RateLimitService`, targeted Client RPC.
- **Done**: senderUserId, load gate, ID allow-list, owner, state, expectedVersion, clientActionId 검사가 mutation 전에 실행된다.
- **Dependencies**: Task 1.

## Task 3 — 3노드 ActiveRun

- **Goal**: Server가 runId를 만들고 N01에서 시작해 공개된 E01/E02만 따라 N02/N03으로 진행한다.
- **Required systems**: Player-owned `ActiveRunDataComponent` 또는 ProfileCode+runId Server registry, pure state transition Logic.
- **Done**: 공유 map-root에 사용자 Run 상태가 없고, owner가 다른 요청은 mutation 없이 거절된다.
- **Dependencies**: Task 2.

## Task 4 — NPC-only headless combat

- **Goal**: 18.0 unit, 20Hz(stepMs=50), 최대 90초의 ServerOnly logical combat에서 고정 3인 NPC와 슬라임 1종의 승패를 확정한다.
- **Required systems**: pure mLua table/Struct, custom integer PRNG, stable sort/tie-break, Phase 0 `M1MonsterData`.
- **Done**: 같은 snapshot/simRuleVersion/seed의 승패·tick·핵심 cue 순서가 두 번 실행해 동일하다.
- **Dependencies**: Task 3.

## Task 5 — compact replay

- **Goal**: spawn/move/attack/damage/death/end cue만 bounded 배열로 보내고 ClientOnly ReplayDirector가 재생한다.
- **Required systems**: targeted Client payload, ClientOnly timer/event cleanup.
- **Art**: 슬라임 pack `mob/0210100.img`의 stand/move/hit/die RUID를 사용한다. 리온/로빈/루미는 기본 Body에 Hair·Face·상의/하의 또는 Longcoat·Shoes·1H/2H Weapon avatar item을 조립한다. 검격·화살 충격·마법 폭발 animationclip을 역할별 skill effect로 사용한다.
- **Done**: schema v2의 77 cue/tick 133 replay에서 화살 4회·마법탄 4회와 스카우트 거리 유지 후퇴 3회를 확인했다. ServerOnly는 위치·공격·피해·투사체 도착 tick만 판정하고, ClientOnly가 60Hz 이동·공격 모션·투사체·피격·1회성 사망 후 숨김을 재생한다. pause/speed/skip은 Client 표현만 바꾸며 Server 결과·보상은 불변이다.
- **Dependencies**: Task 4.

## Task 6 — M1 UI 4개

- **Goal**: Home/Squad/Node/Result를 UIBuilder로 작성하고 Player Bridge에 UUID binding한다.
- **Required systems**: `.ui` + ClientOnly UI Logic + UIBuilder preview/lint.
- **UI**: Maple font + 공식 Ellinia/foothold 리소스를 사용한다. Home은 동일 조립형 avatar의 얼굴 crop과 가장자리 HUD, Squad는 전신 3명, Node는 route와 내부 replay stage, Result는 1종 보상을 표시한다. loading/content/error/submitting 상태를 둔다.
- **Done**: UIBuilder 110 entities. `map01` 자체를 공식 `101000000 Ellinia`로 가져와 MapleTile(0), Gravity 1, 208 entity/359 foothold 구성으로 교체했고, 전투 중 합성 fullscreen 배경과 가짜 지면 strip은 비활성화해 실제 맵을 그대로 노출한다. 패널 alpha는 Header 0.97, Card 0.94, Route/Reward 0.95로 통일했고 Home/Squad 텍스트와 NodeStatus 영역을 분리했다. 캐릭터와 슬라임은 `BattleGroundY=-210`에 정렬되며 HP는 각각 발밑 145/72px을 추적한다. build/runtime Error 0, 주요 6상태 스크린샷과 회귀 log를 확보했으며 최종 주관 평가는 제작자 재확인 전 🟡.
- **Dependencies**: Task 2~5.

## Task 7 — claim과 E2E

- **Goal**: FINISHED_UNCLAIMED에서 gold 100을 한 번 적용하고 CLAIMED 뒤 Home으로 돌아간다.
- **Required systems**: Resources applied operation marker, event checkpoint save.
- **Done**: 정상 1회 claim, 같은 action 재요청 무중복, 최종 snapshot/골드 positive log, Maker stop 완료.
- **Dependencies**: Task 1~6.

## Risks / cautions

- DataStorage를 combat step, OnUpdate, 짧은 timer에서 호출하지 않는다.
- PlayerData/Resource package는 README와 TDD의 stable key·generation·operation ID가 맞을 때만 통합한다.
- UI Entity에는 Server/ServerOnly/Sync를 두지 않는다.
- M1 소대원과 적은 모두 simulation NPC이며 Player avatar를 전투 unit으로 쓰지 않는다.
- native `AttackComponent → HitComponent → HitEvent`, 실제 사용자 상대, Instance Room은 Post-M1이다.
- 화면/모델/UI structured file은 해당 Builder로만 변경한다.
