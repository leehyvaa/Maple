# 핵심 아키텍처·정합성 검토 — 2026-09-11

## 범위와 판정

- 작업 브랜치: `feature/ui2`. 시작 HEAD: `0817cb54`. 시작 작업 트리는 깨끗했다.
- 538개 mLua 스크립트 전역 정적 검사와 기존 회귀 검사를 실행하고, 저장/재화/요청 경계, 성장/편성/정산, 전투/탐험, 리그/챔피언십의 고위험 경로를 실제 코드로 검토했다. 모든 코드 행과 모든 운영 시나리오를 검증했다는 뜻은 아니다.
- UI 최적화, 이름/길이만을 위한 리팩터링, 상속 구조 증설, 밸런스 데이터 수정은 하지 않았다. 공개 mLua 선언과 `.codeblock`, `.ui`, `.model`, `.map`은 변경하지 않았다.
- 기존 Unit of Work, 저장 격리, 캐시 복사, 결정적 난수 구조를 재사용했다. 확실한 결함 없이 새 추상화나 성능 패치를 만들지 않았다.
- Git 커밋·스테이징·푸시는 하지 않는다. 변경은 작업 트리에 남긴다.

**총평:** 역할 분리와 트랜잭션 기반은 이미 갖춰져 있다. 그러나 애플리케이션 경로가 기존 저장 계약을 빠뜨리거나, 공통 데이터 형식의 메타데이터/희소 배열을 잘못 다루는 결함이 있었다. 아키텍처 전체를 다시 설계하기보다 이 경계를 바로잡는 편이 이득이 분명하다. 기존 릴리스 게이트 위반은 별도 부채이며, 이번 작업으로 프로젝트 전체가 릴리스 가능해졌다고 판정하지 않는다.

## 수정한 게임 코드

| 위치 | 수정 전 확인한 문제 | 수정 |
|---|---|---|
| `League/Application/LeagueApplicationLogic.mlua:RechargeTicket` | 같은 action ID의 차감은 중복 방지되지만 진행권은 다시 증가했다. 진행권만 dirty 처리되어 `Resources`의 차감/영수증은 같은 거래로 저장되지 않았다. 저장 실패를 주입해도 성공했다. | `League`+`Resources`를 기존 UoW에 참여시켜 원자 저장 후 응답한다. 영수증을 한도 검사보다 먼저 확인하여 재요청을 추가 지급/차감 없는 성공으로 처리한다. 실패 시 두 payload/cache를 복원한다. |
| `League/State/PlayerLeagueComponent.mlua:PushSeasonHistory` | `S10`이 `S2`보다 앞서는 문자열 정렬로 최신 시즌이 제거되고 오래된 기록이 남았다. | 시즌 번호의 숫자 순서로 최근 6개를 보존한다. |
| `Facility/Application/GrowthApplicationLogic.mlua:ResolveSkillChoice` | 교체 스킬의 숙련도 환급 지급이 실패해도 캐릭터 스킬 교체와 처리 영수증을 저장했다. | 환급 실패 시 기존 Characters+Inventory UoW를 롤백하고 실제 지급 오류를 반환한다. |
| `Squad/SquadDataComponent.mlua:SetSquad` | `C1, nil, C3` 같은 입력이 Lua 길이 검사와 `ipairs` 사이를 통과해 유효하지 않은 정규 편성이 저장될 수 있었다. | 기존 `ValidateRegularMemberIds`를 저장 전에 적용한다. 정상 배열의 중복 대원 오류 코드는 유지한다. |
| `Facility/Application/ScoutPreferenceApplicationLogic.mlua:SetScoutPreference` | `EnsureLifecycle`이 먼저 게시한 지연 정규화 변경이, 거절된 선호도 요청 뒤에도 남거나 성공한 무변경 요청에서 저장되지 않았다. | UoW의 실제 변경 항목을 기준으로 성공 시 저장하고 실패 시 복원한다. |
| `Combat/Domain/HeadlessCombatEffectLogic.mlua:ApplyEffect` | 전투 충돌 판정은 장비의 2칸 이상 사거리를 허용하지만 효과 적용은 적과 정확히 1칸인 경우만 허용했다. 실제 2칸 DAMAGE 적용이 누락됐다. | 장비 `rangeCells` 밖의 적만 거부한다. 1칸 사거리의 범위 밖 공격은 계속 차단한다. |
| `Exploration/State/PlayerRunStateClientProjectionSupportLogic.mlua:ProjectClientEnvironment` | 살아 있는 숨겨진 보스의 `hpPercent`가 숫자가 아니라 boolean `false`였다. | 저장된 hp/maxHp에서 0–100 정수 백분율을 계산한다. 절대 HP를 공개하는 변경은 하지 않았다. |
| `Champions/Domain/ChampionsSimulationDomainLogic.mlua:BuildChampionshipRawReplay` | 실제 Maker 진단이 `pairs(number)` 예외로 중단됐다. 파티 맵의 숫자 `schemaVersion`을 파티 테이블처럼 순회했다. | 스키마 메타데이터는 그대로 보존하고 실제 파티만 순회한다. `lastCombatReplay` 중복 복사 방지와 detached copy 계약은 유지한다. |

