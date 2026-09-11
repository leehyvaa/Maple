> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GDD_Appendices/18_Technical_Design_Document.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# develop 전투 시스템과 UI 브랜치 병합 검증

검증일: 2026-09-11 (KST). 대상은 아래 두 부모의 병합 작업 트리이며, 검증 후 같은 내용으로 병합 커밋한다. 원격 push는 수행하지 않는다.

- 대상 브랜치: `feature/ui`, 첫 부모 `df0e6d48dee3a3af5923d2298a462e077e98a610`.
- 병합 원본: `origin/develop`, 두 번째 부모 `15732ffcf0ee1411d248e2d0ed81453dda451308`.
- 공통 조상: `81df84f3f7ccca0135fac4d5c2cc4672cd472545`.
- 시작 시 충돌 25개. 원래 작업 파일·인덱스·각 충돌의 세 버전은 `.builder-work/merge-resolve-20260911/before.zip`에 보존했다.

## 반영 기준과 통합 보완

전투는 develop의 56칸 육각 보드, 양 팀 이동, 무기별 사거리, MP, 준비 배치 후 전투 시작 흐름을 채택했다. UI 브랜치의 드롭 연출, 최신 4원소·협곡 테마, 폐기 콘텐츠 제거, 월정액·임무·에너지·저장·화면 요청 수명 관리는 유지했다.

공용 코드와 데이터는 행·필드 및 호출 계약을 기준으로 결합했다. `DataSetManifestData`는 185행, 장비 72종, 몬스터 94종, 던전 몬스터 풀 105행이다. 새 출시 무기 20종과 원본 무기·스킬 카탈로그를 등록하고, 추가 몬스터에도 현재 테마 약점 규칙을 적용했다. `master`와 생성 CSV의 차이는 생성기로 정리했다.

- `PlacementCombatGridLogic`은 새 보드·사거리를 적용하면서 좌표 및 거리표 재사용을 유지한다.
- 준비 화면의 없어진 `Begin` 호출을 실제 `BeginWithCompletion` 계약으로 연결하고, 전투 완료 콜백도 유지했다.
- 전투 시작 명령은 정확히 3개의 연속 배열을 요구한다. 희소 배열·추가 키·중복·적 영역·범위 밖·소수 좌표를 거부한다.
- `PlacementCombatManaLogic`을 DOMAIN 역할 목록에 등록했다.
- UIBuilder로 develop의 기존 401개 엔티티를 모두 보존하고 드롭 루트·템플릿 2개만 추가했다. 템플릿은 활성 상태와 알파 0으로 작성하여 Maker의 조회·복제 경로를 복구했다.

현재 GDD, 아키텍처, 상태 전이표, 관련 부록 및 데이터·에셋 편집 안내도 같은 규칙으로 정리했다. 과거 검증 기록과 Archive는 소급 수정하지 않았다.

## 검증 결과

| 검사 | 결과 |
|---|---|
| `node tools/msw/tests/run_architecture_review.cjs --lua-deps .builder-work/ui-review-deps` | 11개 검사 묶음 통과. 보안 172개 시나리오·372개 RPC 경계, 기존 UI 72개 검증, 최적화 26개 테스트 포함 |
| 통합 검사 후 보강한 gameplay 호스트 검사 | 최종 9개 통과. 실제 메서드의 56칸·사거리, 준비/시작 분리와 명령 거부 검사 포함 |
| 아키텍처 계약 및 자기 메서드 호출 검사 | 535개 스크립트 통과 |
| 콘텐츠·원본 무기·원본 스킬·출시 무기 감사 | 통과 |
| Maker Refresh 후 build 로그 | 오류 0건, 경고 15건 |
| Maker `CombatDeterminismFixtureLogic:RunDiagnostics()` | 6개 시나리오를 각각 두 번 실행한 결과 일치. 이동·사거리·점유·사망 이후 행동 및 전투 계약 통과 |
| Maker `CombatFixtureLogic:RunWeaponLaunchRegression()` | 출시 무기 20종의 사거리·공격 유형, 드롭 등급 검사 통과 |
| Maker `dungeon_theme_encounter_checks.lua` | 던전 20개 × 조우 5종, 총 100개 통과 |
| Maker Navigate 기반 전투 UI 검증 | 준비 단계 시간 정지, 아군 배치 변경·잘못된 칸 거부, 이동·MP 스킬, 드롭 생성·착지·종료 정리, 완료 콜백 확인 |
| UIBuilder 비교 | develop의 401개 엔티티 내용 일치, 최종 403개 |
| `git diff --check HEAD` | 통과 |
| 최종 `node tools/msw/audit_release.cjs` | 실패 532건·경고 118건. 전체 릴리스 감사는 미통과 |

전투 기대값과 실행 로그는 새 규칙으로 실제 Maker 반복 실행이 성공한 뒤 갱신했다. 소스 핀은 `7c070aeba6a4c9c6e5b24ac115eaf16c8c2fbae3d7e24ad3ffa1d29781a1d1f3`, 리플레이 버전은 `placement-hex-56-weapons-v5`다. 갱신 후 `combat_regression.cjs`도 통과했다.

UI 검증은 Navigate에 전달한 테스트 리플레이를 사용했다. 실제 계정의 탐험 시작·에너지 소비·정산 전체를 수행한 검증은 아니다. 준비 화면은 `layer=BASE screen=NODE`, 본부 복귀는 `layer=MODAL screen=PRODUCT_HOME`의 전환 완료·소유권 로그로 확인했다. 최종 드롭은 이동한 몬스터의 21번 칸에서 생성·착지했고, 종료 후 `drops=0 active=false template=true`였다. 테스트 리플레이 종료 후 실제 활성 탐험이 없어 발생한 `RESUME_ABORT reason=SESSION_INACTIVE`는 기록에 남겨 두었다. 마지막 Maker 로그에 Error는 없었으며 `maker_stop`의 `play_to_edit` 응답을 확인했다.

남은 릴리스 감사에는 구조·역참조·코드 길이, 번역, UI 기준 등이 포함된다. 실패 수 전체를 이번 병합의 신규 버그 수 또는 모두 기존 오탐으로 해석하지 않는다. 게임 실행 검증 통과가 전체 릴리스 준비 완료를 뜻하지 않는다. 게시 환경 저장 장애·장시간 다중 사용자·모바일 실기기 성능은 이번 검증 범위 밖이다.

## 실행 증거

- 커밋 대상: `tools/msw/fixtures/combat_determinism_runtime.log`, `combat_expected_fingerprints.json`.
- 로컬 상세 기록: `.builder-work/merge-resolve-20260911/host-tests.log`, `release-audit-final.log`, `maker-first-run.json`, `maker-final-run.json`.
- 호스트 테스트는 실제 mLua 메서드에 엔진·저장 대역을 연결한다. 위 Maker 항목은 실제 MCP 실행 및 회수한 로그로 별도 확인했다.
