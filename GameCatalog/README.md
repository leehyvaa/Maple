# 게임 카탈로그

프로젝트 루트의 `GameCatalog.cmd`를 더블클릭하면 현재 게임 데이터(CSV)로 HTML을 다시 만든 뒤 브라우저로 엽니다. CSV를 고친 뒤 다시 실행하면 바로 반영됩니다. `index.html`을 직접 열면 마지막으로 생성한 시점의 데이터가 보이며, 화면 오른쪽 위에 기준 시각이 표시됩니다.

| 탭 | 내용 | 원본 |
|---|---|---|
| 이벤트 | 기존 이벤트 일러스트 검토 화면(검토 메모·비교·내보내기 포함) | `EventData`·`EventChoiceData`·Locale, 제단 규칙 |
| 장비 | 무기·방어구·장신구를 장비 레벨별로 표시. 아이콘·능력치·옵션 | `EquipmentCatalogData`·`EquipmentVisualData` |
| 던전 | 20개 던전의 일반·정예·보스·히든·차원 보스·차원 침략자. 몬스터 이미지·능력치·드롭(아이콘)·보유 스킬(아이콘). 아래쪽에 어느 풀에도 배정되지 않은 예비 몬스터 | `DungeonCatalogData`·`Dungeon*PoolData`·`MonsterFullData`·`MonsterVisualData`·`MonsterDropData`·`MonsterSkillData`·`GrowthItemCatalogData`, 보정 규칙 표 |
| 스킬 | 고유 스킬(계열별 5단계)과 몬스터 스킬을 등급별로 표시. 아이콘·이름·설명·스킬북 드롭 | `UniqueSkillEvolutionData`·`MonsterSkillData` |

- 필요 조건: Node.js 18 이상. 명령줄: `node GameCatalog/build.mjs [--open] [--offline]`
- 아이콘과 몬스터 이미지는 MSW 공개 리소스 서버에서 처음 한 번 `cache/`로 받아 둡니다. 이후에는 인터넷 없이 열립니다. Maker에서 직접 가져온 이미지(`RootDesk/**/*.sprite`)는 공개 서버에 없으므로 `.sprite`에 기록된 버전으로 업로드 썸네일을 받습니다. 두 곳 모두에 없는 RUID만 빈 칸과 경고로 표시합니다.
- 새 효과 op·누락 문구처럼 해석하지 못한 데이터는 생성을 멈추지 않고 화면 상단 `데이터 경고`에 모읍니다.
- 표시 수치는 작성된 데이터 값입니다. 던전별 정예 약화·히든/차원 보스 배율·테마 확률 보정은 카드의 안내 문구로 따로 보여 주며, 히든·차원 보스의 공통 등급 규칙은 계산하지 않습니다.
- 이 도구는 게임 데이터를 수정하지 않습니다. `index.html`·`events.html`·`cache/`는 생성물이라 Git에서 제외합니다.

폴더 구성: `build.mjs`(진입점), `lib/`(데이터 빌더), `templates/`(HTML 틀), `assets/events/`(이벤트 일러스트·프롬프트·아트 메모).
