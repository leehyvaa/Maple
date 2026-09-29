# 게임 카탈로그

프로젝트 루트의 `GameCatalog.cmd`를 더블클릭하면 현재 게임 데이터(CSV)로 HTML을 다시 만든 뒤 브라우저로 엽니다. CSV를 고친 뒤 다시 실행하면 바로 반영됩니다. `index.html`을 직접 열면 마지막으로 생성한 시점의 데이터가 보이며, 화면 오른쪽 위에 기준 시각이 표시됩니다.

| 탭 | 내용 | 원본 |
|---|---|---|
| 이벤트 | 기존 이벤트 일러스트 검토 화면(검토 메모·비교·내보내기 포함). 카드 그림은 인게임에 실제 연결된 그림을 따라가며 연결 상태를 배지로 표시 | `EventData`·`EventChoiceData`·Locale, 제단 규칙, 그림 연결은 `PresentationAssetData`의 `EVENT.<이벤트ID>.ILLUSTRATION`과 `ui/ManualExplorationUI.ui`의 `AltarPanel/Illustration` |
| 장비 | 무기·방어구·장신구를 장비 레벨별로 표시. 아이콘·능력치·옵션 | `EquipmentCatalogData`·`EquipmentVisualData` |
| 던전 | 20개 던전의 일반·정예·보스·히든·차원 보스·차원 침략자. 몬스터 이미지·능력치·드롭(아이콘)·보유 스킬(아이콘). 아래쪽에 어느 풀에도 배정되지 않은 예비 몬스터 | `DungeonCatalogData`·`Dungeon*PoolData`·`MonsterFullData`·`MonsterVisualData`·`MonsterDropData`·`MonsterSkillData`·`GrowthItemCatalogData`, 보정 규칙 표 |
| 스킬 | 고유 스킬(계열별 5단계)과 몬스터 스킬을 등급별로 표시. 아이콘·이름·설명·스킬북 드롭 | `UniqueSkillEvolutionData`·`MonsterSkillData` |
| 상점 | 게임 탭 순서(패키지·차원 상점·원정대 보급소·차원 결정 충전)대로 상품 표시. 이름·설명·지급 문구는 게임과 같은 로케일 키, 가격, 첫 구매 2배·월정액 혜택·보유 한도, 아이콘 연결 상태, 판매 안 하는 상품 | `ShopProductData`·`EntitlementProductData`·`CommerceRuleData`·`GrowthItemCatalogData`·`PresentationAssetData`·Locale, 규칙은 `MonetizationCatalogLogic`·`ShopUILogic` |
| 일일임무 | 활동 점수 보상 4단계, 일일임무(+점수), 같은 탭의 기타 퀘스트. 초기화 시각(KST), 하루 최대 점수 | `ObjectiveDefinitionData`·Locale, 규칙은 `ObjectiveCatalogLogic`·`QuestAchievementUILogic`·`UtcSchedulePolicyLogic` |
| 업적 | 계열별(레벨·클리어·영입·은퇴·승급·출석 등) 업적과 조건·보상·선택 보상·선행 조건 | `ObjectiveDefinitionData`·Locale |
| 경쟁 보상 | 챔피언스 리그(트랙별 단계·등수 → 보상 등급 → 골드·외형 토큰, 1위 칭호, 게임 화면이 실제로 보여 주는 문구), 연합전(개인 보상 = 총점 ÷ 제수, 연맹 해금·미션·출석, 경로 목표, 점수 규칙), 원정대 리그(승점, 등급별 승격·강등, 진행권, 경기 점수 환산) | `ChampionsRewardData`·`ChampionsRewardTierData`·`ChampionsLeagueData`·`ChampionsRuleData`·`AllianceWarScoringData`·`AllianceRuleData`·`AllianceIdentityData`·`AllianceMissionData`·`LeagueTierData`·`LeagueRuleData`, 규칙은 `MonetizationCatalogLogic.LoadChampionsRewards`·`ChampionsLeagueCatalogLogic`·`HeadquartersChampionsPresenterLogic`·`AllianceWarDomainLogic`·`EndgameApplicationLogic.ClaimAllianceWar` |

