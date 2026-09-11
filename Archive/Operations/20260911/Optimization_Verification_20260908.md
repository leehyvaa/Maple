> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Architecture_Guide.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 최적화 변경 및 검증 기록 — 2026-09-08

- 작업 브랜치: `feature/optimization-audit`
- 작업 폴더: `C:/DungeonExplorers-opt`
- 기준 커밋: `df9bdf0c734f471cd15c1cb0f9460e24f399fb2d` (`feature/ui`에서 분리)

다른 세션의 원본 작업 폴더와 미커밋 변경을 가져오거나 수정하지 않았다. 게임 규칙·전투 계산·난수 순서·UI 레이아웃은 이번 변경 대상이 아니다. 아래 수치는 **로컬 Lua 시험의 데이터 크기와 호출 횟수**이며, Maker FPS나 실제 로딩 시간의 개선율이 아니다.

## 반영한 네 가지 변경

| 영역 | 변경 | 확인된 범위 |
|---|---|---|
| 챔피언십 리플레이 | party의 중복 `lastCombatReplay` 사본 제외, 반복 필드명 사전 코덱, 값당 32 KiB 이하 원자 분할 저장, 2 MiB 문자열 캐시 | 1,800개 DAMAGE cue 시험 자료의 JSON은 289,970 byte에서 약 230,805~236,202 byte로 감소(관측한 로컬 실행에서 약 18.5~20.4%). 중복 party 사본 제외의 효과는 이 수치에 포함하지 않음 |
| 서버 시작 | `EnsureReady()`에서 전체 QA 시뮬레이션 호출 제거, Maker 명시 QA 진입점 추가 | 일반 readiness 호출 시 fixture 실행 0회, 명시 QA 호출 시 기존 전체 suite 진입 1회. Catalog·registry·basis-points·콘텐츠 검증 실패는 계속 시작을 차단 |
| UI 응답 | 마지막 `REQUEST_RESULT` 바깥 봉투의 JSON 해석 재사용 | 같은 300 KB payload 문자열을 담은 응답을 14개 구독자가 읽을 때 해석 14회 → 1회. 중첩 table의 구독자 간 수정 전파 없음 |
| LiveOps | 변경 revision 방송 + 0.1초 알림 병합 + 30초 복구 재조회 | 변경 없는 정상 상태에서 문서 Get 분당 24회 → 4회(약 83.3% 감소). 최초 로드·운영 변경·재시도 조회는 별도 |

사전 별칭의 배정 순서는 Lua table 순회에 따라 달라질 수 있으므로 압축 byte 수는 실행마다 조금 다르다. 같은 버전의 manifest와 조각을 읽으면 원래 내용을 복원한다. 동일 리플레이의 동시 재저장도 서로 다른 바이트열을 만들 수 있으므로, 리뷰 보완에서는 조각 누락·체크섬 불일치 시 manifest부터 최대 3회 조회하도록 했다. 실제 게임 리플레이와 MSW JSON encoder의 크기는 Maker에서 다시 측정해야 한다.

## 로컬 검증

Python 3.13 + 별도 임시 폴더에 설치한 `lupa==2.8`의 Lua 5.3으로 시험했다. 전역 Python 패키지나 프로젝트 런타임 의존성은 바꾸지 않았다.

```powershell
python tools/msw/optimization_regression.py --lua-deps C:/Users/k05n1/AppData/Local/Temp/de-opt-python
git diff --check
node tools/msw/audit_release.cjs
```

`optimization_regression.py`: 초기 14개, **리뷰 보완 후 17개 시험 PASS**. 실제 `.mlua` 메서드 본문에서 타입·annotation과 지원하는 복합 대입 문법만 변환해 실행하고, JSON·Timer·DataStorage·인스턴스 방송은 시험 대역을 사용한다. Maker 컴파일러나 네이티브 서비스 성공을 대신 증명하지 않는다.

- 리플레이 복원 동등성: `false`, 한글·이모지, 따옴표, 별칭과 같은 원래 키, 숫자 모양 문자열 키.
- 원자 저장 성공/실패·성공 키 누락·모든 BatchGet 페이지·누락/오염 조각·페이지 오류·기존 단일 JSON 호환.
- 19개 조각 상한·UTF-8 경계·key 길이·캐시 용량·덮어쓰기·삭제·진행 중 조회의 뒤늦은 캐시 재등록 방지.
- 다른 사전 별칭을 사용하는 동일 리플레이의 동시 재저장, 다중 조각에서 단일 값으로 교체 중 조회: manifest부터 재조회하여 정상 복원. 지속 누락·오염은 3회 후 실패, 일반 페이지 오류는 추가 재시도 없음.
- 실제 `ResolvePendingRound` 호출 사슬에서 저장 실패 시 `ApplyRound` 0회, 전체 저장 확인 후에만 1회.
- 아카이브에서는 중복 전투 사본을 제외하고 live party의 전투 사본과 나머지 replay 필드는 보존.
- 정상 시작과 명시 QA 분리, 콘텐츠 오류 차단, published 명시 QA 거부.
- UI 봉투 해석 횟수·구독자 분리·교차 응답·잘못된 JSON·종료 정리.
- LiveOps 중복/유실 알림·저장 실패·강제 Reload 완료 대기·최초 로딩 중 readiness 합류·조회 중 종료·다음 세션 재로드·방송 실패 및 CAS 성공 후 발신.
- 진행 중인 백그라운드 조회와 운영 변경을 교차 실행: CAS 이후에도 로컬 적용 전에는 성공을 반환하지 않음. 적용 성공·저장소 실패·대기 중 세션 종료 결과를 각각 확인.

