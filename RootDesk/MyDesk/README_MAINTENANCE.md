# DungeonExplorers mLua maintenance entry point

정본 규칙은 [`Docs/Architecture_Guide.md`](../../Docs/Architecture_Guide.md)입니다. 이 문서는 그 규칙을 이 폴더에서 찾아가는 색인입니다. 값이 다르면 가이드와 게이트(`tools/msw/audit_release.cjs`)가 이깁니다.

새 스크립트를 `RootDesk/MyDesk/` 최상위에 두지 않습니다. 반드시 도메인 폴더 아래에 둡니다.

## 폴더 축 — 도메인이 1차, 레이어가 2차

최상위는 **도메인 축**입니다. 도메인 폴더 안에서 **레이어 축** 서브폴더로 나눕니다.

```text
RootDesk/MyDesk/
  {Domain}/            Alliance Champions Character Combat Endgame Exploration Facility
    Application/       Inventory Market Player Presentation Replay Season Settlement
    Catalog/           Skill Squad UI Catalog Effects
    Domain/
    Policy/
    Presentation/
    State/
    UI/
  Shared/              도메인이 없는 공통
    Common/            CoreSchema DeterministicRandom FixedPointMath ProjectReadiness ValidationResult
    Networking/        GameRequestBridge*
    Persistence/       코덱 UoW DBManager SaveCoordinator DomainRegistry
    Storage/           공유 저장 포트
    UIShell/
      Screen/          UIScreenCoordinator UIScreenState UIPresentationEventBus 알림·토스트 기능 라우팅
      Widgets/         벤더드 위젯 킷 (프로젝트 도메인 참조 금지 — Asset_Management_Guide.md §7)
      Bindings/        생성된 뷰 바인딩
  Settings/            클라이언트 표시·오디오 설정
  Help/                규칙 도감 화면
  Data/                CSV + .userdataset + .localedataset
  Models/              .model
  Testing/             fixture 러너
```

| 레이어 서브폴더 | 책임 | 의존 방향 |
|---|---|---|
| `Application/` | 한 사용자 요청의 순서·권한·UoW 경계 | Domain, Policy, Catalog, Storage, Aggregate |
| `Domain/` | 디코딩된 상태의 순수 판정·전이 | Policy, Catalog, Repository, 더 작은 Domain |
| `Policy/` | 교체 가능한 계산·판정 전략 | Catalog, Repository, Util |
| `Catalog/` | typed UserDataSet 원자 로드·검증·방어적 조회 | Repository, Loader, Codec, Registry |
| `Presentation/` | 내부 상태 → 최소 공개 DTO | Catalog, Repository, Domain, 동급 Presentation |
| `State/` | 플레이어 aggregate Component와 그 Support | 자기 payload, Domain, Policy, Catalog |
| `UI/` | 그 도메인 화면의 ClientOnly Controller | Bridge, Presentation, UIShell, Catalog |

규칙:

- **파일이 5개 이하인 도메인은 평면 허용.** 6개 이상이면 레이어 서브폴더를 만듭니다.
- **`{Domain}/UI/`가 그 도메인 화면의 유일한 위치입니다.** 최상위 `UI/`는 도메인이 없는 셸 화면만 둡니다.
- `Scripts/`, `Misc/`, `Temp/`, `New/` 같은 포괄 폴더는 만들지 않습니다. `Shared/Common/`은 이 금지의 예외가 아니라 "최상위 포괄 폴더 금지"의 적용 결과입니다.
- 폴더를 옮기면 `.mlua`와 `.codeblock`을 **쌍으로** `git mv` 하고, `tools/msw/class_roles.csv`의 `owner` 열을 `node tools/msw/builders/generate_class_roles.cjs --sync`로 갱신합니다. 불일치 시 게이트가 `ROLE_OWNER_STALE`로 실패합니다.
- `audit_release.cjs`의 `facadeLowerLayerRules`는 **파일 경로 문자열로 매칭**합니다. 해당 폴더를 옮기면 같은 커밋에서 그 경로도 갱신해야 규칙이 조용히 무력화되지 않습니다.

## 현재 주요 진입점

| 작업 | 먼저 볼 파일 |
|---|---|
| 클라이언트→서버 요청 | `Shared/Networking/GameRequestBridgeComponent.mlua` + `GameRequestBridge*Logic.mlua` |
| 시설·생애주기 use case | `Facility/Application/FacilityJobApplicationLogic.mlua` |
| 성장·스킬 선택 use case | `Facility/Application/GrowthApplicationLogic.mlua`, `Skill/Application/SkillEquipmentApplicationLogic.mlua` |
| Alliance·Season use case | `Endgame/EndgameApplicationLogic.mlua`, `Season/Application/CommerceApplicationLogic.mlua` |
| 수동·자동 탐험 use case | `Exploration/Application/ManualExplorationApplicationLogic.mlua`, `Exploration/Auto/AutoExplorationLogic.mlua` |
| 개인 저장 | `Shared/Persistence/PlayerDBManagerComponent.mlua`, `PlayerSaveCoordinatorComponent.mlua` |
| 저장 도메인 매핑 | `Shared/Persistence/PersistenceDomainRegistryLogic.mlua` + `Data/Catalogs/PersistenceDomainData.csv` |
| 정적 데이터 | `Catalog/MasterDataRepositoryLogic.mlua`, `Data/Catalogs/*.csv` |
| 에셋 교체 | `Data/Catalogs/PresentationAssetData.csv`, `Presentation/Catalog/PresentationAssetCatalogLogic.mlua` |
| 화면 전환 | `Shared/UIShell/Screen/UIScreenCoordinatorLogic.mlua`, `Screen/UIScreenStateLogic.mlua` |
| 전투 리플레이 View | `UI/ExpeditionPresentationUILogic.mlua` |
| 리플레이 시간축 | `Replay/CombatReplayDirectorLogic.mlua` |
| 서버 전투 | `Combat/HeadlessCombatLogic.mlua` |
| 결정론 회귀 fixture | `Combat/CombatDeterminismFixtureLogic.mlua`, `Testing/TestingFixtureRunnerLogic.mlua` |

