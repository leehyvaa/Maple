# 기본 공격 투사체 적용·검증 — 2026-09-22

## 적용 범위

아바타 기본 공격에 검격/마법탄을 연결했다. 일반 몬스터 몸통 기본 공격, 고유 스킬, 몬스터 스킬은 기존 연출을 사용한다. 피해식·사거리·서버 명중 tick·난수·cue 수·시뮬레이션 버전은 변경하지 않았다. 변경은 행동별 선택 메타데이터와 클라이언트 연출이다.

- 서버: `HeadlessCombatActionLogic`, `HeadlessCombatEffectLogic`.
- 화면: `PlacementCombatPresenterLogic`의 기존 독립 이펙트·타격 FIFO 확장.
- 문서: `Docs/plan/Combat_Projectile_Design.md`, `Docs/Architecture_Guide.md`, 데이터 폴더 `ASSET_EDIT_HERE.md` 갱신. GDD·StateMachine 문서에서는 이번 변경과 충돌하는 구현 서술을 찾지 못했다.

## 리소스

공식 MSW 리소스 검색 및 상세 조회로 Energy Bolt ball 3프레임 / hit 7프레임, Power Strike effect 6프레임 / hit 2프레임을 확인했다. Maker 클라이언트 `LoadAnimationClipAndWait`에서 아래 네 클립 모두 `loaded=true`였다.

| 사용처 | RUID |
|---|---|
| 마법탄 | `d393500fd23f4537a2dd1f65089fc4a1` |
| 마법 타격 | `6beb8d728a7d4cca92eb7f4d2d9c45f9` |
| 검격 | `522793cef4ff4b79bdf73b9eda9386f8` |
| 검 타격 | `dad03b3a528348bf98295b01edd621a4` |

원본 연결은 기존 `SkillSourceAnimationData.csv`의 에너지 볼트 ball/hit와 파워 스트라이크 effect/hit 행으로 교차 확인했다. 아바타 몸체는 기존 SPAWN의 `swingO1`/`heal`을 `AvatarMotionPresenterLogic`으로 재생한다.

## 실행 검증

Maker MCP stop → clear_logs → refresh → build logs → play → execute_script → runtime/build logs로 최종 확인했다. 최종 빌드 오류 0개, 경고 42개. 최종 검증 세션의 런타임 Error 로그 0개.

1. 실제 서버 전투: readiness 시나리오에 검 2칸/스태프 3·4칸 프로필을 적용해 같은 seed를 두 번 실행했다. cue 전체 동일, `signature=PARTY:25:8:3:0:48:5`, dropped 0, budgetOk true였다. 변경 전 전체 전투와의 실행 비교가 아니라 변경 후 결정성 검사다.
2. 실제 생성 replay를 `Navigate("START_AUTO_BATTLE_REPLAY", payload)`로 재생했다. `C02:basic:16`의 0.05초 발사, `C03:basic:22`의 0.1초 발사와 피해→사망→END 재생을 확인했다.
3. 별도 표시용 fixture도 같은 Navigate 경로로 진입했다. 검격의 길이 배율 `(1.987, 0.600)`, 방향 `-3.931°` 및 두 칸을 연결하는 화면을 확인했다. 정지 동안 elapsed `0.016836300492287`, HP 500을 유지했고 재개 후 HP 480을 적용했다.
4. 표시용 fixture의 마법탄 비행 시간을 2초로 두어 관찰했다. 실제 밸런스 속도는 수정하지 않았다. 정지 전후 elapsed `0.60917319916189`, HP 480이 동일했다. 2배속 재개 후 `ARRIVE tick=61`, HP 450, `DE-OUTRO COMPLETE`, `active=false effects=0 jobs=true`를 확인했다.
5. 최종 수정본을 다시 refresh/play한 뒤 같은 Navigate fixture에서 마법탄 발사 중 Skip을 호출했다. `REPLAY_SKIP_APPLIED damage=1 death=0 end=1`, `DE-OUTRO COMPLETE`, `DE-BASIC SKIP_RUNTIME applied=true`를 확인했고 런타임 오류는 없었다. 검증 종료 후 Maker는 원래의 편집 모드로 돌려놓았다.

## 자동 검사

- `basic_attack_projectile_regression.py`: **8개 통과**. 동일 시전자 중첩 발사 식별, 일시정지, 서버 결과 이전 피해 미적용, 검격 피해/사망/END FIFO, MISS·빈 도착, skip, 미도착 탄 종료, 행동 snapshot 분리와 시전자 사망 뒤 도착, 파생 고유 스킬의 기본 공격 ID 제외를 검사한다.
- `combat_impact_timing_regression.py`: **4개 통과**.
- `combat_effect_lifetime_regression.py`: **7개 통과**.
- `git diff --check`: 통과.

전체 테스트 묶음 통과로 보고하지 않는다. 다음 확장 검사는 실패했으며, 변경 파일의 읽기를 `git show HEAD:<path>` 원본으로 대체해 **변경 전에도 같은 실패**를 재현했다. 이번 기능으로 인한 회귀가 아니다.

| 기존 검사 | 동일하게 재현된 실패 |
|---|---|
| `combat_death_presentation_regression.py` | 5개 오류: fixture에 `ReleasePassiveEffects` 없음 |
| `gameplay_domain_review_combat_range_regression.py` | 6개 오류: fixture에 `_MonsterSkillCombatLogic` 없음 |
| `audit_avatar_motion_contract.cjs` | 기존 replay dispatcher/appearance-ready 계약에 대한 4개 실패 |