경로의 기준 디렉터리는 `RootDesk/MyDesk`이다. 리그의 비용/상한/일일 횟수 데이터는 바꾸지 않았다. 테스트의 비용과 한도는 격리된 카탈로그 대역 값이다.

저장 오류에서 보장하는 것은 기존 UoW에 따른 메모리 복원과 공용 저장 계층의 후속 요청 차단이다. 실제 저장소가 응답을 잃은 경우까지 저장 자체가 취소됐다고 단정하지 않는다. `ATOMIC_COMMIT_UNCERTAIN` 격리 정책은 그대로 따른다.

## 회귀 테스트와 테스트 환경

새 테스트는 아래 5개 파일의 14개 테스트다. 실제 mLua 메서드 본문을 실행하며 엔진 IO/카탈로그 또는 호출 경계만 대역으로 바꾼다. 일부 애플리케이션 테스트는 의존성 실패 처리에 초점을 맞춘 대역 테스트이며 운영 저장소 장애 시험을 대체하지 않는다.

| 테스트 | 개수 | 핵심 증거 |
|---|---:|---|
| `tools/msw/tests/league/league_transaction_review.py` | 7 | 수정 전 6개 실패/1개 통과. 중복 충전, 한도 후 재요청, 저장 실패/복원/재시도, 저장 후 재로드, 로드 미완료, 재화 부족, 시즌 1–12 기록 보존. 수정 후 모두 통과. |
| `tools/msw/tests/lifecycle/growth_settlement_review_regression.py` | 4 | 환급 실패, 희소 편성, 중복 대원 오류 유지, 거절된 스카우트 선호도 요청의 payload 복원. |
| `tools/msw/tests/exploration/gameplay_domain_review_combat_range_regression.py` | 1 | 실제 collider가 허용한 2칸 효과는 적용되고, 사거리를 1로 낮추면 같은 적에게 적용되지 않는다. |
| `tools/msw/tests/exploration/gameplay_domain_review_exploration_projection_regression.py` | 1 | 살아 있는 숨겨진 보스 hp=250/maxHp=1000의 DTO는 boolean이 아닌 숫자 25다. |
| `tools/msw/tests/league/champions_replay_review_regression.py` | 1 | 수정 전 Maker와 같은 `pairs(number)` 예외를 재현했다. 수정 후 맵 버전·파티 복사 격리·단일 전투 리플레이 보존을 검증한다. |

`tools/msw/tests/run_architecture_review.cjs`에 새 테스트들을 등록했다.

