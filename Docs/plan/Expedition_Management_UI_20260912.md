# 원정대 관리 캐릭터 탭 변경 — 2026-09-12

`UIUX_Layout_Draft_v2_example.html` 08의 큰 3영역 배치를 참고해 실제 UI를 수정했다. 색상과 창 배율은 기존 화면을 기준으로 한다.

- 성격특성 아래에 고유 스킬 1개와 기본 스킬 5개를 한 줄로 배치했다. 화면은 고유→기본 1~5 순서이며, 기존 내부 인덱스와 잠금·툴팁 연결은 유지한다.
- 대원 기록 버튼의 Window 기준 중심 (-120, 118), 크기 280×88을 유지한다.
- 힘·민첩·지능·체력·감각·행운을 6축 레이더로 표시한다. 장비·특성을 반영한 서버 스냅샷 수치에 비례해 꼭짓점이 늘어나며 같은 대원 목록의 공통 눈금을 사용한다.
- 그래프 아래에는 물리/마법 공격력, 물리방어력, 마법저항력, 치명타 확률, 회피율, 화염/빙결/바람/대지 추가 공격력을 표시한다. 10종의 실제 MSW sprite 아이콘을 적용했다.

## 변경 위치

- UI: `ui/ExpeditionMaintenanceUI.ui`
- 재적용: `node tools/msw/builders/patch_maintenance_character_profile.cjs`
- 수치 공급: `PlayerClientSnapshotProjectorLogic.SupportProjectCharacterRoster`
- 선택 대원 DTO: `ExpeditionMaintenanceRosterPolicyLogic.BuildMainView`
- 그래프·세부 수치 표시: `ExpeditionMaintenancePresenterLogic.ApplyCharacterProfile`
- 스킬 배치: `ExpeditionMaintenanceLifecycleSupportLogic.SupportWireCharacterSkillTooltips`
- 문서 동기화: 이 폴더의 HTML 시안 08, `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`, `Docs/Architecture_Guide.md`, `RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md`

## 검증 결과와 남은 확인

UIBuilder strict 검사: 오류 0, 경고 38. HTML 내 JavaScript 구문 검사 통과. Maker Refresh와 Play 후 빌드 로그: 오류 0, 경고 15. 경고는 `AppendAuthoredMonsterDropsForBattle`, `ParseUnlockArgument`, `JsonString`, `EnsureLoaded`, `Fill`에 남아 있다.

실제 `Navigate("OPEN_MANAGEMENT", "")` 경로에서 다음 완료 로그를 확인했다.

```text
DE-UI TRANSITION_DONE action=OPEN_MANAGEMENT layer=MODAL screen=MANAGEMENT
DE-UI OWNER_INVARIANT_OK layer=MODAL screen=MANAGEMENT modalCount=1
CHK MAINT_FINAL layer=MODAL screen=MANAGEMENT snapshot=false
CHK MAINT_FINAL radar=true fillVisible=false fillSize=(220.000, 220.000)
```

별도 읽기 전용 실행으로 기본 슬롯 1~5의 X 좌표 -135/-45/45/135/225와 고유 슬롯 6의 X 좌표 -225, 모든 슬롯의 크기 82×88을 확인했다. 세부 스탯 10행의 라벨과 초기값 `—`도 로그로 확인했다.

**실제 대원 수치 연동 검증은 미완료**다. 월드 초기화가 아래 데이터 검증 오류로 중단되어 스냅샷이 생성되지 않았다. `ContentValidatorLogic.ValidateMonsterDropSkillStoneCoverage`는 모든 몬스터에 BASE 스킬석 드롭을 요구한다. 이 UI 작업에서는 몬스터 드롭 규칙이나 데이터를 변경하지 않았다.

```text
DE-ARCH PROJECT_READINESS_INVALID code=MONSTER_DROP_SKILL_STONE_COVERAGE_INVALID
DE-PH3 LOAD_FAILED reason=CATALOG_NOT_READY attempt=3 saveCalls=0
DE-PH3 LOAD_TERMINAL reason=CATALOG_NOT_READY
```

데이터 오류 해결 후 정상 대원 로딩을 확인하고 관리 화면에 재진입한다. `DE-MAINT CHARACTER_STATS` 로그의 6개 능력치·세부 수치·공통 눈금을 서버 스냅샷과 대조하고, 대원 변경 시 도형 갱신, 고유/기본 슬롯 툴팁, 대원 기록 진입을 검증한다. 현재의 빌드 통과와 초기 배치 확인을 이 수치 연동 검증의 통과로 취급하지 않는다.