## 파일 크기 기준

**정본은 게이트의 역할별 예산입니다** — `audit_release.cjs`의 `classBudgets`가 `tools/msw/class_roles.csv`의 선언 역할로 판정하고, 초과하면 `CLASS_LINE_BUDGET` / `CLASS_METHOD_BUDGET`으로 **실패**합니다. 예산은 UI 900/80, Application 750/45, Domain 600/35, Policy 750/65, Catalog 850/45, Presentation 450/35처럼 역할마다 다릅니다.

메서드 단위 예산은 별도로 `METHOD_LINE_BUDGET`이 추적합니다(현재 경고, 80줄 초과 건수를 기준선 대비 감소로 관리).

새 예외를 `classBudgetOverrides`에 추가해 감사를 피하지 않습니다. 예산을 넘으면 책임을 leaf Policy/Presenter/Domain으로 먼저 분리합니다. 줄 수만으로 분리하지도 않습니다 — 다음 중 하나가 참일 때 경계를 나눕니다.

1. 서로 다른 실행 공간(ServerOnly/ClientOnly)을 한 클래스가 동시에 조정한다.
2. UI, 도메인 규칙, 저장 구현 중 둘 이상을 직접 소유한다.
3. 변경 이유가 서로 다른 메서드 집합이 독립된 상태를 가진다.
4. 하위 모듈이 상위 UI·Gateway를 역참조한다.
5. 동일 도메인 변경이 매번 여러 무관한 파일을 함께 수정하게 만든다.

분리를 보류했다면 근거와 대체 완화책을 [`Docs/Architecture_Audit_Report.md`](../../Docs/Architecture_Audit_Report.md)에 남깁니다.

## 변경 후 필수 확인

정적 감사 통과는 **컴파일 성공을 의미하지 않습니다.** `audit_release.cjs`는 mLua를 파싱하지 않고 텍스트로 스캔하므로 시그니처·반환형 불일치와 애노테이션 유실을 검출하지 못합니다. 아래 6개를 모두 통과해야 "완료"입니다.

1. `node tools/msw/audit_release.cjs` → `ok=true`, `failures: []`
2. 사용자 스크립트 의존 순환 0개, `_DataStorageService` 접근이 Persistence 계층에만 존재, UI Controller가 Domain Component를 직접 호출하지 않음, 새 RUID가 mLua에 하드코딩되지 않음 (모두 1번이 판정)
3. Maker Stop → Refresh Workspace
4. **Build Error 0** — 작업 전/후 개수를 숫자로 기록합니다
5. Play → **Runtime Error 0** + `ProjectReady`
6. **변경 모듈의 positive log(READY 마커) 확인** — 4번만으로는 부족합니다. `@Logic` 애노테이션이 유실되어도 컴파일은 통과하고 게이트도 초록이지만 싱글턴이 등록되지 않아 `_LogicName`이 런타임 `nil`이 됩니다. 이 유형은 READY 마커 부재로만 드러납니다.

`.mlua`는 **부분 편집만** 합니다. 파일 전체 재작성은 1행 애노테이션과 개행 규약을 유실시킬 수 있고, 그 사고는 위 1~5를 전부 통과합니다. 사고가 났으면 `git checkout HEAD -- <파일>`로 되돌린 뒤 부분 편집으로 재작업합니다.

`.codeblock`은 Maker가 생성·등록하는 산출물입니다. 직접 만들거나 편집하거나 삭제하지 않습니다. 내용을 바꾸지 않는 **`.mlua`와의 쌍 `git mv`만 예외로 허용**합니다.

세부 감사 결과·최신 실측·미결 항목은 [`Docs/Architecture_Audit_Report.md`](../../Docs/Architecture_Audit_Report.md), 구조 규칙과 금지 사항은 [`Docs/Architecture_Guide.md`](../../Docs/Architecture_Guide.md) §4·§9, 배포·완료 판정 절차는 [`Docs/Operations/Release_Runbook.md`](../../Docs/Operations/Release_Runbook.md)를 참고합니다. 종결된 개선 계획서는 [`Archive/README.md`](../../Archive/README.md)에 목록이 있습니다.
