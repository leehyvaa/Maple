# 부록 16. 제품 UI 흐름과 구현 계약

정비 카드의 `MotionContent`는 UI 파일에서 그 자식들보다 먼저 기록한다. 이관 과정에서 기존 자식 UUID를 보존한 채 경로를 옮겨도 저장 순서를 함께 보정하여, Maker가 별도의 빈 컨테이너를 생성하지 않게 한다. 카드의 그림·좌표·선택·활성 상태와 등장 연출 값은 보정하지 않는다.

작성 파일의 경로 일치만으로 카드 이관을 완료 판정하지 않는다. Maker 원본과 ItemEntity에 단일 MotionContent·직접 자식 6개·필수 컴포넌트가 함께 있고, 실제 풀 카드의 내용·선택·초상화와 정비 재진입이 정상이어야 한다. 이번 가져오기 불일치는 사용자 전체 재가져오기 뒤 추가 게임 코드 수정 없이 복구됐으며 최종 표시 카드 12장 검사를 통과했다.

교관 목록의 등급 순위는 목록을 만드는 한 호출 안에서 재사용한다. 배정 대상 대원별 사용 가능 여부는 각 칸을 그리는 기존 시점에 현재 배정 기록으로 판단하며 불필요한 전체 ID 정렬을 하지 않는다. 목록 순서·필터·선택·초상화 처리 순서·버튼 활성 상태·등장 연출은 기존 계약을 유지한다.

정비 첫 초기화는 아직 모션 준비를 거치지 않은 카드 원본·풀의 투명도 컴포넌트를 먼저 확보한다. 카드가 숨겨진 상태에서만 초기화하며 기존 등장 순서·시간은 유지한다.

추가 최적화(2026-10-08): 화면 루트 경로 조회는 현재 등록 항목에 직접 접근하며 전체 목록 사본을 만들지 않는다. 창고 장비 목록은 렌더 호출 안에서 착용자 인덱스와 이름 조회를 재사용하고 호출 간에는 보관하지 않는다. 창고 6분류의 필터 결과가 이미 선택한 정렬 규칙을 만족하면 재정렬을 생략하고, 무기는 사용하지 않는 등급 계산을 생략한다. 동률의 기존 순번까지 비교하며 순서가 달라졌으면 기존 정렬을 수행한다. 기존 레이아웃 계산 순서·횟수, 카드 순서·착용자명·E 표시·선택·등장 시간·DB 호출 수는 유지한다.

화면 전환 최적화(2026-10-08)는 기존 정비·창고의 화면 교체와 카드 등장 시간·순서를 유지한다. 공통 9분할 버튼 보정은 중복 화면 경로와 겹치는 하위 트리를 한 번만 순회하되 부모→자식 순서를 지킨다. 던전 지도는 같은 표시 상태의 노드·간선을 껐다 켜지 않고 변경분만 갱신하며, 서버 공개 목록에서 빠진 항목은 즉시 숨긴다. 전투 준비·재생의 UI 경로 조회는 유효한 엔티티 핸들을 재사용한다. 추가 로딩 연출·서버 요청·DataStorage 호출·저장 형식 변경은 없다.

## Maker 전용 시스템 UI 위치 확인

`MakerSystemOverlayUI`는 출시 화면의 친구·더보기 아이콘과 검은 반투명 패널을 재현한 장식 이미지다. 1920×1080 UI 기준 우상단 앵커·피벗 `(1,1)`, 위치 `(0,-30)`, 크기 `160×80`을 사용한다. `MakerSystemOverlayLogic`이 Maker Play에서만 활성화하며 출시 환경에서는 기본 숨김을 유지한다. 화면·맵에 종속되지 않는 독립 그룹으로, `UIPresentationOverlayOrderLogic.EnsureGlobalOrder()`가 게임 팝업·토스트·계정 정비 오버레이보다 앞에 유지한다. Button/Touch 컴포넌트는 없고 `RaycastTarget=false`, `Interactable=false`, `BlocksRaycasts=false`이므로 입력은 통과한다. 이미지 원본과 D3vBO 등록 RUID는 `SourceAssets/UI/MakerSystemOverlay/manifest.json`, UI 재생성은 `tools/msw/builders/build_maker_system_overlay_ui.cjs`에서 관리한다.

## 공유 보스 전투 배치

수동 지도에서 행동을 고르는 동안 다른 탐험대의 보스 HP·교전 상태는 진행하지 않는다. 이동·대기 등 행동 이후 다음 행동권까지 흐른 던전 틱의 결과를 다음 지도 상태에 반영한다. 던전 10틱은 내부 전투 200단계이며, 입력 대기의 실제 경과 시간과 무관하다. 직접 참가한 LIVE 보스전은 서버가 진행하고, 일반 전투 기록을 감상하거나 지도·선택 화면에서 기다리는 시간은 다른 탐험대의 보스전에 더하지 않는다.

LIVE 보스전에서는 준비 중 선택한 0.5/1/2배속을 시작 때 서버에 전달하고, 전투 중 변경도 해당 Run의 모든 보스전·탐험대·환경 시간에 함께 적용한다. 2배속의 실제 5초는 전투 시간 10초·던전 10틱이다. 이미 확정된 일반 전투 기록은 화면 재생만 바꾼다. 기존 리플레이 일시정지는 화면 감상용으로 유지하며, 서버 전체 정지는 배치·지도 입력 대기 규칙을 따른다.

플레이어의 전투 배치 중에는 해당 던전의 전투·이동·행동 게이지·폐쇄·침략 등 모든 시계가 서버에서 멈춘다. 보스는 어느 탐험대든 배치 대기에 들어간 순간부터 전투가 끝날 때까지 노드 이동이 잠긴다. 배치 화면에서 스킬 창을 열거나 시작 요청이 실패해도 준비가 유지되는 동안 정지하며, 개시 성공 후 새로 흐른 시간만 처리한다. 기존 저장 데이터에 이미 종료·이동된 보스의 준비가 남아 있으면 개시 요청 또는 복구 조회 후 `RESUME_MANUAL`로 돌아간다. 이 복구는 보유품·기여도·영수증을 보존하며, 정산·라운드 종료·이탈의 재시도가 남아 있으면 준비를 유지한다. 보스의 동일 도착 처리에서 같은 노드의 NPC 참가를 마치되 플레이어 배치 화면을 우선한다.

다른 탐험대의 대원은 현재 생존 유닛 ID별로 6개의 아바타·HP 슬롯을 배정한다. 사망 처리가 끝난 슬롯을 반환하고, 재진입이 사망 페이드보다 빠르면 죽은 대원의 표시를 정리한 뒤 재사용한다. 기존 기록의 엔티티·HP·효과 참조를 끊어 지연 사망 처리나 상태 갱신이 새 대원을 숨기지 못하게 한다. 같은 SPAWN을 중복 수신해도 슬롯을 추가 소비하지 않으며, 내 대원 3개의 배치 슬롯은 별도로 유지한다.

수동 탐험에서 일반·히든·차원 보스를 만나면 `START_MANUAL_REPLAY`의 `preparation=true` 장면으로 진입한다. 이때 내 탐험대는 전투 참가자가 아니며, 보스와 기존 참가자들의 현재 HP·위치를 정지된 미리보기로 표시한다. 내 대원 세 명만 배치할 수 있다. `전투 개시`의 `START_COMBAT`이 최종 칸을 검증한 뒤 현재 공유 전투에 합류하며, 기존 참가자의 HP·위치·RNG를 유지한다. 실제 슬롯 번호와 관계없이 내 대원은 세 개의 배치 입력을 소유하고, 다른 두 탐험대는 별도 아바타·HP 표시 풀을 사용한다. 배치 중 다른 탐험대의 서버 전투도 함께 정지한다. 개시 후 현재 장면에서 서버가 전달한 새 전투 큐만 이어 재생한다.

보스 재생 DTO는 현재 시뮬레이션 규칙 버전을 포함한다. 배치 미리보기는 LIVE 스트림이 아니며, 개시 후 LIVE 재생은 현재 공유 틱에서 시작해 서버 종료 큐를 받을 때까지 전투 과정을 표시한다. 지도에는 `보스 공략 진행`·`공략 틱 진행` 버튼을 표시하지 않는다. 실제 패배 후에는 기존 후퇴 규칙에 따라 두 연결 떨어진 노드로 우선 이동하며, 다시 공략하려면 보스 노드까지 걸어와 배치·개시를 진행한다.

지도 보스 초상화·HP·교전 배지는 살아 있는 보스의 노드 또는 바로 연결된 노드에 도착했을 때만 표시한다. 이미 발견한 보스도 멀어지면 숨긴다. 이동 연출 도중에는 출발 전에 공개된 보스 위치·외형·HP·교전 상태를 함께 유지하며, 이동 후 보스 위치를 출발 노드의 관측 범위와 섞지 않는다. 도착 후 새 상태를 반영한다. 히든·차원보스는 이전에 보였고 이전·현재 위치가 모두 도착 후 관측 범위 안에 있을 때만 초상화·HP·교전 배지를 함께 0.42초 동안 이동시킨다(`RIVAL_MOVE_DURATION_SECONDS`). 새로 발견하거나 시야 경계를 넘는 보스는 공개된 현재 노드에서만 표시하며 시야 밖 경로를 연출하지 않는다. 처치·화면 종료·재생 전환·풀 초기화 시 이동을 취소하고 원래 마커 위치를 복구한다. 처치 후 보스 초상화는 숨기며 중앙 탈출 게이트의 노드 표시는 유지한다.

지도 보스 초상화는 일반·히든·차원 보스의 실제 `monsterId`에 해당하는 `MonsterVisualData.standRuid`의 정적 썸네일이다. 기존 84×84 표시 영역은 유지하고 `ImageType.Simple`·`PreserveSpriteType.AspectOnly`로 원본 비율을 맞춘다. 공통 슬라임 이미지를 사용하지 않으며, 외형이 없으면 이전 아이콘을 지우고 숨긴다.

보스 배치 미리보기와 아직 승패가 없는 LIVE 로스터를 패배로 판단하지 않는다. 최종 END가 승리이면 예약된 패배 안내를 폐기한다. 실제 패배인 경우에만 맵 복귀 후 부상·후퇴 안내를 표시하며, LIVE 패배의 부상 정보는 복귀 시 새로 조회한 확정 결과를 사용한다. 이전 전투의 부상 결과를 다음 보스전 안내에 재사용하지 않는다.

## 문의 접수와 운영 문의함 (2026-09-20)

첨부 미리보기는 최근 2시간·500묶음의 메모리 기록 전체와 수집 범위의 교체/만료 수를 표시한다. 반복은 횟수와 기간으로 묶고 최초 발송 이후 재확인은 같은 캡처를 유지한다. 문의 상세의 클라이언트 참고 기록과 **서버 기록·계정 조회**를 구분한다. 운영 계정 조회의 검색은 '계정코드 정확히'와 '원정대명 포함' 두 모드를 버튼으로 명시 선택하며 `code:` 문법을 입력하지 않는다. 선택적 구매 ID·저장 진단은 일반 상세와 분리된 진단 경로에서만 수행한다. 서버 영수증 결과도 별도 출처/상태 행으로 표시한다.

본부 오른쪽 `SupportButton`은 `OPEN_SUPPORT`로 이동한다. 문의 버튼은 위쪽 시설 버튼과 같은 크기(현재 202×97.59712)·오른쪽 정렬을 사용하고, 글자 왼쪽에 편지지에 글을 쓰는 파란 만년필 아이콘(64×64, 원본 비율 유지)을 표시한다. `home_support_button.cjs`를 문의 화면 원본 빌더에서도 호출하여 재생성 시 유지한다. 문의 버튼 아래에 시연하기·운영 버튼을 202×97.59712의 동일 크기와 12 간격으로 나란히 배치한다. 왼쪽 시연하기는 Maker Play이면서 서버에서 운영 권한을 승인한 계정에만 표시한다. OPEN_SHOWCASE_MENU로 진입하는 메뉴에는 스킬·사운드·배경·미니게임 시연과 UI 둘러보기 다섯 항목이 있다. `SupportInquiryUI`에서 버그/오류 제보, 게임 개선 의견, 결제 및 재화, 기타 분류, 상세 내용, 선택적 발생 시점(80자/240바이트)과 대략 경과 시간 안내, 정보·게임 기록의 통합 동의(기본 해제), 자세히 보기와 전송 버튼을 제공한다. 동의 후 전송 시 진단 기록을 자동 첨부하며 사용자 화면에 원시 로그 목록은 표시하지 않는다. 운영 화면 문의 메뉴의 문의함 항목은 `OPEN_SUPPORT_INBOX`로 이동하며 문의 선택 후 기존 계정 조회로 연결한다. 문의함의 닫기·ESC·바깥 영역 닫기는 방문 기록을 통해 이전 운영관리 페이지로 복귀한다. 운영관리 권한 확인과 초기 화면 구성이 끝난 뒤 해당 페이지 상태를 복원하며, 일반 문의 작성 화면의 홈 복귀는 유지한다. 원클릭 이메일 발송이나 여러 날의 PC 로그 저장은 제공하지 않는다. 문의 번호를 유지한 재시도 및 화면 종료 후 응답 차단은 [문의 운영 문서](../Operations/Support_Inquiries.md)를 따른다.

문의는 계정당 30초 간격, 한국 시간 자정 기준 하루 10건으로 제한한다. 성공 접수 수와 마지막 접수 시각은 문의 저장소의 계정별 할당량 키에 문의·첨부와 원자 저장하며 재접속에도 유지한다. 중복 재확인은 횟수를 늘리지 않는다. 간격/일일 한도 거절은 원문을 유지하고 입력·동의·발송 잠금을 해제하며 각각 `ui.support.rate_limited`/`ui.support.daily_limited`를 표시한다. 응답 유실은 동일 문의 번호와 동결 원문을 유지한다.

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 사용자 흐름과 UI 표현 기준을 정의한다. 시각 품질 완료 여부는 실제 스크린샷과 입력 테스트로 판정한다.

## 1. UI 기술 경계

### 언어 변경 시 편집 상태 보존 (2026-09-26)

`EngravingInheritanceUILogic`, `MutationDifficultyEditUILogic`, `StarterWeaponUILogic`, `SupportInquiryUILogic`, `SkillShowcaseUILogic`, `SoundShowcaseUILogic`은 LocalPlayer의 `LOCALIZATION / LOCALE_CHANGED` 이벤트를 ClientOnly로 받아 열린 화면의 문구를 다시 그린다. 언어 변경만으로 선택·난이도 설정·문의 초안·전송 대기·수령 확인 상태를 초기화하거나 스킬 시연을 재시작하지 않는다. 정적 문구는 컴포넌트에 직접 연결된 키를 MSW가 해석한다. `LocalizedUIBindingData.csv`의 STATIC 행은 저작 색인이며 런타임 대입에서 제외하고, DYNAMIC 행만 초기 문구를 설정한다. `LocalizedUIBindingLogic`은 MSW 언어 변경을 감지해 이벤트를 발행한다. 본부 설정의 이전 언어 드롭다운은 MSW 메뉴 → 월드 언어 안내로 대체한다. 사운드 시연의 검색·선택·재생 상태도 언어 변경으로 초기화하지 않는다.

서버의 `ManualExplorationProjectionPolicyLogic.ProjectClientCombatDefeat`는 이름이 없는 대원의 `displayName`을 생략한다. 서버에서 `_PresentationCopyCatalogLogic`을 호출하지 않으며, `ManualCombatOutcomePresenterLogic.InjuryText`가 클라이언트에서 `ui.manual.projection.member_fallback`을 해석한다. 이름·부상·신규 여부의 기존 DTO 의미는 유지한다.

`MutationDifficultyPolicyLogic.BuildEnvironmentMutation`도 서버에서 번역하지 않는다. 변이 식별자와 기존 `environment.mutationDifficulty`를 유지하고, 지도 표시 및 detail render signature는 ClientOnly `ManualExplorationMapViewPolicyLogic.MutationName`으로 점수 포함 문구를 해석한다. 저장된 난이도·보상 계수는 이 표시 과정에서 변경하지 않는다.

### 전투·모션 경로 정리 (2026-09-20)

배치 전투만 현재 전투 표시를 소유한다. 구형 수평 전투 actor·HP·효과·조작 UI와 dispatcher는 제거했으며, `DamageNumberPresenterLogic`의 메이플 데미지 스킨과 `ExpeditionReplayCueSupportLogic:PlayMonsterSfx`의 리소스 음향 처리는 유지한다. 서버 결과를 재계산하지 않는다. 충돌 대기열이 마지막 피해·HP·피격·사망을 소비한 뒤 종료를 시작하고, 종료가 시작된 후 늦게 도착한 cue는 보드를 다시 갱신하지 않는다. 완료 뒤 화면 전환 타이머를 만들지 못하면 동일한 전환 함수를 즉시 실행한다.

공통 모션은 프리셋 카탈로그와 단일 실행부를 사용한다. 화면 숨김·삭제·교체·세션 종료에서는 남은 타이머와 입력 잠금을 정리한다. Reduced Motion에서는 변화 결과를 남기고 동작만 정착시킨다. 전투 분석·도감·대화창의 배경 닫기 버튼은 CanvasGroup 입력을 허용하고, `Spotlight` 정착 후에도 버튼이 있는 배경의 입력을 유지한다. 정산의 즉시 완료, 마지막 조우 전리품 통합, 성장 후 필요한 스킬 선택은 기존 흐름을 유지하며 표시를 건너뛰어도 서버 수령을 다시 요청하지 않는다.

### 이벤트 선택지 판정 안내 (2026-09-20)

자동 관전: 실시간 자동 관전은 수동과 같은 탐험일지·발자국 기록 및 노드 UI를 사용한다. 이벤트는 서버에서 자동 판정하며, 클라이언트는 선택지를 2초간 보여준 뒤 결과로 전환하고 총 5초 이상 감상 시간을 보장한다. 결과 UI는 같은 노드의 대기·다른 소대 행동 동안 유지하고 다음 노드 이동 시작 직전에 닫는다. 이동 연출 완료 후 다음 이벤트를 표시하며 채집·상자도 공용 연출을 입력 없이 재생한다. 감상 중에는 AUTO_STEP·전투 재생·최종 결산을 대기시키고, 수동 전환 요청은 감상 종료 후 처리한다. 화면 종료는 대기 연출을 취소한다. 동일 sequence 응답은 연출을 반복하지 않는다.

`ManualExplorationActivityPresenterLogic:BuildEventView`는 서버 `eventChecks.choice1/choice2`의 필요 스탯·집계 기준(최댓값/평균값/총합)·유효 스탯·권장치·기본 확률·스탯 보너스·최종 성공률을 선택 전에 표시합니다. 스탯명은 `ClientDisplaySettingsLogic:StatLabel`을 사용해 표시 설정을 따릅니다. 클라이언트에서 확률을 재계산하지 않으며, 판정 없는 선택지는 확률 안내를 붙이지 않습니다. 결과 화면은 실제 판정의 `resolution.statCheck`를 표시합니다. 일반 이벤트 26종은 `PresentationAssetData`의 `EVENT.<eventId>.ILLUSTRATION`으로 선택 전·결과 화면의 이미지를 교체합니다. 왼쪽 742×495 테마 장면을 이벤트 일러스트가 같은 크기로 채우도록 배치합니다. 오른쪽 설명 폭은 508이며 선택지 수에 따라 높이를 조정하고, 글자 크기는 22~26으로 자동 조정합니다. 이미지가 있는 일반 이벤트는 공용 이펙트를 숨기며, 소환 제단은 기존 전용 패널을 사용합니다.

**이벤트 결과 좋고 나쁨 연출 (2026-10-11)**: 결과 화면이 열리면(`ManualExplorationEventPresentationSupportLogic.SupportShowEventResultPresentation` 끝) `EventOutcomeFeedbackPresenterLogic:Play(eventResult, pendingRewardSummary)`가 결과를 읽어 느낌 연출을 재생한다. 표시 전용이며 판정·보상·저장은 바꾸지 않는다. 결과 화면을 쓰는 실시간 자동 관전에서도 같이 재생된다. 순수 분류 `Classify`의 규칙은 다음과 같다.
- **없음**: `resolution`이 없거나 `passed`·`EVENT_PASSED`(지나가기)인 경우.
- **GOLD(금빛 반짝임)**: 실제로 들어온 보상 행에 `EQUIPMENT`·`SKILL_STONE`이 있거나 `grantedItemId`가 있는 경우. 성공 여부와 관계없다. 장비 굴림 op만으로는 판단하지 않는다(굴림이 빗나가도 op는 기록되기 때문).
- **HOLY(성스러운 빛)**: 성공이고, 다음 중 하나인 경우.
  - 회복: `fullRecovery`, `PARTY_FULL_RECOVERY`, `PARTY_HEAL_MAX_HP_RATE`
  - 강화·버프: `TIMED_COMBAT_STATUS`, `NEXT_COMBAT_START_STATUS`, `RUN_MODIFIER`, 드롭률 보정, 기동력, 이동, 공개, 흔적 제거, 보물 열쇠
  - 장비가 아닌 자원·보급품을 얻은 경우
- **DAMAGE(붉은 가장자리 번쩍임)**: 실패이고 `PARTY_MAX_HP_DAMAGE_RATE`·`TARGET_MAX_HP_DAMAGE_RATE`가 적용된 경우.
- **SKULL(보라 해골)**: 실패이고 `majorFail`이거나 `TIMED_COMBAT_STATUS`·`NEXT_COMBAT_START_STATUS`·`ROLL_INJURY`·`RESOURCE_RATE_LOSS`가 적용된 경우.

선택 비용(`SUPPLY_FLAT`·`RESOURCE_FLAT`·`CONSUME_ACTION`)은 어느 쪽으로도 세지 않는다. 연출은 함께 나올 수 있다(생명의 샘: 성공 HOLY, 실패 DAMAGE+SKULL).

연출 재생 방식:
- **배치**: HOLY·GOLD·SKULL 조각은 이벤트 창 파일을 건드리지 않도록 `MotionOverlayGroup.ui`의 `EventOutcomeFx`(그림 칸 중심 (-276,-139), 입력 막지 않음)에 둔다. 빌더는 `tools/msw/builders/patch_event_outcome_fx_ui.cjs`다.
- **진행**: 1.3~1.7초 동안 재생하고, 이벤트 창(`EventRoot`)이 닫히면 즉시 정리한다.
- **DAMAGE**: 아래 저체력 붉은 화면의 `Flash`를 한 번 친다.
- **효과음**: `HEAL_BUFF`, `REWARD_ITEM_POP`, `DEBUFF_APPLY`, `COMBAT_ALLY_HIT`.
- **동작 줄이기 설정**: 회전·확대·파티클 없이 0.9초 색만 표시한다.
- **이미지**: `PresentationAssetData`의 `UI.EVENT_FEEDBACK.*` 6행이다.
- **로그**: `[VRF] DE-EVENT FEEDBACK kinds=…`, `[VRF] DE-EVENT FEEDBACK_DONE …`.
- **Maker 확인**: `tools/msw/fixtures/event_feedback_fx_client.lua`를 `Navigate("OPEN_MANUAL","")` 뒤에 실행한다.

### 광맥·일반 이벤트 테마 배경 (2026-10-05)

개발 환경 홈에는 스킬·사운드 시연 아래 `배경 시연` 버튼을 둔다. `OPEN_BACKGROUND_SHOWCASE` 경로의 독립 화면에서 5개 변형과 광맥/이벤트 구성을 비교하고 홈으로 복귀한다. 실제 배경/발판 빌더와 RUID 조회를 공유하며, 채광 동작·사건 판정·보상은 실행하지 않는다. 게시 환경에서는 진입을 차단한다. 홈의 기존 미니게임 시연 버튼은 같은 줄 오른쪽에 둔다.

광맥·소대 접근·일반 이벤트는 5테마·5변형(FOREST/LAVA/CANYON/SNOW_FOREST/RUINS)을 사용한다. 원본은 두 프레젠테이션 CSV의 UI.SCENE_<variant>.<slot> 35키이며 배치는 tools/msw/builders/patch_manual_activity_landscapes.cjs가 소유한다. 숲·용암·설원 A의 기존 이미지·좌표·크기를 유지하고 설원 B를 시연 탭·실제 장면·카탈로그에서 제거했다. SNOW/GLACIER는 광맥·소대 접근·일반 이벤트 모두 SNOW_FOREST를 선택한다. 협곡은 양쪽 황갈색 암벽 사이의 하늘 공간과 오른쪽 목재 계단·밧줄·해골로 구성한다. 유적은 중앙 회녹색 성채의 전면·탑·층별 돌 띠, 양옆 바위 돌출부, 왼쪽 돌계단·목재 지지대, 오른쪽 아치로 구성한다. 협곡·유적의 8열×4줄 돌무더기 바닥을 제거하고 평평한 윗면 SURFACE 12개와 연속 암반 FLOOR 11개로 교체했다. 암반의 투명 측면은 개별 마스크로 잘라 접합부의 빈틈을 없애고 반전 경계를 맞춘다. 실제 원본 sprite는 투명 마스크 아래 Artwork이며 ApplyLandscapeSprite가 Ground 자식 이름의 슬롯을 읽어 FLOOR/SURFACE를 각각 조회한다. 지면은 장식보다 앞에서 그리며 광맥 y=-310·소대 y=-120과 이벤트/제단 숨김·복원 규칙을 유지한다. 발판은 UI 장식이며 물리 Foothold가 아니다. RUID·출처·현재 검증 범위는 [적용 문서](../plan/Battle_Mining_Background_RUID_Catalog_20261005.md)를 따른다.

### 아이템 등급 하단 띠 (2026-09-15)

창고 상세 설명의 단일 아이템 아이콘에는 등급 하단 띠를 표시하지 않는다. 장비 카드의 장착자 이름은 숨기고, 어느 캐릭터에게든 장착된 장비는 우측 상단에 기존 초록색 E 배지를 표시한다. 장비 상세에는 아이콘 아래·스탯 위에 장착 : 캐릭터이름을 중앙 정렬로 표시하며, 미장착 장비에서는 숨기고 스탯 영역을 원래 높이로 복원한다. 장비 선택창도 같은 E 배지를 사용한다. 두 화면의 E 배지는 우측 상단 기준 위치 (4, 4), 크기 32×24px로 배치하여 카드 모서리 바깥으로 4px 걸치게 한다.

등급 하단 띠는 여러 아이템을 나열하는 그리드에서만 표시한다. 대상은 창고 장비·성장 아이템 목록, 장비 선택창, 탐험 가방, 마법 각인 장비·주문서 선택 그리드, 우편의 실제 아이템 첨부 그리드, 보상 요약 아이콘 그리드다. 상점 전체·상세 패널·툴팁·구매 확인·장착 슬롯·단일 보상 행·드래그·드롭 연출·이름 변경권 단일 표시는 테두리를 만들지 않는다. `item_grade_frame_policy.cjs`는 5개 UI의 15개 그리드 원본 셀에만 `GradeFrame`을 생성하고 구형 단일 아이콘 GradeSlot과 LineGUIRenderer를 제거한다. 등급 띠는 셀의 좌우에 2 UI 픽셀·아래쪽에 5 UI 픽셀 여백을 두고 셀 높이의 약 15.33%(정수 픽셀 반올림)를 차지하는 하단 띠다. 이전 6 UI 픽셀 여백에서 1 UI 픽셀 아래로 내리며 아래 두 모서리는 반지름 6 UI 픽셀(띠 높이의 절반 이하)의 곡선과 1픽셀 투명도 보정으로 매끄럽게 처리한다. 위쪽 윤곽은 수평이다. 아래 ⅓은 등급색·알파 0.96을 유지하고, 위 ⅔는 기존 smoothstep 잔여 투명도를 제곱하여 중간 부분을 더 흐릿하게 처리하며 최대 70% 흰색 쪽으로 밝아진다. 맨 위 행은 완전히 투명하며 위쪽·좌우 외곽 테두리는 없다. 2026-09-15 커밋 62b675e6의 색·그라데이션을 가져오되 과거 다각형 윤곽은 사용하지 않는다. 렌더 캔버스는 UI 픽셀당 한 픽셀(축별 최대 256픽셀)이고 같은 등급·크기는 다시 그리지 않는다. 비활성 템플릿에 중첩 도형 자식이 누락되는 문제를 피하도록 렌더러를 테두리 엔티티에 직접 붙인다. 창고 MotionContent에서는 아이콘보다 앞·레벨/E/수량 배지보다 뒤에 표시한다. 아이콘의 원본 크기 맞춤과 분리하여 그리드 셀 크기를 따른다. 입력은 CanvasGroup.BlocksRaycasts=false로 통과시키며 원본 아이콘 색·선택 배경·배지 위치는 유지한다. 빈 셀·아이템 없는 서비스·우편 화폐와 알 수 없는 첨부는 숨긴다. 소모품·재료·스킬석 상세 패널은 왼쪽 목록 패널과 세로 중심 -105·높이 760 UI 픽셀을 공유한다. 제목·아이콘·설명은 상단을 기준으로, 사용 버튼은 하단 16 UI 픽셀 여백을 기준으로 배치한다. 사용 버튼은 ImageType.Sliced를 유지하며 SlicedButtonPresentationLogic이 내부 높이를 최소 156 UI 단위로 확보하고 역배율로 표시 크기를 유지한다. 글꼴 크기·패딩·자식 아이콘도 보정하여 모서리와 중앙 광택이 짧은 높이에 압축되지 않게 한다. `warehouse_detail_layout.cjs`가 UI 재생성에 적용하고 `ApplyGrowthItemDetailCard`도 목록 높이를 따라 정렬한다. 등급 팔레트는 HTML 카탈로그와 같은 일반 회색 #727272, 희귀 청록 #26986A, 영웅 파랑 #347ECC, 전설 보라 #904ECB, 궁극 금색 #C69B2E다. 장비의 공개 템플릿 레벨·스킬석의 스킬 등급·성장 아이템 visualGrade로 해석하며 서버 게임 수치와 거래는 바꾸지 않는다.

| 표시 등급 | 장비 레벨 | 색상 |
|---|---|---|
| COMMON 일반 | 1~2 | 회색 `#727272` |
| RARE 희귀 | 3~4 | 청록 `#26986A` |
| EPIC 영웅 | 5~6 | 파랑 `#347ECC` |
| LEGENDARY 전설 | 7~8 | 보라 `#904ECB` |
| ULTIMATE 궁극 | 9~10 | 금색 `#C69B2E` |

스킬석은 `SkillDefinitionCatalogLogic`의 해당 스킬 등급을 사용하며 숙련도·캐릭터 레벨로 색을 바꾸지 않는다. 레벨 없는 아이템은 `GrowthItemCatalogData.visualGrade`와 배정 근거 `visualGradeReason`을 사용한다.

| 아이템 | 표시 등급 | 근거 |
|---|---|---|
| 하급/중급/상급 마나석 | 일반/희귀/영웅 | 마나석 전용 3단계 |
| 하급 광석 / 중급 광석 / 상급 광석 | 일반 / 영웅 / 전설 | 채광 75%/25% 분배 및 기초/중후반/고급 시설 용도 |
| 하급/중급/상급 던전 정수 | 일반/영웅/전설 | 해당 던전 장비 획득 구간·승급 단계 |
| 숨겨진 봉인의 파편·슬라임 젤 | 표시 제외 | 미사용 재료 폐지; 드롭·정산 지급 중단, 보유분은 복구용 기록으로 보관 |
| 테마별 채집 재료 5종 | 희귀 | 특정 테마 이벤트 획득; 테마별 등급 차이 없음 |
| 숨겨진 보스 봉인 파편 | 궁극 | 숨겨진 보스 전용 재료 |
| 구형 스킬 파편 | 표시 제외 | 기존 하급·중급·상급 1개당 숙련의 돌 2·4·8개로 전환 |
| 숙련의 돌 | 영웅 | 단일 티어 스킬 성장 아이템 |
| 기존 하급/중급/상급·특정 옵션 각인 주문서 | 목록에서 숨김 | 보유 수량은 혼돈 주문서로 1:1 이관 |
| 혼돈의 마법각인 주문서, 정제석 | 전설 | 각인 부여 주문서는 혼돈 한 종류; 정제석은 별도 유지 |
| 차원 결정 파편 / 차원 결정 | 영웅 / 궁극 | 침략 몬스터 5% 드롭, 100개 교환·침략 보스 완성 재화 |
| 원정대 이름 변경권 | 희귀 | 던전 레벨 없는 기능성 소비 아이템 |

표시 등급은 현재 화면·획득 던전에 따라 변하지 않는다. 드롭 확률·성능·판매가·기존 콘텐츠 분류는 각각 기존 데이터를 따른다. 마나석 영구 창고 행을 재생성하지 않는다.

### 공통 기술 규칙

- 로딩 Rail은 장식 이미지의 가로 확대 대신 공통 단색 배경 스프라이트와 Sliced 렌더링을 사용한다. 타원처럼 늘어나는 장식 외곽선을 제거한다.
- `IllustratedLoadingLogic.TickStartupWarmup`은 STARTUP에서 L 본문 13개 루트의 이미지 RUID를 중복 제거하여 프레임당 최대 64개 엔티티씩 수집하고 비동기 준비한다. 현재 스냅샷의 대원 외형도 공통 캐시로 준비한다. 준비 완료를 초기 로딩 해제 조건에 포함한다. PreloadAsync가 지원하지 않는 기존 렌더러 리소스 4종은 엔진 로딩을 유지한다. 탐험 대원 선택은 `TickDispatchCardWarmup`으로 첫 뷰포트와 버퍼 행의 실제 카드 풀을 프레임당 한 장씩 생성하고 외형을 적용한 뒤 로딩을 해제한다. 서버 응답과 이후 목록 데이터는 진입 때 갱신한다.
- 안정된 화면에서는 본문 재귀 배치를 반복하지 않는다. `UILargeScreenLayoutLogic`이 뷰포트·화면 소유자·창 geometry 변경을 확인하고, 화면 전환 및 정비·창고·외모 렌더 완료의 명시적 준비 호출에서 배치한다. `UISafeContentLayoutLogic`의 별도 갱신 타이머는 제거한다. `GraphHost` 크기까지만 공통 보정하고 그 아래 노드·간선·카메라 이동 레이어는 지도 프레젠터만 배치한다.
- 전환 중 `TransitionRetainedRoot`에 속한 화면은 창·본문 배치와 원본 geometry 재측정을 모두 건너뛴다. 9분할 보정만 유지한 채 본문을 다시 측정하여 버튼 폭·간격이 누적 확대되는 경로를 금지한다. 같은 루트로 재진입하는 전환은 유지 소유권을 먼저 해제하고 최종 배치한다. 중첩된 9분할 컨트롤은 자식 보정부터 복원하여 부모의 자식 배율·오프셋 보정이 남지 않게 한다.

- 상점 등 `HeaderBar`는 Safe Area 전체 폭을 사용한다. L 화면의 기본 뒤로가기와 홈 버튼은 본문 폭과 독립적으로 Safe Area 좌상단에 배치한다. L 제목은 상점 기준 `Maple / Bold / 44`로 통일하고 Safe Area 상단 중앙에 배치한다. 부모의 비균등 배율을 상쇄하여 화면별 글자 크기·비율이 같도록 한다. 재화·편성 단계·대원 수·리그 보조 정보는 제목과 분리된 우측 영역에 둔다. 외모 변경은 `AppearanceLayout/Surface/Header/Title`, 편성·결과는 `Header/Title`을 사용하며, 탐험 중 숨겨진 제목의 표시 정책은 유지한다.
- 스카우트는 바깥 파란 제목 바 중앙에 `스카우트본부`를, 본문 카드 안에 `스카우트 본부 · 대원 탐색` 제목을 표시한다. 시설 갱신의 제목 작성은 `OpenMode`를 따르며 스카우트에 치료소 제목을 쓰지 않는다.
- 본부 상단 오른쪽 아이콘 묶음은 왼쪽부터 이벤트 → 우편함 → 설정다. 각 버튼은 88×88, 간격 40 UI 단위이며 설정 오른쪽 끝은 Safe Area 우측 24 UI 단위 안쪽에 맞춘다. 우편함은 본문 가로 확대 대상에서 제외한다.
- 로딩 하단은 `UIViewportLayoutLogic.FitLoadingChrome`이 전체 화면(PC)/안전 영역(모바일) 폭·부모 배율에 맞춰 준비한다. Bar/BarTrack 폭은 안전 영역에서 좌우 48 UI 단위를 제외한 값이다. 안전 영역 하단 +24를 기준으로 바 중심 +50, 안내·퍼센트 +145, 팁 +102(각 값에 공통 배율 적용)에 배치한다. 바 이미지의 투명 여백은 안전 영역 밖으로 나갈 수 있으며 실제 발광 띠는 하단에 둔다. 검은 Rail은 높이 210, 중심 +65로 얇게 유지한다. `IllustratedLoadingLogic.SetProgress`는 크기를 1740으로 복원하지 않고 FillAmount를 갱신한다.
- 이름·마크 편집창은 `ExpeditionProfileUILogic.Open`에서 실제 형제 순서를 Dim=1, Window=2로 맞춘 뒤 표시한다. Dim은 배경만 어둡게 하며 편집창 위를 덮지 않는다. 원정대 이름·마크 저장 성공은 첫 설정과 이후 변경 모두 저장 완료 토스트 없이 홈으로 복귀한다. 프로필 조회·저장/에너지 구매의 무응답은 확인 버튼을 다시 열고 원래 ID와 입력으로 재확인한다. 미확정 유료 요청은 닫기/재진입에도 유지하며 자동 구매하지 않는다. 콘텐츠별 조회 상한·오류 복귀는 [Architecture_Guide](../Architecture_Guide.md)의 무응답 복구 계약을 따른다.
- 수동 탐험 종료는 성공·포기·보급 고갈·패퇴 모두 `SHOW_MANUAL_SETTLEMENT`의 현대 정산 리포트에서 기존 claim을 자동 요청한다. 지급 확정 후 필요한 리그 결산·성장 선택을 거쳐 복귀하며, 구형 RESULT나 두 번째 완료 페이지를 열지 않는다.
- 탐험 대원 목록의 `MemberScroll`은 공통 재귀 가로 보정에서 셀 하위 트리를 제외한다. `RecycleScrollView`가 카드 원본 크기·좌표를 소유하고, 보정은 뷰포트 폭과 열 수만 갱신한다. 멤버 생성 전에 배치를 준비하고 카드 Cascade는 재생하지 않는다. 외형 리소스의 표시 시점 비동기 로딩은 기존 정책을 유지한다.

- 배치 시점: 최초 일러스트 로딩 중 해상도와 Safe Area를 기준으로 L 화면 배치를 사전 계산한다. 화면별 초기화 후 창 배율·본문 가로 배치를 동기적으로 준비한 뒤 페이드를 시작한다. 정비 데이터 갱신·창고 레이아웃 변경도 처리 완료 전에 최종 배치를 적용한다. 기종명별 프리셋 교체 방식이 아니다.

- L 콘텐츠 배치: `UISafeContentLayoutLogic`이 본부·정비/창고·파견·상점·이적시장·치료소·리그 화면·편성·결과·탐험/재생·외형 변경의 본문 폭을 Safe Area 좌우 24 UI 단위 여백에 맞춘다. 기존 세로 배치와 글자·캐릭터 배율을 유지하고 패널/텍스트 영역 너비와 가로 간격을 조정한다. GridView는 카드 크기를 유지하면서 가용 폭에 맞춰 열 수를 계산한다. 지연 렌더와 재진입 시 누적 확대를 방지한다. SCOUT는 LIFECYCLE의 L 본문 배치를 그대로 쓰고, 공유 루트 전체를 M으로 바꾸는 CHARACTER_META는 본문 배치를 복원하지만, 목록 위에 얹는 MEMBER_DETAIL은 MANAGEMENT의 L 배치를 유지한다. 대원 상세를 열고 닫거나 상세 탭을 바꿔도 뒤의 목록 폭·카드 열 수·부모 배율은 바꾸지 않으며 상세 패널만 1720×900 M 크기로 표시한다.

- 팝업 Dim은 Safe Area 바깥까지 넉넉히 덮도록 중앙 고정 앵커의 7680×4320 UI 단위로 설정한다. 공용 경고창·확인창·스카우트·임무/업적 등의 Dim에 동일하게 적용하며 창 크기, 투명도, 클릭 이벤트 연결은 유지한다. L 화면에서 기존 Dim을 비활성화하는 규칙은 그대로 유지한다.

- 전체 화면 stretch 엔티티는 `RectSize`를 부모 저작 크기와 같게 저작한다(1920×1080 부모의 전체 stretch 자식은 1920×1080, 오프셋 0). Maker는 로드 시 stretch 축을 `부모 실제 크기 + (RectSize − 부모 저작 크기)`로 풀기 때문에, 빌더 기본값 100×100이 남으면 오프셋 910/490의 100×100 상자로 줄어든다(2026-10-09 실측: DialogUI·GMMessageBannerUI·FeatureIntroCardUI 루트와 SafeArea, GM 문구, 전투 ThemeLighting을 수정). 화면 덮개 Dim·로딩/제출 덮개는 중앙 고정 7680×4320이다. 공지 띠(`MotionOverlayGroup/Banner`)는 가로 stretch로 실제 화면 폭을 따른다.
- 1920×1080 고정 무대(원정 전투 보드 `PlacementBoardRoot`, 영입 연출 `RecruitRevealUI/ScreenRoot`)는 16:9보다 좁은 화면에서 `UIViewportLayoutLogic:FitStage`로 min(1, 안전 폭/1920, 안전 높이/1080) 균일 배율만 적용해 가장자리 버튼(건너뛰기 등)이 화면 안에 남게 한다. 원정 배경 `ExpeditionPresentationUI/Backdrop`은 NODE 진입 때 `CoverScreen`으로 노치 띠까지 덮는다. 허브 테마 런타임 행(`HubThemeLogic.ApplyShared`)은 stretch 축의 RectSize를 덮어쓰지 않는다.

- `.ui`는 UIBuilder로만 생성·수정한다.
- UI를 만지는 method는 ClientOnly다.
- UI는 DataStorage를 직접 읽지 않고 Local Player의 Bridge를 호출한다.
- 서버는 UI Entity를 참조하지 않는다.
- `UIPresentationEventBusLogic`은 마지막 `REQUEST_RESULT`의 action·JSON 문자열이 같은 동안 바깥 봉투를 한 번 해석해 재사용한다. 구독자는 중첩 필드까지 분리된 복사본을 받고 `clientActionId`·`requestContext` 검증을 계속 수행한다. 통합 스냅샷의 내부 `payloadJson`도 Bridge가 해석·병합한 결과 한 건을 문자열과 함께 보관한다. 같은 문자열을 읽는 구독자에게는 독립된 깊은 복사본을 제공해 반복 JSON 해석을 피한다. 새로운 스냅샷이 오면 교체하며 기존 요청 소유권·캐시 유효기간은 유지한다. 두 캐시는 클라이언트 `OnEndPlay`에서 해제한다.
- 기준 해상도는 1920×1080 중앙 원점이며 모바일 터치 대상은 최소 88×88 px이다.
- handler와 timer는 저장하고 **`OnEndPlay`에서만** 해제한다. 화면 라우팅마다 호출되는 세션 리셋
  (`ResetSession`)은 일시 상태(선택·필터·스크롤·타이머)만 초기화하고 `ButtonClickEvent` 구독은
  건드리지 않는다 — 섞으면 라우팅 1회로 버튼이 조용히 무반응이 된다
  ([아키텍처 가이드](../Architecture_Guide.md) §9.3).
- L은 좌상단 뒤로가기, M은 우상단 X를 표시한다. S는 닫기·뒤로가기 버튼을 표시하지 않는다. M·S의 어두운 바깥 영역은 해당 창의 닫기와 같은 처리를 실행한다.
- 배경과 같은 색의 글자, 잘린 문장, 겹치는 닫기 버튼을 허용하지 않는다.

## 2. 최초 화면: 원정대 운영실

게임 진입 후 별도 타이틀 메뉴 대신 원정대 운영실을 연다. 메인 버튼은 한 기능을 한 이름으로 표시한다.

| 버튼 | 이동 |
|---|---|
| 정비하기 | 원정대 관리 |
| 탐험하기 | 정규 소대 1개 현황 |
| 이적시장 | 캐릭터 매물과 입찰 |
| 우편함 | 받은 알림 |
| 상점 | 차원 결정 충전·차원 결정 상점·원정대 보급 상품과 보유 편의 아이템 |
| 연맹 | 연맹 화면 |
| 시즌 | 시즌 화면 |
| 치료소 | 5개 치료 슬롯·대원 선택·치료소 강화 |
| 탐험 기록 | 던전 선택 단계 좌측 하단에서 최근 정산 기록 열기. 대원 선택 단계에서는 숨김 |

탐험 기록 화면(`HeadquartersUI` `REPORT`)은 카드(`SummaryCard`·`DetailCard`·`ListCard`)를 먼저 그리고 요약 본문(`Body`)·쪽 표시를 그 위에 그린다. 이전에는 `SummaryCard`가 `Body`보다 뒤 순서라 상단 요약이 빈 카드로 보였다(2026-10-03, `patch_run_history_report_order.cjs`). 상세 스크롤 막대는 두께 8의 반투명 남색 손잡이다. `REPORT` 패널은 1488×952(중심 y −61)로 허브 헤더 바로 아래부터 화면 하단 28 위까지 채운다. 공용 `ContentRoot`(798, 세로 맞춤 고정) 높이만 쓰던 이전에는 화면 하단 144가 비었다. 상단 제목·요약은 화면 위치를 유지하고, 목록 카드(350×732)·상세 카드(1070×542)가 늘어난 높이를 쓰며, 6개 기록 행은 108 높이·120 간격, 쪽 표시와 이전/다음은 y −418이다(`patch_run_history_fill_height.cjs`). 선택한 기록 행은 `> ` 표시와 함께 노란 선택 버튼 파츠(남색 글씨), 나머지는 청색 안전 버튼이다(`RunHistoryPresenterLogic.Render`, 2026-10-03). 운영실 공용 로딩 회전 아이콘(`ScreenRoot/Window/LoadingSpinner`)은 `HeadquartersNavigationSupportLogic.SetState`에서도 `LOADING`일 때만 켠다. 이전에는 진입 시점 상태로만 정해져, 로딩 중 진입한 탐험 기록 등은 내용 표시 후에도 오른쪽 아래에서 계속 돌았다(2026-10-03).

`대원 / 성장·장비`처럼 기능 설명을 여러 줄로 나열하지 않는다. 개발용 저장 상태, 수동 snapshot 게시, 글로벌 시즌 초기화 같은 제어는 일반 사용자 메뉴에 노출하지 않는다.

운영실 `.ui` UUID와 공개 버튼 콜백은 `HeadquartersUILogic` facade가 유지한다. 내부 화면 전환·상태·히스토리는 `HeadquartersNavigationSupportLogic`, 언어·오디오·감소 모션 설정은 `HeadquartersSettingsSupportLogic`, 버튼 수명은 `HeadquartersLifecycleSupportLogic`, 챔피언십 상태 문구는 `HeadquartersChampionsPresenterLogic`, HOME 리그 순위표는 `HeadquartersLeaguePresenterLogic`이 소유한다. 감소 모션은 `Resources.displaySettings`에 저장하고 `audioSettings`에 섞지 않는다.

챔피언십은 최초 조회 때 자신의 등록 트랙을 선택한다. 다른 트랙을 열람할 수 있지만 그 탭에서 자신의 매칭·제출을 실행하지 않는다. 매칭 대기 중에는 재매칭, 제출 완료·준비시간 만료 뒤에는 라운드 제출을 비활성화하며 요청 처리 중에도 실행 버튼을 잠근다. 고정 등록 명단의 예비 대원은 원본 대원의 은퇴 이후에도 교체 후보로 남고, 중상 대원은 명단에 표시하며 출전 시도 시 안내한다. 게시 환경에서 숨기는 개발용 상태 문구와 별개로 명령 실패·직접 조회 실패는 알림 팝업으로 안내하고, 백그라운드 조회 실패는 팝업을 반복하지 않는다. 경기 없는 상태도 단계 마감·다음 대회 시작 경계에서 자동 갱신한다. 기존 프론트 출시 차단은 유지한다.

챔피언십 화면 배치(2026-10-02 플레이테스트 "버튼 위치 이상", `patch_champions_layout.cjs`): `ContentRoot/CHAMPIONS` 루트는 콘텐츠 영역 전체(1872×798)를 채운다. 이전에는 stretch 오프셋 694/349가 남아 484×100 띠가 되어 제목·본문이 화면 중앙으로 내려오고 3×3 명단(행 간격 64, 높이 88)이 전략 버튼과 겹쳤다. 위에서부터 남색 상태 문구(6줄, 제목은 허브 헤더와 중복이라 숨김), 왼쪽 리그 A/B 탭·오른쪽 `대회 현황`, 왼쪽 `출전 명단 · 1~3번이 이번 라운드에 출전` 패널(3×3, `GetChampionsRosterButtons` 복제 좌표 x −590/−370/−150, y −30/−140/−250)과 오른쪽 `전략 선택` 패널(보스·몬스터·보물 / 균형·파티·적극 파밍 / 사냥·회피·협력 토큰), 맨 아래 `명단 제출`(노란 accent)·`매칭 시작`·`라운드 제출` 순이다. 가로 값은 대형 화면 가로 확장(PC 약 1.26배) 전 기준이다. 2026-10-03: 탐험 기록과 같이 섹션 자체 패널(`ThemePanel`, 1488×952, 중심 y −61)이 헤더 바로 아래부터 화면 하단 근처까지 채우고, 상태 문구(1400×230, 24), 탭 y 120, 두 패널(700×400, 중심 y −125, 제목 y 41, 행 간격 110), 탭·명단·전략 버튼 높이 88(터치 최소), 실행 버튼 y −420으로 펼쳤다. 선택한 리그 탭과 현재 전략(보스·몬스터·보물·균형·파티)은 자동 탐험 지침과 같은 노란 선택 버튼 파츠(남색 글씨)로 표시한다(`HeadquartersChampionsPresenterLogic.ApplyChoiceStyle`). 하위 화면 왼쪽 위 홈 버튼(`ScreenRoot/Window/DismissHomeButton`)은 빈 짙은 사각형이던 레거시 스킨 대신 `button-square` + `icon-home`이다.

연맹 본부·소셜 홀 배치(2026-10-03, `patch_alliance_layout.cjs`): `ContentRoot/ALLIANCE`·`ALLIANCE_SOCIAL` 루트도 챔피언십 수정 전과 같은 stretch 오프셋 694/349(가운데 100×100)가 남아, 위쪽 기준인 제목·상태 문구가 버튼 격자 뒤에 크림색으로 깔려 밝은 패널에서 보이지 않았고 화면 위쪽은 비어 있었다. 두 루트를 콘텐츠 영역 전체로 채우고 챔피언십과 같은 952 높이 섹션 패널(`ThemePanel`)을 깔며, 제목은 허브 헤더와 중복이라 숨기고 상태 문구는 남색 24로 둔다. 연맹 본부는 상태 문구 → 연합 ID 입력(`HeadquartersAlliancePresenterLogic.EnsureAllianceInput`이 채팅 입력을 복제해 가운데 기준 (0,140)에 둔다. 복제 원본의 왼쪽 아래 기준을 가운데로 바꾼다) → 4×2 실행 버튼(y 0/−120)·대항전 2개(y −240) → `연맹 소셜 홀`(y −380) 순이다. 소셜 홀의 채팅·상징 패널은 700×560(x ±370, 중심 y −110)이다. 이전 760 폭·x ±405는 설계 폭 반(744)을 넘어 가로 확장 뒤 화면 양끝 밖으로 나갔다. 상징 버튼은 300 폭·x ±165다. 소속 연맹이 없어 소셜 조회 요청을 보내지 않으면 `RefreshAllianceSocial`이 상태를 `EMPTY`로 바꾼다. 이전에는 진입 시 `LOADING`이 그대로 남아 상단 `불러오는 중`과 오른쪽 아래 로딩 아이콘이 계속 돌았다. 본부 하위 화면(챔피언십·연맹·기록)의 왼쪽 위 뒤로 가기(`ScreenRoot/Window/CloseButton`)는 다른 화면과 같은 `button-square` + `icon-back`(52×52) 스프라이트를 쓴다. 이전의 Polygon `BackArrow`는 이 월드에서 그려지지 않아 빈 사각형으로 보였으므로 끈다(`patch_hub_back_button.cjs`).

설정 하단의 **문의용 계정 코드**는 로컬 플레이어의 MSW `PlayerComponent.ProfileCode`를 표시한다. `코드 선택` 버튼은 네이티브 입력란을 활성화하고 PC의 Ctrl+A/C 복사 방법을 안내한다. 자동 클립보드 복사 성공을 표시하지 않는다. 입력 종료 시 플랫폼 원본으로 복원하며 DB 저장·식별자 변경은 발생하지 않는다. 관련 문구는 `LocaleCoreExperienceData`의 `ui.settings.016`~`.019`, 재적용 빌더는 `tools/msw/builders/patch_settings_account_code_ui.cjs`다.

2026-09-06 HOME 배치는 `Docs/plan/UIUX_Layout_Draft_v2_example.html`의 07 본부를 기준으로 기존 남색 패널·시설 버튼 디자인을 유지한다. 1920×1080 기준 리그 패널(264,176 / 1000×664)과 시설 패널(1288,176 / 392×768)을 상단으로 올린다. HOME에는 뒤로가기·닫기 버튼을 표시하지 않고 우측 상단에 이벤트·우편·설정 아이콘(각 88×88)을 왼쪽부터 순서대로 둔다. 오른쪽 시설 버튼은 176×88의 2열이며, 시설 버튼 아래에는 운영 버튼을 두고, 이벤트는 헤더로, 목표(임무/업적)는 하단으로 옮긴다. 현재 하단은 정비하기·탐험하기·이적시장·상점·스카우트·임무 버튼 6개다. 임무는 이전 우편함의 234×120 타일 모양을 유지하며 기존 임무/업적 화면을 연다. 상단 헤더에는 메소·에너지·차원결정의 아이콘과 독립된 수량 텍스트(`ResourceHudText`/`EnergyHudText`/`DimensionCrystalHudText`)를 둔다. 기존 엔티티 UUID와 콜백은 유지하며 차원결정 아이콘과 독립 수량 텍스트를 추가한다. 레거시 본부 빌더를 다시 실행한 경우 `node tools/msw/builders/patch_headquarters_layout_v2.cjs`로 이 배치를 재적용한다.

2026-09-07 L등급 화면 크기 적용: `Docs/plan/UIUX_Layout_Draft_v2_example.html`의 L 행 중 우편함을 M등급으로 조정한 11개 UI(HeadquartersUI, ExpeditionMaintenanceUI, ExpeditionDispatchUI, ManualExplorationUI, LeagueEntryUI, LeagueMatchSettlementUI, LeagueStandingsTransitionUI, FacilityManagementUI, QuestAchievementUI, LiveOpsEventBoardUI, ExpeditionPresentationUI)에 배경 표시 크기 2048×1152를 적용한다. 기존 Window 로컬 RectSize·자식 좌표·버튼·텍스트·UUID·계층은 보존하고, Window를 중앙으로 정렬한 뒤 UIScale과 직렬화 Scale을 동일하게 (1920/기존 폭, 1080/기존 높이, 1)로 내부 표시 영역을 1920×1080에 맞춘다. 배경 SpriteGUIRendererComponent.LocalScale은 양축 16/15로 설정한다. 가로·세로 확대율은 각각 계산하므로 기존 창 종횡비가 16:9가 아니면 내부 요소도 축별로 확대된다. HeadquartersUI는 기존 1920×1080 배치를 그대로 유지한다. MailboxUI·QuestAchievementUI·LiveOpsEventBoardUI의 ScreenRoot/Dim/SafeArea는 여백 0의 전체 Stretch로 교정했다. ExpeditionPresentationUI는 MainWindow에 같은 규칙을 적용하며 Backdrop/Forest/SceneBackdrop 배경도 확장한다. 이 11개 화면에는 계획서의 버튼 재편·탭 이동·색상 변경을 적용하지 않았다. 위 HOME 배치 및 다른 화면의 수치는 로컬 디자인 좌표이며, 기존 빌더로 UI를 재생성할 경우 이 확대 배율과 중앙 정렬도 보존·재적용해야 한다. 상점·이적시장은 아래 2026-09-12 예외가 현재 계약이다. ManualExplorationUI는 2026-09-15 탐험 HUD 배치에 따라 Window 1920×1080·UIScale 1과 새 자식 좌표를 사용한다.

2026-09-12 상점·이적시장 L 배치 예외: `ShopUI`·`TransferMarketUI`는 위의 기존 창 확대 방식을 대체하고 HOME 기준의 청회색 프레임·밝은 내부 표면을 사용한다. ScreenRoot/Window는 여백 0 Stretch, UIScale·Scale·배경 LocalScale은 1이며 중앙 1440px 영역에 내용을 배치한다. 헤더 128px·하단 상태 영역 120px를 분리한다. 뒤로가기 버튼은 헤더의 좌상단에 88×88 클릭 영역과 `<` 문양으로 표시한다. 상점 상품 카드·구매 확인·재화 아이콘은 중앙 피벗과 `PreserveSprite=None`, `LocalPosition=(0,0)`을 사용해 원본 이미지 피벗 때문에 슬롯 밖으로 밀리지 않게 한다. `tools/msw/builders/patch_shop_market_layout_v2.cjs`가 배치를 소유하며 두 기존 화면 빌더의 마지막에도 호출한다.

M등급 예외: 이벤트(`LiveOpsEventBoardUI`)·설정(`HeadquartersUI/SettingsRoot`)·임무(`QuestAchievementUI`)·우편함(`MailboxUI`)은 중앙 1720×900으로 표시하며 배경 LocalScale은 1이다. 기존 내부 계층·좌표를 보존하고 창 UIScale로 비례 조정한다. 우편함 ScreenRoot/Dim/SafeArea의 전체 Stretch는 유지한다. 스카우트(`FacilityManagementUI`의 `SCOUT` 모드)는 치료소와 같은 L 전체화면이다. `SetOpenMode`는 두 모드 모두 1920×1080을 적용하고, 공용 시설 헤더(좌상단 뒤로가기·홈, 중앙 제목, 우측 시설 포인트) 아래에 `ScoutFocusPanel`을 치료소 카드와 같은 1480×660 영역으로 둔다. 카드 안은 `스카우트 본부 Lv.N` 제목·티켓 요약·확률 안내·슬롯 카드 3개(430×320)·하단 행(성장 선호/동기화 상태/업그레이드)이며 `patch_scout_fullscreen_blue_soft.cjs`가 배치한다. 빈 슬롯은 대원 아이콘과 `대기 중`을 숨기고 `새 대원을 탐색할 수 있습니다.`를 y −12(기존 −36보다 24 위)에 표시한다. [스카우트 보내기]는 스카우트권 아이콘·1장 소모 안내와 예/아니오 확인 팝업을 연다. 탐색 중에는 대원 아이콘·`대원을 탐색중입니다.`·남은 시간을 표시하고 시작 버튼을 숨겨 가운데 빨간 [즉시완료하기](300×68, 터치 높이 88) 하나로 바꾼다. 이 버튼도 즉시완료권 아이콘·1장 소모 안내와 예/아니오 확인 팝업을 거친다. 확인창은 기존 `FacilityDialog` 소유권 아래 `ScoutPanel`(760×360)을 사용하며 치료소 선택·강화·취소 `Panel`은 기존 규격을 유지한다(치료 즉시완료는 2026-10-11부터 형제 S 팝업 `CostConfirmPanel` 760×480). 재생성 시 `scout_confirmation_ui.cjs` 정책으로 재적용한다. 잠긴 슬롯은 버튼 없이 해금 레벨만 표시한다.

2026-09-16 L 화면 전체 채움: `UILargeScreenLayoutLogic`이 `UIScreenDismissCatalogLogic`의 L 화면(본부는 `FitHome` 담당)에 전체 화면 패널을 적용한다. 정비와 창고는 같은 MANAGEMENT 루트를 공유한다. 파견·상점·이적시장·리그 참가/정산/순위·치료소·편성·결과 및 탐험/전투 재생·외형 변경에 `LargeScreenSurface`를 둔다. 기존 창 렌더러와 최상위 Dim을 끄고 표면을 실제 화면 밖으로 각 32 UI 단위 확장한다. 공통 창은 밝은 단색과 `LargeScreenHeader`를 사용하고, 상점·탐험처럼 별도 색상의 화면은 기존 배경 색상/이미지를 유지한다. 정비·창고는 파란 `WarehouseHeader`가 `LargeScreenHeader`를 대신하지만 `LargeScreenSurface`는 상점·탐험과 같은 흰 배경 이미지(`291459e4…`)로 켜 두어, 아래에 남아 있는 본부가 비쳐 보이지 않게 한다. 콘텐츠는 기존 로컬 좌표와 1920×1080 환산 비율을 유지하면서 PC에서는 전체 UI 화면, 모바일에서만 안전 영역에 맞춘다. 배경만 16/15 확대하던 과거 규칙보다 이 전체 화면 처리가 우선한다.

최초 로딩 중 배치를 미리 준비하고, 뷰 초기화 직후 페이드 시작 전에 최종 배치를 적용한다. 최초 로딩이 끝나기 전에 화면·안전 영역과 화면별 배율을 확정하며 세션 중 해상도·애니메이션 geometry를 감시하여 다시 계산하지 않는다. 이후 탭/콘텐츠 배치는 확정한 화면별 배율을 사용하고 본부 배치는 다시 적용하지 않는다. 다음 프레임에 엔진이 계산한 화면 모서리 좌표로 표면의 전체 덮기를 확인하고 부족한 크기를 확장한다. 캐릭터 CHARACTER_META는 공유 루트를 M 팝업으로 복원해 기존 창 렌더러·Dim을 켜고 전체 화면 표면을 끈다. M·S 팝업의 Dim과 바깥 클릭 닫기는 유지한다. 편성·결과의 중복 SceneBackdrop/내부 창 렌더러는 L 표면 뒤에 별도 창으로 남지 않도록 비활성화한다.

화면 전환 효과: L·M·S 크기와 무관하게 일반 화면 교체는 `UITransitionLogic`의 `PREPARING → CROSS_FADING`으로 처리한다. 기존 화면을 유지한 채 새 화면을 준비하고, 이전 화면이 `SCREEN_SWAP_OUT`(알파 1→0·크기 1→0.98)으로 먼저 물러난 뒤 새 화면이 `SCREEN_SWAP_IN`의 delay 뒤 알파 0→1·크기 1.035→1로 자리 잡는 순차 교체를 적용한다(현재 합계 0.3초, 수치는 `UIMotionPresetData`). 크기는 루트의 원래 UIScale에 곱하며 완료·취소 시 원래 값으로 되돌린다. 새 화면의 읽기가 아직이면 `fadeGate.<screen>` 포트가 교체를 보류한다. 정비·창고·상점은 보류하지 않는다. 배경·틀·헤더·탭을 route 중 즉시 그려 교체하고, 카드는 교체가 끝난 뒤 순차로 채운다(아래 "셸 우선 카드 순차 채움"). 정비의 Load 조회는 교체가 끝난 첫 프레임에 발행해, 큰 스냅샷 응답의 병합·디코드가 페이드 도중에 끼지 않게 한다. `MAINTENANCE_PREVIEW_MAX_AGE_SECONDS` 이내의 캐시 스냅샷은 route 중 해석·렌더하지 않고 대기열에만 올린다(`DE-MAINT CACHED_PREVIEW ... deferred=true`). 새 응답이 조회 발행 후 `MAINTENANCE_PREVIEW_FALLBACK_SECONDS` 안에 오면 미리보기를 버려 로스터를 한 번만 그린다. 늦으면 미리보기로 카드를 채우고, 뒤늦은 새 응답은 그 카드 채움이 끝난 뒤 적용한다. 새 응답이 미리보기와 같으면 다시 그리지 않는다. 본부 메뉴 버튼은 `Navigate` 전에 본부 루트를 끄지 않는다. 끄면 퇴장 연출 없이 사라진다. 전환 중 두 루트의 입력을 잠그며, 완료·취소 시 현재 화면과 유지할 본부 배경은 원래 알파·입력 상태로 복원하고, 퇴장한 루트는 알파 0을 유지한 채 끈다. 퇴장 루트의 원래 알파는 보관하여 다음 전환 진입의 목표값으로 사용한다. 전환 도중 다른 요청이 들어오면 현재 화면의 실제 알파를 이어받아 퇴장시키며 1로 되돌리지 않는다. 진행 중인 동일 action·payload 요청은 무시한다. 전환 시작 로그에 세대·시작 알파를 남기고, 퇴장 중 외부 알파 증가를 감지하면 FADE_ALPHA_REBOUND 경고를 남긴다. 등록된 화면의 ScreenRoot에는 CanvasGroup이 있어야 한다. 유지되는 본부 underlay와 동일 루트 재진입은 중복 페이드하지 않는다. 본부가 이미 뒤에 보이는 M 창의 `OPEN_PRODUCT_HOME` 닫기는 예외적으로 퇴장 페이드를 먼저 실행한다. 페이드 동안 기존 창을 활성 상태로 유지하고 입력을 잠그며, 알파 0에 도달한 뒤에만 `RouteImmediate`의 세션 정리·본부 요청 세션 재생성·소유권 복귀를 실행한다. `ResetSession`이 루트를 직접 꺼도 닫는 도중 다시 켜지지 않으며, 빠른 닫기·중복 닫기와 감소 모션에도 같은 순서를 적용한다. 전체 일러스트 로딩은 최초 실행과 선택을 모두 마친 탐험 출발에서만 표시한다. 최초 실행은 일러스트 표시 후 최소 4초를 유지한다. 준비가 4초 안에 끝나면 현재 진행률에서 4초 시점의 100%까지 보간한다. 미완료 상태에서는 3.2초에 80%에 도달한 뒤 99% 미만으로 점차 느리게 진행하며, 4초 이후 준비가 끝나면 약 0.45초 동안 100%까지 채운다. 본부 데이터·이미지 및 기존 화면 전환 완료를 확인한 뒤에만 마무리하며, 최초 실행 완료 후 0.25초 동안 검은 전환막을 덮고, 완전히 검어진 상태에서 일러스트를 숨긴 다음 0.25초 동안 검은 전환막을 걷어 메인화면을 드러낸다. 탐험 출발은 기존 0.25초 페이드아웃을 유지한다. `UITransitionRouteData`의 기존 preset/loadingMode 값은 일반 화면에 준비 화면을 다시 켜는 설정이 아니다. 공용 소형 알림은 기존 큐 간격 동안 페이드아웃하고 다음 알림을 페이드인한다.

사용자 진행 실패 복구: 일반 전환 준비·프레임 콜백의 예외는 복구 경계에서 처리해 입력 잠금과 전환 자원을 해제합니다. 권한/읽기 게이트 자체의 시작·조회가 실패하면 대상 화면의 준비 완료로 해석하지 않고 기존 복구 액션 또는 본부로 돌아갑니다. 정상적인 대기·중립 셸·늦은 응답의 요청 식별 규칙은 유지합니다. 진단 콜백이나 모션 취소 실패 때문에 복구가 다시 멈추지 않으며, 즉시 전리품·탐험 복귀도 임시 표시 모드를 정리합니다. 서버 계정의 잘못된 데이터나 불확실한 로드는 별도의 저장/요청 차단을 유지합니다.

현재 HOME 상단은 `숫자 레벨과 경험치 링 → 원정대 마크 → 원정대 이름 → 대각선 세 줄 설정 버튼` 순서다. `원정대 운영실` 제목을 이 위치에 표시하지 않는다. 링은 현재 레벨 XP 비율을 표시하고, 설정 버튼은 기존 이름·마크 편집으로 연결한다. 아래 2026-09-06 배치 수치와 2026-09-07 확대 기록은 기반 배치의 이력이며, 상단 헤더와 `QuestAchievementUI`의 현재 예외를 재생성 시 함께 적용해야 한다.

M 창 중첩: 임무(QuestAchievementUI)는 중앙 1720×900, 배경 LocalScale 1이다. 본부에서 OPEN_SCOUT·OPEN_MAILBOX·OPEN_OBJECTIVES·OPEN_LIVEOPS·OPEN_SETTINGS 진입 시 본부를 배경으로 유지하고(스카우트는 L 전체화면이 본부를 완전히 덮는다) CanvasGroup.Interactable만 잠근다. 활성 루트는 2개이고 입력 소유자는 M 창 하나다. 닫기·다른 L 화면 전환 시 보존 상태와 입력 잠금을 해제한다. GroupOrder는 Maker에서 정규화될 수 있으므로 진입 시 _UILogic의 실제 sibling 순서를 확인해 M 창 그룹을 본부 바로 앞으로 올린다. 임무·우편함·이벤트·설정 모두 동일하게 적용하며, 닫으면 본부 입력을 복구한다(다른 M 창과 본부 외 화면에서 연 M 창은 아래 'M 창 배경 막' 참조). 설정은 HeadquartersUI/SettingsRoot를 ScreenRoot의 형제 루트로 분리하여 본부 입력 잠금의 영향을 받지 않는다. SETTINGS와 LIVEOPS 창도 M(1720×900, 배경 LocalScale 1) 규격이다. OPEN_SETTINGS는 기존 언어·오디오·감소 모션 설정 소유자를 재사용하며, 언어 변경 후에도 팝업을 유지한다. 감소 모션은 언어 행과 같은 연청 행(`ThemeMotionRow`, 1250×76, y −222)에 아이콘과 `화면 움직임 줄이기`(`MotionLabel`, `ui.settings.020`)를 두고, 오른쪽 240×64 칩(`ReducedMotionButton`)이 상태를 `켬`(노란 accent·남색 글자)/`끔`(남색 secondary·흰 글자)으로 보여 준다(2026-10-02 플레이테스트: 560폭 버튼이 너무 큼). 칩 자체 크기는 유지하고, 투명 `TouchArea` 자식(240×76.3, 실효 높이 88)으로 터치 영역을 넓힌다(`patch_settings_motion_touch.cjs`, 2026-10-03). 칩 위치는 아래 `코드 선택` 버튼과 같은 열이다. 설정 아이콘은 테두리 없는 생성 톱니바퀴로 교체했다. 헤더 아이콘의 SpriteGUIRenderer.LocalScale은 설정 0.8×0.8(20% 축소), 이벤트 느낌표 깃발 1개·오른쪽 위 큰 반짝임 별 아이콘 0.95×0.95(5% 축소)이며 위치와 88×88 UITransform은 유지한다. 이벤트 아이콘 RUID는 `a60138c66b5542d2a39025077a3df340`, 원본은 `SourceAssets/Home_Navigation_20260912/event_single_flag_gap.png`다. 작은 화면 가독성을 위해 느낌표 막대와 점을 넓히고 밝은 단색으로 단순화했다. 막대 아래쪽을 줄여 점과의 간격을 넓혔으며 점의 크기와 위치는 유지한다. 내비게이션 아이콘 빌더 재실행 후에도 이 RUID와 표시 배율을 재적용한다. 재생성 후 patch_home_popups.cjs를 적용한다.


우편함·이벤트·목표 M 창의 닫기 버튼은 작성된 전체 부모 배율을 역보정해 88×88 터치 크기를 유지한다. 창 확대 생성기는 `patch_modal_close_scale.cjs`의 같은 보정을 적용한다. 2026-10-03부터 우편함·이벤트 닫기도 목표 창처럼 여백 없는 기존 88px `Icon`을 끄고, 52px `icon-close` ThemeIcon(버튼의 약 60%)을 가운데 표시한다(`patch_m_close_icons.cjs`). 이전에는 이벤트 창의 X가 버튼 전체를 덮었고, 우편함 닫기는 0.67 배율 때문에 실제 터치 크기가 약 70이었다. 시설 공유 UI의 도움말은 SCOUT에서만 활성화하며 좌측 도움말과 우측 닫기를 분리한다. LIFECYCLE에서는 도움말을 숨긴다.

### 2.1 HOME 리그 순위표 패널

HOME 메인 패널에는 장식용 대원 휴게 광장을 두지 않는다. 그 자리는 원정대 리그 순위표가 차지한다.

승격·승격전·강등 구간 안내(`LeaguePanel/ZoneLegend`)는 패널 우측 상단에 오른쪽 정렬로 표시한다. top-right 앵커·pivot(1,1), 위치(-26,-16), 영역340×52를 사용하며 열 제목 위의 헤더 안에 둔다. 기본 글자 크기는23이며 긴 다국어·복수 구간 안내는 영역 안에서16까지 맞춘다. 순위 구간의 색과 표시 조건은 유지한다. `patch_home_league_zone_bands.cjs`와 `patch_home_header_clearance.cjs`가 같은 배치를 사용한다.

패널 상단 제목 왼쪽에는 현재 리그의 56×56 투명 배지를 표시한다(2026-10-06). BRONZE는 구리색 방패, SILVER는 은색 문장, GOLD는 금색 날개 문장, PLATINUM은 청록 보석과 은색 날개, DIAMOND는 얼음빛 다이아와 왕관이다. LeaguePanel/TierBadge의 다섯 자식 중 서버의 tierId에 맞는 하나만 활성화하며 시즌이 없거나 알 수 없는 등급이면 숨긴다. 제목 왼쪽 Padding은 84로 배지와 글자 사이를 확보한다. 등급 전환·빈 응답에서 이전 배지가 남지 않도록 HeadquartersLeaguePresenterLogic.RenderTierBadge가 상태를 갱신한다. 원정대별 행 엠블럼과 별개이며 모두 그룹 D3vBO 리소스다.

- 구성: `LeaguePanel`(제목 `원정대 리그 (브론즈)`와 흐린 색의 라운드 진행 `라운드 1/30`. 내 순위는 제목에 쓰지 않고 강조 행으로만 보여 준다. 등급은 `league_tier_short.*` 짧은 이름, 제목 틀은 `ui.league.summary_title`. 행 간격 52, 패널 높이 776) + `ColumnRank/Name/Played/Points/Score`(열 제목, `ui.league.column_*`) + 12개 런타임 행 + `LeagueStartButton`(`리그 진행하기`) + `LeagueRechargeButton`(진행권 충전); 프로필 편집은 상단 이름 오른쪽 편집 버튼으로만 진입한다. 공백으로 정렬하던 `HeaderText`는 숨긴다.
- 컬럼 순서는 **순위 · 마크 · 원정대 · 경기 · 승점 · 탐험 성과**다. 탐험 성과를 맨 뒤에 남기는 이유는 동점 tiebreaker 근거를 순위표에서 바로 읽히게 하려는 것이다.
- **12행은 행당 순위·원정대·경기·승점·탐험 성과 텍스트 5개와 엠블럼 1개**로 렌더한다. `.ui`에는 `RowTemplate`·`RowEmblemTemplate`·`RowNameTemplate`·`RowPlayedTemplate`·`RowPointsTemplate`·`RowScoreTemplate` 6개만 보관하고, `HeadquartersLeaguePresenterLogic.OnBeginPlay`에서 12행 풀을 복제한 뒤 뷰포트 배치를 적용한다. 데이터 갱신은 기존 행의 위치·너비를 덮어쓰지 않는다.
- 마크는 34×34 스프라이트이며 각 열은 독립된 영역을 사용한다. 열 제목도 해당 데이터 열과 같은 가로 영역에 배치한다. `patch_headquarters_entity_budget.cjs`는 이 템플릿·열 제목과 하단 임무 버튼의 `ThemeIcon`을 보존한다.
- 행은 54px 간격·28pt 글자, 강조 배경은 높이 52px로 배치한다. 내 원정대 행은 금색 테두리의 강조 스프라이트와 금색 글자로 구분한다.
- 행이 비면 텍스트를 비우는 것으로 끝내지 않고 그 행의 엠블럼 엔티티도 `Enable=false`로 끈다. 그러지 않으면 지난 시즌 문장이 빈 줄 옆에 남는다.
- 플레이어 행의 이름·마크는 시즌 데이터에 복사하지 않고 계정 프로필에서 live로 읽는다. 그래서 개명하면 과거 라운드 행까지 즉시 새 이름으로 보인다.
- `R.paper`(Base_Info_01)는 어두운 남색 플레이트다. 본문은 `C.cream`(#FFF7E8), 컬럼 라벨은 `C.gold`(#F7C94B)를 쓴다. 이 플레이트에 `C.ink`를 얹으면 읽을 수 없다.
- 작성 엔티티 수를 줄이기 위해 12행을 정적으로 나열하지 않고 열별 템플릿 6개를 재사용한다. 숫자 열·제목·내비게이션 아이콘은 표시 계약이므로 엔티티 정리 대상에 포함하지 않는다.
- `리그 진행하기`는 `_UIScreenStateLogic:Navigate("OPEN_LEAGUE_ENTRY", "")`만 요청한다. 뷰의 `Open()`을 직접 부르지 않는다.
- 리그 환영 필름(2026-10-11): 레벨 잠금·진행권/경기 조건(`HeadquartersLeaguePresenterLogic.CheckLeagueEntry`)을 통과한 첫 누름에서, 계정이 `LEAGUE_WELCOME` 카드를 아직 읽지 않았으면(`FeatureIntroCardLogic.IsCardUnseen`: 스냅샷의 `tutorialState.seenCards` 수신 후에만 참) 이동하지 않고 `RaiseTrigger("PRODUCT_HOME:LEAGUE_WELCOME")`로 본부 위에 4쪽 도움말 필름을 올린다(`DE-LEAGUE WELCOME_QUEUED`). 막힌 누름(진행권 없음·시즌 경기 끝·레벨 잠금)은 기존 토스트만 띄우고 필름을 올리지 않는다. 필름이 끝나면 `OnUpdate`의 `UpdateLeagueWelcome`이 같은 조건을 다시 확인하고 버튼과 같은 `EnterLeagueEntry`(본부 루트 비활성 → `Navigate("OPEN_LEAGUE_ENTRY", "")`)로 한 번만 들어간다(`DE-LEAGUE WELCOME_DONE status=<SEEN|IDLE|QUEUED>`). 끝남은 마지막 쪽까지 읽음(SEEN), 필름 소유자가 대상 없음으로 내림(IDLE), 열리지 못한 채 5초(`WelcomeWaitSeconds`, `DE-LEAGUE WELCOME_TIMEOUT`)다. 기다리는 동안의 재누름은 무시한다(`DE-LEAGUE WELCOME_BUSY`). 다른 경로로 본부를 떠나면 대기를 버리고 카드를 내린다(`DE-LEAGUE WELCOME_CANCELLED`, 다음 누름에 처음부터). 확인 저장(`RequestMarkIntroCardSeen`)은 진입을 기다리게 하지 않으며, 실패해도 이번 접속에서는 읽은 것으로 남고 진입은 막지 않는다(다음 접속에서 한 번 더 볼 수 있음). 스냅샷 전 누름은 바로 들어간다.
- 원정대 레벨을 아직 받지 않았거나 2 미만이면 LeagueStartButton을 비활성화하고 LeagueRechargeButton은 엔티티 전체를 숨겨 + 아이콘과 입력 영역을 제거하며 시작 버튼에 `원정대 Lv.2에 리그 해제`를 표시한다. `Load`·`GetResourceHud`의 `expedition.progression.level`을 받으면 즉시 다시 렌더한다. 대원 레벨·원정대 이름 설정·기존 온보딩 완료 여부는 해제 조건이 아니다. 직접 `OPEN_LEAGUE_ENTRY` 요청도 같은 레벨 조건으로 차단한다. 해금 후 충전 엔티티와 버튼 입력을 복원하고 시작 버튼은 기존 리그 진행하기 및 진행권/플레이오프 표시를 사용한다.
- **원정대 레벨 2 이상에서** 새 경기를 열 진행권이 없고, 열린 pending match도 없고, 미확인 경기 정산도 없으면 `리그 진행하기`를 비활성화하고 충전 버튼을 안내한다. 미확인 정산(`settlement.available`)이나 이미 열린 경기(`pendingMatchOpen`)가 있으면 진행권이 0이어도 버튼을 켜 둔다. HOME은 정산을 자동으로 띄우지 않으므로, 그 버튼이 리그 화면으로 들어가는 유일한 명시 진입점이다. 진행권 `+`는 보유 상한·일일 한도에 도달해도 클릭할 수 있으며, 5장 묶음이 총 보유 상한 20장을 넘기거나 오늘 횟수를 모두 썼으면 이유를 공용 알림 팝업으로 표시한다. 보유량 15장 이하는 구매 가능하며 16~20장은 구매 불가다. 무료 일일 지급은 10장까지만 채우고 기존 초과분은 보존한다. 정보 로드 전에도 무반응 대신 대기 안내를 띄운다. 가능한 구매는 바로 요청하지 않고 에너지 충전창을 `LEAGUE_TICKET` 모드로 열어 `진행권 충전` 제목, 차원결정 비용→진행권 지급량, 오늘 남은 충전 횟수, 현재→구매 후 진행권, 사용·보유 차원결정을 보여 준다. 차원결정이 모자라면 `구매`를 끄고 이유를 표시한다. `구매`를 누른 뒤에만 기존 서버 요청으로 처리하며(제출 직전 최신 진행권 정보로 한도를 다시 확인), 진행 중 요청은 중복 발행하지 않는다. 서버 충전 실패(보유 상한·일일 한도·잔액 부족 등)도 해당 요청 ID와 HOME 소유권을 확인한 뒤 팝업으로 표시하고 낙관적 갱신하지 않는다.

### 2.2 리그 출전 편성 화면 (`LeagueEntryUI`)

**2026-10-11 재구성(`tools/msw/builders/rebuild_league_entry_lineup.cjs`, 재실행 가능).** 제목 줄과 바깥 창 배경만 리그 것으로 남기고, 창 안쪽은 탐험하기 대원 선택 단계(`ExpeditionDispatchUI`의 `MembersStep`·`Footer`)를 그대로 복사한다. 창 크기는 탐험하기와 같은 1640×900이다. 빌더는 기존 `ContentRoot` 자식(이전 `RivalPanel`·`SelectedDetailPanel`·`ClearButton`·4열 카드 등)을 모두 지우고 다시 만든다.

- 상단 도구줄(`ContentRoot/MembersStep/Toolbar`): `추천 선택`·`프리셋 1~3`·`저장하기`와 `선택 n / 3`. 도구줄·`선택 n / N` 문구·소대 분석·대원 카드 칠하기는 탐험하기와 공용 `MemberSelectionPanelPresenterLogic`(PRESENTATION)과 `ExpeditionDispatchSelectionPolicyLogic`(`RecommendMemberIds`·`ResolvePresetMembers`·`FormatSelectionText`·`BuildMemberCardEntry`·`BlockedCodeLabel`)이 맡는다. 추천 선택은 탐험하기와 같은 순서(전투력 내림차순, 같으면 characterId)로 출전 가능한 대원만 고른다.
- **프리셋은 탐험하기의 `squads.dispatchPresets` `PRESET:1~3` 슬롯을 그대로 공유한다.** 리그 조회(`GetEntryOptions`)는 `dispatchPresets`를 읽기 전용 사본(`memberIds`·`version`, 영수증 id 제외)으로 내려 주고, 저장은 탐험하기와 같은 `RequestSetSquad("PRESET:n", …)` → `SquadApplicationLogic.SaveDispatchPreset` 경로를 쓴다(서버가 3명 적격·버전을 다시 검증). 리그 화면은 자기 `clientActionId`·방문 번호가 맞는 `SaveDispatchPreset` 응답만 반영하며, `VERSION_CONFLICT`면 조회를 다시 한다. 저장 중에는 시작·추천·프리셋 버튼을 끈다. 응답이 `LEAGUE_REQUEST_TIMEOUT_SECONDS` 동안 오지 않으면 잠금을 해제하고 서버 편성을 재조회한다. 저장을 자동 재전송하지 않으며 늦은 이전 응답은 새 요청을 해제하지 않는다. 불러올 때 지금 리그에 출전할 수 없는 대원은 건너뛰고 이름을 토스트로 알린다.
- 대원 목록: 탐험하기와 같은 5열 `MemberScroll`(`RecycleScrollView`)과 같은 카드(아바타·이름 Lv·전투력·상태 배지). `UISafeContentLayoutLogic.FitMemberGrid`가 `dispatchMemberRecycler`와 `leagueMemberRecycler` 포트를 같은 방식으로 맞추며(`DE-UI DISPATCH_GRID_LAYOUT ... owner=<포트>`), 마우스 휠 스크롤은 공용 `RecycleScrollView` 경로를 그대로 쓴다. 출전할 수 없는 대원은 서버 `blockedCode`가 `CHARACTER_HEAVY_INJURY`면 탐험하기와 같은 `중상`(`ui.dispatch.035`), 그 밖의 사유는 `출전 불가`(`ui.league.041`)를 표시한다. 선택/해제는 `RefreshCandidateSelections`가 바뀐 표시 셀에만 `MemberSelectionPanelPresenterLogic.RefreshMemberCard`를 적용하고 `SetTotalCount`·아바타 재적용은 하지 않는다. 전체 카드 재등록은 서버 편성 데이터 적용·장비 변경 후 새 스냅샷·언어 변경 때만 수행한다. 정확히 3명을 고를 때까지 시작 버튼은 비활성이며, 출전 불가 대원을 누르면 토스트만 띄우고 선택은 차단한다.
- 소대 분석: 선택 3명의 전투력 합과 실전 스탯 막대(배율은 `UIPresentationRuleData`의 `MEMBER_ANALYSIS_STAT_SCALE_MIN`·`MEMBER_ANALYSIS_STAT_SCALE_STEP`). 리그의 `/ 권장`은 현재 티어 던전 등급의 기준 전투력(`LeagueRivalRosterLogic.GradeAnchor`, 등급 던전 `recommendedPower` 평균)이며 서버 `view.recommendedPower`로 내려온다. 0이면 `/ 권장`과 비교 게이지를 숨긴다(탐험하기도 권장 0이면 같은 규칙). 분석 카드의 `장비 교체`는 마지막에 누른 대원(없으면 첫 선택·첫 목록 대원)으로 기존 `OPEN_MANAGEMENT_FOR_DISPATCH` 액션에 `returnRoute=LEAGUE`를 실어 장비 화면을 열고, 복귀 시 기존 3인 선택을 보존한 채 서버 상세를 다시 받는다. 선택 대원 상세 패널은 탐험하기처럼 두지 않는다.
- **상대 팀 로스터 열람 패널은 화면에서 제거했다(2026-10-11).** 서버 투영(`rivalRosters`)은 그대로 내려오며 `ENTRY_RENDERED` 로그의 `rivals=` 수로만 확인한다. 다시 노출하려면 새 위젯을 빌더로 만들어야 한다.
- 최초 다이아 진입은 기존 리그 출전창을 열고 `리그의 주력 인원 3명을 뽑아주세요`와 `주력 인원 등록`을 표시한다. 3명 등록·공개 발행·상대 로스터 저장까지 경기 시작을 막으며 등록 자체에는 진행권을 쓰지 않는다. 등록 중 자동진행을 숨긴다.
- 하단의 티어·라운드·테마 후보·진행권 안내줄(`Footer/StatusText`)은 제거했다(2026-10-12). 실제 테마는 서버가 확정하므로 클라이언트가 미리 고르지 않는다.
- **리그보상 카드(2026-10-11):** 하단 왼쪽의 작은 `리그보상`(`Footer/RewardLink`, `ui.league.reward.link`) 글자를 클릭(모바일은 탭)하면 카드가 열리고 다시 누르면 닫힌다(2026-10-12: 마우스 올리기 표시는 없애고 모든 플랫폼을 클릭 토글로 통일). 스카우트 확률표와 같은 방식의 `Window/RewardPopup` 카드가 뜬다. 위쪽은 매 경기 상자 확률(`LeagueRewardChestData`의 `enabled=true` 행, 확률 = 가중치 ÷ 가중치 합, 상자 수는 `LeagueRuleData.REWARD_CHEST_COUNT`), 아래쪽은 티어 × 순위 구간별 시즌 종료 보상(`LeagueSeasonRewardData`)을 아이템 아이콘·수량과 함께 보여 주고 현재 티어 줄을 표시한다. 각 리그명 왼쪽에는 본부와 같은 브론즈·실버·골드·플래티넘·다이아 배지를 붙인다. 배지 48px, 리그명 150px를 확보하고 보상 열 시작을 180→240px로 옮겨 이름과 보상 영역이 겹치지 않게 한다. 배지는 행 번호가 아니라 서버가 보낸 `tierId`에 맞춰 표시한다. 값은 경기 상자 지급(`LeagueRewardChestDomainLogic.Roll`)과 같은 카탈로그를 읽기 전용으로 투영한 `view.rewardTable`(`BuildOddsView`/`BuildTableView`)에서만 온다. 굴림·지급·저장은 하지 않는다. 표시 담당은 `LeagueRewardTablePresenterLogic`(글자 재클릭, 카드의 닫기 버튼, 화면 이동·장비 화면·경기 시작 시 닫힘)이며, 렌더 로그는 `DE-LEAGUE REWARD_TABLE_RENDER matchRows= tiers= currentTier=`다.
- 하단 버튼 줄은 오른쪽 끝 `StartButton`(`리그 진행하기`, `ui.league.007`)과 그 왼쪽 `AutoProgressButton`(자동진행 체크박스)이다. 선택 초기화 버튼은 없다. 체크박스는 별도 팝업이 아니라 출전 버튼 바로 옆의 인라인 토글이며, 표식은 탐험 준비의 자동 탐험 토글과 같은 `Box`(□)·`Check`(✓)·`Label` 자식이며, `LeagueEntryUILogic:RenderAutoProgress`가 `Label`에 `ui.league.036`을 쓰고 `Check`를 켜고 끈다. **화면을 열 때마다 미체크(수동)로 초기화한다** — 토글을 무시한 플레이어가 직접 조작하는 쪽으로 떨어지게 하는 기본값이다. 라이브(게시 플레이)에서는 탐험 준비의 자동 탐험 체크처럼 체크박스를 숨기고 항상 수동으로 시작한다(2026-10-12, `LaunchFeatureGateLogic.IsMakerOnlyVisible`).
- **자동진행 여부는 진행 스택을 고른다.** 미체크는 수동 노드 탐험(`OPEN_MANUAL`), 체크는 일반 탐험과 같은 자동 파견 화면(`OPEN_AUTO`)으로 보낸다. 선택은 `RequestStartLeagueMatch(rosterJson, autoProgress, clientActionId)`로 넘어가 pending match의 `progressMode`(`MANUAL`/`AUTO`)로 저장되며, 정산도 그 모드에서만 일어난다(수동은 `ClaimResult`, 자동은 `ClaimAutoExploration`). 이미 열린 매치를 재진입할 때는 저장된 모드를 그대로 따른다 — 진행권을 이미 쓴 뒤에 모드를 갈아타지 못한다.
- 새 매치 시작 시 진행권 1장이 소모된다. `MANUAL`은 다른 ActiveRun이 있으면 진행권 소모 전에 `LEAGUE_RUN_IN_PROGRESS`로 차단하고, 통과하면 같은 `RequestStartLeagueMatch`의 **후속 2단계**에서 run을 시작한다. 같은 pending match와 일치하는 `ACTIVE`·`ACTIVE_WAITING_INPUT`·`FINISHED_UNCLAIMED` run이 남아 있으면 진행권이나 run을 다시 만들지 않고 기존 수동 탐험 또는 정산 화면으로 이어간다. pending의 소대·던전·대원·시작 action이 현재 run과 다르면 자동 복구하거나 취소하지 않고 `LEAGUE_MATCH_ALREADY_OPEN`으로 차단한다. 새 run 응답은 `StartRun` 결과의 `payloadJson.run`을 디코드해 전달하며, run payload가 없으면 `AbortMatch`로 진행권을 환불하고 `LEAGUE_RUN_PAYLOAD_MISSING`을 표시한다. `AUTO`는 자동 파견 화면이 에너지와 잡을 직접 소유하므로 리그가 run을 미리 만들지 않고, 재진입 시 같은 던전을 다시 건네 파견을 다시 시도하게 한다. 그 밖의 서버 실패도 화면을 닫지 않고 실패 코드를 표시한다.

- 명시적 `OPEN_LEAGUE_ENTRY` 조회에서 서버가 기존 수동 경기와 일치하는 저장된 CLAIMED·COMPLETE 결과를 복구하면, entry는 `settlement.available`을 우선 처리해 기존 경기 정산 화면으로 연결한다. ACK 후 복귀 액션은 `OPEN_LEAGUE_ENTRY`이며 진행권을 추가 소비하지 않는다. HOME 조회는 이 복구나 정산 모달 자동 열기를 실행하지 않는다. 기존 경기의 식별이 다르거나 완료 cargo가 없으면 복구를 거절한다.

### 2.2.1 메인 메뉴 계정 헤더

에너지 충전창의 교환 비율은 `RateRow`에 차원결정 아이콘·묶음 비용·화살표·번개 아이콘·충전량으로 표시한다. 아래 요약 카드는 2026-10-09부터 두 줄 모두 `보유 [아이콘] N 증감` 순서다. `보유` 라벨(`*Owned`, 로케일 키 `ui.headquarters.energy_purchase.owned`를 UI에 직접 건 오른쪽 정렬 글자)은 아이콘 열(-33) 바로 왼쪽에서 끝나 긴 언어는 왼쪽으로 늘어난다. 숫자는 -5부터 남색 굵은 28pt이며, 번개(진행권) 줄은 `91 + 300`처럼 얻는 양을 초록(`#2E9E4F`), 차원결정 줄은 `1000 - 3`처럼 쓰는 양을 빨강(`#D24040`) rich text로 칠한다(`HeadquartersEnergyPurchaseUILogic.OwnedDelta`). `HeadquartersEnergyPurchaseUILogic.DescText/GainText`는 교환 비율의 숫자 두 칸에 바인딩한다. 기존 제목·수량 조절·취소/구매·구매 정책은 유지한다. 런타임에는 아이콘·글자 위치를 옮기지 않는다(숨긴 상태에서 옮겨도 켜진 직후 한 프레임 이전 위치가 보였다). 교환 행은 묶음당 고정 값(에너지 1 → 100)에 맞춰 미리 가운데 배치하고, 숫자는 아이콘 바로 오른쪽부터 왼쪽 정렬해 값이 길어져도 아이콘은 그대로다. 요약 두 줄은 같은 라벨 끝선·아이콘 열(-33)·숫자 시작선(-5)을 쓴다. 요약 카드는 9-slice 측면 돌기가 없는 `panel-content-safe`를 쓴다. 같은 창을 리그 진행권 충전 확인(`Mode = LEAGUE_TICKET`)에도 쓰며, 패널·제목·상태줄·버튼만 공유하고 내용은 모드별 세트로 분리한다. 에너지 세트(`RateRow`·`QuantityRow`·`Summary`)와 진행권 세트(`LeagueContent`: 진행권 교환 행(하루 충전마다 오르는 비용이 두 자리여도 줄바꿈되지 않게 비용 칸 48px), `Remaining`(`ui.league.recharge_remaining`), 진행권 요약 카드)를 열 때마다 켜고 끄기만 한다. UIBuilder 재적용은 `patch_energy_purchase_blue_sky.cjs`가 아이콘 배치와 바인딩을 함께 처리한다.

`ExpeditionHeader`는 HOME에서만 표시한다. 왼쪽부터 78px 레벨 링(62px 안쪽 원과 숫자), 52px 마크, 원정대 이름, 42px 정사각형 대각선 세 줄 설정 아이콘을 배치한다. 설정의 현재 입력 영역은 56×80px이다(UIBuilder로 저장된 UI 확인). 시각 아이콘 크기와 입력 영역은 별개이며, 이 수치가 모바일 최소 터치 영역 기준을 충족한다는 뜻은 아니다. 링은 `SpriteGUIRendererComponent`의 Filled / Radial360 / FillOrigin=2 / FillClockWise=true이며 `FillAmount = xp / requiredXp`로 표시한다. HOME의 기존 `HeaderText` 제목은 숨긴다. 다른 본부 섹션은 기존 제목을 사용한다.

`patch_expedition_header.cjs`가 UIBuilder로 배치와 런타임 UUID 바인딩을 생성한다. 본부 생성기와 v2 배치 패치의 마지막 단계에서도 실행해 재생성 시 헤더를 유지한다. 캐릭터 성장 큐 종료 후 `SHOW_EXPEDITION_LEVEL_UP` 액션이 공용 NoticePopup에 `원정대 레벨이 올랐습니다!`와 도달 레벨을 표시한다. 확인한 뒤 원래 복귀 액션을 실행하고, 확인 레벨은 서버에 저장한다.

### 2.3 원정대 이름·마크 화면 (`ExpeditionProfileUI`)

계정의 원정대 이름과 마크를 정하는 화면이다. 첫 플레이 지정과 이후 변경이 **같은 화면·같은 서버 경로**를 쓴다.

- 구성: `Window/Title` + `Notice`(최초 미설정 프로필에서만 표시) + `NameLabel`·`NameInput`·`NameHint`(2~12자) + `EmblemLabel` + `EmblemGrid/Plate1`~`Plate22`·`Slot1`~`Slot22` + `StatusText` + `ConfirmButton` + `CloseButton` + `RenameCost`(아이콘·아이템명·보유/필요 수량·소모 설명) = 62엔티티(판 22개 포함). 창은 1000×880이며 밝은 본문 배경에는 짙은 글자, 남색 제목·버튼에는 밝은 글자를 쓴다.
- 1720폭 창의 본문 열(888폭)에 이름 입력(600)·글자 수 안내를 채우고, 8열 마크 격자를 열 가운데에 둔다. 변경권 아이콘은 `RenameCost` 줄의 왼쪽 끝에 놓아 아이템명·설명을 가리지 않는다(`patch_profile_layout_blue_soft.cjs`).
- 마크 슬롯은 카탈로그의 **활성** 문장 전체를 보여 준다(현재 13종). 미보유(이벤트 지급 전용) 문장도 흐리게 노출해 목표로 보이게 하고, 누르면 무반응이 아니라 미보유 문구를 띄운다. 각 슬롯 아래에는 96px 판(`EmblemGrid/Plate1`~`Plate22`, 슬롯보다 먼저 그림)을 두며, 현재 마크는 노란 카드 파츠(`UI.BLUE_SOFT_CARD.SELECTED`), 나머지는 밝은 파란 파츠(`AVAILABLE`)다(2026-10-03, `patch_profile_emblem_plates.cjs`). 문장 알파는 선택 1.0 / 보유 0.8 / 미보유 0.2이고, 미보유 판도 같은 알파로 흐린다. 이전처럼 알파만으로 선택을 구분하면 보유 마크가 모두 비활성처럼 보였다.
- 슬롯 엔티티는 **22개를 저작**하고 남는 슬롯은 런타임에 `Enable=false`가 된다. 활성 문장 수가 아니라 CSV 행 수에 맞춘 것이며(`build_expedition_profile_ui.cjs`의 `SLOT_COUNT`), 현재 비활성 9종은 저장 FK와 검토 기록을 보존하고 이후 새 활성 마크를 추가할 때 화면을 다시 빌드하지 않아도 되게 남겨 둔 여유다. `EMB_JUSTICEEVENT`는 6개 프레임 모두 파란 공지 막대가 포함되어 프레임 교체로 복구할 수 없다. 행이 22개를 넘어가면 `SLOT_COUNT`를 함께 올린다.
- 저장된 `emblemId`가 비활성 행을 가리키게 되면 화면과 순위표는 폴백 문장으로 그린다(`IsKnownEmblemId`가 false → `ResolveDisplay`/`GetEmblemRuid` 폴백). 빈 칸이나 오류로 남지 않는다.
- 헤더 `expedition` DTO에는 서버가 해석한 `emblemRuid`를 함께 담는다. 헤더는 이 값을 우선 사용하고, 구 DTO만 클라이언트 카탈로그를 조회한다. 조회 실패의 빈 주소로 기존 마크를 덮어쓰지 않는다.
- 공용 전투 보드는 좌표·풀 준비 후 입력을 연결하며 연결 완료 전에 완료 플래그를 세우지 않는다. `CombatSpatialCatalogLogic.DeploymentRulesJson`은 검증된 공개 배치·좌표만 서버에서 동기화하며 무기 사거리 규칙은 포함하지 않는다. 옛 `UnitSelector`는 작성 상태부터 비활성이다. 튜토리얼 전용 전투 화면은 사용하지 않는다.
- 최초 설정은 무료이며 이후 트림한 이름이 기존 이름과 달라질 때 `Resources.wallet.expedition_rename_ticket` 1개를 소비한다. 마크만 변경하거나 같은 이름을 확정하면 무료다. 프로필 응답 전에는 두 안내를 모두 숨기고 확정을 막는다. 설정된 계정에는 최초 안내 대신 `RenameCost`를 표시한다. 변경권 부족은 `RESOURCE_LOW_expedition_rename_ticket`을 현지화해 안내한다.
- 이름은 서버가 트림·길이(2~12자)·문자·금칙어를 재검증하고, 마크는 보유 여부를 재검증한다. 실패 코드는 `EXPEDITION_NAME_LENGTH_INVALID` / `EXPEDITION_NAME_CHARACTER_INVALID` / `EXPEDITION_NAME_RESERVED` / `EXPEDITION_EMBLEM_LOCKED` / `EXPEDITION_EMBLEM_UNKNOWN`이며, UI는 내부 enum을 그대로 노출하지 않고 대응 로케일 문구를 표시한다.
- `Confirm`은 `Submitting` 논리 가드와 `ConfirmButton.Enable=false`를 함께 써 중복 요청을 막는다. Get/Set 응답은 Bridge가 원 `clientActionId`를 되돌려 주며, 화면은 현재 `PendingRequestId`와 정확히 일치하는 응답만 적용하고 늦게 도착한 응답은 `DE-PROFILE RESPONSE_IGNORED`로 버린다.
- 진입은 `_UIScreenStateLogic:Navigate("OPEN_EXPEDITION_PROFILE", "")`만 쓴다. 두 진입점이 이 한 경로로 모인다.
  - **첫 플레이 게이트**: HOME 리그 스냅샷의 `profile.configured`가 `false`면 `HeadquartersLeaguePresenterLogic:PromptProfileIfUnset`이 이 화면으로 보낸다. **클라이언트 세션당 1회만 발동한다** — 닫기가 `OPEN_PRODUCT_HOME`으로 돌아가고 HOME 진입이 리그를 다시 조회하므로, 래치(`ProfilePrompted`)가 없으면 미설정 계정이 이 화면을 영구히 반복하고 플레이어가 거절할 수 없다.
  - **상시 진입점**: 상단 이름 오른쪽 `ExpeditionHeader/ProfileButton`에서 `OPEN_EXPEDITION_PROFILE` Navigate로 진입한다. HOME 시설 영역의 중복 버튼과 바인딩은 제거했다.
- 미설정 상태로 닫는 것을 허용한다. 이름이 비면 순위표는 로컬라이즈된 생성 팀명으로 폴백하므로 빈 이름이 화면에 노출되지 않는다.

### 2.4 리그 매치 결산 화면 (`LeagueMatchSettlementUI`)

리그 시즌 보상 표시(2026-10-13): 골드 이상 순위 보상에 영웅 각성석이 추가되어 보상표·정규 시즌 결산 미리보기·수령창 모두 4종을 표시한다. `league_reward_card_ui.cjs`는 순위 칸당 4개를 저작하고 `patch_league_season_reward_capacity.cjs`는 기존 엔티티 ID를 유지해 결산 두 영역의 4번째 칸을 추가한다. 여러 미지급 시즌의 같은 아이템은 수량을 합산하며, 구형 보상이 4종을 넘으면 일부를 자르지 않고 기존 전체 목록 안내로 넘긴다. 각성석 선택창과 확인창은 서버 DTO의 `potentialMin` 포함·`potentialCap` 미만 구간을 표시하며, 구간 밖 등급은 비활성화한다. 각성 사용 성공 시 서버의 응답 전용 awakeningResult를 받아 기존 SkillChoiceUI 레벨업 요약 패널과 CharacterGrowthPresentationLogic의 이전/이후 육각형 그래프 확대 연출을 그대로 사용한다. 제목은 각성 완료, 레벨 숫자는 동일하며 스탯 +1과 잠재력 +1을 안내한다. 첫 확인은 진행 중 연출을 마무리하고 다음 확인은 정비로 복귀한다. 새 성공 응답에만 표시하며 실패·중복·이전 방문 응답은 제외한다.

원정대 리그 경기(수동 또는 자동)가 종료되고 정산이 완료되었을 때 실행되는 **1단계 결산 모달**이다.

- 진입: `LeagueSettlementFlowLogic`이 `settlement` DTO를 `{ settlement = ... }` JSON으로 감싸 `_UIScreenStateLogic:Navigate("OPEN_LEAGUE_MATCH_SETTLEMENT", payloadJson)` 호출.
- 바인딩 구조: `ScreenRoot/Window/TierRoundText`, `Window/MatchPanel/Row01`~`Row06`(조우 6팀 순위·마크·팀명·성과 점수), `Window/PlayerSummary/PlacementCard`(순위·승점), `PlayerSummary/BreakdownPanel`(기본·자원·상대 처치·보스·합계 — 원정 토큰 행은 던전 보상에서 빠져 `.ui`에서 숨김으로 저작하고 나머지 4행을 52 간격으로 붙인다, `patch_league_settlement_breakdown.cjs`), `Window/NextButton`([다음]).
- 데이터 바인딩: 라우터가 `LeagueMatchSettlementUILogic:Open(string payloadJson)`을 호출하고, 뷰가 JSON의 `settlement`를 디코드하여 렌더링합니다. 화면을 열 때 [다음] 버튼을 활성화해 이전 경기 ACK 뒤의 퇴장 잠금이 다음 결산에 남지 않게 합니다.
- 플레이오프는 성과 점수만 누적한다. 기존 결산 원본의 정규 승점 필드는 보존하지만 `LeagueSettlementProjectionSupportLogic.BuildSettlementView`는 플레이오프의 `gainedPoints`를 0으로 투영하고, 경기 행·개인 요약의 승점 표시는 숨긴다. 이후 정규 경기에서는 승점 표시를 다시 켠다.
- 조작 및 화면 전이: [다음]은 미선택 상자가 있으면 선택 팝업을 연다. 닫기는 진행 중 선택을 유지하고, 미선택이면 1번 상자를 서버에 요청한다. 팝업 바인딩/표시 실패도 같은 닫기 정책으로 복구하며, 서버 저장 성공 응답 뒤에만 2단계 또는 ACK로 넘어간다. 확정 보상 표시/획득 효과 오류는 진행을 막지 않는다. 응답 유실은 원래 settlement/slot/request ID로 5초마다 최대 2회 자동 재시도한 뒤 명시 재시도를 허용한다.
- 정규 경기는 전체 리그 순위 변동, 플레이오프 경기는 `playoffBoard.variant == "ROUND"`인 플레이오프 누적 점수표를 2단계로 표시한다. 두 표가 모두 없는 결산만 곧바로 ACK 및 복귀한다. 정규 최종 경기에서 플레이오프에 진출하면 ACK·보상 표시 뒤 `INTRO` 참가 명단을 확인하고 복귀한다.
- 보상 상자 팝업(`Window/RewardChestPopup`)의 제목 띠는 `header-window-soft-blue`에 흰 제목을 쓴다. 기존 `Panel/ConfirmButton`은 오른쪽 위 112×88 크기의 **닫기** 버튼으로 사용하며, 노란 `button-accent-safe`에 남색 글씨를 쓴다(`patch_league_chest_blue_sky.cjs`). 미선택 상태의 닫기는 첫 번째 상자를 자동 선택하고, 서버의 지급 성공 후 다음 결산 단계로 전이한다. 열기 요청 중 닫기는 같은 요청을 기다리며 중복 전송하지 않는다. 선택 상자의 `PickedHighlight`는 반투명 노란 덧칠을 유지한다.
- 리그 던전 진입도 `loadingTicket`을 전달해 공통 일러스트 로딩을 시작하고, 해당 Run 초기 조회가 IDLE이 된 뒤 로딩을 완료한다. AUTO는 전략 확정의 기존 로딩 티켓을 유지하며 `OPEN_MANUAL` 관전 경로에서도 정상 공개까지 가림막을 유지한다.
- live 자동 탐험은 NPC 행동을 기존 틱·게이지 순서로 즉시 처리하고 내 원정대 행동에만 1.25초 대기를 적용한다. 전투·조우·이벤트 표시 경계에서 처리를 멈추며 기존 감상 시간은 유지한다.
- 상자 아트와 개봉 연출(2026-10-12): 각 `Panel/ChestN`은 선택 시안 5번(매끈한 금장·나무·파란 보석 방패)의 그룹 D3vBO 상자 한 쌍 `ClosedIcon`(`UI.LEAGUE_CHEST.CLOSED`)·`OpenIcon`(`UI.LEAGUE_CHEST.OPEN`, 236×217, 같은 캔버스)과 연출 파트 `Rays`·`Glow`·`Flash`(알파 0 저작, 비레이캐스트)·`Sparkle`(UIBasicParticle, 수동 재생)를 갖는다(`patch_league_chest_opening_ui.cjs`, 표시 순서 PickedHighlight→Rays→Glow→ClosedIcon→OpenIcon→RewardIcon→Flash→Sparkle→텍스트). 화면에서 상자를 골라 서버가 확정하면 `LeagueChestOpeningPresenterLogic`이 선택 위치와 관계없이 좌측부터 슬롯 순서로 `LEAGUE_CHEST_OPEN_STAGGER_SECONDS` 간격으로 연다. 상자마다 `LEAGUE_CHEST_ANTICIPATION_SECONDS` 동안 점점 빨라지는 흔들림(최대 `LEAGUE_CHEST_SHAKE_DEGREES`)과 빛·광선이 모이고, 폭발 순간 열린 아트로 바뀌며 섬광·스파클·효과음(선택 상자 `UI_REWARD_FANFARE`, 나머지 `RECRUIT_BURST`)과 보상 아이콘 팝업이 나온다. 슬롯의 보상 문구·아이콘은 그 상자가 터지는 순간에만 공개한다. 획득 보상 창(`RewardAcquireOverlayLogic`, `LEAGUE_CHEST`)은 세 상자가 모두 열린 뒤 `LEAGUE_CHEST_REWARD_DELAY_SECONDS`(2초) 동안 유지하고, 미선택 카드 두 개를 숨긴 다음 선택 카드를 `LEAGUE_CHEST_FOCUS_SECONDS`(0.45초) 동안 가운데로 이동시킨 후 한 번만 뜬다. 안내는 “상자 하나를 선택하세요!”이며 초기 “보상 상자”·“획득”·“놓친 보상”·“보상을 받았습니다.” 문구는 표시하지 않는다. 공개된 아이템 이름·수량은 유지한다. 닫기·다음 경기에서는 원래 카드 위치와 가시성을 복원한다. 연출 중 닫기는 즉시 끝 상태로 건너뛰며 보상 창을 바로 띄우고, 닫기로 자동 선택한 경우는 연출 없이 같은 지연 뒤 보상 창을 띄운다. 모션 감소 설정은 세 상자를 한 번에 열고 2초 대기 뒤 선택 카드만 즉시 중앙에 놓는다. 연출이 끝난 뒤 선택 상자는 `LEAGUE_CHEST_PICKED_GLOW_ALPHA`의 빛·광선을 유지한다.

### 2.5 리그 12팀 순위 변동 연출 화면 (`LeagueStandingsTransitionUI`)

매치 결산 후 현재 라운드의 결과가 12팀 전체 리그 순위표에 반영되는 과정을 시각화하는 **2단계 애니메이션 연출 모달**이다.

- 진입: `_UIScreenStateLogic:Navigate("OPEN_LEAGUE_STANDINGS_TRANSITION", payloadJson)` (`payloadJson`은 `{ settlement = ... }` JSON; 뷰 진입 시그니처는 `LeagueStandingsTransitionUILogic:Open(string payloadJson)`).
- 바인딩 구조: `ScreenRoot/Window/TierSeasonText`, `Window/StandingsPanel`(12팀 순위 행, 행마다 구간 띠 `ZoneIndicator`), `Window/StatusText`(1000폭 rich text), `Window/ActionButton`([확인]/[건너뛰기]), `ScreenRoot/SeasonRewardPopup`, `ScreenRoot/TierChangeCard`(`patch_league_tier_change_card.cjs`: Header/Title, Tiers/FromTier·Arrow·ToTier(Badge/등급별 5개, ToTier/Glow), Detail, NextSeason, ConfirmButton).
- 연출 및 애니메이션 (`LeagueStandingsTransitionAnimatorLogic`):
  - 이전 라운드 순위표 상태로 그려 둔 뒤, 화면 전환(`_UITransitionStatusLogic:IsIdle()`)이 끝나면 롤/슬라이드를 시작합니다(`PlayAnimationWhenSettled`, `UI_MOTION_TICK_SECONDS` 간격·`UI_TRANSITION_TIMEOUT_SECONDS` 상한, 로그 `DE-LEAGUE STANDINGS_ANIM_START`). 대기 중에 [건너뛰기]를 눌러도 즉시 최종 상태가 됩니다.
  - 구간 띠 색은 승격 녹색, 강등 붉은색(플레이오프 구간은 켜졌을 때만 하늘색)이며 `LeagueZonePresentationLogic.ResolveZone`이 서버의 `standingsTransition` 기준으로 정합니다.
  - 일반 라운드의 순위 변동 연출이 끝나면 하단 안내 문구는 비웁니다. 시즌을 끝내는 결산에서는 `시즌 종료, 실버 리그 승격 확정!` 같은 실제 판정(승격 녹·강등 적)을 표시합니다(`outcome.available`).
  - 연출 도중 `ActionButton`([건너뛰기])을 누르면 애니메이션을 즉시 완료 상태(최종 순위표)로 건너뜁니다.
  - 연출이 완료되면 버튼이 [확인]으로 전환됩니다.
- ACK 대기·복구: 5초마다 같은 settlement/request ID로 최대 2회 자동 재시도한다. 상한 뒤 확인 버튼을 복구하고 늦은 응답·명시 재시도에도 같은 ID를 유지한다. 명시 실패는 입력을 복구하며 완료·새 flow·종료는 대기와 추적을 정리한다. 같은 settlement의 중복 ACK는 서버 저장/보상을 반복하지 않는다.
- 서버 ACK 및 화면 복귀:
  - [확인] 클릭 시 즉시 버튼을 비활성화하여 중복 클릭을 방지하고, `LeagueSettlementFlowLogic:OnStage2ConfirmClicked()` → `RequestSettlementAck()` → `GameRequestBridgeLeagueLogic:RequestAcknowledgeLeagueSettlement` 순서로 서버에 전송합니다.
  - 서버 ACK 성공 후 시즌 보상이 있으면 `SeasonRewardPopup`, 이어서 시즌 종료 결산이면 `TierChangeCard`를 띄웁니다. 카드는 `승격!`/`강등`/`잔류` 제목, 이전 등급 ▶ 새 등급 배지(잔류는 새 등급 하나만 가운데), `{tier} {rank}위로 시즌 종료`, `다음 시즌은 {tier}에서 시작합니다`를 보여 주고, 승격이면 `PresentReward` 반짝임과 새 배지 후광을 함께 냅니다. 보상 창과 카드가 떠 있는 동안 뒤로가기·홈은 잠깁니다.
  - 마지막 확인 뒤 `FinishAcknowledgedFlow`는 결산 화면을 직접 닫지 않고 확인 버튼만 잠근 채 `returnAction`(리그 명시 진입 시 `OPEN_LEAGUE_ENTRY`) 또는 호출자 콜백(경기 직후 성장 큐, 자동 탐험 `SHOW_AUTO_SETTLEMENT`)으로 넘깁니다. 다음 route의 `OpenExclusive`가 결산 화면을 닫는다. ACK 이후 연출 예외는 완료를 한 번만 실행하고, 화면 이탈/새 flow는 늦은 콜백을 무효화한다. 후속 콜백 예외 또는 완료 뒤 결산 화면에 10초 이상 남은 경우 본부로 복구한다. 정상 성장 선택 화면으로 전환됐으면 이 복구는 실행하지 않는다. 자동 탐험은 비동기 `SHOW_AUTO_SETTLEMENT` 진입이 기존 job을 복원한 뒤 잡 ACK를 한 번 시작하고, 성공 이후 성장 큐/본부로 복귀한다. 전환 요청 직후에는 오래된 자동 화면의 ACK를 실행하지 않는다. 리그 결산 화면(`LEAGUE_MATCH_SETTLEMENT`·`LEAGUE_STANDINGS_TRANSITION`)에서 `OPEN_PRODUCT_HOME`으로 복귀할 때는 검은 페이드로 화면 교체를 가린다. 기존 `StartupBlackout`을 0.25초 동안 덮고, 완전히 검은 프레임 다음에 메인을 내부적으로 연다. 최소 2회 갱신과 0.15초를 기다린 뒤 0.25초 동안 검은 막을 걷는다. 모션 최소화 설정에서도 완전한 가림과 렌더링 대기는 유지한다. ACK·보상·성장 처리는 기존 순서를 유지한다.

## 3. 공통 화면 상태

```text
CLOSED → LOADING → CONTENT
                 ├→ EMPTY
                 └→ ERROR

CONTENT → SUBMITTING → CONTENT 또는 ERROR
```

- LOADING과 SUBMITTING 중 같은 mutation 버튼을 비활성화한다.
- 재화, 소유권, 탐험 진행과 보상을 optimistic update하지 않는다.
- stale version은 최신 snapshot과 가능한 행동을 다시 받아 렌더링한다.
- timeout 뒤 새 action ID로 mutation을 자동 반복하지 않는다.
- 내부 용어인 CAS, payload, 서버 권위, 저장 key는 사용자 문구에 노출하지 않는다.

## 4. 탐험 진입 흐름

```text
탐험하기 → HeadquartersExplorationEntryLogic이 DISPATCH_OVERVIEW를 한 번 조회
→ 슬롯에 남은 세션 탐험 없음: 던전 선택 + 자동탐험 체크 → 출전 대원 선택
  → 체크 해제: 수동 출전 / 체크: 자동 AI 설정 후 출전
→ 슬롯에 남은 세션 탐험 있음: 자동 정리(대기 replay ACK / 완료 claim / 수동 ABANDON_RUN / 자동 ACK·CANCEL)
  → 미확인 DISCONNECT_ABANDON 안내 → 확인 상태 저장 성공 후 던전 선택(재접속에도 같은 건 재표시 없음)
  → 정리 후 던전 선택으로 이동
```

### 4.1 본부 탐험 진입 정리

- `ExpeditionDispatchUILogic.OpenWithPurpose`의 nil/빈 payload는 일반 탐험 진입이며 JSON 디코더를 호출하지 않는다. 비어 있지 않은 전달값만 검사하고 유효한 `purpose=ALLIANCE_WAR`·allianceId가 있을 때 연맹전 모드를 설정한다. 일반 `Open`과 목적별 진입은 이전 목적·연맹 ID를 모두 지운 뒤 시작한다. 잘못된 비어 있지 않은 JSON의 오류 기록은 유지한다.
- 이어하기 팝업(`ExplorationEntryUI` R1 S 팝업)과 본부 `진행중` 배지·`ResumeCard`는 모두 제거되었다. 세션 내 수동 이탈은 run 액션(포기/정산)으로만 하며 뒤로가기 버튼은 없다.
- `HeadquartersExplorationEntryLogic`이 `DISPATCH_OVERVIEW`를 한 번 조회한다. 슬롯에 남은 세션 탐험이 있으면 자동으로 정리(대기 replay ACK / 완료 claim / 수동 `ABANDON_RUN` / 자동 ACK 또는 CANCEL)한 뒤 던전 선택을 연다. 없으면 곧바로 `OPEN_DUNGEON_EXPEDITION`으로 이동한다.
- 접속 종료로 폐기된 판이면 `DISCONNECT_ABANDON` 안내를 종료 건당 한 번 확인받고 서버 저장 성공 후 던전 선택으로 연결한다. 확인 상태는 재접속·Maker 재실행에도 유지하고, 새로운 접속 종료 건은 다시 안내한다. 저장 실패·시간 초과에는 확인 완료로 간주하지 않는다. 시작 시 대기 전투를 자동으로 다시 열지 않으며 시작 라벨은 `탐험 계속하기`로 표시하지 않는다.
- 던전 미리보기는 흰색 틴트·불투명도 100%로 표시한다.

### 4.2 던전 선택

- 던전 테마 순서는 숲 → 설원 → 용암 → 협곡 → 유적이다(2026-10-03 사용자 지정). 일반 던전의 권장값과 적 역할별 HP·공격 성능을 이 순서로 재배치했으며 화면은 등급별 `recommendedPower` 오름차순으로 표시하고 동률이면 `dungeonId`로 정렬한다. 변이 던전도 저작 카탈로그의 같은 테마 순서로 표시하되 요일별 개방 일정·권장값12000은 유지한다. 표시 정렬은 `ExpeditionDispatchUILogic.LoadCatalog`, 저작 순서는 `master/live_dungeon_catalog.json`과 `ContentThemeData.sortOrder`가 담당한다.

현재 출정은 진행 탐험으로 직접 복귀하거나 DUNGEON→MEMBERS의 두 단계로 진입한다. 사용하지 않는 구 SquadStep 표면59개와 바인딩은 제거했고 작성 엔티티는130개다. 과거 방문 이력의 SQUADS는 DUNGEON으로 복원하며, 실제 소대·대원·작업 데이터 및 정상 복귀/정산 정책은 그대로 둔다.

- 등급5개와 던전5개 행의 실효 높이는88, 세로 간격은16이다. 던전 스킨의0.4 배율은 유지한다. 대원 편성 도구막대5개도 높이88이며 드롭 팝업의 닫기는88×88, 제목과 분리된 목록 viewport는438×330이다(2026-09-28, 위에 보유 스킬 줄 추가). 가상 목록 셀과 선택/서버 데이터 계약은 바꾸지 않는다.
- 상단 단계 번호 표시(`ProgressRail`)와 연결선은 표시하지 않는다.
- 하급·중급·상급·최상급 등급과 테마 던전을 선택한다.
- 각 등급의 테마 던전 5개를 세로 5줄로 한 페이지에 모두 표시한다. 페이지가 하나일 때는 등급 버튼에 페이지 번호를 표시하지 않는다.
- D1의 좌측 등급·중앙 5줄 던전 목록에 D2 형태의 우측 상세 패널을 결합한다. 상세에는 큰 보스 이미지, 일반·정예 몬스터 이미지 그리드, 테마·노드 수·던전 유지 틱·권장 전투력·경쟁 소대 수를 표시한다. 별도 던전 이미지는 추가하지 않고 기존 선택 배경 전환을 유지한다.
- 몬스터/보스를 클릭(모바일 탭)하면 드롭 아이콘과 이름의 세로 목록을 연다. 마우스 오버만으로는 열지 않는다. 선택 등급의 BASE 드롭 중 확률이 0보다 크고 등급 제한을 충족하는 항목을 중복 제거한다. 숨겨진 보스·차원 보스의 별도 드롭을 일반 보스 보상으로 섞지 않는다.
- 선택된 등급·던전은 색과 marker로 명확히 구분한다.
- 등급과 던전은 각각 단일 선택 그룹이다. 실제 `SelectedGrade` 및 `SelectedDungeon.dungeonId`와 일치하는 버튼만 선택 강조색을 사용하고, 나머지 버튼은 모두 같은 중립 배경 RUID·배경색·글자색을 사용한다.
- hover·pressed·포커스 표현은 일시적인 입력 피드백이며 저장된 선택 강조를 대신하지 않는다. 목록의 첫 항목에 별도 배경 리소스나 정적 색상을 적용하지 않는다.
- 등급을 변경하면 기존 던전 선택과 던전 강조를 함께 해제한다.
- **순차 개방(2026-10-11)**: 일반 던전 20개는 등급을 가로질러 한 줄 순서(`gradeOrder` → `recommendedPower` → `dungeonId`, 화면 정렬과 같음)를 이룬다. 처음에는 `DUN_LOW_FOREST`만 열려 있고, 직전 던전의 MAIN 보스를 기여도 `DUNGEON_UNLOCK_BOSS_CONTRIBUTION_BP`(3000bp=30%) 이상으로 처치하고 정상 탈출(포트·중앙 관문·보스 탈출)한 STANDARD 탐험이 정산되면 다음 던전이 열린다. 비상 탈출·포기·전멸·시간 초과·연습·리그 소대는 기록하지 않는다. 변이·리그·연맹전·챔피언스는 잠그지 않는다(변이는 요일 규칙만 유지). 판정·순서는 `DungeonUnlockPolicyLogic`, 서버 투영은 디스패치 데이터의 `dungeonUnlocks{schemaVersion,lockedDungeonIds,unlockedCount}`(세션 캐시되는 정적 던전 행과 분리)다. 잠긴 행은 이름을 회색으로 남기고 요약 대신 `LockIcon`(`UI.FACILITY_SLOT.LOCKED`)과 `LockLabel`(`ui.dispatch.locked`)을 켜며 `UI.DISPATCH_CHOICE.DISABLED` 표면·`ButtonComponent.Enable=false`·`SelectDungeon`의 `IsDungeonAvailable` 검사로 클릭·늦은 콜백·방문 이력 복원 모두 선택하지 않는다. 자식은 `tools/msw/builders/patch_dispatch_unlock_lock.cjs`가 만든다. 서버가 잠긴 던전 시작을 `DUNGEON_LOCKED`로 거부하면 `ui.dispatch.locked_error`를 표시한다. 렌더 시 `[VRF] DE-DISPATCH LOCK_RENDER grade= unlocked= locked=`를 남긴다.
- 던전 선택 배경은 실제 노드 지도와 같은 PresentationAssetData의 DUNGEON.<dungeonId>.MAP_BACKDROP을 사용한다. DungeonStep/BackgroundClip에서만 표시하며 기준 크기 936×600·중심 (-250,0)으로 중앙 콘텐츠의 왼쪽 영역에 제한한다. 우측 상세 패널 시작 x=260보다 왼쪽 x=230에서 끝나고 상단 제목바와 하단 Footer를 침범하지 않는다. 배경만 마스킹하며 목록·툴팁·상대 정보는 마스크 밖에 둔다.
- 수동 탐험 지도는 `PresentationAssetData`·`PresentationAssetVariantData`의 `MAP_BACKDROP`를 조회한다. 숲·설원·유적의 하급·중급·상급·최상급 던전에는 각각 `10_soft_patchwork.png` (`2d6415b1f6af4af5a16e389e84eb9bcd`), `03_rock_pockets.png` (`f36faa11907148bda59feb09e12da865`), `05_marble_cells.png` (`634c47c6a00442dcbfa806f51fe38720`)를 적용한다. 원본은 `SourceAssets/MapBackdropTopDownAB_20260929/ThemeTerrainMixedV3_20261001/`에 있으며 D3vBO 그룹 `sprite/background`에 등록했다.
- 협곡은 V4 `canyon/10_soft_terraces.png` (`b0e57e07ca724df5ba5408b27a19a1bd`), 화산은 `volcano/06_solid_vents.png` (`55095f599dfd486595f6b32b0a7570df`)를 각각 모든 등급의 `MAP_BACKDROP`·`MAP_REPEAT_BACKDROP`와 PC·Mobile variant에 적용한다. 협곡의 저장 호환 ID는 `DUN_<grade>_UNDERWATER`, 화산은 `DUN_<grade>_LAVA`다. 원본은 `SourceAssets/MapBackdropTopDownAB_20260929/ThemeTerrainReliefV4_20261001/`에 보존한다.
- 같은 던전의 선택적 `MAP_REPEAT_BACKDROP`가 있으면 `GraphClip/TerrainLayer`의 정사각형 9개를 재사용한다. `ApplyMapCamera()`가 그래프와 배경에 같은 이동량을 적용하며, 배경 좌표만 타일 한 변으로 감싼다. 타일 한 변은 현재 클립 너비·높이의 최댓값이며 정사각 원본을 유지한다. `TerrainLayer` 전체는 `ownsEntityLayout` 포트로 공통 가로 확대에서 제외한다. `MANUAL_DUNGEON`·`AUTO_REPLAY`·`MINIGAME_TEST_RUN`의 최종 배치 포트가 클립 크기 보정 직후 `RefreshTerrainLayout()`을 호출해 마지막 카메라 위치로 재배치하므로, 해상도를 바꾼 뒤 노드를 이동해야만 타일 간격이 복구되는 일이 없다. 화면 재생성 시 다시 연결하며, 캐시 크기가 같아도 실제 타일의 너비·높이가 달라졌으면 정사각 크기를 복구한다. 현재 5개 테마의 모든 등급 20개 던전에 반복 행이 있다. 반복 행이 없는 별도 던전은 기존 고정 배경을 사용한다. 원본 이미지의 경계 연결 품질은 반복 이동 미리보기에서 별도로 판단하며, 이동 구현만으로 완전한 무봉제 연결을 보장하지 않는다.
- `DUN_LOW_UNDERWATER`는 저장·FK 호환 ID이며 현재 표시는 `바람의 협곡`, 테마는 `CANYON`이다. 위 배경은 던전 선택 패널용이며 최초 실행·탐험 진입 일러스트(`LoadingScreenData`)와 별도다. 실제 조회는 `PresentationAssetData`의 `MAP_BACKDROP` 행을 따른다.
- 이 자산은 `sprite` 타입이며 `ExpeditionDispatchUI/ScreenRoot/Window/Content` 엔티티의 `SpriteGUIRendererComponent.ImageRUID`로 적용한다.
- 다른 등급 선택 또는 탐험 선택 화면 종료 시 `Content.ImageRUID`는 항상 `c26a3cc43a2347979a54ad4d35292271`로 복원한다. 런타임 `DataRef` 문자열을 다시 읽어 복원값으로 쓰지 않는다.
- 던전 카드를 누르면 상세와 현재 소대 전투력을 먼저 갱신하며, 하단 `선택완료`를 눌러야 출전 대원 선택으로 이동한다.

### 4.3 출전 대원 선택

- 같은 화면 상단의 프리셋 1·2·3 중 저장할 슬롯을 고르고, 대원 3명을 선택한 뒤 `저장하기`를 누르면 해당 슬롯을 저장·덮어쓴다. 빈 슬롯 선택은 현재 선택을 유지한다. 저장된 슬롯을 누르면 대원 카드 선택을 복원한다. 미보유·출정 불가 대원은 선택에서 제외하고 안내하며 자동 대체하지 않는다. 프리셋 저장은 출정을 시작하지 않으며, 실제 출정은 기존 `선택완료`로 확정한다. 계정에 대원 ID와 순서를 영구 저장하고 현재 장비·상태는 불러올 때 적용한다.

- C5의 상단 도구 영역·좌측 갤러리·우측 소대 분석 배치를 따른다. 불투명 바깥 패널 안에 프리셋 도구 패널과 캐릭터 그리드 패널을 배치하며 우측 던전 상세·소대 분석 패널도 불투명으로 표시한다. 몬스터·드롭 아이콘은 원색과 알파 1을 사용하고 드롭 팝업은 불투명 패널로 표시한다. 하단의 기존 번역 바인딩은 `LocalizedUIBindingCatalogLogic`이 새 Footer 경로로 대응한다. 하단 `Content/Footer`는 본문과 같은 Safe Area 가로 보정을 받고, 탐험 기록과 선택완료를 좌우 끝의 동일한 높이에 배치한다. 탐험 기록은 DUNGEON에서만 표시한다. `RecycleScrollView`와 기존 카드 디자인을 재사용한다. 카드는 세로형(높이 206)으로 초상화를 위에, 이름·레벨과 전투력을 그 아래에 둔다. 한 줄 카드 수는 `UIPresentationRuleData.DISPATCH_MEMBER_GRID_COLUMNS`(5)이고, `UISafeContentLayoutLogic.FitMemberGrid`가 실제 목록 폭에서 좌우 여백 14를 뺀 폭을 열 수로 나눠 카드 폭을 정하므로 화면 비율이 달라도 좌우가 비지 않는다(944폭 기준 178, 1920×1080에서 약 201). 카드는 왼쪽부터 채운다(`ChildAlignmentType` 0, 5명 미만이어도 가운데 정렬하지 않음). 위 여백 20으로 첫 줄이 목록 테두리에서 떨어지고, 460높이에 2줄과 3번째 줄 일부가 보인다(2026-10-11, `patch_dispatch_member_card_grid.cjs`). 마우스 휠은 커서가 목록 사각형 안에 있으면 카드 위에서도 동작한다(`ScrollLogic.HandleWheelScroll`; 카드 버튼이 포인터를 가져가 목록이 나감 이벤트를 받던 문제). 숨긴 계층·상위 CanvasGroup의 입력 잠금·비활성 리사이클러는 제외하고, 매 입력의 실제 UIGroup 형제 순서로 앞쪽 목록을 선택한다. 목록이 뷰포트에 딱 맞아 스크롤 범위가 0이었던 뒤 대원이 늘어도, `RecycleScrollView.NormalizeScroll`이 이전 스크롤 비율을 0으로 처리해 0÷0 NaN 좌표(`LEA-3021`)로 카드가 사라지지 않는다. 카드 바탕은 본부 치료소·챔피언십 버튼과 같은 그림(`home-ref-button-volume-v2`)을 0.4배로 줄이고 9분할 경계(좌우·위 18, 아래 20)를 넣은 전용 파츠 `UI.DISPATCH_MEMBER_CARD.AVAILABLE`, 선택은 같은 그림의 금색판 `UI.DISPATCH_MEMBER_CARD.SELECTED`다(2026-10-11, `generate_dispatch_card_parts.py`, D3vBO 등록). `ApplyDispatchRosterCard`가 매 바인딩에서 이 파츠를 Sliced로 그린다. 459×156 버튼 파츠를 Simple로 늘리면 위아래 테두리만 두꺼워졌다. 2026-10-11부터 리그 출전 편성(`LeagueEntryUI`)도 같은 대원 선택 단계를 복사해 같은 카드(`MemberSelectionPanelPresenterLogic.ApplyMemberCell` → `ApplyDispatchRosterCard`)와 같은 5열 맞춤(`leagueMemberRecycler` 포트)을 쓴다(§2.2). 별을 그리는 `ApplyRosterCard` 본문은 공용 `UI.DISPATCH_ROSTER_CARD.*`를 유지한다.
- 잠긴·비개방 던전 줄은 `UI.DISPATCH_CHOICE.DISABLED`를 쓴다. 2026-10-11부터 일반 던전 버튼(`button-secondary`)을 회색으로 바꾼 사본(9분할 40px)이라 모양이 같다. 이전의 메이플 기본 회색 버튼은 Sliced에서 양 끝 캡이 두껍게 보였다. 열 수는 안전 영역의 실제 목록 폭에 맞추되 최대 4열로 제한하며, 별도 선택 3칸은 숨긴다. 목록 폭은 `UISafeContentLayoutLogic`만 정하며 다른 경로가 쓴 폭을 원본 폭으로 채택하지 않는다. 채택하던 시절에는 944가 1167→1278로 누적되어 목록이 바깥 패널 왼쪽을 뚫고 소대 분석 패널 밑까지 넓어졌고 튜토리얼 강조 영역도 같이 넓어졌다. 선택 상태는 공용 대원 렌더러의 청회색 기본·금색 선택 파츠 RUID로 표시한다.
- 추천 선택은 출정 가능한 대원 중 전투력 상위 3명을 고른다. 우측에는 선택 전투력/권장 전투력과 장비 적용 6능력치 합계를 가로 게이지와 수치로 표시한다. 전투력은 권장값 대비 비율, 6능력치는 공통 눈금(최소 40, 가장 큰 합계를 20 단위로 올림)을 사용하며 기준 문구는 표시하지 않는다. 선택 대원의 장비 목록은 표시하지 않는다. `장비변경`은 정비하기 캐릭터 갤러리를 열며, 뒤로가면 던전·선택 대원·자동탐험 상태를 복원하고 최신 장비 데이터를 다시 읽는다. 정비에서 대원 선택으로 복귀할 때 던전 선택 단계를 다시 열지 않고 기존 화면을 유지하며, 대원 데이터·목록·최종 배치 갱신이 끝난 뒤 페이드한다. 데이터에 없는 시너지 효과를 만들지 않는다.
- 대원 목록은 전투력(`character.power`) 높은 순으로 정렬하고, 같으면 이름·ID 순이다(2026-10-11, `ExpeditionDispatchSelectionPolicyLogic.BuildRosterCharacters`; 시작 화면 카드 예열도 같은 순서).
- 좌측 대원 카드는 이름 아래에 잠재력 별 대신 전투력을 `전투력 1234` 형식으로 표시한다(2026-10-11). 값은 소대 분석·추천 선택과 같은 공개 전투력 `character.power`(부상 미반영 표시값)이며 선택 카드는 이름과 같은 남색 글씨다. `ExpeditionDispatchRosterPresenterLogic.ApplyDispatchRosterCard`가 공용 `ApplyRosterCard`를 그대로 실행한 뒤 `AbilityRating`을 숨기고 `ItemTemplate/PowerText`(`patch_dispatch_member_card_power.cjs`)를 채운다. 리그 출전 카드(`ApplyRosterCard` 직접 호출)와 정비 갤러리(`MaintenanceDetailLayoutLogic`)는 잠재력 별을 유지하고, 우측 선택 대원 상세의 별도 유지한다.
- 대원 선택·해제 시 기존 셀과 아바타를 유지하고 선택 표시·소대 분석만 갱신한다. 목록 진입과 서버 대원 데이터 갱신 때만 셀 목록을 재구성한다.
- 대원 목록 화면이 켜질 때마다 `CASCADE_ITEM` 순차 등장 효과를 재생한다. 뒤로 이동 후 재진입도 포함하며 선택·해제와 화면 내 데이터 갱신에서는 재생하지 않는다. 카드 크기는 유지하고 각 카드 높이의 1/4 아래에서 제자리로 떠오르며 OUT_QUAD 페이드인한다. 카드별 이동 시간은 0.32초, 페이드인은 0.2초, 등장 간격은 0.035초이며 마지막 카드의 시작 지연은 최대 0.25초다. 공용 `Cascade`의 `riseHeightRatio` 옵션을 사용한다. 다른 단계로 나갈 때는 페이드아웃 없이 즉시 숨기고 진행 중 모션을 취소한다.
- 정확히 3명을 골랐을 때만 `선택완료`를 활성화한다.
- 서버 저장이 성공하면 자동탐험 체크 해제 상태는 수동 탐험으로 바로 출전하고, 체크 상태는 기존 자동탐험 AI 설정 화면으로 이동한다.

### 4.4 자동 탐험 설정

- `AutoExplorationUILogic.Open`은 이전 작업 표시를 초기화하고 서버 `GetAuto` 조회가 완료될 때까지 파견 버튼을 비활성화한다. 현재 소대의 `NONE` 응답에서만 새 파견을 허용하며, live 작업은 저장된 공용 노드맵으로 복귀하고 기존 비-live CLAIMABLE은 결과 받기를 표시한다. 파견 실패나 `AUTO_JOB_ACTIVE` 응답 뒤에도 상태를 다시 조회해 남은 작업으로 복구한다. 일반 자동 정산은 결과 화면의 복귀 요청에서 `AcknowledgeAuto` 성공으로 완료 job을 해제한 뒤 캐릭터 성장·스킬 선택·원정대 레벨 안내 큐를 시작하고, 빈 큐도 출정 화면으로 복귀한다. ACK 실패 시 결과와 job을 유지하여 복귀 버튼으로 재시도하며, 성장 큐가 ACK를 건너뛰어 출정 화면으로 직행하지 않는다.
- 화면은 블루스카이 입체 파츠를 쓴다(`node tools/msw/builders/patch_auto_exploration_blue_soft.cjs`). 유광 창(`panel-window`)과 짙은 파란 제목 띠(`BlueSkyHeader`) 위에 흰 제목을 두고, 띠 양 끝에 사각 닫기·도움말 버튼(실제 88px, 52px X·? 아이콘)을 둔다. 72px 띠보다 위아래로 8씩 걸친다. 0.75배 축소 표시는 터치 영역까지 66px로 줄여 2026-10-03에 없앴다. 대기·설정·재생·완료 패널은 1240×720 밝은 `panel-content`이며, 주 목표·행동 성향·토큰 묶음은 밝은 행(`panel-row`) 위에 놓고, 각 행의 왼쪽 위에 남색 소제목(`PrimaryCaption`·`BehaviorCaption`·`TokenCaption` = `ui.auto.group.primary/behavior/token`)을 단다. 아래 요약 줄(`DirectiveText`)은 던전 이름과 선택 지침만 표시하며 내부 소대 ID(`squad-01`)는 노출하지 않는다(2026-10-03).
- 전략 버튼은 네이비 유광(`UI.BLUE_BUTTON_SAFE.SECONDARY`, 흰 글자)이고, 선택된 전략은 노란 선택 버튼(`UI.BLUE_BUTTON_SAFE.ACCENT`, 남색 글자)으로 바뀐다. `UI.AUTO_STRATEGY.*`는 공용 팝업 버튼의 던전 원본 스킨으로 남아 있어 바꾸지 않는다. 파견·결과 받기·재생 완료·복귀는 강조 버튼(`button-primary-safe`)이다. 밝은 패널의 설명·전략 요약·결과 본문은 짙은 남색이며 버튼 글자는 외곽선 없이 표시한다.
- `수동 탐험`: 행동 정지점마다 직접 선택한다.
- `자동 탐험`: 지침과 예상 진행 정보를 확인하고 파견한다. 현실 시간의 완료 대기를 하지 않으며, RUNNING 작업의 다음 행동을 서버가 저장한 뒤 지도와 전투를 재생하고 탐험 종료 후 정산한다.
- 자동 탐험 설정은 `주 목표`, `행동 성향`, `토큰 사용`을 서로 다른 카드 영역으로 묶고, 선택한 소대·던전·전략 요약을 파견 버튼 위에서 즉시 갱신한다.
- 미수령 `CLAIMABLE` 작업 복구 화면에서는 새로고침보다 `결과 확인`을 강조하며, 기존 비-live 작업의 취소 행동은 별도 위험 색으로 분리한다. 새 live 작업은 수동 전환 뒤 정상 포기 경로를 사용한다. `CLAIMABLE`은 미정산 작업 상태이며 모든 계산·보상 지급이 이미 끝났다는 뜻은 아니다.
- 완료 아카이브의 요약 리플레이에서는 속도 제어와 `다음 행동`·`재생 완료`를 서로 다른 행에 배치한다. 신규 live 작업은 아래 `Live 자동 탐험과 전투 재접속` 경로로 진행하며 이 완료 리플레이의 조작을 사용하지 않는다.
- 전략 버튼은 현재 선택한 전략 하나만 노란 선택 이미지로 강조한다. 보물 탐색·보물 사냥꾼은 같은 보물 버튼에서 전환하며 어느 쪽이든 그 버튼을 강조한다. 사냥·회피·협력 버튼은 공개 라이벌 소대를 대상으로 하는 설정이며, 선택 가능한 라이벌이 없으면 `대상 없음`을 표시하고 비활성화한다.
- 완료 아카이브의 자동 탐험 노드맵 재생 중에는 지도 오른쪽 위에 주황색 `AUTO`와 그 위의 순환 화살표 아이콘을 표시한다. `ScreenRoot/Window/AutoProgress`를 창 왼쪽 위 기준 (1280,44 / 120×100)에 배치한다. 글자는 고정하고 아이콘만 시계 방향으로 3초에 한 바퀴 회전한다. 수동 탐험·전투 화면·탐험 종료·화면 이탈 시 숨기고 회전각을 초기화한다. `ManualExplorationUILogic.OnUpdate`가 현재 `AUTO_REPLAY` 화면 소유권과 탐험 세션·별도로 바인딩한 지도 가시성으로 표시 여부를 결정한다. 신규 live 진행의 화면 소유권은 `MANUAL_DUNGEON`이므로 이 아이콘의 표시 조건과 구분한다.

### 4.5 변이 던전 난이도 편집 팝업 (`MutationDifficultyEditUI`)

- 던전 선택(§4.2)의 변이 등급에서 **[난이도 편집]**으로 여는 ClientOnly 모달이다. `ExpeditionDispatchUILogic`이 `_MutationDifficultyEditUILogic:Open(dungeonId, currentConfig, callback)`을 호출하고, 적용 시 받은 config를 그대로 파견·출전 흐름에 넘긴다. 이 화면은 새 서버 RPC를 만들지 않으며 확정값은 기존 출전 요청의 `mutationDifficulty`로 전달된다.
- 항목·난이도 점수·보상 계수는 공개 `MutationDifficultyOptionData`·`MutationRuleData`가 소유하며 `MutationDifficultyPolicyLogic`이 카탈로그에서 읽어 계산한다. 팝업은 계산 결과를 표시하고 자체 수치 표를 복제하지 않는다.
- 화면 루트는 기본 비활성이며, 열 때 전달받은 config(없으면 `GetDefaultConfig`)로 초기화한다. `적용`은 콜백을 호출한 뒤, `취소`·`닫기`는 콜백 없이 닫는다. `OnEndPlay`에서도 닫는다.
- 선택된 버튼은 허브 공용 노란 선택 파츠(`UI.BLUE_BUTTON_SAFE.ACCENT`)에 남색 글자, 나머지는 유광 `SECONDARY` 파츠에 흰 글자다(`SetButtonState`). 이전에는 유광 버튼에 짙은 남색·파란 `Color`를 곱해 비선택 버튼이 거의 검게 보였다(2026-10-03).
- 배치(`patch_mutation_difficulty_layout.cjs`, 2026-10-03): 창은 1600×900이다. 제목 띠 아래 밝은 `panel-content` 칸 두 개(각 740×500)를 둔다. 왼쪽 칸은 몬스터 기본 등급 4개, 환경 제약 3개, 경쟁 탐험대 1개다. 오른쪽 칸은 방어력·마법 저항·공격력 행(행 이름 + 4단계)이다. 아래에 점수 요약 두 줄과 취소·적용(300×88)을 둔다. 모든 선택 버튼은 터치 최소 높이 88이며 긴 문구는 18까지 자동 축소한다. 이전 860×750 창은 버튼 높이가 36~52였고 `+100%(3)`이 두 줄로 깨졌다.
- `SummaryScoreText`는 `최종 난이도 점수: +N점`, `SummaryBuffText`는 `경험치 +N% · 드롭률 +N% · 메소 +N%`를 표시한다.
- 팝업 노드·좌표는 UIBuilder로 저작하고 옵션·점수·보상 계산은 위 Logic이 소유한다. 변이 던전의 기획 수치·진입 플로우는 [부록 10. 던전 탐험 상세](10_Dungeon_Exploration_Details.md)의 변이 던전 절을 따른다.

| 영역 | 선택 | 난이도 점수 |
|---|---|---|
| 몬스터 등급 | 하급 / 중급 / 상급 / 최상급 (기본 상급) | 0 / 2 / 5 / 9 |
| 제약 | 보급 부족 — 시작 보급 50·최대 70 | +3 |
| 제약 | 함정 과부하 — 함정 피해 200% | +2 |
| 제약 | 회복 감소 — 휴식 회복 -50% | +2 |
| 물리 방어 | 없음 / +30% / +50% / +100% | 0 / 1 / 2 / 3 |
| 마법 저항 | 없음 / +30% / +50% / +100% | 0 / 1 / 2 / 3 |
| 몬스터 공격력 | 없음 / +20% / +40% / +80% | 0 / 1 / 2 / 3 |
| 라이벌 강화 | 라이벌 전투력 +25%·속도 +1 | +2 |

보상 계수는 점수당 경험치 +5%·드롭률 +3%·메소 +4%다. 몬스터 등급·제약·스탯 옵션 라벨과 요약 문구는 `LocaleAdventureData.csv`의 `ui.manual.mutation.*` 키를 사용한다. `MutationDifficultyPolicyLogic`·`MutationDifficultyEditUILogic`은 `_PresentationCopyCatalogLogic:Text`로 현재 언어의 문구를 해석하며, 문구 변경 시 LocaleDataSet과 `ContentLocaleKeys.csv`를 함께 유지한다.

## 5. 출전 대원 편성

- 탐험 출발은 `OPEN_DUNGEON_EXPEDITION`으로 `ExpeditionDispatchUI`에 진입하며, 던전 선택과 대원 선택 단계에서 진행한다.
- 던전 선택 단계 안내(`DungeonStep/Guide` "등급과 던전을 선택하세요")는 다른 패널 제목과 같은 굵은 남색 글씨로만 표시한다. 바탕 `panel-row-ivory`는 9-slice 정책상 통이미지라 930×44 띠로 늘리면 납작한 크림색 바가 되어 끈다(`patch_dispatch_guide_heading.cjs`, 2026-10-03). 초기 조회 중 안내는 Maker·릴리즈 공통으로 하단 `Content/Footer/StatusText` 한 곳에만 표시한다. 하단 안내는 Footer 중앙(x=0)에 맞추며 상단 `StepText`는 로딩 중 비운다. 데이터 준비 후 상단의 던전 선택·대원 선택 단계 표시는 유지한다. 출발 데이터를 받아 던전 단계로 들어가면 하단 상태 문구의 `운용 중인 소대를 불러오는 중...`을 비운다(이전에는 소대 카드 제거 뒤 갱신 경로가 없어 계속 남았다).
- 독립 레거시 `SquadScreen`과 하위 UI 엔티티, `ExpeditionFormationPresenterLogic`, `OpenSquadFormation`, `OPEN_SQUAD_FORMATION` 액션은 제거했다. 방문 기록·UUID 바인딩·레이아웃 등록·UI 생성 스크립트도 해당 화면을 복원하지 않는다.
- 등록되지 않은 기본 화면 키는 `ShowBase`·`ForceBase`와 presentation `SetScreen`에서 현재 화면 소유권을 변경하기 전에 거부한다.
- 현재 탐험 출발 화면의 대원 선택·잠금 판정 및 서버 `SetSquad` 처리 계약은 유지한다. 레이드·챔피언스 등 특수 편성도 별도 현행 경로를 유지한다.

### 5.1 대원 현재능력·잠재력 표시

대원 별은 승급 표시 대신 0~100 현재능력·잠재력 표시를 사용한다. 별 5개를 항상 배치하며 금색 현재능력과 밝은 잠재력 윤곽은 각각 `clamp((value - (index - 1) * 20) / 20, 0, 1)`로 왼쪽부터 연속 채운다. 1단위 변화를 10단위로 내림하지 않는다. 잠재력을 넘는 영역만 `Unavailable`의 짙은 색 실루엣을 오른쪽부터 채워 표시한다(`FillOrigin=1`). 잠재력 90은 마지막 별의 오른쪽 반쪽만 어둡게 채운다. `Potential`은 밝은 배경에서도 구분되는 회청색 윤곽으로 표시하며 남은 성장 여지의 내부는 비워 둔다. 승급 차수는 별도 문구(`%s차`·`승급 N`)로 표시하지 않으며, `Lv.N`(1~50) 레벨이 차수를 함축한다.

`CharacterAbilityStarPresenterLogic`이 대원 관리 갤러리·빠른 정보·상세, `ExpeditionDispatchUI` 우측 상세, `TransferMarketUI` 목록·상세, `RecruitRevealUI` 새 대원 계약 연출(스카우트·이적 도착)을 공통 렌더링한다. 카드 재사용·선택 변경 때 다섯 칸 모두 갱신하며 대상 또는 능력 데이터가 없으면 `AbilityRating`을 숨긴다. 계약 연출은 정보 패널이 들어온 뒤 잠재력 칸을 먼저, 현재 능력 칸을 나중에 차오르게 그리며 금색 별이 하나 찰 때마다 `RECRUIT_STAR_POP`을 낸다. 별 자식의 입력 감지는 끈다. 상세 숫자는 원본 값을 유지한다. 출정 대원 선택 카드(296×200)는 왼쪽 아바타·오른쪽 이름의 가로 배치라 별을 카드 아래 가운데가 아닌 이름 열 아래(중앙 기준 64, -36)에 둔다(2026-10-03 플레이테스트 "캐릭터 별 위치", `patch_dispatch_member_card_stars.cjs`). 2026-10-11부터 탐험하기 출정 카드와 그것을 복사한 리그 출전 편성 카드는 같은 자리에 별 대신 전투력(`PowerText`, `ui.dispatch.roster.member_power` + 공개 전투력 `character.power`, 소대 분석의 선택 전투력과 같은 값)을 표시한다(§4.3).

금색과 윤곽은 그룹 D3vBO에 등록한 생성 sprite이며 `PresentationAssetData`의 `UI.CHARACTER_ABILITY.GOLD`·`OUTLINE`으로 교체한다. `Type=Filled`·`FillMethod=Horizontal`·`FillOrigin=0`은 별 그림의 일부를 가리는 용도이며 별 자체의 폭을 줄여 변형하지 않는다. 부분 채움은 PNG의 투명 좌우 여백을 제외한 실제 그림 범위로 FillAmount를 보정한다. 현재 캔버스 폭 1254px·별 좌측 87px·유효 폭 1080px이며, 0은 숨김, 100%는 전체 표시한다. 바 형태의 9-slice 게이지와 별의 그림 채움은 별개다. UI 재생성·테마 패치 후 `node tools/msw/builders/author_character_ability_stars.cjs`를 실행해 공통 계층을 적용한다.

## 6. 수동 노드맵

- 지도는 화면의 중심과 대부분의 면적을 사용해 크게 표시한다.
- 보급품·기동력·폐쇄·탈출 포트 상태는 화면 상단의 한 줄 chip 체계로 표시한다.
- **던전 시간 아이콘(2026-10-07)**: 우측 상단 `ClosureChip`은 생성한 금빛 원형 시계와 남은 숫자를 표시하며 ‘틱’ 글자는 생략한다. `PortStatusBadge`도 같은 시계를 사용하고 개방 안내 아래에 남은 숫자를 표시한다. 포트가 열리면 포트 시계를 숨기고 기존 탈출 안내를 표시한다. 구버전 행동 기반 카운터의 단위와 서버 시간 계산은 유지한다. 두 시계는 원본 비율을 유지하고 입력을 받지 않는다.
- **보급품 부족 표시(2026-10-07, 2026-10-11 위치·툴팁 변경)**: 실제 보급품이 20 이하이면 `SupplyChip/SupplyWarning`에 노란 삼각형·검은 느낌표 아이콘(52×52)을 식량 바 오른쪽 끝 안쪽(오른쪽 여백 6px)에 표시한다. 20 초과·보급품 정보 없음·세션 리셋에서는 숨긴다. 표지판은 `UITouchReceiveComponent`로 마우스를 올리면(모바일은 탭으로 토글) 바 위 오른쪽 정렬 560×100 툴팁 `SupplyChip/SupplyWarningTip`에 "현재 식량이 부족합니다! 탐험대가 쓰러지기 전에 휴식노드에 가서 식량을 구하세요!"(`ui.p2.common.help.supply_warning.tooltip`)를 띄우고 벗어나면 닫는다(`ManualExplorationUILogic.WireSupplyWarningTip`). 생성 빌더는 `supply_warning_ui.cjs`다. 붉은 화면의 20 미만·0 이하 기준 및 체력 우선순위와 별개다.
- 간선은 노드보다 뒤에 렌더링한다.
- 노드 글자는 충분한 대비와 외곽선으로 선명하게 표시한다.
- 현재 위치는 전용 색과 축소 대원 marker로 표시한다.
- 확인한 미침식 노드는 몬스터·자원·휴식·사건 아이콘을 유지한다. 침식된 노드는 몬스터 기능으로 표시하고 `Visual`·`Visited`·`Ready`·`Current` 네 상태 스프라이트 모두 보라색 `Color(0.66, 0.28, 0.90, 1)`을 적용한다. `erosionRevision`과 침략자 위치 변경을 지도 갱신에 반영하며, 보스 사망 뒤에도 보라색 침식을 유지한다.
- 이동 가능한 간선의 초록 표시만으로 연결 관계를 대신하지 않는다.
- 대원 marker가 간선을 따라 이동한 뒤 도착 연출을 시작한다.
- 다른 사용자 snapshot 소대와 생성 소대를 서로 다른 색으로 표시한다.

노드 도착 뒤 처리:

| 노드 | UI 흐름 |
|---|---|
| 몬스터·엘리트 | 전투 장면 → 확정 replay → 지도 |
| 자원 | 자원 맵 → 대원 이동·채집 모션 → 미니게임 → 지도 |
| 사건 | 사건 팝업·연출·로그·선택 → 지도 |
| 항구 | 회복·보급 선택 → 지도 |
| 다른 소대 조우 | 양측 일자 걸어오기 연출 → 정지 후 조우 팝업(전투개시·협력·후퇴) 노출 |

- **차원 침략 시작 알림**: `ManualExplorationMapGraphPresenterLogic.SupportPresentInvasionActivePopup`이 Run당 한 번 `MANUAL_DIMENSIONAL_INVASION` 사유로 공용 알림 큐를 연다. `ui.manual.168`은 일반 보스 철수와 중앙 탈출 포트 개방, 침식 노드의 탈출 불가·실패 전리품 소실, 차원 보스 처치 후에도 계속되는 침식을 안내한다. 일반 보스 체력 표시는 숨기고 원래 노드를 `BOSS_GATE`로 투영한다. 침식된 노드의 탈출·자원·휴식 행동은 서버의 유효 노드 기능을 따른다. 일반 보스 철수 END는 패배 효과음 없이 중립 종료로 표시한다. 이미 열린 전투 준비가 취소되면 `START_COMBAT` 실패 후 최신 DETAIL을 읽고 등록 경로 `RESUME_MANUAL`로 복귀하며, 새 전투를 자동 시작하지 않는다.
- **탐험 HUD 배치(2026-09-15, 기존 패널·버튼 리소스 재사용)**:
  - 기준은 `Docs/plan/UIUX_Exploration_HUD_Detail_Plan.html`이며 Window는 1920×1080, UIScale 1이다. 아래 좌표는 창의 왼쪽 위 기준이다.
  - 지도는 (24,24 / 1416×776)이며 GraphClip은 패널 중앙 (0,0 / 1384×744), 소대 마커는 이 중앙을 유지한다. 전체 화면 크기의 CommandPanel은 클릭 감지를 끄고 실제 자식 버튼만 입력을 받는다. 남은 시간·최신 사건 패널은 던전 스킨 `PANEL`을 사용하는 오른쪽 위 (1464,24 / 432×220)이다. 배경을 요약 텍스트보다 먼저 그려 정보 가림을 방지하며 폐쇄·포트 상태 칩은 최상단에 두고 그 아래에 최신 던전 사건 한 줄을 표시한다. `RivalSummaryText`와 노드·턴·주간 변이 문구는 숨긴다. 경쟁 소대 마커는 지도에 그대로 그리며 수는 렌더 로그에만 남는다.
  - 내 소대 3명은 지도 안쪽 왼쪽 위 레일(44,128 / 344×488, 던전 스킨 `PANEL`) 안의 세로 카드(304×132, 140px 간격, 던전 스킨 `WELL`)로 이름·초상화(112×112)·HP를 표시한다. 전투 리플레이의 가로 배치에서는 카드 바탕을 투명하게 되돌린다. 탐험 HP는 어두운 트랙·초록색 채움(위험 시 주홍색)과 흰색 Maple 26px 수치를 사용한다. 부상 배지는 96×34, Maple 26px로 정비 화면의 경상 노란 배경·짙은 글자와 중상 빨간 배경·밝은 글자 색상을 공유한다. 기동력 칩은 소대 레일의 자식으로 옮겨 레일 헤더(앵커 기준 74,-32)에 전면 렌더링하며 아이콘과 수치 사이를 6px로 좁힌다. 전투 리플레이에 들어가면 기존 가로 HUD 배치로 복원한다.
  - 이벤트 노드 창(`EventRoot`)이 열려 있는 동안에는 왼쪽 레일을 숨기고, 다른 탐험대 전투와 같은 좌측 상단 가로 배치(초상화·HP·부상 배지·상태 아이콘, 투명 카드)로 소대를 보여 준다(`PartyStatusHudUILogic.SetMapEventLayout`/`ApplyEventLayout`, 로그 `DE-HUD MAP_EVENT_LAYOUT`). 소유자는 `MANUAL_MAP`을 유지해 이벤트로 인한 HP 변화도 맵 게이지처럼 애니메이션된다. 창을 닫으면 레일로 돌아가고, 전투 리플레이 진입 시 전투 게이지 방식으로 다시 맞춘다. 조우·노드 기능 선택·포기 확인·채집 활동 창은 기존처럼 HUD를 숨긴다. 이벤트 창(1460×800)은 레일을 피해 오른쪽으로 190 치우쳐 있던 위치를 가로 중앙·세로 -64(화면 위 204~아래 1004, HUD HP 바 아래 끝 184보다 20 아래)로 옮겨 좌측 상단 HUD 아래에 놓는다(`patch_dungeon_event_window_ui.cjs`의 `EVENT_WINDOW_POS`).
  - Action 1은 (424,656 / 300×76), Action 2 전술행동은 (740,656 / 300×76)이다. 2026-10-11부터 노드 기능 버튼을 없애고 Action 1을 `야영하기`(`WAIT`, 왼쪽에 48px 텐트 아이콘 `Action1Button/CampIcon`(x=-112), `firstKind=CAMP`일 때만 켬)로 쓴다. 노드 기능은 도착 때 팝업·이벤트 창·자동 정비로 발동한다. 보스·보스 게이트 노드도 Action 1은 `야영하기`, Action 2는 `전술행동`이다. 예전 Action 2 `탐험 철수`(`ROUT`, 패배 보존율 25%로 종료)는 보스전 합류 후에는 버튼이 숨겨지고 보스 처치 뒤에는 100% 보존인 중앙 포탈보다 불리해 제거했다(2026-10-11). 서버 `ROUT` 명령은 자동 탐험 AI의 생존 경로 없음 판정과 진행 중 기록 호환을 위해 유지한다. 보스 노드 도착 자체가 보스전 합류이므로 별도 `보스 공략` 버튼은 없다(2026-10-11). 중앙 탈출 게이트가 열린 보스 노드에서는 휴식 노드의 포트 탈출 버튼 자리(`PortEscapeButton`, `PORT_ESCAPE` 스타일)에 `중앙 포탈로 귀환`이 켜지고 `USE_CENTRAL_GATE`를 보낸다. 보스 노드에 머문 채 재도전하려면 노드를 나갔다 다시 들어와야 한다. 그 밖에 레이아웃 복구 모드·공유 보스 복구·자동 재생은 기존 전용 문구를 유지한다. 옛 노드 기능 쿨타임 문구(`Action1CooldownText`)는 정책이 항상 빈 문구를 주어 숨는다. 위치는 첫 버튼 바로 위 가운데 (479,617 / 190×30)이고, 문구 뒤에 HeaderStatus 칩과 같은 9-slice 스프라이트를 어두운 갈색 알파 0.5로 깔아 지도 위에서도 읽히게 한다. 전술행동 줄(창 기준 y 526~614)과 행동 버튼 위 끝(y 650) 사이 틈에 들어가 둘 다 겹치지 않는다(`patch_tactical_menu_ui.cjs`가 겹침을 검사한다). 문구가 비었거나 전투 행동이 숨겨지면 `ManualExplorationMapPresenterLogic.ApplyContextActions`가 엔티티와 칩 스프라이트를 함께 끄며, 칩 스프라이트는 기본값이 꺼짐이라 첫 렌더 전에도 빈 상자가 보이지 않는다. `Action2CooldownText`는 현재 정책상 항상 빈 문구이며 전술행동 줄 높이 계산 기준으로만 남아 있다.
  - 식량 게이지는 (412,744 / 640×56)에 단색 사각형 트랙·채움(평상시 주황, 35% 이하 붉은색)과 흰색 현재/최대 수치를 표시한다. 던전 스킨은 이 트랙·채움 스프라이트를 바꾸지 않는다(둥근 막대 그림이 늘어나며 좌우 끝이 가늘어졌기 때문). 수치는 런타임 재정렬에 가려지지 않도록 매 갱신마다 트랙보다 앞 순서로 고정한다. 채움 폭은 한 번에 바뀌지 않고 `ExplorationSupplyGaugePresenterLogic`이 지금 보이는 폭에서 새 비율까지 ease-out으로 줄이거나 채운다(`UIPresentationRuleData`의 `EXPLORATION_SUPPLY_GAUGE_SECONDS`, 기본 0.6초). 화면이 처음 보일 때·최대 식량이 바뀔 때·모션 줄이기 설정에서는 즉시 맞춘다. 계획서보다 행동 버튼과 식량을 48px 올려 로그 시작 y=820과 20px 여백을 확보한다.
  - 탈출 버튼은 야영·식량 오른쪽 (1080,656 / 328×144)에 고정하고 리뉴얼 이전 버튼 배경 스프라이트를 사용하며 소대가 휴식/포트에 있을 때만 표시한다. 휴식/포트에서 개방 전 회색 비활성, 개방된 미사용 포트는 파랑, 사용된 포트의 기존 비상 탈출은 빨강으로 표시한다. 개방 전 문구는 `ui.manual.093` "탈출 포트 개방 대기"다(2026-10-09, 이전 "포트대기". 2026-10-10부터 "탈출 포트\n개방 대기" 두 줄).
  - 가방은 오른쪽 (1464,260 / 432×796)에 항상 표시하는 3열 전리품 목록이다. 황갈색 헤더 띠의 중앙에 제목을, 왼쪽 위에 불투명 흰색 tint의 64×64 배낭 아이콘(헤더 왼쪽 26px, 위 14px)을 둔다. 최소 12칸 슬롯(112×112, 간격 12px)은 던전 스킨 `SLOT`(빈 칸)·`SLOT_ITEM`(아이템 칸)으로 그리고 기존 안쪽 면(`Inset`)은 숨기며 GridView 오른쪽 30px는 스크롤바 여백으로 비운다. 탐험 가방도 슬롯 자식 `GradeFrame`의 공통 그라데이션 등급 하단 띠를 표시하며, 이전 `ExplorationGradeStrip`은 비활성화한다. 슬롯은 아이콘·수량만 표시하고 아이템 이름은 선택한 항목의 하단 상세 영역에만 표시한다. 빈 슬롯은 입력을 받지 않고 아이콘·수량을 비운다. 전리품이 없으면 하단 안내 문구도 비운다. 아래 영역에서 선택 아이템 설명을 보여 준다. 별도 가방 열기·닫기 버튼과 바깥 클릭 닫기는 사용하지 않으며 지도 입력을 잠그지 않는다. 전리품이 바뀔 때만 목록을 갱신한다.
- **던전 UI 스킨(2026-10-02)**: 던전 진입부터 탐험 종료까지 수동 탐험 HUD는 던전별 테마(숲=청동이끼·설원·유적·용암·협곡)를 쓴다. 본부 Blue Soft Volume과 분리된 계열이며 모서리 금속판·풀 장식은 쓰지 않고 설원만 눈 덮인 테두리를 둔다.
  - `ManualExplorationUILogic.ApplyDungeonTheme`이 `_DungeonUISkinLogic:ApplyForDungeon(dungeonId)`를 호출한다. 던전 ID의 SNOW/GLACIER·RUINS·LAVA/VOLCANO·UNDERWATER/CANYON을 테마로 매핑하고 나머지는 숲으로 둔다. 테마 부품이 모두 등록되지 않은 경우에도 숲으로 대체한다.
  - 역할(`PANEL`·`WINDOW`·`WELL`·`BTN_PRIMARY/SECONDARY/DANGER`·`SLOT`·`SLOT_ITEM`·`SLOT_SELECTED`·`CHIP`·`TRACK`·`PLATE`·`BAR_ACCENT`·`NODE_VISITED`)은 테마별 9분할 스프라이트, 게이지·노드·질감은 테마 공용 부품이다. 엔티티 경로↔역할 바인딩 56개와 팔레트는 `tools/msw/builders/generate_dungeon_ui_skin.cjs`가 `DungeonUISkinCatalogLogic.mlua`로 생성한다. 바인딩의 `z`(back/front)는 런타임 재정렬 뒤 형제 순서를 고정하고, `a`는 런타임에 부모가 바뀌는 HUD(기동력 칩)의 두 번째 경로다.
  - 적용 시 소대 레일 카드(`_PartyStatusHudUILogic:RefreshSkin`)와 재사용 가방 칸(`_ManualExplorationBagUILogic:ReskinInventory`)도 다시 그린다. 쓰레기통은 드래그한 아이템이 그 위에 있을 때 `BTN_DANGER`로 바뀐다. 로그 `DE-UI DUNGEON_SKIN theme=<요청> active=<실제> applied=<n> missing=<n>`로 확인한다.
  - 지도 노드는 `ManualExplorationMapPresenterLogic.RenderNodes`가 `ApplyNodeStates`로 `Visual`(미확인 `NODE_UNKNOWN`, 살아 있는 보스는 `NODE_BOSS`, 96×96)·`Visited`(테마 `NODE_VISITED`, 98×98)·`Ready`(`NODE_REACHABLE`, 104×104)를 육각 토큰으로 바꾼다. 토큰은 96px 정사각형 안의 약 76×66 육각형이라 상자를 키워 기존 육각 크기를 유지한다. 현재 위치(`Current`)는 기존 그림을 유지하고 침식 보라 tint는 교체 뒤 그대로 적용한다. 풀 노드마다 테마·보스 상태가 바뀔 때만 다시 적용한다.
  - 자동 탐험·전투·보상 화면의 스킨 적용은 아직 하지 않았다.
- 조우·사건·노드 기능 선택·탐험 포기 확인 창은 화면 중앙 (0,0)에 배치한다. 조우 선택 요청 실패 시 동일 snapshot이어도 선택창을 다시 구성하고, 조우가 남아 있는 동안 지도 행동은 잠근다.
- **노드 도착 팝업·탐험 포기 확인 창 스킨(2026-10-09)**: 검은 상자라 던전 안이라는 느낌이 없던 두 창에 이벤트 창의 청동 스킨을 입힌다(`patch_dungeon_choice_window_ui.cjs`). 노드 기능 선택 창(`NodeFunctionChoiceRoot/Window`, 1040×560)은 왼쪽 `Stage`(폭 460, 안쪽 판 + 그림 + 액자)에 그곳의 작은 그림을, 오른쪽 열(x 240, 폭 440)에 금색 소제목 `Kicker`(24px)·구분선·질문 `Body`를, 아래에 청동 [예]·[아니오](220×88)를 둔다. 소제목과 그림은 `BuildNodeFunctionChoice`가 `variant`로 고른다: MONSTER "몬스터의 기척", AMBUSH "몬스터의 기습", FARMING "광맥 발견", RUINS "유적 발견", REST "안전한 쉼터"(그림은 기존 이벤트 일러스트 재사용, `ASSET_EDIT_HERE.md` 참고). FALLBACK이거나 그림이 없으면 그림 칸을 숨긴다. `ManualExplorationNodeFunctionChoicePresenterLogic.ApplyLook`이 적용하며, 예/아니오는 질문 열 중심으로 좌우 대칭이고 기습의 단일 [확인]은 그 중심에 둔다. 탐험 포기 확인 창(`AbandonConfirmRoot/Window`, 900×500)은 같은 창·구분선·버튼에 붉은 제목, 아래 [예](보조)·[아니오](기본)다.
- **탐험 포기 버튼 및 확인 팝업**:
  - 창 좌측 상단(`ScreenRoot/Window/AbandonButton`, 44,44 / 208×64)에 상시 노출.
  - 클릭 시 3줄 확인 팝업(`AbandonConfirmRoot`) 노출: "탐험을 포기하시겠습니까? / 탐험에서 얻은 자원과 경험치를 모두 잃고, / 탐험에 소모된 에너지는 돌려받을 수 없습니다." (예/아니오).
  - 포기 확정 시 획득 자원·경험치 0% 처리 및 에너지 미반환. 서버가 run을 닫은 결과(`abandoned=true`)를 받으면 `ManualExplorationRequestViewPolicyLogic.ProcessOwnedResult`가 지도 화면을 끄고 `OPEN_PRODUCT_HOME`으로 이동한다.
- **사건 프롬프트 2지선다 동적 레이아웃**: 테마 채집 등 `isBinaryPrompt` 이벤트 진입 시 `ActionBtn`([예/채집])과 `PassButton`([아니오/지나친다]) 2지선다 버튼 레이아웃으로 동적 전환되며, 단일 확인 이벤트에서는 `PassButton`이 숨겨지고 `ActionBtn`이 중앙에 배치된다.
- **조우 연출 및 안내**: 다른 원정대 조우 시 내 소대는 좌측에서, 상대 소대는 우측에서 일자로 걸어와 마주보고 정지한 뒤 선택지 팝업을 표시한다. `ManualExplorationEncounterScenePresenterLogic`은 시작·이동 갱신·도착 모두 아군 `AvatarGUIRendererComponent.FlipX=true`, 상대 `false`를 유지해 이동 방향과 바라보기를 일치시킨다. 조우 팝업 노출 시 라이벌 소대원의 외형 RUID(`memberAppearances`)를 백그라운드 1차 프리워밍한다.
- **라이벌 리타이어 유령 연출**(2026-10-11): 플레이어에게 진 라이벌이 그 패배로 강제 리타이어(`FORCED_ROUTED`)되면 서버는 그 명령 응답에만 선택 필드 `rivalRouted = { partyId, nodeId }`를 싣는다(저장하지 않음, 구버전 클라이언트는 무시). 클라이언트 투영은 ACTIVE 라이벌만 보내므로 `ManualCombatOutcomePresenterLogic.StageCommand`가 리플레이 전에 `ManualExplorationMapPresenterLogic.HoldRivalMarker`로 그 소대의 `RivalLayer` 마커를 마지막 위치(보이지 않던 마커는 접촉 노드 위치)에 고정한다. 고정된 마커는 `RenderRivals`·`DisableAllPooledRivals`가 건드리지 않는다. 지도가 다시 보이고 전환이 끝나면(`ArmReturn` 또는 지도 가시성) `BeginRivalGhost`가 마커 `Avatar`에 전투 사망과 같은 `MapleAvatarBodyActionState.Dead`를 재생하고, `MAP_RIVAL_GHOST_HOLD_SECONDS`(1초) 뒤 `MAP_RIVAL_GHOST_FADE_SECONDS`(0.35초) 동안 Avatar·Badge·TagBackground·Tag 알파를 낮춘 뒤 색·서기 자세를 복구하고 마커를 끈다. 동작 줄이기 설정에서는 유령 상승 없이 페이드만 한다. 연출 중 지도를 벗어나거나 run이 바뀌면 즉시 해제한다. 같은 run·소대는 한 번만 재생한다. 일반 패배(밀려나 ACTIVE 유지)는 연출 없이 투영대로 이동한다.
- **저장형 리타이어 공지·여러 유령·내 파티 유령**(2026-10-11): 몬스터·보스·다른 소대에게 져서 리타이어한 라이벌은 명령 응답에 실리지 않으므로, 서버 `ExplorationCombatDefeatDomainLogic.CommitRegularCombatDefeatPlan`이 리타이어 직전 플레이어가 그 소대를 볼 수 있었을 때만(같은 노드이거나 `GetKnownRivalNodeId`가 위치를 반환, 클라이언트 투영과 같은 규칙) 활성 Run에 `routedRivalNotices = [{ partyId, nodeId, tick }]`를 소대당 한 줄 저장한다. 리타이어는 종료 상태라 줄 수는 라이벌 수를 넘지 않는다. `ProjectClientManual`은 `{ partyId, nodeId }`만 투영하고, 공지가 없으면 필드를 빼고 보낸다(MSW `JSONEncode`가 중첩된 빈 table을 거부해 상세 조회 전체가 실패하므로). `ManualCombatOutcomePresenterLogic.StageRoutedRivalNotices`는 지도가 보일 때 새 줄마다 `HoldRivalMarker`(공지 노드 위치) → `BeginRivalGhost`를 실행하고 소대별 `RivalGhosts`로 동시에 여러 유령을 재생한다. 빈 공지 필드가 생략된 첫 스냅샷에서도 run의 관찰 기준을 설정하므로 이후 첫 리타이어는 새 연출로 처리한다. 이 세션에서 그 run을 처음 볼 때 이미 있던 줄과 지도 배치에 없는 노드의 줄은 재생하지 않으며, `rivalRouted` 경로와 같은 키(`rival-rout:<partyId>`)로 중복을 막는다. 내 파티가 리타이어되면 정산 전 `DeferSettlement`가 지도를 유지하고 `BeginPlayerGhost`가 패배 노드의 `PartyMarker/Avatar`에 같은 사망·페이드 연출(같은 두 규칙 값)을 재생한 뒤 정산으로 넘긴다. 페이드된 마커는 지도가 닫힐 때 색·서기 자세를 복구한다.
- **전투 패배 안내 위치**(2026-10-12): `ManualExplorationUI/ScreenRoot/Window/CombatDefeatNotice`는 지도 영역 중심 대신 전체 화면 중앙 `(0,0)`에 표시한다. 크기는 1080×162, 본문은 1036×138로 좌측 대원 초상화 영역과 겹치지 않는다. 패배·부상·후퇴 안내 문구와 기존 5초 노출·페이드·후속 안내 순서는 유지한다.
- **원정대 레벨업 알림**(2026-10-12): `PopupGroup/PopupBack/LevelUpCard` 전체는 던전 결산 직후에도 블루스카이 행을 사용하며 공용 영수증의 우드/살색 스킨을 복사하지 않는다. 확인한 알림은 복귀 콜백 전에 현재 알림에서 제거하므로 `KEEP_ONCE` 화면 전환으로 재등장하지 않고 레벨업 보상 연출도 한 번만 실행한다.
- **공용 공지 팝업 스킨**: 던전 문맥(`HubThemeLogic.UsesDungeonSkin("PopupGroup")`)에서 열리는 공용 공지(`/ui/PopupGroup`, 식량 소진·폐쇄·침공 안내 등)는 우드 행 대신 `DungeonUISkinLogic.ApplyNoticePopup`이 창 `PANEL`, 본문 `WELL`, 확인 `BTN_PRIMARY`, 취소 `BTN_SECONDARY`와 테마 글자색(Maple 글꼴·외곽선)을 입힌다. 테마 적용 시와 던전 문맥의 매 경로 전환 때 다시 입히며, 허브 경로로 나가면 허브 행으로 돌아간다. 식량 소진 문구는 `ui.manual.175`("식량이 다 떨어졌다! 얼른 먹을 것을 구할 곳을 찾아야 해")다.
- **조우 팝업 스킨**: 우드 패널 대신 던전 UI 스킨을 따른다. 창은 `PANEL`, 제목은 `TEXT_GOLD`, 본문은 `TEXT`, 전투개시·협력한다·후퇴한다는 각각 `BTN_DANGER`·`BTN_PRIMARY`·`BTN_SECONDARY`(`generate_dungeon_ui_skin.cjs` 바인딩)다. 각 버튼 왼쪽에 교차 검·동료·뒤로 아이콘(`ChoiceIcon`)을 두고 글자는 왼쪽 여백 56으로 아이콘을 비켜 둔다(`patch_encounter_choice_icons.cjs`, 버튼 260×94·간격 300).
- **협력 선택 출시 보류(2026-10-06)**: `ManualExplorationUILogic.SetEncounterChoiceButtonsVisible`는 `LaunchFeatureGateLogic.IsMakerOnlyVisible`로 협력 버튼의 Entity·Button을 함께 켠다. 출시 환경에서는 숨기며 `ChooseSquadEncounter("COOPERATE")`도 창 상태 변경·요청 전송 전에 종료한다. 작성된 UI와 재생성 빌더의 협력 버튼 기본값은 비활성이고 메이커 조우 표시에서만 활성화한다. 전투개시·후퇴의 표시와 후퇴 가능 여부는 유지한다.
- **전술행동 메뉴**: `전술행동`을 누르면 그 버튼 위(쿨다운 문구 위) 한 줄에 매복·흔적 제거 버튼(196×88, 간격 206, 문구 최대 22pt, Action 2 중심 기준 ±103 → x=-173·33)이 열린다. 2026-10-11에 야영 버튼(`TacticalCampBtn`)은 메뉴에서 빼서 Action 1로 옮기고 엔티티를 삭제했다. 각 버튼 왼쪽에 48px 바위 뒤 단검(매복)·쓸려 사라지는 발자국(흔적 지우기) 아이콘을 두고 던전 스킨 `BTN_SECONDARY`/`TEXT_ON_SECONDARY`를 따른다. 버튼은 `patch_tactical_menu_ui.cjs`가 `CommandPanel/Tactical*Btn`으로 작성하고, `ManualExplorationUILogic.EnsureTacticalMenu`는 복제 없이 이름으로 찾아 문구·명령(`AMBUSH`·`REMOVE_TRACE`)을 한 번만 연결한다(`DE-MANUAL TACTICAL_MENU_READY`). 새 투명 PNG는 그룹 D3vBO에 등록한 `icon-ambush`·`icon-erase-tracks`이며 `HomeBlueSoftVolumeAssets.json`이 RUID를 보관한다. `patch_tactical_menu_ui.cjs --icons-only`로 두 이미지 참조만 교체할 수 있고 전체 메뉴 재생성도 같은 전용 아이콘을 사용한다.
- **접근 방향 수정 검증(2026-09-30)**: `squad_approach_facing_regression.py` 3개가 시작·중간 위치·도착 자세·지연 외모 로드를 검사하며, 수정 전 방향 오류를 재현하고 수정 후 통과했다. Maker에서 `OPEN_MANUAL`의 `TRANSITION_DONE` 및 `MANUAL_DUNGEON` 소유권 확인 후 분리된 연출 입력으로 실제 UI 아바타 6개를 검사했다. `SQUAD_FACING_START`와 `SQUAD_FACING_PASS actors=6 allyFlipX=true rivalFlipX=false allyX=-330.0 rivalX=330.0`를 확인했고 해당 실행 이후 오류는 없었다. 빌드 오류 0·경고 48. 재사용 입력은 `tools/msw/fixtures/squad_approach_facing_client.lua`이며 계정의 조우 선택·탐험 명령·저장을 수행하지 않고 표시 상태를 복원한다.
- **던전 폐쇄 및 탈출 포트 시계**: 폐쇄 및 포트 개방은 턴이 아닌 던전 틱(`남은 틱`)으로 표시한다. 폐쇄 160틱 전에 1회 탈출 권장 경고 팝업을 출력하고, 80틱 전 불안정화 상태를 HUD에 표시한다.

- **전투 피해·회복 표시**: `PlacementCombatPresenterLogic`은 시각 충돌 시 확정 HP와 기존 Maple 일반·치명타 피해 스킨을 함께 표시한다. 회피는 MISS, 완전 흡수·무적 차단은 BLOCK이다. 회복은 `DamageNumberPresenterLogic.PlayHealAt`으로 녹색 Maple +수치가 피해 숫자와 같은 상승·축소·페이드 곡선으로 표시된다. 각 회복 숫자는 독립 수명과 보드 종료 정리를 가지며 스킬명에 덮어써지지 않는다. 일반 공격의 반복 `공격` 문구는 표시하지 않는다. 현재 HP 너비는 즉시 반영하고 주황색 감소분은 리플레이 시간 0.1초 유지 후 0.3초에 걸쳐 따라온다. 연속 피해는 현재 후행 너비에서 다시 이어지며 회복·최대 HP 변경·Reduced Motion은 즉시 정착한다. 사망 퇴장 시 HP 레이어도 숨기고 화면 종료 시 후행 레이어를 정리한다.
- **전투·보상·분석 UI 테마**: `patch_combat_feedback_theme.cjs`가 배치 보드·RewardSummaryUI·CombatReportUI의 일반 글꼴을 Maple로 맞추고 제목/본문/보조 정보 색과 크기, blue 패널과 기본/보조 버튼 상태를 공통화한다. 획득 메소는 녹색으로 강조하며, 기존 일반·치명타 데미지 숫자 Sprite 스킨은 유지한다.
- **전투 전 드래그 배치**: 출전 대원을 잡으면 0.1초 동안 12% 확대하고 PC 40px·모바일 56px 떠오르게 한다. 입력은 `InputService`의 `ScreenTouchEvent`·`ScreenTouchHoldEvent`·`ScreenTouchReleaseEvent`로 받고 아군 액터 사각형으로 잡을 대원을 판정한다. 그래서 투명 UI 수신 영역이 위에 겹쳐도 잡기가 막히지 않는다(전투 시작 버튼·상세 패널 위는 제외). 바닥 그림자는 출발 칸에 남고 목적지 육각 테두리와 이동/자리 교환 문구가 표시된다. 놓으면 0.2초에 걸쳐 착지하며 점유 칸은 두 대원의 자리를 교환한다. 적 영역·보드 밖은 원래 칸으로 돌아온다. 10 UI px 미만의 짧은 탭은 그 대원의 스킬 창을 연다. 놓을 때 포인터가 다른 아군 몸 위면 발 위치와 관계없이 그 아군과 자리를 교환한다. 드래그 후 스킬 창은 열지 않으며 시작 요청 중·전투 중·화면 전환 중에는 배치를 잠근다. 화면 이탈/재사용은 표시 상태를 정리한다. Reduced Motion은 상승·확대를 생략하고 즉시 정착한다. 배치 그리드(육각 칸·배치 강조)는 대원을 들기 전부터 준비 화면 내내 보이고 전투가 시작되면 숨긴다(2026-10-03). 적 액터(`EnemySlimeTemplate`·`RivalAvatarTemplate`)의 상세 조회 터치 영역 `InspectTarget`은 액터 사각형과 같은 크기다. 예전에는 1920×1080으로 보드 전체를 덮었고, 적 액터가 아군 위에 그려져 아군 드래그 입력을 가로챘다. 액터를 생성할 때 아군은 오른쪽(`FlipX=true`), 몬스터·라이벌은 왼쪽(`FlipX=false`)을 보도록 고정한다. 이전 전투의 방향이 재사용 액터에 남지 않는다. 전투 중 이동·공격 방향 전환은 기존대로 유지한다. 회귀 테스트는 `placement_drag_facing_regression.py`다(2026-10-03).
- **전투 시작 입력**: 요청 동안 시작 버튼을 숨기지 않고 비활성 `시작 중...`으로 유지한다. 일반 실패 후 요청이 IDLE로 돌아오면 버튼과 배치 선택을 복구하며, 재생 진입 시 숨긴다.
- **탐험 중 배치 기억**: 다음 몬스터·보스 준비 화면의 SPAWN 셀은 같은 Run에서 마지막 시작에 성공한 배치를 대원별로 복원한다. 사용자는 복원된 상태에서 바로 시작하거나 다시 드래그할 수 있다. 기억이 없는 대원이나 금지·중복 칸만 보정하며 전투 중 이동 위치·미확정 드래그는 저장하지 않는다. 새 탐험에는 기본 배치를 사용한다.
- **몬스터 드롭 아이콘**: 보드 전투의 사망 위치에서 실제 드롭 판정에 대응하는 기존 아이콘을 띄운다. 공통 `UIFloatingIconFxLogic.PlayDrop`으로 0.85초·최대 105 UI px 포물선과 3~4회 회전을 적용하고 착지 시 회전 0도로 멈춘다. 이동 루트는 회전하지 않고 중앙·오프셋 0인 Visual 자식만 자체 회전한다. 그림은 PreserveSprite=None으로 원본 스프라이트 피벗 보존을 끄고, 원본 종횡비를 유지한 최대 54 UI px(`UIFloatingIconFxLogic.DropIconPixels`, 2026-10-11 이전 32px의 약 1.7배) 사각형 중앙에 출력한다. 여러 종류는 동일한 사망 위치에서 부채꼴로 출발하며, 바깥쪽 궤적은 낮추고 착지 간격은 아이콘 크기 + 2 UI px(현재 중심 간 56 UI px)로 좌우 분산한다. 일반 몬스터·탐험대 전투 승리 시 종료 대기 절반(기본 1초)에 기존 아이콘이 가장 가까운 생존 아군에게 낮은 포물선으로 이동하고 도착하면 사라진다(`UpdateVictoryPickup`, `BeginDropPickup`/`UpdateDropPickup`). 비행은 기본 0.65초·높이 28~60 UI px이며 목적지로 갈수록 가속한다. 짧은 종료 대기에서는 비행도 줄이고 일시정지·마감 배속을 공유해 승리 배너 전에 끝낸다. 아이콘의 기존 스킬석 합성·등급 빛은 함께 이동·제거하며 모션 감소 시에는 흡수 시점에 즉시 제거한다. 패배·보스 드롭은 기존처럼 전투 화면 종료 시 함께 제거한다. 보스 사망 드롭은 한 줄 8개·가로 56·세로 50 UI px 간격이다. 서버가 그 던전 몬스터 풀의 기본 드롭표(던전 등급 제한 반영)에서 나올 수 있는 최고 등급과 같은 아이템에 `topGrade`를 붙이면 아이콘 뒤에 노란 빛(`UI.DROP_TOP_GRADE_GLOW`, 아이콘의 2.4배)을 깔아 비행 중 은은하게, 착지 순간 밝게 번쩍인 뒤 천천히 맥동시킨다(최고 등급이 COMMON인 던전은 표시하지 않음, 동작 줄이기에서는 고정 빛). 사망 전에 해당 리플레이에 필요한 아이콘만 비동기 preload하고, 건너뛰기에서는 연출을 생략한다.

## 7. 미니게임

출시 시점에는 `MANUAL_MINIGAME_AUTO_RESOLVE=1`이라 수동 탐험에서 미니게임 팝업을 열지 않는다. 투영 활동의 `autoResolve=true`를 받으면 `ManualExplorationMiniGameControllerLogic.RunAutoResolve`가 채집 대원 휘두르기만 재생하고 시간이 지나면 `MINIGAME_COMPLETE`를 보낸다(로그 `DE-MINIGAME AUTO_OPEN`/`AUTO_SUBMIT`, 서버 `AUTO_RESOLVE`). Maker 전용 `미니게임 테스트` 화면은 이 분기를 타지 않고 계속 직접 조작한다.

### 출시 기능 게이트

`LaunchFeatureGateLogic`이 출시 검증 전 기능의 진입을 막는다. 아래 팝업은 Maker에서도 똑같이 뜬다(검증용으로 `MakerBypass=true`를 Maker 스크립트에서 켜면 비게시 플레이에서만 통과). 단 이적시장은 2026-10-09부터 Maker(비게시 플레이)에서는 열리고 게시 월드에서만 안내 팝업으로 막는다(`IsBlocked`의 `makerOpen`).

| 진입점 | 동작 | 문구 키 |
|---|---|---|
| 메인 연맹 탭 | 안내 팝업 | `ui.headquarters.launch_gate.alliance` |
| 메인 챔피언십 탭 | 안내 팝업 | `ui.headquarters.launch_gate.champions` |
| 정비 대원 은퇴 | 안내 팝업 | `ui.headquarters.launch_gate.maintenance` |
| 상점 차원결정 결제(월드 코인 상품) | 안내 팝업 | `ui.headquarters.launch_gate.maintenance` |
| 메인 이적시장 | 게시 월드: 안내 팝업 / Maker: 진입 허용 | `ui.headquarters.launch_gate.live_maintenance` |
| 출발 편성 변이 등급 탭·자동 탐험 체크·탐험 기록 버튼 | Maker(비게시 플레이)에서만 표시 | — |
| 리그 출전 편성 `자동진행` 체크(2026-10-12) | Maker(비게시 플레이)에서만 표시 | — |

라이브에서 자동 탐험 체크가 숨겨지면 `AutomaticExploration`도 false로 되돌린다. 리그 `자동진행` 체크도 같아서 `AutoProgress`를 false로 되돌리고 `StartMatch`는 `autoProgress=false`만 보낸다. 이미 `AUTO`로 열린 리그 경기의 재진입·취소 경로는 그대로 둔다. 기능을 출시할 때는 `NoticeKey` 표에서 해당 행을, 숨김 항목은 `IsMakerOnlyVisible` 호출을 지운다.

`patch_exploration_minigames_ui.cjs`가 작성하는 자물쇠 다이얼·바늘 끝·성공 범례, 채광 결정·바늘 머리, 쇠창살 드래그 커서, 화살 회피 플레이어·예고선·화살촉·피격 효과와 공통 조작 안내는 모두 유지한다. 이 요소들은 `patch_manual_exploration_entity_budget.cjs`의 삭제 대상이 아니다. 복구된 안내 16개는 `LocaleAdventureData.csv`의 `ui.minigame.visual.*`를 사용하며, 입력 방식 안내는 Controller가 실제 게임 종류에 맞춰 갱신한다. 배경 프레임·Arena·Board는 제목·플레이어·커서보다 뒤에 표시한다.

2026-09-29 시각 회귀 복구: 상점 상품 카드와 구매 확인창을 포함한 상점 전체에는 등급 하단 띠를 표시하지 않는다.  출발 편성 `Stat1..6`은 능력치 이름·독립 `Value`·`Bar/Fill`을 함께 갱신한다. 본부 운영·미니게임 테스트·스킬 시연·리그 진행 아이콘과 헤더 장식도 보존한다. 반복 목록·전투 셀의 정상적인 런타임 풀은 유지한다. 빌더 재실행 검사는 `ui_visual_recovery.test.cjs`, 능력치 수치·막대 검사는 `dispatch_stat_bar_regression.py`가 담당한다.

### 개발용 UI 둘러보기

- 진입은 본부 `ShowcaseMenuButton` → `OPEN_SHOWCASE_MENU` → `ShowcaseMenuUI/ScreenRoot/Window/UITour` → `Navigate("OPEN_UI_TOUR", "")` → `MODAL/UI_TOUR`다. 운영 화면 제목바에서는 제거했으며 Maker Play 운영자 계정만 진입한다. 닫으면 시연 메뉴로 돌아간다.
- `UITourUI`는 화면 미리보기와 항상 앞에 남는 하단 도구막대를 가진다. 현재 순번/전체 개수, 화면 이름과 원본 경로, `이전`·`다음`·`운영으로`를 표시한다. 양 끝에서는 순환한다. 화면 내부의 원본 버튼·입력·스크립트 컴포넌트는 복제본에서 제거하고 PreviewHost의 입력도 차단한다.
- PreviewHost의 UIScale·Scale은 모두 0.78로 저장하고 진입 시 실행 축척도 재적용한다. 예시 내용은 모든 자식 텍스트를 채운 뒤 셀을 복제한다. 프로젝트의 전체 Component 타입 목록으로 동적 노드의 스크립트도 제거한다. 복제·연결·스크립트 제거·예시 구성 실패 시 복제 루트를 정리하고 그룹 캐시를 비워 다음 방문에서 재시도한다.
- `UITourCatalogLogic`의 목록은 `generate_ui_tour.cjs`가 UIBuilder로 모든 UI 파일과 닫기 정책의 유저 팝업 소유자를 조사해 생성한다. 현재 생성된 카탈로그는 43개 유저 UI 그룹·185개 방문 상태를 포함한다(2026-10-07 정적 조회). 자식이 하나인 로딩·처리 중 오버레이와 보상 연출도 포함한다. 운영자 UI·운영 문의함, 미사용 ReferenceUI, 다른 개발 설정 도구와 빈 배지 호스트는 제외한다. 배지는 원래 유저 화면에 붙은 표시를 포함한다.
- 원본 화면에 런타임 목록 셀이 이미 있어도 복제본의 목록 호스트에서 제거한 뒤 예시 셀을 구성하여 겹침을 막는다. 정적 템플릿과 목록 밖 아바타 내부 자식은 보존한다. 아이템 대화·미니게임 중간 컨테이너는 대표 하위 창을 함께 표시한다. 예시 셀 복제 실패도 그룹 구성 실패로 처리한다.
- 예시 셀의 자식 활성 상태는 복제 전에 원본 UI 정의로 복원한다. 이전 화면 사용 중 숨겨진 자식이 예시 셀에서 계속 빠지는 것을 방지하며, 구성 중 복제 루트는 비활성으로 유지한다. 본부 리그 표의 순위·마크·이름·경기 수·점수·전적은 별도 격자로 흩어 놓지 않고 원래 열 좌표와 54픽셀 행 간격을 유지한 6개 예시 행으로 표시한다.
- 교관 갤러리는 일반 대원 목록·요약·필터·정렬을 숨긴다. 빈 대원 목록 상태는 대원 카드와 선택 대원 요약을 숨긴다. 스카우트와 영입 연출은 치료소를 숨기고 스카우트 패널을 배경으로 사용한다. 다른 상태로 이동하면 원본 기본 활성 상태부터 다시 구성한다. 둘러보기의 BGM은 운영 화면과 같은 HOME 상태다.
- 재현에 계정 데이터가 필요한 텍스트·목록에는 예시 내용을 사용한다. 원본 레이아웃의 복제 미리보기이며 게임 조건·서버 거래·보상·미니게임 판정의 재현 시험을 대신하지 않는다. 새 UI 또는 조건부 화면 추가뿐 아니라 기존 UI 구조·컴포넌트·기본 문구 변경 시에도 생성기와 `ui_tour.test.cjs`를 실행해 목록과 문서 개수를 함께 갱신한다.
- `운영으로`는 `OPEN_OPERATIONS_ADMIN`을 사용한다. 화면 이탈과 Maker 종료 시 복제 루트와 이벤트 연결을 정리한다.

### 개발용 미니게임 테스트

- Maker 메인 HOME의 기존 안내 버튼 위치에는 `미니게임 테스트`를 표시한다. 배포 플레이에서는 숨긴다.
- M 크기 `MiniGameTestUI`에 채광·자물쇠·쇠창살 경로·화살 회피 4종 선택 버튼을 둔다. 주 스탯(채광: 최고 힘, 자물쇠: 평균 감각, 함정: 평균 민첩)과 보조 감각을 1~9999의 정수로 입력하고 하급~최상급·숲/유적을 선택한다. 자물쇠는 감각 입력 하나만 표시한다.
- `설정 적용`은 실제 서버 `ResolveMiniGameEnvelope`를 호출해 요구 스탯·성공 점수·감각 보정을 표시한다. 장비·성격 보정이 없는 동일 스탯 3인 파티로 계산하며 실제 대원 데이터는 변경하지 않는다. 설정을 바꾸면 다시 적용해야 시작할 수 있다.
- `테스트 시작`은 실제 수동 미니게임 UI와 Timing/Hazard 로직을 재사용한다. 결과는 테스트 안에서 성공/실패·점수로 표시하며 탐험 명령·보상·진행 저장으로 제출하지 않는다. `같은 설정으로 재도전`과 `미니게임 선택`을 제공한다.
- 설정창은 우측 상단 X·바깥 어두운 영역·ESC로 HOME 복귀한다. 테스트 실행 중 ESC는 선택창으로 돌아가며 모든 테스트 타이머를 정리한다. 실제 탐험의 뒤로가기 금지는 유지한다.
- 제목·4종 선택·설정 적용/테스트 시작·격리 안내·감각 라벨은 `.ui`에 `ui.minigame.test.*` 로캘 키를 직접 저작한다(`patch_minigame_test_labels.cjs`). 2026-10-01 기본 현지화 전환 뒤 STATIC 바인딩은 저작 색인일 뿐이라 빈 글자로 표시되던 것을 2026-10-03에 복구했다. 주 스탯 라벨·설명·등급·테마·결과는 실행 중 문구를 다시 쓴다.

### 실제 탐험 조작

| 상황 | 미니게임 |
|---|---|
| 광맥 채굴 | MAX 게이지 4회 타격, 회차별 피드백과 평균 점수 |
| 유적·상자 | 시계 방향 원형 바늘로 5회 판정, 푸른 성공·금빛 정밀 구간과 진행 핀 |
| 감각 판정에 실패한 함정 | 쇠창살 피하기 또는 화살 피하기 |

- 채광·자물쇠는 버튼을 누르는 순간(`ButtonPressedEvent`) 또는 실제 SPACE의 `InputService.KeyDownEvent`에 판정한다. 버튼 `KeyCode`는 `None`으로 두며, 활성 팝업·현재 활동·`ACTIVE` 회차에서만 입력을 받는다. 준비·판정·피드백 단계를 구분하고 마지막에 평균 점수를 한 번 제출한다. 서버 결과 전 자물쇠 문구는 조작 평가만 표시한다.
- `FARMING`·`TREASURE_CHEST`는 공개 activity DTO의 `activityToken`과 `displayUnits.minigameScoreMax`로 완료 요청을 구성한다. 조작 속도 보정은 같은 DTO의 `senseModifierBp`, 감각 보정 표시의 단위는 `displayUnits.basisPointsPerPercent`를 사용하며 서버 업무 규칙을 클라이언트 연출 표에 복제하지 않는다.
- 쇠창살 피하기와 화살 피하기는 마우스·터치 drag를 모두 지원한다.
- 쇠창살은 출발 칸에서 시작하고 칸 사이 이동도 검사한다. 경로 이탈은 마지막 유효 지점에서 이동을 차단하고 그 지점으로 돌아와야 이어갈 수 있으며, 시작한 드래그를 놓으면 부분 점수로 종료한다.
- 화살은 여섯 개를 사용하며 시작·재발사마다 실제 충돌 차선에 최소 0.7초 예고선을 표시한다. HUD에는 남은 시간과 현재 회피 점수를 표시한다. 화살과 플레이어의 프레임 사이 이동 구간까지 충돌 검사하고, 피격 후 0.65초 보호와 점멸을 적용하며 6초 회피와 1회당 20점 차감 규칙을 유지한다.
- 공통 팝업은 회차·남은 시간용 `RoundText`, 조작 평가용 `FeedbackText`, 진행 트랙, 입력 안내를 사용한다. 5칸 진행 표시는 채광·자물쇠에서만 켜고 채광 4회에서는 마지막 칸을 숨긴다.
- 황동 프레임, 자물쇠 다이얼·성공 호, 광맥 결정과 균열, 쇠창살 12칸 보드, 화살·예고선·플레이어 표식은 `patch_exploration_minigames_ui.cjs`가 Polygon/Line/Sprite GUI로 구성한다. 전용 배경 일러스트를 런타임에 생성하지 않는다. 채광 게이지의 `Target/Max` 라벨(58×42, x=-15)은 크림색 Perfect 구간(x 15~45) 왼쪽 청록 부분에 둔다. 가운데 82×42에 두면 Perfect 띠가 'X'를 덮어 'MA'로 보였다.
- 함정은 별도 지도 노드가 아니라 자원 채집 이동 중 발생한다.
- 입력 중 팝업이 touch를 가로채거나 drag 시작 좌표를 잃지 않게 한다.

## 8. 전투 화면

- **상태창 내부 갱신(2026-10-13)**: 같은 재생 틱의 cue 묶음은 마지막 상태로 한 번 표시하며 HP/MP·쿨타임·남은 시간과 고정 아이콘/배치를 분리해 갱신한다. 정지한 동일 틱에는 반복 렌더를 하지 않는다. 효과 만료, 선택·페이지·툴팁 입력, 충돌 시점의 지연 결과, 전투 종료는 기존 시점에 반영한다. 공격·이동·피해 숫자·시전 카드·스택 투사체의 연출과 배속·일시정지 규칙은 유지한다.

- 현재 전장은 7행 × 8열의 56칸 보드다. 원본 육각·배경 스프라이트, 아군 아바타와 몬스터, HP 바·수치, 아군 MP 바, 전투 문구·드롭을 표시한다.
- 수동 몬스터·보스 조우(`REPLAY`)는 `START_MANUAL_REPLAY`의 준비 미리보기에서 대원 3명을 왼쪽 28칸에 배치하고 `전투 시작`을 누른다. 요청 중·전투 중 사용자 재배치는 잠그며 서버의 양 팀 이동은 계속 재생한다.
- 전투 대기·전투 바닥은 던전별 `COMBAT_BACKDROP`를 사용한다. 숲은 `SourceAssets/MapBackdropTopDownAB_20260929/A_claude/02_forest.png`, 협곡은 `Assets/Backgrounds/combat-canyon-20261006.png`(becc6a6b19f04bfd9950a498b9da2fc0)를 D3vBO 그룹에 새로 등록한 이미지이며 왼쪽 아래·오른쪽 위 낭떠러지를 바깥 모서리로 옮기고 중앙 암반 배치 공간을 넓혔다. 가장자리 층상 암벽과 절벽 그림자로 높이감을 유지한다. 용암은 Assets/Backgrounds/combat-lava-20261006.png를 D3vBO 그룹에 등록한 이미지다. 중앙의 검은 화산암과 가장자리의 붉은 용암 흐름을 사용하며 전투 전용 RUID는 839b97f3e817445d8daaa51b9801ec22다. 설원은 Assets/Backgrounds/combat-snow-20261006.png(731ff485aa6b4b079296b20b803cb078)의 눈·얼음·설암 배경, 유적은 Assets/Backgrounds/combat-ruins-20261006.png(f39f5781cc044b2f9c0faa50b0f05a0c)의 석재 안뜰·무너진 성벽 배경을 D3vBO 그룹에 등록해 전투 전용으로 사용한다. 현재 5테마 모두 COMBAT_BACKDROP가 있으며 PC·모바일과 모든 등급에 같은 테마 이미지를 연결한다. 전 등급이 같은 테마 행을 공유하며 전용 전투 배경이 없는 테마는 기존 MAP_BACKDROP로 대체한다. 원본 비율을 유지하며 전투 영역 안에 표시한다. 노드 탐험의 던전별 배경과 전투 테마 조명은 기존 선택을 유지한다.
- 같은 배치 준비에서 전투를 시작하면 화면을 다시 열거나 공통 배경으로 되돌리지 않는다. 기존 NODE·보드·테마별 전투 바닥을 유지하며 배치 입력을 종료하고 인트로와 확정 기록 재생을 이어간다. 새 전투·화면 이탈에서는 기존 초기화·해제 절차를 유지한다.
- 서버 명령 응답의 `REPLAY` 분기는 지도 활동만 정리하고 전투 화면을 해제하지 않는다. `ManualExplorationMapGraphRequestPresenterLogic.SupportPresentCommandResult`에서 보드를 유지한 채 `START_MANUAL_REPLAY`로 넘기며, 재생 시작이 새 화면 초기화 또는 준비 보드 재사용을 판단한다. 정산·보상창 이동에서는 기존 전투 해제를 수행한다.
- 이미 계산된 자동 탐험·기록 리플레이는 배치 입력을 다시 요구하지 않는다. 이전 버전 기록은 기존 결과만 표시한다.
- **공유 보스전 UI 모드 (`BOSS_THREE_PARTY`)**: 신규 Run의 세 보스(일반·히든·차원)는 공통 `BOSS_THREE_PARTY` 보드 모드로 렌더링한다. 보스는 화면 중앙 상단(앵커 x=0.50, y=0.25)에 고정 기준 위치로 배치되고, 첫 번째 입장 소대는 좌측(x=0.22, y=0.48), 두 번째는 우측(x=0.78, y=0.48), 세 번째는 하단(x=0.50, y=0.78) 슬롯에 배치된다. 최대 9인(소대당 3인)과 보스 1체가 한 화면에 표시된다.
- **동적 합류 및 퇴장**: 전투 도중 다른 소대가 진입하면 전체 전투를 처음부터 다시 시작하지 않고 `PARTY_JOINED`로 해당 슬롯에 소대 유닛만 추가한다. 전멸 또는 이탈 시 `PARTY_DEFEATED`/`PARTY_LEFT`로 해당 슬롯 유닛만 제거하며 빈 슬롯은 다음 진입 소대가 재사용한다.
- **타깃 경고 및 연출 격리**: 보스의 각 공격은 하나의 대상 파티에 결속되며 화면 위험 영역·경고는 실제 피격 대상 소대에만 표시한다. 진행 중인 보스전은 LIVE 스트림(250ms 단위 청크)으로 관측되며, 큐 일시 소진 시 `WAITING_FOR_CHUNK`로 대기하고 최종 END 때만 전투를 종료한다.
- **승리 요약의 전투 결속**: LIVE 수신은 Run·보스·전투 ID를 대조하고, `AppendReplayCues`가 수용한 청크에 한해서 `StageVictory`를 호출한다. 지연 도착한 이전 전투의 END·승리 요약은 현재 전투의 종료나 승리 안내를 예약하지 않는다.
- 현행 시작 경로는 `BeginWithCompletion → ContinueStartupAfterReady`다. 과거의 전체 아바타 2차 프리로드·1.8초 타임아웃·인트로 워크인 게이트는 비활성 횡스크롤 초기화 블록이며 현재 시작 조건이 아니다. 개별 아바타의 비동기 표시·세대 검사는 유지한다.
- 이전 횡스크롤의 속도·리플레이 종료 조작은 보드에서 숨긴다. END 완료 콜백이 기존 결과·지도 복귀 흐름을 이어가며 로컬 화면 종료가 서버 결과·정산을 되돌리지는 않는다.
- MP 최대치 발동은 보유 고유 스킬의 메이플 이름·원본 이펙트 연출이다. 추가 피해 효과·전용 사거리·침묵 조건·실패 환급·배치 제한 시간은 미구현이다. 세부 계약은 [부록 17의 MP 시험 발동](17_Runtime_Implementation_Contract.md#mp-시험-발동-계약)과 [부록 10 §6.9](10_Dungeon_Exploration_Details.md#69-현재-2d-표시와-후속-플랫폼-확장)를 따른다. 미해결 수동 라이벌 전투(`RIVAL_REPLAY`)도 배치 준비와 던전 시간 정지를 거치며, 이미 확정된 기록은 추가 배치 없이 재생한다.

## 9. 정비·시장·우편·상점

**정비 화면 표시·입력 계약**: 갤러리는 데이터 로드 전부터 새 셸만 표시한다. 구 `CharacterRail`·`InstructorTab`과 외모 변경의 구 `Left/Center/Right` 컨테이너는 비활성 참조로 남긴다. 상세에서 재사용하는 개요·성장 컨트롤은 해당 상세 탭에서만 켠다. 상세 탭 전환은 뒤쪽 갤러리와 검은 배경을 끄거나 앞으로 재정렬하지 않는다. 외모 변경의 초상화·상태 문구는 `AppearanceLayout` 자식이며, 장식·설명·썸네일 스프라이트의 `RaycastTarget`은 꺼서 버튼 입력을 가로채지 않게 한다.

**2026-09-15 상세 계획 적용**: `OPEN_MANAGEMENT`는 캐릭터/교관 갤러리, `OPEN_MEMBER_DETAIL`은 JSON `{characterId, tab}`을 받는 M 상세, `OPEN_APPEARANCE`는 대원 ID를 받는 외모 변경 L 화면이다. 기존 `OPEN_CHARACTER_META`는 기록 탭 진입 호환 액션이다. 상세·외모 변경은 공통 방문 이력에 진입 상태를 기록하며 내부 탭 이동은 별도 방문을 추가하지 않는다. 외모 변경 취소/완료는 실제 직전 화면으로 돌아온다. 갤러리에서 열었으면 갤러리, 상세에서 열었으면 같은 대원·같은 상세 탭을 복원한다.

외모 변경은 좌측 기본·의상·장식 그룹 버튼(각 88×88)과 그룹별 2열 부위 버튼(112×88, 간격 16)·중앙 현재/변경 후 미리보기·우측 3열×4행 후보 카드·하단 변경권/취소/저장으로 구성한다. 그룹·부위·현재/변경 후 버튼은 선택 상태를 `UI.BLUE_SOFT_TAB.SELECTED`(노랑)/`AVAILABLE`(파랑) 파츠 교체로만 표시하므로 `.ui`에서 버튼 색 전환을 `None`으로 저작한다(`patch_appearance_tab_transitions.cjs`). 색 전환이 남아 있으면 화면 전환 중 잠금 때 회색 비활성 색이 입혀진 채 굳어 노란 탭이 탁한 황토색으로 보였다(2026-10-03). 총 17개 선택 항목은 기본 6개(피부색·귀 모양·헤어·헤어 색·얼굴·눈동자 색), 의상 7개(모자·상의·한벌옷·하의·장갑·신발·망토), 장식 4개(얼굴 장식·눈 장식·귀걸이·날개)로 나눈다. 헤어·눈동자 색은 현재 스타일의 공식 색상 변형만 표시하며 카드에 색상 표본을 함께 보여 준다. 외모 편집의 동작 버튼은 최소 88×88로 두고, 페이지 숫자·도움말과 초기화/한벌옷 해제는 커진 입력 영역에 맞춰 분리한다. `RequestCharacterAppearancePage`는 소유자 검증 후 서버 카탈로그의 인덱스·썸네일 RUID를 한 번에 최대 12개만 반환한다. 좌우 버튼은 페이지를 이동하며 선택 외모는 유지하고, 카드를 눌러야 미리보기가 바뀐다. 페이지 캐시와 요청 ID로 중복 조회·오래된 응답을 제어한다. 부위 탭은 현재 선택이 있는 페이지에서 시작하며, 해제 카드가 있는 부위는 그 한 칸을 포함해 페이지를 계산한다. 색상 변형 목록은 첫 페이지에서 시작한다. 전체 초기화, 변경 부위 표시, 한벌옷 해제를 제공하며 상의/하의 카드를 선택하면 한벌옷을 해제한다. 전체 크기의 기존 투명 패널과 썸네일은 클릭을 가로채지 않는다. 아바타 썸네일은 비율 유지(AspectOnly) 표시에서 아이템 자체 여백 때문에 상자 높이의 약 1.45배로 그려진다. 그래서 카드 아이콘 상자는 84×54(중심 y=+14)로 두어, 헤어·모자가 카드 위로 넘치거나 하단 이름을 덮지 않게 한다. 변경권 부족 시 저장을 막고 구매 확인을 제공한다. 외모 변경은 의상을 구매하여 영구 소유(옷장)하는 시스템이 아니며, **외형 변경권 1개를 소모해 대원의 현재 외형을 1회 재설정(덮어쓰기)하는 1회성 소모 권한**이다. 이전에 설정했던 외형으로 되돌릴 때도 동일하게 외형 변경권 1개가 소모되며, 무상 복원이나 자유 교체는 불가하다. 외모 변경은 순수하게 캐릭터의 외형만 변경하며 성격에는 일체 영향을 주지 않는다. 이름 변경은 기존 서버의 변경권 규칙을 사용하며 새 쿨다운을 임의로 추가하지 않는다.

외모 변경의 저장·구매 후 변경은 서버 검증과 리소스 적용이 끝난 **변경 후 미리보기**에만 제공한다. 현재 모습 비교 중에는 확정할 수 없으며 변경 후 버튼으로 편집 외형을 다시 확인한다. 새 선택·초기화·화면 이탈은 이전 응답과 리소스 로딩·표시 타이머를 무효화한다. 미리보기 요청이나 로딩이 `UI_APPEARANCE_TIMEOUT_SECONDS`(현재 8초)를 넘으면 변경 후 버튼으로 다시 불러오도록 안내한다. 유료 확정 시 대원·외형·날개·요청 ID를 고정하고 응답 대기 중 편집·프리셋·추가 구매·저장을 잠근다. 유료 응답 시간 초과는 잠금을 해제하여 새 거래를 만들지 않고 **같은 요청 재확인**으로 동일 거래를 재전송한다. 실패·성공 응답도 요청 ID로 구분하고, 화면을 닫은 뒤 구매가 완료되면 구매한 변경권은 보유하되 숨겨진 화면에서 외형을 자동 적용하지 않는다. 화면을 나갔다 같은 대원 또는 다른 대원으로 재진입한 경우도 별도 방문으로 취급하며 이전 응답이 새 방문의 선택·화면 이동을 바꾸지 않는다. 프리셋 저장·확인 중에는 유료 변경을 확정할 수 없고, 저장 완료·실패·시간 초과 시 전체 버튼 상태를 갱신한다. 프리셋을 덮어써 참조 revision이 바뀌면 로딩 중이거나 이미 준비된 변경 후 미리보기를 서버에서 다시 검증한다. 현재 모습 비교 중에는 그 화면을 유지하고 변경 후로 돌아갈 때 검증한다. 대원 정보 조회 실패·8초 무응답은 저장·구매·프리셋 편집을 잠그고 변경 후 버튼을 대원 정보 재조회로 바꾼다. 재조회는 새로운 읽기 요청 ID를 사용하며 성공 시 원래 버튼으로 돌아간다. 언어 갱신은 문구만 다시 표시하며 편집 중인 변경 후 외형을 저장된 외형으로 되돌리지 않는다. 프리셋 불러오기는 미리보기 로딩 중이나 현재 모습 비교 중에도 실제 편집 값이 저장 외형과 다르면 교체 확인을 요구한다. 변경 없는 기본 선택은 확인 없이 불러온다. 거래 대기 중 복원된 변경 후 미리보기는 대기가 끝난 뒤 현재 방문의 같은 편집일 때 이어서 검증한다. 이전 방문의 구매 결과도 보유 변경권 표시에 반영하며 새 지갑 정보보다 오래된 수량은 무시한다. 변경된 소스 프리셋으로 미리보기·적용이 거절되면 슬롯 재불러오기 또는 초기화를 안내한다. 외형 저장은 끝났지만 결과 화면용 조회가 실패한 경우에는 같은 요청 재확인을 유지하고 새 변경권 차감 요청을 만들지 않는다. 저장 중·요청 제한·로드 준비 지연·저장 실패 같은 일시적 거절에도 구매/적용의 원래 요청 ID를 유지하고 명시적인 같은 요청 재확인을 제공한다. 이미 완료된 외형 거래는 이후 대원의 탐험 잠금·제거나 프리셋 변경으로 재확인이 막히지 않으며 추가 차감·외형 변경을 하지 않는다. 대원 조회 응답 역시 지갑 버전을 비교해 최신 변경권·차원 결정 수량을 유지한다. 외형 방문은 지정 대원 ID에 고정하며 대상이 사라지면 대원을 찾을 수 없다는 안내와 비활성 편집을 표시한다. 다른 대원으로 대신 전환하거나 방문 기록의 편집을 적용하지 않는다. 완료가 확인된 거래는 재차 유료 명령을 보내지 않고 대원 정보를 조회하며, 같은 방문에서 복원한 편집 초안은 이 조회에도 유지한다. 요청 ID가 맞아도 대원 데이터 버전이 오래된 조회는 로딩을 종결하지 않고 기존 시간 초과·재조회 경로를 유지한다. 현재 모습 비교 중인 복원 초안도 완료 거래 재조회로 지워지지 않으며, 저장된 비교 외형만 갱신한다. 방문 기록의 날개는 ID로 복원하여 후보 목록 순서 변화에 영향받지 않는다. 더 이상 보유하지 않은 날개는 다른 날개로 대체하지 않고 없음으로 복원한다. 프리셋 저장 응답의 최신 목록에서 편집 소스가 바뀌었거나 없어졌거나 사용할 수 없으면 이전 미리보기로 저장·구매 후 변경을 확정할 수 없다. 슬롯 재불러오기 또는 초기화를 안내하며 편집 값은 유지한다. 편집 소스 슬롯을 덮어쓰는 저장 응답이 시간 초과한 경우도 변경 후 미리보기를 서버에서 다시 확인해야 한다. 정상적인 자신의 슬롯 저장 응답도 소스 revision이 바뀌면 이전 미리보기의 revision만 교체하지 않는다. 슬롯 응답과 대원 조회는 버전을 비교해 최신 프리셋 목록을 보존하며, 슬롯 전용 응답으로 지갑 버전을 올리지 않는다.

장비 선택은 1200×760 S 팝업의 4×3, 페이지당 12개 그리드와 우측 사양·장착/해제·각인·판매 동작을 사용한다. 창고 상세 아이콘에는 등급 띠를 표시하지 않으며 선택 그리드 셀 하단에만 공통 그라데이션 띠를 표시한다.

- 대원 기록(`CharacterDetailUI`)은 `현역 / 은퇴` 목록을 사용한다. 현역은 **활동 기록**, 은퇴 대원·교관은 **공적 기록**이며 탐험·승리·보스 승리·몬스터 처치·자원 채취 횟수와 최고 레벨을 같은 형식으로 표시한다(최고 승급 문구는 표시하지 않음). 은퇴 목록은 읽기 전용이고 이름 변경·외형 변경은 현역에만 제공한다. 현역 활동 기록에는 `충성도 N / 100점`을 표시한다. 교관에게는 충성도가 존재하지 않으며 은퇴기록에도 충성도를 저장·표시하지 않는다. 대화 버튼·대사·쿨다운·충성도 레벨·효과는 없으며, 탐험 완료 정산마다 +1점만 지급한다.
- 정비 L 화면(`ExpeditionMaintenanceUI`)의 상위 탭은 캐릭터·교관이다. 캐릭터는 5열 세로 스크롤 갤러리와 우측 퀵 카드로 표시하고, 우측 퀵 패널의 상세 보기 버튼으로만 1720×900 M 상세를 연다. 같은 카드 재선택은 선택을 유지하며 화면을 전환하지 않는다. 성장방침은 M 상세의 개요·성장방침·기록 중 하나이며 편성 데이터와 기존 편성 기능은 별도 경로에 보존한다. 장비와 창고는 메인 화면의 독립된 창고 진입으로 통합하며 무기·방어구·장신구·소모품·재료·스킬석 6개 분류를 제공한다.
  - **정비 갤러리 퀵 패널(2026-10-04)**: 정비 캐릭터 탭은 최초 진입·다른 탭 왕복·다른 화면에서 복귀할 때 선택 없이 시작하고 우측 흰색 바탕 패널은 처음부터 계속 표시하고, 초상화·이름·레벨·별·스탯·버튼만 카드를 직접 선택한 뒤 표시한다. 왼쪽 대원 카드는 성격 접두사 없이 이름만 표시한다. 카드 아바타는 1.3배로 확대하고 아래로 옮겨 발이 이름 띠 바로 위에 놓이게 한다. 이름 글자 크기는 23.8(직전 28에서 15% 축소), 잠재력 별은 1.3배·중심 y −98→−93으로 조정한다. 오른쪽 퀵 패널은 성격·외모 변경 버튼과 숫자 스탯 목록을 숨긴다. 초상화·별·이름·육각형 그래프와 상세 보기 버튼을 직전 배치보다 20px 위로 올린다. 상세 보기 버튼은 내부 925×170에 0.4배율을 명시해 화면상 370×68·글자 26을 유지하고 클릭 영역은 370×88로 유지한다. 왼쪽 카드의 레벨은 좌측 상단 앵커·왼쪽 정렬에 여백 (10,6)으로 표시한다. 이름은 `CharacterFullDisplayName`으로 `대담한 하엘`처럼 표시하며, 한 번이라도 개명해 `nameSource=CUSTOM`이 된 대원은 이후 성격을 붙이지 않는다. 레벨은 패널 좌측 상단에 둔다. 여섯 실전 능력치는 대원 상세와 같은 DTO·공통 눈금·단색 스트립 육각형 그래프로 표시한다. 하단 상세 보기로 M 상세에 진입하며 성격·개명·외모 변경 기능은 기존 M 상세 경로를 유지한다. `patch_maintenance_gallery_profile.cjs`를 파츠 재적용에도 연결해 이 배치를 보존한다. 확대된 초상화를 자르는 부모 `Avatar` 마스크는 상단 y 108을 유지하고 이름 띠 상단 y −31까지 확장한다(높이 120→139, 중심 y 38.5). 초상화는 추가로 6px(확대 높이의 약 5%) 내려 중심을 카드 기준 y 34로 두고, 발 기준선 y −31을 이름 띠 상단에 맞춘다.
  - **외형 프리셋**: 미리보기 아래에 계정 공용 슬롯 1·2·3과 현재 미리보기 저장·미리보기로 불러오기 버튼을 배치한다. 비어 있음·저장됨·선택 상태를 표시하며 저장·불러오기는 무료라고 안내한다. 프리셋 덮어쓰기와 미저장 편집 교체는 내부 확인창으로 보호하고 ESC/뒤로가기는 확인창만 먼저 닫는다. 미리보기 응답·리소스 적용 완료 전에는 저장을 잠시 막는다. 진입·초기화는 현재 모습 탭을 선택하며, 현재와 같은 변경 후 외형은 변경권 구매·적용을 막고 동일 외형 안내를 표시한다. 무료 프리셋 저장은 그대로 허용한다. 덮어쓰기 확인창 제목에 대상 슬롯을 표시하고, 확인 중에는 뒤쪽 편집·슬롯·페이지 조작을 잠근다. 슬롯 선택은 색 전환 없이 파츠를 교체하며 상태 안내문은 자신의 영역에 맞춰 크기를 조절한다. 슬롯 응답만 갱신하므로 편집 상태와 화면이 초기화되지 않는다. 저장은 기존 Resources 주기·퇴장 저장에 합친다.

외형·프리셋 코드 검증(2026-10-08): `appearance_async_regression.py` 41건, `character_meta_wallet_receipt_regression.py` 13건, `appearance_preset_regression.py` 5건, `appearance_expansion_regression.py` 9건, `appearance_touch_layout.test.cjs` 2건 등 호스트 회귀 70건 통과. Resources schemaVersion 4의 프리셋 필드 부재·3슬롯 JSON 왕복, 프리셋 schemaVersion 1의 구 11필드/확장 16필드, 구 RUID 외형의 조회·재구성, 유료 변경의 실패 복구·저장 후 재로드·영수증 재시도 경로를 테스트 데이터로 확인했다. 저장 스키마·키·기존 슬롯 ID는 바꾸지 않았다. 정적 선택 검사 32건 중 31건 통과; `CharacterAppearanceSelectionSupportLogic`의 기존 메서드 수 41/40 초과는 변경 전후 동일하다. UI 린트는 오류 0건·기존 경고 12건이며 실제 의미 있는 UI 변경은 안내문 맞춤 4필드와 슬롯 전환 3필드뿐이다. 사용자 요청으로 Maker는 호출하지 않았다. Maker 빌드, 네이티브 아바타 렌더링·실제 터치, 게시 환경 재접속은 미검증이다. Maker 사용이 다시 허용되면 등록된 `OPEN_APPEARANCE` Navigate 경로로 이 항목을 확인한다. 이번 결과를 배포 또는 운영 DB 호환성의 실환경 검증 완료로 해석하지 않는다.
  - **승급 성격 비교**: `PromotionPersonalityUILogic`이 정비 갤러리(`MANAGEMENT`)·대원 상세(`MEMBER_DETAIL`)에서 보낸 승급 수령 요청 ID와 대원 ID를 추적하여 성공 직후 `ScreenRoot/PromotionPersonalityPopup`을 표시한다. 마법각인 `ChaosChoicePopup`의 좌우 카드·배경·선택 버튼 스킨을 `build_promotion_personality_popup.cjs`로 재사용한다. 기존/후보 성격의 이름·설명·효과를 비교하고 명시적 선택은 저장 성공 시 닫는다. `기존 유지하고 닫기`/ESC/화면 이탈은 이전 성격 유지 요청을 보낸 뒤 팝업을 숨긴다. 화면 루트가 먼저 숨겨져도 요청을 생략하지 않는다. 실패·30초 응답 지연은 같은 선택·요청 ID로 재시도하며, 숨긴 이전 화면을 늦은 응답으로 다시 열거나 갱신하지 않는다. 확정 요청 중에는 명시적 선택을 다른 선택으로 바꾸지 않으며 다음 승급 요청이 미확인 선택을 덮어쓰지 못한다. 선택 전 강제종료는 `AccountMigrationLogic`의 로그인 저장 경계에서 이전 성격 유지로 종결한다. 이미 저장된 새 성격은 재접속 시 보존한다. 외형 저장은 성격 결정 경로로 사용하지 않으며 대원 기록의 옛 유지/적용 버튼과 바인딩은 제거했다.
  - **캐릭터 갤러리·상세(2026-09-15)**: `Docs/plan/UIUX_Maintenance_Detail_Plan.html`의 A2·C2를 적용한다. L은 1920×1080, 중앙 콘텐츠는 1480px 폭이며 카드 180×224를 5열 GridView로 배치한다. 1000×600 목록은 세로 드래그로 탐색하며 페이지 버튼을 사용하지 않는다. 전체·출정 가능·부상 필터, 레벨·충성도 정렬과 방향 전환을 제공한다(2026-10-05 이름·승급 정렬 제거, 두 기준 모두 처음 선택 시 내림차순). 저장된 `RETIRED` 갤러리 필터는 `ALL`로 복원한다. 필터/정렬 변경 시 스크롤을 처음으로 이동하고, 대원 선택 시 유지하며, 뒤로가기 시 방문 당시 위치를 복원한다. HTML은 배열 참고이며 대원 상세의 디자인은 ui-parts-v1의 blue-soft-volume 파츠와 07-character-detail-improved·08-growth-policy-improved·09-character-record-improved 레퍼런스를 사용한다. M 개요는 아바타·능력치·장비/스킬의 세 카드다. 고유 1개 → 기본 1~5의 논리 인덱스를 보존한다. 슬롯에는 이름 없이 스킬 아이콘을 표시하고 기존 슬롯 유형 색상은 4px 테두리로 유지한다. PC에서는 마우스를 올린 동안만 포인터 오른쪽 아래의 밝은 불투명 사각 툴팁에 아이콘·스킬명·등급(예: 등급: 영웅)·액티브/패시브·전체 효과·쿨타임을 표시한다. 툴팁 카드는 `MonsterInfoTooltipPresenterLogic.ShowSkillEntry`·`Layout`·`Position`을 공유하며, 대원의 현재 숙련도는 설명 아래에 덧붙인다. 슬롯 위 투명 88px `TouchArea`가 가장 위의 레이캐스트 대상이므로 `UITouchReceiveComponent`를 두고 슬롯과 같은 Enter/Exit 처리를 연결한다(`patch_remaining_ui_qa.cjs`, 2026-10-03). 화면 가장자리에서는 반대 방향으로 전환하고 화면 안으로 제한한다. 잠김·빈 슬롯에는 스킬 아이콘과 등급·레벨을 숨기며, 이탈·탭 변경·대원 변경·화면 종료 시 툴팁을 닫는다. 모바일은 기존 탭으로 보기/닫기를 유지한다.
  - **육각형 능력치**: 힘·민첩·지능·체력·감각·행운의 각 꼭짓점을 실전 능력치에 비례해 늘리는 레이더 차트로 표시한다. 반경 110, 4단계 격자, 반투명 채움과 윤곽선을 사용한다. 대원 간 비교를 위해 같은 스냅샷의 모든 대원에게 공통 눈금 상한을 적용한다(최대 능력치를 10 단위로 올림, 최소 20). 상한과 각 능력치 숫자를 함께 표시한다. 대원 데이터 로딩 전에는 값 도형을 숨긴다. 대원 상세는 동일한 DTO·반경·눈금으로 계산한 도형을 그린다. 이 월드에서는 네이티브 Line/Polygon GUI 렌더러가 화면에 그려지지 않아(2026-10-02 Maker 시험: 같은 위치의 시험 스프라이트는 보이고 빨간 시험 다각형은 보이지 않음), `ExpeditionMaintenancePresenterLogic.RenderRadarStrips`가 `Radar/StripLayer` 아래에 단색 사각형(`UI.SOLID_STRIP.RECT`)을 회전·늘려 4단계 육각 격자(바깥 고리는 진하게)·6개 축선·값 윤곽선을 그린다. 격자는 처음 한 번만 만들고 대원이 바뀌면 값 윤곽선 6개만 옮긴다. 반투명 채움은 스프라이트 수를 늘리지 않기 위해 생략한다. 패널 전환과 함께 같은 UI 배율로 확대·축소한다. 눈금 문구(`눈금 0-N · 장비·특성 반영`)는 레이더 아래가 아니라 `능력치` 제목 줄 오른쪽 끝에 둔다.
  - 대원/교관 갤러리의 필터·정렬 버튼은 실효176×88이며 목록과16 이상 간격을 둔다. 정렬 메뉴2행(248×240, 상단 위치 유지)과 빈 목록 초기화도 높이88을 유지하고 가상 로스터의 셀/스크롤·필터/정렬 조건은 바꾸지 않는다.
  - **배치 소유권**: 현재 `ExpeditionMaintenanceUI.ui`와 `MaintenanceDetailLayoutLogic`·`MaintenanceInstructorLayoutLogic`이 A2/B/C2 배치를 소유한다. 이전 `patch_maintenance_character_profile.cjs`·`patch_warehouse_interactions.cjs`의 전체 배치를 그대로 재실행하면 신규 상세 배치가 덮이므로 적용 범위를 확인한다. 기존 스탯 아이콘 RUID와 장비/스킬 바인딩은 유지한다. `patch_member_detail_blue_soft_volume.cjs`가 세 상세 탭의 파츠·좌표를 재적용한다. 큰 패널과 사각 유광 버튼은 Sliced로 표시하며, 짧은 버튼은 공통 내부 높이·역배율 보정을 적용하고 탭 선택은 금색, 성장 능력치 선택은 민트색이다. 상세 탭 버튼은 원본 PNG 테두리만 사용하고 SpriteGUIRenderer의 Outline·DropShadow는 끈다. 공통 제목 바는 `header-window-soft-blue` 전용 파츠를 1696×104, 위치 (0, 388), Simple·흰색 틴트로 표시한다. 레퍼런스처럼 작은 모서리 곡률, 위에서 아래로 짙어지는 청색 그라데이션, 얇은 상단 하이라이트와 은은한 단풍 무늬를 사용한다. 창 테두리 안쪽에 배치하며 단색 직사각형·둥근 버튼형 헤더·추가 Outline/DropShadow는 사용하지 않는다. 기록의 다섯 행은 기존 현역·은퇴 기록 프레젠터의 현지화된 텍스트를 재사용한다.
  - **세부 스탯**: 육각형 아래 2열×5행에 물리공격력·마법공격력·물리방어력·마법저항력·치명타 확률·회피율·화염/빙결/바람/대지 공격력을 표시한다. 장비·패시브·성격 보정 이후 전투 유닛과 같은 서버 계산 경로를 사용하며, 출정 후 파티 조합이나 전투 중 버프를 의미하지 않는다. 값이 없는 응답은 `—`로 표시한다. 각 행의 아이콘은 MSW에서 검색한 32×32 sprite RUID를 사용한다. 확률은 %이며 속성 공격력은 추가 고정 수치다. 승급·교관 배정·은퇴·방출 버튼은 M 상세의 개요 탭 하단에만 표시한다. 성장방침·기록에서는 Footer를 숨기고 해당 공간을 비워 두며, 세 탭의 외곽 패널 크기(1720×900)와 중심, 공통 헤더·탭 위치는 유지한다.
  - 레이더의 native PolygonGUIRenderer/LineGUIRenderer 엔티티(6개 데이터 점·4개 격자·6개 축선)는 값 계산 경로로 남아 있지만 화면에는 그려지지 않는다. 실제 표시는 위의 런타임 단색 스프라이트 36개(격자 24·축선 6·값 6)가 맡는다. 예전 scan-row/edge/grid/spoke 저작 스프라이트 256개는 다시 만들지 않는다.
  - 상세 배치 보정(`patch_member_detail_feedback.cjs`, 2026-10-02): 별 등급(`AvatarPanel/AbilityRating`)은 헤더 아래 경계에 걸쳐 있던 y 334에서 아바타 카드 안쪽 상단 y 290으로 내렸다. 하단 Footer(승급·교관 배정·은퇴하기·방출하기)는 y −376으로 올려 패널과의 간격(26)과 창 아래 여백(30)을 맞췄다.
  - **구조 검토(2026-09-27)**: 정비 `.ui`의 작성682개는 상세/성장323·갤러리/교관102·창고137·루트 팝업77·공통43을 합친 수이며 동시 표시량이 아니다. 가변 목록7개는 각각 하나의 템플릿을 가진 GridView6개/RecycleScrollView1개를 사용한다. CharacterRail은 갤러리에서는 숨겨도 창고 대원 선택에 쓰이므로 단순 삭제 대상이 아니다. 고정 개수 상한 대신 계층·재사용·소유권·정리·입력을 검토하며, 실측과 미해결 항목은 증분 계획서 §17.16을 따른다.
  - **교관 탭**: 캐릭터와 동일한 180×224 카드, 5열 세로 스크롤과 우측 교관 상세 패널을 사용한다. 전체·미배정·배정 중 필터, 등급 정렬과 등급 텍스트·배정 상태 표시를 제공한다. 교관 초상은 은퇴 원본 대원의 보존된 외형을 사용한다. 상세에는 이름·등급·성향·전승 스킬·배정 정보를 표시하고, 출정 가능한 대원 칩 선택 후 배정하거나 해제한다. 동률 성향이 미확정이면 공적 기록 버튼 자리에 후보 전환·성향 확정 버튼을 표시한다. 확정 뒤 공적 기록 버튼을 복원한다. M 상세의 교관 버튼은 760×420 선택 팝업을 열며 저장 성공 뒤 닫고, 실패 시 선택과 창을 유지한다. 배정된 대원에게 다른 교관을 중복 배정하는 버튼은 비활성화한다. 대기 중 실제 갤러리/선택 창 버튼은 중복 전송을 막고, 응답 지연은 같은 요청 재확인을 제공한다.
  - **은퇴에서 교관 사용까지**: 기능 점검 차단은 유지한다. 차단을 통과한 은퇴 화면은 선택한 전승 스킬의 은퇴 시작·작업 수령을 연속 처리하고, 서버 스냅샷에서 교관 생성을 확인한 뒤 정비하기 교관 탭으로 이동한다. 최신 조회에서 새 교관을 선택하고 필터를 전체로 맞춘다. 취소는 정비하기로 복귀하며, 남아 있는 미수령 은퇴 작업의 재진입은 기존 수령을 이어간다. 저장 실패는 같은 화면에서 안내하고, 응답을 확인하지 못하면 원래 ID·대상으로 재확인한다.
  - **통합 창고의 아이템 분류**: 소모품(각성석/각인서 등), 재료(던전 승급 재료 등), 스킬석을 세부 카테고리 버튼으로 전환하여 인벤토리 아이템을 직관적으로 관리한다.
    창고 진입·분류 변경 시 보이는 아이템을 왼쪽 위에서 오른쪽 아래 대각선 순서로 Cascade 재생한다(0.32초 이동, 0.2초 페이드인, 0.035초 간격, 시작 지연은 (행+열)×0.035초로 같은 대각선이 함께 시작하며 0.25초 상한 없음, 카드 높이 1/4 아래에서 상승). 분류·탭 이동과 닫기는 페이드아웃 없이 즉시 기존 카드를 숨기고 모션을 취소한다. GridView가 배치하는 셀 루트 아래 MotionContent에 프레임·수량·아이콘을 묶어 상승 좌표가 그리드 배치에 덮이지 않도록 한다. 아이템 선택·수량 갱신·스크롤은 등장 효과를 반복하지 않으며, 동일 인덱스 셀의 레이아웃 갱신은 진행 중 효과를 취소하지 않는다. 실제 재활용 셀과 세션 종료에서는 모션을 취소·복원하고, 이전 분류의 지연 콜백은 세대 번호로 무효화한다.
  - **통합 창고 목록 배치**: 저작 기준 GridView는 장비·소모품/재료/스킬석 모두 924×704px이며 한 변 (924 − 간격 9×10px)/10 = 83.4px 정사각 카드 10열을 배치한다(`patch_warehouse_browse_controls.cjs`). 간격은 10px, 내부 여백은 0이고, 스크롤바는 숨김(`ScrollBarVisible`=Hide)이라 폭을 차지하지 않는다. 기존 112px 카드 내용(아이콘 84×84px)은 `MotionContent`에서 셀/112 배율로 줄인다. 한 화면에 7행(70개)이 보이며 이후 항목은 세로 스크롤로 확인한다. 자세한 실행 중 맞춤은 아래 창고 공용 배경 항목을 따른다.
  - **장비 카드 등장**: 창고 장비 분류 진입·창고 재진입·무기/방어구/장신구 분류 변경 시 보이는 카드를 왼쪽 위에서 오른쪽 아래 대각선 순서로 상승·페이드인한다(이동 0.32초, 페이드인 0.2초, 카드 간격 0.035초, 시작 지연은 (행+열)×0.035초로 같은 대각선이 함께 시작하며 0.25초 상한 없음, 높이 1/4 아래에서 시작). `EquipmentGridSlot1/MotionContent`에 프레임·아이콘·레벨 배지·소유자·장착 표시를 묶고 셀 루트는 클릭과 그리드 배치를 담당한다. 분류 전환은 기존 카드를 즉시 숨기고 새 셀 갱신 및 시작 자세 설정 후 표시한다. 장비 선택·스크롤은 등장 효과를 반복하지 않으며, 탭 이탈·재활용·세션 종료 시 이전 모션과 지연 콜백을 취소한다.
  - **차원 결정 파편 교환**: 창고의 재료 분류에서 지갑의 `dimension_crystal_fragment` 수량을 표시한다. 해당 아이템의 `kind=DIMENSION_FRAGMENT` 슬롯을 선택하면 “100개 교환” 버튼으로 요청한다. 서버 snapshot의 `dimensionFragmentExchangeCost`(현재 100) 이상 보유했을 때만 버튼을 활성화하며, 문구는 `ui.maintenance.dimension_exchange`를 사용한다. 성공 응답 후 최신 지갑을 반영하고 부족 응답은 `DIMENSION_FRAGMENT_INSUFFICIENT`로 처리한다. 교환은 선택 캐릭터 없이 계정 지갑을 대상으로 요청하며, Character bridge에 등록된 rate 정책을 거친다. 공개 경로의 파편 부족 응답과 분리 fixture의 교환·저장 실패 복구 검증 범위는 부록 03 §3과 작업 기록을 따른다.
  - **장비 탭 마법각인 진입 및 3소켓 정보 표시**: 창고의 `EquipmentTab/CurrentPanel/Engraving1~3/Label`에 번호 접두사 없이 빈 소켓 또는 옵션명·수치·티어를 표시한다. `MagicEngravingPresenterLogic.FormatSocketLine().optionText`를 재사용하며 전용 마법각인 화면의 소켓 선택·PowerScore 표시는 별도 계약을 따른다. 장비를 선택하면 하단 `마법각인` 바로가기 버튼이 활성화되며, 누르면 전용 `MagicEngravingUI` 화면으로 즉시 전환된다. 또한 창고 탭에서 주문서/정제석 `사용하기`를 누를 경우에도 마법각인 화면이 열리며 해당 주문서/정제석이 대기 선택된다.
  - **각인 계승**: 마법각인 상세 하단에 `각인 계승` 버튼을 추가한다. 1200×720 하위 창에서 원본/대상 각인 비교, 대상 이전·다음 선택, 10,000 메소 비용과 원본 소모 안내를 표시한다. 확인을 두 번 눌러 실행하며 대상 변경 시 확인 상태를 해제한다.
  - **마법각인 전용 화면 (`MagicEngravingUI`)**:
    - **좌측 장비 선택 패널 (648px)**: 4열 가로 배치 + 세로 스크롤 `GridViewComponent` (120×150 타일: 아래부터 등급 띠·`부위 | Lv` 라벨·아이콘을 겹치지 않게 쌓고, 최적화 표식은 왼쪽 위, 장착 표식은 오른쪽 위)로 보유 장비 전수를 탐색할 수 있으며, 선택 전환 시 전체 그리드 재로딩 없는 부드러운 인플레이스 하이라이트를 지원한다.
      - 타일 표시(2026-10-03): 창고 그리드와 같은 블루스카이 파츠를 쓴다. 기본은 `slot-empty`(`UI.BLUE_SOFT_CARD.AVAILABLE`), 선택 장비는 `slot-selected`(`UI.BLUE_SOFT_CARD.SELECTED`)를 Sliced로 표시하며 `MagicEngravingPresenterLogic.ApplyEquipmentFrame`이 바꾼다. 던전 테마 아이템 슬롯과 금색 선택 테두리(`HighlightBorder`)는 쓰지 않는다.
      - 장착 표식: 짙은 녹색 바탕 위 글자를 흰색으로 표시한다(`patch_engraving_blue_sky_parts.cjs`).
      - 각인 계승 창: `취소`는 다른 블루스카이 확인창처럼 secondary 파츠를 쓰고, `계승 내용 확인`만 primary 파츠를 쓴다.
    - **우측 상세 및 소켓 영역 (704px)**: 선택된 장비의 아이콘, 부위, 레벨, 전투력, 주 전투 스탯(물리/마법 공격력, 피해감소, 치명타율 등) 및 세부 속성 스탯을 표시하며, 하단에 3개의 세로 소켓 행을 제공한다.
    - **소켓 인터랙션 & 모드 진입**:
      - 1회 클릭: 해당 소켓 선택 및 하이라이트 전환
      - 더블 클릭 (0.35초 이내) 또는 `옵션 변경` 버튼: 해당 소켓 대상 효과변경 모드 진입
      - `수치 재설정` 버튼: 점유된 소켓에 한해 정제석 수치 재설정 모드 진입
      - 효과변경·수치 재설정 패널(`ActionPanel`)의 선택 소켓 줄은 밝은 `panel-row` 바탕에 남색 글자이며, 티어 확률표·출현 가능 옵션·주문서/정제석 이름과 설명은 자동 맞춤(최대 20~21pt, 최소 13~15pt)으로 상자 안에 줄인다. 옵션 풀 상자는 624×76, 설명 상자는 500×60이다(2026-10-02 플레이테스트: 어두운 띠의 남색 글자, 상자 밖으로 넘치는 긴 옵션 목록 수정, `patch_magic_engraving_layout.cjs`).
    - **혼돈 주문서 선택 팝업**: 이전 옵션 카드와 신규 옵션 카드를 나란히 노출하여 [기존 옵션 유지(`KEEP_PREVIOUS`)]와 [새 옵션 적용(`APPLY_CANDIDATE`)] 중 유저가 직접 선택할 수 있다. 서버 재조회 스냅샷의 `pendingEngravingChoice`가 없으면 선택 팝업과 토큰을 함께 지우며, 대기가 남아 있으면 해당 후보로 복구한다. `VERSION_CONFLICT` 응답에서는 최신 전체 스냅샷을 다시 받을 때까지 혼돈 준비·확정, 정제와 상속의 추가 변경을 막고 유료 요청은 자동 재실행하지 않는다. 물리 피해 감소와 마법 피해 감소는 별도 이름으로 표시하고 옵션 풀 중복은 번역 이름 대신 정규화한 옵션 ID로 제거한다.
    - **정제석 수치 하락 방지 체크박스**: 기본 재설정은 정제석 1개와 10,000메소를 소모하며 수치가 하락할 수 있다. 체크박스를 선택하는 보호 재설정은 정제석 1개와 총 50,000메소를 소모하며 이전 수치 이상을 보장한다. 패널 설명과 보호 비용 라벨에도 두 방식의 비용을 표시한다.
  - **승급 팝업**: 레벨 상한 미달 상태에서도 승급 팝업(`N차 승급 → M차 승급`)을 열어 필요 레벨(현재 차수 상한 Lv10/20/30/40, `현재 / 요구`) 및 던전 승급 재료/메소 요구량과 보유량을 확인할 수 있으며, 조건 미달 시 확정 버튼이 비활성화된다. 창은 760×720이고, 조건은 창 가운데에 680×60 칩(행 배경 + 44 아이콘 + 굵은 26 이름 + 굵은 28 `현재 / 요구` 수량, 천 단위 쉼표, 레벨은 `Lv.4 / Lv.10`)으로 표시한다. `ExpeditionMaintenancePresenterLogic.LayoutPromotionRows`가 보이는 칩을 세로 가운데에 모으며, 요구 레벨·메소는 한 줄씩, 재료가 2개 이상이면 334×60 두 칸씩 나란히 놓는다(이름 148·수량 84 폭이라 `바람의 정수`도 한 줄). 재료 이름은 성장 아이템 카탈로그 표시명(`GrowthItemCatalogLogic.ItemName`)이고, 재료 아이콘은 `ItemIconFitLogic.Apply`로 메소 아이콘과 같은 크기로 키운다(2026-10-10). 하단 `CapNoteText`에 구간별 레벨 정지 안내를 표시하고, 버튼은 왼쪽 취소, 오른쪽 노란색 승급 확인이다(2026-10-09).
  - **교관 배정 팝업**(`MemberChrome/InstructorPicker`, 760×420, 화면 가운데): 제목, 가운데 카드(교관 이름·요약·배정 상태), 카드 아래 `i / n` 쪽수, 좌우 큰 화살표로 교관을 넘기고 하단에 취소·배정 해제·`배정`(파랑)을 둔다(각 208×88, 터치 최소 높이 88). 화면 전체 `Backdrop`(어둡게 0.65)을 누르면 취소처럼 닫힌다. 실행 중 형제 순서가 저작 순서를 따르지 않아 `CyclePicker`가 열 때마다 `Backdrop`·`PanelFrame`을 맨 아래로 고정한다(2026-10-09).
  - **숙련도 팝업 진입 버튼**: 장비·스킬 카드 하단에 `스킬 숙련` 버튼(`AvatarPanel/MasteryOpenButton`)을 두고, 누르면 별도 루트 UI `SkillMasteryUI`가 열린다. 정비 탭이 이미 들고 있는 클라이언트 스냅샷과 스킬 항목을 그대로 넘기므로 진입 시 서버 조회가 없다.
- 숙련도 팝업(`SkillMasteryUI`)은 보유 스킬의 슬롯 숙련도를 올리는 화면이다. 숙련도 팝업의 시작·세션 초기화·부모 화면 이탈은 애니메이션을 취소하고 루트를 즉시 숨겨 초기화 순서에 의존하지 않는다. 정비 화면에서 열린 팝업을 닫을 때만 페이드아웃한다. 상단에 안내 문구와 보유 숙련의 돌 수, 하단에 교체 환급률·돌 1개당 경험치를 현재 투영 데이터로 표시한다. 돌 1개 미만은 버리며 새 스킬은 Lv1·경험치 0, 상한 초과로 버린 경험치는 환급 대상이 아님을 안내한다. 스킬 관리와 레벨업·전승 교체 확인창에는 예상 환급 돌 개수를 표시하고, 성공 응답의 `masteryRefund`는 양수 환급에만 공통 `RewardAcquireOverlayLogic`으로 숙련의 돌 획득 카드를 표시한다(스킬 관리·레벨업·전승). 0개·동일 스킬 숙련도 유지·중복 응답에는 보상 UI를 띄우지 않으며 환급 토스트도 띄우지 않는다. 스킬 관리의 동일 스킬 유지 안내는 화면 내부 상태 문구로 남긴다. 스킬 관리 상태칸은 비용·예상 개수만 표시하고 상세 규칙은 설명칸에 둔다. 영어 문구도 수용하도록 설명칸 높이 188, 숙련도 창 높이 760·환급 고지 높이 96, 레벨업 교체 패널 높이 520·메시지 높이 260을 확보했다.
- 보유 스킬 창(`SkillLoadoutUI`)은 전투 배치 준비 중 캐릭터 클릭 또는 정비의 대원 상세 → 개요 탭 → 스킬 영역 하단의 **스킬 관리**로 연다. 일반 슬롯 5개와 고유 스킬 1개를 왼쪽 행에 표시하고, 오른쪽에서 선택한 스킬 설명과 보유 스킬석을 확인한다. 일반 슬롯 및 스킬석 선택 → 변경 전·후 확인 → 확정으로 기존 스킬석 사용 요청을 보낸다. 고유 슬롯은 정비 갤러리(`MANAGEMENT`)와 대원 상세(`MEMBER_DETAIL`)에서 획득한 일반 고유스킬로 교체할 수 있고, 전투 준비(`NODE`)·잠긴 슬롯·출전 잠금·시설 작업 중에는 교체할 수 없다. 창을 닫으면 기존 배치 또는 대원 상세의 선택을 유지한다. 상세 규칙은 부록 13의 보유 스킬 UI 절을 따른다.
  - 화면 구성(`patch_skill_loadout_blue_soft.cjs`): 왼쪽은 `장착 슬롯` 제목 아래 스킬 아이콘이 붙은 슬롯 카드 6개, 오른쪽 위는 **현재 스킬 → 바꿀 스킬** 아이콘 비교 카드(후보 미선택 시 `오른쪽 목록에서 선택`)와 설명, 그 아래는 후보 제목·페이지 이동을 한 줄에 두고 아이콘이 붙은 후보 행 4개, 맨 아래는 안내 문구와 **장착·교체하기** 버튼이다. 홈에서는 선택 카드가 노란 안전 버튼(`UI.BLUE_BUTTON_SAFE.ACCENT`)·남색 글자, 나머지는 남색 안전 버튼이며 잠긴 슬롯은 반투명에 자물쇠 아이콘을 표시한다. 던전 문맥(`HubThemeLogic.DungeonContext`)에서는 기존 색조 표시를 유지한다.
  - 슬롯 1~5를 행으로 나열한다. 각 행은 스킬명 · 현재 레벨 · 가로 경험치 바 · `현재/필요` 수치 · `-` / 사용 개수 / `+` 로 구성한다. 고유 스킬과 잠긴 슬롯 행은 숨긴다. 올릴 수 있는 스킬이 없으면 빈 상태 문구를 띄운다.
  - `+`/`-`는 **미리보기 전용**이다. 누른 만큼의 돌을 서버 규칙과 같은 계산으로 반영해 바를 채우고, 레벨업 분량을 넘기면 레벨 숫자가 바뀌고 바가 초기화된 뒤 남은 경험치만큼 다시 찬다. 최대 레벨에 닿으면 레벨 칸이 `최대`로 바뀌고 경험치 칸은 비며 그 행의 `+`가 더 이상 늘지 않는다. 배분 합계가 보유량을 넘지 못한다.
  - `확인`은 돌을 쓴 행만 모아 **한 요청**으로 보낸다(행별 개별 요청은 서로의 `dataVersion` 증가와 경쟁한다). 서버가 잔량과 진행을 다시 계산하므로 조작된 미리보기로 레벨을 벌 수 없다. 이미 완료된 같은 사용 요청의 재전송은 이후 대원 상태가 달라져도 성공으로 확인하며 추가 차감하지 않는다. 원래 인자를 바꾸면 `REQUEST_CONFLICT`로 거절한다. 닫기·확인 후에는 미리보기를 폐기한다.
  - 이 팝업은 정비 탭의 하위 팝업이라 `UIScreenStateLogic`의 배타적 modal 루트 맵에 없다. 따라서 `UIPresentationEvent`의 `SCREEN_STATE`/`CHANGED`를 구독해 현재 화면이 `MANAGEMENT` 또는 `MEMBER_DETAIL`이 아니게 되면 스스로 닫는다.
- 스킬 선택·거절·은퇴 및 스킬 관리의 조회·변경 응답이 제한시간 내 오지 않으면 **같은 요청 재확인**을 표시한다. 스킬 선택은 최초 대기 화면을 갱신하기 전에 요청 소유권과 제한시간을 함께 설정하므로 화면 갱신 중 업데이트가 실행돼도 즉시 시간 초과로 판정하지 않는다. 최초 ID·작업·대상·슬롯·버전으로만 수동 재전송하며 선택 편집은 계속 잠근다. 닫기·새 방문은 이전 재확인을 폐기한다. 같은 고유 전승의 구형 ID는 숙련도 유지, 몬스터 구형 ID의 중복 스킬북은 등급 보상으로 안내하며 다른 고유 차수는 교체다.
- 스킬 습득 창(`SkillChoiceUI`)은 가이드 문구, 후보 버튼, 5개 슬롯 카드, 숙련의 돌 수령 버튼, 상태 텍스트 간의 겹침이 없는 정돈된 레이아웃을 제공한다.
  - 우드 테마는 폐기했다. 레벨업 결과·레벨업 스킬 선택은 정산 직후(던전 문맥)에 열려도 항상 블루스카이 스킨을 쓴다. `HubThemeLogic.UsesDungeonSkin(groupName)`이 `SkillChoiceUI` 그룹에 대해 항상 false를 돌려주고, `SkillChoiceUILogic`의 홈/던전 분기도 이 판정을 쓴다.
  - 성장 레이아웃의 왼쪽 초상(`Window/GrowthPortrait`)은 하늘 아치 배경(`StageSky`)·금색 아치 프레임(`StageFrame`) 위에 아바타를 세우고, 이름은 프레임 아래 파란 리본(`NameRibbon`) 위 흰 글자, 레벨 릴(`GrowthLevel`)은 프레임 위 남색 배지(`LevelBadge`)에 흰 글자로 둔다(`tools/msw/builders/patch_skill_choice_growth_stage.cjs`, 홈 배치는 `lib/blue_sky_polish.cjs`).
  - 위쪽 **새 스킬 카드**(`Body/NewSkillCard`)에 아이콘 오른쪽에 이름과 괄호 등급, 그 아래 장착 가능 슬롯을 표시하고 액티브/패시브는 카드 오른쪽 위에 분리한다.(효과 설명은 아이콘 호버 툴팁에만 둔다, 카드의 `Desc`는 비활성), 가이드는 질문 한 줄(`새로 X을(를) 배웠습니다. 장착하시겠습니까?` / `어느 슬롯에 X을(를) 장착할까요?`)만 둔다. 신규 레벨업에서는 교관 전승 성공 시 전승 스킬 1개만 이 동선으로 표시하며 장착·교체·거절할 수 있다. 전승이 없으면 스킬 습득 화면을 열지 않고 다음 성장 처리로 진행한다. 업데이트 전에 저장된 일반 후보 2개만 기존 선택권을 보존해 순서대로 확인한다.
  - 새 스킬 카드 아이콘과 장착된 슬롯 아이콘의 호버는 공용 `SkillTooltip`을 열어 이름·등급·종류·전체 효과·쿨타임을 표시한다. 몬스터 스킬은 던전 몬스터 정보와 같은 `MonsterInfoTooltipPresenterLogic.ShowSkill`·기준 설명을 사용하고, 고유 전승은 후보/장착 슬롯 각각의 실제 차수로 설명한다. 빈 슬롯·잠긴 슬롯에는 툴팁이 없으며, 마우스 이탈·다음 후보 렌더·확인창·닫기·세션 초기화 때 숨긴다. 초기 장착 질문에서는 아래 아이콘 줄(`Body/SkillIconRow/BoxN`)이 같은 호버를 제공하며 클릭은 받지 않는다. 슬롯 선택 단계의 슬롯 버튼 아이콘 클릭은 활성 슬롯 버튼의 기존 장착 경로로만 전달한다.
  - 습득 여부(`장착하시겠습니까?`) 단계에서는 슬롯 버튼 대신 대원의 현재 슬롯을 아이콘만 있는 가로 한 줄(`Body/SkillIconRow`, 정비 상세 스킬 상자와 같은 88 프레임·72 안쪽·64 아이콘, 96 간격)로 읽기 전용 미리보기한다. 프레임 색은 정비 화면 팔레트(`ExpeditionMaintenancePresenterLogic.ResolveSkillBoxClass/Background`: 잠김 회색·궁극 보라·액티브 파랑·패시브 올리브)를 `skillRules.slotUnlocks` 권한으로 고르며, 빈 슬롯은 아이콘 없이 프레임만, 잠긴 슬롯은 회색 프레임으로 둔다(`patch_skill_choice_slot_icon_row.cjs`). `예`를 누른 슬롯 선택 단계에서는 기존 슬롯 카드(현재 장착 스킬 아이콘과 이름, 빈 슬롯은 `비어 있음`, 잠긴 슬롯은 `잠김`)로 바뀌며, 장착 불가 슬롯을 반투명으로 낮추되 누르면 제한 사유 알림을 띄운다. 잠긴 슬롯은 누를 수 없다. 교체 확인 팝업은 메시지 위에 기존 → 새 스킬 아이콘을 보여 준다. 홈에서는 주 행동 버튼(예·계속·다시 시도)을 노란 안전 버튼으로 표시한다(`patch_skill_choice_blue_soft.cjs`). 연속 성장 2열 배치에서는 `ConfigureGrowthLayout`이 카드와 그 하위 요소·아이콘 줄까지 오른쪽 패널 폭에 맞춰 재배치하고 닫을 때 원래 배치로 복원한다. 이 배치의 슬롯 버튼은 한 행 3개(220 간격)이며 다 차지 않은 마지막 행은 가운데 정렬한다(5칸이면 아래 두 칸이 x=−110/110).
  - 은퇴·전승 패널(`Window/Retirement`)은 홈에서 후보 행을 글로시 파란 버튼(`UI.BLUE_BUTTON_SAFE.SECONDARY`)으로 두고, 고른 후보는 규칙 도감 목록처럼 노란 선택 파츠(`ACCENT`)와 남색 글자로 바꾼다. 전승 불가 후보는 같은 파츠를 0.45 알파로 낮추고, `Confirm`은 `PRIMARY` 파츠를 쓴다. 이전에는 원본 카드 스프라이트에 짙은 청록·남색 `Color`를 곱해 평면적인 어두운 버튼이 됐다(2026-10-03, `RenderRetirementMode`). 던전 문맥에서는 원본 색조를 유지한다. 두 줄 안내는 y=278에 두어 창 헤더에 붙지 않게 하고, 후보 행은 2열×5행을 터치 최소 88 높이·92 간격(행 중심 192/100/8/−84/−176)으로 배치해 선택 스킬 줄 위 3을 남긴다(`patch_retirement_spacing.cjs`, 공용 그룹이라 `complete_non_dungeon_blue_sky.cjs --shared-only`로 테마 카탈로그를 다시 생성).
  - 후보 행은 스킬 아이콘(왼쪽 16 안쪽 64×64 `CandidateN/Icon` 버튼)과 스킬 이름만 표시한다(2026-10-03). 출처(일반/일반 고유)·등급·전승 불가 사유·효과 전문은 아이콘에 마우스를 올리면 `ScreenRoot/SkillTooltip`에 뜬다. 툴팁은 공용 `MonsterInfoTooltipPresenterLogic:ShowSkillEntry`로 실제 스킬 등급·액티브/패시브·전체 효과·쿨타임을 표시하고, 출처·전승 등급·전승 불가 사유는 설명 아래에 덧붙인다. 위치·본문 높이도 공용 `Position`·`Layout`을 사용한다. 아이콘 클릭은 행 클릭과 같은 선택이며, 전승 불가 후보의 아이콘은 0.45 알파로 낮추되 사유를 읽을 수 있도록 마우스 오버는 유지한다. 빌더는 `patch_retirement_skill_icons.cjs`(행 텍스트 왼쪽 여백 96 포함)다.
  - 습득·거절·은퇴 제출 중 후보·슬롯·확정 입력을 잠그고 같은 요청 ID·작업·방문·대원·offer·화면의 응답만 수용한다. 실패는 입력을 복구한다. 레벨업 습득은 `배울까요?`·슬롯 선택(필요하면 교체 확인)에서 이미 결정이 끝나므로, 습득 제출(`ResolveSkillChoice`)을 서버가 확정하는 동안에는 `Window`를 숨기고 `Dim`은 알파만 0으로 내려 입력 차단을 유지한다(2026-10-11, `SkillChoiceUILogic.ApplySubmittingVisibility`). 예전에는 이 동안 `서버에서 스킬 교체를 확정하는 중...` 창이 1초쯤 보였다. 실패·시간 초과 재확인·새 방문은 창과 원래 Dim 알파를 되돌리고, 거절·은퇴 제출은 창을 유지한다. 닫기·새 방문·세션 종료는 대기를 무효화하며 이전 환급 응답은 새 화면을 닫거나 토스트를 표시하지 않는다.
  - 슬롯별 장착 허용 규칙(액티브 겸용·패시브 전용·궁극)은 새 스킬 카드의 `장착 가능 슬롯` 목록과 슬롯 선택 단계의 반투명 표시로 구분한다.
  - 스킬 관리의 5번 슬롯은 보유 고유스킬과 몬스터 스킬석을 함께 제시한다. 고유스킬은 무료, 몬스터 스킬은 스킬석 1개를 사용한다. 확인 문구에서 다른 스킬로 교체 시 기존 숙련도가 소멸하고 숙련도 1·경험치 0부터 시작함을 안내한다. 구형 전승 ID의 재선택은 장착 행의 실제 차수 `entry.level`을 `SameProjectedSkillAtLevels`에 전달하여 같은 차수는 숙련도 유지, 다른 차수는 예상 환급으로 안내한다. 별도 고유 슬롯과 같은 스킬은 장착할 수 없다.
  - 스킬 관리 하단에 **장착·교체하기** 버튼을 표시한다. 슬롯·후보를 선택하면 활성화하고 첫 입력은 변경 내용 확인, 두 번째 입력은 해당 고유스킬 장착 또는 스킬석 사용 확정으로 처리한다.
  - 별도 고유 슬롯의 후보도 5번과 같은 실제 스킬이면 적용 버튼을 비활성화한다. `ValidateDedicatedSelection`은 구형 계통 ID의 전승을 `inheritedLevel`로 해석하여 정확한 차수 ID와 비교하며 서버도 같은 정책을 사용한다. 다른 차수는 별개의 보유 스킬로 선택할 수 있다.
  - 슬롯 선택 단계 가이드 문구에는 선택한 스킬을 넣을 수 있는 슬롯 번호(`장착 가능 슬롯: 1, 3`)를 표시한다. 이 목록은 `snapshot.skillRules.slotUnlocks`의 `activeAllowed` · `topAllowed`에서 계산하며 슬롯 번호를 코드에 상수로 두지 않는다.
  - 이미 스킬이 장착된 슬롯 클릭 시 교체 확인 모달(`"[기존 스킬명]스킬을 [새 스킬명](으)로 교체하시겠습니까?"`)을 띄워 오조작을 방지한다.
  - 패시브 전용 슬롯에 액티브 스킬 장착 시도 시 모달 알림(`"이 슬롯에는 패시브 스킬만 장착할 수 있습니다."`)으로 안내한다(서버 코드 `ACTIVE_SLOT_RESTRICTED`).
  - 고유 전승도 실제 차수의 `activationMode`로 종류를 구분한다. `MIXED`는 액티브로 안내하고 장착 가능 슬롯·액티브 개수에 반영한다. 구형 계통 ID의 후보는 `inheritedSkillLevel`, 장착된 전승은 `skillMastery[slot].inheritedLevel`로 해석하며 서버가 동일 제한을 다시 검사한다.
  - 교체 확인의 동일 스킬 판정은 `SameProjectedSkillAtLevels`로 실제 전수 차수를 비교한다. 같은 구형 ID라도 2차→4차이면 교체 확인·환급 예상량을 표시하고, 구형 ID의 4차와 정확한 4차 ID는 숙련도 유지로 안내한다. 서로 다른 차수를 문자열이 같다는 이유로 합치지 않는다. 기존 슬롯의 액티브 개수도 해당 슬롯의 전수 차수로 집계한다. 같은 ID의 새 혼합 후보가 기존 낮은 차수 패시브를 액티브로 바꾸어 세지 않는다.
  - 전승 후보의 표시 이름은 후보 전수 차수, 슬롯 버튼과 교체 확인의 기존 이름은 각 슬롯의 저장된 전수 차수를 사용한다. 정확한 `stageSkillId`는 그대로 표시하고 구형 계통 ID만 해당 차수로 해석한다. 같은 구형 ID의 서로 다른 차수를 같은 1차 이름으로 표시하지 않는다.
  - 5번 이외 슬롯에 궁극 스킬 장착 시도 시 모달 알림(`"궁극 등급 스킬은 5번 슬롯에만 장착할 수 있습니다."`)으로 안내한다(서버 코드 `TOP_SLOT_RESTRICTED`).
- 성장방침 탭은 공격·생존·탐사·채집·균형 프리셋을 각각 독립 버튼으로 한눈에 보여 주고, 우측에는 주력 1개·보조 2개 커스텀 선택 영역을 함께 표시한다. 여섯 확률 막대는 기존 성장 규칙 계산 결과를 사용한다.
- 커스텀 설정은 별도 주력·보조 버튼에서 `주력 스탯 1개 선택 → 선택한 주력을 제외한 보조 스탯 2개 선택 → 완료`로 진행한다. 편집 중에는 M 탭·이전/다음 대원·닫기·하단 행동을 잠그고 저장/되돌리기로 해제한다. 현재 단계와 `보조 선택 수 0/2~2/2`를 표시하고, 정확한 선택이 끝나기 전에는 완료할 수 없다. 우측 `Surface/Right` 안에 `주력 능력치` 제목(좌측 패널 제목과 같은 y=274)·주력 2열×3행·`보조 능력치` 제목·보조 2열×3행을 84 간격으로 둔다. 선택은 `UI.BLUE_SOFT_STAT.SELECTED`/`UI.BLUE_SOFT_TAB.AVAILABLE` 파츠 교체로 표시하고 `.ui` 버튼 색 전환은 `None`으로 저작하며, 지금 고를 수 없는 버튼은 스프라이트 알파 0.45로 흐리게 한다(`patch_member_detail_stat_grid.cjs`; 이전에는 색 전환 중 굳은 회색 비활성 색 때문에 고를 수 있는 버튼까지 모두 회색이었다, 2026-10-03).
- 커스텀 선택 중에도 두 번째 스탯의 주력 2.0·보조 1.5·기타 1.0 가중 확률표를 즉시 갱신하며, 서버 성공 응답을 받은 뒤에만 현재 성장방침 표시를 바꾼다.
- 미확정 레벨업의 성장 결과 확인은 정산 후 기존 성장 큐가 처리하며 성장방침 변경과 분리한다. 재로그인 최초 HOME에서는 정산 초안 복구를 우선하고, 초안이 없는 미결 성장·스킬 선택은 같은 큐로 재개한다.
- 정산 후 대원 레벨업은 기존 SkillChoiceUI에서 좌측 아바타·상단 레벨·우측 6능력치 육각 그래프를 표시한다. 레벨 숫자를 먼저 올리고, 서버 성장 처리 전후 기본 스탯 차이로 수치와 그래프를 약 1.2초 동안 확장한다. 전후 눈금은 고정하여 장비·버프 증가처럼 오해하지 않게 한다. 첫 빠른 확인은 최종 수치에 정착하고 다음 확인이 진행한다. 이 레이더(`GrowthStats/Radar`)는 3단계 격자 `Grid*`를 직접 저작하고 `Ring4`가 없으므로, 공용 `RenderRadarStrips`는 `Ring4`가 없으면 격자·축선 없이 값 윤곽선 6개만 만든다. 이전에는 `Ring4`를 찾다 nil 오류가 나 `OPEN_LEVEL_UP_SUMMARY` 전환이 `TRANSITION_ROUTE_FAILED`로 복구됐다(2026-10-03). 요약 모드의 단독 `계속` 버튼은 `RenderLevelUpSummaryMode`가 Body 기준 (0,−250)에 두어 `GrowthStats/Gains` 줄 아래 가운데에 온다(두 버튼 배치의 왼쪽 자리는 Gains 줄과 겹쳤다). 굴러가는 `Lv.N` 표시(`GrowthLevel`)는 홈 스타일에서 파란 창 헤더 띠 왼쪽(−440,345)에 놓이므로 흰 글자를 쓴다(`blue_sky_polish.cjs`, 이전 남색 본문 글자는 헤더 위에서 거의 보이지 않았다).
- 성장 그래프의 네이티브 채움·윤곽 엔티티는 활성 상태로 두고 실제 Draw가 렌더러를 표시한다. 전부0인 퇴화 도형은 표시하지 않는다. 성장 처리·보상과 분리된 표시 계약이다.
- 연속 성장 요약은 같은 팝업을 재사용한다. 스킬 선택이 필요하면 아바타·레벨을 유지하고 오른쪽을 기존 습득 여부 → 슬롯 선택 → 교체 확인 패널로 전환한다. 화면 종료는 비동기 외형 콜백과 진행 중 표현을 무효화한다.
- 방출 확인 팝업(`ReleaseConfirm`, 640×540)은 질문 문구, `PayoutRow`(이적 보상금)·`SaleRow`(장비 판매 대금, 귀속 장비가 있을 때만) 각 행의 메소 아이콘+금액, 두 줄 안내(`release_note_items`·`release_note_market`), 하단 가운데 빨간 `방출하기` 버튼, 우측 상단 X(`ReleaseCancelButton`)로 구성한다. 이 X와 최종 확인 창·장비 판매 창의 56×56 X는 보이는 크기를 유지하고 88×88 투명 `TouchArea` 자식(창 위쪽 끝까지, 2px 아래로 이동)으로 터치 범위만 넓힌다(`patch_touch_hit_area.cjs`, 2026-10-10). 경매 시작가는 보이지 않는다. 견적의 빨간 `방출하기`는 바로 요청하지 않고 작은 최종 확인 창(`ReleaseConfirm/FinalConfirm`, 520×300: "정말 대원을 방출하시겠습니까?", 하단 빨간 `방출하기`, 우측 상단 X)으로 견적을 교체한다. `ExpeditionMaintenanceInteractionSupportLogic.SupportSwapToFinal`이 견적의 내용(제목·행·안내·버튼)만 숨기고 막(`Backdrop`/`Shade`)과 바깥 탭 띠(`DismissOutside*`)는 남기며, 닫을 때 `SupportRestoreFromFinal`이 숨긴 것만 되살린다. 최종 창의 `Frame`은 고정 520×300(늘이기 0 크기는 Maker에서 그려지지 않음), 최종 창 `Backdrop`은 투명(알파 0)으로 두고 견적의 막 하나만 화면을 어둡게 한다. 1차·2차 확인의 어둡기가 같아야 하며(장비 판매와 동일), 런타임 0.65 칠은 막을 두 겹으로 만들어 2차가 더 어두워졌으므로 2026-10-10에 제거했다. 최종 창의 `방출하기`만 `ReleaseCharacter`를 보내고 응답까지 버튼을 잠근다. X·바깥 탭·ESC는 방출 흐름 전체를 닫고 캐릭터 상세로 돌아간다(`SupportCancelRelease`). 방출 성공 시 팝업을 바로 닫고 먼저 현재 화면 위에 보상 연출을 띄운다. 갤러리 복귀와 명단 재조회(큰 디코드와 카드·아바타 채우기)는 연출이 닫힌 뒤 `SupportAdvanceReleaseReturn`이 실행한다(2026-10-10: 함께 시작하면 재조회 응답이 연출 도중 도착해 카드가 끊겼다). 방출한 대원은 더 이상 없으므로 캐릭터 상세에서 정비하기 갤러리로 돌아간다(`ReturnToGalleryAfterRelease`, 2026-10-10: 먼저 `UIScreenHistoryLogic.ForgetCurrent`로 방출한 대원의 상세 방문을 기록에서 지우고 화면에 남아 있는 동안 다시 기록하지 않는다. 그다음 직전 방문이 정비 갤러리면 기록 되돌아가기로 쪽·필터를 복원하고, 아니면 `OPEN_MANAGEMENT`로 연다. 어느 쪽이든 정비하기에서 뒤로가기는 상세가 아니라 정비하기 이전 화면(보통 메인)으로 간다. 어느 쪽이든 스냅샷 캐시를 무효화해 새 명단을 읽는다). 보상 연출은 공용 `RewardAcquireOverlayLogic`(`MARKET_RELEASE`)의 이적 보상금 메소 카드다. 귀속 장비 판매 대금은 우편으로 가므로 카드를 만들지 않고, 견적의 `SaleRow` 이름은 `장비 판매 대금 (우편)`이다. 우편을 남기지 못해 즉시 지급된 경우(`saleMailed=false`)만 두 번째 메소 카드를 보여 준다. 이전의 작별·이적자금 2단계 안내(`RELEASE_FAREWELL`/`RELEASE_PAYOUT`)는 2026-10-09에 제거했으며 지급 요청은 재실행하지 않는다(`patch_maintenance_confirm_layouts.cjs`, `ExpeditionMaintenanceLifecycleSupportLogic.RenderReleaseQuote`/`ReleaseRewardEntries`).

- 탐험용 3인 프리셋 1·2·3은 탐험 대원 선택 화면에서 직접 저장·불러온다. 기존 정규 소대 편성 데이터와 별도로 보관하며 레이드와 챔피언십 사전 편성은 두지 않는다.
- 스카우트는 영입·성장 선호·잠재력 확률을, 치료소는 대원 선택·무료 등록과 시간·메소 즉시완료·완료 수령·취소를 다룬다. 승급·은퇴·방출은 정비하기의 각 확인 단계에서 설명한다.
- 스카우트는 치료소와 같은 1480×660 본문 카드에 제목·`Lv.N` 배지·스카우트 시간 칩, `잠재력 확률` 머리말(`ui.facility.scout.rate_caption`)과 잠재력 구간별 확률 비율 막대·최대 5칸 범례(색 점·구간·확률. 2026-10-04부터 구간이 4개라 회색·초록·파랑·보라 막대와 범례 4칸만 보이고 5번째 칸은 숨는다), 440×300 슬롯 3개, 하단 성장 선호·상태 문구·업그레이드를 둔다. 스카우트권·즉시완료권 보유량은 상단 바의 시설 포인트 칩 왼쪽에 아이콘+숫자 칩으로 표시한다. 세 칩은 상점·홈 재화와 같은 남색 캡슐(`chip-navy`, 투명 여백이 있는 아이템 아이콘이라 52 아이콘, 흰색 굵은 숫자)이며, 실행 중 `UILargeScreenLayoutLogic.PlaceFacilityHeaderChips`가 시스템 버튼 예약 폭 왼쪽에서 오른쪽→왼쪽으로 12 간격, 168×72로 배치한다. L 창의 비균일 배율은 `PlaceChrome`이 상쇄한다. 치료소에서는 시설 포인트 칩만 288 폭으로 넓혀 "시설 포인트" 라벨을 함께 보이고, 스카우트에서는 세 칩 모두 아이콘+숫자만 보인다(`patch_facility_header_chips.cjs`, 2026-10-05). 각 슬롯의 일반 동작은 단독일 때 300×68, 진행 중 즉시완료와 함께일 때 190×68 두 버튼을 나란히 둔다(`patch_scout_fullscreen_blue_soft.cjs`, `FacilityManagementLifecycleSupportLogic.SupportRenderScoutOverview`). 공용 FacilityDialog는1100×820 표면에 기존984×482 가상 목록을 보존하고,88높이 확인·취소/88×88 닫기와 제목·요약 간격을 분리한다. `patch_facility_action_touch.cjs`가 기존 생성·테마 보수 후 동일 UUID에 적용된다.
- 이적시장은 912×688 명단과 480×688 상세를 같은 표면에 둔다. 명단은 페이지당 6행(행 높이 88px, 간격 12px)이며 구분·이름·레벨·6스탯·전투력·현재가·남은 시간을 독립 텍스트 열로 표시한다. 6스탯은 힘/민/지와 체/감/운 두 줄이며 이름을 UTF-8 바이트로 자르지 않는다. 선택 행은 골드색으로 강조하고 오른쪽에 외형 아바타·이름·전투력·현재가·남은 시간을 표시한다. 긴 프로필·스킬·장비 안내는 432×224 스크롤 영역에 두고 최소 입찰가·금액 입력·입찰 버튼·정책 안내는 고정한다. 입찰이 없으면 현재가는 시작가다. 열 제목·짧은 출처·최소 입찰가·정책 문구는 `LocaleEconomyData.csv`의 `ui.market.column_*`, `ui.market.source_*_short`, `ui.market.minimum_bid`, `ui.market.policy_compact` 키를 사용한다. 기존 통합 명단 조회·갱신·입찰 경로를 유지한다.
- 이적시장 명단 위 막대에는 `시장 목록`·`내 입찰 목록` 두 탭(각 240×88, 첫 탭은 막대 `Window/RosterBar` 왼쪽 끝에 맞추고 8 간격으로 이어 붙인다, 선택 탭은 노란 `UI.BLUE_BUTTON_SAFE.ACCENT`, 나머지는 파란 `SECONDARY`)을 둔다. `시장 목록`은 옛 머리글 `ListPanel/Header`(문구 키 `ui.asset.358`, 옛 문구 `유저 방출 · 일일 생성 명단`)를 탭 버튼으로 바꾼 것이고 `내 입찰 목록`(`ListPanel/MyBidsTab`, `ui.market.tab_my_bids`)은 내가 현재 최고 입찰자인 매물(`myHighestBid`)만 거른다. 입찰한 매물이 없으면 상태줄에 `ui.market.my_bids_empty`를 보인다. 현행 클라이언트는 `RequestQueryTransferMarketPage`로 페이지당 6행과 전체 페이지 수를 받는다. 이전/다음은 서버 페이지를 조회하고 탭 전환은 해당 필터의 1페이지를 새 요청 ID로 조회한다. 이전 탭 응답은 버리며, 같은 페이지 갱신에는 남아 있는 선택을 유지한다. 입찰 성공 뒤에도 현재 페이지를 다시 조회한다. 구형 단일 응답은 호환용으로 읽는다(2026-10-13). 새 방문은 `시장 목록`에서 시작한다. 각 행의 출신(`일일`/`유저`) 오른쪽·이름 왼쪽에 노란 `입찰` 표시(`ListingRow*/BidBadge`, 60×40, `ui.market.bid_badge`)를 두어 상세를 열지 않아도 최고 입찰 중인 매물을 알 수 있다. 출신 열은 56, 이름 열은 106 폭으로 줄였다(`tools/msw/builders/patch_market_bid_tabs.cjs`, `TransferMarketUILogic.SelectListFilter`/`RebuildVisibleListings`, 2026-10-10).
- 이적시장 조회·입찰 중에는 입찰과 중복 새로고침을 막고, 응답 유실은 최대 두 번의 상태 재조회로 복구한다. 실패가 이어져도 기존 목록·잔액을 유지하고 새로고침을 제공한다. 새 응답은 매물 ID로 선택과 입력 금액을 이어가며, 성공한 입찰의 응답에 포함된 시장 상태를 즉시 사용한다. 남은 시간은 수신한 서버 기준 잔여 시간에서 클라이언트 경과분만 차감해 갱신하고 마감 때 한 번 조회한다. 매초 갱신은 입력값·아바타·상세 스크롤을 다시 설정하지 않는다. 최대 입찰가에 도달한 매물은 입찰 불가 사유를 표시한다. 자기 방출 매물은 다른 매물과 똑같이 입찰할 수 있고 상세 끝에 `ui.market.own_listing`("내가 방출한 대원 · 다시 입찰해 데려올 수 있습니다")을 덧붙인다(2026-10-10). 그리고 비정상 숫자·상한 초과 입력은 서버 전송 전에 안내한다.
- 이적시장 낙찰 대원은 대원 목록에 바로 들어오지 않고 MARKET 탭에 `낙찰 대원 도착` 우편(`market.mail.acquire_title`/`acquire_message`, 안 읽음)으로 온다. 첨부 칸은 대원 1명이며 정비하기·스카우트와 같은 투구 아이콘(`UI.FACILITY_SLOT.UNLOCKED`)과 대원 이름을 보여 준다. 이 우편은 읽음 처리 버튼 없이 [받기]·[모두 받기]만 쓰고(`MailboxUILogic.IsClaimable`), 받으면 대원이 합류하며 새 대원 계약 연출이 차례로 뜨고 우편은 목록에서 사라진다. 정원이 차 있으면 `ui.market.pending_capacity_hint`를 보여 주고 우편을 남긴다. [모두 받기]가 일부만 들여오고 나머지가 보류되면 서버는 성공(ok)과 보류 코드를 함께 돌려주고, 클라이언트는 개수 대신 그 안내 문구를 띄운다. 가져오기 저장 뒤 마지막 목록 갱신이 실패해도 수령 전 목록에서 방금 들어온 대원을 빼고 성공으로 답한다. 아직 받지 않은 낙찰 대원 우편은 우편함 알림 점(`MARKET_ACTIVITY`)에 포함된다(2026-10-10).
- 우편함은 GENERAL/MARKET 탭, 제목·발신자·본문·읽음 상태를 제공하고 목록은 `RecycleScrollView`로 재사용한다. 화면은 Blue Soft Volume 둥근 스타일이다(`patch_mailbox_blue_soft_volume.cjs`, 2026-10-02). 선택 탭과 선택 우편 카드는 노란 accent 버튼에 남색 글자, 나머지는 남색 secondary 버튼을 쓴다. 목록 카드(556×112, 간격 12)는 우편 아이콘, 제목, `보낸이 · N일/N시간 남음`, 안 읽은 우편의 빨간 점, 받지 않은 첨부 최대 3칸 미리보기(아이콘·수량, 4개 이상이면 셋째 칸 `+N`)를 보여 준다. 수령·만료·회수된 우편은 미리보기 대신 상태 칩을 표시한다. 상세 영역은 제목(굵게 30), 발신자·상태·남은 기간 바, 본문, `첨부 아이템` 칸(104×104 슬롯 최대 6개, 아이콘·수량·등급 띠, 아이콘이 없는 첨부는 밝은 슬롯 위 남색 이름), `이름 수량` 요약 문구, 읽음 처리/첨부 받기 버튼 순서다. 선택 전에는 우편 아이콘과 `우편을 선택하세요` 안내만 표시한다. 목록이 비면 목록 자리에 빈 상태 안내를, 상세 자리에는 새 우편이 오면 여기서 확인한다는 안내를 표시하고 하단 상태 줄은 비운다. 목록 미리보기 칸은 카드 오른쪽 끝에 맞춰 정렬한다. 목록 미리보기와 상세 첨부 아이콘은 MailboxUILogic.ApplyAttachmentIcon에서 PreserveSprite=None, 렌더러 위치 0·배율 1을 사용해 슬롯 내부 영역에 맞춘다. 원본 스프라이트 피벗을 보존해 광석이 슬롯 밖으로 밀리는 것을 방지하고, 셀 재사용 시 이전 스킬석 삽입 아이콘을 먼저 해제한다(2026-10-08). 모두 받기 버튼은 받을 수 있는 우편 수를 함께 보여 준다. 목록 패널(590×490)과 상세 패널(780×574)은 아래 끝을 맞추고, 그 아래 하단 줄 왼쪽에 모두 받기, 오른쪽에 우측 정렬 상태 문구를 둔다(`patch_mailbox_layout_blue_soft.cjs`). 모두 받기가 숨겨져도 목록 옆에 빈 칸이 생기지 않는다. 아이콘·이름은 장비 표시 카탈로그·`GrowthItemCatalogLogic`·스킬석 아이콘 조합을 사용하며 지급·요청 계약은 바꾸지 않는다. 일반 우편 운영 플래그의 CSV 기본값은 활성이다(2026-10-01). 저장된 운영 override는 우선하며 실제 비활성·조회 실패는 기존 오류 안내를 표시한다. 탭·모두 받기·상세 받기/읽음 버튼은 보이는 크기를 유지한 채 투명 `TouchArea` 자식으로 실효 터치 높이 88을 확보하고, 상세 본문의 자동 맞춤 최소 크기는 18이다(`patch_mailbox_qa.cjs`, 2026-10-03).
- 재진입·탭 전환은 이전 목록·선택·첨부를 비우고 새 조회 성공 전에는 읽음·수령을 비활성화한다. 현재 방문의 조회·읽음·단건/일괄 수령 요청이 미완료이면 추가 읽음·수령을 보내지 않으며 선택·언어 변경도 버튼을 다시 활성화하지 않는다. 현재 요청의 실패 응답은 오류를 표시하고 기존 목록의 재시도 버튼을 복구한다. 닫기·탭 전환은 서버로 전달된 지급을 취소하지 않으며 이전 방문·중복 응답은 반영하지 않는다.
- 우편 조회·읽기·단건/일괄 수령 응답은 방문의 `requestId`·탭 source를 유지한다. 서버는 이미 생성된 JSON 본문을 다시 인코딩하지 않고 없는 최상위 식별자만 추가하여 빈 일반/거래 우편 배열 `[]`도 정상 전달한다. 기능 비활성·조회 실패는 기존 오류를 표시하며 JSON 변환 예외로 계정 저장을 차단하지 않는다. 본문 형식·응답 식별자 오류는 상관 ID가 있는 실패 응답으로 처리한다. 우편 저장·보상 지급·배송 ACK의 원자성과 중복 방지는 기존 계약을 따른다.
- 상점은 차원 결정 상점·원정대 보급·차원 결정 충전 탭을 남색/선택 골드색으로 표시하고, 상품 6개를 2열×3행의 680×200 카드로 배치한다. `grantItemId`가 있는 아이템 상품과 차원 결정 충전 상품의 카드 아이콘은 구매 확인창과 같은 성장 아이템 카탈로그를 참조하며, 아이콘 RUID가 없는 권리 상품은 카드 아이콘을 숨긴다. 카드에는 이름·설명·가격과 충전 첫 구매 보너스를 표시한다. `PaginationEntity`의 `UICenteredPagination`은 하단 우측에서 현재 페이지 숫자 한 칸과 양옆 `‹`/`›`를 표시한다. 페이지 수만큼 번호 칸이 늘어나는 스트립은 쓰지 않는다. 카드 선택 시 중앙 936×600 블루스카이 확인창(§에너지 구매 팝업과 같은 파츠)에서 상품 설명·보유량·수량·결제 금액·결제 전후 잔액을 표시한다. 월드코인 상품은 기존대로 수량 조절·로컬 잔액을 숨기고 WorldShop 결제를 따른다. 상품 단가와 구매 한도는 서버 응답을 사용하고 클라이언트는 선택 수량만 요청한다.
- 확률형 아이템 확률 공개(2026-10-07): 혼돈 마법각인 주문서·마법각인 정제석(무료 `_free` 쌍 포함) 상품의 구매 확인창 보유량 아래에 파란 `확률표` 링크(정보 아이콘·밑줄)를 표시한다. 서버 `CommerceShopPresentationLogic`이 각 상품에 `oddsKind`(`ENGRAVING_CHAOS`/`ENGRAVING_REFINE`)를, 해당 상품이 있을 때 스냅샷에 `engravingOdds`(EngravingRuleData 등급별 `probabilityBp`, EngravingOptionPoolData 부위별 `chaosWeight`)를 실어 보낸다. 즉 실제 추첨이 읽는 서버 카탈로그 값을 그대로 투영하며 저장 스키마는 바꾸지 않는다. 링크에 마우스를 올리면(터치는 탭, 카드 탭으로 닫기) `ShopProbabilityDisclosurePresenterLogic`이 확인창 오른쪽에 880폭 카드(`ConfirmPopup/OddsTooltip`)를 연다. 혼돈 주문서는 등급 확률표와 무기·방어구·장신구별 옵션 목록(가중치가 같으면 머리글에 `각 N%`)을, 정제석은 등급 확률표와 보호 재설정의 현재 등급별 유지(현재 이하 누적)·상승 확률을 표시한다. 확률은 소수 둘째 자리까지 표시하고, 카드 높이는 행 수에 맞춘다. 링크 클릭 영역은 글자 폭까지로 줄여 카드와 겹치지 않게 한다. 배치는 `tools/msw/builders/patch_shop_probability_disclosure.cjs`가 소유하며 문구는 `ui.shop.odds.*`다. 스카우트권은 사용 화면의 기존 확률 표시를 유지한다.
- 스카우트 고유 스킬 확률 공개(2026-10-07): 스카우트 본문 카드의 `잠재력 확률` 머리말 아래(범례 첫 칸 왼쪽)에 파란 `스킬 확률표` 링크(정보 아이콘·글자 폭 밑줄, `Rates/SkillOddsLink`)를 둔다. 서버 `FacilityScoutPolicyLogic.BuildUniqueSkillOdds`가 스카우트 규칙 스냅샷(`facilityRules.uniqueSkillOdds.stages`)에 단계별 승급 차수·레벨 구간(`PromotionProgressionData.levelCap`)과 실제 추첨 풀(`UniqueSkillEvolutionCatalogLogic.GetGenerationIdsForStage`, `generationEnabled` 반영)을 실어 보낸다. 영입 시 1단계, N차 승급 시 N+1단계 고유 스킬을 각 풀에서 균등 확률로 1개 얻으므로 카드는 단계마다 `N단계 · 등급 고유 스킬`, `영입 시 획득 · Lv.1~10`/`N차 승급 시 획득 · Lv.a~b`, `각 10%`(1/풀 크기, 소수 둘째 자리)와 후보 아이콘(줄당 최대 10칸, 5줄 50칸)을 보인다. 단계 등급 색과 이름은 공용 스킬 카드와 같은 `MonsterInfoTooltipPresenterLogic.UniqueStageGrade`(1~5단계=일반·희귀·영웅·전설·궁극)를 쓴다. 아이콘에 마우스를 올리거나 탭하면 카드 안의 공용 스킬 카드(`SkillOddsCard/SkillTooltip`)가 그 단계 레벨의 설명을 연다. 링크 hover·탭으로 열고, 링크·카드 밖으로 0.25초 벗어나거나 헤더 X·스카우트 이탈(`OpenAllFacilities`/`ResetSession`) 시 닫는다. 카드(1200×480, 하단 반올림·무료권 안내 문구 없음)는 링크 바로 아래(패널 y 140)에서 열리며, L 창의 비균일 배율(예: 1.2×1.286)을 보정한 화면 하단 안쪽으로만 올린다. 스카우트 등급(COMMON/RARE `uniqueSkillGrade`) 추첨은 표시용이며 획득 스킬에 영향이 없어 표에 넣지 않는다. 배치는 `tools/msw/builders/patch_scout_skill_odds.cjs`(공용 `lib/scout_skill_odds_ui.cjs`, 프로젝트 UIBuilder 저장 정책이 재생성 시 복원)가, 표시는 `ScoutSkillOddsPresenterLogic`이 소유하며 문구는 `ui.facility.scout.skill_odds.*`다. 저장 스키마는 바꾸지 않는다.
- 상점 조회·일반 구매 응답은 현재 방문에서 발급한 `clientActionId`와 일치할 때만 반영하고 한 번 소비한다. 닫기·재진입·라우트 초기화는 화면의 요청 소유권만 폐기하며 이미 서버로 전달된 구매를 취소하지 않는다. 늦은 이전 방문의 응답은 현재 구매 대기·선택을 해제하지 않는다. WorldShop 결제·개척 패키지 무기 수령 알림은 이 일반 요청 ID 검사와 분리해 유지하며, WorldShop 결제 알림이 별도로 진행 중인 일반 구매를 완료 처리하지 않는다.
- 새 일반 구매를 전송하거나 구매·WorldShop 결제·무기 수령 결과의 스냅샷을 반영하면 이전 상점 조회의 소유권도 폐기한다. 같은 방문에서 늦게 도착한 구매 전 조회가 새 잔액·상품 상태를 덮어쓰지 않는다.
- `서버 권위 입찰`, `시스템 에스크로` 같은 개발 용어 대신 사용자가 이해할 수 있는 문장을 쓴다.

## 10. 공용 알림 팝업 큐 (Notice Popup Queue)

공통 `PopupGroup`은 단일 활성 슬롯 덮어쓰기가 아닌 **FIFO 큐(Queue)** 방식으로 런타임 제어된다.

- **대기 큐 상한**: 최대 10개(Cap) 대기열을 유지하며, 팝업이 표시 중일 때 수신된 알림은 큐 뒤에 순차 적재된다.
- **중복 억제 (Dedup)**: `dedupKey`가 지정된 semantic 알림(폐쇄, 차원 침략, 지진 등)은 동일 인스턴스 중복을 방지하며, 일반 알림은 0.25초 윈도우 내 버스트 중복을 억제한다.
- **전환 연출 (UX Polish)**: [확인] 또는 [취소] 클릭 시 입력을 잠그고 0.08초 알파 페이드 갭을 거쳐 다음 팝업으로 부드럽게 전환된다.
- **세션 리셋 정책**: 화면 이탈 시 일반 알림은 `DROP` 처리되나, 타임아웃 강제 퇴각(`MANUAL_DUNGEON_TIMEOUT`)처럼 직전 발생한 원인 알림은 `KEEP_ONCE`로 정산 화면 전환 1회를 통과해 정상 노출된다.
- **문구 맞춤 크기**: `NoticePopupLogic`은 고정 카드 대신 폭 760 패널에 680폭 메시지 상자(글자 여백 44/32)를 두고, 측정한 글 높이 + 여백을 150~540으로 제한한다. 버튼은 300×100(두 버튼은 24 간격으로 나란히)이며 패널 높이는 44 + 상자 + 32 + 100 + 40이다. 장식 `deco_line`은 숨기고, `HubThemeLogic`은 테마 적용 뒤 열린 알림을 다시 맞춘다.

## 11. 시각·입력 검증

### 11.1 전투 리포트와 규칙 도감

- `CombatReportUI.ui`는 독립 모달 파일이며 해당 파일 canvas `GroupOrder`는 28이다. 보스 전투 직후 `RewardSummaryUI.ui` 하단에 [전투 분석]과 [확인]을 나란히 배치하고, 전투 report가 없는 비전투 보상에서는 분석 버튼을 숨긴 채 [확인]을 중앙 정렬한다. 분석 버튼은 검증된 결산 payload를 return payload로 싣고 `_UIScreenStateLogic:Navigate("OPEN_COMBAT_REPORT", payload)`만 호출한다.
- 대원 행은 `RecycleScrollView`로 재사용하며 가한 피해·받은 피해·지원량 3개 통계를 실제 수치와 파티 내 점유율로 표시한다. 행 왼쪽은 맵 노드 파티 HUD와 같은 얼굴 크롭이다. `ItemTemplate/PortraitMask`(Mask) 안에 더 큰 `Avatar`를 두고 `PreserveAvatar=None`으로 얼굴을 자르며, 크롭 치수는 `PartyStatusHudPresentationRuleData.csv`의 마스크·아바타 값을 행 폭(88px)에 맞춰 축소해 `tools/msw/builders/build_combat_report_member_row.cjs`가 저작한다. 런타임은 `CombatReportUILogic:ApplyMemberPortrait()`가 전투 결과 `appearance`를 입히고 `PlayRate=0`을 유지한다. 초상화 아래 작은 `displayName`만 두고 대원 현재 체력 노드는 두지 않는다. 지원량은 유효 회복과 실제 흡수된 제공 보호막의 합이며, 520px 누적 막대에서 회복은 초록·보호막은 파랑 구간으로 분리한다. 두 구간의 비율은 파티 전체 지원량을 같은 분모로 사용하므로 합이 해당 대원의 지원 점유율이 된다. 행 텍스트에는 지원 총량·총점유율과 회복·보호막 각각의 수치만 표시하고 하위 점유율은 숨긴다. 보스 기여도는 서버 결과의 공개 필드가 있을 때만 표시한다.
- 실시간 전투 분석(2026-10-13): 전투 도중 `PartyStatusHudUI.ui`의 `ScreenRoot/LiveAnalysis`(초상화 띠 아래, 좌측 끝)에 [전투 분석] 토글(220×88, 전투 시작과 같은 파란 `button-primary-safe` 스킨, 흰 글자, 오른쪽 끝에 접힘 `>`/펼침 `▼` 화살표)을 두고, 누르면 `LiveAnalysis/Panel`이 화면 왼쪽 밖에서 저작 위치까지 ease-out으로 밀려 나온다(`LIVE_ANALYSIS_SLIDE_SECONDS`). 패널은 대원 3행이며 각 행 왼쪽에 그 대원의 얼굴 크롭 초상화(Mask 96 + `PreserveAvatar=None`), 오른쪽에 이름과 지표 3줄을 둔다. 각 줄은 26px 아이콘(가한 피해=파란 칼, 받은 피해=파란 방패, 지원량=두꺼운 연두 +, `Assets/UI/LiveAnalysis`, D3vBO) 바로 오른쪽에 직각 막대(170×16, 빈 트랙도 직각 남색), 막대 바로 오른쪽에 수치(왼쪽 정렬)를 붙여 패널 폭을 줄였다(지원량은 회복 초록 + 보호막 파랑 구간). 아이콘에 마우스를 올리면(`UITouchEnterEvent`) 아이콘 위에 `panel-dark` 한 줄 툴팁(`ui.autobattler.report.tip_damage`/`tip_taken`/`tip_support`: 가한 피해량/받은 피해량/지원량)이 뜨고 벗어나면 숨긴다. 막대는 위 리포트와 같은 파티 내 점유율 정의를 쓰며 목표 점유율로 `LIVE_ANALYSIS_BAR_EASE_SECONDS` 시간 상수로 따라가 늘고 준다. `CombatLiveAnalysisUILogic`이 `_PartyStatusHudSinkLogic`에 등록한 핸들러로 `PlacementCombatPresenterLogic`의 `BeginWithCompletion`(준비 보드 제외)·지역 파티 3슬롯 `Spawn`·화면에 적용되는 cue(DAMAGE/HEAL/SHIELD_ADD/SHIELD_EXPIRE, 보호막 흡수는 스택 순서대로 제공자, 남은 흡수는 대상의 마나 가드)를 받아 서버 집계 규칙대로 누적하고, END에서 `replay.partyStates`의 확정 수치로 맞춘다. 보드 리셋 시 숨기며 열림/닫힘 선택만 세션 동안 유지한다. 표시 전용이라 저장·서버 요청이 없다. 레이아웃은 `tools/msw/builders/patch_party_status_live_analysis.cjs`가 저작하고 속성을 바인딩한다.
- `RuleCodexUI.ui`는 해당 파일 canvas `GroupOrder` 29의 독립 모달이며 `RuleCodexCatalogLogic.GetSections()`가 만든 9개 분류(규칙=`HelpTopicData` 5개 주제, 테마·던전·몬스터·장비·스킬·아이템·상태 효과·사건=`RuleCodexEntryData`)를 `RecycleScrollView` 목록과 상세 패널로 표시한다. 목록은 분류 머리줄(`분류명  (개수)`, 던전 밖 `UI.BLUE_BUTTON_SAFE.PRIMARY`)과 펼친 분류 하나의 항목 행으로 이루어지며, 머리줄을 누르면 그 분류를 펴거나 접는다. 열 때는 규칙 분류가 펼쳐진다. 게임 데이터 항목의 상세 본문은 `RuleCodexUILogic.ComposeDataBody`가 설명 → `라벨 : 값` 줄(`factsJson`) → 스킬 설명(`SkillDescriptionPresenterLogic:BuildDescription`)·장비 추가 효과(`DescribeEffect`) 순으로 빈 줄을 사이에 두고 조합하며, 본문은 BestFit으로 줄인다. 던전 밖 홈 스타일은 112 제목 띠 아래를 좌우 여백 60으로 채워 목록 480·상세 1090(높이 700)으로 배치하고(`blue_sky_polish.cjs` → `complete_non_dungeon_blue_sky.cjs --shared-only`), 선택한 주제는 노란 선택 버튼(`UI.BLUE_BUTTON_SAFE.ACCENT`)과 남색 글자로 표시한다. 던전 안에서는 기존 배치와 주황 틴트를 유지한다. 탐험에서 열면 1720×900의 M 크기 중앙 창 뒤에 탐험 화면을 유지하고 탐험 입력만 잠근다. 탐험 포기와 [?] 버튼 높이는 모두 88px이다. 진입점은 설정 창 `Content/ThemeCodexRow`의 [도감 열기](`RuleCodexButton`, `RuleCodexUILogic.OpenFromSettings` → `returnAction=OPEN_SETTINGS`, 닫으면 설정 창 복귀)와 전투 리포트의 상황 조언 [자세히](닫으면 `OPEN_COMBAT_REPORT` 복귀)다. 설정 창 행은 `node tools/msw/builders/patch_settings_codex_row.cjs`가 저작한다(언어 행을 아래로 내리고 모션 행 사이에 1250×76 행 추가). `ManualExplorationUI` 원정 포기 버튼 오른쪽 [도움말](`RuleCodexButton`)은 2026-10-02부터 도감 대신 §11.1.1 도움말 오버레이를 토글한다(`ManualExplorationUILogic.OpenRuleCodex` → `_HelpOverlayLogic:Toggle()`). `RESUME_MANUAL` 복귀 경로는 호환용으로 남긴다. 던전 노드 그래프는 authored `nodeLayout` 좌표를 별도 축소하지 않는다. `MapPanel/GraphClip`의 사각 마스크가 그래프 자식을 패널 경계에서 잘라 내고, `ApplyMapCamera()`가 현재 소대를 프레임 중앙에 둔 채 그래프 레이어를 반대 방향으로 이동한다.
- 리포트·도감의 외부 진입은 뷰 `Open()`을 직접 호출하지 않는다. 리포트 닫기는 `OPEN_REWARD_SUMMARY` Navigate로 같은 결산창을 복원하며, 둘 다 SafeArea와 88px 이상 주요 터치 대상을 유지한다.
- `COMBAT_REPORT`·`RULE_CODEX`·`DIALOG`·`REWARD_SUMMARY`는 `UIScreenFocusPolicyData`의 `OWNER_DIM`만 적용한다. 미등록 화면은 `OpenExclusive()` 기본값이며 숨긴 이전 owner를 다시 켜지 않는다. 네 화면의 `ScreenRoot/Dim`은 authored `.ui`에 `CanvasGroupComponent`(`GroupAlpha=1`)를 갖고, dim은 `UIMotionLogic:Spotlight()`이 `SPOTLIGHT_DIM_IN`으로 정책 alpha까지 페이드해 스냅으로 켜지지 않는다.
- 규칙 분류는 5개 주제를 표시하며 선택한 항목만 강조한다. 화면만으로 알 수 있는 조작 설명은 주제로 만들지 않는다. 화면에 드러나지 않는 계산·손실·선택 규칙만 남기며 같은 사실을 여러 주제로 반복하지 않는다.

자동 탐험 화면의 창 좌측 상단 [?]는 2026-10-03부터 인라인 카드 대신 §11.1.1 도움말 필름을 연다. 스카우트의 인라인 [?]는 `HelpOverlayLogic:HasScreen("SCOUT")`가 참이면 숨기고 §11.1.1 공용 ? 버튼이 대신한다. 상점·우편함·캐릭터 상세에는 도움말 버튼을 두지 않는다. `ContextHelpPanel`은 소유 창의 자식이며 `Navigate`로 화면을 교체하지 않는다. 닫기 버튼 또는 카드 바깥을 누르면 안내만 닫혀 던전·대원·탭 선택이 유지된다. 화면 전환 시작 시 안내를 닫고 공유 루트의 도움말 버튼은 현재 화면에만 활성화한다. 제목과 본문은 밝은 카드 위의 짙은 글씨이며 한·영 locale을 사용한다. `node tools/msw/builders/patch_context_help_ui.cjs`로 도움말 카드를 재생성한 후 `patch_ui_dismiss_policy.cjs`와 `patch_help_button_positions.cjs`를 순서대로 적용한다. 도움말 버튼은 88px 클릭 영역의 `?` 아이콘이며 창 배율을 보정한다. 뒤로가기·홈 버튼이 있는 창에서는 홈 버튼 오른쪽에 배치하고, 홈이 숨겨진 첫 단계에서도 홈 자리를 보존한다. `RuleCodexUILogic.PositionHelpButton`이 현재 화면의 이동 버튼 구성에 맞춰 위치를 맞춘다.

### 11.1.1 도움말 필름과 첫 진입 안내 (2026-10-02, 필름 개편 2026-10-06)

- `ui/HelpOverlayUI.ui`(GroupOrder 44, `HelpOverlayLogic`): `ButtonLayer/HelpButton`은 기존 블루스카이 `ContextHelpButton`과 같은 88×88 버튼(`button-square` 면 + 52×52 `icon-help` 아이콘, 글자 없음)이다. `HelpOverlayData`의 ANCHOR 행 중 보이는 것(뒤로가기·홈 버튼, 임무 창은 제목)의 오른쪽 끝 + 16px에 놓아 `RuleCodexUILogic.PositionHelpButton`과 같은 자리에 온다. 본부(PRODUCT_HOME)에는 ? 버튼을 두지 않는다. 위치는 먼저 계산하고 표시한다. 사슬 계산이 된 기준점은 즉시 표시하고, `GetWorldCorners`로 대체한 경우에만 같은 위치가 두 번 연속 측정될 때 처음 표시한다. 기준점을 측정할 수 없으면 숨긴다(저작 중앙 위치가 잠깐 보이지 않게). 메뉴 전환 중에도 뒤로가기 버튼과 함께 나타난다. 전환 완료를 기다리지 않고(`OnboardingPresentationGateLogic.IsScreenUncovered`) 매 프레임 따라가며, `ButtonLayer`의 CanvasGroup 투명도를 들어오는 화면 루트의 GroupAlpha와 맞춘다. 입력은 전환이 끝난 뒤에만 받는다. 첫 진입 필름이 곧 열릴 화면(`FeatureIntroCardLogic.IsBlockingTutorial`)에서는 버튼을 미리 띄우지 않는다. 기준점 영역은 `HelpOverlayLogic.ChainCorners`가 UIGroup까지의 앵커·피벗·위치·배율 사슬로 직접 계산한다. L 화면 크롬이 첫 진입 때 뒤로가기 버튼을 머리줄로 다시 앵커해도 `GetWorldCorners`가 이동 전 영역을 돌려줘 ? 버튼이 창 안쪽 아래에 놓이던 문제 때문이다. 사슬 중간에 stretch 부모의 RectSize(저작 100×100일 수 있음)에 의존하는 단계가 있을 때만 `GetWorldCorners`로 대체한다. GridView·ScrollLayoutGroup 셀은 런타임에 배치되므로 부모가 그 컴포넌트를 가지면 사슬 대신 `GetWorldCorners`를 쓴다. 정비 갤러리 카드의 튜토리얼 강조가 첫 카드 왼쪽 위에 겹쳐 그려지던 문제다(2026-10-09). 버튼 레이어·필름·카드 루트는 저작 stretch 크기(100×100)가 남을 수 있으므로 표시 때마다 `UIViewportLayoutLogic:CoverScreen`으로 실제 화면 크기에 맞춘다. NATIVE_BUTTON 행이 있는 화면(MANUAL_DUNGEON의 `RuleCodexButton`, AUTO_EXPLORATION의 `ContextHelpButton`)과 첫 진입 필름·튜토리얼 오버레이·공지 팝업·전환·로딩이 보이는 동안에는 숨긴다. 필름을 열 때 `HelpOverlayLogic.RaiseFilmToFront`가 UI 그룹을 형제 맨 뒤로 옮긴 뒤 `UIPresentationOverlayOrderLogic.EnsureGlobalOrder`로 공용 알림·토스트를 다시 위에 둔다(2026-10-11). 형제 순서가 GroupOrder보다 우선하므로, 이렇게 하지 않으면 맨 앞으로 올라간 영입 계약서(`RecruitRevealUILogic.RaiseToFront`)가 그 위에 띄운 설명 필름을 가린다.
- `OverlayRoot`(필름, 2026-10-06): 한 화면의 설명을 한 장에 동시에 보여 준다. 열 때 CALLOUT 행 중 대상이 `EnabledInHierarchy`·`VisibleInHierarchy`인 것만 최대 8개(`MaxCallouts`) 골라, 각 대상 영역(여백 10)을 검은 반투명 필름(알파 0.88)에서 밝게 뚫는다. 필름은 구멍을 피해 가로 띠로 나눈 각진 단색 타일(`Shade/Tile1..48`, `SOLID_RUID` 무테 사각 스프라이트)로 덮는다. 둥근 기본 패널 스프라이트를 늘리면 타원으로 보이므로 쓰지 않는다. 조각이 48개를 넘으면 전체를 덮고 금색 테두리만으로 구분한다. 구멍마다 `CalloutN`이 금색 테두리 4조각(두께 3)과 바깥 은은한 빛 테두리(Glow, 두께 8)를 두른다. 제목(28 bold 금색)·설명(21, 줄 간격 6)은 팝업·카드 배경 없이 필름 위에 직접 쓰며 얇은 외곽선과 그림자를 넣는다. 금색 화살표(Stem + 삼각 Head)가 글 가장자리에서 대상 테두리 바로 앞까지 가리킨다(28px 미만이면 숨김). 글 상자는 본문 길이에 맞춰 폭 240~420, 높이는 실제 줄 수로 잡는다(본문 최대 240. 2026-10-11 리그 환영 필름의 긴 쪽이 모든 언어에서 잘리지 않도록 180에서 늘렸다). 자리는 대상의 아래 → 오른쪽 → 위 → 왼쪽을 거리 44·96·170, 가운데·양끝 정렬, 폭 420 다음 330 순으로 시험한다. 이미 놓인 설명과 40px, 다른 강조 대상과 18px, 자기 대상과 10px, 하단 `CloseHint` 글자 폭과 12px 떨어진 첫 자리를 쓴다. 화면의 15% 이상을 차지하는 큰 대상(관리 화면 대원 목록, 탐험 지도 등)은 남은 어두운 자리를 다른 설명에 양보하도록 자기 대상 안(아래·가운데·위 순)에 먼저 쓴다. 이때 글 뒤에는 대상 안쪽으로 잘린 필름 띠(글 상자 + 14)를 깔아 밝은 화면 위에서도 읽히게 한다. 작은 대상도 바깥에 자리가 전혀 없으면 같은 방식으로 대상 안에 쓴다. 끝내 빈자리가 없으면 겹침이 가장 적은 자리에 두고 `DE-HELP LABEL_CROWDED`를 남긴다. 글 정렬은 대상 쪽을 향한다(오른쪽에 놓이면 왼쪽 정렬). `targetPath`는 `|`로 여러 경로를 이으면 보이는 대상들의 합집합 영역을 하나로 강조한다(`HelpOverlayLogic.TargetRect`). 투명한 `Dim` 버튼이 탭을 받아 닫고(`Close("TAP")`), 하단 `CloseHint`가 "화면 아무 곳이나 누르면 닫힙니다"를 알린다. 열 때는 `FADE_IN`으로만 나타난다. 보이는 대상이 하나도 없으면 열지 않는다. 화면이 바뀌거나 전환이 시작되면 닫힌다(`SCREEN`).
  - 안전 영역(2026-10-09): 필름은 화면 전체를 덮지만 글 상자는 도움말 UIGroup 루트 영역(모바일에서는 안전 영역) 안에만 놓는다(`SafeBounds`). `CloseHint`도 안전 영역 아래 끝에서 34 위에 둔다. 노치·홈 바 아래로 글이 들어가지 않게 하기 위함이다.
  - 열기 순서(2026-10-09): 설명 배치(`LayoutCallouts`)는 여러 프레임에 걸칠 수 있어, 필름을 켜기 전에 `FADE_IN`의 첫 프레임(알파 0)을 `UIPresentationMotionLogic.PreparePreset`으로 걸어 두고 배치가 끝난 뒤 페이드한다(모션 줄이기면 직접 알파 0으로 숨겼다가 1로 되돌린다). 그래서 글이 화면 가운데에서 제자리로 옮겨 가는 과정이 보이지 않는다. 같은 필름을 다시 열 때 화면 크기·`CloseHint` 문구·각 설명의 키와 대상 영역이 지난 배치와 같으면 배치를 다시 계산하지 않고 그대로 쓴다(닫혀 있는 동안 글·테두리·타일 위치는 유지된다). 언어가 바뀌면 다시 계산한다.
  - 누르게 하는 필름(`rowKind=ACTION`, 2026-10-09): ACTION 행은 CALLOUT처럼 강조하고 설명하되 그 버튼을 필름 위에서도 누를 수 있게 둔다(필름당 하나, `|` 없는 버튼 하나). 이때 전체 화면 `Dim`을 끄고 구멍 둘레의 네 조각 `CatchTop`·`CatchBottom`·`CatchLeft`·`CatchRight`(구멍 밖 화면 전체, 가장자리 64 여유)가 탭을 받아 닫는다. `CloseHint`는 `ui.p2.common.help.action_hint`("빛나는 버튼을 눌러 보세요. 다른 곳을 누르면 닫힙니다.")로 바뀐다. 버튼을 누르면 누름은 그 버튼에 그대로 전달되고 필름은 `Close("ACTION")`으로 닫힌다(읽음, `HookAction`). 동적 대상 버튼이 재생성되면 같은 경로라도 기존 구독을 해제하고 새 Entity에 다시 연결한다.
  - 팝업 뒤의 필름(`rowKind=COVER`, 2026-10-09): COVER 행은 설명하지 않는 덮개다. `HelpOverlayLogic.FilmState`는 공지 팝업(`NoticePopupLogic.PopupRoot`)이나 그 필름의 COVER 대상이 보이면 `COVERED`, 아니면 보이는 대상이 있을 때 `READY`, 없으면 `MISSING`이다. `COVERED`면 필름·첫 진입을 열지 않고 기다린다(? 버튼은 아래 시설 덮개 설명대로 어둡게 남는다). 열린 필름은 덮개가 뜨거나 대상이 모두 사라지면 `Close("GONE")`으로 닫힌다(읽지 않음, 단 2.5초 이상 떠 있던 첫 진입 필름은 본 것으로 처리). 탐험 지도 필름(`MANUAL_DUNGEON`과 지도 위 노드·시간·전술 필름)은 노드 기능 선택·조우·이벤트·채집 활동·탐험 포기 확인 창을 덮개로 둔다. 노드에 도착해 가운데 팝업이 떠 있는데 뒤의 지도를 설명하던 문제 때문이다. 스카우트본부(`SCOUT`)·치료소(`LIFECYCLE`) 필름도 시설 확인창(`FacilityDialog`: 업그레이드·배치·즉시완료·취소)을, 스카우트본부는 결과 공개 오버레이(`ScoutRevealOverlay`)까지 덮개로 둔다. 공용 ? 버튼은 `HelpOverlayUI`(GroupOrder 45)에 있어 화면 UI(시설 19)의 팝업 Dim 아래로 정렬될 수 없다. 그래서 덮개가 보이는 동안 버튼을 숨기지 않고 `HelpOverlayLogic.CoverDim`이 덮개의 화면보다 넓은 배경 스프라이트 알파(시설 확인창 0.84, 없으면 0.6)만큼 `ButtonLayer` GroupAlpha를 낮추고 입력을 꺼, 옆의 뒤로가기 버튼처럼 막 아래에 깔린 모습이 되게 하며 탭은 팝업 배경으로 통과한다. 공지 팝업(PopupGroup 47)은 원래 버튼보다 위라 기존대로 숨긴다. 화면 소유권·선택 상태는 바꾸지 않는다. 빌더는 `build_onboarding_ui.cjs`가 호출하는 `patch_help_overlay_film.cjs`다. Maker 스크립트(`maker_execute_script`)에서는 Lua가 매우 느리게 돌아 `Toggle()` 한 번에 수 초가 걸린다. 실제 버튼·첫 진입 경로는 한 프레임 안에 배치를 마친다. 검증 probe는 `tools/msw/probes/help_film_layout_client.lua`다.
  - 추가 행 종류(2026-10-10): `LIGHT`는 테두리·글 없이 밝게만 뚫는 구멍이며 설명 자리(`MaxCallouts`)를 쓰지 않는다(title·body 비움). `FRAME`은 글 없는 테두리 하나(title·body 비움). `NOTE`는 구멍·테두리 없이 제목+본문과 화살표로 다른 구멍 안의 대상을 가리킨다. `TAG`는 대상 바로 아래에 붙는 한 줄 이름(제목만, 화살표·테두리 없음, bodyKey 비움)이다. 한 화면의 행은 기존 규칙대로 `order`가 엄격히 증가해야 한다. 테두리가 있는 이웃 구멍은 마주 보는 여백을 간격의 절반으로 줄여 테두리가 겹치지 않는다(`HelpOverlayLogic.HolePaddings`). 구멍 여백은 기본 10이지만, `LIGHT` 구멍과 던전 팝업 창(`.../ScreenRoot/<이름>Root/Window`: 이벤트·채광·몬스터·휴식 선택 창)을 가리키는 행은 여백 0으로 창 테두리에 딱 맞춰 뚫는다(2026-10-12, `HelpOverlayLogic.IsPopupWindowHole`). stretch 부모의 모서리 앵커 자식은 컨테이너의 실제 렌더 크기로 잰다(기동력 칩 위치 수정). 런타임에 생성되는 대상은 숨긴 저작 템플릿 경로를 키로 `FeatureIntroCardLogic:RaiseTriggerAt(trigger, path, entity)`가 등록하고 `HelpOverlayLogic.ResolvePath`가 `DynamicTarget(path)`로 읽는다.
- 지원 화면(`HelpOverlayData.screenKey`): SCOUT(스카우트 슬롯·영입 확률·성장 선호·보유 티켓·시설 포인트·시설 강화, 2026-10-10부터 `ScoutTicketChip` 아래 "스카우트권"·`ScoutInstantChip` 아래 "즉시완료권" TAG 행(order 11·12))·LIFECYCLE=치료소(치료 슬롯·환자·시설 포인트·시설 강화)·TRANSFER_MARKET(매물·입찰·새로고침·잔액)·DUNGEON_EXPEDITION(등급 → 던전 목록(테마별 약점 포함) → 변이 던전 → 던전 정보 → 출정 대원 → 전력 분석 → 출정)·MANUAL_DUNGEON(지도·보급품·기동력·탈출 포트·가방·행동 버튼·파티·탐험 포기, [도움말] `RuleCodexButton`이 NATIVE_BUTTON)·MANAGEMENT(대원 목록·퀵 패널·필터/정렬·캐릭터/교관 탭)·OBJECTIVES(임무·업적·활동 점수·모두 받기)·AUTO_EXPLORATION(기존 `ContextHelpButton`이 NATIVE_BUTTON. 주 목표 → 행동 성향 → 토큰 → 파견 → 수령). 탐험 노드 첫 도착 전용 필름 `MANUAL_DUNGEON:NODE_RANDOM`(2026-10-11, 지도 → 이름 없는 노드는 랜덤 노드·도착마다 확률 발동·거절해도 쿨타임·연결된 노드 위 `!`, 탐험 가방)·`:NODE_FARMING`(가방, 구버전 진행 중 탐험의 고정 채광 자리만)·`:NODE_REST`(야영하기 버튼 → 도착 즉시 정비·여기서 야영하면 더 회복·보급품·포트 개방까지 남은 시간(`PortStatusBadge`)·탈출 버튼(`EscapeButton`), 2026-10-09 둘로 나눔)·`:NODE_MONSTER`(탐험 가방. 보스 행은 2026-10-11 `:BOSS_SIGHTED`로 옮김. 2026-10-11부터 노드 기능 버튼이 없어 `NODE_FARMING`·`NODE_MONSTER`의 행동 행은 `enabled=false`. 가방 설명은 던전에서 얻은 모든 아이템이 모이고 탈출해야 가지고 나간다는 내용)와 장면 첫 등장 필름은 ? 버튼이 아니라 첫 진입 안내로만 열린다. 장면 필름(2026-10-09): `:CHOICE_FARMING`·`:CHOICE_REST`·`:CHOICE_MONSTER`(도착 팝업의 [예] ACTION 한 줄, 예: "채광이 가능한 곳에 도착했습니다! 예를 눌러 볼까요?". 2026-10-10부터 `NodeFunctionChoiceRoot/Window` LIGHT 행으로 팝업 전체를 밝게 두고 [예]만 ACTION 테두리. 2026-10-11부터 `:CHOICE_REST`는 휴식 도착 안내의 [확인] ACTION + 팝업 창 FRAME + 하단 보급품 게이지 `HeaderStatus/SupplyChip` FRAME 3행이며 문구는 "안전한 휴식 노드에 도착했습니다! 휴식 노드에 도착하면 거점을 세우고 식량을 채집해 보급품을 전부 회복합니다." `:CHOICE_MONSTER` 문구는 "몬스터가 나타났습니다! 예를 눌러 사냥해 볼까요?"까지만 남겼다), `:DUNGEON_TIME`(오른쪽 위 폐쇄·포트 시계 → 행동할 때마다 던전 시간이 흐르고 닫히기 전에 탈출해야 함, 기동력 칩 → 시간이 흐르는 동안 기동력만큼 행동 게이지가 차고 가득 차야 행동, 기동력은 민첩이 높을수록 오름), `:NODE_EVENT`(이벤트 창의 판정 태그 `CheckTag`, 진행·지나가기 버튼과 성공 확률, 2026-10-10부터 `EventRoot/Window` LIGHT 행. 이전 행동·탐험 일지 설명은 지도 뒤를 가리켜 삭제), `:ENCOUNTER`(전투개시·협력한다·후퇴한다 각각의 결과), `:TACTICAL`(2026-10-10부터 전술 버튼을 묶은 FRAME 하나 + 야영·매복·흔적 제거 NOTE 3행. 2026-10-11부터 FRAME은 매복·흔적 제거 두 버튼만 묶고 야영 NOTE는 Action 1을 가리킨다. 같은 날 야영 NOTE가 어두운 필름 속을 가리키던 문제로 `Action1Button` FRAME 행(order 2)을 추가해 FRAME 2 + NOTE 3행이 됐다. 야영 문구는 체력 회복·휴식 노드에서 더 회복(흔적 감소 언급 삭제), 매복 문구는 감지 상승·발견당하기 어려워짐·체력 소량 회복), `NODE:PLACEMENT`(아군 배치 칸과 방어형 앞줄, 무기별 사거리, 직접 누르는 전투 시작), `REWARD_SUMMARY:PLUNDER`(이기면 상대 전리품 50%·보급품 획득, 지면 50% 손실, 탈출 포트·보스 처치 후 중앙 포탈로 탈출해야 내 것), `MANUAL_DUNGEON:BOSS_SIGHTED`(2026-10-11, 보스 노드 CALLOUT — 숨긴 `.../GraphHost/NodeLayer/NodePrefab` 경로에 실제 보스 노드를 등록, 문구 `ui.p2.common.help.node_monster.boss.*`에 "다른 원정대가 보스를 사냥할 때 난입해 같이 사냥할 수도 있습니다." 추가, 표준 COVER 5행). 대상이 숨겨진 행(예: 매물 미선택 시 입찰 버튼, 출시 환경의 협력 버튼)은 그때 필름에서 빠진다. 문구 키는 `ui.p2.common.help.<screen>.<name>.title/body`이며 노드·장면 필름은 `<screen>`이 `node_farming`·`choice_farming`·`dungeon_time`·`encounter`·`tactical`·`placement`·`plunder` 등이다.
- 첫 진입 안내(`FeatureIntroCardLogic`, PRESENTATION): 가운데 카드 팝업은 폐지했다(2026-10-06). `ui/FeatureIntroCardUI.ui`(GroupOrder 43)는 숨긴 `CardRoot`만 남는다. `FeatureIntroCardData`(`cardKey,screen,helpKey,enabled`)의 `helpKey`가 가리키는 도움말 필름을 그 화면에 처음 들어왔을 때 한 번 자동으로 연다. ? 버튼은 같은 필름을 다시 보는 기능이며 확인 상태를 바꾸지 않는다. 계정 스냅샷의 `tutorialState.seenCards`를 받은 뒤 화면이 안정되면 `FeatureIntroCardLogic.PendingCardKeys()`가 그 화면의 미확인 카드(화면 카드 먼저, 그다음 트리거 카드를 올린 순서)를 내놓는다. `HelpOverlayLogic.OpenPendingIntro`가 매 프레임 이를 읽어, 필름 상태가 `READY`인 첫 카드를 `OpenHelp(helpKey, true)`로 연다. 팝업 뒤에서 기다리는(`COVERED`) 지도 필름이 팝업 자신의 필름을 막지 않게 하기 위함이다(2026-10-09). 프레젠테이션이 UI를 부르지 않도록 UI 쪽에서 읽는 방향이다. 필름을 탭하거나 ACTION 버튼을 눌러 닫으면 로컬에 즉시 반영하고 `RequestMarkIntroCardSeen`으로 저장한다. 화면을 떠나거나(`SCREEN`) 대상이 사라지거나 팝업에 가려 닫히면(`GONE`) 확인하지 않은 것으로 남아 다시 뜬다. 단, 그렇게 닫히기 전 필름이 2.5초(`HelpOverlayLogic.SeenAfterSeconds`) 이상 떠 있었으면 본 것으로 처리한다(2026-10-12, 같은 종류 노드에서 다시 뜨던 문제). 이때 `HELP_READ` 튜토리얼 신호는 보내지 않는다. 저장 확인(2026-10-12): 요청 큐는 rate limit(4개, 2초당 1개)이나 큐가 가득 찼을 때 응답 없이 요청을 버리므로, 읽은 카드는 서버가 `seenCards`로 확인할 때까지 `UnconfirmedSeen`에 남고 한 번에 하나씩 최소 2.1초 간격으로 보낸다. 8초 동안 응답이 없으면 버려진 것으로 보고(`DE-INTRO SAVE_NO_REPLY`) 다시 보내며, 실패 응답도 같은 간격으로 재시도하되 카드당 5번에서 멈춘다. 이 집합은 이번 접속에만 있어 저장 형식은 바뀌지 않는다. `COVERED`인 동안은 포기 시간을 쓰지 않는다. 화면이 안정된 뒤 3초 동안 보이는 대상이 없으면(`MISSING`) 트리거 카드는 대기열에서 확인 표시 없이 빠지고(`WithdrawCard`, `DE-INTRO WITHDRAWN`, 소유 화면이 다음에 다시 올림), 화면 카드는 이번 접속에서만 건너뛴다(`SkipForSession`, `DE-INTRO SKIPPED`). `screen`이 `SCREEN:TRIGGER`인 행은 화면 진입으로 열리지 않는 트리거 안내다. 콜론 앞이 `hostScreen`이며, 소유 화면이 `FeatureIntroCardLogic:RaiseTrigger("SCREEN:TRIGGER")`로 대기열(`PendingTriggers`, 도착 순서·중복 제거)에 올리면 그 화면이 안정될 때 차례로 연다. 트리거를 올린 팝업이 필름을 읽기 전에 닫히면 소유 화면이 `WithdrawTrigger`로 내린다. 여러 쪽 안내(2026-10-11): `helpKey`에 필름 키를 `|`로 이으면 한 카드가 여러 쪽이 된다(빈 쪽이 있으면 카탈로그 거부). 탭으로 읽으면 `FinishCard`가 다음 쪽으로 넘기고(`DE-INTRO PAGE card=<key> page=n/N`) 카드는 미확인·대기 상태로 남아 다음 갱신에 다음 쪽 필름이 열린다. 마지막 쪽을 읽어야 확인 표시와 `RequestMarkIntroCardSeen` 저장을 한 번 한다. 쪽 번호(`PageByCard`)는 이번 접속에만 있어 저장 형식이 바뀌지 않는다. 읽지 않고 닫히면 그 쪽부터, `WithdrawCard`로 내려가면 첫 쪽부터 다시 연다. 다음 쪽이 남은 동안 `CloseHint`는 `ui.p2.common.help.next_hint`("화면 아무 곳이나 누르면 다음 설명으로 넘어갑니다.")이며, `OpenPendingIntro`가 배치 전에 카드를 알려 준다(`_T.introCandidate`). 호출자가 카드 상태를 읽을 때는 `IsCardUnseen`(스냅샷 수신 전에는 false)과 `CardStatus`(OPEN·SEEN·QUEUED·IDLE, 쪽 사이에는 QUEUED)를 쓴다.
- 안내 행(`FeatureIntroCardData`): SCOUT·TRANSFER_MARKET·CLINIC(→LIFECYCLE)·DUNGEON_SELECT_UNLOCK(→DUNGEON_EXPEDITION)는 화면 진입으로 연다. 던전 선택 행의 키는 2026-10-11 `DUNGEON_SELECT`에서 `DUNGEON_SELECT_UNLOCK`으로 바꿨다. 순차 개방 설명(`HelpOverlayData` DUNGEON_EXPEDITION order 10 NOTE, 대상 `Dungeon1~5Button/LockIcon`, 문구 `ui.p2.common.help.dungeon_expedition.unlock.*`)을 이미 필름을 본 계정에도 한 번 보여 주기 위해서다. 저장된 `seenCards.DUNGEON_SELECT`는 지우지 않고 그대로 남으며(새 코드는 읽지 않음) 새 키가 하나 추가될 뿐이다. 구 코드로 되돌리면 `DUNGEON_SELECT_UNLOCK`은 무시되고 기존 `DUNGEON_SELECT` 확인 기록이 그대로 쓰인다. NOTE는 보이는 자물쇠가 있을 때만 그려진다. 탐험 화면 진입 행 `DUNGEON_BASICS`는 비활성이다. 대신 노드 첫 도착 행 `NODE_RESOURCE`(`MANUAL_DUNGEON:NODE_FARMING`)·`NODE_REST`·`NODE_MONSTER`와 이벤트 창 행 `NODE_EVENT`가 같은 이름의 노드 필름을 연다. 2026-10-09 추가 행: `CHOICE_FARMING`·`CHOICE_REST`·`CHOICE_MONSTER`·`DUNGEON_TIME`·`ENCOUNTER`·`TACTICAL`(호스트 `MANUAL_DUNGEON`), `PLACEMENT`(`NODE:PLACEMENT`, 호스트 `NODE`), `PLUNDER`(`REWARD_SUMMARY:PLUNDER`). 2026-10-10 추가 행: `FOOTPRINT`(`MANUAL_DUNGEON:FOOTPRINT`, CALLOUT 대상 숨긴 템플릿 `.../GraphHost/FootprintLayer/Template`, 문구 `ui.p2.common.help.footprint.trail.*`)·`RIVAL_SPOTTED`(`MANUAL_DUNGEON:RIVAL_SPOTTED`, 대상 `.../GraphHost/RivalLayer/RivalPrefab`, 문구 `ui.p2.common.help.rival_spotted.party.*`). 각각 CALLOUT 하나와 표준 COVER 5행을 둔다. 2026-10-11 추가 행: `DEFEAT`(`MANUAL_DUNGEON:DEFEAT`, CALLOUT 부상자 — 파티 HUD `Member1|Member3`, 문구 `ui.p2.common.help.defeat.injury.*` / 던전 리타이어 — 탐험 가방 `InventoryRoot|InventoryButton`, 문구 `ui.p2.common.help.defeat.retire.*`, 표준 COVER 5행). `ManualCombatOutcomePresenterLogic`이 패배 결과(`pending.defeat`, 강제 리타이어 `routed=true` 제외)를 소비하고 결과 알림이 모두 닫힌 뒤 트리거를 올린다. 기존 계정도 다음에 살아남은 첫 패배에서 한 번 본다. `BOSS_SIGHTED`(`MANUAL_DUNGEON:BOSS_SIGHTED`, 2026-10-11)는 지도에 던전 보스 노드가 처음 보일 때 연다(기존 계정도 한 번 본다). 모두 `screen`=`helpKey`다. 쿨타임 전용 안내(`NODE_COOLDOWN`)는 폐지했고, 각 노드 필름의 행동 버튼 설명이 노드 재사용 대기를 함께 설명한다. 이전 `ui.p2.common.intro.*` 문구 키는 삭제했다. 새 카드는 `seenCards`에 키가 늘어날 뿐 저장 형식은 그대로이며, 기존 계정의 확인한 카드는 유지된다. 2026-10-11 추가 행 `LEAGUE_WELCOME`(`screen`=`PRODUCT_HOME:LEAGUE_WELCOME`, `helpKey`=`PRODUCT_HOME:LEAGUE_WELCOME_1|…_2|…_3|…_4`)은 본부 [리그 진행하기]를 처음 눌렀을 때 `HeadquartersLeaguePresenterLogic`이 올리는 4쪽 안내다(위 리그 패널 항목). 각 쪽 필름은 `HOME/LeaguePanel` FRAME + 같은 대상 NOTE 2행이라 순위표 전체를 테두리로 밝히고 글은 패널 밖에 쓴다. 문구는 `ui.p2.common.help.league_welcome.page1~4.title/body`(제목 "원정대 리그 (n/4)")이며 아이템명은 카탈로그 표기(마법 각인 정제석·마법각인 주문서·원정대 토큰·탐험 점수)를 따른다. 필름 키가 `PRODUCT_HOME`이 아니므로 본부에는 여전히 ? 버튼이 없다. 기존 계정도 다음 누름에서 한 번 본다.
- 노드 안내 트리거: `ManualExplorationMapGraphPresenterLogic.SupportRender`가 렌더마다 `UIPresentationEventBus`에 `MANUAL_MAP/NODE_RENDERED`(`runId|nodeId|nodeType`)를 보내고, `ManualNodeGuideLogic`이 노드 종류를 묶는다(FARMING·RESOURCE→`NODE_FARMING`, MONSTER·ELITE·BOSS→`NODE_MONSTER`, PORT·REST→`NODE_REST`). 해당 트리거를 올리며, 이미 본 안내는 다시 올리지 않는다. 같은 run 안에서 노드가 바뀌면 튜토리얼 신호 `MANUAL_PARTY_MOVED`를 보내고 노드 트리거 뒤에 `DUNGEON_TIME`을 올린다(첫 이동 때 노드 설명 다음에 던전 시간·기동력 설명). 지도는 온보딩을 모른다. EVENT·ALTAR 도착은 아무것도 올리지 않는다. 이벤트 창이 열릴 때 `ManualExplorationEventPresentationSupportLogic`이 `NODE_EVENT`를 올리고, 창이 닫히면 내린다.
- 장면 트리거(2026-10-09): 노드 도착 팝업이 뜨면 `ManualExplorationNodeFunctionChoicePresenterLogic`이 `variant`가 FARMING·REST·MONSTER일 때 `CHOICE_*`를 올린다(2026-10-11부터 REST는 서버 선택이 아니라 `ObserveRestArrival`이 띄우는 클라이언트 도착 안내다. 서버가 성공한 휴식 도착마다 올리는 `currentNodeFunction.restArrivalSequence`가 새 값이면 `ManualExplorationMapViewPolicyLogic.BuildRestArrivalNotice`(variant REST, [확인] 하나, 쉼터 그림)를 그린다. [확인]은 `ChooseNodeFunctionChoice`에서 `AcknowledgeRestNotice`로 가로채 서버 명령 없이 닫는다. 휴식에는 쿨타임·탐험대별 이용 횟수 제한이 없으며 재진입마다 회복·안내를 실행한다. 실시간 자동 탐험도 같은 안내를 표시하고 3초 후 스스로 닫는다. 과거 자동 리플레이에는 표시하지 않는다. 구버전에 저장된 REST 선택도 [확인] 하나로 그린다. 가운데 창(1040×560)이 지도 아래 보급품 게이지를 덮어 휴식 안내 필름의 게이지 테두리가 빈 곳을 가리켰으므로, REST variant만 `PlaceWindow`가 창을 게이지 위쪽 끝 + `TUTORIAL_HIGHLIGHT_PADDING`×2 위로 올린다(기본 배치에서 y +100, 다른 팝업은 가운데 그대로). 장면 필름(`MANUAL_DUNGEON:CHOICE_*`)이 열려 있는 동안은 필름이 화면을 어둡게 하므로 `ManualExplorationUILogic.SyncPartyHudForModals`가 팝업 자신의 `Dim`을 끄고, 필름이 닫히면 다시 켠다. 게이지 위치는 `GetWorldCorners`로 재며 Presentation이 UI(`HelpOverlayLogic`)를 부르지 않는다). 기습(AMBUSH, 고를 것이 없음)·유적·자동 탐험 관전·자동 재생 중에는 올리지 않고, 팝업이 닫히면 내린다. 그래서 도착 순서는 팝업의 [예] 필름 → (팝업이 닫힌 뒤) 노드 필름 → 던전 시간 필름이다. 조우 연출이 끝나 선택 버튼이 보이면 `ManualExplorationEncounterScenePresenterLogic`이 `ENCOUNTER`를(자동 탐험 관전·자동 재생 제외), 전술행동 메뉴를 열면 `ManualExplorationUILogic`이 `TACTICAL`을(자동 탐험 관전 제외), 전투 배치 준비가 끝나면 `PlacementCombatPresenterLogic`이 `NODE:PLACEMENT`를, 결산 출처가 경쟁 소대(`sourceKind=RIVAL`)인 정산을 그리면 `RewardSummaryUILogic`이 `REWARD_SUMMARY:PLUNDER`를(자동 탐험 관전 제외) 올린다. 조우가 끝나거나 메뉴·결산이 닫히면, 배치는 전투 시작을 요청하면 내린다. 이미 본 카드는 올리지 않는다. 2026-10-10부터 발자국 표식에 처음 마우스를 올리면 `ExplorationJournalPresenterLogic.ShowTooltip`이 `FOOTPRINT`를(`RaiseTriggerAt`으로 템플릿 경로와 그 표식 엔티티를 함께 넘김), 다른 원정대 표식이 지도에 처음 보이면 `ManualExplorationMapPresenterLogic.RenderRivals`가 `RaiseTriggerAt`으로 `RIVAL_SPOTTED`를 올린다(RivalPrefab 경로와 첫 표식). 2026-10-11부터 던전 보스(`bossTier=MAIN`, 처치 전) 노드가 지도에 그려지면 `ManualExplorationMapPresenterLogic.RaiseBossSighting`이 `BOSS_SIGHTED`를 같은 방식(NodePrefab 경로와 실제 노드)으로 올린다. 두 표식은 런타임 생성 엔티티라 숨긴 저작 템플릿 경로를 키로 실제 표식을 가리킨다.
- 두 그룹과 `TutorialGroup`은 `OnboardingPresentationGateLogic.IsScreenSettled()`(전환 idle, 인트로 대화·로딩 일러스트·시작 블랙아웃 없음)를 공통 조건으로 쓴다. 빌더는 `node tools/msw/builders/build_onboarding_ui.cjs`이며 재실행해도 엔티티 UUID를 유지한다.

### 11.2 대화·전투력 토스트·화면 흔들림

- 공식 대화는 `_UIScreenStateLogic:Navigate("OPEN_DIALOG", dialogId)`만 사용한다. 기본은 기존 단일 초상화 경로다. 선택형 2인 모듈은 `DialogParticipantData`의 같은 `dialogId` LEFT·RIGHT 행을 모두 활성화할 때만 켜지고 `DialogScriptData.speakerSlot`이 현재 화자를 지정한다. 한쪽만 활성인 데이터는 거부한다. 현재 `INTRO` 두 행은 비활성이다. `speakerSlot` 열은 기존 `nextScriptId`/`choiceJson`/`enabled` 뒤에 둔다.
- UTF-8 타자 출력·즉시 완성·스페이스·엔터·Next는 유지하고, 패널 hit area도 같은 `Next()`다. 선택지 표시 중에는 패널 클릭을 막는다.
- 장비·스킬·편성·성장처럼 서버가 전투력을 바꾼 성공 mutation만 `PowerChangeFeedbackLogic`이 같은 `clientActionId`의 before/after snapshot으로 비차단 토스트를 띄운다. 연속 캡처는 pending generation을 교체하고 마지막 성공만 표시한다. mutation 실패·버전 충돌·Bridge 없음·fresh Load 실패·snapshot 디코드 실패는 Pending을 지운다. 편성은 소대 `memberIds` 합산이다. 클라이언트가 전투력을 재계산하지 않으며 Notice FIFO를 막지 않는다.
- 현재 배치 보드 흔들림은 `ScreenShakePresenterLogic.PlayLocalGated`로 GridSurface에 적용하며 `ScreenShakeData`의 `HIT_KILL`·`HIT_BOSS`·`HIT_CRITICAL`을 전투 리플레이 피격에 연결한다. 처치 일격이 보드 흔들림을 소유하고, 그 외에는 보스 충격이 치명타보다 우선한다. 같은 키 쿨다운과 활성 흔들림의 낮은 우선순위는 거부한다. 일반 hit는 흔들림 없이 공격자 반대 방향으로 짧게 밀렸다 돌아오는 넉백만 준다. 치명타·보스 충격·처치 일격은 더 크게 밀리고 대상과 공격자가 잠깐 멈추는 히트스톱을 더한다. 처치 일격에는 처치음과 확대 타격 이펙트를, 아군 피격에는 별도 피격음을 낸다. `UI_ERROR_LIGHT`는 거부된 플레이어 조작에 현재 화면 루트로 적용한다. 방출 견적 거부는 흔들지 않고 견적 팝업 본문에 사유(`ui.maintenance.lifecycle.release_blocked_*`: 최소 인원·전용 장비 각인 선택 대기·레벨업 대기/중상/직업 진행·그 외)를 표시하며 확인 버튼은 꺼 둔다. 분대 편성과 장비 착용은 거부 사유가 아니다. 견적 본문 아래에 `release_warn_squad`(분대·저장 편성 제외), `release_warn_returned`(장착 장비 {0}개 창고 복귀), 빨간 `release_warn_destroyed`(전용 최적화 장비 {0}개와 이름 소멸)를 붙인다. 방출 확인 팝업은 이 경고를 위해 640×500, 본문 580×320이다(2026-10-09). 감소 모션이 켜지면 흔들림·넉백·히트스톱과 overshoot 모션을 끈다.
- 탐험하기의 던전 선택 → 대원 선택 전환은 플레이어 조작으로 단계가 바뀔 때만 책장 넘김(`PAGE_TURN_OUT`·`PAGE_TURN_IN`, 넘김음 `UI_PAGE_FLIP`)으로 진행 방향에 따라 좌우로 넘긴다. 던전 배경은 같은 시간 동안 교차 전환한다. 기록 복원·화면 전환 중·감소 모션에서는 즉시 바뀐다.
- 모든 `.ui` 버튼은 `UIInteractionFeedbackLogic`이 공통으로 눌림(`PRESS`)과 분류된 클릭음(닫기·뒤로 `UI_CLICK_BACK`, 탭 `UI_TAB`, 그 외 `UI_CLICK_PRIMARY`)을 준다. 화면별로 같은 피드백을 다시 붙이지 않는다. 구매·장착·레벨업은 서버 성공 뒤 전용 성공음을 낸다.
- 정비 상세 탭은 새 탭 내용이 위에서 살짝 내려오며 나타난다(`TAB_CONTENT_IN`). 하단 승급·은퇴·방출 버튼은 개요 탭이 이미 열려 있으면 탭을 다시 선택하지 않아 이 등장 모션을 재생하지 않는다(`MaintenanceDetailLayoutLogic.ShowOverviewTab`, 2026-10-09). 2026-10-03부터 선택 탭은 밑줄 대신 노란 버튼(`UI.BLUE_SOFT_TAB.SELECTED`)과 남색 글자로 표시하므로 `UNDERLINE_SLIDE`(`UIMotionLogic:SlideMarker`)는 현재 호출하는 곳이 없다. 상점 카테고리 전환은 상품 카드를 순차 등장시킨다. 본부 메소·차원 결정 수치는 이전 표시값에서 굴러가며 바뀌고 증가 시 한 번 튄다(`VALUE_PUNCH`).
- `SCREEN_ENTER` 등록 화면 root와 `POP_IN` 대상은 자체 `CanvasGroup`을 가진다. 모달 화면은 root를 활성화하기 전에 alpha 0과 scale 1.06을 선적용하고, reveal 단계에서 정상 alpha·scale로 복원해 완성 UI가 먼저 보였다가 사라지는 프레임을 금지한다. `PRESS` 모션은 선택한 버튼만 opt-in이며 scale만 바꾸고 parent CanvasGroup alpha를 걷지 않는다. 대화 초상화 역할 모션은 `UIPresentationWidgetMotionLogic`이 실행한다. 실행 중 대상이 사라지면 Restore 없이 타이머와 원본 상태를 버린다.

### 11.3 범용 UI 모션 모듈

- `CommonBackgroundUI/Background`는 밝은 단색(`#EFEDE7`, 기본 면 이미지 `2860136c06ab075439721c027de365af`)의 상시 배경이다. 본부 창 테두리 이미지를 재사용하지 않아 모바일 여백에 두 번째 창이 드러나지 않는다. 독립 UIGroup의 GroupOrder는 0, DefaultShow는 true이며, 화면 root의 숨김·페이드 대상에 포함하지 않는다. CanvasGroup의 Interactable·BlocksRaycasts와 Sprite의 RaycastTarget은 모두 false다.
- `UIViewportLayoutLogic.FitHome`은 본부 1920×1080 콘텐츠를 PC에서는 전체 UI 화면 영역에, 모바일에서만 안전 영역의 전체 높이와 전체 폭에 맞춰 균등 조정한다(최대 배율 1). 모바일에서는 가로·세로 모두 안전 영역 중앙을 사용하며 PC에서는 전체 UI 화면 중앙을 사용한다. 비대칭 좌우 여백이 있는 기기에서도 본문 폭을 추가로 줄이지 않는다. 상단 설정 아이콘은 본문 오른쪽 경계가 아니라 MSW 시스템 버튼 영역 왼쪽에 둔다(아래 `PrepareHomeChrome` 참고). 본부 `ScreenRoot/Dim`은 제거하며 `ScreenRoot/Window`의 창 배경 렌더러는 비활성화한다. 공통 배경이 화면 전체를 채우고 `HeaderBg`는 화면 양끝·상단까지 확장하며, 아래 경계는 화면 위에서 `UIViewportLayoutLogic.HomeHeaderHeight`=126이다(2026-10-06, 102에서 확대). 출시 클라이언트의 친구·더보기 아이콘(위에서 30~110)이 상단 바 아래로 삐져나오지 않게 하기 위함이며, 헤더 컨트롤은 바의 가운데 줄(위에서 63)에 놓이고 본문 리그·시설 패널은 아래 경계를 유지한 채 높이를 24씩 줄였다(`patch_home_header_clearance.cjs`). 글자·아이콘·메뉴는 안전 영역 안에 남는다. 설정·우편함 등 팝업은 각각의 Dim과 기존 입력 차단·닫기 동작을 유지한다.
- 로딩 `FitDesign`은 기존의 실제 화면 중앙·양쪽 안전 경계 기준을 유지한다. 최초 로딩 중에만 해상도·안전 영역·중앙 오프셋을 확인한다. 화면 공개 전에 수치를 확정하고 세션 중 재배치를 중단한다.
- 공통 배경·로딩 `ViewportBackdrop`·`StartupBlackout`·일반 전환 `Backdrop`은 안전 영역 바깥까지 실제 화면을 덮으며, 가장자리 누출 방지를 위해 폭·높이에 총 64 UI 단위의 여유를 둔다. 로딩 `Artwork`는 화면 전체 크기로 배치하고 안내·진행률은 1920×1080 디자인 안에서 함께 축소한다. 불투명 `ViewportBackdrop`이 그림 로드 전에도 뒤 화면을 가린다. 배경 크기는 변경된 부모 변환이 반영된 뒤 한 번 더 계산한다. 기존 메뉴 페이드와 로딩 시간·전환 순서는 유지한다.

- 화면 간 순차 교체는 `UITransitionLogic`이 `SCREEN_SWAP_OUT`·`SCREEN_SWAP_IN` 두 preset으로 두 루트의 알파·크기를 한 시계에서 구동한다. 그 외 위 세 preset 밖의 UI 모션은 `UIMotionLogic` 하나만 부른다. 새 화면에 모션을 붙이는 최소 작업은 **`.ui` 엔티티에 `UIMotionComponent` 하나를 붙이는 것**이고, 코드에서 부를 때도 `Play(entity, presetId)` 한 줄이다. 감각을 이 화면만 다르게 하려면 `PlayTuned(entity, presetId, overrides)`로 그 호출의 수치만 덮어쓴다.
- 재생 수치(채널·시간·delay·easing·scale·alpha·offset·stagger·입력 차단·복원·SFX cue)는 전부 `UIMotionPresetData.csv`가 소유한다. 코드에는 재생 상수를 두지 않으므로 연출 조절은 CSV 편집만으로 끝난다. 다만 `presetId`는 코드가 이름으로 참조하는 안정 식별자이므로 교체하지 않고 행을 추가한다. 화이트리스트 밖 채널·easing, 필수 수치 누락·비유한 값·범위 밖 수치, 중복 `presetId`는 카탈로그 전체 publish를 거부한다. 네 오프셋은 채널 선택과 무관하게 모두 필수이며, 재조정값도 같은 검증을 통과해야 한다. `UIPresentationRuleData`와 `PartyStatusHudPresentationRuleData`는 값과 최소·최대 경계가 모두 유한해야 게시하며, 상태 HUD의 표시 순서도 유한한 정수만 허용한다. 기존 유효 소수 수치·프리셋 식별자·저장 형식은 유지한다.
- 저작된 연출 계약: 적당한 크기 UI 닫기는 `QUICK_DISMISS`(매우 빠른 알파 소멸), 큰 패널 진입은 `PANEL_SETTLE` 후 내부 슬롯 `CASCADE_ITEM` 순차(`Reveal()`), 좌우 사이드 패널과 모바일 버튼 확장은 `GROW_FROM_ANCHOR`(누른 버튼 위치에서 커짐), 화면 가운데 얇은 알림 줄은 `BANNER_IN`/`BANNER_OUT`, 전투 스킬 카드는 `SKILL_CARD_IN`/`SKILL_CARD_OUT`(위로 흐려지며 사라짐), 보상은 `SPOTLIGHT_DIM_IN` + `REWARD_POP` + 폭죽 오버레이 + `UI_REWARD_FANFARE` cue다. 숫자 결산은 `CountUp()`이 굴린다. 배너·스킬 카드·폭죽은 `MotionOverlayGroup`(order 34)이 담고 `ToastGroup`을 재사용하지 않는다.
- 감소 모션(`reducedMotion`)이 켜지면 타이머를 만들지 않고 종료 상태로 즉시 정착한다. 틱 간격은 `UIPresentationRuleData`의 `UI_MOTION_TICK_SECONDS`가 소유한다.

공통 오버레이는 일반 화면·연출·튜토리얼보다 `PopupGroup`이 앞이고 그보다 `ToastGroup`이 앞이다. Maker는 루트 순서 번호를 정규화하므로 과거 50/60 같은 절대값을 런타임 계약으로 사용하지 않는다. `patch_global_overlay_order.cjs`는 작성된 GroupOrder/displayOrder 관계를 맞추며 `UIPresentationOverlayOrderLogic.EnsureGlobalOrder()`는 화면 소유권 변경·알림/토스트 표시 때 실제 형제 순서를 보장한다. 토스트는 표시 시 루트를 활성화하되 입력을 차단하지 않는다. 전환용 root와 Backdrop에는 각각 1920×1080
전체 화면 rect를 명시한다. 패널 중심을 채우는 불투명 `Sliced + FillCenter` Backdrop을 사용해 기존 모달 화면까지 검게 덮는다. 배지는 `HeadquartersUI`의 해당 버튼 아래 `NotificationBadge` 자식으로 두어 버튼의 Enable·CanvasGroup 페이드·렌더 순서를 그대로 상속한다. 전환 중 알림 응답이 도착해도 숨겨진 부모 밖에 점만 표시되지 않는다. 기존 `NotificationBadgeGroup`은 자식 없는 비활성 루트다. 전환 계층은 페이드·스타일 스윕과 입력 차단만,
튜토리얼 계층은 dim/highlight/message만 소유하며 Popup/Toast보다 앞서지 않는다. 네 조각 dimmer의 alpha는 0.32로 두어 일반 화면을 약간만 어둡게 하고, 건너뛰기 버튼은 `MessagePanel`의 오른쪽 아래에 16px inset으로 고정한다. 버튼은 패널의 자식이므로 런타임에 메시지 위치가 바뀌어도 모서리를 함께 따라간다. 이 자식 버튼이 입력을 받도록 `MessagePanel.CanvasGroup`은 `Interactable=true`, `BlocksRaycasts=true`를 유지하되 패널 배경 Sprite는 `RaycastTarget=false`로 둔다.

`FLOW_MAIN`은 시작 즉시 첫 탐험(`ENTER_EXPEDITION`)부터 첫 탐험 업적 스킬석을 정비 목록 첫 번째 대원에게 장착하고 스카우트 탭에서 첫 스카우트를 보내 즉시 완료한 뒤 영입 대원 계약서 설명을 읽을 때까지 21단계다(2026-10-11, 단계표는 `StateMachine_Matrix.md` Main Tutorial Flow). `SELECT_DUNGEON`은 하급 숲 던전 `DUN_LOW_FOREST`의 목록 버튼(`DISPATCH.DUNGEON:<dungeonId>` → `ExpeditionDispatchUILogic.FindDungeonButtonEntity`)을 강조하고, 그 던전을 고를 때의 신호 `DISPATCH_DUNGEON_SELECTED:DUN_LOW_FOREST`로 완료한다. 출정 직후 `MOVE_NODE`는 `MESSAGE:<고정 대상>` 메시지 단계다. 어둡게 하기를 끄고 메시지 패널("던전에 도착했습니다. 연결된 지점을 클릭해 이동하세요!")을 놓는다. 2026-10-11부터 이 단계는 지금 이동할 수 있는 연결 노드마다 금색 테두리를 그린다: `ManualExplorationMapPresenterLogic.MoveTargetNodes`가 렌더된 노드 상태(`NodeVisuals`의 `canMove`·`active`, 현재 노드 제외, 화면에 보이는 노드)를 돌려주고 `TutorialFlowLogic.FrameMoveTargets`가 각 노드의 `Ready` 고리(없으면 노드) 둘레에 `TUTORIAL_HIGHLIGHT_PADDING`만큼 띄운 테두리를 그리되 지도 창(`MapPanel/GraphClip`) 밖으로 나간 부분은 자른다. 테두리는 강조 막대 `Highlight*`를 처음 쓸 때 복제해 `MessagePanel` 아래에 두는 4막대 묶음이다(`MoveFrame`/`HideMoveFrames`). 지도가 아직 그려지지 않아 테두리 대상이 없으면 패널을 숨기고 기존 대상 재시도로 다시 확인한다. 2026-10-11부터 이 패널은 버튼 줄 윗변에 맞춰 아래로 야영하기 버튼(2026-10-11 이전 노드 기능 버튼)·식량 바를 덮으므로(이전에는 버튼 줄 위라 클릭할 노드를 가렸다) 지도는 그대로 누를 수 있으며, `MANUAL_PARTY_MOVED`(첫 이동)로 완료한다. 기준 대상은 2026-10-10부터 `MANUAL.NODE_ACTIONS`(`CommandPanel/Action1Button` 야영하기(2026-10-11 이전 노드 기능)와 `Action2Button` 전술행동의 합집합)이며, 이전에는 `MANUAL.JOURNAL` 탐험 기록 창 중앙이었다. 메시지 단계는 TARGET_CLICK과 함께 쓸 수 없다(카탈로그 검증). `TutorialStepData` title·body는 locale key이며 `OnboardingPresentationGateLogic:LocalizedOrRaw`로 해석한다. 화면 전환은 등록된 navigation action, 출정·업적 수령·스킬석 장착 같은 비동기 처리는 도메인 성공 신호(`DISPATCH_*`, `OBJECTIVE_CLAIMED:<id>`, `SKILL_STONE_EQUIPPED`)로만 완료한다. `targetKey=NONE`인 단계는 화면을 어둡게 하지 않는 숨은 단계다. `FINISH_FIRST_RUN`은 첫 탐험이 끝날 때까지 기다린다. 장착 뒤 `SKILL_SYNERGY`(대상·완료 방식 `CONFIRM`, 2026-10-11)는 전환이 idle이고 스킬 요청이 없을 때 화면 전체를 어둡게 하고 가운데 메시지 "각 스킬들은 여러 특성을 가졌으니 스킬들을 조합해 강력한 시너지 빌드를 만드세요! 이제 대원을 영입해 볼까요?"를 띄운다. 이 단계에서는 건너뛰기 대신 `TutorialRoot/MessagePanel/ConfirmButton`([확인], `ui.p2.common.tutorial.confirm`)을 보이고, 누르면 다음 단계 저장 → `SkillLoadoutUILogic:Close()`(열려 있으면) → `Navigate("OPEN_SCOUT")` 순으로 스카우트로 보낸다(이전의 자동 본부 복귀 `RETURN_HOME_AFTER_EQUIP`과 스카우트 버튼 단계 `VISIT_SCOUT`을 대체, 해당 저장은 이 단계에서 재개). 스카우트 첫 진입 필름을 닫은 뒤 `SEND_FIRST_SCOUT`(대상 `SCOUT.SLOT_1_ACTION`, 신호 `SCOUT_STARTED`)이 1번 슬롯의 스카우트 보내기를, 마지막 `FINISH_FIRST_SCOUT`(대상 `SCOUT.SLOT_1_INSTANT`, 신호 `SCOUT_RECRUITED`)이 첫 탐험 업적의 즉시완료권으로 즉시 완료를 안내한다(아이템 표시명과 맞추어 문구는 "시간가속기(즉시완료권)"으로 부른다, 문구 `ui.p2.common.tutorial.send_first_scout.*`·`finish_first_scout.*`). 마지막 `EXPLAIN_RECRUIT`(대상 `FILM:SCOUT:RECRUIT_INFO`)는 튜토리얼 패널을 숨기고, 영입 계약서가 SETTLED가 되면 도움말 필름 `SCOUT:RECRUIT_INFO`로 잠재력(`Info/Rating`)·고유 스킬(`Info/Unique`)·일반 스킬 5슬롯(`Info/General`)을 동시에 설명한다. 필름을 눌러 읽으면 `HelpOverlayLogic.Close`가 `HELP_READ:SCOUT:RECRUIT_INFO` 신호를 내고 흐름이 끝난다. 읽지 않고 닫힌 필름은 다시 열리며, 재접속 등으로 열린·대기 중인 영입 연출이 없으면 단계를 통과시킨다. 스카우트권 1장 확인창(`FacilityDialog/ScoutPanel/Confirm`)이 열려 있으면 두 대상 모두 그 [예] 버튼을 가리킨다. `TutorialFlowLogic.IsScoutLessonDone`은 1번 슬롯이 이미 스카우트 중이거나 시작 버튼이 비활성(티켓 없음)이면 보내기 단계를, 슬롯이 스카우트 중이 아니거나 즉시완료 버튼이 비활성이면 완료 단계를 건너뛴다. 완료 안내는 2026-10-11부터 영입 계약서 위에 뜨지 않는다. `TutorialFlowLogic.UpdateClosingGuidance`가 영입 연출이 닫히고(`RecruitRevealUILogic:IsOpen()` false, 대기 중 연출 포함) 화면이 안정되며 첫 진입 필름·도움말·전환이 없고 `HelpOverlayLogic.FilmState(현재 화면)`가 `READY`(공지·레벨업 팝업·덮개 없음)이며 그 화면의 ? 버튼(`NativeButtonPath` 또는 공용 `HelpButton`)이 보일 때, 그 버튼을 구멍으로 둔 dimmer·금색 테두리와 확인 패널(제목 `ui.p2.common.tutorial.complete.title` "튜토리얼 완료", 본문 `ui.p2.common.tutorial.complete` "지금까지 보신 설명은 언제나 좌측 상단 도움말 버튼을 클릭해 확인하실 수 있습니다.\n대원들과 함께 최고의 원정대를 만들어 보세요!", [확인])을 띄운다. 공용 ? 버튼은 튜토리얼이 보이는 동안 숨지만 이 안내 동안은 `OnboardingPresentationGateLogic.HelpButtonSpotlight`로 남긴다(대기 중인 안내는 갱신마다 이 값을 직접 켠다. 안내가 뜨는 순간 자기 대상인 ? 버튼이 숨어 안내가 깜빡이며 사라지지 않게 하기 위함). `FitClosingMessage`는 마지막 줄이 본문 폭에 한 줄로 들어갈 때까지 글자 크기를 1씩 줄이고(최소 14) 본문·패널 높이를 늘리며, 끝나면 `RestoreMessageLayout`이 원래 크기로 돌린다. [확인] 또는 테두리 안의 ? 버튼을 눌러 도움말을 열면 끝난다(`DE-TUTORIAL CLOSING_DONE`). 안내 대기 상태는 이번 세션에만 있어 저장 형식이 바뀌지 않으며, 이미 완료 저장된 계정은 다시 보지 않고, `EXPLAIN_RECRUIT`에 저장된 채 재접속하면 단계 통과 뒤 한 번 본다. `OBJECTIVES.CLAIM:<id>`·`MANAGEMENT.CARD:<characterId>`·`LOADOUT.STONE:<skillId>` 대상은 각각 `QuestAchievementUILogic.FindClaimButton`, `MaintenanceDetailLayoutLogic.FindCardEntity`, `SkillLoadoutUILogic.FindStoneButton`(필요 시 페이지 이동)이 보이는 엔티티를 돌려준다. 스킬 장착 단계가 `SkillLoadoutUI`(GroupOrder 39) 위에 보이도록 `TutorialGroup`은 GroupOrder 40이다. 첫 진입 카드가 열려 있거나 열릴 예정, 도움말 오버레이·로딩 일러스트·전환이 보이는 동안 안내를 숨긴다. 정상 완료 시 위 완료 안내를 한 번 띄운다(공용 공지 팝업은 더 이상 쓰지 않는다). navigation 완료 직후에는 다음 단계의 화면 소유권과 semantic target을 0.2초마다 다시 확인한다. 따라서 스카우트 결과에서 본부로 복귀할 때처럼 화면 root나 스카우트 슬롯·던전 목록이 늦게 준비되어도 현재 단계를 넘기지 않은 채 안내가 즉시 이어진다. 과거 저장 단계 `SELECT_SQUAD`는 `SELECT_DUNGEON`, `START_MANUAL`은 `CONFIRM_MEMBERS`, 처음에 있던 `OPEN_SCOUT`·`RETURN_HOME`과 폐지된 `START_SCOUT_1`·`INSTANT_SCOUT_1`·`DISMISS_SCOUT_1`은 `ENTER_EXPEDITION`으로 재개한다. 대상과 모든 부모의 활성·가시성을 확인하고 전환 중에는 안내를 숨긴다. 대상 영역을 0.1초마다 다시 재어 강조 영역을 갱신한다. 2026-10-09부터 도움말 필름과 같은 변환 사슬 계산(`HelpOverlayLogic.LocalRect`)으로 재므로, 화면이 첫 방문 때 다시 앵커한 버튼도 이동 전 위치를 가리키지 않는다. 오버레이 루트는 표시할 때마다 `UIViewportLayoutLogic.CoverScreen`으로 실제 화면 전체에 맞춘다(모바일에서 `TutorialGroup` 루트는 안전 영역뿐이라 노치·홈 바 띠가 어두워지지 않고 눌리던 문제). 메시지 패널은 강조 영역의 아래 → 위 → 옆 순서로 놓되 안전 영역(`TutorialFlowLogic.SafeRect`) 안에 맞춘다. 2026-10-10부터 MESSAGE 단계 패널은 대상 바로 위(자리가 없으면 대상 위)에, 업적 수령 단계(`OBJECTIVES.CLAIM:`)는 업적 행 전체 위에 놓아 업적 이름을 가리지 않는다. `DISPATCH.MEMBER_LIST` 강조 영역은 늘어난 뷰포트 대신 보이는 대원 카드(`MemberScroll` RecycleScrollView ViewPort의 `Item<n>`)의 합집합으로 잰다(`TutorialFlowLogic.MeasureTarget`). 10초 대상 대기는 진단 기준이며 자동 건너뛰기 조건이 아니다.

본부 HUD의 generic tutorial `Load`가 최신 단계 저장과 경쟁하면 같은 `grantGeneration`의 낮은 단계나 terminal 상태를 되돌리는 snapshot을 적용하지 않고 `DE-TUTORIAL LOAD_STALE_IGNORED`를 남긴다. 전체 흐름을 다시 시험할 때는 Maker·라이브 모두 운영자 메뉴의 계정 초기화에서 TUTORIAL 범위를 고른다. 캐릭터·재화·다른 진행은 지우지 않고 `tutorialState`(지급 세대 증가·확인한 첫 진입 카드 포함)를 초기화하며, 다음 접속의 계정 스냅샷이 새 상태를 적용한다. 첫 탐험 업적은 PROGRESS·CURRENCY·INVENTORY·ROSTER 범위까지 함께 초기화할 때만 다시 열린다(2026-10-10 Maker 전용 `tutorialreset` 명령은 폐기했다). 온보딩 자체는 이용권을 지급하지 않는다.

신규 계정은 환영 안내인 대화를 자동 재생하지 않고 기존 튜토리얼로 바로 진행한다. `DungeonDialogUILogic.QueueFirstLoginIntro`는 저장된 `Resources.introPending` 값과 무관하게 자동 대기와 튜토리얼 차단을 해제한다. 해당 저장 필드는 호환성을 위해 유지하며 자동 대화 때문에 추가 저장하지 않는다. 메인 `GuideButton`은 없다. 운영자 콘솔의 Maker 전용 `intro`(별칭 `intro.play`, `introreset`)는 명시적인 점검용 재생만 지원하며 튜토리얼 진행·지급 세대·캐릭터를 초기화하지 않는다.


알림 표시는 숫자 카운트 없는 주황색 점이다. 기본 배지는 `patch_notification_badges.cjs`의 14×14 PolygonGUI 원이며, 본부는 `patch_home_blue_soft_volume.cjs`가 기존 `NotificationBadge` 엔티티의 PolygonGUI를 끄고 28.6×28.6 `ThemeDot` 이미지 자식을 붙인다. 부모 점은 버튼 우상단 (-14, -12)에 배치하고 이벤트 아이콘에도 같은 자식·UUID 바인딩을 적용한다. 이벤트·공지의 새 ID 또는 내용·일정 변경 시 켜지고, 게시판 목록을 성공적으로 표시하면 해당 행을 접속 중 메모리에서 확인 처리한다. 열린 게시판의 새 행은 서버 캐시 push로 갱신하며 추가 조회·저장을 하지 않는다. 우편 배지는 기존 배송·수령·철회 저장이 확인된 후 cached 미수령 건수 push로 갱신한다. 두 경로의 revision은 이전 응답이 최신 점을 지우지 않도록 보호한다.
표시 대상은 관리·탐험·우편함·시즌·목표 5개이며, 시장 결과 우편은 우편함 점에 합산한다.

1. UIBuilder validate와 write를 통과한다.
2. Maker refresh 뒤 build error를 확인한다.
3. 최초 운영실부터 모든 메뉴를 실제 입력으로 왕복한다.
4. 3소대 현황, 편성 저장, 던전·방식 선택을 스크린샷으로 확인한다.
5. 노드 간선, 현재 위치, 발견 아이콘과 대원 이동을 확인한다.
6. 미니게임 drag와 전투 복귀 버튼을 실제 입력으로 확인한다.
7. runtime 오류와 겹침·잘림·저대비 문구를 수정한 뒤 반복한다.
8. 마지막에는 Maker를 Edit mode로 종료한다.


본부 배경 복귀: 스카우트·우편함·임무·이벤트·설정·원정대 프로필과 정비하기(대원 상세·외형 포함)·창고·상점, 그리고 모든 M 창(`UIScreenDismissCatalogLogic`에서 자기 루트 안에 size M 행을 가진 화면)은 본부에서 열 때 본부 루트를 켠 채 입력만 막아 아래에 둔다(`ProductHomeUnderlay`). 닫기는 OPEN_PRODUCT_HOME에서 RestoreProductHomeUnderlay를 우선 호출한다. 본부 루트의 Enable·투명도·배율을 건드리지 않고 전면 창만 숨긴 뒤 본부 입력을 복구한다. State가 입력 소유권을 복원한 뒤 Coordinator가 HeadquartersUILogic.Open("HOME")으로 새 조회 방문을 시작한다. 전면 창의 숨김은 FADE_OUT 완료 후 전환 모듈이 소유한다. 뒤로가기(`RESTORE_L_HISTORY`)의 목적지가 `PRODUCT_HOME:HOME`인 경우도 같은 지연 복귀를 쓰므로, 본부 갱신은 전면 창 퇴장이 끝난 뒤 실행된다.

M 창 배경 막(2026-10-03): M 창은 열기 직전 화면 위에 반투명한 검은 막(Dim)을 깔고 그 위에 뜬다. 본부가 아닌 화면에서 열어도 같다. `UIScreenStateLogic.OpenExclusive`는 대상이 M 창이면 직전 MODAL 화면 루트를 `ModalUnderlayRoot`로 켜 둔 채 입력만 막는다(`ResolveModalUnderlayPath`). 예: 탐험하기→자동 탐험, 정비→마법각인·스킬 선택·은퇴·원정대 프로필, 운영실→명령 콘솔·문의함, 자동 재생→자동 정산. M→M 이동과 같은 M 재진입은 첫 underlay를 이어받는다. 수동 탐험 위 보상 팝업에서 연 M 창은 탐험 맵을 이어받는다. 이전에는 본부(`ProductHomeUnderlay`) 외 화면을 모두 숨겨 막 아래에 불투명한 공통 배경(`CommonBackgroundUI`)만 남았고, 반투명 막이 불투명 화면처럼 보였다. 새 M 그룹은 실제 sibling 순서에서 underlay 그룹 바로 위로 올린다. 전환 모듈은 underlay를 퇴장 페이드하지 않는다. 닫기가 그 화면으로 돌아가면 다시 숨기거나 진입 연출을 하지 않고 M 창만 퇴장시킨다. 다른 화면으로 가거나 본부 복귀·`ForceBase`를 하면 underlay를 해제하고 입력 상태를 복원한다. BASE 화면(노드·결과)은 underlay로 남기지 않는다.
M 창 막 표준: 복원한 전체 Dim은 공통 Dim sprite(`2860136c06ab075439721c027de365af`)를 Sliced·FillCenter로 쓰고 따뜻한 검정 (0.09, 0.07, 0.05) 알파 0.84를 쓴다. 이 값은 M 15종 중 우편함·이벤트·임무·설정·문의·원정대 프로필·운영 콘솔 7종이 쓰는 값이다. 창 바깥 4분할 `DismissOutside*`는 생성기 값인 검정 0.65를 쓴다. 정비 `DetailDim`·`WarehousePickerDim`, 시설 `FacilityDialog/Dim`·`ScoutRevealOverlay`·도움말 카드 바깥 막, 마법각인 `ScrollPickerPopup`·`ChaosChoicePopup`, 운영실 확인 팝업 바깥 막은 블루 소프트 버튼 이미지(`button-secondary`, 알파 1)로 칠해져 있어 불투명했다. 이를 막으로 복원했다(`patch_modal_dim_films.cjs`). 프로젝트 UIBuilder의 write 정책(`lib/ui_modal_film_policy.cjs`)이 등록 dim과 `*Dim`/`Dimmer` 엔티티에 블루 소프트 스킨이 다시 칠해지면 매 저장마다 막으로 되돌린다. UI QA의 `TRANSLUCENT_BUTTON`은 dismiss 카탈로그에 dim으로 등록된 팝업 루트를 예외로 둔다. 이름이 `Dim`으로 끝나지 않아 정책이 보지 못하는 팝업 루트는 `patch_popup_root_films.cjs`가 따로 막으로 되돌린다(2026-10-03 UI 투어). 대상은 마법각인 `InheritanceDialog`, 상점 `StarterWeaponDialog`, 변이 난이도 편집 `Dimmer`다. 마지막 것은 화면 루트 자체가 불투명 `panel-content`였고 Dimmer가 알파 0.24라 창이 회색 판 위에 떠 있었다. 루트는 투명으로, Dimmer는 M 창 막으로 바꿨다. 승급 성격 팝업 루트(`PromotionPersonalityPopup`)와 시설 `ScoutRevealOverlay` 카드는 각각 `build_promotion_personality_popup.cjs`(막)·`build_facility_management_ui.cjs`(`panel-window` 카드)에서 복원한다.

본부 진입 예열(`HeadquartersLifecycleSupportLogic.ScheduleEntryWarmup`)은 이미 예열한 로스터 응답(`CachedSnapshotJson`)이면 다시 디코드·아바타 선로드를 하지 않는다. 정비 화면이 같은 응답을 디코드해 두었으면 그 결과를 재사용한다. 원정 개요 선조회(`entry-warm-*`)는 세션에서 원정 개요를 아직 한 번도 읽지 않았을 때만 보내고, 이후 복귀에서는 `DE-OPT HOME_ENTRY_WARM_SKIPPED reason=DISPATCH_ALREADY_READ`를 남긴다. 원정 진입 자체는 캐시가 오래되면 다시 조회한다.


스카우트 조회 성능: RequestGetLifecycle의 scoutOnly 요청은 기존 인증·작업 완료 갱신 경로를 유지하고 BuildScoutJson으로 lifecycle·facilityRules와 스카우트 티켓 2종 및 시설 강화 재료 잔액(`low_ore`, `high_ore`, `rare_resource`)을 반환한다. 시설 강화 메소 비용은 스냅샷의 `gold`와 비교한다. 전체 로스터·인벤토리·정적 콘텐츠를 조회 응답에 포함하지 않는다. UI는 scoutOnly 응답에서 영입 슬롯·확률·성장 선호·업그레이드 비용과 잔액을 갱신하며, 치료소 ALL 전환은 대원 기본 정보를 포함한 시설 조회를 다시 요청하고 뒤늦은 scoutOnly 응답을 무시한다. 보상 수령 등 변경 응답은 기존 전체 스냅샷 계약을 유지한다.

### 화면 진입 데이터·외형 로딩 범위

- 본부 재화 HUD는 GetResourceHud로 gold·energy·wallet과 원정대 헤더 DTO인 expedition을 조회한다.
- 마법 각인은 GetEngravingData로 메소·장비/재료 인벤토리·각인에 필요한 skillRules를 조회하며 이전 전체 스냅샷의 유효성에 의존하지 않는다. 각 방문은 별도 요청 세션을 가지며 operation/actionId가 일치하는 응답을 한 번만 소비한다. 화면을 닫거나 다른 화면으로 이동하면 세션·선택 목록·그리드 이벤트·하위 팝업을 정리해 이전 방문의 응답이 현재 화면을 갱신하지 못하게 한다.
- 치료소 조회(`BuildFacilityJson`)는 시설/작업·지갑·선택용 대원의 기본 정보를 반환하며, 병상 환자와 부상 대원 선택 그리드에 필요한 `renderAppearance`만 추가로 조합한다. 전투 스탯 계산과 전체 장비 목록 반환은 수행하지 않는다. 스카우트는 기존 scoutOnly 응답을 유지한다.
- 탐험 첫 진입은 GetDispatchData(DISPATCH_OVERVIEW)로 던전·소대·진행 상태와 현재 소대 대원만 준비한다. 본부 HOME 진입 0.35초 뒤 해당 개요를 미리 조회하며, RequestCachedDispatch가 개요/대원 범위별 응답을 요청 시작부터 5초 이내에 재사용한다. 같은 범위의 진행 중 요청은 공유하고 응답은 각 방문의 요청 ID로 전달한다. 도메인 세대 변경·명시적 무효화·세션 종료 시 캐시를 폐기하며 적중으로 유효 시간을 연장하지 않는다. 던전 선택 완료 후 DISPATCH_MEMBERS에서 전체 후보·장비 정보를 받는다. 각 응답은 현재 요청 ID와 개요/대원 범위가 모두 일치해야 한다.
- HOME은 이미 받은 스냅샷에서 정비의 선택 대원·ID순 첫 4명·현재 소대 3명의 외형을 중복 제거해 최대 8명까지 미리 준비한다. 탐험 기본 배경도 한 번 사전 로딩하며 던전별 배경·보이지 않는 탭·목록 전체는 이 단계에서 준비하지 않는다. HOME을 먼저 떠나면 예약 작업을 취소한다.
- 정비와 캐릭터 상세는 데이터 렌더를 전체 외형 사전 로딩으로 막지 않는다. 선택 미리보기는 개별 로더를 사용하며, 정비·탐험 상세는 실제 적용 외형이 같으면 재적용·추가 settle 대기를 생략한다. 정비는 같은 스냅샷·선택의 로스터와 캐릭터 화면을 재사용하고, 변경된 응답이나 언어 변경 때 갱신한다.
- 탐험 대원은 초기 로딩에서 준비한 첫 카드 풀의 외형을 재사용한다. 진입 후 갱신되는 탐험 대원·리그 후보·소대 편성은 표시 중인 카드와 선택 미리보기에 ApplyVisible로 외형을 적용한다. 목록 밖 카드와 다음 페이지는 표시 시점에 준비하며, 이미 적용된 동일 외형은 화면 재진입 후에도 재사용한다. 서로 겹친 프리로드는 RUID별 진행 중 요청을 공유한다. 화면 이탈 시 오래된 콜백의 UI 갱신은 막되 완료된 리소스 캐시는 유지하고, 월드 세션 종료 때 해제한다.
- 우편함은 선택한 우편 분류, 이적시장은 조회 목록, 상점은 상품·구매 조건, 목표·이벤트·원정대 프로필은 각 기능의 기존 전용 조회를 사용한다. 전투 리플레이의 출전 인원 사전 로딩은 전투 시작에 필요한 데이터이므로 유지한다.

### 참고용 UI 하이라키 분류

`ui/` 아래에는 별도 `Reference.directory` 폴더 항목을 두지 않는다. 이전 빈 폴더 메타데이터는 Maker의 Mislocated Entries에 표시되어 제거했다. 참고 UI는 `ui/ReferenceUI.ui` 하나에 보관하며 하이라키에서는 `/ui/ReferenceUI` 아래 6개 컨테이너로 분류한다. WoodReference 5종과 미사용 기본 HUD의 기존 엔티티 516개를 보존하고, 중첩 UIGroup은 제거하여 최상위 ReferenceUI만 UIGroup을 가진다. 중복 슬롯 이름에는 번호를 붙여 각 슬롯과 자식이 보존되도록 했다.

- `DefaultGroup`
- `WoodReferenceButtonGroup`
- `WoodReferenceDefaultGroup`
- `WoodReferenceHUDGroup`
- `WoodReferencePopupGroup`
- `WoodReferenceToastGroup`

ReferenceUI는 DefaultShow=false이고 각 분류 컨테이너도 기본 비활성이다. Maker 편집 모드에서 원하는 컨테이너를 활성화하여 확인한다. 플레이 시작 시 HideLegacyControls가 ReferenceUI 전체를 숨긴다. 병합 과정에서 엔티티 UUID를 새로 발급하고 내부 참조를 재연결했으며, LocalizedUIBindingData의 참고 UI 번역 경로 46개도 `/ui/ReferenceUI/...`로 갱신했다.

### 차원결정 아이콘 (2026-10-01)

재화 아이콘/명칭 공통 계약: 기본 재화는 `메소`(`Meso`)로 표시하며 내부 `gold` ID와 저장 구조는 유지한다. 원정대 토큰은 상점 상단의 `cdb33c8958134b088627c56ba0731bbd`, 메소는 본부 상단의 `af1d69e034b449bfb12a736c42bb9c72`를 성장 아이템 표와 게임카탈로그 아이템 탭에서도 공유한다. `gold` EXACT 표시 행과 전용 설명을 등록해 기본 물음표로 표시하지 않는다. 두 그룹 D3vBO 업로드 원본을 ItemIcons manifest에 연결해 카탈로그의 오프라인 캐시도 같은 이미지를 사용한다. 재화 잔액·가격·지급 규칙은 이미지/명칭 변경과 독립적이다.

- 기존 정면 디자인의 색감·금색 테두리·중앙 장식을 유지하고 왼쪽으로 살짝 기울인 26번 샘플 `SourceAssets/t/26_tilt_mild.png`를 사용한다. 적용 원본은 `SourceAssets/UI/Shop/DimensionCrystal/dimension-crystal-icon-26.png`이며 정면 비교용 `dimension-crystal-icon.png`는 보존한다.
- 그룹 `D3vBO` 리소스 저장소의 공용 아이콘 RUID는 `993f0fd20a95418aae6b9bf894307dc2`이다. `GrowthItemCatalogData.csv`의 `dimension_crystal`, `LeagueRewardChestData`, `PresentationAssetData`·`PresentationAssetVariantData`의 `UI.REWARD_ITEM.DIMENSION_CRYSTAL`을 같은 RUID에 맞춘다. 본부 상단·상점 충전 상품 카드·구매 확인·보상 아이콘이 공유한다.
- 본부 상단은 차원결정 명칭 없이 38×38 아이콘과 보유량을 표시하며 각 재화의 수량 칸은 독립적으로 배치한다.
- 상점 가격은 32×32 재화 아이콘과 수량으로 표시한다(2026-10-06). 상품 카드 가격칸(`PriceBoxN/CurrencyIcon`)은 아이콘+가격 묶음을 칸 가운데에 두고, 구매 확인창은 가격 행(`PriceIcon`)에 총액과 2개 이상일 때 `(단가 × 수량)`, 잔액 행(`PayBalanceIcon`)에 `보유 현재 → 구매 후`를 표시한다. 유료 차원결정은 차원결정 아이콘을 함께 쓰고, 유료분 전용 여부는 상품 설명이 안내한다. 차원결정 충전 6개 상품의 월드코인 가격은 주황색 W 코인 아이콘을 왼쪽에 붙이며 `월드코인` 명칭과 가격을 함께 유지한다. 월드코인 이미지는 `PresentationAssetData`의 `UI.CURRENCY.WORLD_COIN`(D3vBO 그룹 RUID `0335f12a189a45e49da9e71130beac06`), 다른 재화는 `GrowthItemCatalogLogic.ItemIconRuid`의 `dimension_crystal`·`expedition_token`을 사용한다. 판매 준비 중·구매 불가 문구는 아이콘 없이 글자로 표시한다. `ShopUILogic.ApplyCurrencyAmount`가 배치하고 엔티티는 `patch_shop_currency_icons.cjs`가 추가한다.
- 상품 카드 내용 여백(2026-10-06): 아이콘 테두리·아이콘, 상품 이름·설명과 충전 보너스 배지는 기존보다16 UI 픽셀 아래에 둔다. 카드 상단 기준 IconFrame은36px, 상품명은32px, 설명은86px이며 설명칸은56px 높이로 두 줄을 표시하고 가격칸 위에서 끝난다. 배지는92px에 놓는다. 카드 크기680×200·가격칸의 상단144px 위치는 유지하며 `patch_shop_market_layout_v2.cjs`가 이 배치를 작성한다.

- `SourceAssets/UI/Shop/DimensionCrystal/manifest.json`에 선택 샘플·적용 원본·등록 그룹·RUID를 기록한다. 본부와 상점의 편집 미리보기는 UIBuilder로 같은 RUID를 사용하며, 본부 테마 재적용 빌더도 이 manifest를 참조한다.

- 재화 보유량·가격·보상 수량은 이미지 교체와 독립적으로 유지한다.
- 26번 교체 검증: Maker에서 새 이미지 로드에 성공했으며, `OPEN_PRODUCT_HOME`·`OPEN_SHOP`의 전환 완료와 화면 소유권을 확인한 뒤 본부·상점 렌더러가 공용 카탈로그의 `993f0fd20a95418aae6b9bf894307dc2`를 사용하는 것을 로그로 확인했다. 아이콘 매핑 검사와 로컬 카탈로그 빌드도 통과했다.

### 본부 재화 아이콘 정렬 및 에너지 이미지 (2026-09-08)

- 차원결정 아이콘의 UITransform 피벗을 `(0.5, 0.5)`로 명시해 보유량과 동일한 세로 중심 `y=-50`에 맞춘다.
- 에너지 아이콘은 금빛 결정 번개 형태의 투명 PNG로 교체한다. 원본은 `SourceAssets/UI/Common/Currency/energy-icon.png`, Maker Import Image RUID는 `46964fa55d514bc0a76cec36bacfa6f7`이며 본부에서 38×38로 비율을 유지해 표시한다.


통합 창고의 장비/창고 가상 셀·선택 표시·버튼 연결·예약 모션은 `ExpeditionMaintenanceGridPresenterLogic`이 소유한다. 화면은 DTO와 선택 콜백으로 연결하고 `ResetSession()`에서 그리드 수명을 끝낸다. 모달 경로와 세션 정리 콜백은 `UIScreenRegistryLogic`의 같은 항목에 등록하며 화면 진입은 계속 `Navigate` 경로만 사용한다.

월정액 결산은 하단 기본 메소 확정 뒤 작은 `x1.5` 표시와 0.85초 추가 카운트업을 재생하고 기존 상단 메소 HUD 비행 연출을 이어간다. 월정액 구매는 상점 PACKAGE 탭에서 유료 차원결정으로 처리한다. 본부 화면(`HeadquartersUI/.../CrystalHoverArea` → `CrystalTooltip`)과 상점 헤더(`ShopUI/.../CrystalChip/HoverArea` → `HeaderBar/CrystalTooltip`)의 차원결정 아이콘은 마우스 진입 시 아래쪽 툴팁에 유료/무료 보유량을 보이고, 이탈 시 숨긴다. 터치 환경은 누를 때마다 토글한다(`DimensionCrystalTooltipPresenterLogic`).

운영 관리 화면 `OperationsAdminUI/.../ActionPage/CrystalGrade`는 "차원결정 구분 [유료] [무료]" 체크 한 쌍이다(서로 배타, 표시는 `Box/Mark`). 차원결정 회수 초안, 차원결정이 든 개인 보상 템플릿, 대량 우편 편집 화면에서만 보이고 검토 화면에서는 숨긴다. 체크 전 검토를 누르면 "먼저 체크하세요" 문구로 막고, 체크를 바꾸면 기존 서버 검토는 무효가 된다(`OperatorWorkspaceUILogic.ChooseCrystalGrade`).

운영 관리 계정 표(`ACCOUNTS`, `ACCOUNT_OVERVIEW`)의 각 행은 계정코드 칸 위에 186×56 `CodeCopy` 칩(코드 + `복사` 배지, 88 높이 투명 터치 영역)을 겹쳐 둔다. 칩은 `RowTemplate`의 자식 버튼이라 런타임 복제 행이 그대로 물려받고, 누르면 행 클릭(상세 진입) 대신 `SelectAccountCode`가 칩 자리에 ProfileCode가 든 입력란(`CodeCopy/Field`)을 띄워 포커스하고 하단 상태줄에 Ctrl+C 안내(`ui.p2.admin2.workspace.code_copy_hint`)를 표시한다. MSW에 클립보드 API가 없어 복사 자체는 운영자의 Ctrl+C로 한다. 입력 종료 시 입력란을 닫고, 다른 표(캐릭터·장비 등)에서는 칩을 숨긴다. 빌더는 `tools/msw/builders/patch_operator_code_copy.cjs`(운영 화면 체인 `patch_operations_admin_ui.cjs`에 포함).


### QuestAchievementUI 팝업 예외 (2026-09-10)
기존 L형 전체 화면 확대 규칙에서 `QuestAchievementUI`를 제외한다. 내부 디자인 좌표는 1480×800을 유지하되 현재 표시 크기는 M등급 1720×900, 중심 (0, 0)이다. `build_objectives_ui.cjs`가 재생성 후 `patchMissionWindow()`로 M 크기를 적용한다. 본부에서 열면 본부를 뒤에 유지하고 임무 창만 입력을 받는다. 상단 일일임무/업적 탭, 왼쪽 304×550 요약, 오른쪽 1080×550 재활용 스크롤 목록, 하단 상태/모두 받기로 구성한다. 임무·업적 행 게이지는 현재 행 레이아웃에서 380×16px이며 어두운 바탕 안에 2px 여백을 둔 단색 민트 채움을 표시한다. `QuestAchievementUILogic.UpdateProgressBar`가 실제 바탕 폭에서 여백을 빼고 현재값/목표값 비율로 채움 폭을 갱신한다. 바탕과 채움은 PixelGUIRendererComponent의 불투명 1×1 단색 픽셀을 사각형으로 늘려 그리며 스프라이트 렌더러는 비활성화한다. 0%는 채움을 숨기고 100%는 내부 오른쪽 끝까지 채운다. 물결 모양 로딩 이미지는 사용하지 않는다. 기본 생성기와 테마 패치는 `objective_progress_bar.cjs`를 공유하며 기본 540px 폭도 같은 비율을 유지한다. 기존 `Detail/ProgressBar`와 분리 상세 패널은 사용하지 않는다. 보상 버튼을 누르면 공용 안내 팝업으로 미리보기한다.

임무창 제목바는 장식 없는 header-blue 리소스를 사용한다. 이미지에 포함된 단풍잎 3개가 있는 header-window-soft-blue를 이 화면에는 사용하지 않으며 별도 ThemeLeaf 자식도 제거한다. objective_header.cjs가 프로젝트 UIBuilder 저장 시 재적용해 재생성 후 장식이 돌아오지 않게 한다.

행의 Description은 제목 아래 설명을, Progress는 그 아래 게이지 오른쪽의 110×24px 영역에 현재값/목표값을 표시한다. objective_progress_bar.cjs는 레이아웃이 정한 게이지 앵커·피벗과 진행 수치 위치를 보존하며, 설명 위치로 수치를 옮기지 않는다.

임무·업적 목록의 행 보상과 활동 점수 구간 보상은 메소 수량만 숨기며 다른 아이템 수량은 유지한다. ListRewardEntries는 목록용 수량 문구만 비우고 지급량을 보존한다. 일반 보상 미리보기는 임무 제목 아래 아이콘×수량을 두 열로 표시하며 메소 수량도 포함한다. 아이템명을 나열하지 않고, NoticeQueuePolicyLogic.rewardPreview가 FIFO 품목을 보존하며 NoticePopupLogic은 PopupPanel/RewardPreview/RowTemplate을 품목마다 복제한다. 다음 안내·닫기·종료 시 복제본을 정리한다. 선택형 보상의 미수령 버튼은 기존 후보 순환을 유지한다.

첫 탐험 업적 `ACH_FIRST_NORMAL_ESCAPE`는 2026-10-02부터 고정 보상(스킬석 `작열 핵탄` 1개·메소 1,000·원정대 토큰 100개, 2026-10-10부터 즉시완료권 `promotion_speed_ticket_free` 1장 추가)이므로 일반 업적처럼 Claim 버튼은 `ClaimObjective`를 보내고 `모두 받기` 수량에도 포함된다. 선택형 보상 UI(Reward 버튼 순환·`ClaimObjectiveChoice`)는 데이터에 후보가 있는 업적에만 쓰인다. 개별 수령이 성공하면 `QuestAchievementUILogic`이 `TUTORIAL/SIGNAL OBJECTIVE_CLAIMED:<objectiveId>`를 발행한다. 별도 첫 탈출 팝업은 열지 않는다.

버튼 상태 표시(2026-10-05 개정): 임무·업적 행과 구간 보상 버튼은 `ApplyStateLook`이 세 가지로 구분한다. 받을 것이 있는 `받기`는 노란 강조 파츠(`UI.BLUE_BUTTON_SAFE.ACCENT`)에 남색 글자, `진행 중`·`미달성`은 반투명 연청색(0.78, 0.83, 0.9, 0.55) 바탕에 회청색 글자, 받은 뒤의 `완료`(일일임무)·`수령 완료`는 바탕 없이 초록 글자 도장으로 표시한다(이전에는 진행 중과 완료가 같은 흐린 칩이라 구분되지 않았다). 수령할 것이 없는 `모두 받기 (0)`은 `ApplyActionLook`이 흐린 칩으로 바꾼다. 보상 아이콘 간격은 `UIPresentationRuleData`의 `OBJECTIVE_REWARD_ICON_SPACING`(행 64)·`OBJECTIVE_MILESTONE_ICON_SPACING`(구간 50)·`OBJECTIVE_MILESTONE_ICON_ORIGIN_X`(30)를 읽는다.

### 수동 탐험 하단 기록과 흔적 표시

흔적 수명은 공용 elapsedTicks 기준으로 기본 30틱, 최저 20틱(테마 보정 전), 전투·비상 탈출 +20틱, 채집·고갈·숲 +10틱이다. 선명/흐릿은 0~20틱/21틱 이상이며 정확한 나이는 “틱 전”을 쓴다. REMOVE_TRACE는 현재 노드와 연결된 자기 통과 구간의 양 끝 보관 기록만 삭제한다. 새 기록은 ageTicks를 쓰며 구형 과거 기록의 turn 표현은 보존한다.

조우 선택 중의 지도 입력 잠금은 정상 상태입니다. `ManualExplorationRequestPollSupportLogic.SupportPoll`의 유휴 잠금 복구는 SQUAD pendingEncounter 및 실시간 자동 관전 JobId가 있는 동안 실행하지 않습니다. 그 밖의 요청·팝업이 없는 실제 잔여 잠금 복구는 유지합니다. 상대 발자국은 노드 영역 밖의 공개 간선에만 표시하며 간선 띠는 방향별 최대 32개로 제한합니다. 감지에 성공한 모든 통과 흔적은 추가 감각 조건 없이 실제 이동 순서대로 공개 간선 중심선 위의 빨간 발자국을 회전합니다. 방향은 이미지로만 전달하며 기록·툴팁에 노드 화살표나 방향 미상 문구를 넣지 않습니다. 원본의 순서가 없는 구형 구간은 방향을 추정해 그리지 않습니다. 노드 옆 발자국 이미지는 항상 숨기며 부상 핏방울은 유지합니다. 최초 발견 반짝임은 간선의 첫 발자국에서만 33×33 크기로 표시합니다. 회색 띠는 내 최근 이동 방향을 우선하고 설명에는 양측 기록을 보존합니다. 첫 문장의 내/상대·선명/흐릿/시기 미상 구분은 서버가 공개한 freshness만 사용합니다.

발자국 표식은 원래 노드·방향 키로 재사용하되 복제 엔티티 이름은 `Footprint_<순번>`으로 발급한다. `EDGE_N27:N28_1`처럼 콜론이 들어 있는 내부 경로 키를 복제 이름으로 사용하지 않는다. 이름 순번은 화면 세션 초기화 이후에도 증가하여 삭제 대기 표식과 충돌하지 않는다.

`ManualExplorationUI/ScreenRoot/Window/Journal`은 지도 아래 (24,820 / 1416×236) 영역에 `탐험 기록 - 던전명` 제목과 최신순이 아래인 탐험 기록을 제공합니다. 164px 뷰포트에서 행 높이 32px·간격 1px로 약 5행을 표시합니다. 일반 행동 기록은 한 행으로 표시하고, 흔적 기록은 묶음 안내와 각 흔적의 번호·시기·허용된 당시 상태를 여러 행으로 펼칩니다. 방향은 간선 발자국 이미지로만 표시합니다. 흔적 문장은 네이티브 텍스트 폭을 측정해 줄을 나누므로 뒤쪽 설명을 말줄임으로 버리지 않습니다. 지도 상단의 기존 `ThemeBadge`는 숨깁니다. 식량 게이지는 지도 하단의 행동 버튼 아래, 기동력 chip은 왼쪽 소대 카드 위, 폐쇄 틱 chip은 오른쪽 노드 정보 안, `Window/AbandonButton`은 좌측 최상단에 배치합니다. `GridViewComponent`로 보이는 행만 재사용하며 위쪽 기록을 읽을 때 새 이벤트가 와도 스크롤 위치를 유지합니다. `최신 기록` 버튼으로 아래로 복귀할 수 있습니다. `ExplorationJournalPresenterLogic`은 공개된 `explorationJournal`과 `knownFootprints`만 소비합니다. 발자국은 별도 `FootprintLayer`에서 지도 카메라와 함께 이동하며, 부상 정보를 위한 노드 배지와 발견한 간선의 반복 발자국 띠를 재사용합니다. 구간 없는 흔적은 발자국 그림을 생략하고 탐험 기록에 보존합니다. 발자국은 투명 여백을 포함한 33×33 캔버스이며 실제 그림이 받침의 약 80%를 채우도록 표시합니다. 발자국은 간선 중심선 위에 겹쳐 표시합니다. 각 발자국 뒤에는 24×32 남색 반투명 받침(알파 0.24)을 둡니다. 받침은 FootprintLayer/BackdropLayer에 모아 모든 발자국 그림보다 먼저 그리며 입력을 가로채지 않습니다. FootprintLayout은 노드 그림·라벨의 실제 RectSize·UIScale과 회전된 받침에 2 단위 여백을 적용하고 분리축 충돌 검사로 막힌 구간을 제외합니다. 투명 버튼 영역과 테마 육각 이미지의 투명 여백은 장애물로 쓰지 않습니다. 테마 노드는 육각형 분리축으로 검사하며 간선 중심선에서 노드 그림과 겹치는 구간만 제외합니다. 남은 구간 중앙에 기본 보폭 30으로 최대 32개를 채우며 짧은 구간은 한 개부터 배치합니다. 발자국 캔버스는 항상 33×33, 받침은 24×32로 유지하고 간선 길이에 따라 축소하지 않습니다. 툴팁 기록은 모두 보존합니다. 정방향·역방향은 같은 구간의 같은 중심선을 사용합니다. 노드를 피하려고 간선에서 더 멀리 밀어내지 않습니다. 버전이 있는 공개 `nodeLayout`에서 숫자 `schemaVersion`과 노드 레코드가 아닌 항목은 충돌 검사에서 제외합니다. 간선 중심선에 남은 공간이 없거나 구간 길이가 0이면 그림을 생략하며 탐험 기록은 보존합니다. 살아 있는 내 흔적과 발견한 상대 흔적은 간선마다 독립적으로 동시에 유지합니다. 같은 간선의 여러 관측이 겹쳐도 이미지를 중첩하지 않고 툴팁·기록에 각각 설명합니다. 최초 관측은 약 0.85초 반짝이며 같은 관측의 재렌더·등급 상승에는 반복하지 않습니다. 발견 팝업은 띄우지 않습니다.

저널의 최신 기록 버튼은 오른쪽 독립 열의 180×88 터치 영역이다. 스크롤 뷰포트 높이 164는 유지하고 폭 1180·행/템플릿 폭 1154로 맞춰 버튼과 20 간격을 둔다. 수동 탐험 도움말은 88×88이며 포기 버튼 오른쪽에 16 간격으로 배치한다. 작성값과 runtime 배율 보정의 방향을 일치시키며 버튼 UUID와 기존 클릭 경로는 유지한다.

`Window/TraceTooltip/Content`는 `ScrollLayoutGroupComponent`와 마스크를 가진 읽기 영역이고 그 아래 `Text`가 전체 설명을 보존합니다. 툴팁은 최대 660×560 UI 단위 및 부모 창 내부로 크기·좌표를 제한하며 초과 내용은 내부 스크롤로 읽습니다. 포인터가 발자국에서 툴팁으로 이동할 수 있도록 이탈 후 0.18초 유예를 두고 툴팁 진입 시 취소합니다. 여러 탐험대 여부는 서버가 발견된 유효 흔적만으로 제공한 `multipleParties`를 사용합니다. 빈 목록의 변경 서명은 `[]` 상수이며 네이티브에 빈 테이블을 직렬화하지 않고 기존 표식·반짝임·툴팁을 해제합니다. 공개 그래프의 전체 노드 위치·실제 크기·배율과 간선 변경을 발자국 재배치 조건에 포함합니다.

기록창 초기화·제목 표시의 오류는 핵심 탐험 화면과 분리합니다. 탐험 진행 데이터를 받은 뒤 기록 표시가 실패하더라도 오류를 로그에 남기고 지도·가방·탐험대 상태 및 미완료 활동 재개·로딩 완료 처리를 계속합니다. 입력 가능 여부는 기존 요청 상태와 선택 팝업·가방의 잠금 규칙을 유지합니다. 기록 초기화는 전체 연결이 끝나야 완료로 표시하며 중간 실패 후 다시 갱신할 때 이벤트를 중복 연결하지 않습니다. 툴팁 스크롤 방향은 공개 속성 `VerticalScrollBarDirection`의 `TopToBottom`을 사용합니다. 서버의 탐험 기록·보상·진행 상태에는 이 표시 복구로 인한 변경이 없습니다.

### 발자국의 과거 체력·부상 정보

흔적 생성 시 `ExplorationJournalDomainLogic.CaptureCondition`이 `condition.health`(HEALTHY/WORN/EXHAUSTED/UNKNOWN)와 `condition.injuryEvidence`를 저장합니다. 기존 HP 집계의 대원별 HP 비율 평균으로 70% 초과/30% 초과/이하를 분류합니다. `DIRECTION_AGE_AND_INJURY`에서만 `knownFootprints`와 탐험 기록에 대략적인 과거 상태를 공개합니다. 전력·정확한 HP·대원 정보는 공개하지 않습니다. 부상 징후는 노드 표식의 `BloodDrop`과 툴팁에 표시하며 간선에는 표시하지 않습니다. 생성 당시 정보가 없는 기존 흔적은 상태 미상입니다. 문구는 `ui.manual.journal.health.*`와 `ui.manual.journal.injury`를 사용합니다.

정비 화면의 기본 패널은 `SupportOpen`에서 즉시 활성화합니다. 실제 조회는 다음 `OnUpdate`에서 시작하며, 동기 캐시 응답도 `maintenancePendingPayload`에 보관했다가 `UITransitionStatusLogic.IsIdle` 이후 `ApplyLoadedSnapshot`으로 디코드·목록·상세를 반영합니다. 진입 중 탭 선택에 따른 동적 Render는 보류하며, 화면 reset/종료는 미발행 조회와 보류 응답을 함께 폐기합니다. 데이터 준비 총시간이 없어지는 것은 아니며 `SHELL_READY`와 `DATA_READY`로 표시 순서를 구분합니다.

`PartyStatusHudUILogic.PresentManual`은 실행 중 `_UILogic.GetSiblingIndex/SetSiblingIndex`로 HUD를 `ManualExplorationUI` 바로 앞에 배치합니다. `GroupOrder` 속성 변경만으로 실제 형제 순서가 바뀐다고 가정하지 않습니다. 파일에 저장된 순서와 Maker 실행 순서가 달라도 좌상단 대원 초상화 세 개가 지도 뒤에 놓이지 않게 합니다. 다른 화면으로 나갈 때의 HUD 소유권 해제는 기존 reset 경로를 따릅니다. `START_MANUAL_REPLAY`의 배치 준비(`preparation=true`)도 전투 표시이므로 `EnterManualReplay("PLACEMENT")`로 HUD를 전투 배치(초상화 가로줄)로 먼저 바꿉니다. 이전에는 지도 레일이 배치 보드의 왼쪽 스킬 패널을 덮어 "좌상단 UI가 사라진다"는 플레이테스트 지적이 있었습니다(2026-10-02). 전투 배치의 대원 줄·라이벌 줄·보스 카드는 배치 보드 틀(1800×1040, 화면 가장자리에서 60) 안쪽에 들어오도록 보드의 `Inspection` 패널과 같은 72 간격으로 둡니다(`patch_party_hud_board_inset.cjs`). HUD는 탐험 화면보다 앞에 그려지는 별도 UI 그룹이라 지도 위 모달(조우·이벤트·노드 기능 선택·포기 확인·활동)의 dim 위로 대원 패널이 비쳤습니다. `ManualExplorationUILogic.Poll`(0.1초)이 `SyncPartyHudForModals`로 모달 표시 여부를 확인해 `PartyStatusHudUILogic.SetMapHudSuppressed`를 호출하며, 지도 HUD(`Owner=MANUAL_MAP`)일 때만 숨기고 자신이 숨긴 경우에만 복원합니다.

노드 화면에서 소대 공통 이벤트 효과는 기동력 칩 아래 `PlayerPartyRoot/CommonStatuses/StatusStrip`에 한 번만, 개인 효과는 해당 대원의 HP바 아래에 표시한다. 상시 텍스트는 두지 않으며 `UITouchEnterEvent`/`UITouchExitEvent`로 효과명·설명·수치·남은 탐험 틱의 툴팁을 열고 닫는다. 기간 제한 없는 기동력은 이번 탐험 동안 유지된다는 안내를 표시한다. 진행 응답으로 열린 툴팁도 갱신하고 만료·화면 이탈·전투 진입 시 닫는다. `CanvasGroup.BlocksRaycasts=true`와 슬롯의 RaycastTarget으로 입력을 허용하며 빈 패널은 입력을 받지 않는다. 전투에서는 공통 줄을 숨기고 기존 대원별 전투 상태 표시와 배치를 복원한다. `patch_exploration_status_strip.cjs`로 적용하며 기본 HUD 빌더도 이를 호출한다.

### 크기별 뒤로가기·닫기 (2026-09-14)

L 뒤로가기 아이콘은 가로 줄이 없는 `<` 문양이다. 메인에서 L 화면을 두 단계 이상 들어가면 오른쪽에 집 모양 홈 버튼을 표시한다. 새 탐험의 HOME → 던전 선택은 뒤로가기만, 이후 대원 선택은 뒤로가기와 홈을 함께 표시한다. 두 버튼은 실제 88×88이며 중심 간격은 104px이다. 홈은 OPEN_PRODUCT_HOME으로 바로 복귀하여 기존 화면 세션과 방문 기록을 정리한다. 완료된 L 방문은 UIScreenHistoryLogic.Visits에 화면·내부 단계·선택 상태와 함께 순서대로 저장한다. 정비 갤러리·창고는 대원/아이템 선택을 저장·복원하지 않으며, 목록 필터·정렬·스크롤과 창고 분류만 복원한다. 뒤로가기와 ESC는 RESTORE_L_HISTORY로 직전 방문을 복원하고 하나만 pop한다. 일반 이동으로 과거 화면을 다시 열면 새 방문으로 push한다. 로딩 임시 단계와 M·S 팝업, 탐험 정산 RESULT는 깊이에 포함하지 않는다. RESULT는 뒤로가기·홈·화면 수준 ESC를 제공하지 않고 이전 준비 화면 기록을 비우며, 정산 완료 후 던전 선택의 뒤로가기는 HOME으로 돌아간다. M·S에는 홈 버튼을 표시하지 않으며 탐험 진행·전투 재생 중에는 뒤로가기와 홈 모두 표시하지 않는다.

일반 L 화면은 우상단 X 대신 좌상단 뒤로가기 `<` 문양 하나를 사용한다. 탐험 진행 화면(MANUAL_DUNGEON·AUTO_REPLAY)과 전투 재생 화면(NODE)은 예외로 뒤로가기 버튼을 표시하지 않고 ESC로 화면을 나가지 않는다. 탐험 중 열린 소지품·도움말 등 M·S 보조 창은 ESC로 해당 창만 닫는다. 실제 클릭 영역은 88×88, 좌상단 중심은 Safe Area 모서리에서 (68,-68) UI 단위이며, 88×88 클릭 영역의 바깥 여백 24를 유지하도록 부모 배율을 보정한다. 뒤로가기 목적지는 화면별 고정 순서가 아니라 실제 L 방문 스택에서 결정한다. 새 탐험의 HOME → DUNGEON → MEMBERS 방문은 역순으로 돌아가며 별도 SQUADS 화면은 방문하지 않는다. 던전·자동 탐험 선택과 정비·창고 분류 등은 방문 상태로 복원한다. 정비 사용자 성장 편집과 본부 내부 페이지도 같은 스택을 사용한다. 최종 HOME에는 뒤로가기·닫기를 표시하지 않고 ESC도 HOME을 닫지 않는다. 수동 탐험의 대원 HUD는 기존 좌측 여백 24px를 사용한다.

M 화면은 우상단 X를 사용한다. 상점·이적시장의 기존 남색 버튼 스타일과 X 리소스(07096261a9944312b01dee501fed7599)를 재사용하며 투명 여백이 포함된 아이콘 영역도 88×88이다. 텍스트 렌더러를 비활성화하여 번역 갱신 후에도 돌아가기 문구가 나타나지 않는다. 치료소·스카우트는 모두 L 뒤로가기와 홈 버튼을 쓴다. 스카우트 결과 보조 창은 M X와 바깥 클릭을 지원한다.

S 알림·확인·선택 보조 창과 대화 창에는 별도 닫기·뒤로가기 버튼이 없다. M·S의 어두운 바깥 영역과 ESC는 가장 위에 열린 창부터 닫으며, 창 내부의 빈 영역은 닫지 않는다. 보조 창과 그 콘텐츠 탭의 렌더 순서는 주 창의 뒤로가기/X보다 앞에 두어 바깥 배경이 뒤의 버튼까지 가린다. 기존 취소 버튼이 있는 확인 창은 취소 콜백을 재사용하고 구매·적용을 확정하지 않는다. 공통 알림은 단일 확인형도 HandleCancel로 닫는다. 각인 후보·탐험 선택을 닫는 동작은 서버 선택을 임의 확정하지 않으며, 탐험 이벤트 결과는 기존 결과 종료 경로를 따른다. 보상 요약은 기존 확인 후 복귀 처리를 재사용한다. 리그 순위 변화의 뒤로가기는 경기 정산으로, 경기 정산의 뒤로가기는 HOME으로 돌아가되 ACK를 보내지 않아 미확인 정산은 보존한다.

UIScreenDismissLogic은 ESC·바깥 클릭·추가 뒤로가기 버튼을 처리하고 UIScreenDismissCatalogLogic은 창·취소 버튼·배경 경로와 우선순위를 제공한다. 전환 중 입력과 중복 입력을 차단하고 기존 버튼의 ButtonClickEvent를 전달하므로 해당 창의 정리·복귀·제출 잠금을 재사용한다. UI 및 카탈로그 재생성은 기존 화면 빌더 적용 후 node tools/msw/builders/patch_ui_dismiss_policy.cjs를 실행한다.

### 이적시장 가독성 및 원정대 프로필 M 팝업 (2026-09-12)

TransferMarketUI는 HOME 기준의 파란 128px 헤더와 밝은 청회색 목록·상세 표면을 사용한다. Title·BalanceText는 밝게, 하단 StatusText는 어두운 색의 28px 텍스트로 표시한다. ExpeditionProfileUI는 중앙 1720×900 M 창으로 표시하며 ScreenRoot/Dim은 MailboxUI와 동일한 어두운 배경 및 입력 차단을 사용한다. 본부에서 EXPEDITION_PROFILE 진입 시 본부를 유지하고 입력은 프로필 창이 소유한다. 기존 이름·마크 선택 및 변경권 로직은 유지하며 닫기는 우측 상단 공통 X 버튼이다.

### 재화 헤더 통일 (2026-09-12)

이적시장 목록은 실제 6개 행과 이전/다음 페이지 버튼을 사용한다. 미사용 `ListingRow7/8`과 그 스크립트 바인딩은 제거됐으며 두 생성기도 6행만 작성·바인딩한다. 매물 데이터 수나 페이지 이동 기능은 줄이지 않는다.

상점·이적시장 닫기/홈은 작성 UI에서도 `HeaderBar`를 포함한 같은 부모의 표면보다 뒤에 정렬하여 앞에 렌더링한다. `patch_shop_market_layout_v2.cjs chrome-only`는 이 두 순서만 재적용하며 UUID·위치·크기·콜백을 바꾸지 않는다. 런타임의 기존 형제 순서 보정도 유지한다.

거래 버튼의 작성 최소 높이는 88이다. 상점 구매 패널은 중심을 유지한 960×632이며 수량 +/-는 88×88, 수량·가격·확인 행 사이 간격은 16 이상이다. 이적시장 상세의 설명 스크롤 뷰포트는 평점 띠 아래 y=-300에서 높이 140이며 콘텐츠 텍스트와 스크롤 기능은 보존한다. 그 아래 입찰 안내·88 높이 금액 입력/입찰 버튼·정책 안내를 16 간격으로 배치하며 하단 16 여백을 둔다. `patch_shop_market_layout_v2.cjs touch-only`도 동일한 뷰포트를 유지해 재생성할 때 입찰 안내를 침범하지 않는다.

상점·이적시장 상단 바는 전체 가로 Stretch·높이 128px·남색 `#3A4868`이다. 중앙 1440px 영역의 왼쪽에는 제목을, 오른쪽에는 어두운 칩 형태의 재화를 둔다. 상점은 토큰·차원결정 칩을, 이적시장은 메소 칩을 사용한다. 토큰 RUID는 cdb33c8958134b088627c56ba0731bbd, 파일은 SourceAssets/Home_Navigation_20260912/expedition_token.png다. ShopUILogic은 BalanceText에 토큰 수치, DimensionCrystalHudText에 결정 수치를 분리 표시한다. 이 두 화면은 L 종료 규칙에 따라 좌상단 `<` 뒤로가기(88×88)를 사용하며, 경로 깊이가 2 이상이면 오른쪽에 홈 버튼을 함께 표시한다. ESC는 뒤로가기와 같다. 스카우트는 치료소와 같은 L 시설 헤더를 쓰며 별도의 재화 칩 헤더를 추가하지 않는다. 본부 ObjectivesButton 글자색은 옆 ShopButton과 동일하다.


### 최종 정산 후 화면 복귀 (2026-09-12)

최종 보상 팝업 확인 후에는 성장 큐가 비어 있어도 OPEN_DUNGEON_EXPEDITION으로 이동하여 REWARD_SUMMARY 모달 소유권을 해제한다. 성장 선택이 있으면 기존 큐를 진행한 뒤 복귀한다. 팝업 없이 표시하는 결과 화면은 기존 동작을 유지한다. RewardSummaryUILogic은 walletRewards의 schemaVersion 메타데이터를 보상 행에서 제외하며, RewardSummaryUI/ScreenRoot/Window의 CanvasGroupComponent는 화면 공용 모션의 투명도를 담당한다. 최종 정산은 2026-10-11부터 `REWARD_POP` 대신 창이 위에서 내려오는 자체 등장 연출을 쓴다(아래 FINAL_SETTLEMENT 연출).


### 탐험 중 즉시 보상 팝업 (2026-09-12)

몬스터 사냥·이벤트·채광의 IMMEDIATE_REWARD 보상창은 중앙 760×840 세로 창으로 표시하며, 가로로 넓은 1720×900 배경 확장을 사용하지 않는다. 탐험 화면은 뒤에 유지하되 입력을 차단한다. OPEN_REWARD_SUMMARY(최종 정산 제외)와 보상창에서 RESUME_MANUAL로 복귀할 때는 페이드·확대 연출 없이 즉시 전환하고 Dim도 즉시 적용한다. 즉시 복귀 시 이전 교차 페이드가 남긴 루트 투명도를 복원하고 입력을 다시 활성화한다. 최종 조우는 서버 run 상태가 FINISHED_UNCLAIMED이고 runId/version이 일치하면 즉시 전리품 팝업을 생략하고 원정 결과에 포함한다. 진행 중 조우의 보상 팝업과 탐험대 패배 시 맵 복귀·손실 연출은 유지한다. FINAL_SETTLEMENT는 같은 창 크기를 사용하며 아래 단축 정산 규칙을 따른다. 보상 목록(`ScrollViewport` 650×340, 마스크)의 재활용 `Content`는 뷰포트와 같은 높이(620×340)이고 패딩 좌우 15·상하 12로 590px 행을 가운데 둔다. 이전에는 `Content`가 뷰포트 위아래로 30px씩 튀어나와 첫 행 윗부분이 마스크에 잘렸다(2026-10-03 플레이테스트 "즉시 보상 아이템 정보가 위에 가려짐", `patch_reward_summary_list_inset.cjs`). 뷰포트 바탕은 평면 크림색 대신 옅은 하늘색이며, 뒤에 같은 기준점·중심으로 상하좌우 10 큰 밝은 `panel-content` 틀(`ListWell`)을 둔다. `panel-inset`은 짙은 남색 홈이라 쓰지 않는다. 뷰포트 스프라이트는 마스크 모양이라 둥근 틀로 바꾸지 않는다(`patch_reward_summary_list_well.cjs`).


### 시작 시 UI 초기화 (2026-09-12)

HeadquartersUIViewBindingLogic의 설정 항목 8개는 SettingsRoot의 현재 UUID를 사용한다. HeadquartersUI 그룹은 DefaultShow=false·enable=false로 저장한다. 외부 Logic인 HeadquartersUILogic.OnBeginPlay는 InitializeGroupVisibility에서 그룹과 ScreenRoot·SettingsRoot를 끄며 이 단계에서 그룹을 다시 켜지 않는다. Coordinator가 IllustratedLoadingLogic.Begin("STARTUP")을 실행한 뒤 OPEN_PRODUCT_HOME으로 진입하고 HeadquartersUILogic.Open에서 그룹을 켠다. 초기화와 로딩 시작 사이에도 설정 슬라이더를 노출하지 않는 순서다. 이후 화면 표시는 기존 Navigate 경로가 소유하며 EnsureInitialized에서 한 번만 바인딩한다. NotificationBadgeLogic은 성공한 Load 응답 이후 PlayerDataReady를 설정하고 최초 배지 요약을 요청하여 로딩 전 홈 진입 요청을 방지한다.


### 장비 목록 가상화와 스크롤 유지 (2026-09-12)

장비·보관함은 기존 `GridViewComponent`의 `ItemEntity` / `OnRefresh` / `OnClear`로 보이는 카드만 재사용한다. `ExpeditionMaintenanceGridPresenterLogic:SupportConfigureEquipmentGrid`는 동일 카테고리에서 아이템 ID와 순서가 유지되면 보이는 카드 내용만 갱신하고 전체 Refresh를 생략한다. 아이템 증감·정렬 변경 시 동일 카테고리의 스크롤 위치를 유지하여 Refresh하고, 카테고리 변경이나 새 세션은 처음 위치로 시작한다. 선택 변경은 기존의 이전·현재 카드만 갱신하는 경로를 유지한다.

검증: Maker 무기 목록 105개에서 재사용 카드 16~20개, 아래쪽 스크롤 위치 0.910에서 내용 갱신 후 위치 동일·전체 Refresh 증가 0·클릭 아이템 ID 일치를 확인했다.

정비의 승급·방출 확인 팝업과 장비 탭 확인 팝업은 화면 전체 `Backdrop`(어둡게 0.65, 레이캐스트 없음)과 창 스킨을 옮긴 `PanelFrame`을 첫 두 자식으로 둔다. 기존 4개 `DismissOutside*` 띠와 팝업 루트 스프라이트는 투명하게 남겨 바깥 탭 닫기·창 안 클릭 차단만 맡는다. 띠가 창 둥근 모서리·투명 테두리까지만 어둡게 해 생기던 밝은 틈을 없앴다(`tools/msw/builders/patch_popup_backdrop_film.cjs`, 2026-10-09). 승급·방출 확인 팝업은 `.ui`에서 `CharacterTab` 아래에 있지만, 상세 화면은 `MemberChrome`(머리 탭·하단 버튼)을 창의 마지막에 그리므로 막이 그 두 줄만 밝게 남겼다. `MaintenanceDetailLayoutLogic.LiftConfirmPopups`가 `PrepareShell`의 창 정렬 직후 두 팝업을 창(`Window`) 아래 마지막 자식으로 옮긴다. 엔티티 속성 참조와 부팅 때 연결한 바깥 탭 닫기는 그대로 따라간다(2026-10-09). 옮긴 뒤에는 작성 경로로 엔티티를 찾을 수 없으므로 `UIScreenDismissLogic.DismissEntry`는 부팅 때 찾아 둔 닫기 버튼(`targetEntity`)을 먼저 쓴다. 이전에는 경로 조회가 실패해 이 두 팝업에서 ESC·바깥 탭이 아무 동작도 하지 않았다.

임시 장비 테스트 데이터: 최초 Maker 계정에 `qa-inventory-scroll-20260912:1`~`:100` ID로 녹슨 검/재 지팡이 장비 100개를 추가 저장했다. 계정 귀속·잠금·분해 불가이며 자동 만료는 없다. 총 장비 31→131개, 용량 60→131칸으로 테스트 확장했다. `Inventory.appliedOps["qa-inventory-scroll-20260912"]`에 수량과 원래/확장 용량을 기록했다. 회수 시 해당 ID만 대상으로 장착 참조를 확인·정리하고, 기존 장비는 보존한다. 용량은 그때의 보유 수와 다른 확장 여부를 확인해 복원한다.

2026-09-12 사용자 요청으로 테스트 장비 70개(`:31`~`:100`)를 회수·저장했다. 테스트 장비는 `:1`~`:30`만 유지하며 기존 장비 31개를 포함한 총 보유량은 61개다. 장착·각인 선택 대기 중인 장비가 회수되지 않도록 검사했다. 다른 용량 확장이 없음을 확인하여 테스트 확장 용량을 보유량에 필요한 61칸으로 축소했다. 지급 영수증에 remainingCount=30, recalledCount=70을 기록했다.

### 원정대 개척 패키지 무기 선택 (2026-09-14)

`ShopUI` 하단 중앙에 미수령자에게만 `구매한 Lv.7 무기 받기`를 표시한다. 좌측 상태 메시지·우측 페이지 버튼과 공간을 분리한다. `StarterWeaponUILogic`의 1000×660 하위 창에서 무기 4종을 이전·다음으로 확인하며 선택 후 변경 불가를 안내한다. 확인 두 번째 입력에서 서버에 수령을 요청한다. 닫기는 권한을 소모하지 않고, 저장 실패·창고 부족 시 다시 받을 수 있다. 화면 이탈 시 하위 창과 이벤트 구독을 정리한다. 스타터는 유료 차원결정 결제이며 현재 판매 중지로 상품 목록에서 숨긴다. 구매 확인창 가격은 상품의 결제 통화 아이콘으로 표시한다.

선택창의 표시 상태는 상점이 `InstallSnapshot`/`ApplySnapshot`으로 전달한 pending·선택지의 복사본이다. 선택창은 상점 뷰를 역참조하지 않는다. 12초 응답 시간 초과 시 `SHOP / REFRESH_STARTER_WEAPON` 이벤트로 재조회를 요청하고 상점이 화면 활성 상태·구매 진행 여부·조회 ID를 관리한다. 실제 수령은 기존 플레이어 bridge를 통해 서버에서 권한을 다시 확인한다.


원정대 지원 계약 (`CASH_MONTHLY_PASS`)의 상품 카드·구매 확인 아이콘은 `ShopUILogic.ProductIconRuid`에서 `UI.SHOP.MONTHLY_SUPPORT_CONTRACT`의 픽셀 아트 RUID `127ad098a02a433fa7a701383ca38454`를 공용으로 사용한다. 원본은 `Assets/UI/ItemIcons/shop_monthly.png`이며 그룹 `D3vBO` 등록본이다. 대원 정원 확장과 오로라 날개 상품도 전용 `UI.SHOP.ROSTER_SLOT`·`UI.SHOP.WING_AURORA_ANGEL` 아이콘을 사용한다. 세 상품 모두 카드·구매 확인창에서 기본 배율 1로 표시한다. 실제 날개 착용 외형과 월드샵 등록 썸네일은 변경하지 않는다.


상점 탭 순서는 패키지(PACKAGE) → 차원 결정 상점(CASH) → 원정대 보급소(SUPPLY) → 차원 결정 충전(CHARGE)이다. 1440px TopBar 안에 너비 342px·높이 88px·간격 24px로 배치한다. 기본 진입은 PACKAGE이며 현재 CASH_MONTHLY_PASS만 표시한다. CASH_STARTER_WEAPON은 판매 중지로 숨긴다. 월드코인 직접 판매는 CHARGE의 기존 충전 6개만 표시한다. 탭 전환은 페이지·선택 수량·구매 확인창을 초기화하고 구매 진행 중에는 네 탭 모두 비활성화한다. PackageTabButton은 ShopUIViewBindingLogic에서 바인딩하고 patch_shop_package_tab.cjs가 UIBuilder로 추가·배치한다.

### 치료소·스카우트 시설 분리 (2026-09-14)

시설 관리 탭은 치료소로 대체한다. 치료소는 5개 고정 슬롯을 제공하며 슬롯 아래 치료할 대원 선택 → 대원 목록 → 빈 슬롯 수까지 다중 선택 → 무료 등록·치료 시간 확인 → 확인 순서로 중상 치료를 등록한다. 선택 대원은 빈 슬롯 순서대로 짝지어 한 명씩 요청한다. 슬롯별 치료 상태·남은 시간·완료 수령·취소를 제공하며 서버도 동시 5명과 중복 대원·슬롯 점유를 검증한다. 스카우트 확률·잠재력 구간·성장 선호는 스카우트 탭에 표시한다. 스카우트·치료소 각각 우측 하단 업그레이드 버튼을 제공하고 팝업에서 현재→다음 레벨 효과(스카우트: 슬롯·시간·고잠재 확률·성장 선호, 치료소: 치료 시간·즉시완료 할인)와 보유/필요 재료 및 시설 포인트(Lv5→6부터)·필요 원정대 레벨(Lv5→6부터 10·20·30·40·50)을 확인한 뒤 강화한다. 하급·중급·상급 광석은 창고 > 재료에 표시한다. 하급·중급·상급 마나석은 탐험 중 탐험가방에만 존재하는 아이템이다. 탐험 종료 시 회수 규칙을 적용한 수량은 전량 메소로 자동 정산하며 인벤토리·창고·영구 지갑으로 지급하지 않는다. 구 지갑 필드의 로드 시 무보상 0 정리 호환 처리는 유지한다. 승급은 1~4차 각각 3·6·9·12시간 대기하며(승급 중 대원은 정비·탐험대원 선택 화면에 '승급중'으로 표시), 승급을 시작하면 완료 수령 전까지 취소할 수 없으며 소모 재화는 환불하지 않는다. 시간가속기(원정대 토큰 상점 2,000토큰, 차원결정 상점 2개) 1개로 진행 중인 승급 또는 스카우트 1건을 즉시 완료한다. 시설 화면의 교관 해제는 제거한다. 승급 인장·초월 핵은 신규 지급·천장 보정·시설 표시를 폐지하고 과거 저장 필드만 호환용으로 보존한다. 승급은 메소와 던전 파밍 재료(MAT_*_ESSENCE 계열)를 사용한다.

치료소의 대원 선택창과 두 시설의 업그레이드·치료 취소 확인창은 `FacilityDialog` 내부 M 팝업이다. 대원 목록은 정비 화면과 같은 아바타·이름·레벨·부상 배지의 5열 스크롤 그리드이며, 은퇴하지 않은 경상·중상 대원만 표시한다. 치료 가능한 중상 대원을 먼저 정렬하고 경상은 자연 회복 중으로 선택을 막는다. 부상자가 없으면 빈 목록 안내와 비활성 확인 버튼을 표시한다. 중상 대원은 빈 슬롯 수까지 여러 명 선택하며(노란 강조, 재선택 시 해제, 제목에 `선택 수 / 빈 슬롯 수`) 무료 등록과 치료 시간을 확인하고 확정한다. 선택·해제는 이미 표시된 카드의 색상과 제목·확인 상태만 갱신한다. 후보 정렬·GridView 재활용·아바타 적용은 선택창이 열린 동안 최초 열기와 실제 스냅샷 변경 시에만 수행한다. 확인을 누르면 요청 전송 전에 선택창을 즉시 닫으며, 닫힌 카드 목록은 응답마다 다시 그리지 않는다. 치료 등록은 같은 치료소 방문에서 선택 순서대로 이어지고 등록 중 재선택을 막는다. 응답을 확인하지 못하면 치료소의 선택 버튼을 `같은 요청 재확인`으로 바꿔 기존 요청 ID로만 재시도한다. 확정 실패는 남은 배정을 중단하고 치료소 상태 문구로 알린다. 진행 중 즉시완료 버튼은 M 팝업 대신 공용 S 비용 확인 팝업(`FacilityDialog/CostConfirmPanel`, 760×480, 2026-10-11)을 연다. 제목 `치료 즉시완료` 아래 승급 확인창과 같은 메소 행 2개(행 패널 600×64·메소 아이콘 44·굵은 26 항목명·굵은 28 금액 오른쪽 정렬, 천 단위 쉼표)로 `보유 메소`·`소모 메소`(치료소 할인 적용 600~50,000, 자연 완료된 치료는 0)를 표시하고, 그 아래 질문 `메소를 소모해 치료를 즉시 완료할까요?`, 맨 아래 [예](노란 `button-accent-safe`·남색 글자) [아니오](`button-secondary-safe`)를 둔다. 메소가 부족하면 보유 금액을 빨간색(#D24040)으로 칠하고 질문 줄을 빨간 `메소가 부족합니다.`로 바꾸며 [예]를 비활성화한다. 치료 정보가 없으면 행을 숨기고 다시 불러오기 안내를 표시한다. 요청 실패 문구도 이 질문 줄에 빨간색으로 표시한다. 요청·가격 계산·부족 판정·요청 소유권은 기존 그대로이며 [예]는 기존 `Confirm`, X·[아니오]·어두운 바깥 영역·ESC는 기존 `CloseDialog`로 부모 화면을 유지한 채 팝업만 닫는다. 팝업 몸체는 `lib/cost_confirm_panel_ui.cjs`의 `ensureCostConfirmPanel`(다른 화면도 재사용 가능한 S 비용 확인 틀)이 저작하고 `scout_confirmation_ui.cjs` 정책으로 모든 프로젝트 UIBuilder 쓰기에서 다시 적용하며(`patch_clinic_instant_confirm.cjs`), 런타임 채우기는 `CostConfirmPopupPresenterLogic.Render`가 맡는다(`FacilityClinicUILogic.RenderInstantQuote`). 업그레이드 확인창(2026-10-09)은 문단 대신 `Lv.N → Lv.N+1` 줄, 효과 카드(아이콘·항목명·현재 → 다음, 다음 값은 파란 강조)와 비용 카드(틀 안 재화 아이콘·`필요 N`·`보유 M`, 부족하면 보유 줄을 빨간색으로)를 쓴다. 후보 행은 스카우트본부가 슬롯·시간·잠재력 상위 두 구간·성장 선호 5개, 치료소가 중상 치료 시간·즉시완료 할인 2개이며, 이번 레벨업에서 값이 바뀌지 않는 행(예: 슬롯 1 → 1)은 표시하지 않는다. 카드 크기는 그대로 두고 남은 행·타일만 세로·가로 가운데로 모은다. 확인창의 확인 버튼(`FacilityDialog/Panel/Confirm`, 업그레이드·배치·취소 공용. 즉시완료는 `CostConfirmPanel/Yes`)은 에너지·진행권 충전 구매 버튼과 같은 노란 `button-accent-safe`와 남색 글자를 쓴다. 비용 타일은 메소·하급/중급/상급 광석·시설 포인트·원정대 레벨 조건 순서로 최대 6개다. 효과 아이콘 5종은 `Assets/UI/FacilityUpgrade`, 행·타일 아이콘은 `PresentationAssetData`의 `UI.FACILITY_UPGRADE.*`·`UI.REWARD_ITEM.*` 키로 고른다(`FacilityClinicUILogic.RenderUpgrade`). 저작은 `lib/facility_upgrade_dialog_ui.cjs`가 모든 프로젝트 UIBuilder 쓰기에서 다시 적용한다. `FacilityDialog`는 창의 마지막 자식으로 저장하고 열 때마다 `SetSiblingIndex`로 다시 맨 뒤에 둬, 상단 스카우트권 칩이 팝업 위로 그려지지 않는다. 치료 슬롯에는 슬롯 번호 제목·구분선·+ 버튼을 두지 않는다. 빈 슬롯은 가운데 `빈 슬롯` 문구, 잠긴 슬롯은 자물쇠, 진행 슬롯은 대원·남은 시간과 즉시완료(220×60)·치료 취소(220×48) 세로 버튼, 완료 슬롯은 완료 수령을 표시한다. 슬롯(260×380) 아래 가운데에 파란 `치료할 대원 선택` 버튼(420×88)을, 왼쪽 아래에 동기화 상태 문구를, 오른쪽 아래에 업그레이드를 둔다(`patch_clinic_beds_blue_soft.cjs`). 시설 강화는 5개 치료 슬롯 수를 늘리지 않는다. 업그레이드 성공 응답에서 실제 레벨 상승이 확인되면 상단 배경이 좌우로 펼쳐지고 “업그레이드”·시설명·레벨을 표시한다. 레벨은 세로 릴처럼 다음 숫자로 바뀌며 약 2.1초 후 사라진다. 실패·중복 응답은 성공 연출을 재생하지 않는다. 스카우트 영입은 외형 적용과 짧은 정착 이후 아바타와 핵심 능력을 함께 공개한다. 3초 이내 외형 준비가 끝나지 않으면 외형 로딩 실패 안내와 영입 결과를 표시하여 확인을 막지 않는다.

### 운영 관리 화면

- 상세·감사 조회 실패는 로딩 안내를 실패 안내로 바꾸고 재조회를 허용한다. 확정 권한 상실 시 이전 계정 행을 남기지 않는다. 미리보기는 30초 대기 상한을 가지며 연속 클릭은 같은 요청으로 합친다. 작업 상태·연결 설정 상태·경제 제한·내보내기도 진행 중 조회를 중복 발행하지 않고 페이지 이탈 뒤의 이전 응답을 적용하지 않는다. 권한 확인 중 문의에서 전달된 선택 계정은 보존한다. 정식 빌더의 `applyDataFreshness` 추가 함수는 기존 엔티티 UUID/배치를 바꾸지 않고 제거된 freshness 라벨을 복원하며 반복 적용은 동일하다.
- 같은 서버 승인(`previewId`)의 실행 재확인은 같은 요청 ID를 쓰고 새 승인은 새 ID를 쓴다. 회수·보상·복원의 입력 변경은 진행 중 검토와 이전 승인을 폐기한다. 자산 변경의 응답이 45초 동안 없으면 감사 이력 확인 안내와 미확인 상태를 표시하고 원요청을 보존한다. 폼·재개·취소의 응답 대기도 45초로 제한하며 자동 재실행하지 않는다. 늦은 결과는 기록하되 다른 계정·페이지를 강제로 열지 않는다. 서버 예외도 결과 미확인으로 안내하며 실제 성공이나 미실행으로 단정하지 않는다. 이 계약은 호스트 코드 검사 기준이며 Maker 렌더링·게시 DB 검증을 대신하지 않는다.

- 계정 목록·상세·감사 및 사건/일괄 작업/감사 상세/경제 제한/작업·우편 상태 조회는 응답이 30초 동안 없으면 지연 안내와 함께 읽기 대기를 해제한다(`OPS_UI_ACCOUNT_TIMEOUT_SECONDS`). 운영자가 다시 조회할 수 있고, 만료된 응답은 화면에 적용하지 않는다. 마지막 목록·선택 계정과 보상·회수·복원 등 변경 요청은 보존하며 변경 명령을 자동 재전송하지 않는다. 감사 상세를 기다리다가 다른 페이지로 이동하면 뒤늦은 응답으로 결과·복원 검토 화면을 열지 않는다. 내보내기는 기존 15초 대기 상한을 따른다. [2026-10-02 점검](../../Archive/Operations/20261008/Reviews/2026-10-02/Operations_Admin_Worklist_Audit.md).

- `OperationsAdminUI`는 1840×1000 기준의 L 화면이다. `ui-parts-v1`의 Blue Soft Volume 패널·버튼을 사용하며, 얇은 상단 헤더와 왼쪽 계정/문의/이벤트·공지/우편·보상/이력/설정 탐색, 오른쪽 업무별 탭과 1450×880 작업 영역(`PageHost`, 기존 `Content` 목록/편집기는 1450×626)으로 구성한다. 계정·이력·템플릿은 `PageHost`, 이벤트·예약 공지·기능·전체 우편은 UUID 바인딩을 유지한 `Content` 목록/편집기 중 하나만 켠다. 날짜는 한국 시간으로 입력한다. 개인 보상·경제 제한·선택 계정 내보내기는 계정 분류에, Maker 테스트·역할·고급 콘솔은 설정 분류에 둔다.
- 운영 작업 하단의 확인/취소, 검토/확정, 내보내기 이전/다음, 일반·일괄 결과 동작 12개는 높이88과 부모/본문/인접 동작 사이 최소16 간격을 사용한다. 일반 결과와 일괄 결과 동작의 상호 배타 표시 및 서버 작업 권한·확정 절차는 유지한다.
- 작업 영역 상단은 위에서부터 경로·안내 줄, 분류 탭(`CategoryBar`, 232×64 탭 5개, 88 높이 투명 터치 영역), 검색/상세 분류 행(작업 영역 y258), 필터 표시·계정 식별 줄, 열 머리글(y160), 높이88 행 다섯 개(y72부터 96 간격), 이전/다음(y-408) 순이다. 다섯 번째 분류 탭은 안내 줄 오른쪽 `PrimaryAction`보다 왼쪽에서 끝난다. 2026-10-03에 분류 탭이 검색 행·머리글을 덮던 배치를 `patch_operations_admin_category_band.cjs`로 고쳤고 런타임 `PlaceGrid`/`EnsureGridRows`가 같은 값을 쓴다. 제목바의 환경·권한 문구는 `UI 둘러보기` 버튼 왼쪽에 둔다.
- 운영 표 필터 편집기는1400×332 영역에서 조건 버튼6개·입력2개를 높이88로 배치한다. 조건 버튼 간격16과 두 동작 행 간격16을 확보하며 필터 의미·조회·입력 제한은 유지한다.
- 상단 `DataFreshness`는 Window 기준 (387,385), 464×44의 두 줄 텍스트이며 PageTitle·PageHint·CloseButton·상세의 PrimaryAction과 겹치지 않는다. 성공 시각은 yyyy-MM-dd HH:mm:ss KST이고 별도 줄에 목록 요약의 가장 오래된 계정 관찰 또는 상세 계정 관찰을 표시한다. 일반 StatusText는 이 값을 덮지 않는다. BestFit18..20/Font20을 사용한다. native 기본20pt preferredHeight44.61은 rect44보다 크므로 모든 언어의 실제 글자 배치를 검증했다고 보장하지 않는다. 날짜 편집기의 분 단위 FormatDate/ParseDate는 유지한다.
- 검토/최종 동작은 각 폼에서 가시성·ButtonComponent.Enable·문구를 함께 설정한다. 역할/공지 폼 이후에도 개인 보상/회수/복원의 최종 동작이 이전 숨김 상태를 물려받지 않는다. 일치하는 작업 종류·대상·previewId의 서버 승인과 검토 페이지에서만 최종 동작을 활성화하고, 뒤로/이력 복원·입력 변경·진행 중/미확인 결과에는 승인을 폐기하거나 실행을 차단한다.
- 기본 페이지는 계정 표다. 계정코드 정확 검색과 원정대명 포함 검색을 버튼으로 고르고, 필터·머리글 정렬·이전/다음은 서버의 전체 검색 범위에 적용한다. 첫 스캔은 제한된 SCAN 단계를 이어가며 최초 확인된 일부 행은 PARTIAL/성공 시각 미확인으로 표시할 수 있다. 실패/빈 진행 응답은 정상 빈 목록으로 표시하지 않고, 완전 성공한 빈 조회만 빈 결과를 표시한다. 이미 성공한 행·페이지는 갱신 대기/부분/실패에 유지한다. 행을 누르면 그 계정코드의 상세로 본문 전체가 바뀐다. 일반 REUSE는 발급 계정·분류·페이지의 스냅샷을 사용하며 상세 새로고침 FORCE는 빈 요청 스냅샷/커서로 실제 다시 읽는다. 목록/상세의 만료 복구는 이전 표시를 유지해 한 번만 수행한다. 정확한 actor/query/대상/방문 소유권의 공개 캐시12개를 재사용하고 확정 권한 상실·운영자 계정 변경·OnEndPlay에는 비운다. 정식 화면의 목록/일반 상세만 AUTO 약30초, 물리 읽기 한 번이며 숨은 화면·감사·사건·초안·작업·내보내기는 새 AUTO 대상이 아니다. 목록이 도착해도 첫 행을 자동으로 열지 않는다.
- 서버가 돌려준 25행 배치는 현재 다섯 행 컨트롤에서 빠짐없이 나누어 표시한다. 같은 배치의 이전/다음은 추가 조회하지 않고, 배치별 요청 커서·스냅샷·메타데이터를 함께 복원한다. 계정 목록의 같은 PAGE 세대와 일반 상세의 명시 REUSE 페이지는 STALE/PARTIAL 또는 정상 보관 자료가 있는 LOADING 중에도 이동할 수 있으며 경고·기존 성공 시각은 유지한다. 실패한 FORCE/AUTO의 첫 페이지로 현재 뒤쪽 페이지를 교체하지 않는다. 배치 끝에서만 현재 계정·상세·감사 커서를 사용한다. 재화 네 번째 행도 첫 페이지에서 접근하며, 계정 상세·템플릿·보상 작업 목록은 같은 표시 규칙을 따른다. 마지막 페이지의 다음은 조회를 처음부터 재시작하지 않는다.
- 메뉴의 전역 감사만 읽지 못하면 admin.auditState=UNAVAILABLE/auditErrorCode=AUDIT_UNAVAILABLE 경고를 표시하고 독립 검증된 메뉴 권한은 유지한다. 레거시 감사 화면은 같은 계정·검증된 권한 범위의 이전 이력/기록 시각만 실패 안내와 함께 유지한다. 첫 실패를 정상 빈 이력으로 표시하지 않으며 현대 감사 페이지의 RequestAudit는 별도 읽기다.
- 감사 이력의 검색은 작업 ID 정확 검색이며 계정명·숫자 범위 필터와 혼용하지 않는다. 작업의 의도·결과가 서로 다른 저장 페이지에 있을 수 있으므로 스캔 중에는 확정 행 없이 다음 커서를 유지하고, 병합 완료 후 상태·대상이 확정된 결과를 최대 25행씩 받는다. 마지막 결과 배치를 받은 뒤에만 원장의 마지막이라고 표시한다. 이미 읽은 감사 배치의 이전/다음은 받은 행을 재사용하고 소진한 서버 커서를 다시 보내지 않는다.
- 재화·장비·아이템 행에서 회수 작성으로 이동한다. 서버 미리보기가 보유량, 회수량, 장착 해제, 잠금 해제, 실제로 끝나는 탐험만 보여 준 뒤 확정한다. 메소만 회수할 때는 탐험 종료 문장을 붙이지 않는다.
- 회수·개인 보상·복원의 실행은 현재 작성 종류와 대상 계정에 일치하는 서버 검토가 있는 검토 화면에서만 가능하다. 새 작성·다른 계정·화면 이탈·이력 복귀·재검토는 이전 승인을 폐기하고, 늦게 도착한 이전 검토도 적용하지 않는다. 같은 승인에 대한 실행 재시도는 같은 요청 ID를 유지한다.
- 계정 상세의 개인 우편은 1450px 너비의 14열 가상 그리드에서 전체 등록 재화·아이템·스킬석·장비를 선택한다(88×88칸, 60×60아이콘, 간격16). 전체/재화/아이템/스킬석/장비 분류와 이름·ID 검색을 제공하고, 선택 후 수량·사유·사건 번호를 입력한다. 서버가 품목과 정수 수량을 확인한 첨부를 검토 시점에 고정하며, 수량·사유·사건 번호 변경은 진행 중 검토와 이전 승인을 폐기한다. 에너지도 지급·회수 대상으로 포함하고 지갑·창고의 기존 호환 품목도 회수할 수 있다. 장비 지급 수량은 새 인스턴스 개수(1~20)이며, 회수는 선택한 고유 장비 한 개씩 처리한다. 일반 재화·아이템 수량 상한은 기존 운영 정책을 따른다. 대기열 등록, 우편함 반영, 수령은 같은 말로 부르지 않는다.
- 확정된 회수 이력에서만 회수한 자산 복원을 검토한다. 장착과 탐험은 되돌리지 않는다고 화면에 적는다.
- 이벤트 일정·예약 공지의 최초 저장은 `LiveOpsOverrideSupportLogic` → `SharedStorageLogic.InitializeLiveOpsDocument`가 `DE_LIVEOPS_INIT_V1`의 문서별 초기화 선출을 통과한 요청만 한 번 생성한다. 기존 문서는 조건부 갱신하며 stale 읽기로 쓰기를 시작하지 않는다. 최초 저장 응답이 유실되어도 신선한 재조회가 정확한 저장값을 확인하면 성공으로 처리한다. 크레딧 부족(1000005)으로 최초 쓰기가 거절되고 신선한 재조회로 문서 부재가 확인된 경우에만 해당 문서의 초기화 선출 값을 해제해 다음 요청의 재시도를 허용한다. 타임아웃·불명확한 결과는 선출 값을 해제하거나 무조건 덮어쓰지 않는다. 저장 ACK 뒤 목록/인스턴스 갱신 실패는 저장 실패로 돌리지 않고 COMMITTED·refreshPending으로 구분하여 저장 완료와 갱신 지연을 안내한다. 실패 화면은 대상 반영과 실행 기록 저장을 구분한다. 개인 보상 전달 후 빈 대기열은 명시적인 JSON 배열로 저장해 MSW의 빈 테이블 직렬화 예외를 방지한다. 회수·복원 요청은 요청자 FIFO와 권한 검증을 유지하면서 대상 계정 경계에서만 직렬화해 자기 계정 대상 요청의 중복 대기를 방지한다. 전체 우편 캠페인과 개인 발송 대기열의 최초 저장도 `SharedStorageLogic.InitializeMailDocument`에서 문서별 1회 생성하고, 이후 변경은 조건부 갱신한다.
- 이벤트·예약 공지·기능·전체 우편은 목록 선택/신규 작성 → 내용 확인 → 같은 화면의 최종 확인으로 `ExecuteOperatorForm`을 호출한다. 확인한 필드를 고정하고 중복 확인을 막는다. 예약 공지의 서버 필드 순서는 시작/종료/반복 간격/표시 시간/우선순위/본문이다. 전체 우편은 템플릿을 선택해 제목·보낸 이·보관 기간·본문을 확인하며 발송 ID와 템플릿 ID를 별도로 보낸다. 목록 새로고침은 운영 정보와 권한을 다시 요청한다. 선택 계정 보상은 템플릿 선택/대상 계정코드/사건 번호로 준비한 뒤 발송 실행·일시 정지·상태 갱신을 제공하고, 보상 작업 이력에서 기존 작업을 다시 조회한다. 기능·역할·경제 제한·즉시 공지도 typed form을 사용한다. 서버는 필드 원문과 인자 위치를 유지해 기존 권한·감사 실행부로 전달한다. 공백·따옴표를 명령 구문으로 재해석하거나 누락된 필수값을 다른 필드로 채우지 않는다. 고급 콘솔의 문자열 파싱은 별도로 유지한다. 빈 따옴표 인자도 위치를 유지한 뒤 인자 검증에서 거절한다. 버튼 폼의 fields에 객체·배열 같은 복합 값이 들어오면 문자열로 변환하지 않고 ARGUMENT_INVALID로 거절한다. 운영 화면은 `OPERATOR_ADMIN_ENABLED`와 요청자 운영자 권한, 명령어 콘솔은 별도 `OPERATOR_CONSOLE_ENABLED`와 요청자 콘솔 권한으로 진입한다. 콘솔은 Maker 플레이의 운영자에게만 제공하고 라이브에서는 콘솔 설정이 true여도 버튼·진입·문자 명령 실행을 차단한다. 라이브의 typed form 운영 업무는 계속 사용할 수 있다. Maker 전용 테스트도 운영자에게만 제공한다. 후보 목록·서버 실행·개별 테스트 실행 메서드도 Maker Play를 검사하므로 비게시이지만 Maker가 아닌 실행 환경에서 우회할 수 없다. 라이브에서는 테스트 버튼·카테고리를 숨기고 TEST_TOOLS의 화면 복원도 설정 홈으로 돌린다. 콘솔 진입은 GetOperatorCandidates로 현재 콘솔 권한을 다시 확인하며 기존 후보를 비우고 승인 전 입력 실행을 막는다. 콘솔 설정이 꺼졌거나 권한이 철회되면 해당 조회가 거절되어 오버레이를 닫는다. 최초 권한 응답 제한시간은 콘솔 45초(OPS_UI_COMMAND_TIMEOUT_SECONDS), 운영 화면과 그 새로고침 30초(OPS_UI_ACCOUNT_TIMEOUT_SECONDS)이며 정책 값으로 조정한다. 제한시간 뒤 콘솔은 닫고 운영 화면은 현재 페이지를 유지한 채 권한 조회 실패를 표시하고 제한된 횟수로 다시 확인한다. 콘솔 거절·닫기 시작부터 현재 승인 상태를 해제해 종료 전환 중에도 명령·자동완성 요청을 보내지 않는다. 닫기나 시간 초과로 취소한 요청의 늦은 승인도 무시한다. 운영 화면 최초 진입의 공통 전환 복구 상한 UI_TRANSITION_TIMEOUT_SECONDS(현재 5초) 또는 타이머 생성 실패 때에는 계정 자료 없는 확인 중 화면을 표시하며 원래 권한 응답을 계속 기다린다. 이 화면 생성도 실패한 경우에만 본부로 복귀한다.
- 운영 목록은 동일 탭 재클릭으로 재조회하지 않는다. 새로고침 대기·일시 실패 때 마지막 확정 행을 유지하고 조회 상태를 표시하며, 같은 조건의 진행 중 조회는 중복 전송하지 않는다. 변경된 검색 조건이나 확인된 접근 권한 상실 때 기존 행을 비운다. 아직 정렬 전인 계정 스캔을 빈 결과로 확정하지 않으며 다음 버튼으로 계속한다. 이벤트·공지 등 카탈로그의 권한 갱신 실패 시 임시로 숨겼던 내용을 다시 보여 준다. 요청 한도·대기열 포화·계정 업무 대기로 실행되지 않은 운영 요청은 원래 요청 ID에 실패 사유를 돌려준다.
- 필터에는 주요 숫자 항목 선택·조건 전체 해제가 있으며 범위의 최솟값/최댓값을 검증한다. 선택 계정 내보내기는 전용 본문에서 서버가 반환한 조각 전체를 복사하고 이전/다음 조각을 조회한다. 일부 조각만 받은 상태를 전체 내보내기 완료라고 표시하지 않는다. 경제 제한 양식의 현재 제한 조회는 작성 내용을 저장하지 않으며 만료를 한국 시간으로 표시한다. 보상 결과의 상태 확인은 발송 ID로 대기열/우편함 반영/수령을 구분한다. 미실행 대기 작업만 결과 화면에서 실행 전 취소를 제공하며 서버가 소유자와 상태를 재검증한다. 보상 작업 목록 새로고침은 해당 목록을 다시 조회한다. 설정에는 사건 기록 관리를 제공한다. 운영자 REVOKE는 이관 전 계정에도 새 명부의 차단 행을 저장하고 해당 계정의 남은 승인 요청을 취소한다. 명부 용량이 부족하면 성공으로 표시하지 않고 ROSTER_FULL을 반환한다. 새 명부가 있는 경우 레거시 이관 실패나 철회 경합에서 옛 권한으로 돌아가지 않는다. 도구 페이지의 전체 계정 내보내기는 폼 경로(`accountarchive`)라 라이브에서도 활성화되고, 고급 콘솔 바로가기만 Maker 플레이에서 명령어 콘솔이 활성화된 운영자에게 표시한다(2026-10-10). 전체 내보내기를 다시 누르면 진행 중·멈춤·상한 도달 작업을 새로 시작하지 않고 그 진행과 [이어서 보관]/[다시 시도]/[이 계정 건너뛰기] 동작을 보여 준다. 진행 중이지만 같은 오류로 멈춘 작업(서버 `stalled`)도 [다시 시도]를 연다. 결과 화면이 결과 화면을 다시 여는 상태 확인·이어가기는 방문 기록을 하나만 남긴다.
- 화면 재생성은 `patch_operations_admin_ui.cjs` 한 번이다. `patch_operator_account_ui.cjs`와 `patch_operator_player_table_ui.cjs`는 같은 빌더로 위임한다. 기존 폼의 엔티티 UUID를 보존하며 메타데이터는 Maker가 갱신한다.
- 운영 콘솔에 유저 목록·다음 결과 버튼과 일반 텍스트 JSON 결과 입력란을 추가했다. 변경 명령은 동일 내용을 다시 실행해 확인한다. 요청 ID가 일치하는 결과만 표시하고 종료 시 제거한다. 기존 결과 복사는 사용자의 텍스트 선택/복사다. 외부 수집기를 설정하면 `accounts archive`가 별도로 자동 보관하며, HTML은 분할 NDJSON의 영구 거래·활동·가입 코호트 CSV를 제공한다. [분석 화면과 사용법](../Operations/LiveOps_Console.md)
- `accounts scan`/`export`는 조각을 복사 묶음으로 수집한다. 38 KB 초과 또는 끝에서 자동으로 멈추며, 다음 결과 버튼은 현재 묶음의 복사 확인과 다음 묶음 재개를 뜻한다. `accounts pause`/`resume`은 자료 보존 상태에서 중단·재개한다. 타임아웃/거절 시 자동 진행을 멈추며 수동 재개 전 기록을 확인한다. HTML은 경보·가입 코호트·응답 지연·정산 성공률과 규칙 저장/불러오기·보상 대상 추출을 제공한다.

### 탐험 기록 진입 버튼 이동 (2026-09-14)

메인 HOME의 탐험 기록 버튼은 제거하고 `ExpeditionDispatchUI/ScreenRoot/Window/Content/Footer/HistoryButton`으로 옮긴다. 던전 선택 단계 좌측 하단에 기준 크기 240×72로 배치하며 하단 확인 버튼과 같은 높이를 사용한다. 대원 선택 단계에서는 숨긴다. `HeadquartersUILogic.HistoryButton`을 새 엔티티에 연결하고 `OPEN_RUN_HISTORY`가 PRODUCT_HOME의 REPORT 섹션을 열어 기존 GetRunHistory 조회·페이지 이동을 재사용한다. UI 재생성 시 `Content/Footer` 계층과 단계별 표시 정책을 유지한다.

### 탐험 정산 기록 가독성 (2026-09-14)

REPORT 화면은 왼쪽 6행 기록 목록, 오른쪽 상단 요약, 오른쪽 하단 세로 스크롤 상세 영역으로 구성한다. 최신 정산 순으로 정렬하며 목록 선택과 이전/다음 버튼으로 기록을 바꾼다. 본문은 블루스카이 밝은 카드(`panel-content`) 위 남색 글씨로 표시하고 자동 축소를 끈다. 긴 상세는 내용 높이를 늘려 스크롤하며 선택을 바꾸면 맨 위로 돌아간다.

요약에는 던전명·결과·수동/자동·연습 여부·종료 턴·정산 시각(KST)을 표시한다. 상세에는 참가 대원과 당시 레벨, 메소·경험치·보존율·탐험 점수, 마나석 환전/추가 메소의 합계 포함 여부, 획득 아이템별 수량과 모든 reportFacts(자원·레벨 상승·부상 등)를 표시한다. 서버가 보관하지 않았던 옛 기록의 던전/대원/아이템 상세를 추정하지 않고 미기록으로 안내한다. 정적 Title/Body 현지화 바인딩은 제거하고 RunHistoryPresenterLogic이 ui.runhistory.*로 표시한다. UI 재생성 시 patch_run_history_ui.cjs를 적용한다.

### Live 자동 탐험과 전투 재접속

자동 탐험 종료의 `SHOW_AUTO_SETTLEMENT`는 별도 완료 요약 패널을 표시하지 않고 `REWARD_SUMMARY` 화면에서 수동과 같은 결산 낙하·마나석 환전·획득 연출을 재사용한다. 이미 확정된 `job.result.settlement.cargo`만 표시하며 재수령 요청을 만들지 않는다. 확인 후 기존 리그 흐름(해당 시)과 자동 job ACK·성장 큐로 이어진다. ACK 실패·시간 초과는 같은 완료 job 확인을 재시도하고 결산·획득 연출을 반복하지 않는다. 요청은 job·방문·화면 전환 세대에 묶어 다른 화면의 늦은 응답을 차단한다. 자동탐험의 식량 고갈 안내는 실제 표시 후 3초에 자동 닫히며 수동 안내는 확인을 기다린다.

신규 자동 작업의 StartAuto/GetAuto 성공은 `OPEN_MANUAL`에 `liveAutoJobId`를 전달해 공용 노드맵으로 진입한다. `LiveAutoExplorationUILogic`이 AUTO_LOAD/AUTO_STEP을 소유하며 수동 행동 버튼은 비활성이다. 노드맵 명령 영역과 전투 화면 우측 하단에 `수동으로 전환`을 표시한다. 전투 중 승인된 요청은 `전투 후 수동 전환`으로 바뀌고, 재생 확인 뒤 서버 commit 성공 시 수동 조작을 연다. 응답 유실은 AUTO_LOAD로 복구하며 전환 뒤에도 같은 runId를 유지한다.

이벤트 프롬프트는 서버가 투영한 선택 전 파티 표시 사본을 사용한다. 1초 뒤 선택 버튼에 `✓`를 표시하고, 2초 뒤 결과를 표시하면서 HP·보급·상태·가방을 반영한다. 결과는 최소 3초 표시한다. 이벤트 후 전투가 있으면 이야기에서는 이벤트 직후 상태까지만 반영하며, 채집은 함정·사이트 동작 완료마다 해당 상태를 적용한다. 조우 선택도 기존 버튼에 `✓`를 1초 표시한 뒤 후속 지도·전투로 넘어간다. 공개된 경쟁 소대 위치 변경은 수동의 `AnimateRivalMarkers`를 사용한다. 이 표시 사본은 권위 응답을 변경하지 않는다.

조우 접근 타이머는 숨겨진 화면에서 경과 시간을 소비하거나 종료하지 않는다. 같은 조우 키에 완료 신호도 타이머도 없으면 다시 구성한다. 접근 완료 대기에는 요청 제한 시간이 적용된다. 전리품 화면의 소유권을 얻지 못한 채 제한 시간이 지나면 `RESUME_MANUAL`로 돌아가 자동 진행을 정지하고 수동 전환을 허용한다. 오류로 자동 진행이 정지한 지도에서는 기존 닫기 버튼도 활성화하여 원정 선택 화면으로 나갈 수 있게 한다. 도움말 열람은 정상 일시정지로 처리하며 재생 ACK나 게임 행동을 대신 보내지 않는다.

bootstrap Load에서 pendingBattleId가 있으면 정산·홈보다 해당 전투를 우선 열고 저장된 cue를 처음부터 재생한다. 재생 완료 요청은 피해·보상을 적용하지 않는다. 미확인 최종 전투가 있는 FINISHED_UNCLAIMED도 먼저 재생한 뒤 정산한다. UI 재생성 후 `tools/msw/builders/patch_live_auto_takeover.cjs`를 적용한다.

자동 요청 처리 중 누른 수동 전환은 `DeferredTakeover`로 보존하고 현재 요청이 끝난 뒤 전송한다. 실패·시간 초과 시 완료된 재생의 `DeferredAcknowledgement`를 버리지 않으며 2/4/8초 뒤 최대 3회 AUTO_LOAD로 서버 상태를 재조회한다. 조회 성공만으로 재시도 횟수를 초기화하지 않는다. 재생 확인이 남았으면 같은 전투를 재계산하거나 다음 행동을 보내지 않고 ACK를 다시 전송한다. 횟수를 소진하면 오류 상태로 대기하며 화면 재진입 시 다시 복구할 수 있다. 수동 ACK 실패 또는 BATTLE_REPLAY_PENDING 응답은 ManualRunDetail을 조회하여 저장된 전투를 다시 연다.

종료된 자동 탐험은 수동 전환을 예약했더라도 마지막 전투 확인 후 자동 정산으로 진행한다. 다른 ActiveRun이 있으면 수동 전환을 거절한다. 수동 복구의 상세 조회 자체가 실패하면 자동 반복하지 않는다. Maker에서 확인한 범위와 게시 환경의 남은 검증은 [전투 확정 검증 기록](../../Archive/Operations/20261008/Exploration_Battle_Commit_Verification.md)을 따른다.

### 메인 창고 진입과 안전 여백 (2026-09-14)

이적시장 버튼은 메인 시설 영역의 옛 탐험 기록 위치로 이동하고, 하단의 기존 이적시장 자리에 창고 버튼을 둔다. OPEN_WAREHOUSE는 기존 MANAGEMENT 화면 소유권과 장비/아이템 처리 기능을 재사용하되 WarehousePresentationLogic이 별도 창고 화면 구성을 적용한다. L 화면 1920×1080 기준 콘텐츠 폭은 1488px로 좌우 216px 여백을 둔다. 상단에는 6개 분류 탭, 왼쪽에는 8열 세로 스크롤 목록, 오른쪽에는 선택 아이템 설명과 작업 버튼을 배치한다. 창고 진입·분류 변경·다른 화면에서 복귀 시에는 장비/소모품/재료/스킬석 선택을 비우고 흰색 설명 바탕은 유지하고 아이콘·이름·설명·능력치·작업 버튼만 숨긴다. 목록에 아이템이 있어도 첫 항목이나 장착 아이템을 자동 선택하지 않는다. 창고에는 대상 대원 선택 및 장착/해제 버튼을 두지 않는다. 캐릭터 대상 아이템은 사용 → 1440×820 M 대원 선택(아바타 포함 5열 세로 스크롤) → 우측 하단 확인 → 760×330 S 확인으로 진행한다. 최종 문구는 “A에게 B 아이템을 사용하겠습니까?”이며 사용 불가 대원은 확인이 비활성화된다. 각인서·정제석의 마법각인 진입과 차원 파편 계정 교환은 기존 전용 경로를 유지한다. 정비 캐릭터 탭의 아바타 옆에 장비 3종 슬롯을 두고, 빈 슬롯은 +, 장착 슬롯은 아이콘을 표시한다. 클릭 시 해당 종류의 1440×820 M 장비 목록(144px 카드 8열, 세로 스크롤)을 열고 선택 후 장착하기로 요청한다. 다른 대원의 장비는 소유자 변경을 S 확인한다. M은 우측 상단 X·바깥 클릭·ESC, S는 취소·바깥 클릭·ESC로 닫는다. 장착/해제·각인·판매와 아이템 사용은 기존 서버 검증 경로를 유지한다. 정비 진입은 캐릭터 탭으로 열고, 탐험/리그의 장비 변경은 기존 복귀 경로를 보존한다. 아이템 수량은 아이콘보다 앞의 별도 Quantity 텍스트로 렌더링한다. 장비 목록도 소모품과 같은 단색 배경을 쓰며 파란 제목 띠를 두지 않는다. 창고 상단 바는 ShopUI HeaderBar 리소스를 공유하고, 뒤로가기는 ShopUI의 88×88 네모 버튼을 사용한다. 정비·창고 공용 루트의 BackArrow는 흰색 ‹ 텍스트로 표시하여 비어 보이던 벡터 화살표를 대체한다. 모든 L 뒤로가기 11개 진입점에서 부모 배율을 상쇄해 실제 크기를 통일하며 탐험 중 숨김 정책을 유지한다. 재생성 후 patch_warehouse_ui.cjs, patch_warehouse_interactions.cjs, patch_warehouse_detail_and_back.cjs 순으로 적용한다.


### 창고 장비 상세 및 진입 비용 (2026-09-14)

창고 상단 128px 바의 ‘창고’ 제목은 다른 L 화면과 동일하게 Safe Area 상단 중앙에 `Maple / Bold / 44`로 표시한다. `WarehousePresentationLogic.ApplyHeader`는 실행 중 형제 순서를 상단 바 → 제목 → 뒤로가기 → 홈 순서로 보정하고 공용 뒤로가기 버튼의 표시를 복구한다. 대원 상세·튜토리얼에서 넘어와도 창고의 뒤로가기와 ESC는 직전 방문으로 돌아간다. 하위 창이 열려 있으면 ESC는 그 창부터 닫으며, 처리 중 입력 제한은 유지한다. 비창고 화면의 공용 버튼 표시와 제목 배치는 해당 화면이 소유한다.

오른쪽 CurrentPanel은 400×620이며 이름 아래 120×120 장비 아이콘, 세로 스크롤 스탯, 테두리가 있는 각인 3행 순으로 구성한다. 스탯은 장비 bonuses의 실제 능력치·비율·공격 간격·사거리·속성 저항을 표시하고, 렌더링용 충돌체 수치와 원본 masterOptions 객체는 노출하지 않는다. 각인 3행은 MagicEngravingPresenterLogic.FormatSocketLine의 optionText를 재사용해 번호 접두사 없이 옵션·수치·티어 또는 빈 소켓을 표시한다. 하단에는 190×88 마법각인(왼쪽)·빨간 장비 판매(오른쪽)를 같은 높이로 배치한다.

장비 판매 확인(2026-10-10): 창고·장비 탭의 `EquipmentTab/ConfirmPopup`(640×420)은 판매 시 제목 `장비 판매`, `[이름] 장비를 판매합니다.`, `PriceRow`(판매 가격·메소 아이콘·금액), 가운데 빨간 `판매하기`, 우측 상단 X로 구성한다. 판매 가격은 서버 클라이언트 스냅샷이 장비마다 붙이는 표시용 `salePrice`(`PlayerClientSnapshotProjectorLogic.ProjectInventory`, 판매 보상 규칙과 동일, 저장 안 함)를 쓴다. `판매하기`는 바로 요청하지 않고 판매 창을 작은 최종 창(`ConfirmPopup/FinalConfirm`: "정말로 판매하시겠습니까?", 빨간 `판매하기`, X)으로 교체하며(방출과 같은 `SupportSwapToFinal`, 판매 창의 스포트라이트 막은 유지하고 최종 창 `Backdrop`은 투명), 최종 창의 `판매하기`만 `DismantleEquipment`를 보낸다. X·바깥 탭·ESC는 판매를 끝내고 바로 창고로 돌아간다(`SupportCancelEquipmentConfirm`). 성공하면 견적 금액을 공용 보상 획득 연출(`EQUIPMENT_SALE`, `장비 판매 대금`)로 한 번 보여 주고 창고로 돌아가며, 실패하면 보여 주지 않는다. 스포트라이트의 선택 카드 구멍은 GridView 재사용 셀 좌표 대신 그리드 틀·셀 크기·간격·스크롤 위치로 계산하고(`SelectedCellRect`, 화면 밖이면 구멍 없음), 막 타일은 단색 사각형(`SOLID_RUID`, Simple)이라 구멍 모서리가 직각이다. 장착 교체(`SWAP`) 확인은 같은 창을 쓰되 기존 제목·확인 문구로 한 번에 실행한다.

이 창은 `EquipmentTab` 아래에 작성돼 있어, 뒤에 그려지는 창고 그리드·상세·`WarehouseFilterDismissOutside`·`WarehouseBrowse`가 막 위에 올라와 버튼 클릭을 가로채고 아이템들이 밝게 남았다. 열 때 창(`Window`)의 마지막 자식으로 옮긴다(`PresentEquipmentConfirm`). 막은 전체 `Backdrop` 대신 `Shade/Tile1~12`로 선택한 아이템 카드와 상세 패널만 뚫어 밝게 둔다(`LayoutConfirmSpotlight`). GridView는 재사용 셀의 위치를 노출하지 않으므로 카드 사각형은 그리드 프레임·셀 크기·간격·스크롤 위치로 계산하고(`SelectedCellRect`), 스크롤로 가려진 카드는 뚫지 않는다. 측정할 대상이 없으면 전체 `Backdrop`으로 되돌린다.

2026-10-03 보정 사항은 다음과 같다.
- 홈 버튼: 창고·정비의 `DismissHomeButton`은 다른 허브 화면과 같은 `button-square` 바탕에 52px `icon-home`을 표시한다. 이 엔진은 기존 House/Roof 다각형 자식을 그리지 않아 빈 남색 사각형으로 보였으므로 해당 자식은 비활성화한다.
- 버튼 위치: `WarehousePresentationLogic.Apply`의 모드 전환은 뒤로·홈 버튼을 좌상단 앵커로 고정한 뒤 위치를 기록한다. 공통 L 배치가 앵커를 중앙으로 바꿔 둔 상태에서 좌상단 기준 값을 쓰면 두 버튼이 화면 가운데에 놓이기 때문이다.
- 빈 상세 패널: 장비를 선택하지 않으면 CurrentPanel은 제목만 표시한다. 레벨 칩·아이콘·스탯 스크롤·각인 3행은 기본 숨김이고, `RenderEquipmentDetail`이 선택 장비가 있을 때만 켠다(`patch_warehouse_detail_empty.cjs`).

OPEN_WAREHOUSE/OPEN_MANAGEMENT는 탭 전환 전에 로딩 상태를 설정해 이전 스냅샷의 선행 렌더를 막는다. 창고 EQUIPMENT 렌더와 아이템 선택은 대원 BuildMainView·스킬·레이더·숨겨진 대원 목록을 갱신하지 않고 장비 목록과 상세만 갱신한다. 창고/정비 Window의 크기·배율 변경은 모드가 바뀔 때만 적용한다.


창고 첫 진입의 GridView 셀은 여러 프레임에 걸쳐 생성될 수 있다. 목록이 활성일 때 그리드를 구성하면 채움 창을 열고, 각 셀은 생성·갱신 시점에 등록·클릭 연결만 즉시 처리한 뒤 MotionContent를 숨긴 채 내용물 채움을 대기열에 올린다. 늦게 생성된 셀도 같은 방식으로 합류한다. 장비·소모품 목록 루트는 분류 변경 시 숨기고 네이티브 풀 전체의 이전 모션을 취소한다. 첫 페이지 전체가 대기열에 올라간 뒤 동일한 셀 매핑을 다음 프레임에 다시 확인하고 공개하여 1번부터 펼친다.

창고 장비 능력치는 값이 0인 행(속성별 저항 포함)을 숨기고, 0이 아닌 양수·음수는 유효 숫자 12자리로 표시하여 작은 값을 0%로 반올림하지 않는다. 매우 작은 값은 지수 표기가 될 수 있다. 장비 상세 상단은 왼쪽 Lv.레벨, 패널 정중앙의 장비 이름, 오른쪽 P(물리)/M(마법) 배지 순서다. 레벨은 본문에 중복 표시하지 않는다. 배지는 54×48, 글자 크기는 28.8이며 P 배경은 빨간색, M 배경은 기존 짙은 파란색이다. 배지는 무기에만 표시한다. 무기 본문은 공격 방식 → 물리/마법 구분 → 해당 공격력 → 공격 간격 → 최종 사거리 → 치명타 → 속성/비중 순서다. 방어구·장신구 본문은 `NonWeaponStatLines`를 장비 선택창과 공유하여 물리/마법 피해 감소 → 기본 스탯/HP → 전투 고정 효과 → 속성 저항 → 탐험 효과 순서로 표시한다. 탐험 효과에는 테마·파티 합산 상한·최고값 적용 조건을 포함하며, 방어구·장신구에는 무기용 공격력·공격 방식·사거리·공격 간격·치명타 항목을 표시하지 않는다. 방어구·장신구의 0인 능력치 숨김 규칙은 유지한다. 배지에 마우스를 올리면 아래에 물리 공격·힘 또는 마법 공격·지능의 영향을 설명하는 한 줄 툴팁을 열며, 마우스 이탈·장비 선택 변경 시 닫는다.

### 장비 정렬·툴팁 크기 (2026-09-14)

창고 장비의 원본 순서는 BuildDynamicSelections의 공통 itemIdsBySlot에서 장비 레벨 오름차순 → templateId → 개별 itemId 순서로 구성한다. 창고는 이 원본에 탭별 필터·정렬을 적용한 표시 목록을 사용하며 카드의 선택·클릭은 해당 목록의 개별 itemId를 따른다. 정비 장비 선택 목록의 기본 순서는 유지한다. P/M 툴팁은 “물리 공격을 하며 힘의 영향을 받습니다.” / “마법 공격을 하며 지능의 영향을 받습니다.”로 축약한다. 표시할 때 현재 언어의 GetPreferredWidth/GetPreferredHeight로 실측하여 가로 32px·세로 20px 여백을 더하며, 텍스트 폭 1320px를 넘는 번역은 줄바꿈과 높이 확장으로 화면 안에 유지한다.

창고 소모품·재료·스킬석의 기본 순서는 ExpeditionMaintenanceGrowthItemPolicyLogic.DecorateGrowthSlots의 표시 등급 오름차순 → 카탈로그 sortOrder → itemId다. 등급은 하단 띠와 같은 GrowthItemCatalogLogic.ResolveItemGrade·GradeOrder를 사용한다. 개별 스킬석은 해당 스킬의 등급을 따른다. 보유량·사용 대상·슬롯 식별자는 유지하며 정렬은 화면 투영에만 적용한다(2026-10-08).

창고 여섯 탭은 WarehousePanels/List·Detail의 두 공용 배경을 공유하며 탭별 콘텐츠만 교체한다. 목록 배경의 가로 경계는 무기 탭 왼쪽~소모품 탭 오른쪽, 상세 배경은 재료 탭 왼쪽~스킬석 탭 오른쪽과 일치한다. 장비·소모품·재료·스킬석 그리드는 높이 704px, 고정 10열과 간격 10px를 공유한다. 뷰포트 자체를 공용 배경 안쪽으로 상하좌우 28px씩 넣고 GridView.Padding은 0으로 둔다. 카드 한 변은 (뷰포트 폭 - 간격 9×10px)/10으로 계산하여 첫 열 앞·마지막 열 뒤·상단에 같은 여백을 남긴다. ownsEntityLayout 포트로 두 창고 콘텐츠 서브트리를 공통 SafeContent의 재측정·가운데 정렬·GridView Refresh에서 제외하여, 창고 geometry만 위치와 크기를 소유한다. 고정 열 수·패딩·간격에 따른 실제 배치는 네이티브 GridView가 담당하며, 셀 크기 자동 맞춤 API는 공식 조회에서 확인되지 않아 ConfigureWarehouseGrid가 폭 변경 시 CellSize만 계산한다. 기존 112px 카드 내용은 MotionContent에서 셀 크기/112 배율로 맞추어 아이콘·배지·등급 띠를 함께 조절한다. 같은 크기의 셀 재사용은 진행 중인 등장 연출을 유지하고 폭이 바뀔 때만 다시 맞춘다. 목록의 스크롤바는 빈 목록에서도 숨기며 휠·드래그 스크롤은 유지한다. 현재 Maker의 GridViewComponent.ScrollBarVisible을 사용한다(내보낸 API 정의의 Visible은 실제 런타임 쓰기를 지원하지 않음). 패널 아래 바깥쪽 왼쪽에 정비 갤러리의 버튼 외형을 재사용한 필터와 등급 정렬을 각각 112×44px로 8px 간격을 두어 붙인다. 버튼 오른쪽 화살표는 표시하지 않으며 중심 앵커·피벗과 공용 패널 경계를 기준으로 배치하여 선택/재렌더 때 위치를 유지한다. 필터는 위로 펼쳐지는 UIDropdown이며 하나를 선택하면 즉시 적용하고 닫는다. 현재 선택 행은 밝은 배경·남색 글씨로, 나머지는 남색 배경·흰 글씨로 표시하며 전체도 같은 선택 규칙을 따른다. 필터·정렬 버튼의 자동 글자 축소/크기 맞춤은 끄고 9분할 보정 배율을 반영한 표시 글꼴 24px을 유지한다. 두 고정 버튼의 최초 보정 배율을 보관하고 SlicedButtonPresentationLogic.FrozenEntities에 등록하여 공통 chrome의 RestoreAll과 네이티브 텍스트 실측 yield 사이에도 글꼴·크기·배율이 되돌아가지 않게 한다. 드롭다운은 최종 높이와 활성화를 적용한 뒤 Refresh하며 재사용 셀의 늦은 OnClear가 다른 인덱스의 새 글자를 지우지 않는다. 바깥 클릭으로도 닫히며 별도 체크 팝업·어두운 배경은 없다. 무기는 전체/검/활/지팡이의 4개 선택이다. BuildEquipmentGrid는 저장 레코드를 수정하지 않고 weaponReachType(없으면 공용 ResolveWeaponType 분류)을 표시 DTO에 전달한다. 구형 대검은 검, 완드·로드·포커스는 지팡이로 표시 분류하고 그 밖의 구형 무기는 전체에서 보존한다. 방어구·장신구·소모품·재료·스킬석은 전체/일반/희귀/영웅/전설/궁극 중 하나를 선택한다. 장비 등급 필터는 하단 띠와 같은 두 레벨 단위의 LevelGrade를 사용한다. 정렬 버튼은 등급 오름차순·내림차순을 전환하며 장비는 레벨, 성장 아이템은 GradeOrder 순이고 같은 값 안에서는 기존 종류/ID 순서를 유지한다. 필터·방향은 여섯 탭별 클라이언트 메모리에 따로 유지하며 재접속 저장 필드를 추가하지 않는다. 필터 변경은 선택 상세를 비우며 정렬 변경은 아이템 ID로 선택을 유지한다. 닫기·화면 이동 때 드롭다운만 닫고 조건은 유지한다. patch_warehouse_browse_controls.cjs는 이전 체크 팝업을 제거하고 그리드 전체 높이를 복원한다. UIDropdown은 재사용 셀의 사용자 컴포넌트를 GetComponent로 조회하고 종료 시 이벤트 연결을 해제한다(2026-10-08).

이전 표시 변경 검증(2026-10-08): 창고 회귀 8건(기존 분류·정렬·6탭 격리·배경 순서, 사용 불가 소모품 숨김/수량/상태 코드와 셀 재사용 연출 포함), 기존 보유품/선택 10건, 기본 등급 정렬·우편 아이콘 2건과 빌더 반복 패치 검사를 통과했다. 필터·정렬 버튼은 동일한 112×44px이며 빌더가 두 104×104px 셀·패딩 0·전체 높이 736px·공용 패널 경계·우측 상단 OwnedCount를 확인했다. Maker는 계정 로드 완료 뒤 Navigate(OPEN_WAREHOUSE)의 MODAL/MANAGEMENT 소유권과 화면 활성 상태를 확인했다. WH_CARD_CHECK에서 두 버튼의 표시 폭/높이는 각각 69.3446/27.2425로 일치했다(엔진 좌표 단위이며 실제 화면 픽셀로 해석하지 않음). WH_TABS_PASS는 장비·성장 목록의 뷰포트 왼쪽 275.9195, 104×104px 셀·패딩 0·스크롤바 Hide·10열을 6개 탭에서 확인했다. 재사용 셀의 GetWorldCorners는 부모의 네이티브 GridView 이동 전 좌표를 반환한 사례가 있어 셀 위치의 최종 증거로 쓰지 않았고, 두 뷰포트의 경계·내부 패딩·카드 로컬 크기/중심 앵커와 계산한 열 너비를 함께 검사했다. WH_DETAIL_PASS는 시간가속기 4개와 숙련의 돌 3개의 사용 버튼 숨김, 영문 상태 코드 없는 본문, 우측 상단 수량을 확인하고 사용 가능한 혼돈 주문서의 버튼을 유지했다. 재료 4행에서도 수량 표시와 사용 버튼 숨김을 확인했다. 스킬석은 계정 보유 0이므로 빈 목록/수량 숨김/스크롤바 Hide 경로를 검사했다. WH_LAYOUT_DETAIL_PASS의 sixTabs·inventoryUnchanged·emptyBarsHidden·equalButtons·cardBounds는 모두 true였다. WH_FINAL_UI_PASS는 필터 열기/바깥 닫기 3회에서 위치 유지·동일 버튼 크기·공용 배경/헤더가 LargeScreenSurface 위에 있음·보유량 보존을 확인했다. 최종 Maker build Error 0이며 최종 검증 구간의 런타임 오류는 없었다. 계정 저장 형식·보유량·영수증·공유 DB 변경은 없으며 실제 소모/장착/저장 명령을 보내지 않았다.

필터·폭 맞춤 보완 검증(2026-10-08): 호스트 창고 회귀 11건·기존 보유품/선택 10건과 빌더 검사를 통과했다. 공식 API 조회의 GridViewComponent는 CellSize·FixedCount·FixedType·Padding·Spacing을 제공하며 직접적인 셀 자동 크기 속성은 확인되지 않았다. Maker 새 Play의 계정 로드·본부 전환 뒤 Navigate(OPEN_WAREHOUSE)의 소유권/활성을 확인하고 최초 방어구 드롭다운에서 6행·궁극 글자·전체 1행 하이라이트, 희귀 선택 후 재열기에서 희귀 1행 하이라이트를 확인했다(WH_MENU_FULL_PASS). 무기/방어구 왕복 및 6개 탭에서 BestFit/SizeFit=false와 보정 배율을 포함한 글꼴 크기 24.00000016을 유지했다. WH_FITTED_GRID_PASS는 뷰포트 폭 1215.5676에서 10열·카드 한 변 110.15675·간격 10·좌우/상단 총 여백 24px을 확인했다. 호스트는 폭 680/956/1215.568/1600과 복귀 크기에 대해 같은 폭 채움/10열/대칭 패딩을 검사했다. WH_REFINEMENT_PASS의 최초 목록·하이라이트·고정 글꼴·10열 폭 맞춤·균등 여백·보유량 보존은 모두 true였고, 반복 열기 8회에서도 6행의 글자가 모두 유지됐다. 최종 Maker build Error 0·런타임 오류 0. 계정/공유 DB·아이템 ID·수량·사용 명령의 변경은 없으며 저장이나 실제 소모/장착을 실행하지 않았다.

창고 카드 배치/등급 띠/등장 순서 보완(2026-10-08): 2026-10-07 커밋 04b6a1bf의 카드 내용 112×112와 GradeFrame 108×17·y=-42.5를 기준으로 비교했다. 등급 띠는 바깥 셀의 변경된 크기가 아니라 실제 GradeFrame 부모의 내부 좌표 공간을 기준으로 그린다. 카드 전체의 셀 맞춤 배율이 띠에도 한 번만 적용되며, 재생성 빌더도 같은 부모 공간을 따른다. 현재 Maker의 GridView 원본/복제 셀은 RectSize 직접 변경 뒤에도 작성 크기 83.4px을 유지하므로 그 값을 바꿨다고 가정하지 않는다. 109.35675px 셀에서는 루트 UIScale=셀 크기/작성 크기, MotionContent UIScale=작성 크기/112로 시각 크기와 클릭 영역을 함께 맞춘다. 두 배율의 곱은 셀 크기/112이며 중앙 앵커가 실제 부모 크기와 일치해 약 12.98 UI 단위의 왼쪽·위 치우침을 없앤다. 원본과 재사용 셀에 같은 규칙을 적용하고 동일한 루트 배율이 유지되면 진행 중인 내부 등장 연출을 다시 맞추지 않는다. 창고의 순차 등장은 한 화면에 보이는 첫 페이지의 모든 셀이 등록/Stage되고 동일한 매핑이 다음 프레임까지 유지될 때까지 목록 루트를 숨긴 뒤 공개하고 slotIndex 1부터 시작한다. 준비 완료는 해당 창의 수명 동안 유지하므로 첫 카드가 byKey에서 빠져도 다음 카드가 멈추지 않는다. 늦게 도착한 좌측 상단 셀을 다른 셀이 앞지르지 않으며, 정렬 갱신은 이미 닫힌 등장 창을 다시 열지 않는다.

최종 배치/전환 검증(2026-10-08): 호스트 창고 회귀 14건·글꼴/9분할 회귀 11건·등급 띠 회귀 6건·기존 보유품/선택 10건, 창고 빌더 검사와 등급 빌더 3건을 통과했다. Maker에서 실제 첫 카드의 왼쪽·10번째 카드의 오른쪽·첫 카드의 상단 여백을 측정한 WH_CARD_GUTTERS_FINAL은 모두 17.33618164로 일치했다(엔진 좌표 단위, 물리 픽셀로 해석하지 않음). 원본 직사각형 쓰기만으로 맞았다고 가정했던 중간 검사는 실패했으며 최종 근거로 쓰지 않는다. 원본 직사각형 83.4가 유지되는 네이티브 상태에 맞춰 루트/내부 배율을 분리한 뒤 시각 영역과 클릭 직사각형을 함께 확인했다. GradeFrame은 내부 108×17·y=-42.5와 108×17 래스터를 유지했다. 정렬 4회·무기/방어구 왕복 및 6탭 전환 도중 WH_TRANSITION_REPAIR_PASS의 608개 표본에서 두 하단 글꼴 크기는 24.00000016으로 일정하고 그리드 왼쪽 경계도 285.82589722로 일정했으며 errors=0이었다. WAREHOUSE_REVEAL 9개 창(13/13/13/13/13/3/4/4/13개)의 로그는 모두 1부터 연속 오름차순이었다. 최종 Maker build Error 0·런타임 오류 0이며 보유량/ID·저장 스키마·공유 DB를 변경하거나 소모/장착 요청을 실행하지 않았다.

창고 성장 아이템 상세의 보유 수량은 OwnedCount로 우측 상단에 표시하고 본문에서는 중복하지 않는다. 지역 정책에 따른 무료/유료 수량 구분은 해당 수량 표시에서 유지한다. USE_UNSUPPORTED·CHARACTER_REQUIRED 같은 내부 상태 코드는 본문에 표시하지 않으며 DTO의 disabledReason과 사용 검증은 유지한다. 소모품 탭에서 usable=false인 품목은 사용 버튼의 Entity와 ButtonComponent를 모두 숨긴다. 재료에서도 사용 버튼을 표시하지 않으며 다른 탭의 기존 대상 선택 진입 조건은 유지한다. 선택을 비우면 수량·아이콘·설명·사용 버튼을 함께 숨긴다.

공용 배경 표시 순서 보정(2026-10-08): `ApplyWarehouseGeometry`는 불투명 `LargeScreenSurface`를 첫 번째 형제로 고정하고 `WarehousePanels`를 그 위에 둔다. 기존처럼 공용 패널을 무조건 첫 번째에 두면 이후 공통 헤더 배치가 `WarehouseHeader`를 두 번째로 옮겨 전체 배경이 세 번째에서 두 패널과 파란 헤더를 가렸으므로, 좌표·필터 검사만으로 표시 정상화를 판정하지 않는다. 공용 컨테이너는 CanvasGroup과 두 배경 자식만 그리며, Maker가 이전 패널의 SpriteGUIRenderer를 남긴 경우에도 런타임에서 해당 렌더러를 비활성화한다. 회귀는 실제 배치 메서드와 후속 헤더 재배치의 반복 순서를 검사한다.

표시 순서 검증: 호스트 회귀 6건과 빌더 검사 통과, 최종 Maker build Error 0. 로드 완료·OPEN_WAREHOUSE 소유권 확인 뒤 WH_SKIN_FIXED의 SETTLED/FINAL_IDLE는 surface=1·panels=2·header=3, 6개 탭에서 공통 헤더 재배치를 강제한 뒤에는 surface=1·panels=3·header=2였다. 두 배경 렌더러가 활성·불투명이고 헤더 RUID/불투명도도 유지되며, 공용 컨테이너 렌더러는 비활성이다. WH_SKIN_FIX_PASS는 sixTabs/laterHeaderPass/idleStable/inventoryUnchanged가 모두 true였다. 본부에서 창고로 다시 진입한 WH_SKIN_REENTER_PASS도 surface=1·panels=2·header=3을 확인했다. 이전 검사에서 컨테이너에 렌더러가 전혀 없다고 가정한 assertion은 Maker가 이전 컴포넌트를 남겨 실패했으며 성공 근거에서 제외했다.

### 메인 헤더·버튼 스타일 (2026-09-14)

원정대 레벨 원은 `node-ring` 파츠의 청색 바탕과 민트색 Radial360 Fill로 구성한다. `ExpeditionHeaderUILogic.UpdateExperienceRing`이 실제 progression.fill(0~1)을 FillAmount로 적용하며 기존 PolygonGUI는 비활성화한다. 레벨 숫자는 `LevelRing/Value/Label` 자식 TextGUI로 표시한다. 창고 버튼은 상점 버튼의 TextGUI 스타일을, 이적시장 버튼은 시설 바로가기의 연맹 버튼 스타일을 공유한다.

Maker 전용 `SkillShowcaseButton`은 시설 바로가기의 왼쪽 열에서 미니게임 테스트 버튼 위에 배치한다. 기준 위치는 (405, -42), 크기는 244×98이며 `UISafeContentLayoutLogic`의 PRODUCT_HOME 배치에 포함하여 다른 시설 버튼과 같은 가로 위치·너비 보정을 받는다. 시연실 스킬 목록 행은 본부에서 청색 입체 버튼을 색조 없이 쓰고, 선택 행만 노란 선택 파츠와 남색 글씨로 바꾼다(2026-10-03, 기존 짙은 남색 색조 제거). Maker 전용 사운드 시연도 같은 블루스카이 구성이다: `panel-content` 배경·상세 패널, 청색 안전 9분할 버튼(흰 글씨), 남색 본문, 설정 화면과 같은 단색 트랙·민트 채움 음량 슬라이더(공용 게이지 정책)를 쓰고 선택한 분류·세부 분류·목록 행만 노란 선택 파츠로 바꾼다(`patch_sound_showcase_blue_sky.cjs`).

본부 개발용 아래 행은 배경 시연(341, -146.6187)과 미니게임 시연(469, -146.6187)을 각각 116×94로 나눈다. 두 버튼 모두 `UISafeContentLayoutLogic`의 PRODUCT_HOME 폭 보정에 포함하고 기존 세로 위치 보정을 유지한다. `build_background_showcase.cjs`가 재생성 시 같은 배치를 적용하며 배포 환경에서는 표시하지 않는다.

2026-10-06: 사운드 시연의 효과음 세부 분류 7번째 버튼은 `영입`이다. 01~10번 영입 성공 후보를 한국어·영어 이름과 원본 설명으로 비교하며 기존 재생·정지·반복·이전·다음·음량을 사용한다. `RECRUIT_PREVIEW_01~10`은 시연용이고 실제 영입 성공 효과음은 03 오케스트라 팡파르로 확정했다. 두근거림과 편지 뜯기 소리는 유지한다.

### 장비 카드 레벨 표시 (2026-09-14)

장비 카드의 MotionContent/LevelBadge는 왼쪽 위 안쪽 7px 위치에 Lv.N을 표시한다. 짙은 반투명 60×28 배경·흰색 굵은 20px 글씨(공간 부족 시 최소 16px)를 사용하며 아이콘보다 높은 displayOrder=50으로 렌더링한다. BuildEquipmentGrid가 equipmentLevel(없으면 minLevel, 기본 1)을 전달하고 ApplyEquipmentGridTile이 가상화 셀 갱신마다 문구를 갱신한다. 창고와 정비의 M 장비 선택 카드가 같은 표시를 공유한다.

### 로딩바 표시와 본부 바인딩 보정 (2026-09-15)

`IllustratedLoadingLogic.SetProgress`는 `FitLoadingChrome`이 안전 영역에 맞춘 로딩바 영역을 유지하고 왼쪽부터 수평 FillAmount로 노출한다. 진행률에 따라 이미지 폭을 바꾸지 않아 시작점이 이동하지 않는다. `HeadquartersUIViewBindingLogic.HistoryButton`은 탐험하기 화면의 현행 HistoryButton UUID를 사용하며 삭제된 HOME 버튼을 참조하지 않는다.

### 정비 목록 등장과 보조 창 배치

- 정비·창고는 개별 렌더에서 창 배율 및 제목 위치를 원래 값으로 되돌리지 않는다. 제목 배치는 UILargeScreenLayoutLogic이 소유하며, 아바타 적용 등 지연될 수 있는 본문 처리 전에 확정한다.
- MaintenanceDetailLayoutLogic.ArmGalleryReveal은 대원 목록의 진입·탭 전환·필터/정렬 변경에서 템플릿과 풀 전체의 `MotionContent.Enable=false`를 먼저 적용하고 채움 창을 연다. `Render`의 `Refresh` 반환은 공개 조건이 아니다. 새 목록 구성이 끝나고 첫 페이지의 모든 순번이 Stage된 뒤 셀 배정이 다음 프레임까지 유지되어야 `IsMemberPageReady`가 가림을 푼다. 각 카드는 숨긴 채 이름·상태·초상화를 준비하고 1번부터 하나씩 활성화한다. 초상화 로딩 지연은 뒤 카드도 기다리게 하며, 리소스 실패는 이전 외형을 숨긴 빈 초상화로 처리한다. 순차 공개가 끝나면 스크롤을 허용한다. 교관 목록은 기존대로 표시 영역의 셀 준비 후 0.035초 간격의 ALPHA 연출을 사용한다. GridView의 셀 좌표·크기는 유지하고 감소 모션 설정을 따른다. 빈 대원 목록은 데이터 로딩과 새 목록 구성이 끝난 뒤 공개한다.
- 우편함·이벤트·설정 제목은 Maple Bold 44, 상단 중앙(-40)에 배치한다. 우편함은 좌측 종류 탭 아래 목록, 우측 상세 영역으로 분리하며 기존 목록 제목은 숨긴다. 이벤트 목록은 헤더 아래 90의 상단 여백부터 행을 배치한다.
- 설정 언어 펼침 화살표는 버튼 오른쪽에 고정한다. 음량 슬라이더는 등록된 손잡이·채움 이미지를 사용하며 값과 저장 경로는 기존 UISlider 계약을 유지한다.

### 셸 우선 카드 순차 채움 (2026-09-30)

창고 분류 버튼은 선택 정리·상세 갱신보다 먼저 `BeginCategoryChange`로 기존 양쪽 카드 풀의 `MotionContent.Enable=false`를 적용한다. 분류 처리 중 이전 셀 콜백은 표시하지 않고, 후속 클릭이 들어오면 이전 클릭의 나머지 처리를 폐기한다. `StageHidden`은 비활성 카드에 해당 탭의 아이콘을 채우며, 채움이 끝난 다음 프레임 이후 1번부터 자기 순서에 도달한 카드만 켠다. 채움 중의 알파 복원은 표시 허가가 아니다. 긴 프레임에도 창고 카드는 한 번에 하나씩 공개하며, 취소된 채움이 카드를 다시 켜지 않는다.

창고 준비 완료 판정은 새 목록의 `TotalCount`와 `Refresh` 설정이 끝난 뒤에만 시작한다. 템플릿 준비 중 실행이 다음 프레임으로 넘어가더라도 갱신 전 0개를 빈 목록의 준비 완료로 확정하지 않는다(`equipmentRevealConfigured`/`storageRevealConfigured`).

정비하기(대원 갤러리)·창고(장비·소모품)·상점은 카드를 제외한 배경·틀·헤더·탭·재화 표시를 route 중 즉시 그리고, 카드 내용물은 `UIProgressiveFillLogic`이 화면 교체가 끝난 뒤 채운다. 화면은 `Open(owner, ready)`로 채움 창을 열고 카드마다 `Stage(owner, card, fill)`을 호출한다. Stage는 카드에 CanvasGroup을 보장하고 `CARD_FILL_IN` 시작 자세(알파 0·크기 0.9)로 숨긴 뒤 채움을 대기열에 올린다. 채움 창이 없으면 즉시 채우므로 스크롤 재사용·선택 변경·후속 응답은 기존처럼 바로 반영된다.

- 채움(로딩)과 등장은 분리된 두 대기열로 진행한다. 둘 다 `_UITransitionStatusLogic:IsIdle()`과 화면의 ready 조건(정비는 로스터 로딩 완료)이 참일 때만 움직인다.
  - 채움 대기열: 매 프레임 앞에서부터 `UI_PROGRESSIVE_FILL_CARDS_PER_FRAME`장을 꺼내 원래 자세로 되돌리고 채운 뒤, 채워진 자세에서 다시 `CARD_FILL_IN` 시작 자세로 숨겨 등장 대기열에 넣는다. 등장을 기다리지 않으므로 화면이 열리면 모든 카드가 몇 프레임 안에 로딩을 시작한다(정비 초상화 리소스 요청도 이때 나간다). 채움은 실행 시점의 최신 데이터를 읽는다.
  - 등장 대기열: 채워진 카드를 화면 순서대로 한 장씩 `CARD_FILL_IN`으로 등장시킨다. 첫 카드는 채워지는 즉시, 이후 카드는 `UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS` 간격으로 나오며 카드가 많으면 전체가 `UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS` 안에 들도록 간격을 줄인다. 간격이 한 프레임보다 짧으면 한 프레임에 여러 장을 등장시켜 프레임률과 무관하게 이 시간을 지킨다.
  - 일반 `WaitFor(owner, card, readyEntity)`는 대상 활성화 또는 `UI_PROGRESSIVE_REVEAL_WAIT_SECONDS` 경과를 기다린다. 정비 대원 카드는 `WaitUntil`로 현재 방문·셀 요청의 초상화 준비 완료와 그 다음 프레임을 확인하며 시간 제한으로 먼저 등장하지 않는다. `ApplyVisible`은 비활성 부모의 리소스를 요청하지 않으므로, 이 카드에 한해 `PreloadAppearancesDetailed` → 현재 요청 확인 → `Apply`를 사용한다. 로딩 완료 콜백은 카드 자체를 켜지 않는다.
  - `RevealWithFirst(owner, panel)`로 지정한 곁 패널은 줄에서 빠져 창의 첫 카드와 같은 프레임에 등장한다. 첫 카드는 이 패널의 `WaitFor` 대상도 함께 기다린다. 정비 Quick 패널은 이 경로를 사용하지 않고 흰색 바탕을 항상 표시하며 내용만 대원 선택 뒤 표시한다. 카드가 하나도 오지 않으면 창의 유예가 끝날 때 단독으로 등장한다.
- 같은 카드가 채워지기 전에 다시 Stage되면 대기열 위치를 유지하고 채움만 교체한다. 채워졌지만 아직 등장하지 않은 카드는 숨긴 채 다시 채우고 차례를 유지한다. 이번 창에서 이미 등장한 카드는 다시 숨기지 않고 즉시 채운다.
- 정비 대원의 표시·클릭 영역은 네이티브 셀 아래 `MotionContent`에 둔다. 네이티브가 셀 루트를 켜거나 모션 취소가 알파를 복원해도 공개 전 내용은 비활성 상태다. `StageHidden` 카드는 긴 프레임에도 프레임당 최대 한 장만 공개한다. 같은 대원·외형의 일반 갱신은 재등장 없이 반영하고, 셀 재사용은 `CancelCard`로 이전 채움·등장·초상화 요청을 버린다. 이전 순번의 늦은 `OnClear`는 새 바인딩을 지우지 않는다.
- 첫 페이지는 `RequireOrder(owner, 1, needed)`로 다음 공개 순번을 유지한다. 준비 확인 뒤 네이티브가 셀을 회수해도 뒤 순번이 추월하지 않으며, 셀이 다시 배정될 때까지 채움 창을 유지한다. 실제 공개 뒤에만 다음 순번으로 진행한다.
- 새 셀 생성 시 네이티브가 `OnRefresh`의 순번 배정 전에 자식의 `Enable`을 켜는 경우가 있다. 이때는 목록 루트의 `GroupAlpha=0` 가림을 유지하며, `StageCard`가 내용물을 다시 비활성화한 뒤 첫 페이지 준비를 완료한다. 따라서 초기 활성화 이벤트만으로 화면 노출을 판정하지 않고, 실제 발생 엔티티·현재 바인딩·목록 가림 상태를 함께 확인한다. 2026-10-09 Maker 최초 진입에서 미바인딩 12개 셀이 모두 가림 안에서 활성화된 뒤, 현재 이름·초상화를 가진 카드 1~12번이 순차 공개됨을 확인했다.
- 그리드 카드는 Stage 직후 `Order(owner, card, index)`로 화면 순서(정비는 로스터 순번, 창고는 칸 번호)에 맞춰 채움·등장 대기열 자리를 잡는다. 재방문 시 셀 바인딩 표를 순회하는 순서나 GridView의 셀 전달 순서와 무관하게 왼쪽 위 카드부터 로딩·등장한다. 순서가 없는 카드(정비 Quick 패널)는 순서가 있는 카드들 뒤에 도착 순으로 처리한다.
- 두 대기열이 모두 빈 채 `UI_PROGRESSIVE_FILL_GRACE_SECONDS`가 지나면 창을 닫고(데이터 적용 같은 긴 한 프레임이 유예를 소진해 다음 프레임에 붙는 GridView 칸을 놓치지 않도록 프레임마다 최대 등장 간격 하나만 센다) `DE-UI PROGRESSIVE_FILL_DONE owner=<owner> cards=<n> firstAfter=<초> lastAfter=<초>`를 남긴다(first/last는 첫·마지막 등장 시각).
- 창고는 정비와 같은 화면 루트를 쓰므로, 창고 탭(`EQUIPMENT`/`GROWTH_ITEMS` 등)으로 전환할 때 `MaintenanceDetailLayoutLogic:HideGalleryShell()`이 대원 갤러리·MemberChrome·DetailDim을 즉시 숨기고 `MANAGEMENT_GALLERY` 창을 취소한다. 창고 데이터 로딩 중에는 `Render`가 조기 반환하므로, 이 처리가 없으면 직전 정비 방문의 갤러리가 로딩 동안 보인다.
- `OPEN_WAREHOUSE` 진입은 매번 `ExpeditionMaintenanceGridPresenterLogic:PrepareEquipmentReveal()`로 장비 목록 루트를 먼저 숨긴다. 재방문은 탭(`EQUIPMENT`)과 분류(`WEAPON`)가 그대로라 탭·분류 변경 경로가 reveal을 다시 걸지 않으므로, 이 처리가 없으면 직전 방문의 카드가 보였다가 로딩 뒤 사라지고 다시 등장한다.
- 창고 장비·소모품 목록 루트는 첫 페이지 전체가 Stage되고 같은 셀 매핑을 다음 프레임에 다시 확인한 뒤 `IsWarehouseRevealReady`에서 공개한다. 첫 셀의 Stage나 `Refresh` 직후에는 공개하지 않는다. 취소 전에 루트를 숨기고 네이티브 풀 전체의 카드 모션을 취소하므로 캐시에서 빠진 셀의 이전 타이머도 중간 카드를 노출하지 못한다. 준비 중에는 `UseScroll=false`로 입력 스크롤을 잠그며, 이미 예약된 스크롤이 위치를 바꾸면 첫 페이지로 복구해 준비를 재개한다. 루트 공개 시 스크롤을 다시 허용한다. 새 등장 창을 여는 재진입은 같은 목록이어도 스크롤을 1번으로 재설정하며, 일반 수량·선택 갱신은 기존 스크롤을 보존한다. 빈 목록만 구성 직후 틀을 공개하고 스크롤 잠금도 해제한다.
- GridView는 새 셀을 템플릿(`ItemEntity`)의 현재 상태로 복제하고, 콜백보다 먼저 그릴 수 있다. 창고 첫 진입처럼 셀이 두 번에 나뉘어 생성되면(첫 5칸 뒤 나머지) 목록 공개 뒤에 태어난 셀이 한 프레임 보였다. 그래서 창고 두 그리드의 템플릿 `MotionContent`를 알파 0으로 두어(`SupportHideTemplateContent`) 모든 셀이 숨긴 채 태어나게 하고, Stage 직전에만 보이는 기본 자세(알파 1)로 되돌린다(`SupportRestoreBornHidden`, 재생 중이거나 채움 창에 대기 중인 셀은 제외). 채움을 기다리는 셀을 GridView가 재사용해 숨김 자세가 풀린 경우 Stage가 다시 숨긴다.
- 정비 갤러리의 빈 로스터 안내(`Gallery/Empty`)는 스냅숏이 있을 때만 켠다. `PrepareShell`은 진입 시 이를 끄므로, 부팅 중 데이터 없이 돈 렌더가 켜 둔 안내가 첫 진입 로딩 동안 카드 영역 가운데에 보이지 않는다.
- 화면 이탈·세션 종료·분류 변경은 `Cancel(owner)`로 남은 채움을 버리고 숨긴 카드 자세를 복원한다. owner는 `SHOP`, `MANAGEMENT_GALLERY`, `WAREHOUSE_EQUIPMENT`, `WAREHOUSE_STORAGE`이다.
- 상점은 카드 표시 여부만 즉시 정하고 아이콘·문구·가격·첫 구매 배지는 카드별 채움(`RenderProductCard`)으로 넘긴다. 탭을 바꾸면 새 창을 열어 카드가 다시 순차 등장한다.
- `PresentationAssetCatalogLogic:GetRuid`는 세션 중 불변인 카탈로그·플랫폼 기준으로 해석한 RUID를 키별로 기억해, 탭·카드마다 반복되던 항목 복사와 변형 fallback 탐색을 생략한다.

- 2026-09-16 안전 영역 정렬: `UILargeScreenLayoutLogic.Apply`의 모든 L 화면은 안전 영역 중앙과 전체 폭으로 배치한다. 비대칭 좌우 여백을 본문 폭에서 중복 차감하지 않는다. 전체 화면 배경·상단 장식만 실제 화면 중심 오프셋을 사용한다. 본부 자원 3종은 하나의 `ResourceChip` 배경으로 감싸며, 차원결정 숫자 오른쪽 여백을 줄인다. 미니게임 테스트·운영 버튼은 시설 패널 하단 안쪽에 배치한다.

메인 상단은 왼쪽에 레벨·마크·이름, 중앙에 자원 3종과 ResourceChip, 오른쪽에 이벤트 → 우편 → 설정 순서로 배치한다. 에너지 수치 오른쪽에는 흰색 원 안에 투명한 `+` 공간이 있는 `EnergyPurchaseButton`(40×40)을 두고, 누르면 `ScreenRoot/EnergyPurchasePopup`(Dim + 760×600 패널: 현재→구매 후 에너지, 차원결정 사용·보유, `-`/`+` 수량, 취소·구매)을 연다. `HeadquartersEnergyPurchaseUILogic`이 수량을 1~구매 가능 최대(보유 상한·차원결정 중 작은 쪽)로 제한하고 성공 시 HUD를 서버 응답으로 갱신한다. 보유 상한에 도달하면 `+` 버튼은 비활성화된다. 양끝은 안전 영역에서 24 UI 단위 안쪽에 맞추고 서버 상태는 오른쪽 아이콘 묶음 왼편에 둔다. 자원 3종·ResourceChip·결정 툴팁 영역은 HOME 탭에서만 켜고 챔피언십·연맹·기록 등 본부의 다른 탭에서는 `HeadquartersNavigationSupportLogic.ApplyNavigationChrome`이 끈다(2026-10-03).
에너지 구매 팝업 안의 수량 `-`/`+`는88×88이며 가운데 수량 폭152로 좌우16 간격을 유지한다. 구매 가능 수량·가격·보유 상한 검사는 기존 서버 계약을 따른다. 2026-10-03부터 이 팝업과 상점 구매 확인창은 단색 크림 패널 대신 허브 팝업 입체 파츠를 쓴다. 창은 `panel-window`, 제목 띠는 `header-window-soft-blue`, 수량 `-`/`+`는 `button-square`, 요약·비용 칸과 아이콘 틀은 `panel-content`다. 취소는 `button-secondary-safe`, 구매는 노란 `button-accent-safe`에 남색 글씨다(`patch_energy_purchase_blue_sky.cjs`, `patch_shop_confirm_blue_sky.cjs`). 상점 확인창의 수량 버튼은 라벨 없이 빈 사각형으로 저작되어 있었으므로 `-`/`+` 글자를 넣었다. HOME 차원 결정 툴팁(`Window/CrystalTooltip`)과 탐험 출발 화면의 수동 탐험 긴급 처리 확인창(`ManualEmergencyConfirmRoot`)도 SimpleFantasy 패널·버튼에서 같은 파츠로 바꿨다(`patch_hub_legacy_popups_blue_sky.cjs`). 확인 버튼은 진행 중 수동 탐험을 정리하므로 빨간 `button-danger-safe`를 유지한다. 이 확인창은 `ScreenRoot`에서 배경 `Dim`과 전체 화면 `Window` 사이에 저작되어 있었다. 그래서 열어도 탐험 출발 창 뒤에 가려져 긴급 처리를 확정할 수 없었다. 지금은 `Dim → Window → ManualEmergencyConfirmRoot` 순서로 맨 위에 그린다. 상점 확인창의 비용 두 줄은 `panel-content` 테두리에 걸리지 않도록 카드 안쪽 44에서 시작한다. 이적시장 캐릭터 상세(`DetailPanel/InfoScroll`), 문의 안내 팝업 본문, 운영 관리 플레이어 목록의 스크롤바는 기본 20px 회색 막대 대신 드롭 목록과 같은 8px 반투명 손잡이(트랙 없음)다(`patch_thin_scrollbars.cjs`).

로딩 진입은 처음부터 불투명한 StartupBlackout으로 전체 화면을 가린다. 이미지 준비·해상도 샘플 안정 및 실제 그림 위치/크기·뷰포트 0.5초 안정, 화면 덮기 보정 완료 후 가림막을 페이드 없이 즉시 해제한다. 로딩 중 뷰포트가 바뀌면 보정 전에 다시 가린다. 본부 리그 표의 열 제목은 ColumnName/Played/Points/Score로 분리하여 기존 데이터 열과 같은 가로 영역에 중앙 정렬한다. 데이터 행의 위치는 유지한다.

이 초기 배치 대기는 `UIViewportLayoutLogic`이 단독 소유한다. 로딩 흐름은 준비 값을 전달하고 공개·취소 시 배치 대기를 종료하며, 최종 페이드 중의 뷰포트 변경은 초기 가림막을 다시 켜지 않는다. 대기 시간·타임아웃·화면 전환 의미는 기존 계약을 유지한다.


### 본부 Blue Soft Volume 테마 적용 (2026-09-18)

`HeadquartersUI.ui`의 HOME은 `03-blue-soft-volume.png`를 기준으로 `ui-parts-v1`의 패널·버튼·아이콘을 조립한다. 등록 RUID와 원본 경로는 `Docs/Assets/HomeBlueSoftVolumeAssets.json`이 관리한다. 기존 버튼 UUID·이벤트·서버 데이터 표시는 유지하며, 아이콘 자식은 RaycastTarget=false다. 리그 표·시설 바로가기·하단 6개 메뉴의 기존 구성을 유지한다. 선택 행은 `HeadquartersLeaguePresenterLogic.RenderRows`의 isPlayer에 따라 금색 테두리를 포함한 `home-ref-row`를 흰색 틴트로 표시한다. 엔진 Outline은 사용하지 않는다. HOME 차원결정 아이콘은 테마 RUID를 사용하며 수치는 기존 재화 projection을 따른다.

HOME의 기준 표면·장식은 `assets/home-reference/home-ref-*.png`이며 등록 목록은 `HomeBlueSoftVolumeAssets.json`을 따른다. 패널은 `create_home_reference_surfaces.cjs`의 SVG 원본을 사용하고, 시설 내부 버튼은 레퍼런스 기반 imagegen 배경 `home-ref-button-volume-v2.png`를 사용한다. 상단 #43649E→#324870 및 순위표·시설 본문의 승인된 색을 유지한다. 버튼의 밝은 안쪽 림과 연속적인 둥근 베벨, 얕은 하단 음영으로 입체감을 표현하고, 창·시설 패널은 청회색 외곽선과 흰 안쪽 선을 분리한다. HOME 중앙 ContentRoot는 1488×798, 중심 y=21이며 기존 834 높이에서 축소하여 상단 바와 하단 Dock 사이에 각각 18 UI 단위의 간격을 둔다. 중앙 순위표·시설·리그 버튼만 798/834 비율로 세로 조정하고 하단 내비게이션은 유지한다. 하단 6개 내비게이션은 기존 `button-secondary`, 리그 진행하기는 기존 `button-primary` RUID로 복원하여 원본의 광택·볼록한 베벨을 유지한다. 이 7개는 RGBA(1, 0.98, 0.94, 1)의 약한 색상 보정만 적용하며 hover/pressed 상태도 같은 색 비율을 유지한다. 나머지는 Simple·흰색 틴트로 적용하고 선택 행을 포함하여 추가 Outline/DropShadow는 끈다. 다른 화면의 공용 파츠 RUID는 변경하지 않는다.

UI 재생성 시 기존 본부/알림 빌더 이후 `node tools/msw/builders/patch_home_blue_soft_volume.cjs`를 실행한다. `UISafeContentLayoutLogic`의 PRODUCT_HOME 폭 보정을 유지하고, `UILargeScreenLayoutLogic.PrepareHomeChrome`은 상단 재화 아이콘 46×46 배치 및 시설 제목의 마지막 형제 순서를 보장한다. 실제 화면 검증은 Navigate 경로와 Maker 로그·스크린샷을 사용한다.


### 정비 상세 패널 버튼 테두리 (2026-09-18)

`Gallery/Quick`은 `Detail` 버튼만 표시한다. `Personality`·`Appearance`는 숨기고 클릭 바인딩을 제거했다. `Detail`은 기존 `button-secondary` RUID와 Bilinear 필터를 유지하고 Simple 대신 Sliced(1)를 사용한다. 40px 슬라이스 경계가 짧은 버튼 높이에 눌리지 않도록 로컬 RectSize·FontSize를 2.5배, UIScale과 직렬화 Scale을 모두 0.4로 지정한다. Maker 재임포트가 Scale을 읽으므로 두 필드를 함께 유지한다. 표시 폭 370px, 높이 68px, 글자 크기 26 및 버튼 UUID·진입 이벤트를 유지하고 클릭 영역 높이는 88px로 확보한다(안전 영역 폭 보정 전 기준). `patch_maintenance_blue_soft_volume.cjs`가 재생성 시에도 이 설정을 적용한다.


### 정비 탭·필터와 카드 이름 띠 (2026-09-19)

캐릭터·교관 탭, 전체·출정 가능·부상 필터, 정렬 버튼도 상세 패널과 동일한 compact Sliced 버튼을 사용한다. 탭의 화면 기준 크기는 300×80이며 `MaintenanceDetailLayoutLogic`은 0.4 스케일에 대응하는 로컬 크기 750×200을 적용한다. 선택 상태는 노란 버튼(`UI.BLUE_SOFT_TAB.SELECTED`)과 남색 글자로 표시하고, 버튼을 가로지르던 divider 선택 밑줄(`Selected`)은 2026-10-03부터 숨긴다.

캐릭터·교관의 모든 필터와 빈 목록 상태는 `Gallery/Well` 하나를 목록 배경으로 공유한다. `Gallery/Empty`·`Gallery/Instructors/Empty`는 별도 배경·테두리를 그리지 않고 안내 문구와 기존 동작만 표시한다. 캐릭터의 필터 해제 버튼과 교관의 스카우트 진입은 유지하며, 교관 빈 상태의 투명 입력 영역은 버튼 상태 변화로 다시 불투명해지지 않게 한다. `patch_maintenance_gallery_profile.cjs`의 `applyMaintenanceGalleryBackground`가 재생성에도 이 구성을 적용한다.

2026-10-08 Maker 검증: `OPEN_MANAGEMENT` 전환 완료 후 두 탭의 실제 버튼 이벤트로 필터 6가지를 순회하여 모두 `backgrounds=1`·`emptyAlpha=0`을 확인했다. 캐릭터는 12/12/0명과 필터 해제 후 12명 복귀, 교관은 현재 보유 0명인 세 필터의 안내·투명 입력 영역을 검사했다. `MAINT_SINGLE_BACKGROUND_PASS`와 build/normal Error 0을 확인했으며, UI 변경은 빈 상태 요소 2개뿐이고 모든 UUID를 보존했다. 물리 마우스 클릭·교관 보유 상태의 카드 표시 검증과는 구분한다.

`Gallery/RosterGrid/Template/MotionContent/Band`는 버튼 이미지를 사용하지 않는다. 공통 `panel-dark`의 아래 절반을 Vertical Filled(0.5)로 표시하며, Sprite LocalScale=(1,2), LocalPosition=(0,26)으로 164×52 영역을 채운다. 위쪽은 직선으로 잘리고 아래 두 모서리는 둥근 진한 파랑색 이름 띠가 된다. 이름·`Promotion` Text 자식(대원 카드에서는 빈 문구)과 카드 선택 이벤트는 유지하며, 장식 Sprite의 RaycastTarget은 false다. 변경 사항은 `patch_maintenance_blue_soft_volume.cjs`에 포함한다.

### 최초 로딩 후 본부 배치 고정 (2026-10-01)

공용 배치의 기준점 변경은 enum뿐 아니라 실제 `AnchorsMin/AnchorsMax`도 설정한다. 실제 앵커를 먼저 바꾸고 마지막에 의도한 좌표를 대입해야 이전 화면 위치 보존 때문에 생기는 오프셋이 남지 않는다. 헤더·닫기/뒤로가기·로딩/창·팝업 Dim과 UI 둘러보기 복제 행에 적용한다. 탐험 HUD의 임시 좌측 배치는 원래 앵커 벡터를 함께 보관하여 전투 재생 배치로 돌아올 때 복구한다.

`FreezeInProgress`는 최초 확정의 중복 진입과 일반 배치 시작을 막는다. 네이티브 글자 폭 측정에서 재개된 기존 작업은 `LayoutFrozen`을 다시 검사하여, 이미 확정된 9분할 배율의 아이콘 좌표를 옛 좌표계로 덮어쓰지 않는다. 9월 29일 `cc81e25b`의 간격 기준(일반 24 UI px, 정비 아이콘의 10px 보정 후 14 UI px)을 유지한다. 위치 검증은 버튼 내부 포함뿐 아니라 최종 글자 왼쪽과 배율이 적용된 아이콘 오른쪽 사이의 간격까지 확인한다.

`CenterHomeNavigation`은 네이티브 지역화의 `GetLocalizedText()`로 실제 표시 문구의 폭을 측정한다. `Text`에 저장된 번역 키의 폭으로 아이콘을 이동하지 않는다. 설정 버튼·개발 상태 문구의 상단 좌표는 `PrepareHomeChrome`이 소유하며 `HeadquartersSettingsSupportLogic.LayoutChrome`은 가시성만 바꾼다. 게시 클라이언트는 우측 상단 약 220px에 친구·메뉴(…) 시스템 버튼을 그리고, 이를 옮기거나 숨기는 API는 없다. 그래서 설정·우편·이벤트 아이콘은 안전 영역 오른쪽 끝에서 `SystemMenuReserve`(224)만큼 비운 지점을 기준으로 128 간격을 유지해 각각 -44·-172·-300에 둔다(2026-10-05). Maker 전용 상태 문구(`StateText`, 게시 환경에서는 숨김)는 재화 캡슐 왼쪽 12 지점에 150 폭 오른쪽 정렬로 둔다. 같은 예약 폭은 L 화면 상단에도 적용된다. `PrepareScreenTitle`의 오른쪽 메타 열(`StepText`·`StateText`·`CapacityText`·리그 회차 등, 420 폭)과 정비 인원 수, 상점 토큰·결정 칩, 이적 시장 메소 칩은 안전 영역 오른쪽 끝에서 224 안쪽에서 끝난다. M 창(우편·업적·이벤트·설정·원정대 프로필 등)은 거의 화면 높이로 작성돼 오른쪽 위 닫기 버튼이 시스템 버튼 아래에 놓였으므로, `FitModalBelowSystemMenu`가 작성 당시의 배율·위치를 기준으로 창 윗변을 화면 위 130 아래로 내리고 아래 여백 28에 맞도록 필요한 만큼만 균일 축소한다(1920×1080 Maker 실측에서는 우편·업적·이벤트·설정·프로필 모두 축소 없이 아래로만 이동했다). 오른쪽 끝이 예약 폭에 닿지 않거나 윗변이 이미 그 아래인 창은 작성값 그대로 둔다. 운영자 화면은 상단 닫기 버튼을 창 x 640, UI 투어 버튼을 410으로 옮겨 시스템 버튼 왼쪽에 둔다(`patch_operations_admin_category_band.cjs`). 홈 복귀 때 예전 우상단 앵커용 좌표를 중앙 기준 좌표에 덮어쓰지 않는다. Maker 전용 미니게임 테스트 버튼에는 기존 `ui.minigame.test.title` 정적 키를 연결하며 테마 재생성에서도 유지한다.

최초 로딩의 화면 공개 직전에 UILargeScreenLayoutLogic.FreezeSessionLayout이 배치를 확정한다. UIViewportLayoutLogic.GetSafeSize는 PC에서 실제 화면 양 끝을 ScreenToLocalUIPosition으로 변환한 전체 UI 영역을, 모바일에서만 엔진 안전 영역을 반환한다. 물리 픽셀 크기를 UI 단위로 사용하지 않는다. 본부·L 화면·본문 폭·로딩 하단은 이 공통 영역을 사용하므로 PC에서는 안전 영역에 따른 추가 전체 축소를 하지 않는다. LayoutFrozen과 FixedMetrics는 최초 전체 화면(PC)/안전 영역(모바일) 수치로 확정되며 이후 화면별 해상도/geometry polling은 하지 않는다. 2026-10-09부터 UILargeScreenLayoutLogic.WatchViewport가 0.25초마다 실제 기기 수치(UIViewportLayoutLogic.MeasureViewport)만 재고, 새 값이 0.5초 이상 유지되고 화면 전환이 없을 때 한 번 UIViewportLayoutLogic.CommitViewport로 다시 확정한다(창 모드·전체 화면 전환, 폴더블, 분할 화면). 재확정은 본부의 확정된 내부 배치를 그대로 두고 블록 배율만 min(1, 새 안전 영역/최초 안전 영역)으로 바꾸며, 배경·로딩 덮개를 실제 화면에 다시 맞추고, 본부 외 화면의 profile.fixedFactor를 새 안전 폭 비율로 환산한 뒤 현재 L 화면만 PrepareCurrentLayout으로 다시 배치한다(DE-UI VIEWPORT_RECOMMIT·VIEWPORT_RELAYOUT). 다른 화면은 다음 진입 때 새 수치로 배치된다. 화면별 본문 배율은 profile.fixedFactor로 고정한다. 본부 버튼은 숨겨진 상태에서도 SlicedButtonPresentationLogic.FreezeRoot로 글꼴·패딩·아이콘 위치/크기·9분할 배율을 한 번 확정하고 BestFit/SizeFit을 끈다. 본부 복귀는 배치·아이콘 재측정·크기 복원/재보정을 수행하지 않는다. 화면 전환 중 TransitionRetainedRoot에 포함된 이전 화면 버튼은 IsTransitionRetained로 9분할 크기·배율·글꼴 보정을 유지한다. RestoreAll은 해당 보정 상태를 보존하며, 전환 완료·취소로 보존 루트가 해제된 뒤 일반 복원·재보정이 가능해진다. 최초 로딩이 정상 공개 없이 끝나도(TIMEOUT·자산 실패) IllustratedLoadingLogic.Cancel이 FreezeSessionLayout(true)로 같은 확정을 수행하므로, 느린 첫 실행에서도 세션이 미고정 상태로 남지 않는다. 고정 전 본문 배치(UISafeContentLayoutLogic.Layout)는 9분할 보정이 걸린 버튼을 먼저 복원해 원본 폭으로 계산하고 다시 보정하며, FreezeRoot로 확정된 컨트롤은 다시 측정하지 않는다(보정된 폭을 원본으로 오인해 본부 하단 버튼이 넓어지던 2026-10-03 첫 실행 버그). 항목 데이터와 가시성, 일반 화면 전환은 기존 경로를 유지한다.

### 짧은 유광 버튼의 9분할 보정 (2026-10-01)

사각 button-secondary/primary/accent/danger는 D3vBO에 등록된 사방 40px 경계를 유지한다. SlicedButtonPresentationLogic은 버튼 내부 RectSize를 최소 높이 156·폭 81로 확보하고 UIScale을 역배율로 조정한다. 화면 표시 크기·글꼴·패딩·자식 위치/크기·클릭 사각형을 보존하며 SDF 윤곽/그림자 효과 값은 변경하지 않는다. 테마·반응형 배치를 적용하기 전에 이전 보정을 복원하고 배치 완료 뒤 현재 화면·활성 모달·설치된 공용 그룹에 보정을 적용한다. 점진 목록 채움과 즉시 채움도 같은 복원/보정 순서를 사용한다. 라우트가 실패해 `UITransitionLogic.Recover`로 직전 화면이 남는 경우에도 같은 배치·보정을 다시 적용한다. 이전에는 허브 테마가 복원만 해 두어 남은 화면의 버튼 끝이 납작해졌다(2026-10-03). 등급 띠가 있는 가상 아이템 셀, 아이콘, Filled/Tiled, ReferenceUI는 이 크기 보정에서 제외한다. 고정 정사각/녹색 그림은 Simple로 유지한다.

9분할 안전 버튼(2026-10-02): 156px 원본을 짧은 버튼에 압축하면 거친 mip 단계가 선택되어 테두리가 십자 모양으로 번진다. 이를 막기 위해 같은 그림의 64×72 축소본 4종(`button-*-safe`, 사방 28px 경계, 중앙 이음매 완화)을 D3vBO에 등록했다. `PresentationAssetData`의 `UI.BLUE_BUTTON_SAFE.SECONDARY/PRIMARY/ACCENT/DANGER` 키로 참조한다. `migrate_slice_safe_buttons.cjs`는 UIScale 1·높이 100 이하(이미 Sliced인 경우 110 이하) 보이는 사용처만 축소본으로 바꾸며, `--check`로 남은 대상을 검사한다. 0.4 배율 프레임과 큰 표면은 원본을 유지한다. 축소본은 SlicedButtonPresentationLogic에서 최소 높이 72·폭 57 기준으로만 보정된다. 같은 원리로 패널 2종의 58×58 축소본(`panel-content-safe`, `panel-row-safe`, 사방 28px 경계, 중앙 2px)도 D3vBO에 따로 등록했다. 이미 Sliced인 패널 중 원본 중앙부가 화면에서 2배 넘게 압축되는 사용처(높이 약 200 미만의 입력칸·드롭다운·칩·행)만 바꾼다. 캐시된 이전 데이터를 쓰지 않도록 새 RUID로 등록했다. 런타임에 버튼 스킨을 바꾸는 탭(상점 분류, 창고, 외형 분류)은 `SlicedButtonPresentationLogic.SkinRuid`를 거친다. 이 함수는 높이 140 미만의 Sliced 표면에서 `UI.BLUE_SOFT_TAB.SELECTED/AVAILABLE`을 `UI.BLUE_BUTTON_SAFE.ACCENT/SECONDARY`로 바꿔 준다.

### 공통 배경 9분할 정책 (2026-09-19)

프로젝트 UI 생성·수정 스크립트는 `tools/msw/builders/lib/project_ui_builder.cjs`를 사용한다. 관리되는 원본 UIBuilder를 상속하고 write 시 `ui_nine_slice_policy.cjs`를 적용한다. 크기가 변하는 등록 배경은 Sliced(1)를 기본으로 하되, 모든 사각 이미지를 일괄 분할하지 않는다. 사각 블루 버튼 4종과 그 9분할 안전 축소본은 Sliced를 유지하고 짧은 버튼은 SlicedButtonPresentationLogic이 표시 크기를 보존하면서 내부 높이를 보정한다. 고정 정사각/녹색 버튼, 정비 갤러리 캐릭터 카드 바탕, 아이템 슬롯·레벨 배지·짧은 소켓 행은 Simple(0) 예외다. 아이콘·일러스트·Filled 게이지·카드 이름 띠·Tiled 배경·ReferenceUI는 기존 표현을 유지한다. 새 배경 RUID는 원본 크기·표시 비율·모서리 경계·최소 표시 크기를 확인한 뒤 정책에 등록한다.

창고 6개 분류 탭과 마법각인·분해 버튼은 표시 크기를 유지하며 로컬 RectSize·텍스트를 2.5배, UIScale·Scale을 0.4로 맞춘다. 자식 장식도 역배율 보정한다. button-accent/button-danger의 border는 사방 40px다. panel-row-ivory의 등록 border는 24px지만 높이 42px인 소켓 행에서는 분할하지 않는다. `node tools/msw/builders/apply_ui_nine_slice.cjs`는 Sliced 대상과 Simple 예외를 함께 검사하며 `--write`는 교정한다. 42개 UI 파일의 Sliced 대상 726개와 고정 이미지 예외를 검사한다. 설정 검사는 실제 렌더링 검증을 대신하지 않는다.

시설 바로가기의 `FacilityPanel/ThemeHeader`도 Simple 예외로 유지해 좌우 분할 이음새를 없앤다. 창고 소모품·재료·스킬석 공용 `GrowthItemSlot1/MotionContent/Icon`은 중앙 앵커·피벗, 86×86 Rect와 PreserveSprite=None을 사용한다. AspectOnly에서 원본 아이콘이 우상단으로 벗어나는 현상을 Maker에서 재현했다. 장비 `CurrentPanel`의 `ThemeLeaf1/2`는 제거하며, `icon-back`은 원본 PNG를 변경하지 않고 Bilinear·Clamp·중앙 피벗으로 재등록한 RUID를 사용한다. 이 설정은 창고 재생성 스크립트와 애셋 카탈로그에도 반영한다.

2026-09-19 테두리 보정: `slot-empty`, `slot-selected`, `chip-navy`, `button-accent`, `button-danger`, `panel-row-ivory`는 동일 원본 PNG를 새 RUID로 가져온 뒤 최초 로드 전에 Bilinear·Clamp를 지정했다. 기존 RUID 메타데이터 갱신이 Maker 캐시에 즉시 반영되지 않는 사례를 런타임 `Sprite.Border`로 확인했으므로, 서버 설정값만으로 적용 성공을 판정하지 않는다. 새 RUID는 `Docs/Assets/HomeBlueSoftVolumeAssets.json`과 창고 탭·아이템 선택/재활용 렌더러에 함께 반영한다. PC Maker의 메인·정비·창고 화면에서 확인하며, 실기기 모바일 검증은 별도다.

### HOME 재화·장식 정합 (2026-09-19)

`PrepareHomeChrome`의 재화 캡슐은 720×72, 둥근 양끝 반경 35인 `home-ref-resource`를 사용한다. 왼쪽 여백을 늘리고 메소 숫자 폭을 190으로 확보하며 에너지·결정을 오른쪽으로 옮긴다. 메소는 8자리 공간을 우선 확보하고 기존 BestFit(20~31)으로 더 긴 숫자를 축소한다. 하단 Dock은 #496594→#2E456C의 짙은 청색이다. 이벤트는 느낌표 깃발 `home-ref-icon-event`, 시설은 은청색 성 `home-ref-icon-facility`를 사용하며 HOME만 교체한다. 시설 제목은 왼쪽 정렬, 평면 실루엣 장식(`home-ref-leaf`, `home-ref-tree`)은 헤더 우측 단풍 2개·나무 1개·리그 진행 버튼 우하단·상단 재화 왼편에 배치한다. 생성 아이콘 원본과 프롬프트는 `assets/home-reference/`에 보존한다.

HOME 테두리 정리: 재화 캡슐은 별도 외곽 stroke 없이 연속 곡선 채움으로 표시한다. Dock의 분리된 상단 직선은 제거하고 이어지는 둥근 림으로 표현한다. 선택 행은 겹친 얇은 stroke 대신 금색 외곽/청색 안쪽 채움으로 구성한다. 이 3개 및 5갈래 단풍 실루엣·단색 구분선은 `*-smooth2x.png`(SVG density 144)로 등록하고 UI 논리 크기는 유지한다. 시설 구분선은 끝부분 페이드가 없는 408×3 단색 #B2CBE7 파츠다.

HOME 2026-09-20 조정: 단풍 장식은 레퍼런스 직접 참조로 생성한 `home-ref-leaf-stem.png`를 사용한다(승인된 뾰족한 잎 모양은 유지하고 축소 시 줄기가 사라지지 않도록 폭을 보강). 하단 Dock 틴트는 RGBA(0.84, 0.87, 0.92, 1)로 어둡게 한다. 시설 아이콘은 80×80(이전 66), 이벤트 아이콘은 `PrepareHomeChrome`에서 104×104(이전 88)로 배치한다. 버튼 배경과 버튼 자체의 위치는 유지한다. 시설 제목은 46px로 확대하고 80×80 건물 아이콘의 중심을 헤더 중앙보다 4 UI 단위 위에 두어 제목 ‘설’의 아랫면보다 살짝 낮게 배치하고, 제목 중심 X를 24에서 40으로 옮긴다. 하단 6개 버튼은 왼쪽 패딩 48·오른쪽 0의 중앙 정렬 글씨와 64×64 아이콘을 사용한다. `UILargeScreenLayoutLogic.CenterHomeNavigation`이 반응형 폭 보정 이후 실제 글자 너비를 측정하여 24 UI 단위 간격으로 아이콘을 배치한다. 글씨 중심은 버튼 중심보다 오른쪽 24 UI 단위로, 이전보다 중앙에 가깝다. 상단 단풍은 (-434, -20), 72×72이며 시설 헤더 단풍 2개는 48×48, 나무는 (179, -14), 64×64다. 리그 버튼 단풍은 (188, -28), 60×60으로 레퍼런스의 우하단 비중을 맞춘다.

HOME 시설·알림 보정: 연맹·치료소의 글씨 왼쪽 패딩을 66에서 42로 줄여 중앙 쪽으로 이동한다. 시설 헤더 나무는 둥근 수관과 아래로 넓어지는 줄기의 `home-ref-tree-rounded.png`를 사용한다. 정비하기 아이콘은 사용자 첨부 캐릭터를 참조한 `home-ref-icon-explorer.png`로 교체하며, 투명 여백을 감안해 80×80로 표시하고, 정비하기 아이콘만 기본 정렬 위치에서 오른쪽으로 10 UI 단위 이동한다. HOME 알림 배지의 ThemeDot은 지름 22에서 28.6으로 1.3배 확대하고, 부모 NotificationBadge를 우상단 (-14, -12)에 배치한다. 알림 표시 조건과 클릭 동작은 유지한다.


### 2026-09-20 기존 9개 화면의 Blue Soft Volume 적용

2026-10-01 신규 적용 화면의 형태·배치 보정: `complete_non_dungeon_blue_sky.cjs --polish-only`는 `lib/blue_sky_polish.cjs`에 명시한 21개 그룹만 보정한다. 기존 HOME·정비·창고·외형·탐험 준비·상점·시설·임무·이적시장과 별도 작업 중인 우편함은 이 명령에서 제외한다. 새로 적용한 직사각형 버튼은 Sliced로 모서리를 보존한다. 창 내부 제목 바는 등록된 둥근 `header-blue` 파츠를 사용하며 좌우·상단 6 단위 안쪽에 배치한다. 제목·닫기 버튼은 같은 띠 내부에 정렬하고 각인·스킬·난이도 작은 창은 72, 성장 선택은 96, 나머지는 112 높이를 사용한다. 닫기는 `button-square` 바탕과 버튼 크기 60%의 `icon-close`를 조합하며 기존 UUID·이벤트를 유지한다. 공통 L 배치는 추가된 제목 바를 안전 영역 전체 폭으로 늘리지 않고 소유 창 안에 유지한다.

문의함의 참조·구매 입력칸과 스크롤 영역은 상세 카드 안쪽으로 배치하고 카드와 제목 바 사이를 분리했다. 문의 분류 행, 이벤트 본문, 각인 성격 안내·본문, 스킬 설명·숙련 제목, 운영 명령 입력 행도 제목 띠와의 간격을 보정했다. 도감 목록은 중앙 정렬·대칭 내부 여백을 적용하고 홈 진입에서는 목록 갱신 전에 현재 viewport 경계를 다시 계산한다. 공용 UI의 위치·크기·정렬은 `HubThemeCatalogLogic`의 원본/홈 쌍으로 보관해 던전 문맥에서 원래 배치로 복원한다. 단 `SkillChoiceUI`는 던전 문맥에서도 홈 값을 유지한다(`HubThemeLogic.UsesDungeonSkin`).

검증: `blue_sky_polish_regression.cjs`에서 21개 그룹, 직사각형 버튼 160개, 창 제목 바 14개·닫기 아이콘 12개, 문의함 카드 내부 포함 및 기존 참고/제외 그룹 11개 보호를 확인했다. 초기 Maker 측정에서는 문의함 입력칸 포함과 도감 제목 바·닫기 버튼의 창 내부 포함을 확인했지만 도감 셀의 가로 중심 오차가 남아 viewport 경계 갱신을 추가했다. 이 후속 변경과 닫기 바탕 추가 후 최종 종합 런타임은 완료하지 못했다: Maker play 요청은 `edit_to_play`를 반환하지만 이후 edit 상태·실행 context 없음·normal 로그 0이 반복됐다. 원인은 확정하지 않는다. 최종 Refresh의 빌드 오류 0·경고 54와 구조 검사 통과를 실제 화면의 전 상태·전 해상도 검증 완료로 해석하지 않는다.

2026-10-01 HOME 보호 보정: 잔여 테마 일괄 적용이 본부 공통 Window까지 변경해 HOME에 불필요한 `BlueSkyHeader`를 추가하고 재화·프로필 글자색을 바꾸는 회귀가 있었다. 작업 전 사본과 일괄 적용 결과를 비교해 해당 스타일 변경분만 복원하고 추가 헤더를 제거했으며 `HeaderBg`의 원래 형제 순서를 복원했다. 기존 재화 캡슐 `ResourceChip`과 헤더 이미지 자체는 삭제·교체되지 않았다. `isThemeTarget`은 HeadquartersUI에서 설정과 연맹·연맹 소셜·챔피언십·기록 하위 트리만 허용한다. HOME·상단 재화·공통 조상·홈 보조 UI는 잔여 테마 재적용 대상이 아니다. 회귀 검사는 일반/잔여 두 적용 모드에서 보호 트리 전체의 불변성과 헤더가 재화 캡슐보다 뒤에 있는지를 검사한다. Maker에서 `OPEN_PRODUCT_HOME` 전환 완료 뒤 상단 배경의 형제 인덱스 1·재화 캡슐 2, 두 엔티티 활성·표시 상태, 재화의 원래 밝은 글자색과 추가 헤더 부재를 확인했다. 설정 방문 후 홈 복귀에서도 같은 순서를 확인했다. 해당 검증 구간 런타임 오류 0, 최종 빌드 오류 0·경고 54이며 자동 회귀 검사도 통과했다. 작은 텍스트를 스크린샷으로 판독하거나 모든 해상도의 시각 일치를 판정한 결과는 아니다.

2026-10-01 던전 외 테마 확장: 최종 재적용 명령은 `node tools/msw/builders/complete_non_dungeon_blue_sky.cjs`다. 이 생성기는 기존 UIBuilder 트리에만 패치하며 새 UI로 교체하거나 이벤트를 다시 연결하지 않는다. 전용 21개 그룹(초기 적용 화면과 홈의 연맹·챔피언십·기록, 정비·상점·시설·외형·탐험 준비의 보조 팝업 포함)의 남은 구형 표면과 버튼을 `ui-parts-v1` 등록 파츠로 바꾼다. 이미 적용된 블루스카이 표면은 유지한다. 큰 표면은 Sliced, 짧은 유광 버튼은 Simple이며 밝은 표면의 본문은 남색, 짙은 표면의 글자는 흰색이다. 기존 UUID·좌표·크기·앵커를 보존하고 필요한 Window에 입력을 받지 않는 제목 배경을 추가한다. L 화면의 추가 제목 배경은 `UILargeScreenLayoutLogic.PrepareScreenTitle`에서 제목과 같은 안전 영역 좌표로 맞춘다.

공용 10개 그룹은 `HubThemeCatalogLogic`의 원본/홈 스타일과 `HubThemeLogic`으로 분리한다: PopupGroup, ToastGroup, TutorialGroup, DialogUI, RuleCodexUI, SkillChoiceUI, SkillLoadoutUI, OperatorCommandConsoleUI, GMMessageBannerUI, MotionOverlayGroup. `UIScreenCoordinatorLogic`은 승인된 화면 라우팅 안에서 표시 전에 테마를 적용한다. `HubThemeLogic.ApplyShared`는 `SlicedButtonPresentationLogic.InstallSharedGroups`에 그룹 값을 전달하며, 버튼 표시 로직은 그룹 이름만 복사해 가시 그룹을 검사하고 허브 로직을 역참조하지 않는다. 설치한 이름 목록은 클라이언트 세션 종료 시 해제한다. 던전 진입·리플레이·정산 동안 원래 스타일을 유지하고 홈·정비·탐험 준비로 복귀하면 홈 스타일로 돌아온다. 공용 `.ui`의 기존 스타일은 던전 복원 원본으로 남기며 추가 제목 배경은 기본 비활성이다. 재활용 도감 셀은 방문 시점 템플릿의 파츠를 복사하고, 대원 선택 렌더러도 던전 외에서는 블루스카이 선택/일반 파츠를 사용한다. 기존 생성기 실행 후에는 위 최종 재적용 명령으로 카탈로그까지 함께 갱신한다. 공용 그룹의 UI 파일 배치를 바꾸는 패치(예: `patch_skill_loadout_blue_soft.cjs`, `patch_skill_choice_blue_soft.cjs`, 운영자 콘솔 명령 후보를 BestFit 15~22·말줄임으로 줄이고 내보내기 안내를 y=-322로 올려 `다음 페이지` 버튼과 겹치지 않게 한 `patch_operator_console_candidates.cjs`) 뒤에는 `node tools/msw/builders/complete_non_dungeon_blue_sky.cjs --shared-only`로 독립 화면을 다시 쓰지 않고 카탈로그만 재생성한다. 이 경로는 홈 사본에만 9분할 안전 버튼 이전(`migrate_slice_safe_buttons.cjs`)을 적용하며 던전 원본 스킨은 바꾸지 않는다.

던전 전용 ManualExplorationUI·AutoExplorationUI(2026-10-02 별도 패치로 블루스카이 입체 파츠 적용, §4.4)·PartyStatusHudUI·ExpeditionPresentationUI·RewardSummaryUI·CombatReportUI(2026-10-02 `patch_combat_report_blue_soft.cjs`로 제목 띠·사각 닫기·밝은 목록 카드 적용, 행은 좌우 여백 80으로 가운데 정렬. 2026-10-03부터 피해·받은 피해·지원량 막대 트랙은 공용 게이지 정책(`ui_progress_policy.cjs`)의 단색 띠이고 구간 채움은 의미 색 빨강·보라·초록·파랑을 유지한다) 및 일러스트 로딩·공통 배경·참조 전용 UI는 이번 확장에서 변경하지 않았다. NotificationBadgeGroup은 자체 표면이 없는 빈 호스트다. 재사용 가능한 검사는 `tools/msw/tests/ui/non_dungeon_blue_sky_regression.cjs`이며 전용 21개 그룹의 알려진 구형 파츠 잔여 0, 공용 10개 그룹 152개 항목의 원본 스타일과 실제 파일 일치, 던전 전용 그룹 제외를 검사한다. 3,008개 기존 엔티티 UUID 보존과 위 제외 파일들의 작업 전후 바이트 동일성을 확인했다.

Maker 검증: 프로필·이벤트·리그 출전·각인·미니게임 시험 메뉴·도감·문의는 Navigate 전환 완료를 확인했다. 프로필·이벤트 제목이 헤더 안에 들어가는 것을 월드 코너 값으로 확인했다. 정비 56개·창고 54개·스카우트 11개·치료소 20개 표시 텍스트는 선호 높이가 확보 영역을 넘지 않았다. 공용 이미지 148개의 던전 원본 복원 및 홈 재적용을 초기 런타임 검사에서 확인했다. 상점의 긴 설명은 카드 영역에서 말줄임 처리하고 구매 확인창의 전체 설명은 유지한다. 이적시장 열 제목의 누락된 `ui.market.column_source/level/remaining` 한국어·영어와 경로 바인딩을 추가했다.

추가 런타임 검증: 빌드 오류 0·경고 54 상태에서 27개 Navigate 진입 액션을 실행했다. 홈·설정·챔피언십·정비·상세·외형·기록·창고·상점·탐험 준비·시설·도감·문의·이벤트·임무·리그 출전·프로필·운영·시연 화면의 전환 완료와 표시 텍스트를 확인했다. 우편 오류 이후 발생한 임무/문의함/운영 실패는 새 정상 로드 세션에서 재검증하여 정상 진입을 확인했다. 챔피언십도 새 세션 재진입은 오류 없이 완료됐다. `OPEN_AUTO → OPEN_RULE_CODEX → OPEN_PRODUCT_HOME` 경로에서 공용 이미지 148개는 던전 원본·홈 스타일 모두 불일치 0이었다.

실측 보정: 도감·각인 제목의 top pivot을 반영하여 제목 띠 높이를 각각 120·80으로 수정했고 Maker 월드 코너 비교에서 두 제목 모두 배경 내부임을 확인했다. 스킬 시연의 `jobLine=nil` 로그 결합 오류를 수정하고 설명 상자 높이를 115에서 132로 늘렸다. 재검사에서 시연의 비자동축소·비말줄임 표시 텍스트 37개는 높이 초과 0이었다. 이적시장에는 남아 있던 `ui.market.column_name` 한국어/영어와 바인딩도 추가했으며 번역 키 노출 0을 확인했다.

검증 제한과 후속 수정: 당시 우편함 진입 후 `RequestGetGeneralMail / LuaTableToJsonType.UnknownType`로 데이터 표시가 실패했다. 후속 조사에서 빈 배열을 포함한 응답을 공통 dispatch와 거래 우편 RPC가 decode→encode하는 것이 원인임을 재현했고, 원문에 상관 식별자만 추가하도록 수정했다(위 우편 응답 계약 및 `Architecture_Guide.md`의 우편 검증 기록). 빈 일반/거래 우편과 기존 저장 우편 6건, 실제 `DispatchRead`의 성공은 확인했으나 당시 비활성 응답과 보상 저장·지급 정책은 유지했다. 2026-10-01 후속 요청으로 일반 우편 CSV 기본값은 활성으로 변경했으며 기존 DB override 변경 여부는 별도로 확인한다. 이번 UI 상태 수정의 로컬 회귀 9건은 통과했고 Maker 빌드 오류는 0이지만, Play 요청 뒤 실행 컨텍스트가 없어서 수정 후 실제 화면 검증은 완료하지 못했다. 이 기록은 모든 하위 팝업·해상도·실기기 터치와 실제 지급 검증을 포괄하지 않는다.

레퍼런스 02 던전 상세, 03 대원 선택, 10 스카우트, 11 임무·업적, 12 이적시장, 13 치료소, 14 설정, 15 상점, 16 외형 변경을 기존 화면 트리에 적용한다. `tools/msw/builders/patch_remaining_blue_soft_volume.cjs`가 7개 UI 파일의 9개 화면을 UIBuilder로 갱신한다. 기존 생성기를 실행한 뒤 이 패치를 마지막에 실행해야 한다. HOME·정비의 `button-secondary`/primary/accent, 청회색 패널, 같은 단풍 장식을 재사용하며 UUID·이벤트·구매/치료/탐험 규칙은 유지한다. 외형 변경은 기본·의상·장식 3그룹의 17항목·현재/변경 후·3×4 후보를 사용하고 가로 영역을 넓힌다. 일반 탐험 대원 목록은 3열이며 아바타와 이름을 카드 중앙 기준으로 배치한다.

등록 에셋은 `Docs/Assets/HomeBlueSoftVolumeAssets.json`이 관리한다. 기존 ui-parts-v1의 부위·오디오·잠금·홈 등 아이콘 20종을 추가 등록했다. 사각 블루 버튼은 Sliced를 사용하며 짧은 버튼의 내부 높이·역배율 보정은 SlicedButtonPresentationLogic이 담당한다. 기존 0.4 배율의 긴 프레임은 그대로 유지한다. 선택·갱신 시에도 런타임 렌더러가 같은 테마를 유지한다. `UILargeScreenLayoutLogic.PrepareReferenceChrome`은 설정·임무 헤더/오디오 바탕의 형제 순서와 스카우트 전용 헤더 가시성을 설정한다.

치료소 슬롯은 실제 치료 대원의 아바타를 표시한다. `PlayerClientSnapshotProjectorLogic.BuildFacilityJson`은 치료 중인 대원과 선택 그리드에 표시할 경상·중상 대원에 한해서만 renderAppearance를 포함하며, 재고는 해당 대원이 있을 때 한 번 읽는다. 빈 침대는 초상화를 표시하지 않는다. 던전 배경은 실제 지도 MAP_BACKDROP 매핑을 사용하고 DUNGEON 단계에서만 보이며, 대원 선택에서는 공용 밝은 표면을 사용한다.


### 2026-09-20 팝업 복귀·필터·던전 등급 정렬 보정

HOME 하단 6개 버튼의 ThemeIcon 위치는 `UILargeScreenLayoutLogic.CenterHomeNavigation`만 관리한다. `UISafeContentLayoutLogic.ResizeTree`는 정비·탐험·창고·상점·스카우트·임무 버튼의 ThemeIcon만 이름으로 한정해 수평 확대에서 제외하여, 작은 창을 닫는 동안 유지된 HOME 아이콘이 왼쪽으로 이동했다가 돌아오는 현상을 막는다. 버튼과 패널의 반응형 폭 조정은 유지한다. 같은 HOME 부모 아래의 연맹·챔피언십·이적시장·치료소·리그 진행 아이콘은 이 예외에 포함하지 않으며 기존 반응형 위치 보정을 적용한다.

교관 탭의 전체·미배정·배정 필터 및 정렬 버튼은 캐릭터 탭의 이미지·Sliced 렌더링·0.4 배율·폰트·노란 선택 버튼을 공유한다. 기존 라벨과 필터 기능은 유지한다. 던전 하급·중급·상급·최상급·변이 버튼의 중심 y는 각각 우측 Dungeon1Button~Dungeon5Button과 같은 222, 118, 14, -90, -194이며 행 간격은 104이다. `patch_filter_and_grade_alignment.cjs`가 적용하고 기존 정비/9개 화면 테마 빌더에서도 호출한다.

### 배치 전투 도입과 보스 인지

`CombatReplayDirectorLogic`는 화면·배우 준비 완료 후 일반전 0.3초, 보스전 0.9초, 기습전 0.85초의 도입을 진행한다. 중복 준비 콜백은 무시하며 준비 전 배속·일시정지 해제로 전투 시계를 시작하지 않는다. 도입은 delta 시계로 일시정지·배속을 따르되 일반전은 최소 0.15초, 보스·기습전은 최소 0.5초를 보장한다. 보스와 기습이 겹치면 보스 시간 안에 함께 표시한다.

기존 보드 Guide에 보스 이름 또는 서버의 `ambushByPlayer`/`ambushAgainstPlayer`에 따른 기습 성공·기습당함을 한 번 표시하고, 보스 배우를 따뜻한 색으로 잠시 강조한다. INTRO_END·건너뛰기·Stop에서 문구와 색을 복구한다. 임의 대상 예고나 새 카메라 연출은 추가하지 않는다. 보스 기본 공격과 패턴 공격의 `bossImpact` 분류는 유지한다.

탐험 노드 헤더에는 서버가 현재 위치에서 계산한 `ambushSenseBonus`가 양수일 때만 “매복 중 · 감지 +수치”를 표시한다. 매복 중 상태 줄은 최대 24 크기로 맞추고 해제 시 원래 글자 크기를 복구한다. 이 값은 전투 버프나 기습 성공 판정으로 사용하지 않으며 이동 시 사라진다. 보스 사망은 마지막 충돌 이후 드롭·기존 die 동작을 시작하고 0.6초 동안 유지·페이드한다. 동시 사망은 병렬 진행하며 END는 마지막 사망 표시가 끝날 때까지 보류한다. 보스전·침공 전투는 이후 일반 승리 0.4초·보스 승리 0.6초·패배 1.1초 동안 결과 표식과 한 번의 마감음을 표시한다. 일반 몬스터·탐험대 전투(2026-10-13)는 마지막 사망 뒤 2초(`BATTLE_RESULT_DELAY_SECONDS`) 대기하며 승리한 경우 그 중간(기본 1초)에 드롭을 생존 아군에게 흡수시킨 다음 화면 가운데에 승리(금빛 판·빛 번짐·광택)/패배(무채색 판 낙하) 배너와 전용 효과음을 1.8초(`BATTLE_RESULT_HOLD_SECONDS`) 띄우고, 판을 둔 채 0.6초 검게 덮었다가 지도를 0.6초에 걸쳐 드러낸다. 이 두 전투는 아이템 목록 팝업을 열지 않는다. 패배는 확정된 대원 이름·경상/중상·이번 전투/기존 부상과 후퇴/패퇴 상태를 안내하고, 부상자가 없으면 명시한다. 탐험대 전투에서 오간 물자는 진 쪽 마지막 대원이 쓰러진 자리에서 몬스터 드롭과 같은 모션으로 튀어 오른다(최대 8개, 보급 제외, 2026-10-13). 전투 리플레이를 거치지 않은 약탈 손실만 맵 전환 완료 뒤 우측 가방에서 별도 아이콘과 큰 빨간 음수 수량이 1.25초 동안 위로 떠오르며 흐려진다. 일부 손실의 남은 스택은 유지하며 같은 행동은 한 번만 연출한다. 완전 패퇴 시에도 이 연출을 본 뒤 정산으로 넘어간다. 하단 탐험 로그에는 부상과 잃은 아이템 목록을 개별 줄로 기록한다.

던전 전투 진입 연출(2026-10-13): 지도 노드의 몬스터 전투 [확인]·기습 [확인]·탐험대 조우 [전투 개시]를 누르면 요청과 동시에 1.6초(`BATTLE_INTRO_SECONDS`) 연출을 재생한다. 지도 BGM을 0.25초에 줄이고 전투 개시 효과음과 칼날 소리를 낸 뒤, 화면을 60% 어둡게 하며 금빛 칼날 빛 3줄이 비스듬히 지나가고, 빛 번짐 위로 교차한 검·방패 문장이 크게 내려찍히며 흔들리고, "전투 개시!" 제목이 튀어나온 다음 검은 셔터 두 장이 대각선으로 닫혀 완전히 검어진다. 그 검은 화면에서 배치 화면으로 바뀌고 0.45초에 걸쳐 드러나며 전투 BGM이 시작된다. 연출 동안 원래 화면은 그대로 남는다. 요청이 거절되면 0.3초에 연출을 걷고 원래 화면으로 돌아간다. 동작 줄이기 설정에서는 연출 없이 검은 덮개 전환만 쓴다. 그림은 `IllustratedLoadingUI/BattleTransition`(그룹 `D3vBO` 저장소, `Assets/UI/BattleTransition/manifest.json`). 던전 결산 진입과 전투 진입·복귀도 흰 배경 대신 검은 덮개로 바뀐다.

패배 후퇴는 지도가 완전히 드러난 뒤 걷는 모습으로 보인다: 내 탐험대는 전투 노드에서 경유 노드를 거쳐 도착 노드까지 걷고(공개 전 카메라는 전투 노드), 밀려난 다른 탐험대는 첫 후퇴 노드까지만 걸어간 뒤 0.4초에 사라진다. 리타이어는 기존 유령 연출을 유지한다.

### 최종 보상 연출 단축 (2026-09-20)

즉시 보상·약탈 요약의 보급 행은 탐험 HUD와 같은 고기 아이콘(`UI.REWARD_ITEM.SUPPLY`)을 표시한다. 수량의 양수·음수 표기는 유지하며 보급에는 아이템 등급 하단 띠를 붙이지 않는다. 자원 8종·장비·스킬석·채집 재료·재료·소모품은 기존 카탈로그를 사용하고, 최종 정산의 `ITEM` 기본형 및 전용 자원 표시표 밖의 재화도 창고 카탈로그로 이름·아이콘을 조회한다. 재사용된 행의 스킬석 합성 아이콘과 이전 이미지를 먼저 지우며 매핑 누락을 로그로 남긴다.

검증: `reward_icon_coverage_regression.py`는 자원 8종·장비 72종·스킬석 151종과 활성 EXACT 아이템, 보급 증감·셀 재사용을 검사한다. 정산 연출 8건·화물 표시 어휘 1건과 함께 회귀 13건이 통과했다. Maker의 `OPEN_REWARD_SUMMARY` 완료 후 표시용 샘플 DTO로 9개 표시 사례·자원 8종·셀 초기화와 고기 sprite 로드를 확인했으며 `REWARD_ICON_ALL_DONE visible=7 failures=0 meatLoaded=true`를 남겼다. 표시 검증이며 실제 계정에 약탈·정산 지급을 수행한 것은 아니다. 기존 별도 수동 화면 픽스처의 소유권 assert 오류는 이번 최종 표시 검사보다 앞선 로그로 구분했다.

RewardSummaryUILogic의 FINAL_SETTLEMENT 연출은 서버 결산 응답과 표시 데이터 준비 중 창(`Window`)의 알파를 0·입력을 비활성화해 중앙의 처리 중 리포트를 표시하지 않는다. 준비가 끝나면 창을 화면 위 밖에 배치하고 칸을 가린 채 기다리며, 화면 전환 완료(최대 4초 대기) 후 창의 알파와 입력을 복구해 다음 순서로 진행한다. 모든 단계는 프레임 시간 기준이고 시간 값은 `RewardSummaryUILogic` 속성(`EntranceSeconds` 등)이다. 딤·배경은 그대로이며 공용 `REWARD_POP` 팝·폭죽은 쓰지 않는다.

1. **창 내려오기** 0.7초: 줄에 매달려 내려오듯 감속하며 내려와 끝에서 살짝 내려앉았다 돌아오고 좌우로 작게 흔들린 뒤 원래 위치·각도에 정확히 멈춘다(`[VRF] DE-REWARD DROP_DONE`).
2. **카드 나눠 주기**: 목록 순서대로 칸이 0.07초 간격(전체 간격 합 최대 0.9초)으로 0.26초 동안 뒤집히듯 펼쳐지며(가로 0→1 OUT_BACK, 세로 0.7→1, 살짝 위·기울기에서 정착) 나타나고 칸마다 `REWARD_ITEM_POP` cue를 낸다. 목록 영역에 보이는 줄(부분 노출 줄 포함)의 칸만 연출한다(`CARDS_DEALT n= rows= lost=`).
3. **1초 정지** 후 분기한다.
   - 전부 회수: 마나석 칸이 위로 떠오르며 0.6초 동안 사라지고 그 가운데에서 메소 코인이 올라오며 변환 합계가 카운트업된다(`MANA_CONVERT n= meso=`).
   - 손실 있음(cargo `lostRows`): 손실 칸이 동시에 흔들리며 흙빛으로 변한 뒤 부서져 작은 파편(`UI.SOLID_STRIP.RECT`, 칸당 3~8개·한 번에 최대 64개, `SettlementFxRoot`에 생성·종료 시 삭제)으로 흩어져 떨어지고 사라진다(0.62초, `CRUMBLE n= chips=`). 남은 칸이 빈자리를 메우며 0.45초 동안 부드럽게 미끄러지고(`REFLOW_DONE reason=LOST`), 이어서 전부 회수와 같은 마나석 변환을 한다. 손실된 마나석은 부서질 뿐 변환하지 않는다.
4. 변환 후 마나석 빈자리도 같은 방식으로 메운다(`REFLOW_DONE reason=CONVERT`). 그 뒤 기존과 같이 기본·보너스 카운트, HUD로 코인 이동, HUD 카운트업으로 끝난다(`COMPLETE phase=MESO rows=`).

리그 점수 전용 영수증(2026-10-11, cargo에 `leagueConversion`이 있는 리그 경기)은 같은 화면·같은 1~3단계를 쓰되 카드는 `leagueConversion.rows`(지급하지 않은 획득물 목록)에서 만들고, 정지 뒤 메소 분기 대신 **리그 소멸** 단계로 간다. 보이는 칸이 `LEAGUE_SCORE_VANISH_STEP_SECONDS` 간격(전체 최대 `LEAGUE_SCORE_VANISH_MAX_SPAN_SECONDS`)으로 하나씩 마나석 변환과 같은 모양(위로 떠오르며 투명, 살짝 축소)으로 `LEAGUE_SCORE_VANISH_FADE_SECONDS` 동안 사라지고 칸마다 `REWARD_ITEM_POP` cue를 낸다. 같은 시간 동안(최소 `LEAGUE_SCORE_COUNT_MIN_SECONDS`) 하단 금액 칸이 **`최종점수`** 라벨로(메소 동전 `GoldIcon`은 숨김) 0에서 경기 확정 점수까지 카운트업한다(`[VRF] DE-REWARD LEAGUE_VANISH n= score=` → `LEAGUE_VANISH_DONE` → `COMPLETE phase=LEAGUE_SCORE`). 점수는 claim 응답의 `league.settlement.playerSummary.scoreBreakdown`(`ExpeditionPresentationSupportLogic`이 `leagueScore`로 전달)이며, 내역 줄은 “기본 + 탐험 + 라이벌 처치 + 보스 = 점수”다. 메소 HUD 대역·코인 이동·보너스 카운트·획득 아이템 오버레이는 없고, 끝나면 목록을 비우고 “모든 획득물이 리그 점수로 환산되었습니다”를 표시한다. 점수 정보가 없는 응답은 점수 칸을 `-`로 둔다. 빠른 완료·모션 최소화도 같은 최종 상태다. `leagueConversion`이 없는 영수증(규칙 고정 전에 시작한 리그 경기 포함)과 모든 일반 탐험 영수증은 위 메소 연출을 그대로 쓴다. 자동 리그 경기의 정산(`SHOW_AUTO_SETTLEMENT`)은 이 화면을 거치지 않는다.

손실 칸은 각 손실 행을 같은 자원·아이템의 보존 행 바로 뒤에 두고(같은 행이 없으면 맨 뒤) 일반 칸과 같은 모양으로 그린다. `lostRows`가 없는 cargo(업데이트 이전 영수증·중복 수령 재표시)는 손실 없음으로 보고 전부 회수 연출을 쓴다. 연출 중에는 목록 드래그·휠 스크롤을 잠그고 끝나면 다시 계산한다. 안전 마감은 창이 보이기 시작한 시점부터 “이 영수증이 실제로 재생할 단계 시간 합 + 2초”이며(손실·마나석 유무에 따라 늘어남), 넘으면 최종 상태로 정착한다. 칸별 `DE-REWARD ICON_BOUND` 로그는 제거했다. 연출 중 버튼은 활성 상태의 “결과 바로 보기”이며, 첫 입력은 어느 단계에서든 파편 삭제·창 위치/각도·칸 크기/색 복원 후 최종 수치·레이아웃(손실·마나석 칸 제거)만 정착시킨다(`COMPLETE phase=<중단 단계>`). 이후 “확인” 입력이 창을 닫고 완료 콜백을 한 번 호출한다. 빠른 완료 직후 0.18초는 중복 입력을 막아 최종 결과를 읽을 수 있게 한다. 모션 최소화 설정에서는 창 내려오기·부서짐 없이 즉시 최종 상태를 표시한다. Maker 표시 확인용 픽스처는 `tools/msw/fixtures/reward_settlement_sequence_client.lua`(`CASE`=`SUCCESS`/`LOST`, 지급·저장 요청 없음)다.

최종 정산 우측 상단 재화 HUD는 메소 아이콘과 메소 잔액만 표시한다. 에너지·차원결정은 표시하지 않으며 카운트업·빠른 완료·모션 최소화에도 동일하다. 보스 기여도 정산으로 회수한 장비·스킬석·소모품은 탈출 때 확정된 cargo의 아이템 목록으로 표시한다. 마나석 환전 연출은 해당 마나석 행만, 손실 연출은 손실 행만 제거하며 다른 아이템을 유지한다. 획득 아이템 오버레이에는 손실 행을 넣지 않는다. 이미 수령한 정산을 재요청해도 서버의 기존 영수증으로 같은 목록을 표시하고 추가 지급하지 않는다.

정산 후에는 “기본 메소 + 마나석 변환 + 추가 보너스 = 최종 획득 메소”를 계속 표시하고 일반 아이템 행은 수량 그대로 남긴다. 창 교체·종료 시 세대 번호로 늦은 콜백을 무효화하고 재활용 행의 위치를 복원한다. 수령 전 구형 RESULT의 “원정 완료 · 수령 예정 보상” 및 수동 정산 버튼 화면은 사용하지 않는다. `SHOW_MANUAL_SETTLEMENT`는 성공·보급 고갈·패퇴·던전 폐쇄 모두 신형 `RewardSummaryUI`를 열고 기존 claim을 자동 요청한다. 화면을 열면 coordinator가 정산을 바로 요청한다. 요청 중에는 리포트 창과 입력을 숨기고 모달 소유권·요청 처리는 유지한다. 실패 또는 화면 자체의 10초 대기 제한 초과 시 창을 표시해 재시도와 오른쪽 위 닫기를 제공한다. 닫기는 서버 보상·미확인 정산을 임의 변경하지 않고 본부로 복귀한다. 실패 화면이 추가 10초간 유지되면 미처리 run/영수증을 보존하고 본부로 자동 복귀한다. 성공·거절 응답 모두 원래 clientActionId를 전달한다. 재시도는 새 요청과 10초 제한을 시작하며, 성공한 영수증 화면에서는 복구용 닫기를 숨긴다. 닫기·재시도 이후 이전 요청의 늦은 응답은 화면을 다시 열지 않는다. claim 성공으로 실제 cargo를 받은 뒤에만 획득 효과를 재생한다. 실패 원인은 리포트 제목 아래 결과 요약 줄에 불투명한 빨간색으로 표시하고, 다음 성공·처리 중·즉시 보상 화면에서는 기본 청회색으로 복원한다. 탐험 종료 시 보급 부족·휴식 권장 토스트 배너는 표시하지 않으며, 아이템만 있거나 메소가 0·아이템 없음·cargo 없음인 결과도 같은 정산 화면을 거친다. 빈 정산에는 추가 아이템 없음 안내를 표시하고 획득 아이템 오버레이를 띄우지 않는다. 실패 여부만으로 실제 회수된 cargo를 숨기지 않는다.

### 보상 요약 아이콘 그리드 (2026-10-05)

전투 직후 즉시 보상·약탈 요약과 최종 정산(`RewardSummaryUI`)의 전리품 목록은 한 줄 행(76 높이, 4개만 보임) 대신 창고·탐험 가방처럼 **가로 6칸 아이콘 그리드**다. 칸은 94×94 `slot-empty`(간격 8)에 66 아이콘, 하단 등급 띠(`GradeFrame`, 보급 제외), 오른쪽 아래 흰 수량(`+N`/음수)을 둔다. 목록 영역(650×340)에 3줄 18칸이 보이고 4번째 줄이 살짝 비쳐 스크롤을 알린다. 칸은 왼쪽 위부터 채운다(`ChildAlignmentType` 0 TOP_LEFT, 2026-10-10, 이전에는 TOP_CENTER로 6칸 미만이면 가운데 정렬). `RecycleScrollView.CrossAxisItemCount=6`이며 `Spacing`은 빌더가 저장하지 못해 `RewardSummaryUILogic.OnBeginPlay`가 `GridGap`으로 지정한다. 드래그·휠 스크롤은 기존 그대로이며, 최종 정산 연출 중에만 잠긴다(2026-10-11).

이름·등급·종류·설명은 칸에 쓰지 않고 마우스를 올리면 파견 미리보기와 같은 공용 아이템 카드(`Window/ItemTooltip`, `MonsterInfoTooltipPresenterLogic`)로 보여 준다. 칸은 Button이라 스크롤 드래그를 빼앗지 않으며, 터치 기기는 탭으로 연다. 내용은 `RewardRowPresenterLogic.DetailCard`가 만든다: 자원은 회수 자원 표시표의 이름·설명과 종류 “재료”, 재료·소모품·스킬석은 창고 카탈로그 설명(스킬석은 익히는 스킬 포함), 장비는 이름·등급·“장비 · Lv.N”과 구분선 아래 창고 장비 상세와 같은 성능 줄(`ExpeditionMaintenanceRosterPolicyLogic.WeaponStatLines`/`NonWeaponStatLines`, 줄바꿈 연결)을 표시한다(2026-10-10). 장비 카탈로그(`EquipmentCatalogData`)는 서버 전용이므로 `EquipmentSpecPresenterLogic`(`Shared/Presentation`, PRESENTATION)이 칸이 그려질 때와 첫 호버 때 모르는 장비 템플릿을 모아 읽기 전용 `RequestGetEquipmentSpecs`(최대 32개, 템플릿 기본 효과만, 인스턴스·계정 데이터 없음)로 한 번 받아 세션 동안 보관한다. 응답 전에는 성능 줄 없이 카드가 뜨고, 응답이 오면 같은 결산의 같은 칸을 계속 가리키고 있을 때만 카드를 다시 그린다(로컬 캐시만 0.2초 간격으로 최대 8초 확인, 요청 재전송 없음). 다른 요청 ID·중복 응답은 무시하고, 응답이 없으면 8초 뒤 다음 호버에서 다시 요청하며 같은 템플릿은 최대 2회까지만 재시도한다. 최적화·각인 같은 개별 장비 정보는 보상 칸에 없으므로 표시하지 않는다. 등급은 아이템 등급 띠와 같은 `ItemGradePresentationLogic.ResolveGrade`를 쓴다. 칸 사이를 옮겨 다닐 때 0.12초 유예로 카드가 깜박이지 않으며, 목록 갱신·마나석 정리·창 닫기 때 숨긴다. 재사용된 칸은 이전 행 인덱스·자원 연결을 해제하고, 다른 행으로 바뀌거나 비워지면 이전 설명창도 숨겨 정산 연출과 설명이 다른 아이템을 가리키지 않게 한다. 레이아웃은 `patch_reward_summary_grid.cjs`가 작성한다.

### 진단 상세·경제 증거 연결 (2026-09-20)

문의 format 3는 오류 코드, 요청/업무 ID, 처리 단계·시간, 화면/일부 탭, 빌드·콘텐츠·밸런스 버전을 통합 동의 후 자동 첨부한다. 2시간/500묶음의 수집 범위와 통합 동의 opt-in을 유지하며 보유한 모든 묶음을 분할 전송·저장한다. 개별 요청 기록은 합치지 않으며 TIMEOUT 이후의 성공도 LATE_RESPONSE로 보존한다. 운영 조회의 선택 입력에 구매 ID 또는 `ref:요청ID`/`ref:업무ID`를 사용할 수 있다. RunHistory를 포함한 9개 도메인을 읽되 게임 상태 변경은 하지 않는다.

Resources의 선택 필드 `supportReceipts`는 상점/우편의 당시 처리 요약(최대 20건, JSON 3,500바이트)을 기존 저장에 동봉한다. 계정 마이그레이션·기본값 생성·별도 저장 호출은 추가하지 않는다. 누락된 과거 기록은 재구성하지 않는다. 이 보조 필드는 지급/중복 방지 판정에 사용하지 않는다. 저장 실패 시 기존 UoW와 함께 롤백된다. 상세 계약과 빌드 ID 생성 절차는 문의 운영 문서의 format 3 절을 따른다.


### 문의 직접 알림 (2026-09-21)

운영 문의함의 **이 문의 로그 다운로드**는 공식 HttpService와 LiveOps HTTPS 설정으로 Oracle 수집기에 전송한다. 수집기는 분석 문서와 분리된 `support.sqlite`에 원자 저장하고, `tools/msw/liveops/StartSupportExports.cmd`가 새 자료를 `SupportExports/MAKER/` 또는 `SupportExports/PUBLISHED/`의 원본 JSON과 HTML로 내려받는다. ID를 비우면 접수 당시 자료만 사용하고, 입력하면 현재 계정/관련 기록 심화 조회를 사용한다. 최대 1,200,000바이트이며 길이·체크섬·SHA-256·스키마 검증 전에는 완료 처리하지 않는다. 수동 내보내기 UI의 STORED는 Oracle 커밋 및 선택 문의의 5분 유효 링크 발급 완료다. 자동 보관의 archive.state=STORED는 외부 원자 저장 ACK이며 링크 발급·PC 파일 저장과 별개다. 표시된 주소를 브라우저에 붙여넣어 해당 문의의 HTML/JSON을 받으며 프로젝트·Python·CMD가 필요하지 않다. 만료 후 다시 요청하며 PC 저장 여부는 브라우저 다운로드 목록에서 확인한다. tools/msw/liveops/StartSupportExports.cmd는 이미 내보낸 자료의 선택적 일괄 보관 도구다. Discord에는 문의 알림만 보내며 MSW 엔진 전체 로그는 사용하지 않는다.

문의 안내 버전 7은 통합 동의 후 게임 기록 자동 첨부, 운영자 Discord 알림, 통합 기록의 개발자 관리 서버 보관을 알린다. 기존 버전 5·6 문의의 알림 재시도도 계속 지원한다. 새 문의는 MSW 저장본의 discord 필드에 PENDING/SENDING/SENT/RETRY/BLOCKED 및 시도 횟수를 보존한다. SupportDiscordStorageLogic은 서버 전용 `config.webhook`으로 알림 채널에 문의 내용만 발송하며 진단 로그는 포함하지 않는다. 첨부에 동의한 noticeVersion=7 저장 문의의 통합 기록은 `SupportInquiryArchiveStorageLogic`이 접수 당시 자료만 고정한 format1 본문으로 LiveOps HTTPS 수집기에 자동 보관한다. 기존 v7 inline/blob 저장본도 같은 조건으로 재발견하며 v5/v6는 자동 보관 동의로 추정하지 않고 원본 읽기·수동 내보내기를 유지한다. 운영자의 명시적 수동 내보내기도 계속 제공한다.

경로 분리: `config.webhook`은 Discord 문의 알림 전용이고, 통합 기록은 LiveOps HTTPS 설정으로 Oracle에 보관한다. 신규 내보내기에 `exportWebhook`·Discord 봇·로그 채널은 사용하지 않는다. PC 다운로드 토큰은 ingest·분석 반출 토큰과 분리한다.

문의하기(`SUPPORT`)는 임무 패널과 같은 M 팝업으로 홈을 유지하고, 닫을 때 홈을 다시 페이드인하지 않는다. 작성 화면에는 기본 해제된 통합 동의 한 줄·자세히 보기·전송 버튼을 표시한다. 분류는 밝은 입력 상자에 선택값을 좌측 정렬하고 우측에 독립 ▼ 영역을 둔 드롭다운이다. 네 항목(버그/오류 제보, 게임 개선 의견, 결제 및 재화, 기타)을 세로로 펼치며 선택하면 접힌다. 현재 문의 작성 화면이 전환 없이 대기 중인 최종 접수 성공에만 문의창을 닫고 홈 전환 완료 후 공통 `NoticePopupLogic` 큐에서 `PopupGroup/PopupBack/ReceiptCard`를 표시한다. 화면을 닫아도 같은 네이티브 사용자/프로필의 분할 전송은 계속되고 숨겨진 성공은 화면을 이동시키지 않으며 안전한 `PRODUCT_HOME`에서 카드 표시를 기다린다. 문의함 조회와 제출 요청 상태는 별개다. 제목은 “접수가 완료되었습니다.”이며 분류별 처리 안내와 하단 가운데 확인 버튼을 사용한다. 카드 높이는 본문 선호 높이에 맞추고, 기존 일반·취소 팝업 레이아웃은 유지한다. 분류 → 문의 내용 → 발생 시점과 경과 시간 안내 순서로 배치한다. 발생 시점의 예시와 정확도·생략 안내는 입력칸 placeholder로 합치고 별도 추신 줄을 숨긴다. 동의 문구와 체크 표시는 별도 고정 영역을 사용하여 체크 전후 문구가 움직이지 않는다. 체크박스 자체에도 동의 토글을 연결하며 체크 표시는 폰트 글리프 대신 체크 아이콘의 Enable로 전환한다. 개인정보 입력 주의는 문의 내용 입력칸 위에 상시 표시한다. 상세 안내의 내부 제목은 숨기고 각 단락을 하이픈(-)과 빈 줄로 구분한다. 첨부 안내는 접수 시각 기준 2시간의 게임기록으로 간략히 쓰고 묶음 수와 사본 삭제 절차 설명은 생략한다. 30일 보관은 MSW 문의 저장본으로 한정해 안내한다. 문의 화면의 나열 구분자는 쉼표를 사용한다. 제목과 닫기는 헤더보다 앞에 오도록 화면 진입 시 형제 순서를 보정한다. 분류·발생 시점 라벨은 입력칸과 세로 중앙을 맞추고 발생 시점 입력 글자는 어두운 색을 사용한다. 문의창은 메인 화면 계열의 표면·헤더를 임무 패널과 공유하며 M 크기를 유지한다. 문의 내용 입력칸은 1420×320으로 확장하고 발송은 하단 가운데에 배치한다. 초기 재현 방법 안내는 표시하지 않고 전송 상태·오류만 필요할 때 안내한다. 자세히 보기 버튼의 문구는 고정하며, 제목 띠 없는 안내 팝업은 실제 글 높이에 맞춰 크기를 조절하고 자세히 보기 재클릭 또는 패널 바깥 클릭으로 닫는다. 상세 안내의 스크롤바는 숨기며 안내가 길면 본문만 스크롤한다. 상세 안내는 닫기 버튼 없이 자세히 보기 재클릭 또는 패널 바깥 클릭으로 닫는다. 카드 내부 클릭은 닫힘으로 전달하지 않는다. 카드 폭은 1200, 높이는 본문 표시 높이+48로 줄이고 본문을 가운데 배치한다. 문의창의 기존 파란 X는 종전보다 16 위로 올린다. 목적·항목·보관·전송 경로·거부 시 영향을 안내하고 원시 로그는 표시하지 않는다. 운영탭(`OPERATIONS_ADMIN`)은 같은 테마의 L 화면이며 바깥 클릭으로 닫지 않는다. 전용 작은 헤더와 업무별 왼쪽 탐색을 사용하고, 공통 L 헤더 배치가 전용 헤더·닫기 위치를 덮어쓰지 않는다. 전체 내보내기 같은 고급 명령은 설정의 콘솔에서 권한 확인 후 실행한다. 계정 분류에는 선택 계정 내보내기를 둔다. 서버 권한 조회와 레이아웃 준비가 끝난 뒤 운영 화면 페이드를 시작한다. 두 화면의 종료 중 루트 표시 상태는 공통 전환기가 소유한다.

### 탐험가방 드래그·쓰레기통 (2026-09-22)

기존 우측 탐험가방의 슬롯에 `UITouchReceiveComponent`를 연결합니다. 슬롯 상단의 회수 순위·제외·런 전용 라벨은 표시하지 않습니다. 드래그 중에는 별도 아이콘이 포인터를 따라가며 다른 슬롯에 놓으면 두 종류를 맞바꿉니다. 가방 아래 88×88 쓰레기통은 드롭 시 기존 확인 모달을 재사용해 종류명·전량·되돌릴 수 없음을 표시합니다. 예(Y)/아니요(N)로 결정하며 서버 응답 전 로컬 아이템을 제거하지 않습니다. 확인 중 버전이 바뀌면 다시 선택하게 합니다.

#### 정렬 버튼·세로 스크롤 (2026-10-05)

- `InventoryRoot/SortButton`(96×48)은 우상단(-14,-20)에 있습니다. 쓰레기통과 같은 갈색 전체 이미지 캡슐이며, 던전 스킨에서는 `BTN_SECONDARY`/`TEXT_ON_SECONDARY`로 바뀝니다. 도움말·정렬·쓰레기통은 고정 크기의 Simple 전체 이미지로 표시하며 테마 변경과 쓰레기통 danger hover에서도 분할하지 않습니다. 쓰레기통 라벨은 전용 `ui.manual.inventory.discard_button`으로 `버리기`를 표시하고 봉인 상자의 기존 번역 키와 분리합니다. 왼쪽에 아래로 짧아지는 크림색 막대 3개(`Bar1~3`), 오른쪽에 `ui.manual.inventory.sort`(정렬/Sort) 라벨이 있습니다. 제목(`Title`)은 220 폭에 BestFit 20~30을 적용해 영어 제목도 버튼과 겹치지 않습니다.
- 빌더는 `tools/msw/builders/patch_manual_bag_sort_button.cjs`(멱등)입니다.
- 클릭은 `ManualExplorationRequestPollSupportLogic.SupportWireAbandonHandlers`가 연결하고 `_ManualExplorationBagUILogic:RequestSort`를 호출합니다. 편집 가능(`CanEdit`)하고 드래그 중이 아니며 2종류 이상일 때만 `BAG_SORT`를 보냅니다. 서버 응답의 새 버전이 오면 가방을 다시 그리고, 로컬에서는 순서를 바꾸지 않습니다. 로그는 `DE-BAG SORT_REQUEST`/`SORT_SKIPPED`, 서버는 `DE-BAG COMMAND command=BAG_SORT first=<최상단>`입니다.
- 가방 `Grid`는 기존부터 세로 스크롤 `GridViewComponent`입니다. 칸 112, 3열, 간격 12, 우측 30 패딩이며 칸 수는 `max(12, 종류 수)`입니다. 12칸(4줄)은 한 화면에 들어가므로 스크롤바는 `AutoHide`로 13종류 이상일 때만 나타납니다. 예전 밝은 나무 패널용 갈색 8px 핸들은 어두운 던전 스킨에서 보이지 않아, 10px 크림색 핸들(0.91,0.84,0.68,0.95)과 옅은 어두운 트랙(검정 0.28)으로 바꿨습니다(`applyManualBagScrollbar`). GridView 스크롤바 색은 스크립트에서 읽고 쓸 수 없어 테마별로 바꾸지 않습니다. 드래그 중에는 스크롤을 잠급니다.

### 운영관리 프론트 보완 (2026-09-22)

운영 왼쪽 업무 탐색 6개와 이전 화면 버튼의 터치 높이는 88이며, 업무 버튼 사이는 20 간격이다. `홈으로`는 140×88 텍스트 버튼이다. 편집 안내와 확인 메시지는 기존 최소 글자 크기를 유지한 BestFit·말줄임으로 긴 문구를 수용한다. 승급 성향 선택의 닫기·재조회도 텍스트 액션 형태를 유지하며 불투명 버튼 스킨을 사용한다.

정비의 대원·교관 목록은 각각 `Gallery/RosterGrid`, `Gallery/Instructors/RosterGrid`의 단일 템플릿을 재사용한다. 미사용 정적 대원 카드 8개와 교관 카드 6개는 작성 UI에서 제거했으며, 기존 선택·필터·스크롤·교관 배정 경로는 그대로다. 구 `Gallery/Cards` 컨테이너는 기존 숨김 참조를 위해 빈 상태로 남기고 Footer는 교관 페이지 상태 참조를 보존한다.

운영 사건은 `문의·사건 → 운영 사건 목록/새 사건`에서 직접 생성·조회·수정한다. 상태·심각도·분류·담당자·관련 사고·대상 계정·증거·처리 결과·재발 방지·메모의 10개 항목을 페이지로 제공하고, 전체 값을 1800자 입력란에서 수정한다. `이 사건으로 보상`은 사건 번호를 선택 계정 보상에 넘긴다. 사건 수정은 읽은 revision으로 충돌을 검사한다. 카탈로그 재진입은 최신 서버 스냅샷을 요청하지만 응답 적용은 다시 요청하지 않으며 다른 작업 양식을 덮어쓰지 않는다. 예약 공지 본문은 따옴표와 `|`를 보존한다. 우편 검토에는 `attachmentJson`의 보상과 수량을 표시한다. Maker 테스트 5개는 설정·도구에서 직접 실행하며, 인자가 없는 요청은 빈 Lua 테이블을 JSON에 넣지 않는다. 복원 확정은 응답 전 중복 클릭을 막는다.

### 몬스터 정보 툴팁·던전 보스 카드 (2026-09-28)

- **탐험하기 던전 미리보기**(`ExpeditionDispatchUI` `DungeonStep/DropPopup`): 몬스터 칸을 클릭하면 팝업에 보유 스킬 아이콘 줄(`Skills/Slot1..6`)과 드롭 목록이 나온다. 일반 보스는 런마다 정해지는 추가 스킬을 "?" 칸 하나로 표시하고, 드롭 목록 끝에 무작위 추가 스킬석 칸을 둔다. 스킬 칸·드롭 행에 올리면 공용 정보 카드(`DungeonStep/InfoTooltip`, 정비하기 스킬 툴팁과 같은 구조·색)가 뜬다. 스킬은 등급·액티브/패시브·숙련도 Lv.10 기준 설명과 쿨타임, 드롭은 종류·설명이며 스킬석은 배우는 스킬 이름과 설명을 덧붙인다. 스킬석 행 아이콘은 선택 디자인 1번의 사각 비석형 배경 5종(COMMON 회색·RARE 초록·EPIC 파랑·LEGENDARY 보라·ULTIMATE 금색)에 해당 스킬 아이콘을 안쪽 네모 테두리에 맞춰 전체 아이콘의 54% 크기인 흰 네모 바탕으로 합성한다. 삽입 위치는 전체 폭의 -1%·높이의 +1%로 보정해 원본 네모 영역의 중심에 맞춘다. 공용 SkillStoneIconPresentationLogic이 목록 재사용 시 이전 아이콘을 지우며, 창고·탐험 가방·보상·드롭 연출·상점·스킬 관리에도 같은 표시를 적용한다. Maker의 OPEN_WAREHOUSE 완료 후 공용 렌더러 샘플 5종의 배경·중앙 아이콘·46.44px 크기·일반 아이템으로 교체 시 초기화를 검사해 실패 0건을 확인했고, 5종 배경과 대표 스킬 아이콘의 실제 리소스 로드도 모두 성공했다.
- 스킬 칸과 드롭 행은 Button이며 `ButtonStateChangeEvent`의 Hover/Normal로 카드를 열고 닫는다(모바일은 탭). 드롭 팝업은 클릭한 뒤 마우스 이탈로 닫히지 않으며 닫기 버튼 또는 던전 선택 변경으로 닫는다. 내부 정보 카드는 이탈 후 0.2초 지연으로 닫는다. 데이터: `PlayerClientSnapshotProjectorLogic.BuildDispatchMonsterPreview`(`skills`, 보스 `extraSkill{grade, phaseTwoHpBp}`, 무작위 스킬석 행). 칠하기: `ExpeditionDispatchRosterViewSupportLogic`, 카드 채우기: `MonsterInfoTooltipPresenterLogic`. `.ui` 빌더: `tools/msw/builders/patch_dispatch_monster_info.cjs`. 그리기 순서는 `DungeonStep`의 등급·던전 버튼과 미리보기 위에 드롭 팝업, 그 위에 정보 카드다. 이전에는 팝업이 첫 자식이라 던전 선택 버튼에 가려졌다(2026-10-02 플레이테스트). 드롭 목록 스크롤바는 8px 반투명 손잡이다(`patch_dispatch_popup_order.cjs`).
- 던전 미리보기 정렬(2026-10-06): 보스 그림 아래 이름은 표시하지 않는다. 일반·정예 몬스터의 4열 그림 줄은 y=16/-40/-96으로 내려 보스와 분리하며 설명은 y=-170이다. 드롭 팝업 제목은 몬스터 이름만 중앙에 표시한다(`마노`, `· 드롭` 접미사 없음). `SkillsLabel`·`DropsLabel`과 첫 스킬 칸의 왼쪽 경계는 팝업 왼쪽에서 28px로 같으며, 56px 스킬 칸을 72px 간격으로 놓는다. 목록은 464×312이고 아이콘·아이템 이름에 같은 행 여백을 사용한다. `alignDispatchMonsterInfo`와 선택·파란 테마 빌더도 같은 배치를 유지한다.
- 몬스터 드롭 팝업은 클릭 위치와 관계없이 UI에 지정된 원래 위치(`DungeonStep` 중앙, anchoredPosition=(0,0))에서 열린다. `ShowMonsterDrops`는 마우스 좌표로 팝업 위치를 계산하거나 이동하지 않으며, 닫았다 다시 열거나 다른 몬스터를 선택해도 같은 위치를 유지한다.
- **던전 내 보스 카드**(`PartyStatusHudUI` `ScreenRoot/BossCard`): 보스 전투(일반·히든·차원) 재생 중 우측 상단(대탐험대 전투의 라이벌 줄 자리)에 초상화·역할·이름·HP를 표시한다. 카드에 올리면 아래 `BossDetail`에 HP·공격/마법·방어/마법 저항·물리/마법 피해 감소·회피·공격 속성·약점과 보유 스킬 아이콘이 나오고, 아이콘에 올리면 `BossSkillTooltip`에 스킬 설명이 나온다(2페이즈 추가 스킬은 사용 조건을 덧붙임). 모바일은 카드 탭으로 열고 닫으며 아이콘 탭으로 스킬 설명을 연다.
  - 보유 스킬 아이콘(2026-10-11): 56px 칸 3열·2행을 104px 간격으로 놓고, 각 행 첫 칸의 왼쪽 경계를 `Title`·`Stats`·`SkillsLabel` 텍스트와 같은 패널 왼쪽 20px에 맞춘다(가운데 정렬 아님). 칸마다 88px `TouchArea`가 가장 위의 입력 그래픽이므로 칸과 `TouchArea` 모두 `UITouchReceiveComponent`를 갖고 `UITouchEnter/Exit`로 hover를 받는다(드롭 팝업 스킬 칸·정비 스킬 칸과 같은 방식). 설명 내용은 공용 `MonsterInfoTooltipPresenterLogic:ShowSkillEntry`가 만들고, 카드는 같은 `ScreenRoot`에서 맨 위 형제로 올라가 `BossDetail` 위에 그려진다. 아이콘을 벗어나면 0.1초 뒤 숨기되 같은 칸·다른 칸 위에 있으면 유지하고, 패널을 닫으면 함께 숨긴다. 패널은 포인터가 카드·패널 사각형 밖으로 나갔을 때만 0.25초 뒤 닫는다. `.ui` 빌더: `tools/msw/builders/patch_boss_detail_skill_hover.cjs`(`patch_remaining_ui_qa.cjs` `repairBoss`에서도 호출).
- **던전 지도 보스 마커**: `ManualExplorationUI`의 `NodePrefab/BossMarker`는 공개된 보스 노드에 초상화·HP 비율을 표시한다. 이동 가능 여부와 가시성을 분리하므로 닫힌 인접 연결에서도 보스 위치를 알 수 있다. `CombatBadge`는 실제 교전 중에만 주황색 `교전 중` 문구를 초상화 하단에 표시한다(`ui.manual.boss.engaged`). 시작·종료 상태는 HP가 같아도 지도 렌더 서명을 바꾸며, 풀 재사용 시 배지·문구를 비운다. 처치된 일반 보스는 기존 중앙 게이트 마커를 유지하고 HP/교전 표시를 숨긴다. 생성 빌더는 `patch_boss_node_combat_badge.cjs`이며 `patch_hidden_boss_altar_ui.cjs`에서 함께 호출한다.
- 대원 상태 스트립은 26×26 아이콘 8칸(4열·2행)이다. 전용 스킬 ID의 아이콘을 우선 사용하며, 일반 효과는 `CombatStatusPresentationData` → `PresentationAssetData`의 공용 효과 그림 16종과 기본 대체용 2종을 사용한다. 공용 18종은 고유스킬의 공식 아이콘 화풍·둥근 사각 테두리·밝은 내부 배경·그림 비율을 참고해 다시 제작한 32×32 RGBA PNG이며 바깥 모서리를 투명하게 처리한다. 중심은 큰 단일 사물 또는 흰 인물이며 굵은 외곽선·2~3단계 명암·주변 효과 1~2개 이하로 실제 32px에서 구별하도록 제작한다. 약화/주는 피해량 감소는 WEAKEN 그림을, 취약/입는 피해량 증가는 VULNERABLE 그림을 공유하되 각 효과의 이름·계산·중첩·해제 판정은 유지한다. 원색·알파 1·`ImageType.Simple`을 유지하고 툴팁으로 실제 효과 이름·설명을 제공한다. 탐험 세로 카드 간격은 190이며, 전투는 초상화 아래에 표시한다. 공유 보스는 SPAWN의 partyId와 참여 대원 번호로 관찰자 소대만 HUD에 연결한다. 게임 카탈로그는 기본 대체용·미사용 예비 그림을 제외한 16개 카드를 표시한다.
- 수치는 보스 SPAWN cue의 `bossDetail`(`HeadlessCombatLogic:BuildBossSpawnDetail`, 등급·티어·디버프 보정 후 실제 값)이며 HP는 재생 HP cue로 갱신한다. 경로: `PlacementCombatPresenterLogic` → `PartyStatusHudSinkLogic:PresentBossSpawn`/`ApplyBossHpCue` → `PartyStatusHudUILogic`(소유자 `MANUAL_REPLAY`일 때만) → `BossStatusCardPresenterLogic`. 전투 해제·세션 리셋 시 숨긴다. `.ui` 빌더: `tools/msw/builders/patch_party_status_boss_card.cjs`.
- **저체력 붉은 화면**(`PartyStatusHudUI` `ScreenRoot/LowHealthVignette`, 2026-10-05): 던전(탐험 지도·전투 재생)에서 내 소대 대원 HP 평균이 50% 미만이면 화면 가장자리가 옅게 붉어지고, 30% 미만이면 더 진해지며 천천히 맥박친다(동작 줄이기 설정이면 맥박 없음). 평균은 HUD에 표시된 대원 HP로 계산하고 쓰러진 대원은 0으로 센다. 보급품도 같은 오버레이를 사용한다(2026-10-07): 최대 보급품 대비 비율이 아닌 실제 수량이 20 미만이면 약한 WARN, 0 이하면 강한 CRITICAL이며 체력 경고와 겹치면 체력 경고 단계를 그대로 유지한다. 체력이 정상일 때만 보급품 단계로 표시하며, 겹쳤다는 이유로 더 강한 단계로 올리지 않는다. 보급품 회복 시 체력 경고만 남기고, 둘 다 정상화되면 서서히 사라진다. `PresentManual`이 `ReportSupply`로 공급하며 전투 중 지도 스냅샷은 재생 체력을 덮어쓰지 않고 보급품만 갱신한다. 세션 종료·소대 변경 때 보급품 경고도 함께 지운다. 단계가 바뀌면 투명도가 서서히 바뀐다. 스프라이트는 가운데가 투명한 흰색 비네트(그룹 D3vBO 리소스 `cee34171458d430ab7b3da27189d5c78`)를 붉게 칠한 것이며, `ScreenRoot`의 첫 자식이라 HUD 카드·보스 카드보다 뒤에 그려지고 입력을 막지 않는다. HUD와 함께 켜지고 꺼지므로 지도 모달이 열리면 숨고, 던전을 나가거나 소대가 바뀌면 즉시 지운다. 경로: `PartyStatusHudUILogic`(`PresentManual` 대원 행·`ApplyReplayHpCue`의 player 쪽) → `LowHealthVignettePresenterLogic:ReportMemberHp`, `ResetSession`·소대 변경 → `Clear`. 기준·투명도·맥박·색은 `UIPresentationRuleData`의 `LOW_HP_VIGNETTE_*`. `.ui` 빌더: `tools/msw/builders/lib/low_health_vignette_ui.cjs`(`build_party_status_hud_ui.cjs`에서 호출).

이벤트 피해 번쩍임(2026-10-11)은 `Flash(peakAlpha)`가 담당한다. 이벤트 실패로 피해를 입으면 `EventOutcomeFeedbackPresenterLogic`이 0.85로 한 번 호출한다.
- **모양**: 0.06초 만에 최고치로 올랐다가 0.6초 동안 제곱 곡선으로 떨어진다.
- **단계와의 합성**: 현재 단계 투명도와 `max`로 합친다. 번쩍임이 끝나면 원래 단계(정상이면 꺼짐)로 돌아가며, 단계 상태는 바꾸지 않는다.
- **정리**: `Clear` 시 함께 정리한다.
- **로그**: `[VRF] DE-VIGNETTE FLASH`, `[VRF] DE-VIGNETTE FLASH_DONE`.
- **표시 조건**: HUD가 켜져 있을 때만 보인다. 이벤트 창 동안에는 `SetMapEventLayout`으로 HUD가 켜져 있다.

### 스킬 아이콘·쿨타임·전투 상세 (2026-09-30)

머리 위 버프·디버프 줄은 배우 이미지의 전체 표시 영역 위쪽 경계에서 4px 띄운다. 현재 크기·피벗·확대·회전·반전과 몬스터 스프라이트의 추가 배율·위치 보정을 반영하며, 캐릭터 높이를 고정 비율로 줄여 잡지 않는다. 아이콘 줄의 하단 피벗을 사용해 아이콘 아래쪽이 이미지 안으로 들어가지 않게 하고, 이동·공격 자세·정지 중 넉백에도 위치를 갱신한다. 기존 아군 HUD 상태 줄과 몬스터/라이벌의 머리 위 표시 소유권은 유지한다.

- 정비 대원 상세의 스킬 영역은 600×116이며 고유 1개·일반 5개 슬롯을 80×80으로 안쪽에 배치한다. 슬롯 내부 여백은 72px, 실제 아이콘은 64px이다.
- 정비·던전 미리보기·레벨업 스킬 선택·전승·보스·전투 상세·초상화 아래 스킬은 폭 420px의 공용 툴팁을 사용한다. 이름 → 등급 → 액티브/패시브 → 전체 효과·쿨타임 순서로 표시하며, 현재 숙련도·전승 제한·전투 상태와 실제 총/잔여 쿨타임은 본문 아래에 보존한다. 몬스터 스킬은 공용 숙련도 기준 설명을, 고유 스킬은 해당 아이콘의 실제 차수를 사용한다. 6개 카드의 배경·테두리·글꼴·정렬은 `standardizeInfoTooltip`과 `patch_shared_skill_tooltips.cjs`로 동일하게 저작하며 기존 위치·입력 수신권은 유지한다. 공용 카드 내부는 화면 테마 재적용 대상에서 제외하여 홈/던전 왕복 때도 같은 형식을 유지한다. 72px 테두리 안에 64px 원본 아이콘을 배치하고 제목 28px·본문 26px을 사용한다. 비어 있는 등급·레벨 행은 접고 본문 높이를 측정해 카드 높이를 정한다.
- 전투의 선택 대상·보스 상세는 480×740 패널이다. 캐릭터와 몬스터 모두 현재 스탯만 두 열, 페이지당 최대 10개로 표시하며 보유 스킬 6개·적용 효과 12개씩 페이지를 나눈다. 시작 수치는 화면에 표시하지 않고 비교 기준으로만 사용하며, 현재 수치 뒤에 시작 대비 부호 있는 변화량을 괄호로 붙인다(예: `130 (+25)`, `-20% (-30%)`). 시작 대비 이로운 변화는 빨간 현재 수치, 해로운 변화는 파란 현재 수치로 표시한다(회복 감소·약화는 값이 커질수록 해로운 변화). 변화가 없거나 비교 데이터가 없으면 기본 글자색이며 변화량을 붙이지 않는다. 행의 다각형 화살표는 이 월드에서 렌더링되지 않아 변화량 문자가 방향을 대신한다. 이동속도는 둔화를 뺀 실제 이동 실효값이라 둔화가 걸리면 파란 감소로 바뀐다(2026-10-03 플레이테스트). 적용 효과·상대 머리 위 아이콘의 버프는 빨간 테두리·상승 화살표, 디버프는 파란 테두리·하락 화살표로 구별하며 스택·패시브·초과 개수 칸에는 방향 화살표를 붙이지 않는다. 현재 수치는 서버 INSPECTION cue를 그대로 사용하고 효과 해제·대상 교체·페이지 재사용 시 색과 방향을 다시 설정한다.
- 상세 패널 배치(2026-10-06, `patch_combat_inspection_panel.cjs`): 위에서부터 제목+닫기(보스는 다음 보스) → 초상화·이름·HP/MP → `현재 스탯` 줄(오른쪽 끝에 `다른 스탯` 페이지 버튼) → 스탯 2열×5줄 → 보유 스킬 → 적용 효과 순이다. `다른 스탯` 버튼은 스탯 칸과 겹치지 않도록 제목 줄에만 둔다. 스탯은 한 줄 행(214×38, 간격 42)으로 왼쪽에 흐린 남색 이름, 오른쪽 정렬 굵은 수치를 둔다. 하단의 넓은 검은 페이지 막대는 없애고, 스킬·효과가 두 페이지 이상일 때만 `적용 효과` 줄 오른쪽에 `효과 더 보기  1/2` 버튼을 띄운다. 닫기·다른 스탯·효과 페이지 버튼은 높이 56에 밝은 보조 버튼의 소형 스킨(`UI.BLUE_BUTTON_SAFE.SECONDARY`)과 남색 글자를 쓰며, 고정 크기에서 테두리가 겹치지 않도록 Simple 전체 이미지로 표시한다. 생성 정책과 SlicedButtonPresentationLogic도 이 Inspection 버튼의 전체 이미지 설정을 유지한다. 테두리 40px 원본은 이 높이에서 가운데에 세로 이음선이 생긴다.
- 스킬 사용 후 아이콘은 12시부터 시계 방향으로 밝아지며 남은 초를 표시한다. 실제 전투는 서버가 투영한 종료 틱·총 틱과 재생 시계를 사용하므로 일시정지·배속에 맞춰 움직인다. 스킬 시연은 선택 스킬 데이터의 쿨타임으로 같은 표현을 제공한다.
- 전투 아군의 스킬은 보드 왼쪽 패널이 아니라 `PartyStatusHudUI` 초상화 카드 아래(HP 바 바로 밑, 카드 기준 y -166)의 `Skills` 줄에 둔다(2026-10-03). 42px 슬롯(38px 원본 아이콘)을 3열·최대 2행(6개)으로 놓고 액티브 스킬만 표시하며, 사용 후 12시부터 시계 방향으로 밝아지는 방사형 차폐와 잔여 초를 표시한다. 상태 줄은 스킬 줄 아래로 내려간다(1줄 -212, 2줄 -258, 스킬 없음 -164). 상대 탐험대 전투의 오른쪽 라이벌 초상화에도 같은 줄을 둔다. 마우스 hover·모바일 탭으로 HUD의 `BossSkillTooltip`(폭 420)에 스킬 유형·설명·실제 총/잔여 쿨타임을 표시한다. 머리 위 아군 아이콘은 두지 않는다. 오른쪽 상세는 보스·일반 몬스터·라이벌 이미지의 PC 좌클릭·모바일 탭(기존 우클릭도 지원)으로 선택한 뒤에만 열며, 닫으면 숨긴다. 전투 진입·보스 등장·선택 닫기 시 보스 상세를 자동 표시하지 않는다.
- 스킬 시전 카드: 액티브 스킬을 사용하면 400×84 어두운 카드(초상화 70px·스킬 아이콘 56px·시전자 이름 19px·스킬 이름 26px 굵게, 아군 하늘색/적 주홍 가장자리 띠)가 시전자 쪽 화면 가장자리에서 0.22초 동안 미끄러져 들어오고, 2.2초까지 56px 위로 떠오르며 투명해진다. 아군 카드는 보드 왼쪽(`Inspection/CastFeedParty`, 12,-330), 몬스터·보스·상대 탐험대 카드는 오른쪽에 좌우 대칭(`CastFeedEnemy`, -12,-330; 보스·선택 상세가 열려 있으면 그 왼쪽)으로 나온다. 새 카드는 아래 칸에서 나오고 기존 카드를 92px씩 위로 밀어 올리며, 한쪽 최대 5장이 넘으면 가장 오래된 카드를 재사용한다. 패시브 발동은 카드를 만들지 않는다. 재생 일시정지 시 멈추고 배속과 무관하게 실제 시간으로 읽히며, 동작 줄이기 설정에서는 이동 없이 페이드만 한다. 빌더: `tools/msw/builders/build_combat_skill_cast_hud.cjs`.
- 전투 상대·시연의 머리 위 상태 슬롯은 36px이며, 중첩 숫자의 검은 배지는 실제 아이콘의 우측 하단 안쪽에 둔다. 배지 너비는 아이콘의 1/2, 높이는 1/3(면적 1/6)이며 흰색 숫자는 여백 0·중앙 정렬·BestFit으로 배지 안을 채운다. 전투 상세의 상태 슬롯도 같은 비율을 사용한다. 시연 목록은 38px 아이콘, 선택 영역은 82px 테두리와 72px 아이콘을 표시한다.

### 기본 공격 동작의 공속 반영

`HeadlessCombatActionLogic`은 기본 공격 WINDUP에 `basicMotionIntervalMs`를 기록한다. `PlacementCombatEffectsPresenterLogic.RequestMotionWithCadence`는 평타 배율 `min(2, 1000 / basicMotionIntervalMs)`를 캡처하고 몸 동작의 시작 간격을 게임 시간 최소 0.5초로 둔다(`MaxBodyMotionsPerSecond=2`). 몸 동작이 이미 재생 중이거나 표시 대기가 남으면 최신 요청 1개만 유지하며 스킬 동작을 우선한다. 표시 대기는 몸 동작이 끝나도 남은 시간만큼 유지되고 일시정지·피격 정지에서 멈춘다. 아바타 이벤트에는 평타 배율 × 시작 시 전투 배속을 전달하고, 몬스터 스프라이트는 프레임마다 평타 배율 × 전투 배속을 적용한다. 종료·사망·재사용에서는 배율과 표시 대기를 지운다. 기존 리플레이의 간격 필드 누락은 평타 배율 1로 호환한다.

실제 공격·피해·숫자 표시·기본 투사체는 몸 동작의 초당 2회 제한을 공유하지 않는다. `RequestMotion`의 SKILL 요청은 `PresentIndependentSkill`로 각 실제 시전의 독립 이펙트와 impact job을 시작한 뒤 몸 동작만 대기시킨다. `AcquireSkillEffectLayer`가 액티브/패시브의 완료된 공간을 재사용하고 동시 재생이 많으면 공간을 늘린다. 이전 클립이나 투사체를 덮어쓰지 않으며 각 클립 종료 또는 8초 watchdog에서 공간을 반환한다. 같은 종류·대상·스킬의 이후 틱 발동을 0.75초 제한으로 생략하거나 동시 8개 때문에 버리지 않는다. 실제 스킬 발동 조건·쿨타임과 공통 cue 예산은 유지한다. 재생 중 배속 전환·정지의 네이티브 아바타 반영은 추가 런타임 검증 대상이다.

### 정비·던전 선택 간격 및 비개방 표시

정비 캐릭터·교관 탭은 Window 기준 y=364, 갤러리 필터·정렬은 Gallery 기준 y=326으로 분리한다. 탭의 88px 입력 영역과 필터 사이 간격을 확보하며 진입·재렌더 모두 같은 위치를 사용한다. 탐험 안내문은 Content 위의 별도 안내 영역에 배치한다. 우측 미리보기는 보스·일반 몬스터·설명·난이도 편집 버튼을 세로로 분리하고 편집 버튼은 상세 패널 하단 안쪽에 둔다.

던전 선택 버튼은 왼쪽 DungeonName에 이름, 오른쪽 DungeonSummary에 지형과 권장 전투력을 표시한다. 노드 수는 우측 상세 패널에만 남긴다. 변이 비개방일에는 회색 UI.DISPATCH_CHOICE.DISABLED 표면과 ui.dispatch.closed_day(비개방 요일)만 표시하고 이름·요약을 숨긴다. ButtonComponent.Enable과 SelectDungeon의 일정 검사로 클릭·늦은 콜백 모두 차단한다. 개방일에는 기존 이름·요약·선택 기능을 복구한다. 순차 개방으로 잠긴 일반 던전은 비개방 문구 대신 회색 이름·자물쇠·`잠김`을 표시한다(§4.2).

### 진행률 UI 전체 검토 및 보정

UIBuilder로 UI 41개를 열어 채움·슬라이더·진행률 컴포넌트와 모든 mLua의 FillAmount, 폭, 앵커 및 스케일 갱신 경로를 대조했다. `ReferenceUI`의 예시 게이지와 명단 카드의 하단 절반 크롭은 게임 진행률과 구분한다.

| 화면·경로 | 현재 구현 |
|---|---|
| 임무·업적 목록 | 단색 PixelGUI 채움, 2px 내부 여백, 실제 바탕 폭 기반, 0% 숨김·100% 내부 끝 |
| 출정 분석 전투력·6개 능력치 | 기존 앵커 비율 갱신은 정상. 압축되던 장식 이미지를 단색 바탕·채움으로 교체 |
| 정비 충성도·6개 성장 확률 | 단색 채움, 0% 숨김, 바탕/행의 현재 폭 기반 및 비율 제한 |
| 스킬 숙련도 | 부모 게이지 폭 기반. 0 경험치의 1px 채움 제거. 최대 숙련도(required=0)는 완성 상태 유지 |
| 탐험 보급·대원 HP·보스 노드 HP | 비율 제한 및 0% 숨김. 보급·대원 HP의 내부 폭은 현재 바탕 크기에서 여백을 빼서 계산 |
| 미니게임 공통 진행도 | 실제 트랙 폭 기반, 0%의 강제 최소 폭 제거·채움 숨김 |
| 공용 UIProgressBar·UIFilledProgressBar | 퍼센트는 0~100으로 표시, MaxValue<=0은 빈 상태. 0→양수 재갱신·애니메이션에서 활성화 복원 |
| 일러스트 로딩 | 그림 크기·디자인 유지. 현재 bar RUID의 투명 좌우 여백을 제외한 본체 기준으로 채움과 퍼센트를 일치시킴 |
| 설정 음량 슬라이더 3개 | 네이티브 값·핸들 동작 유지, 장식 채움 압축을 단색 채움으로 교체 |
| 전투 리포트·배치 전투 HP/MP·피해 지연·보스 카드 | 기존 비율 제한·0% 숨김 및 구간/지연 갱신 확인. 진행률 결함 없음 |
| 본부 경험치 링·정비 능력치 레이더 | 원형/다각형 비율 표현으로 선형 바 이미지 압축에 해당하지 않음 |

`project_ui_builder.cjs`는 저장 시 `ui_progress_policy.cjs`를 적용하여 장식 이미지로 되돌아가지 않게 한다. 로컬 회귀와 Maker의 등록 UI 샘플 검증은 분리하며, 모든 UI·콘텐츠 조합을 실제 플레이한 것으로 해석하지 않는다.

검증: `ui_progress_regression.py` 7건, 임무·업적 회귀 3건, 출정 분석 회귀 1건, 보스 노드 회귀 4건, 로딩·레이아웃 회귀 25건 및 UIBuilder 정책 검사 통과. Maker에서 임무·업적 각각 표시 행 6개와 진행률 샘플 8개가 failures=0, 등록 UI를 복제한 출정·숙련도·공용 위젯 및 원본 정비·슬라이더 검사 31개가 failures=0이었다. 로딩 종료 상태는 progress=1, percent=100%, fill=0.953959465로 본체 기준 보정과 일치했다. 최종 빌드 오류 0. 전체 콘텐츠를 실제 조작한 검증과 구분한다.

임무·업적 게이지의 가장자리 보정: 원본 스프라이트의 얇고 흐릿한 끝을 제거하기 위해 바탕과 채움을 불투명 1×1 PixelGUIRendererComponent로 그린다. 회귀 3건 및 빌더 재적용 검사 통과. Maker에서 실제 업적 행 6개와 진행률 샘플 8개가 failures=0, opaque=true였으며 스프라이트 비활성·픽셀 알파 1·0%/100% 채움 경계를 확인했다. 빌드 오류 0.


### 일정한 두께의 막대·표시선

41개 UI를 UIBuilder로 조사해 16개 화면의 막대·탭 표시선·툴팁 구분선·레이더 격자선 116개(슬라이더 내부 Fill 리소스 3개 포함 총 119개 렌더 설정)에 불투명 사각형 리소스를 적용했다. 출정 분석, 충성도·성장 확률, 숙련도, 보급, 대원·보스 HP/MP, 전투 리포트, 미니게임 진행도와 본부·시설·정비·상점·운영·임무 화면의 얇은 표시선이 대상이다. 임무·업적 게이지는 기존 PixelGUI 방식을 유지한다.

공용 리소스는 D3vBO 그룹의 `DE_UI_SolidRectangle_64`(`de1380bc4dda462a81801d6c31f252ba`)다. 64×64 모든 픽셀 RGBA=255, Point 필터·Clamp·슬라이스 border=0으로 좌우 끝이 가늘어지거나 흐려지지 않는다. 기존 진행률 계산·FillAmount·폭·앵커·색상·입력 영역은 유지한다. 원본에 색이 들어 있던 단색화 대상 구분선·탭 표시는 원래 계열의 단색 틴트로 옮겼고, 수동 이벤트의 장식 구분선은 같은 배치 영역 안에서 두께 2px로 단순화했다. 일러스트 로딩바와 원형 게이지는 기존 그림을 유지한다.

양끝이 가늘어지는 파란 구분선 스프라이트 `de-blue-divider`(`6a379e281f664c8992b6cac142b2e798`)는 이름이 `Selected`·`Active`인 탭·선택 표시선에만 단색 리소스를 적용하고, 원본 평균색 RGB(151,184,225)을 틴트로 곱한다. 대상은 정비 탭 2개·대원/교관 필터 6개, 임무·업적 탭 2개, 출정 선택 슬롯 3개의 13개다(운영 화면 Tab1~6은 2026-10-10 구형 탭 제거와 함께 빠졌다). 툴팁·패널 구분선(`Divider`·`ThemeDivider`)과 크리스탈 툴팁 `Accent`는 원래 그림을 유지한다. 이 13개는 런타임에서 대부분 숨겨진 상태로 쓰이며(정비 필터·탭은 항상 숨김, 임무·업적 탭 진입 시 숨김 확인), 표시될 때 단색으로 나온다.

`project_ui_builder.cjs`가 저장 시 `ui_progress_policy.cjs` 다음에 `ui_solid_strip_policy.cjs`를 적용한다. `patch_ui_solid_strips.cjs`는 변경이 필요한 화면만 저장한다. `ui_solid_strip_policy.test.cjs`는 전체 UI의 기하·UUID·입력·채움 값을 보존하고 빈 Fill·네이티브 Filled 바·반복 적용을 검사한다. Maker 읽기 전용 확인 입력은 `tools/msw/fixtures/ui_solid_strips_client.lua`에 있다.


검증: 공용 PNG 4,096개 픽셀의 RGBA=255 확인. 전체 UI 공용 정책·기하 보존·반복 적용 검사, 기존 진행률 회귀 7건·임무/업적 회귀 3건 통과. Maker에서 `SOLID_RESOURCE_LOADED width=64 height=64 border=0`, `SOLID_STRIPS_ALL_DONE checks=113 failures=0`을 확인했고 빌드 오류는 0이었다. 변경 파일의 등록 UI 리소스를 읽은 확인이며 16개 화면의 모든 콘텐츠를 실제 조작한 검증과 구분한다. 대표 게이지 31개 동작 샘플의 재실행은 동시 Maker 작업에 따른 Play 종료·실행 교체로 완료 로그를 확보하지 못했다.

2026-10-03 추가 보정: 위 정책이 알려진 리소스만 대상으로 해 남아 있던 좌우가 가늘어지는 게이지를 `ui_progress_policy.cjs` 역할로 옮겼다. 스킬 숙련도 5행 `ExpBarBg`·`ExpBarFill`(늘어난 얇은 구분선 그림 → 밝은 바탕·민트 채움, 위의 남색 경험치 문구 가독성 유지), 업적 요약 `AchievementSummary/Bar`·`Fill`, 스카우트 확률 `Rates/Track`(둥근 막대 그림 → 공용 어두운 바탕·민트 채움)이다. 수동 탐험 식량 게이지는 던전 스킨의 `TRACK`·`BAR_FOOD` 런타임 교체를 없애 단색 사각형을 유지한다. 일러스트 로딩바와 원형 게이지는 이번에도 기존 그림을 유지한다.

### 공통 아이템 획득 연출 (2026-10-03)

아이템을 받는 모든 화면은 같은 반투명 획득 오버레이를 띄운다. `ui/RewardAcquireUI.ui`(GroupOrder 43, `tools/msw/builders/build_reward_acquire_ui.cjs`)는 `RewardAcquireOverlayLogic`(`Shared/UIShell/Motion`, `UISHELL`)이 큐·입력·수명을 소유하고, 카드 구성(같은 아이템 합치기·등급·`+N` 접기)과 매 프레임 연출은 `RewardAcquireCardPresenterLogic`(`Shared/Presentation`, `PRESENTATION`)이 그린다. 오버레이는 표시만 하고 지급하지 않는다. 호출부가 이미 지급이 확정된 항목만 넘긴다.

| 호출 위치 | 시점 | 항목 출처 |
|---|---|---|
| 우편함 받기·모두 받기 | 요청 성공 후 목록 갱신 직후 | 요청 전 미수령이었다가 수령/삭제된 우편의 첨부(`MailboxUILogic.CollectClaimedAttachments`) |
| 임무·업적 받기·모두 받기 | 요청 성공 시 | 요청 전 저장한 행 보상. 모두 받기는 서버와 같은 조건(현재 탭·완료·포인트 아님·선택 보상 아님)으로 고른다. 일부만 성공하면 다음 목록 조회에서 완료 상태를 벗어난 행만 표시한다 |
| 던전 최종 정산 확인 | 결산 화면 확인 뒤 다음 화면 전환이 끝난 뒤 | 정산 영수증(`cargo`)의 메소(`gold`)·마정석 외 지갑 자원·아이템. 탐험 도중 전리품 목록(즉시 보상) 확인에서는 띄우지 않는다 — 도중 전리품은 잃을 수 있어 아직 플레이어 소유가 아니다(2026-10-05) |
| 상점 구매·차원결정 구매·초심자 무기 | 요청 성공 시 | 상품의 `grantItemId`×`totalGrantQuantity`(없으면 `grantedQuantity`). 아이템이 아닌 상품은 상품 아이콘·이름 |
| 리그 보상 상자 | 좌측부터 모두 개봉 → 2초 유지 → 선택 카드 중앙 이동 완료 | 고른 상자의 보상 |

화면 구성(1920×1080 기준): 전체를 덮는 남색 반투명 막(`Dim`, 알파 0.76, 터치 영역) → 흰 섬광 → 회전 방사광(`Burst`)·가로 광채 띠(`Band`)·중앙 섬광(`Flash`) → 위쪽 리본 제목 `보상 획득`(y 300) → 아이템 카드 줄(y −24) → 아래 안내 `화면을 터치하면 닫힙니다`(y −440)다. 카드는 등급이 높은 순서로 놓는다(같은 등급은 호출부 순서). 스킬석 카드는 등급 스킬석 그림 안쪽에 그 스킬의 아이콘을 박아(`Template/Body/Icon/SkillStoneSkillIcon/Image`, `SkillStoneIconPresentationLogic.Apply`) 보여 주고, 이름 칸에는 "스킬석" 대신 스킬 이름(`PresentationAssetCatalogLogic.GetSkillDisplayName`)을 쓴다(2026-10-11). 7장까지는 원래 크기로 한 줄(간격 232)에 놓는다. 8장부터는 카드 전체를 0.75배로 줄여 한 줄 10장(간격 174)씩 놓고 11장째부터 아랫줄(줄 간격 약 197)로 내린다. 최대 3줄 30장이며 넘치면 마지막 카드를 `+N`으로 접어 가장 낮은 등급만 묶인다. 줄들은 화면 가운데에 맞추되 3줄이면 윗줄이 리본에 닿지 않도록 아래로 내린다(윗줄 중심 y≤114). 수치는 `RewardAcquireCardPresenterLogic` 속성(`FullSizeMaxCards`·`CompactPerRow`·`MaxRows`·`CompactScale`·`CompactTopY`)이다(2026-10-05). 같은 아이템(장비 제외)은 합친다. 카드는 등급색 후광(`Glow`), 176 둥근 카드, 118 아이콘, 오른쪽 아래 수량(`x1,200`), 반짝임, 광택 줄, 아래 이름으로 이루어진다. 아이콘은 `RewardIconStripPresenterLogic.IconRuid`, 이름은 넘긴 이름 → `localeKey` → 아이템 카탈로그, 등급은 `ItemGradePresentationLogic.ResolveGrade`를 쓴다. 메이플 아이템 그림은 원본 피벗이 중앙이 아니어서 `PreserveSprite=None`, `LocalPosition=(0,0)`으로 칸에 맞춘다(`AspectOnly`는 피벗 기준으로 카드 밖으로 밀린다).

시간축: 0~0.07초 섬광, 0.08~0.4초 광채 띠가 세로로 열림, 0.14초부터 리본이 1.6배에서 내려앉음, 0.42초에 모든 카드가 동시에 0.15배에서 `OUT_BACK`으로 커진다(0.42초 동안). 그 뒤 후광 맥동·광택 줄(2.8초 주기)·반짝임이 반복된다. 1.05초 전 터치는 정착 프레임으로 건너뛰고, 그 뒤 터치나 뒤로 가기(ESC, `back.overlay` 포트)는 0.2초 페이드로 닫는다. 감소 모션은 최종 배치로 바로 그리고 전체 알파만 올린다. 열릴 때 `REWARD_OVERLAY_OPEN`, 카드가 커질 때 `REWARD_ITEM_POP`, 가장 높은 등급이 EPIC 이상이면 `UI_REWARD_FANFARE`를 함께 재생한다.

여러 요청은 최대 8개까지 줄을 세우고 화면 전환(`UITransitionStatusLogic.IsIdle`)이 끝난 뒤에 띄운다. 열 때 `_UILogic` 형제 순서를 올린 뒤 `UIPresentationOverlayOrderLogic.EnsureGlobalOrder()`로 팝업·토스트를 다시 그 위에 둔다. 로그: `DE-REWARD-FX QUEUED/OPEN/REVEAL/SKIP/CLOSE/CLOSED`.

연출 오류 복구(2026-10-07): `ShowDelayed`의 카드 구성 실패는 `false`를 반환하고 큐에 넣지 않는다(`BUILD_FAILED`). `OnUpdate`의 초기 배치·프레임·닫기 및 `OnDimClicked`의 건너뛰기 오류는 `AbortPresentation`으로 현재 연출을 중단한다. 화면을 즉시 숨겨 입력을 돌려주고 생성한 카드를 정리하며, 다음 대기 연출은 유지한다(`PRESENTATION_ABORTED`, source·phase·errorType·cleaned). 원본 예외 문자열은 계정 데이터가 포함될 수 있어 기록하지 않는다. 리그 상자는 호출부도 표시 예외를 격리하여 지급 확정 뒤 자동 닫기 진행을 보장한다. 저장 실패로 지급이 확정되지 않은 경우에는 기존 서버 정책을 따른다.

그림 파츠 8종(`reward-glow-band`·`burst`·`flash`·`card`·`card-glow`·`ribbon`·`sparkle`·`shine`)은 `SourceAssets/redesign/ui-parts-v1` Blue Sky 팔레트로 Codex CLI 1회 호출해 생성했고 D3vBO 그룹에 등록했다(`Docs/Assets/HomeBlueSoftVolumeAssets.json`, 카드만 9분할 48).

아직 띄우지 않는 경로: 자동 탐험 수령, 창고 교환·분해(클라이언트가 결과를 읽지 않음), 에너지 구매(아이템 아님), 구매 복구 조회로 확정된 상점 구매. 리그 시즌 보상·최종 정산은 기존 결산 연출을 쓴다.

### 공유 보스 토벌 연출 (2026-10-05)

수동 탐험에서 공유 보스(일반·히든·차원)를 처치하면 전투 마감 뒤 탐험 화면 위에 토벌 연출을 띄운다. `ui/BossVictoryUI.ui`(GroupOrder 45, `tools/msw/builders/build_boss_victory_ui.cjs`)는 `BossVictoryOverlayLogic`(`Shared/UIShell/Motion`, `UISHELL`)이 대기·입력·수명을 소유하고, 기여도 줄·보상 칩 생성과 매 프레임 연출은 `BossVictoryPresenterLogic`(`Shared/Presentation`, `PRESENTATION`)이 그린다. 보상 행의 이름·아이콘·획득 항목 변환은 결산 화면과 같은 `RewardRowPresenterLogic`을 쓴다. 표시만 하고 지급하지 않는다.

데이터 경로: 서버 `SharedBossEncounterDomainLogic.FinalizeDefeat`가 처치 확정(커밋 성공) 뒤 소대별 화물 증가분을 `settlementReceipt.rewardRows[partyId]`에 남긴다. `TakeReplayChunk`의 마지막(terminal) 청크에 영수증이 있으면 `BuildVictoryPresentation`이 만든 `victory`(공개 소대명·`displayBp`·보상 대상 여부·피해/방어/치유 비율, 이 소대의 보상 행, 모든 소대 보상을 아이템별로 합친 `dropRows`)를 붙인다.

보스 전리품 드롭(2026-10-05): 보스 사망 연출의 마지막 대폭발 순간 `PlacementBossDeathPresenterLogic`이 보관된 `dropRows` 전체(다른 탐험대 몫까지 포함한 이번 처치의 전리품)를 일반 몬스터와 같은 드롭 연출(`UIFloatingIconFxLogic.PlayDrop`, 보드 `DropRoot`)로 쏟아낸다. 아이콘은 떨어진 개수만큼(종류마다 한 개씩 돌아가며 뽑아 큰 묶음이 희귀 아이템을 밀어내지 않음) 최대 `BOSS_DROP_MAX_ICONS`(24)개, 한 줄 12개(간격 34)로 줄을 내려 놓고 6개씩 연달아 발사한다. 아이콘은 결산 화면과 같은 `RewardRowPresenterLogic.ResolveIconRuid`를 쓴다. 보스 승리 마감은 `BOSS_VICTORY_OUTRO_SECONDS`(1.4초)로 늘려 떨어진 전리품을 본 뒤 탐험 화면으로 돌아간다. 다음 토벌 연출의 보상 칩은 그중 이 소대 몫만이며(혼자 토벌했으면 드롭 전체가 곧 내 몫), 보상 줄 제목은 `기여도에 따른 드롭템 정산`이다. 클라이언트는 `ExpeditionCombatSessionOrchestratorLogic`이 받아들인 `CHUNK`에서 `StageVictory`로 보관하고, `ClaimManualPostCombatTransition`의 화면 복귀 뒤 `PresentStaged`로 연다(전환이 끝난 뒤 표시, 180초 지난 보관분은 버림). 보관분이 있으면 전투 마감(`BeginOutro`)의 팡파레는 생략하고 이 연출이 재생한다.

화면 구성(1920×1080): 남색 막(`Dim`, 알파 0.8, 터치 영역) → 따뜻한 섬광 → 방사광·광채 띠·섬광 → 리본 제목(y 400, `보스 토벌!`/`히든 보스 토벌!`/`차원 보스 토벌!`)과 보스 이름(y 284) → 기여도 판(y 30, 최대 6줄, 기여도 높은 순, 내 소대 금색 강조, 막대 폭 460, 오른쪽에 `보상 대상`/`기여 부족`) → 내 기여 피해·방어·치유 비율(y −222) → `기여도에 따른 드롭템 정산` 제목과 내 몫 보상 칩 한 줄(y −340, 최대 10개, 넘치면 `+N`, 등급 높은 순) → 안내 문구(y −478). 보상이 없으면 기여 부족 여부에 따라 안내 문구를 바꾼다.

시간축: 0초 팡파레(`UI_REWARD_FANFARE`)·섬광·리본, 0.45초 보스 이름, 0.7초 기여도 판, 0.9초부터 줄마다 0.14초 간격으로 막대가 0.65초 동안 차오르며 퍼센트가 함께 오른다. 마지막 막대가 찬 0.1초 뒤 보상 칩이 동시에 튀어나온다(`REWARD_ITEM_POP`). 조작 가능 시점은 `UIPresentationRuleData.BOSS_VICTORY_INTERACTIVE_SECONDS`(2.6초)와 칩 등장 완료 중 늦은 쪽이다. 그 전 터치는 정착 프레임으로 건너뛰고, 그 뒤 터치나 ESC(`back.overlay` 포트)는 0.25초 페이드로 닫는다. 감소 모션은 정착 프레임으로 바로 그린다. 로그: `DE-BOSS-VICTORY STAGED/OPEN/SKIP/CLOSE/CLOSED`.

### 새 대원 계약 연출 (2026-10-03)

새 대원이 들어오면 화면과 무관하게 같은 계약 연출을 띄운다. `ui/RecruitRevealUI.ui`(GroupOrder 43, `tools/msw/builders/build_recruit_reveal_ui.cjs`)는 `RecruitRevealUILogic`(`Character/UI`, `UI`)이 소유한다. 서류봉투 도입부 프레임은 `RecruitRevealIntroPresenterLogic`, 계약서·정보 패널 채우기는 `RecruitRevealContentPresenterLogic`(둘 다 `Character/Presentation`, `PRESENTATION`)이 그린다. 연출은 표시만 한다. 영입·가져오기 저장은 서버 요청이 이미 끝낸 뒤다. 아바타는 `reveal.renderAppearance`(빈손 기본 외형 + 지급·장착된 기본 무기)를 우선 쓰고 없으면 기본 외형을 쓴다. 즉시 영입 응답은 `CharacterMetaApplicationLogic.BuildResponse`가, 완료 수령 조회는 `PlayerClientSnapshotProjectorLogic.ProjectScoutRevealAppearances`가 저장된 작업 결과의 사본에 붙인다(2026-10-10).

| 진입 경로 | 시점 | 넘기는 내용 |
|---|---|---|
| 스카우트 수령·즉시 완료 | 요청 성공 후(`FacilityManagementUILogic.ShowScoutReveal`) | 공개 대원, 시설 규칙의 잠재력 구간(`facilityRules.profile.bands`), 성격 정의. 닫히면 `CloseScoutReveal`이 슬롯을 다시 그리고 시설 상태를 재조회한다. 튜토리얼 `SCOUT_RECRUITED` 신호는 그대로다 |
| 이적시장 환불 우편 수령 | 우편함 이적시장 탭에서 메소 첨부의 [받기]·[모두 받기] 성공 후 | 수령 응답에서 사라진 메소 첨부만 공통 획득 오버레이로 보여 준다. 여러 묶음 중 일부만 확정된 경우에도 지급된 첨부만 제거하고 나머지는 수령 가능한 우편으로 유지한다. 알림 읽기 응답도 환불·낙찰 첨부를 포함한 전체 목록을 반환한다. 대원 카드는 제외하고 계약 연출을 그대로 사용한다. 조회만으로 메소를 지급하거나 연출하지 않는다(2026-10-13) |
| 이적시장 낙찰 대원 수령 | 우편함 이적시장 탭에서 낙찰 대원 우편의 [받기]·[모두 받기] 성공 후(`RequestClaimMarketAcquisition` → `TransferMarketApplicationLogic.ClaimMarketAcquisition` → `SyncEntitlementsClaiming`이 가져오기를 저장·ACK한 뒤) | `RecruitArrivalPresentationLogic.PushArrivals`가 이번에 새로 들어온 대원(중복 처리 제외)의 공개 정보와 잠재력 구간을 소유자 클라이언트로 보낸다(`DeliverArrivals` → `TakeArrivals`). 여러 명을 한 번에 받으면 차례로 띄운다(2026-10-10) |

도입부는 서류봉투 하나다(2026-10-04 확정). 비교용으로 함께 만들었던 문 도입부와 방식 전환 칩은 지웠다.

- 도입부를 시작할 때 `RECRUIT_WHOOSH`를 내고, 봉투가 착지하면 화면이 한 번 흔들리며 심장 박동(`RECRUIT_HEARTBEAT` 반복)이 시작된다.
- 서류봉투가 왼쪽에서 호를 그리며 날아와 0.55초에 착지하고 0.8초에 입력을 받는다. 봉인은 등급과 무관한 붉은 밀랍이다. 윗단 띠를 오른쪽으로 끌면 찢고 왼쪽으로 끌면 다시 닫힌다(760px = 100%, 8% 눈금을 넘을 때마다 양방향으로 종이 틱 A/B 교대). 틈새 빛(`Leak`)과 방사광(`Rays`)은 열린 정도만큼 밝고 크며 다 닫으면 꺼진다. 색은 좁게 열렸을 때 흰빛이고 15%~85% 구간에서 구간색 쪽으로 80%까지 섞인다(`RecruitRevealIntroPresenterLogic.LightColor`). 65% 이상에서 손을 떼면 끝까지 자동으로 찢고, 미만이면 찢긴 만큼(빛도 그만큼) 남아 이어서 찢거나 닫을 수 있다. 다 찢기면 `RECRUIT_TEAR_DONE`, 종이 조각 6개가 튀고 틈새로 구간색 빛이 샌다.
- 후반: 구간별 대기(기본 0.38초) 뒤 섬광·방사광·입자 폭발(박동·남은 영입 효과음 중지) → 왼쪽에 계약서가 펼쳐지고(카드 첫 표시 때 `RECRUIT_BURST` 오케스트라 팡파르 1회) 아바타·이름·`<원정대명> 원정대 입단`(원정대명은 `ExpeditionHeaderUILogic.ExpeditionName`. 이름이 이미 `ui.recruit.contract.noun`(원정대)으로 끝나면 `<원정대명> 입단`, 이름이 없으면 `원정대 입단`. 제목·조항은 이적이면 이적 문구)·등급 리본이 놓인다 → 서명이 써지고 도장이 찍힌다(소리 없음) → 오른쪽 정보 패널에 잠재력·현재 능력 별, 육각형 능력치 그래프, 성격, 고유 스킬(단계), 일반 스킬이 들어온다. 일반 스킬은 정비 화면 스킬 칸과 같은 88×88 정사각 슬롯 5개(`Info/General/Slot1..5`, 아이콘만, 칸 색은 `ExpeditionMaintenancePresenterLogic.ResolveSkillBoxBackground`, 빈 칸 회색)이고, 효과는 마우스를 올리거나 모바일에서 누르면 공용 스킬 카드(`Reveal/SkillTooltip`, `MonsterInfoTooltipPresenterLogic.ShowSkillEntry`)가 커서를 따라 보여 준다(2026-10-10). 모든 등급에서 같은 팡파르만 재생하며 별·반짝임·추가 보상 팡파르 소리는 없다. 계약 단계(폭발 0.12초 뒤 시작)의 2.05초에 확인 버튼이 나오고 2.25초에 정착한다.
- 구간색은 스카우트 잠재력 구간 순서(1~4: 60~69·70~79·80~84·85~90)를 공용 아이템 등급색(COMMON 회색·RARE 초록·EPIC 파랑·LEGENDARY 보라)에 대응시킨다. 잠재력 90은 보라다. 주황(ULTIMATE)은 향후 영웅 대원 전용으로, 공개 정보에 `heroId`가 있으면 5번째(영웅) 구간이 되고 리본은 `ui.recruit.tier.hero`(영웅 대원)다. 영웅 생성 기능이 아직 없어 현재 최고 연출은 보라다. 서버가 4보다 큰 구간 번호를 보내도 영웅이 아니면 보라로 맞춘다. 그래프 최대 눈금은 6개 능력치 최댓값을 `RECRUIT_RADAR_SCALE_STEP` 단위로 올린 값이며 `RECRUIT_RADAR_SCALE_MIN`보다 작지 않다. 오목한 육각형도 행마다 두 구간으로 채운다.
- 입력: 도입부의 건너뛰기·뒤로 가기(`back.overlay` 포트, 아이템 획득 오버레이보다 먼저)는 폭발을 한 번 보여 준 뒤 정착 화면으로 건너뛴다(카드 표시 때 팡파르 1회, 진행 중 건너뛰기는 중단·재재생 없음). 폭발·계약 진행 중의 막 터치·확인·뒤로 가기는 정착 화면으로, 정착 뒤에는 0.22초 페이드로 닫는다. 도입부의 막 터치는 무시한다. 감소 모션은 정착 화면부터 보여 준다.
- 대기: 화면이 정해지기 전, 수동 던전·자동 재생·노드·전투·결과 화면, 화면 전환 중, 튜토리얼 가림 중, 그 화면의 첫 진입 안내 카드가 남아 있거나 도움말 오버레이가 열려 있는 동안(튜토리얼 안내와 같은 `OnboardingPresentationGateLogic` 기준), 아이템 획득 오버레이가 열려 있는 동안에는 줄에서 기다린다. 여러 명은 차례로 띄운다. 아바타 미리 불러오기가 늦게 끝나면 해당 연출 번호가 아닐 때 버리고, 실패해도 정착은 진행한다. 닫힘 콜백 오류는 `log_error`로 남기고 다음 연출을 막지 않는다.
- 로그(게시 플레이 제외): `DE-RECRUIT-FX READY/QUEUED/DEFERRED/OPEN/PHASE/RELEASE/GESTURE_DONE/BURST/FANFARE/AVATAR/SETTLED/SETTLE_SKIP/SKIP/CLOSE/CLOSED`(`GESTURE_DONE`에 구간·흔들림 키), 흔들림 `DE-SHAKE LOCAL_PLAYED key=RECRUIT_OPEN_* target=ScreenRoot`, 서버 `DE-RECRUIT ARRIVAL_PUSHED`, 클라이언트 `ARRIVAL_RECEIVED`.

구간별 시각 연출(사운드 2026-10-06 확정, `RecruitRevealIntroPresenterLogic.BandStyle`). 보라 이상의 흔들림은 `ScreenShakeData`의 `RECRUIT_OPEN_RARE`(강도 1.0·240ms)·`RECRUIT_OPEN_HERO`(2.0·520ms)를 `ScreenShakePresenterLogic.PlayLocalGated`로 연출 루트(`ScreenRoot`)에 적용하며, 감소 모션이면 흔들지 않는다.

| 구간 | 찢는 동안 빛 | 대기 중 봉투 | 다 찢었을 때 | 폭발·정착 |
|---|---|---|---|---|
| 60~69 회색 | 흰빛 → 회색, 방사광 최대 0.4 | 고요함 | 기본(0.38초 뒤 폭발) | 입자 ×1, 오케스트라 팡파르 |
| 70~79 초록 | 흰빛 → 초록, 0.55 | 고요함 | 기본 | 입자 ×1.2, 오케스트라 팡파르 |
| 80~84 파랑 | 흰빛 → 파랑, 0.7 | 고요함 | 기본 | 입자 ×1.4, 오케스트라 팡파르 |
| 85~90 보라 | 흰빛 → 보라, 0.85, 빛이 숨 쉬듯 일렁이고 살짝 흔들림 | 주기적으로 덜컹 | `RECRUIT_OPEN_RARE` 흔들림 + 보라 섬광 0.45, 0.42초 뒤 폭발 | 폭발 섬광도 연보라, 입자 ×2, 오케스트라 팡파르 |
| 영웅(향후) 주황 | 흰빛 → 주황, 1.0, 더 크게 일렁임 | 더 크게 덜컹 | `RECRUIT_OPEN_HERO` 흔들림 + 주황 섬광 0.8, 0.62초 뒤 폭발 | 폭발 때 한 번 더 흔들림, 폭발 섬광도 연주황, 입자 ×3, 오케스트라 팡파르 |

그림 17종(`recruit-*`: 봉투 몸통·찢김 띠·찢긴 단면·말린 조각·밀랍 봉인과 광택, 계약서·초상 틀·초상 배경·등급 리본·도장·서명, 손 안내·종이 조각·방사광·새는 빛·속도선)은 `SourceAssets/redesign/ui-parts-v1/assets/recruit/src/render_recruit.py`로 Codex CLI 1회 호출해 Blue Sky 팔레트로 만들고 D3vBO 그룹에 등록했다(`Docs/Assets/HomeBlueSoftVolumeAssets.json`). 시설 화면의 기존 `ScoutRevealOverlay`는 더 이상 열리지 않는다. 엔터티는 `FacilityManagementUI.ui`에 남아 있어 그 화면을 정리할 때 지운다. 회귀: `tools/msw/tests/ui/recruit_reveal_regression.py`.


에너지 충전 버튼의 전용 PNG는 D3vBO 그룹 RUID `1195d81029a34acda40032da9f4feab1`이다. 원은 흰색이고 중앙 + 및 원 바깥은 알파 0으로 배경이 비친다. 별도 + 텍스트는 비활성화한다. Simple·비율 유지·흰색 틴트로 표시하며 기존 UUID·40×40 배치·TouchArea·충전창 콜백은 유지한다. `project_ui_builder.cjs`의 `home_energy_button.cjs`가 재생성 시에도 같은 스킨을 적용한다.

검증: PNG 전체 픽셀에서 흰 원 RGBA=255·+와 외부 알파 0 확인. UIBuilder 저장 전후 UUID·기하·ButtonComponent·TouchArea 동일 및 반복 적용 확인. Maker에서 OPEN_PRODUCT_HOME 전환 완료 후 `ENERGY_CUTOUT_READY ok=true`, 흰색 RGBA(1,1,1,1), 텍스트 비활성, 버튼 40×40·터치 영역 88px·버튼 활성 및 64×64 리소스 로드를 확인했다. 빌드 오류 0.

메인 상단의 에너지 아이콘·수치·충전 + 버튼은 기존 위치에서 함께 왼쪽으로 20 UI 단위 이동한다. 상호 간격과 세로 위치·크기·클릭 영역은 유지한다. `UILargeScreenLayoutLogic.PrepareHomeChrome`의 재화 묶음 기준 x는 각각 -16·84·176이며 화면 배율을 함께 적용한다. 메소·차원결정·자원 캡슐은 기존 위치를 유지한다.

로컬 UIBuilder 확인에서 세 요소의 x만 -20, UUID·크기·pivot·세로 위치는 동일했다. Maker Refresh 후 연합 화면의 `HeadquartersAlliancePresenterLogic.ResolveTarget` 및 `GameRequestBridgeAllianceLogic` 빌드 오류 6건이 남아 실행 좌표 확인은 완료하지 못했다. 해당 연합 스크립트는 이번 위치 변경에서 수정하지 않았다.

스킬 관리에서 최신 조회에 대원이 없으면 이전 스킬과 교체 확인을 지우고 적용 버튼을 비활성화한다. 잘못된 snapshot도 이전 편집 상태를 남기지 않는다. 저장 완료/환급 안내는 해당 snapshot을 정상 수용했을 때만 표시한다. 버전 충돌의 재조회는 시작 시 버튼 잠금을 다시 그린다.

리그 진행하기 오른쪽 `LeagueRechargeButton`도 에너지 충전과 동일한 D3vBO RUID `1195d81029a34acda40032da9f4feab1`(흰 원·투명 +)을 사용한다. 에너지 버튼과 동일한 40×40 기준 크기를 사용하고 x 위치·UUID·충전 콜백은 유지하며, y 중심을 `LeagueStartButton`의 가운데 정렬 글자 중심에 맞춘다. 별도 + 텍스트를 끄고 `HeadquartersLeaguePresenterLogic.RenderButtons`가 갱신 시에도 정렬을 유지한다. `home_energy_button.cjs`가 UIBuilder 저장 시 두 충전 아이콘과 리그 버튼 정렬을 함께 적용한다.

검증: UIBuilder에서 동일 아이콘·중심 y 일치·UUID/x/크기/ButtonComponent 보존 확인. Maker의 OPEN_PRODUCT_HOME 완료 후 `LEAGUE_PLUS_ALIGNED stage=LOAD ok=true deltaY=0.0`, `stage=REFRESH ok=true deltaY=0.0`을 확인해 리그 재렌더 이후에도 정렬·아이콘·텍스트 비활성이 유지됐다. 빌드 오류 0. 홈 리그 행/열 재사용 회귀 1건 통과. 별도 동적 임무 번역 회귀는 `ui.p2.objectives.points` 영문 CSV 값의 따옴표 때문에 실패했으며 이번 버튼 수정 범위와 구분한다.

리그 충전 아이콘 표시 보정: 기존 `ButtonComponent.Colors.ColorMultiplier=0` 및 투명 `SelectedColor`를 수정한다. 공용 `home_energy_button.cjs`는 색상 배율 1과 불투명 선택색·0.1초 전환을 보장하고 비활성 색상도 흰색으로 통일하고 기존 충전 제한은 유지한다. `patch_headquarters_layout_v2.cjs`도 전체 상태 색상 필드를 지정한다. 기존 + 텍스트를 제거하면서 드러난 색상 설정 결함이며, 충전 버튼은 리그 진행 버튼보다 앞에 배치되어 있었다(Maker sibling index 14 > 10). 이전 좌표/RUID 검증만으로 가시성까지 확인한 것으로 해석하지 않는다.

표시 보정 검증: `home_recharge_button.test.cjs`에서 배율 0·투명 선택색 재발 입력을 교정하고 모든 상태의 색상 알파·기하 보존·반복 적용을 확인했다. Maker의 OPEN_PRODUCT_HOME 완료 후 `LEAGUE_PLUS_TINT_READY ok=true multiplier=1.0 selectedAlpha=1.0 disabledAlpha=0.89999997615814 statesVisible=true plusIndex=14 startIndex=10 deltaY=0.0 buttonEnabled=false`를 확인했다. `statesVisible`은 모든 상태 색상 알파×배율이 양수라는 검사이며 화면 픽셀 판정과 구분한다. 진행권이 가득 찬 실제 비활성 상태에서도 렌더러·엔티티가 켜지고 비활성 색상 알파가 유지됐다. 빌드 오류 0.

에너지·리그 충전 + 버튼의 색상과 크기는 공용 규칙으로 통일한다. 평상시·호버·선택·충전 불가 상태 모두 흰색 RGBA(1,1,1,1), 누를 때만 두 버튼에 동일한 회색 피드백을 적용한다. 충전 불가 여부는 기존 ButtonComponent.Enable/서버 규칙이 처리한다. 기준 RectSize는 둘 다 40×40이다. `UISafeContentLayoutLogic.ResizeTree`는 리그 충전 버튼을 고정 비율 아이콘으로 취급해 x 위치만 화면 폭에 맞추고 40×40 사각형은 늘리지 않는다. 원형 이미지의 배율은 가로·세로 1로 유지한다. 이전 `MatchHomeRechargeButtons`의 영역 크기 기반 배율 보정은 제거했다. 이미지 비율 유지 렌더링에서 버튼 영역과 실제 원형 그림의 폭은 다를 수 있으므로 영역만 같게 맞추는 보정을 사용하지 않는다. 중심 높이·x 위치는 기존 정렬을 유지한다.

검증: 공용 충전 버튼 회귀에서 두 버튼의 40×40 크기·동일한 상태 색상·기존 위치 보존을 확인했다. Maker에서 OPEN_PRODUCT_HOME 완료 후 `RECHARGE_MATCH ok=true energy=(24.501, 24.501) league=(24.501, 24.501) whiteAll=true disabled=true`를 확인했다. 수치는 GetWorldCorners로 읽은 같은 좌표계의 표시 영역이며 물리 픽셀 수로 해석하지 않는다. 실제 리그 충전 불가 상태에서도 두 버튼의 기본·호버·선택·비활성 색상은 모두 흰색으로 일치했다. 빌드 오류 0. 재사용 확인 입력은 `tools/msw/fixtures/home_recharge_match_client.lua`에 있다.

리그 + 원형 보정: 가로 확장 배치 대상에서 원형 충전 버튼을 제외했다. 폭만 늘어난 사각형에 비율 유지 이미지를 넣고 x 배율을 압축하면 버튼 영역은 정사각형이어도 실제 원은 찌그러질 수 있었으므로 이전 영역 보정은 제거했다. `home_energy_button.cjs`가 UIScale·직렬화 Scale을 모두 (1,1,1)로 복원한다. 회귀는 실제 ResizeTree의 화면 폭 계수 0.65·1·1.25·1.5·2 왕복에서 40×40 및 균등 배율 유지, 일반 리그 진행 버튼의 기존 폭 확장을 확인한다.

원형 검증: 실제 ResizeTree 회귀 2건과 공용 버튼 회귀 통과. Maker에서 `RECHARGE_ROUND stage=LOAD ok=true energyAspect=1.0 leagueAspect=1.0 rect=(40.000, 40.000) scale=(1.000, 1.000, 1.000)` 및 `stage=LAYOUT_REFRESH`의 같은 결과를 확인했다. 이 검사는 원본 정사각형 이미지·로컬 40×40·부모를 포함한 가로/세로 배율과 이미지 배율을 함께 확인한다. 단순 버튼 영역 크기 비교와 구분한다. 입력은 `tools/msw/fixtures/home_recharge_round_client.lua`, 빌드 오류 0.

역할 경계 정리(2026-10-01): 스킬 UI의 호환 ID·전수 차수 비교·환급 예상 문구는 `SkillRulePresentationLogic`을 사용하고 저장 이관을 실행하지 않는다. Expedition 정산 복구는 소유 UI가 context로 설치한 capability로 요청한다. 저장 확정 후 우편·게시판 알림은 `NotificationBadgeProjectionLogic`이 기존 수신자와 payload 형식으로 전달하며 Bridge의 요청 인증·tracked 응답은 유지한다. UI·게임 데이터 스키마와 보상 수치는 변경하지 않는다.

### 기타 UI 감사 보완 (2026-10-01)

모바일 버튼의 유효 터치 영역은 조상 UI 스케일까지 반영해 최소 88×88이다. 작은 아이콘은 원래 크기로 유지하고 투명·RaycastTarget=true인 `TouchArea` 자식으로 입력 범위만 확장한다. 기능 없는 장식 및 미사용 수동 가방 DismissOutside에는 ButtonComponent를 두지 않는다.

정비 성장 선택은 두 열·104 간격으로 배치하고, 교관의 여섯 대원 선택은 세 열·두 행으로 배치한다. 교관 페이지 화살표는 대원 행의 좌우에 놓고 배정/해제 터치 영역을 하단 내비게이션과 분리한다. 운영자 표는 헤더와 검색 행을 분리하고 88 높이의 다섯 행을 104 간격으로 표시한다. 런타임 표 배치와 저작 배치를 동일하게 유지한다. 운영 확인 팝업은 저작·런타임 모두 작업 화면 위에 놓는다.

운영자 계정 표와 계정 개요의 상태 셀은 MSW 현재 유저 관측에 따라 `접속 중`·`미접속`·`접속 미확인`을 표시한다. 현재 표시된 다섯 행은 처음 표시하거나 표시 구간을 바꿀 때 조회하며, 응답 후 약 30초마다 다시 조회한다. 대기 상한 8초와 클라이언트 전송 여유 2초가 지나면 기존 접속 표시를 미확인으로 바꾼다. 조회 실패·서버 응답 누락을 미접속으로 단정하지 않는다. 접속 갱신은 DB 재검색·필터·정렬·페이지 위치·검토 승인에 영향을 주지 않고 화면 이탈이나 조회 권한 상실 시 중단한다. 상태 문구는 `LocaleOperationsData`의 `ui.p2.admin2.account_presenter.presence_online/presence_offline/presence_unconfirmed`를 사용한다.

계정 초기화(`OperatorAccountResetUILogic`, `OperationsAdminUI/PageHost/ResetPage`)는 상단 분류 메뉴와 겹치지 않는 본문 영역에 대상 프로필 코드·사유·영역 선택을 배치하고, 코드 재입력과 네 작업 버튼을 하단에 고정한다. 백업 후 초기화·진행 상태 확인·실행 전 취소는 숨기지 않고 선행 조건이 없으면 회색 비활성으로 표시한다. 서버 검토 전에는 위험 없음으로 단정하지 않고 먼저 영향을 확인하라는 안내를 표시한다. 영역 선택은 전용 버튼 스킨을 유지해 9분할 테두리가 깨지지 않게 한다.

초기화 검토 입력·대기(2026-10-07): 요청/버튼 잠금 전에 대상 코드 누락·형식(영문/숫자/밑줄/하이픈, 64자 이내), 영역 미선택, 사유 누락·길이 부족을 구분해 안내한다. 사유는 기존 서버의 제어문자·꺾쇠 제거 후 `OPS_REASON_MIN/MAX` 바이트 길이 규칙을 그대로 적용하며, 길이 부족 안내는 최소값에서 한글만 입력할 때의 글자 수(현재2자)와 영문·숫자만 입력할 때의 글자 수(현재4자)를 계산해 표시한다. 서버도 `RESET_REASON_TOO_SHORT`로 구분한다. 구버전 서버의 `ARGUMENT_INVALID`는 현재 입력에서 원인을 찾으면 해당 항목을 안내하고, 입력이 유효하면 서버 요청 검증 실패를 안내한다. 영향 확인 중 본문과 비활성 확인 버튼은 `OPS_UI_RESET_TIMEOUT_SECONDS`(현재60초)에서 남은 응답 대기 시간을 60→59→58초로 표시하며, 초가 바뀔 때만 갱신한다. 응답을 받으면 카운트다운을 종료하고 결과를 표시한다. 검토 응답 누락 시 본문을 `preview_timeout`으로 교체하고 입력/버튼을 다시 열며 승인은 만들지 않는다. 타임아웃된 응답은 새 요청에 적용하지 않는다. 클라이언트 전송 예외와 서버의 읽기 전용 검토 예외는 `preview_failed`/`RESET_PREVIEW_FAILED`로 처리한다. 검토 재시도는 새 요청 ID이며 확정 재시도는 기존 작업 ID를 유지한다.

보스·던전 드롭 스킬의 작은 아이콘에도 독립 터치 영역을 두고, 도움말 바깥 닫기 영역은 부모 전체를 덮는다. 전체 화면 닫기 배경과 등록된 네 방향 바깥 닫기 영역은 작은 일반 버튼과 구분한다. 터치 겹침 검사에서 탭의 실제 Enable 조건과 등록된 모달 배경의 기존 입력 차단을 확인하며, 이름만으로 예외 처리하지 않는다.

`UITourCatalogLogic`의 제목·샘플 표시 문구는 `locale:<key>`로 저장하고, 실제 미리보기 생성 시 클라이언트의 로케일로 재귀 해석한다. 언어 변경 시 현재 미리보기만 다시 만든다. UIBuilder로 생성하고 목록만 갱신하는 `catalogOnly` 경로는 UI 원본을 다시 저작하지 않는다. 허브 원본/홈 스냅샷의 리소스도 `asset:<key>`로 저장하고 미리보기와 테마 적용 전에 중앙 카탈로그에서 해석한다.

2026-10-01 스킬 툴팁 대비: 정비 캐릭터·던전 미리보기 몬스터·보스 HUD·전투 상세의 공용 정보 카드는 어두운 제목(#20334F), 등급/레벨(#38475D), 본문(#202B3B)을 사용한다. `MonsterInfoTooltipPresenterLogic.Layout`에서 제목·등급·레벨 행의 color 태그만 제거하며, 본문의 의도된 등급색과 줄바꿈·굵기 등 다른 서식은 보존한다. 공통 작성 원본은 `monster_info_tooltip_layout.cjs`다.

배치 입력(2026-10-03 갱신): 대원을 눌러 끌어서만 이동한다. 빈 왼쪽 칸에 놓으면 이동, 다른 대원 위나 그 칸에 놓으면 자리 교환. 칸 클릭 이동과 선택 유지 상태는 없다. 끌지 않고 누른 뒤 떼면 그 대원의 스킬 창을 연다.

### 2026-10-02 UI ??

???????? ?? ??? develop? ??? ??? ??? ????? ????? ????. ?? ?? ??? ??? ?? ???? ????. ?? ????? ? ?? ???? ?? ?? UI? ??? UI ???????? ?? ?? ??? ?? ????. ?? ?? ??? D3vBO ????? ??? ??/??? ?? ??? ?? ??? ????.


감사 수정: 치료 슬롯의 실행/취소는 같은 카드 하단에 가로로 배치해 각각 88px 클릭 높이를 확보한다. 운영 초기화의 두 줄 영역 선택과 동의/확인 버튼도 88px 높이와 겹치지 않는 간격을 갖는다. 작은 시각 버튼은 직접 자식 `TouchArea`의 투명 raycast로 입력을 부모에게 전달하며, 닫기 버튼은 조상 UIScale를 보정한다. 공통 PopupGroup·ToastGroup은 다른 비편집 UIGroup보다 위에 둔다. 본부의 출전 명단·전략·움직임 줄이기 제목은 기존 로케일 키를 사용한다. 제거된 전투 PartySkills 제목의 로케일 바인딩은 제거한다.

운영 설정의 서버 연결 페이지(OPS_CONNECTION)는 현재 환경·기존 Oracle 주소·마스킹된 수집용 토큰 입력과 연결 확인 후 저장/저장된 연결 검사/상태 새로고침을 제공한다. SECURITY_ADMIN 서버 확인 전에는 입력·검사·저장 버튼을 사용할 수 없다. 입력란의 테두리는 권한 대기·거절 상태에도 유지하고 입력 컴포넌트만 비활성화한다. 운영 기능 비활성/미확인과 계정 권한 확인 실패를 구별해 표시하며 거절 응답에도 공개 환경·서버 주소를 표시한다. 환경 선택은 제공하지 않으며 서버가 MAKER/PUBLISHED를 판별한다. 페이지 이탈·전송 즉시 토큰 입력을 비우고 내비게이션 이력에 보관하지 않는다.

확률 소모품 지역 정책 표시: 스카우트 상단 권 칩은 총 보유량을 표시한다. API true가 확인된 유저(READY+paidAllowed=false)만 스카우트권·즉시완료권 칩에 마우스를 올리거나 터치하여 무료/유료 툴팁을 볼 수 있다. false 및 조회 미확인 상태에서는 이 툴팁을 표시하지 않는다. 차원결정 툴팁은 정책과 무관하게 모든 유저가 사용할 수 있다. 하단에 상시 지역 정책·분리 수량 안내를 표시하지 않는다. true 유저에게 유료 스카우트권만 있으면 시작 버튼은 안내를 위해 누를 수 있지만, 클릭 시 정책 알림만 표시하고 시작 요청을 보내지 않는다. true 유저의 유료 슬롯(출처 미확인 기존 작업 포함)은 기존 동작 버튼을 취소하고 권 환불로 표시한다. 무료 작업은 유·무료 즉시완료권 모두로 가속할 수 있다. false·조회 중·nil·오류에는 지역 제한을 적용하지 않는다. 창고는 무료/유료를 합친 품목 카드와 보유 수량을 표시한다. 주문서·정제석 사용 패널은 중앙의 재료 아이콘과 ×1 소모 표시, 각 재료 아이콘 바로 아래에 아이콘 중심축에 맞춘 작은 보유 수량을 표시한다(16pt, 아이콘과 간격 7px). true 확인 유저에게만 무료/유료를 분리 표시하고 나머지 유저에게는 합계를 표시하며 보유 재료 자체가 없으면 실행을 비활성화한다. 유료분만 남아 정책으로 제한된 경우에는 클릭 시 정책 알림을 표시하고 요청을 보내지 않는다. 상점은 해당 유료 확률 소모품의 지역 제한 안내를 표시한다.

설정·도구의 상단 버튼 아래에는 서버가 확인한 본인 역할을 `현재 역할: 보안 관리자 / 운영 관리`처럼 표시한다. 여러 역할은 함께 표시하고 읽기 대기는 확인 중, 실패는 확인 불가로 표시한다. 상단 버튼은 기존 authored 232×64 배치를 유지한다. ApplyCategories에서 버튼 위치·RectSize를 다시 쓰지 않는다. 설정 홈(TOOLS)은 본문 버튼과 중복되는 상단 버튼 다섯 개를 숨기고 해당 줄에 현재 역할을 표시하며 하위 화면에서는 상단 탐색을 유지하고 역할을 아래 줄에 표시한다. 표 머리글은 비어 있는 열의 배경까지 숨기고 화면 전환 때 다시 계산한다. 제목은 16~20, 표 값은 16~22 크기 범위에서 칸에 맞춘다. 운영 이력의 작업 ID는 목록에서 앞 10자만 표시하며 상세 조회 식별자는 원본을 유지한다. RESET_ACCOUNT는 계정 초기화, COMMITTED는 적용됨으로 표시한다. 역할 변경 성공 후 본인 표시를 다시 읽으며 변경 양식의 READ 기본값을 현재 역할로 사용하지 않는다.

확률 소모품 제한 알림은 기존 NoticePopupLogic을 사용한다. 스카우트 시작, 전승 보조제 켜기, 혼돈 각인·정제 시 무료분 없이 유료분만 남은 API true 유저에게 안내하며 소비 요청은 보내지 않는다. 상점의 해당 제한 상품 카드를 눌러도 같은 알림을 표시한다. READY+paidAllowed=false에는 “지역 정책에 따라 유료 확률형 콘텐츠를 이용할 수 없습니다. 무료로 획득한 소모품은 사용할 수 있습니다.”를 표시한다. false·조회 중·nil·실패에는 제한 팝업을 띄우지 않고 정상 경로를 유지한다. 스카우트/승급 가속권 자체는 제한하지 않는다. true 유저가 기존 유료 스카우트 작업을 수령·가속하려는 경우에는 원래 뽑기의 출처로 거절한다. 정책이 늦게 도착하면 화면 캐시를 무효화하고 열려 있는 스카우트·각인·정비 화면이 각자의 요청 ID로 재조회한다. 정비 화면은 진행 중 편집·변경 요청을 마친 뒤 갱신한다.

이 표시 변경의 재현 빌더는 `patch_scout_ticket_tooltips.cjs`, `patch_engraving_consumable_counts.cjs`다. 기존 차원결정 툴팁 피부·hover/tap 방식과 정제석·주문서 아이콘을 재사용한다. 보유량 갱신 시 열린 툴팁도 갱신하고 화면 종료 시 숨긴다. 요청에 따라 호스트 코드 회귀 및 UIBuilder 구조 검증까지만 수행했으며 이번 툴팁/아이콘 배치의 Maker 실행·실제 화면 가시성은 미검증이다.

계정 초기화 진행 안내: 서버 진행 단계는 OperatorOperationPresenterLogic:PublishResetProgress가 해당 클라이언트의 프레젠테이션 버스 토픽 OPERATOR_RESET_PROGRESS로 보내고, 초기화 화면이 이를 받아 ReceiveProgress로 넘긴다. ReceiveProgress는 대상 본인에게 AccountResetOverlayUI/Blocker를 표시한다. 백업 중에는 배경 클릭과 화면 이동·키보드/뒤로가기를 막고 서버 ValidateCaller도 ACCOUNT_RESET_IN_PROGRESS로 요청을 거절한다. 정상 백업 ACK 뒤 초기화를 진행하고 계정 데이터 저장 확인 뒤 접속을 종료한다. 실패 확정은 차단을 해제하고 미확인은 차단을 유지한다. Maker는 초기화 저장 후 플레이 재시작 안내를 표시한다. 다른 작업 ID의 늦은 실패는 현재 오버레이를 해제하지 않는다. 오버레이는 공용 팝업·토스트보다 앞에 정렬한다. 대상/사유/사건/확인 입력의 자동 번역을 비활성화하며 프로필 코드와 사용자 입력을 그대로 유지한다.

초기화 요청 UI 리뷰 보완: HasPendingRequest가 참이면 영역·위험 확인·대상/사유/확인 입력과 검토/실행/재시도/취소 버튼을 비활성화한다. 일치하는 응답을 소비하면 실패·검토 서명 불일치로 조기 반환하더라도 Render로 입력 상태를 복원한다. 이미 받은 최종 준비 안내는 지연된 BACKUP_PENDING 접수 응답으로 되돌리지 않는다.

던전 표시 보정: 보스 아이콘은 현재 노드 또는 바로 연결된 노드에서만 표시하며, 과거에 공개된 노드라도 멀어지면 숨긴다. 이동 중에는 위의 이동 전 관측 보존 규칙을 따른다. 노드 위치·보스 표시를 갱신한 뒤 노드를 활성화하고 원본 노드의 보스 초상은 빈 이미지·숨김으로 시작한다. 배치 및 전투의 보스 액터는 176×148 영역에 종횡비를 유지해 표시하고 일반 몬스터는 88×74로 복구한다. 로딩 진행률은 동일 로딩 중 감소하지 않으며 최초 로딩의 최종 레이아웃 확정 전에는 99%까지만 공개한다.

몬스터 이미지 하단 정렬(2026-10-07): `Spawn`은 일반 88×74·보스 176×148 표시 영역과 하단 중앙 피벗을 사용한다. `PlacementCombatEffectsPresenterLogic.PrepareMonsterImage`는 클립 프레임 크기를 비동기로 로드·캐시하며, `FitMonsterImageFrame`은 클립 전체에 같은 픽셀 배율을 사용해 프레임별 비율을 보존한다. `PreserveSprite=None`·`LocalPosition=(0,0)`과 프레임별 `LocalScale`로 원본 월드 피벗·오프셋 때문에 이미지가 체력바 위로 밀리는 것을 막는다. 기존 HP 기준점(배우 위치 y−28), 이동·공격 자세·넉백 연동은 유지한다. 전투 종료·상태 변경 후 늦은 로드는 토큰으로 무효화하고 `ReleaseMotion`은 프레임 구독을 해제한다. 실제 렌더러 출력은 Maker 미검증이며 호스트 회귀는 크기·비율·간격·구독 및 지연 로딩 계약을 검사한다.


창 배경 입력: `QuestAchievementUI`, `ExpeditionProfileUI`, `MailboxUI`, `LiveOpsEventBoardUI`의 Window는 ButtonComponent를 제거해 제목바·배경을 누르거나 마우스를 올려도 버튼 색상 전환이 없다. 배경 SpriteGUIRenderer.RaycastTarget은 true로 유지해 내부 빈 공간 입력이 바깥 Dim으로 통과하지 않는다. 마크 선택·탭·확정·닫기·수령 등 실제 버튼의 입력은 유지하며 `window_background_input.cjs`가 프로젝트 UIBuilder 저장과 파란 테마 적용 전에 재적용한다. 최초 원정대 이름·마크 설정과 이후 프로필 변경에 같은 규칙을 적용한다.

대원 상세 상단 이름·레벨은 MemberChrome/Header의 Previous·Next 화살표 중심 사이에 가운데 정렬한다. 기준 제목 중심 x=-402·폭676으로 좌우 화살표의 안쪽 경계에 각각16px 여백을 둔다. 개요·성장방침·기록 탭이 같은 제목 배치를 공유한다. `MaintenanceDetailLayoutLogic.SetDetailButton`은 기존 9분할 보정을 복원한 뒤 Sliced 표면에서 `SkinRuid`로 선택/일반 안전 축소본을 적용한다. 상단 탭은 180×88·글꼴 28·배율 1을 유지하며, 스킬 관리 진입의 공용 테마 복원 이후에도 큰 버튼 원본의 테두리가 겹치거나 글꼴·사각형 보정이 바뀌지 않는다. 2026-10-07 Maker의 실제 탭·스킬 관리·닫기 버튼 이벤트를 9회 반복해 `TAB_FIX_NATIVE_PASS tabChecks=81`을 확인했다(이미지 키·크기·배율·글꼴 검사, 픽셀 영상 판정은 아님). 관련 호스트 회귀 10건과 Maker build Error 0·검사 구간 normal Error 0을 확인했다.

스카우트 확인창 비용 아이콘은 흰색·불투명 Simple 이미지로 표시하고 예/아니요는 primary-safe·secondary-safe 스킨을 사용한다. 던전 선택 안내는 콘텐츠 상단 밖 54px에서 시작한다. 몬스터 드롭 툴팁은 520×570으로 축소하여 마우스 위치와 24px 겹치도록 배치하고 부모 영역 안에 제한한다. 몬스터 클릭으로 드롭 창을 열고 닫기 버튼이나 던전 선택 변경으로 닫는다. PC·모바일 모두 클릭한 드롭 창은 마우스 이탈로 닫지 않는다. 내부 스킬·아이템 설명은 hover로 열며 설명 카드 바깥으로 나간 뒤 0.2초 후 닫는다. 드롭 행 높이는56px·간격4px·아이콘40px이며 재활용 행의 현재 아이템으로 설명 툴팁을 표시한다.


2026-10-04 소모품 출처의 일반 표시: 무료/유료 저장 쌍은 스카우트권·시간가속기·전승 보조제·혼돈 마법각인 주문서·마법각인 정제석 5종이다. 드롭/전리품 안내·획득 카드·창고·도감·상점의 이름과 기능 설명에는 무료/유료 접두사를 붙이지 않는다. GrowthItemCatalogData의 `_free` 행은 같은 기본 ID 행의 titleKey/descriptionKey를 공유하고 RuleCodexEntryData도 그 투영을 사용한다. 상점·지갑·상품 지급 라벨과 기존 free_name 번역 키도 일반 이름으로 표시한다. 실제 지급 ID·비용·무료 우선 소비·지역 제한 판정은 보존한다. 확정된 API true(READY+paidAllowed=false)에 한한 기존 상세 수량·차단 안내에는 무료/유료 구분을 유지한다. 차원결정의 구매 재화/출처 안내는 이 5종의 이름 정책과 별개다.

스카우트 권 칩의 HoverArea·BalanceTooltip/Body/Hint는 `scout_confirmation_ui.cjs`가 누락 시 기존 상점 차원결정 툴팁 스타일로 복구한다. 최초 HoverArea·BalanceTooltip은 숨김이며 `DimensionCrystalTooltipPresenterLogic.RememberScoutWallet`이 확정된 제한 상태에서만 hover/tap을 켠다. 전체 화면 재생성 후에도 같은 부품과 기존 칩 UUID를 보존한다.

메인 상단의 이벤트 깃발·우편 아이콘 알림 배지는 각 버튼의 오른쪽 위 기준 중심 (-14, -30)에 놓는다. 기존 y=-12에서 18 UI 픽셀 내려 상단 가장자리에서 떨어뜨린다. 아래 내비게이션 배지 위치와 알림 표시 조건은 유지한다. `patch_notification_badges.cjs`와 `patch_home_blue_soft_volume.cjs`가 재생성 시 같은 상단 위치를 적용한다.

던전 드롭 팝업의 보유 스킬은 슬롯과 실제 레이캐스트 대상인 TouchArea 양쪽에 UITouchReceiveComponent·Enter/Exit를 연결하여 클릭 없이 설명을 연다. TouchArea는 슬롯과 같은 56px로 인접 슬롯을 가리지 않으며 슬롯 인덱스를 공유하는 이벤트는 중복 갱신하지 않는다. 스킬·스킬석의 원본 효과 아래에는 “숙련도 Lv.10 기준”을 표시한다(MonsterSkillData 원본 수치는 Lv.1이며 서버 전투 공용 스케일러로 Lv.10 표시를 계산한다). 아이템 소개에는 용도만 남기고 사용 절차는 해당 행동 화면에 둔다. 정제석은 “장비에 부여된 마법각인의 세부 능력치를 재설정합니다.”이며 재설정 화면에는 정제석 소비 아이콘과 메소 아이콘·현재 비용을 표시한다. 보호 선택은 서버 투영 refineGoldCost/protectedRefineGoldCost를 전환하여 비용도 즉시 갱신한다. 수치 하락/보호 안내와 혼돈 주문서의 이전·새 옵션 선택 규칙은 사용 화면에 유지한다. 각성석의 잠재력 상한은 선택 대상의 사용 확인창에서, 파편 교환 비율은 교환 버튼에서 보여 준다.

스킬석 아이템 설명은 “대원에게 해당 스킬을 익히게 할 수 있는 돌입니다.”를 사용한다. 던전 드롭 설명에는 “스킬 이름: 이름 (등급)”과 스킬 효과를 표시하며 괄호 안 등급에 표준 등급색을 적용한다. 중복 스킬의 숙련의 돌 전환·교체 숙련도 환급 규칙은 창고 사용 확인창과 스킬 관리의 확인 단계에서 안내한다. 정보 카드의 크기를 실측한 뒤 화면과 부모 콘텐츠 영역의 교집합 안에 배치하며 아래 여유가 부족하면 포인터 위로 펼친다. 같은 대상의 중복 hover는 열린 카드를 다시 칠하거나 이동하지 않는다. 닫기 예약 시 포인터가 카드 안에 있는지도 검사하여 자식 요소 사이 이동의 Enter/Exit 순서 차이로 닫히지 않는다.


2026-10-04 초기 로딩 막대 갱신: `IllustratedLoadingLogic.Begin`은 새 로딩 티켓마다 `Progress=0`으로 초기화한 뒤 바와 퍼센트를 갱신한다. 완료된 최초 실행·이전 탐험 또는 중단된 로딩의 진행률을 다음 진입에 이어 쓰지 않는다. `SetProgress`의 단조 증가는 같은 로딩 티켓 안에서만 적용되며 최소 4초 유지 조건은 그대로다. `IllustratedLoadingLogic.SetProgress`는 진행률을 먼저 FillAmount에 쓰고 다시 보정하지 않는다. 그림 본체 x=100·폭=1972·전체 폭=2172의 투명 여백 보정을 지역 변수에서 완료한 뒤 렌더러에 최종 값 한 번만 쓴다. 95%의 보정 전 값은 그림에서 약 99.6%에 해당하므로 중간값을 노출하지 않는다. 실제 준비 완료 전 99% 대기와 기존 완료/암전 흐름은 유지한다.

탐험하기 우측 보스·몬스터 그림은 ImageType.Simple와 PreserveSpriteType.AspectOnly로 원본 비율을 유지한다. Boss 180×112·Monster 84×52 표시 칸과 탐색 버튼 영역은 유지한다. 선택 안내 Guide는 y=54로 기존보다 12 UI 픽셀 내려 배경 위의 빈 띠 안에 놓는다. 비교용 스킬·스킬석의 쿨다운은 숙련도 Lv.10 계산값을 한 소수 자리까지 표시하는 ui.monster_info.cooldown을 사용하여 쿨타임 : 18.4s 형식으로 표시한다. 기존 본문 안의 재사용 시간 문장은 제거하고 효과 지속 시간은 유지한다.


던전 지도 대원 체력 변화: 좌측 카드의 회복은 초록색 채움이 늘어나고 피해는 즉시 줄어든 채움 뒤 주황색 잔상이 따라온다. 기존 UIFilledProgressBar의 0.2초 곡선을 Sliced 너비에 재사용한다. 서버가 표시용 currentHp/maxHp를 투영하며 실제 변화량을 초록 +22 / 빨간 -22처럼 HP바 위에 띄운다. 숫자는 DamageNumberPresenterLogic의 전투 글꼴·상승·축소·페이드(기존 DAMAGE_TEXT_* 설정)를 재사용한다. 야영·이벤트·덫 등 원인과 무관하게 확정된 대원 체력 변화에 적용한다. 첫 진입·소대 변경·전투 복귀는 새 기준값으로 표시하며 최대 체력 변화는 회복/피해 숫자로 오인하지 않는다. 같은 snapshot의 반복 갱신은 곡선과 숫자를 다시 시작하지 않으며 감소 모션에서는 바를 즉시 정착시킨다. 전투/화면 종료 시 남은 연출을 정리한다.

라이벌 전투의 초상화 HP는 PlacementCombatPresenterLogic의 MONSTER 진영 아바타 SPAWN 초기 HP와 DAMAGE·STATUS_TICK·HEAL·DEATH 큐를 PartyStatusHudSinkLogic으로 전달합니다. RIVAL 모드에서 M01~M03을 rival 슬롯 1~3에 대응시키며, 일반 몬스터는 경쟁 소대 HP 슬롯에 연결하지 않습니다. 배치 미리보기에서도 RIVAL 종류를 먼저 설정해 상대 초상화와 시작 HP를 표시합니다.

일반 전투의 아군·라이벌 아바타는 모두 122.4×159.8 크기와 PreserveSpriteType.AspectOnly의 PreserveAvatar를 사용한다. Spawn이 배치 미리보기와 전투 재생 모두에 적용하며 RivalAvatarTemplate도 같은 렌더 방식을 저장한다. 상대의 기본 시작 칸은 CombatSpatialRuleData.MONSTER_DEFAULT_CELL_1~5의 23·31·39·15·47로 한 열 오른쪽에 놓는다.

탐험 표시 보완: 테마 육각 노드는 투명한 사각 여백 대신 육각형 분리축으로 발자국과 충돌 검사합니다. 채광 배경 Forest는 정적 displayOrder=0 및 PrepareActivityLandscape의 sibling index=1로 광석·대원 뒤에 유지합니다. 활동 외형 적용 콜백은 같은 활동이 아직 활성일 때 현재 걷기/작업 모션을 복원합니다. 조우 후 상대가 실제 도망에 성공하면 명령 응답의 rivalRetreated만 SupportBuildManualCommandResult로 전달하고 SupportPresentRivalRetreatNotice가 “적이 도망갔다!”를 1회 팝업으로 표시합니다. 도착 노드의 후속 활동·후퇴 목적지 공개 범위는 유지하며 알림 플래그를 Run에 저장하지 않습니다.

공용 조사 상자: `ActivityRoot/SealedChest/Artwork`는 공식 나무·금속 보물상자 Sprite `85c313c19a4e46d2995d0a4bdb95f580`을 Simple·AspectOnly·252×187.2로 하단 중앙에 표시합니다. 사각 패널 Body/Lid/Band/Lock을 제거하고 기존 SealedChest 루트 바인딩·하단 라벨을 유지합니다. `SupportStartGatheringPresentation`은 조우 타이머와 장면 키를 초기화하고, `ApplyGatheringSceneStart`는 이전 상대 3명·Slash·EncounterRoot를 숨겨 채광·상자 조사에 조우 배우가 남지 않게 합니다.

### 몬스터 기습 확인창 (2026-10-07)

`NodeFunctionChoiceRoot`를 재사용한다. `BuildNodeFunctionChoice.singleConfirm=true`이면 “몬스터의 기습이다!”와 중앙 [확인]만 표시하고 아니오 버튼의 Entity·Button을 숨긴다. 일반 선택창으로 돌아오면 예/아니오와 기존 양쪽 배치를 복원한다. `ManualExplorationUILogic.SetRunInteractionEnabled`의 요청 완료 입력 복원도 기습의 아니오 버튼을 활성화하지 않는다. 확인은 기존 `NODE_FUNCTION_CHOICE/USE`이며 클라이언트·서버 모두 기습의 SKIP을 차단한다. 두 추가 문구 키는 LocaleAdventureData의 6개 언어로 제공한다.


재료·소모품 그림 크기 보정: ItemIconFitLogic은 기존 PNG의 의미 있는 알파 경계(알파 2 이상)를 원본 캔버스 중심에서 측정한 33개 RUID 배율을 사용한다. 작은 그림만 아이콘 RectSize의 최대 88% 범위까지 키우며 재사용 슬롯이 다른 품목으로 바뀌면 배율 1로 복원한다. 용암의 정수는 1.452배이며 슬롯·수량·선택 프레임·저장 ID·RUID는 유지한다. SkillStoneIconPresentationLogic의 일반 아이템 경로와 보상 띠·우편·아이템 툴팁·보상 미리보기에서 공용 보정을 적용한다. 스킬석 합성, 공식 광석 및 이미 큰 그림은 원래 크기를 유지한다.

검증(2026-10-08): 실제 창고 재료 5행과 용암의 정수 선택 상세에서 보정 배율·84×84 슬롯 유지 확인. 숨긴 네이티브 복제본으로 33개 RUID 로드·배율 적용·광석 전환 시 배율 1 복원·복제본 정리를 확인했다. 호스트 크기 보정 3건·스킬석 4건·창고/우편 2건 통과, Maker build Error 0. 출시 모바일 픽셀 단위 비교는 포함하지 않는다.


차원결정 충전 상품 6단계 원화: ShopUILogic.ProductIconRuid는 CHARGE 상품의 quantity 2/8/35/82/125/250에 따라 천 위 결정 두 개·결정 그릇·결정 두 개 주머니·결정 네 개 주머니·흑요석 상자·앞쪽에 큰 결정이 쌓인 흑요석 상자를 선택한다. 선택본은 SourceAssets/crystal/tier6_chest의 tier_1_a.png/tier_2_b.png/tier_3_a.png/tier_4_a.png/tier_5_a.png/tier_6_b.png이며, 보라빛 05 색감과 줄인 결정의 노란 테두리를 적용한 256×256 투명 PNG다. UI.SHOP.CRYSTAL_PACKAGE.PAIR/BUNDLE/PILE/POUCH/CHEST/GRAND_CHEST를 상품 카드와 구매 확인창에서 함께 사용하며 적용 원본·선택 경로·D3vBO 그룹 RUID·기존 상품 ID/수량/가격 대응은 Assets/UI/Shop/CrystalPackages/manifest.json이 소유한다. 재화 HUD·창고·실제 지급 아이템의 차원결정 아이콘 및 상품 ID·가격·지급량·최초 구매 보상·결제 영수증 처리는 유지한다.


외형·조우 대기 보완(2026-10-09): 외형 미리보기의 응답 제한 시간은 화면 갱신 이후 요청을 전송할 때 시작한다. 갱신 도중 방문이나 선택이 바뀌면 취소된 미리보기 요청을 보내지 않는다. 공용 조우 접근은 현재 화면이 MANUAL_DUNGEON일 때만 진행하므로 도움말 뒤에 지도 루트가 활성으로 남아도 경과 시간을 소비하지 않는다. 복귀 후 같은 접근 장면과 선택지를 이어서 표시한다.

시연 메뉴 통합 검증(2026-10-11): Maker map01에서 build Error 0, 다섯 메뉴 버튼의 실제 ButtonClickEvent로 각 화면 전환 완료를 확인했다. UI 둘러보기 닫기는 SHOWCASE_MENU로 복귀한다. 메인 문의·운영·시연하기의 네이티브 크기는 모두 (254.129, 97.597)로 같았다(저작 크기 202×97.59712에 공통 화면 폭 보정 적용). 운영 권한 응답 전 숨김·승인 후 표시, 임시 클라이언트 권한 false에서 버튼 숨김·경로 차단 후 원래 응답 복원을 검증했다. 배포 환경 차단은 코드 조건으로 확인했으며 실제 배포 실행은 하지 않았다. 검증 구간 normal Error 0. 저장 스키마·DB 변경 없음.

### 상세 수치·스킬 카드·던전 사건 표시 (2026-10-11)

정비 대원 상세의 파생 능력치 수치 칸은 84px, 글자 자동 맞춤 16~22px로 백분율을 한 줄에 표시한다. 몬스터 드롭 팝업의 무작위 추가 스킬 칸은 흰색 물음표를 표시한다. 레벨업 스킬 카드의 이름·장착 가능 슬롯은 아이콘 오른쪽에 배치하고 등급은 이름 뒤 괄호, 액티브/패시브는 카드 오른쪽 위에 별도 표시한다.

던전 지도 오른쪽 상태 패널은 상단에 잔여 시간·탈출포트 카운터, 아래에 사건 한 줄을 표시한다. 노드 번호·턴·주간 변이 문구는 표시하지 않는다. 기본값은 “특이사항 없음”, 꽃 채취로 일반 보스 강화 시 “던전 지배자 폭주”, 제단 소환 완료 시 “봉인 풀린 옛 지배자”, 차원침략 시작 시 “차원 침략 발생”이다. 서버의 실제 처리 순서에서 마지막으로 발생한 사건이 앞선 문구를 대체한다. 문구는 `LocaleAdventureData`의 `ui.manual.incident.*`에서 현재 언어로 조회한다.

검증: Maker build Error 0/Warning 0. CRIT_SINGLE_LINE은 15.0%의 네이티브 폭66.6·높이24.54가84×40칸 안에 들어감을 확인했다. MYSTERY_MARK_PASS는 실제 presenter의 물음표·흰색 렌더러를 확인했다. OPEN_SKILL_CHOICE 전환 완료 뒤 SKILL_CARD_PASS는 “포식 구속 돌진 (희귀)”·“액티브”, 이름 왼쪽-200과 아이콘 오른쪽-236의36px 간격을 확인했다. MANUAL_DUNGEON 전환 완료 뒤 실제 ApplyHeader로 네 사건 문구를 표시·원상복구했고 카운터 y478/문구 y409·변이 문구 숨김을 확인했다. 진행 중 탐험 때문에 선택 화면 재진입이 자동 복귀하여 드롭 팝업의 전체 가시성은 재검증하지 않았다. 초반 화면 소유권 가정의 probe assertion 실패는 이후 렌더러/소유권 확인과 구분한다.