추가·보강한 경합 테스트 4개를 수정 전 `b1e3bda5`의 두 mLua 소스에 적용하면 모두 실패하며, 수정된 소스에서는 전체 17개가 통과한다. 테스트 대역 안의 Lua coroutine으로 네이티브 조회 대기와 별도 호출을 교차 실행했고, 프로젝트 mLua에 coroutine을 추가하지 않았다.

`git diff --check`: PASS.

### 기존 릴리스 게이트와 비교

기준 커밋을 **동일한 Git checkout 방식의 별도 임시 worktree**로 만들고 현재 브랜치와 같은 `audit_release.cjs`를 실행했다. 기준은 실패 287개/경고 36개, 변경 후는 실패 288개/경고 36개다. 새 실패 항목은 아래 한 건이다.

```text
MLUA_CODEBLOCK_PAIR:RootDesk/MyDesk/LiveOps/Infrastructure/LiveOpsRevisionChangedEvent.mlua
```

새 `@Event`의 `.codeblock`은 Maker Refresh가 생성해야 하므로 수동 생성하지 않았다. 기존 실패가 사라졌거나 전체 릴리스 게이트가 통과했다고 판정하지 않는다. 기존 항목의 수치 변화도 남아 있다: ChampionsSimulation 클래스 767 → 779줄, TestingFixtureRunner 1,128 → 1,141줄, SharedEndgameStorage 633 → 544줄, tuning 후보 집계 1,039 → 초기 최적화 1,055 → 리뷰 보완 1,056. 리뷰 보완 후에도 실패 288개/경고 36개이며, 초기 최적화와 비교한 실패 목록 차이는 이 tuning 집계값뿐이다. 추가 상수의 메모리·포맷·일관성 계약은 코드와 TDD에 설명했으며 게이트 기준값을 낮추거나 갱신하지 않았다.

## 남은 Maker 및 실제 서비스 검증

현재 도구에는 worktree별 Maker 지정/프로젝트 열기 기능이 없다. 다른 세션이 사용하는 Maker를 stop·refresh·play하지 않았으며 **이 브랜치의 Maker 빌드·런타임은 미검증**이다. 새 이벤트 metadata가 생성되기 전 병합·배포 완료로 취급하지 않는다.

1. 다른 세션의 Maker 사용이 끝난 뒤 `C:/DungeonExplorers-opt`를 Maker 작업 폴더로 연다.
2. `stop → clear_logs → refresh → logs(build) → play → logs(normal)`로 실제 빌드와 정상 시작을 확인한다. Refresh 변환 오류는 normal 로그도 확인한다.
3. 시작 로그에서 정상 readiness/플레이어 로드가 완료되고 전체 fixture가 자동 실행되지 않는지 확인한다. 시작 시간은 다음 QA와 분리 측정한다.
4. `maker_get_context_keys`로 확인한 Server 컨텍스트에서 아래를 실행하고 반드시 `maker_logs(normal)`로 반환 결과 및 하위 fixture 실패를 확인한다.

```lua
local result = _TestingFixtureRunnerLogic:RunReadinessDiagnostics()
log("DE-OPT QA_RESULT " .. _HttpService:JSONEncode(result))
```

5. 기존 QA의 실제 챔피언십 리플레이를 저장·캐시 제거·재로드·viewer별 조회한다. 화면 확인은 `Runtime_UI_Verification.md`의 `Navigate` 및 전환 완료 로그 규칙을 따른다.
6. 별도 테스트용 published 환경에서는 두 인스턴스의 revision 전달·알림 누락 복구, 실제 원자 분할 저장·재시작 후 재조회·저장 실패 시 라운드 미적용을 확인한다. 동일 리플레이 재저장과 조회의 경합 복구, 백그라운드 조회 중 운영 명령의 적용 완료·실패 반환도 확인한다. Maker 메모리 대역의 성공으로 대신 판정하지 않는다.
7. 검증 후 stop하고 Maker가 생성한 새 이벤트 `.codeblock`을 변경분에 포함한다.

기본 분할 상한은 19 × 32,768 = **622,592 byte**이며 UTF-8 경계에 따라 조금 줄어든다. 이를 넘는 리플레이는 잘라 저장하지 않고 실패한다. Transact는 완전한 아카이브의 선행 확정에 필요해서 사용하며 일반 Batch보다 비용이 높다. UI 해석·저장소 호출 감소를 전체 게임 FPS 개선율로 환산하지 않는다.

## 문서 영향

`Architecture_Guide.md`, 부록 16 UI 계약, 부록 18 TDD, `StateMachine_Matrix.md`를 현재 구현에 맞췄다. `GameDesignDocument.md`와 데이터의 `DATA_EDIT_HERE.md`·`ASSET_EDIT_HERE.md`도 영향 범위를 확인했으며 게임 기획·CSV 값·에셋 변경은 없어 수정하지 않았다. `Archive/`와 `.ai-bridge/`는 변경하지 않았다.

리뷰 보완에서는 `Architecture_Guide.md`, 부록 18 TDD, `StateMachine_Matrix.md`와 이 검증 기록을 갱신했다. 게임 기획·UI 계약·데이터 편집 지침에는 추가 영향이 없다.


## UI 브랜치 통합 후 검증 (2026-09-08)

이 문서의 당시 결과는 유지한다. 이후 UI 통합에서 추가한 수정, Maker 빌드·런타임 검증, 잔여 릴리스 항목은 [UI 통합 코드 리뷰 및 검증](UI_Branch_Merge_Verification_20260908.md)을 따른다.