기존 `tools/msw/optimization_regression.py`의 호스트 로더는 엔진이 제공하는 `_T`를 만들지 않아 실제 `OnEndPlay` 실행에서 거짓 실패했다. 로더에 스크립트별 `_T`를 제공하고 snapshot 캐시 정리 assertion을 추가했다. 기존 assertion을 제거하거나 UI 런타임을 바꾸지 않았다. 해당 26개 테스트는 수정 후 통과했다.

## 유지한 구조와 최적화 판단

- **조합 중심의 역할 분리:** Bridge의 인증/요청 처리, Application의 유스케이스와 저장 범위, Domain/Policy의 규칙, Catalog의 데이터 소유라는 방향은 유지했다. 클래스 수나 상속 깊이만으로 품질을 판정하지 않았다.
- **저장 및 정산:** 공용 UoW의 소유자 검증, payload snapshot/복원, dirty generation, 불확실한 저장 결과 격리, 정산의 동결 cargo와 중복 처리 방지를 다시 만들지 않았다. 올바른 소유 경로에서 이 기능을 사용하는 것이 수정의 중심이다.
- **데이터 복사와 캐시:** detached projection, working copy, 카탈로그/리플레이 캐시와 대형 리플레이 중복 제외는 보존했다. 챔피언십 수정도 복사를 두 배로 늘리는 우회가 아니다.
- **게임 규칙:** 결정적 PRNG와 안정적 동률 정렬, 수동/자동 약탈 후 패배 적용 순서, 기존 부상 기준 은퇴 판정, 은퇴자/교관 충성도 제거는 변경하지 않았다. 원거리 효과 누락 수정은 해당 전투 결과를 바꿀 수 있으나 난수 알고리즘과 밸런스 데이터를 바꾸는 패치는 아니다.
- **성능:** 이번 수정에 근거 없는 속도 향상 수치를 붙이지 않는다. 기존 계측과 경고 기준은 유지하며, UI 최적화나 크기 예산을 맞추기 위한 기계적 분할은 하지 않았다.

## 기존 부채와 남은 확인 범위

1. 수정 전 호스트 집계는 14개 suite 중 12개 통과였다. 실패는 위 호스트 `_T` 누락과 `BOUNDARY_BACK_REFERENCE:ExpeditionMaintenanceGridPresenterLogic->ExpeditionMaintenanceUILogic`였다. UI 의존성 역참조는 이번에 구조를 임의 재편하지 않았다.
2. 수정 전 `audit_release.cjs`는 578개 위반을 반환했다. 지역화/표현 문구, 클래스·메서드·의존성 예산, UI 예산, 마스터 파일 hash와 기존 전투 회귀 등의 혼합 결과다. 이는 곧바로 런타임 버그 578개라는 뜻이 아니다. 임계값·허용목록·골든 결과를 수정해 통과시키지 않았다.
3. Maker 재실행 중 기존 `UIAssets/Currency/energy-icon.sprite`, `dimension-crystal-icon.sprite`에서 `ContentProto.Json.Id` 등록 오류가 관측됐다. 두 파일은 수정하지 않았다. 올바른 리소스 정의를 확인하지 않은 채 ID를 임의 생성/삽입하지 않는다. 원본 오류 로그는 지우기 전에 보존했다.
4. `ManualExplorationEnvironmentDomainLogic:CheckCollapseIdleForcedRelocation`의 강제 이동 후 처리와 GDD 부록 10의 일반 도착/조우 규칙 사이에는 추가 통합 확인이 필요하다. 단일 함수는 `AfterPartyRelocated`만 호출한다. 수동·NPC·자동 스케줄러 전체에서 정지/조우 결과를 전파해야 하므로 단순히 조우 함수를 호출하고 반환값을 버리는 수정은 하지 않았다. 이번 검토에서 끝까지의 통합 재현/수정 검증은 하지 않았다.
5. GDD 부록 10의 모든 소대 전투를 공용 엔진으로 처리한다는 서술과, 비플레이어 간 `NPC_PROXY` 처리를 명시적으로 고정한 `tools/msw/rival_symmetry_ai_regression.cjs`가 충돌한다. 기존 테스트와 실제 구현을 무시하고 전투 판정/비용을 일괄 변경하지 않았다.