- 필요 조건: Node.js 18 이상. 명령줄: `node GameCatalog/build.mjs [--open] [--offline]`
- 아이콘과 몬스터 이미지는 MSW 공개 리소스 서버에서 `cache/`로 받아 둡니다. 인터넷이 되면 열 때마다 캐시 파일의 ETag·크기를 서버와 비교해(`cache/meta.json`) 같은 RUID로 다시 올린 이미지도 새로 받습니다. Maker에서 직접 가져온 이미지(`RootDesk/**/*.sprite`)는 `.sprite`에 기록된 버전으로 업로드 썸네일을 받고, 버전이 바뀌면 다시 받습니다. 인터넷이 없으면 캐시로 열고 최신 여부 확인만 건너뜁니다.
- 장비·던전·스킬 탭의 아이콘도 이벤트 탭처럼 인게임 연결 상태를 검사합니다. 게임 코드와 같은 규칙을 씁니다: 장비 `iconImageRuid = thumbnail://avatarItemRuid`, 몬스터 stand·move·hit·die RUID, 몬스터 스킬 아이콘 중복 금지, 드롭 아이템의 `GrowthItemCatalogData` EXACT→PREFIX→FALLBACK 해석(스킬석은 카탈로그 아이콘 + 스킬 이름, 카탈로그 아이콘이 비면 스킬 아이콘). RUID 없음·형식 오류·계약 위반·아이콘 중복·카탈로그 미등록(기본 아이콘)·이미지 로드 실패는 빨간 테두리와 배지로 표시하고, 탭 이름에 ⚠ 개수를 붙입니다. 각 탭의 `인게임 연결 문제만` 체크로 모아 봅니다.
- 상점·일일임무·업적 탭은 게임 화면 코드가 실제로 읽는 문구 키와 아이콘 규칙으로 표시합니다. 로케일에 없는 문구는 게임처럼 키 문자열 그대로(빨간색) 보여 주고, 게임이 카탈로그 전체를 거부하는 데이터 오류(원장에 없는 지급 아이템, 활동 점수 범위, 없는 선행 목표 등)는 경고로 올립니다. 판매 안 함·비활성 행은 게임에 보이지 않으므로 기본으로 숨깁니다.
- 새 효과 op·누락 문구처럼 해석하지 못한 데이터는 생성을 멈추지 않고 화면 상단 `데이터 경고`에 모읍니다.
- 경쟁 보상 탭은 게임 코드의 보상 규칙을 그대로 따라 계산합니다. 챔피언스 보상 재화가 게임이 거부하는 종류(원정대 토큰 등)이거나 등급별 보상 행이 빠지면, 연합전 지급 방식이 코드와 달라지면, 리그 등급 연결이 끊기면 경고로 올립니다. 원정대 리그는 별도 보상이 없고 탐험 정산 성과가 점수로 환산됩니다.
- 이벤트 그림은 게임이 쓰는 RUID를 먼저 읽고, `assets/events/prompts.json`에서 같은 `ruid`로 등록된 PNG를 고해상도로 보여 줍니다. 연결이 없거나(미연결), 다른 이벤트 그림이 연결됐거나(불일치), 로컬 원본이 없는 RUID면 카드가 빨갛게 표시되고 이벤트 탭에 ⚠ 개수가 붙습니다. 새 그림을 업로드하면 `prompts.json`의 해당 항목 `ruid`도 함께 바꿉니다. PNG 픽셀이 실제 업로드본과 같은지는 비교하지 않습니다.
- 표시 수치는 작성된 데이터 값입니다. 던전별 정예 약화·히든/차원 보스 배율·테마 확률 보정은 카드의 안내 문구로 따로 보여 주며, 히든·차원 보스의 공통 등급 규칙은 계산하지 않습니다.
- 이 도구는 게임 데이터를 수정하지 않습니다. `index.html`·`events.html`·`cache/`는 생성물이라 Git에서 제외합니다.

폴더 구성: `build.mjs`(진입점), `lib/`(데이터 빌더), `templates/`(HTML 틀), `assets/events/`(이벤트 일러스트·프롬프트·아트 메모).