## 남은 확장

두 외형 매핑은 `BasicAttackVisual()`에 모았다. 범용 데이터 카탈로그 분리, 무기별 화살/총탄, 고유·몬스터 스킬별 투사체는 후속 범위다. 아래 가시성 후속 수정에서는 화면 비행에만 최소 시간을 적용했으며 서버 명중은 늦추지 않는다.

## 후속 수정 — 짧은 기본 공격 탄의 가시성

- 원인: 서버 기본 속도 1400과 50ms tick에서는 가까운 대상까지 1~3틱만 걸린다. 1틱 재현에서 발사 후 약 3프레임 만에 결과 cue가 탄을 제거했다.
- 수정: 화면 비행을 `max(0.25초, 서버 비행 시간)`으로 보장한다. `confirmed`와 `ready`를 분리해 서버 결과가 먼저 와도 화면 도착까지 피해·사망 FIFO를 유지한다. 마지막 확정 탄은 END에도 끝까지 이동하고 미확정 탄은 취소한다. 마법탄 크기는 0.75→1배, 발사 방향 FlipX를 적용한다.
- 동일한 1틱 Navigate 재현: `duration=0.25`, 이동 관찰 10프레임, `moved=true`, 확정 후 대기 중 HP 500, 도착 후 HP 470. 관측 프레임 수는 Maker 실행 속도에 따라 달라진다.
- 실제 `EquipmentCatalogLogic:BuildInventoryItem`의 검·나무 스태프·고목나무 스태프 보너스와 외형으로 서버 fixture 전투를 생성했다. 기본 탄 `C02:basic:22`의 서버 비행은 1틱이었고, 생성된 replay를 Navigate로 재생하면 화면 비행 0.25초·이동 9프레임·`confirmed=true ready=true` 뒤 표적 HP 0을 반영했다. 사용자 저장 장비는 변경하지 않았다.
- 일시정지 동안 elapsed·위치·HP 500 유지, 2배속 재개 후 HP 470·탄 제거를 확인했다. 비행 중 Skip은 최종 HP 450과 탄 제거를 확인했다.
- 회귀 검사: 기본 공격 투사체 10개(빠른 치명타→사망→END 대기와 빈 도착·Skip 보강), 충돌 표시 4개, 이펙트 수명 7개, 총 21개 통과. Maker 빌드 오류 0개·기존 경고 42개. 최종 런타임 검증 로그 오류 0개. 앞선 일시정지 검증용 스크립트가 전투 종료 후 제거된 `Units.M01`을 조회한 오류는 대상 레코드 참조를 미리 보관하도록 검증 스크립트를 고친 뒤 재검증했다.

## 후속 수정 — 스태프 모션 종료와 발사 동기화

- 재현: 같은 `heal` 기본 공격에서 탄은 모션 경과 0.068초에 이미 생성되고 0.304초에 도착했으나, 모션 종료는 0.839초였다. 시전 완료 시점에는 탄이 사라져 있어 다음 발사를 기다리는 것처럼 보이는 시간 불일치였다.
- 수정: `WINDUP`에서 작업을 예약하고 해당 `basicAttackId`의 작업을 현재/예약 모션에 연결한다. 서버 발사 cue와 네이티브 Onetime 종료가 모두 갖춰지면 `ReleaseBasicMotion`→`StartBasicFlight`로 즉시 한 번 발사한다. 모션 대기는 비행 elapsed에 포함하지 않는다. 기존 0.25초 최소 비행과 서버 확정 결과 대기 정책은 유지한다. 서버 계산은 수정하지 않았다.
- 복구: 모션이 교체되거나 시전자가 사망한 경우에도 확정 결과가 막히지 않게 발사를 해제한다. 종료 신호가 없으면 기존 모션 watchdog을 따른다. Pause 동안은 발사를 보류하고 Skip·취소 완료 작업은 재발사하지 않는다.
- Maker Navigate 동일 fixture: 모션 0.828초에 native 종료와 탄 생성이 함께 관측됐고, 비행 0.251초 후 HP 500→470이 적용됐다. 모션 종료 전에 탄이 생성되지 않았다.
- 연속 두 발 fixture: 정지 중 `held=true launched=false hp=500`; 2배속 재개 후 각 작업에서 `released=true`인 발사를 한 번씩 확인했다. 도착 순서에 따라 HP 500→470→440, 종료 시 `active=false`였다.
- 실제 카탈로그 장비 보너스·외형으로 서버에서 생성해 둔 replay도 재생했다. `C02:basic:22` 발사에서 `nativeRelease=true hp=220`, 도착·종료 후 `ready=true hp=0 active=false`였다. 사용자 저장 장비는 변경하지 않았다.
- 발사 전 Skip: `started=false`에서 건너뛰고 `ready=true effect=false hp=470 active=false`를 확인했다.
- 회귀 검사: 기본 공격 15개, 기존 충돌 표시 4개, 이펙트 수명 7개로 총 **26개 통과**. 추가 검사는 서버 결과 선도착, 네이티브 종료 선도착, 중복 신호, 예약 공격별 발사, 일시정지, watchdog, 예약 교체, 시전자 사망, 발사 전 Skip을 다룬다. Maker 빌드 오류 **0개**, 기존 경고 **42개**. 로그를 초기화한 최종 런타임 검증의 Error **0개**. `git diff --check` 통과.
- 기획문서 반영: `Combat_Projectile_Design.md`, `Architecture_Guide.md`, `ASSET_EDIT_HERE.md`의 기본 공격 발사 시점 설명을 갱신했다.