## 실행 명령과 증거

```powershell
node tools/msw/tests/run_architecture_review.cjs --lua-deps .builder-work/ui-review-deps
node tools/msw/audit_release.cjs
git diff --check
git status --short --branch
git rev-parse HEAD
```

`.builder-work`는 로컬 실행 증거이며 Git에 추가하지 않는다.

- 호스트: `audit-0911-host-before.log`, `audit-0911-host-final.log`.
- 릴리스: `audit-0911-release-before.json`, `audit-0911-release-after.json`.
- Maker: `full-review-maker-audit-0911-*.json`. 시작 상태/빌드, stop-refresh-play, 문맥 조회, 실행 요청과 실제 로그를 각각 보존했다.
- 최종 변경 후 Maker 빌드: 오류 0, 경고 15. 실행 요청의 `status=ok`를 진단 완료로 간주하지 않으며 최종 suite 결과는 실제 로그로 별도 확인한다.

### 최종 검증 결과

| 구분 | 실제 결과 |
|---|---|
| 추가한 회귀 테스트 | 14/14 통과 |
| 호스트 집계 | 19개 suite 중 18개 통과. 남은 실패 1개는 수정 전에도 있던 UI `BOUNDARY_BACK_REFERENCE`. 집계 exit 1을 PASS로 표기하지 않는다. |
| 릴리스 정적 감사 | 수정 전/후 모두 578개 위반, exit 1. 새 위반 종류를 없애려는 허용목록 변경은 없다. 기존 Champions/Squad 클래스 길이 측정치와 tuning candidate 수가 바뀌었으며, 해당 기준 자체는 바꾸지 않았다. |
| Maker 빌드 | 오류 0, 경고 15 |
| Maker 기능 진단 | `DE-TEST DOMAIN_FIXTURE_FUNCTIONAL_OK cases=228 failed=0` |
| Maker 최종 suite | `status=WARN functional=PASS auto=PASS determinism=PASS champions=PASS autoPerformance=WARN championsPerformance=PASS` |
| 자동 탐험 성능 | 합성 12개 표본, worstRunMs=468, worstSeed=6, worstLayoutMs=9, sumMs=4095, runOk=true, replayMatch=true. 기존 경고 기준 240ms 초과. |

자동 탐험의 80ms 기준점은 기존 2026-07-29 기록이며 이번 수정 직전 같은 조건의 측정치가 아니다. 따라서 468ms를 이번 변경의 성능 회귀나 개선이라고 단정하지 않는다. 원인별 비용과 실제 동시 부하를 측정하지 않은 상태에서 캐시/스케줄러를 추측으로 교체하지 않았다.

Maker 최종 원본 로그는 `full-review-maker-audit-0911-final-suite-result.json`에 보존했다. 게임의 내장 진단은 위 결과까지 완료했다. 그 뒤 검토용 MakerScript 래퍼가 반환 테이블 전체를 `JSONEncode`하려다 `LuaTableToJsonType.UnknownType` 오류를 1건 냈다. 이 오류를 게임 기능 실패나 정상 종료로 바꾸어 해석하지 않는다. 검토용 래퍼는 스칼라 문자열 출력으로 고쳤으며, 이미 존재하는 내장 `SUITE_RESULT`를 최종 증거로 사용한다. 이 출력 수정만을 확인하려고 전체 진단을 다시 실행하지는 않았다.

리그 저장 경계와 시즌 기록 보존 계약은 `Docs/Architecture_Guide.md`와 `Docs/GDD_Appendices/11_Social_Endgame_Details.md`에도 반영했다. 다른 수정은 기존 문서의 규칙을 복구하는 것이므로 기획 규칙을 새로 만들지 않았다.
