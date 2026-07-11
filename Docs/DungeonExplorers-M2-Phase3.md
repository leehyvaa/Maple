# DungeonExplorers M2 — Phase 3 확장 저장·스키마·패키지·테스트 기반

상위 원본: `Docs/DungeonExplorers-M2-GDD.md` Phase 3  
선행 Gate: Phase 2의 실제 다중 사용자·Private Release·Credit·WorldConfig 검증은 미완료다. 따라서 새 stable key는 아직 실제 DataStorage load/save 목록에 연결하지 않는다.

## 공식 패키지 평가

| Package | 결정 | 이유와 보강 방향 |
|---|---|---|
| PlayerData | 비채택 | 자체 `PlayerDBManager`와 loading/ban/admin 흐름이 현재 5-key manager와 충돌한다. README의 dirty 기반 주기 저장 개념만 참고하고 현재 generation snapshot 계약을 유지한다. |
| Inventory | 비채택 | GUID·잠금·만료·사전 simulation은 유용하지만 장착 권위가 job 중심이다. 본 게임은 같은 계정의 다중 캐릭터별 3슬롯 binding과 Run 잠금이 필요하므로 독립 도메인으로 구현한다. |
| Resource | 조건부 비채택 | UTC 충전 필드는 요구와 맞지만 기존 `PlayerResourceComponent`, operation ID, 정산 saga와 충돌한다. 데이터 필드만 참고하고 자동 영속 package는 설치하지 않는다. |
| DropTableResolver | core 비채택 | DataSet group/weight 구조와 simulation은 참고한다. float probability/epsilon과 기본 random 경로는 deterministic integer PRNG 요구를 만족하지 않으므로 custom ServerOnly resolver를 사용한다. |

패키지는 설치하지 않았으며 UUID, UIGroup, DefaultPlayer Component 충돌을 만들지 않았다.

## 구현 체크리스트

- ✅ package별 README와 충돌표
- ✅ stable key catalog와 migration framework — 기존 5-key 계정을 8-key로 원자 보강하고 재접속 복구 확인
- ✅ 공통 integer/boolean/enum/ID/reference validator
- ✅ deterministic integer PRNG와 stable sort
- ✅ pure TestRunner와 golden signature
- ✅ 실제 새 stable key load/save와 M1 save migration
- ✅ partial success/dirty generation 통합 회귀
- ✅ save payload size/Credit 예산표
- ⬜ Private Release migration

## 예상 stable key

- 기존 유지: `PlayerCore`, `Characters`, `Squads`, `ActiveRun`, `Resources`
- Phase 2 Gate 뒤 추가: `Inventory`, `PendingJobs`, `RunHistory`
- `Settlement:<runId>`는 장기 보존 key가 아니라 정산 saga가 실제로 필요할 때만 bounded 정책과 함께 도입한다.

## Payload/Credit 예산

| Key | 현재/목표 byte | 설계 Credit 구간 |
|---|---:|---:|
| PlayerCore | 현재 82 / 목표 ≤4,000 | 1 |
| Characters | 현재 530 / 목표 ≤4,000 | 1 |
| Squads | 현재 239 / 목표 ≤4,000 | 1 |
| Resources | 현재 724 / 목표 ≤4,000 | 1 |
| ActiveRun | 현재 551 / 우선 ≤4,000, hard design <50,000 | 1 우선 |
| Inventory | 미연결 / domain별 ≤4,000 우선 | 1 우선 |
| PendingJobs | 미연결 / ≤4,000 | 1 |
| RunHistory | 미연결 / bounded ≤4,000 우선 | 1 우선 |

현재 5-key 합계는 2,126 bytes다. 실제 Credit은 요청·FunctionGroup 기준이 함께 적용되므로 Private Release/Creator Center 관측 전에는 추정치를 실측값으로 표기하지 않는다.

## 자동 검증 결과

- 2026-07-11 Maker build/runtime Error 0
- golden: `migration=1>2>3`, invalid reference blocked, sort `ACB`
- deterministic RNG: `10:89:40`, final state `1647179239`; 같은 seed 재실행 일치
- schema snapshot: candidate key 8개, future schema version 거절
- screenshot: `Archive/Verification/M2-2026-07-11/Phase3/01-Phase3-Foundation.png`
- 로컬 이미지 뷰어 ACL 오류로 픽셀 육안 검사는 수행하지 못했다.
## 자동 검증 증거

- `M2-PH3 PURE_TESTS_OK migration=1>2>3 invalidRow=blocked sort=ACB ...`
- 동일 seed에서 RNG signature와 final state가 동일해야 한다.
- Maker refresh/build/play/runtime/screenshot/stop 결과를 검증 후 기록한다.

## 8-key 영속 통합 결과

- M1 기존 계정: romKeys=5, ddedKeys=3, 	argetKeys=8`r
- 재접속: migratedKeys=0`r
- 8-key save: ytes=2514, successKeys=8, dirty=false`r
- 신규 payload: Inventory:182, PendingJobs:125, RunHistory:81 bytes
- screenshot: Archive/Verification/M2-2026-07-11/Phase3/02-Phase3-8Key-Migration.png`r
- 첫 시도에서 MSW 빈 table JSON type 오류를 확인해 모든 빈 컬렉션에 schema marker를 넣었다.
