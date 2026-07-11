# MSW 공식 가이드 구현 대조 감사

- 감사일: 2026-07-12
- 범위: `Docs/MapleStoryWorldsOfficialDocs`, `Docs/MapleStoryWorldsOfficialRef`, 현재 RootDesk·ui·map 구현
- 기준 맵: `map01` / MapleTile(`TileMapMode = 0`) / Gravity 1

## 결론

현재 전용 아키텍처를 범용 패키지로 교체할 필요는 없다. 8-key 원자적 저장, Player Entity 소유권, 20Hz headless 판정과 Client replay는 공식 권장사항에 부합하며 게임 계약에 더 적합하다. 실제 개선 가치가 확인된 저장 실패 처리, RPC rate limit, 타이머 예약 검사, 얼굴 초상화, 빈 UI RUID만 수정했다.

## 대조 결과

| 공식 근거 | 현재 판단 | 반영 |
|---|---|---|
| Effective DataStorage `p1073` | 필수 데이터의 불완전 로드를 허용하지 않고 저장을 차단해야 한다. 일시적 로드는 재시도하되 ResourceExhausted(1000005)는 재시도하지 않아야 한다. UserLeave 저장과 주기 저장이 필요하다. | BatchGet 완전성 검사 유지. 2초 간격 최대 3회 로드, terminal kick, 5분 dirty autosave, UserLeave 저장, OnEndPlay에서는 타이머 정리만 수행하도록 보강. |
| DataStorage credit `p1044`, `p1045`; Ref `p1250`, `p1251` | 연관 데이터는 Batch/transaction으로 다루고 호출 빈도·key 수를 통제해야 한다. | 8-key `BatchGetAndWait` + `TransactSetAndWait` 유지. partial key 결과를 실패로 처리하고 payload byte report를 남긴다. |
| RateLimitService `p1197` | `tokenRefillPerSecond`는 초당 충전량이며 사용자 입력으로 Storage까지 도달하는 RPC를 제한해야 한다. | Bridge의 Server RPC 41개를 전부 등록. 조회/전투 입력과 저장·공유 저장소 작업을 구분해 0.05~3.0 token/s로 설정. |
| 서버 검증 `p1084` | 클라이언트가 보낸 소유권·재화·진행 상태를 신뢰하면 안 된다. | 모든 Server RPC가 `senderUserId`, PlayerComponent.UserId/ProfileCode, load gate, version/action id를 서버에서 검증하는 구조 유지. |
| TargetUserSync `p1119` | 개인 데이터 동기화는 Player Entity의 component에 한정해야 한다. | Player Entity에 동적 부착되는 Bridge만 TargetUserSync를 사용하고 map-root에는 유저 Run을 두지 않는 구조 유지. |
| Server/Client entity separation Ref `p1278` | 서버는 권위 판정, 클라이언트는 표현을 담당해야 한다. | 서버 20Hz headless combat과 ClientOnly replay/animation 분리 유지. 서버 애니메이션 실행 없음. |
| AvatarGUIRenderer Ref `p1265` | `SetAvatarPartColor`로 특정 avatar part를 숨길 수 있다. | 편성 카드 초상화에서 몸·망토·상의·장갑·하의·신발·무기류를 숨겨 얼굴 중심 portrait로 보강. |
| TimerService Ref `p1256` | `SetTimer*` 반환 ID가 0이면 예약 실패이며 종료 때 clear해야 한다. | 저장 autosave/retry, M1 replay/motion/poll, 수동·자동 탐험 poll, soak/private-release probe에 예약 실패 로그를 추가하고 종료 정리를 확인. |
| Button Enable Ref `p1249`; UI hierarchy/builder | 화면에 필요하지 않은 UI는 비활성화하고 structured UI는 builder로 관리해야 한다. | 기존 ScreenCoordinator 단일 base/modal 구조 유지. 전 UI lint 수행. PopupGroup의 빈 ImageRUID 2건을 UIBuilder로 수정하고 장식선 RaycastTarget을 해제. |
| GridView Ref `p1272` | 대규모 반복 목록에는 GridView가 적합하다. | 현재 고정 소규모 카드/노드에는 도입하지 않음. 캐릭터·인벤토리 목록이 가상화가 필요한 규모가 될 때 재검토. |

## 공식 MSWPackages 검토

- PlayerData / Inventory / Resource: 현재 8-key generation gate, run lock, snapshot, idempotency 계약을 대체하지 못하므로 미도입.
- Ranking Advanced: 현재 시즌은 단순 점수 정렬이 아니라 주차 매칭·정산·연맹 상태와 결합되어 미도입.
- Toast / RecycleScrollView: 현재 활성 UI 경로에 필요하지 않으며 도입 시 surface area만 증가하므로 미도입.

## UI·구조 검사

- `M1GameUI`, Auto, Lifecycle, Management, ProductNavigation, SkillChoice, ToastGroup: lint error/warning 0.
- `PopupGroup`: 빈 ImageRUID 2건 수정 후 lint 0.
- `M2ManualDungeonUI`: 분기형 던전 그래프의 의도적 비균등 노드 배치 경고만 남김. 일괄 정렬은 경로 의미를 훼손하므로 수정하지 않음.
- `DefaultGroup/UIChat`: 플랫폼 기본 채팅의 PC reserved-zone 경고로 분류하고 사용자 게임 UI와 분리 유지.
- 사용자 `.model`은 없고 map01에도 legacy `Monster`, `MonsterAttack`, `PlayerAttack`, `UIPopup`, `UIToast` 부착 참조가 없다. 삭제는 별도 정리 작업에서 수행한다.

## Maker 검증

- Workspace refresh 성공
- Build: Info 254 / Warning 4 / Error 0
- Runtime: Error 0
- `RATE_LIMITS_READY functions=41`
- `LOAD_OK keys=8`
- `DB load=true attempt=1 autosaveTimer=4`
- `UI_READY screens=4 avatarPool=3 portraits=3`
- 운영 메뉴 open → close → open → close 반복 후 오류 0
- QA 캡처: `Archive/QA/official-guide-home-portrait.png`

## 남은 운영 검증

- ResourceExhausted·TimedOut은 Maker에서 인위적으로 발생시키지 않았다. 오류 분기와 저장 차단은 코드·durability probe로 검증했다.
- 다중 사용자 Private Release와 실제 30분 soak는 로컬 Maker 단일 사용자 테스트로 대체할 수 없으므로 release runbook에서 수행한다.
