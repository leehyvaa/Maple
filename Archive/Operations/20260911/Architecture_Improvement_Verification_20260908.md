> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Architecture_Guide.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 객체 구조 개선 및 검증 기록 — 2026-09-08

> 현행 코드 연결(2026-09-11): [전투·UI 병합 검증](Develop_UI_Merge_Verification_20260911.md)을 우선 확인한다. 아래 날짜별 실행 결과는 당시 이력이며 전투 버전·지표·통과를 현재 코드의 새 실행 근거로 사용하지 않는다. Private Release 미실행 항목은 여전히 별도 검증 대상이다.

사용자의 프로젝트 전반 구조 개선 요청에 따라 저장 상태 소유권, 원자 저장 선택, 순환 참조, 정비 UI의 책임, 화면 수명, 계정 로드 책임, 감사 도구의 탐지 범위를 변경했다. 아래 검증은 실제 Maker 호출과 로컬 감사 결과를 구분한다. 전체 릴리스 게이트 통과를 의미하지 않는다.

## 1. 적용한 변경

| 검토 항목 | 적용 내용 | 남아 있는 범위 |
|---|---|---|
| 저장 payload와 읽기 캐시 불일치 | 13개 저장 Component에 `CreateWorkingCopy`·`ReplaceData`·`RestorePayload` 계약을 통일했다. 변경 사본 게시와 실패 시 JSON 원문 복원을 소유 Component로 모았다. 외부 payload 대입을 검사한다. | `GetData()`는 공유 읽기 캐시다. 반환 table 자체가 불변 객체인 것은 아니며, 모든 별칭 쓰기를 정적 검사가 증명하지는 않는다. |
| UoW 원자 저장이 선택 사항 | `Commit`은 변경된 참여 key를 `SaveDomainsAtomicAndWait` 또는 유료 영수증 저장 경로로 저장한다. optional atomic/saveAll 분기를 제거했다. `Begin`에서 로드 완료·저장 진행 상태·복원 계약을 확인하고 rollback은 migration 없이 원문을 복구한다. | 전체 명령 실행 구간의 배타 잠금이나 이미 확정된 저장의 취소를 보장하지 않는다. 아래 진단 한계를 참조한다. |
| 서버·UI 순환 참조 | 종료 상태 조회를 `ExplorationRunQueryLogic`, 보스 기여도 기록을 `BossContributionDomainLogic`, 환경 규칙을 `ExplorationRuleCatalogLogic`으로 이동했다. UI 전환 상태·정산 단계·재생 완료는 상태 조회 또는 등록 콜백으로 연결했다. | 프로젝트 전체 순환은 아직 남아 있다. 동적 callback/인수 전달은 단순 이름 참조 그래프만으로 완전히 표현되지 않는다. |
| Support 클래스가 원본 UI 전체를 조작 | `ExpeditionMaintenanceGridPresenterLogic`이 장비·성장 목록의 DTO, GridView, 셀 바인딩, 선택 콜백, 모션 타이머와 해제를 소유한다. 선택·상태 변경 메서드 8개를 본래 UI로 돌리고 화면은 필요한 데이터와 의도 콜백을 전달한다. | Interaction/Lifecycle Support 전체를 제거한 것은 아니다. 정비 UI에는 86개 메서드가 남아 있어 추가 책임 분리 여지가 있다. |
| 화면 수명과 비동기 응답의 결합 | 화면 30개의 ID·루트·reset을 `UIScreenRegistryLogic`에 등록했다. `UIScreenRequestSessionLogic`은 방문별 operation/actionId와 일회 수락을 확인한다. 마법각인 종료 시 요청·snapshot·셀·콜백을 정리한다. | 모든 화면의 모든 비동기 요청을 이 세션 방식으로 이전한 것은 아니다. |
| DBManager 책임 집중 | 최초/확장 payload 생성은 `AccountInitializationLogic`, 구버전 변환은 `AccountMigrationLogic`으로 이동했다. 로그인 fact·우편은 기능별 Application이 `AccountLoginHookRegistryLogic:RegisterOrdered`에 등록한다. | DBManager는 저장 프로토콜 조정과 기존 공개 호환 API를 유지한다. |
| 감사의 누락·우회 가능성 | mLua lexer의 긴 문자열/주석·escape 처리를 고치고 전역 참조·리터럴 Component 접근·타입·상속·생성자 의존성을 수집한다. 모든 클래스에 역할을 매핑하고 SUPPORT의 포괄 허용 대신 69개 명시 계약을 검사한다. 구조 회귀 검사를 릴리스 감사에 연결했다. 전투 근거는 현재 실행 규칙과 전이 의존 소스/전체 Catalog CSV로 고정한다. | 정적 그래프의 동적 호출 분석에는 한계가 있다. 미등록 역할/계약은 실패 처리하며 잔여 실패를 허용 목록으로 숨기지 않았다. |

관련 런타임 수정: 운영 플래그는 임시 결과를 완성한 뒤 revision과 함께 게시한다. LiveOps 응답의 빈 객체는 `{}`로 직렬화하며 false를 보존한다. `MasterDataValueLogic:CopyValue`는 지역 재귀 함수로 중첩 값을 복사해 반복되는 mLua 메서드 호출 비용을 줄였다. 순환 table 복사는 지원 대상으로 추가하지 않았다.

## 2. 실제 Maker 검증

- 환경: 기존 map의 TileMapMode 0, 프로젝트가 사용하는 UI 중심 동작/Gravity 설정 유지. CoreVersion 26.7.0.0.
- Maker Stop → Edit 확인 → Clear Logs → Refresh → Build Logs → Play → Execute Script → Normal Logs → Stop 순서를 사용했다. 화면은 Navigate 진입 후 완료·소유권 로그를 확인했다.
- 변경 전 빌드 Error 0 / Warning 15. 최종 빌드 값은 아래 완료 결과에 기록한다. Info 수준의 동적 심볼 진단을 Error와 섞지 않았다.
- 스크린샷·마우스 클릭으로 UI 결과를 추정하지 않았다. 화면 내부 조작은 SupportWire 또는 GridView callback이 호출하는 실제 메서드 경로를 확인했다.

| 시각(KST) | 시험 | 실제 결과 |
|---|---|---|
| 08:52:57–08:52:59 | payload owner 13개 | 원본 JSON 유지, 변경 사본 분리, 게시, 캐시 무효화, 원문 복원 모두 성공. `PAYLOAD_DONE owners=13 failures=0`. |
| 08:52:59 | 로그인 hook registry | 콜백 6개로 priority/ID 정렬, 같은 ID 교체를 검사하고 원래 등록 상태를 복원했다. 실제 시작 경로의 필수 hook 4개 실행도 확인했다. |
| 08:52:59 | CopyValue | 중첩 객체·배열 분리, false·scalar·nil 보존 성공. |
| 08:53:21 | 요청 세션 | wrongOperation, duplicate, staleVisit, track, busy, exact, newVisit, closed의 8개 검사 모두 성공. |
| 08:55:58–08:56:42 | 정비 장비/성장 GridView | 실제 목록 각 5개에서 선택과 refresh 후 상태 유지 성공. 장비 이벤트 바인딩 5개 확인. |
| 08:57:18–08:57:43 | 정비 종료 정리 | 최초 probe가 빈 map을 nil로 기대해 false였다. 실제 Reset 계약은 `{}`이며, `next(map)==nil`로 확인한 재검사에서 바인딩·콜백·활성 DTO 해제, timer 0, 양쪽 map 비움 성공. 최초 실패 로그도 보존한다. |
| 08:57:31–08:58:09 | 마법각인 진입/종료 | 소유 화면 MAGIC_ENGRAVING, snapshot·활성 요청 세션·15개 셀 확인. 이탈 후 세션/콜백/셀 정리 성공. |
| 08:57:43 | 리그 정산 단계 등록 | STAGE1·STAGE2의 등록 버튼 참조와 종료 callback이 실제 UI와 일치. 전체 리그 정산 경기 재현을 의미하지는 않는다. |
| 08:58:28 | 재생 완료 callback | 격리된 presenter 계약 시험에서 END 중복 전달에도 1회 완료, Stop 이후 완료 callback 취소 성공. 전체 전투 화면 재생 시험과 구분한다. |
| 08:34:30 | LiveOps 직렬화 | 플래그 6개, 빈 객체 `{}`, false 보존 성공. 이후 해당 구현 변경 없음. |

위 구조 검증 뒤 변경된 mLua는 전투 fixture의 입력·검증 조건·SourcePin이다. 구조 검증을 이 마지막 전투 실행에서 다시 수행했다고 주장하지 않는다. 원시 메시지는 `tools/msw/fixtures/architecture_improvement_runtime_20260908.log`에 보존한다.

## 3. 저장 진단의 한계

`PersistenceUnitOfWorkFixtureLogic`은 Begin/Manager/Storage를 모델로 대체하고 production Commit/Rollback을 호출한다. 08:58:08 결과는 9개 예상 결과 일치, unexpected 0, 조건부 불일치 3개이며 진단 자체의 Storage 호출은 0회다.

| 모델 조건 | 관찰 | 판정 |
|---|---|---|
| ATOMIC_PARTICIPANTS_SUCCESS / BATCH_UNRELATED_FAILURE / BATCH_PARTIAL_PARTICIPANTS | UoW가 참여 key 원자 저장으로 호출되어 모델의 부분 Batch 저장 경로를 타지 않는다. | 이 변경의 호출 계약은 확인됨. native Transact 장애 시험은 아님. |
| DEFINITE_FAILURE / TIMEOUT_NOT_COMMITTED | 모델 저장이 확정되지 않았을 때 메모리 원문 복원. | 모델 범위의 복원 확인. |
| COMMAND_INTERLEAVE / AUTOSAVE_INTERLEAVE | 다른 저장이 중간에 확정되도록 만든 모델에서 메모리 복원과 durable 모델 값이 달라짐. | 조건부 불일치가 남음. 전체 명령 구간 직렬화를 입증하지 못함. |
| TIMEOUT_COMMITTED | timeout으로 실패를 반환하지만 저장은 확정된 모델에서 원문 복원이 durable 취소와 다름. | durable rollback 보장으로 해석 금지. |
| NO_CHANGE | 변경이 없으면 저장 호출을 생략. | 성공. |

실제 SaveCoordinator는 불확실한 결과를 후속 저장 차단 대상으로 다룬다. 이번 모델은 실제 coordinator의 모든 동시성 장벽을 재현하지 않는다. 따라서 모델의 세 실패를 그대로 native 장애 재현으로 주장할 수도, 아홉 예상값 일치를 영속성 안전 통과로 주장할 수도 없다. 실제 저장 지연·timeout·재접속의 장애 주입 검증은 수행하지 않았다.

## 4. 전투 검증

이전 flat-v9 지문과 로그는 현재 placement-hex-fixed-party-v1의 성공 근거가 아니다. `CombatDeterminismFixtureLogic:RunDiagnostics()`가 현재 production RunBattle을 시나리오마다 2회 호출하고 모든 cue의 중첩 필드를 비교한다. 6개 입력은 혼합 속성·임시 감소·보스·다수 유닛·라이벌·HP 0 진입이다.

직접 계약 16개와 replay 재구성/HP 진입 계약 12개를 계산한다. 아군 고정, 몬스터 한 칸 인접 이동, 동시 점유 방지, 인접 공격, 사후 행동 금지, END 일치, 피해 이벤트/cue 개수, 예산/드롭을 확인한다. HP 0 대원은 적 인접 칸에 배치해 최소 HP 진입 → 실제 피해 → 정확히 한 번 사망 → 이후 비활동을 검사한다.

처음 실행에서는 HP 0 대원이 뒤쪽 고정 칸에서 싸우지 않아 해당 계약이 실패했다. 추가 실제 cue 검사에서 HP 1 진입은 정상이었고, 인접 배치 후 피해 및 tick 6 사망을 확인했다. 이벤트의 sourceId 필드는 정상으로 확인되어 유지했다. 최종 fixture는 입력을 대표성 있게 수정하고 death 수·실제 피해 조건을 강화했다. production 전투 공식/밸런스 변경으로 통과시킨 것이 아니다.

- 최종 실제 실행: 2026-09-08 09:10:18–09:15:43 KST. 런타임 Error 0.
- 규칙 버전: `placement-hex-fixed-party-v1`.
- SourcePin: `c75bd0e769d1efc8835ecbf06049915c6ac8e90c1a654c16831a1ffa57a87d4a`.
- 6개 시나리오 × 2회, 반복 지문/전체 cue 일치. 계산된 28개 계약 모두 true. 모든 시나리오 dropped 0.
- HP 0 입력의 두 실행 모두 최소 HP 진입·피해·1회 사망(tick 6)·사후 행동 없음 확인.

| 시나리오 | 최종 실제 지문 |
|---|---|
| MIXED_ATTRIBUTES | `PARTY:65:19:3:0:60:8:519:75:0:0:2:8:8:0:12` |
| TEMP_REDUCTION | `PARTY:65:17:3:0:60:8:539:58:0:0:2:8:8:0:12` |
| BOSS | `PARTY:101:26:3:0:80:8:800:115:0:0:2:12:12:0:12` |
| MANY_UNITS | `PARTY:65:23:3:0:72:9:838:89:0:0:3:11:11:0:2` |
| RIVAL | `PARTY:65:17:3:0:60:8:550:72:0:0:2:8:8:0:12` |
| ZERO_HP_ENTRY | `PARTY:70:17:2:0:66:8:569:76:0:0:2:8:8:0:1` |

`tools/msw/combat_regression.cjs` PASS: authored/source/runtime/expected 핀이 모두 일치한다. 별도 임시 로그에 `partyFixed=false`를 추가한 음성 시험은 정확히 `RUNTIME_CONTRACT_FAILED:partyFixed`로 실패했다. 실제 production evidence 파일은 변경하지 않았다.

원시 근거: `tools/msw/fixtures/combat_determinism_runtime.log`. 기대값: `tools/msw/fixtures/combat_expected_fingerprints.json`. 앞선 실패와 추가 실제 cue 진단: `tools/msw/fixtures/combat_entry_diagnosis_20260908.log`.

## 5. 감사 결과와 잔여 부채

동일하게 보강한 추출기로 변경 전/후를 비교한 직접 의존 그래프: 클래스 516 → 525, 상호 참조 41쌍 → 34쌍, 최대 강결합 순환 묶음 151개 → 59개. 이름 참조 외의 주입 관계를 더한 augmented 지표는 별도로 보며 이 감소를 동적 결합의 완전 제거로 해석하지 않는다.

최종 `audit_release.cjs`: **FAIL**, 진단 376개. 이 수는 중복된 관점의 경고/실패도 포함하므로 독립 버그 376개라는 뜻이 아니다. 전투 회귀 실패는 해소됐으나 프로젝트 전체 감사는 통과하지 않았다.

| 현재 지표 | 값 |
|---|---|
| 클래스 / 직접 의존 간선 | 525 / 2642 |
| 직접 상호 참조 / 순환 묶음 | 34쌍 / 8개 |
| 순환 묶음 크기 | 59, 3, 5, 4, 6, 2, 2, 2 |
| 대형 클래스(줄/메서드 예산 중 하나 초과) | 54개 |
| Application 직접 peer 의존 / layer 위반 / facade 역참조 | 0 / 1 / 1 |
| 역할 의존 위반 / topic 역할 교차 | 90 / 30 |
| 주입 관계 포함 augmented 간선 / 상호 참조 / 순환 묶음 | 2715 / 48 / 1 |

남아 있는 명시적 layer 위반은 PlayerRunStateComponent → GameRequestBridgeComponent, facade 역참조는 ExpeditionMaintenanceActionControllerLogic → ExpeditionMaintenanceUILogic이다. 대형 클래스, 메서드 길이, 역할 의존, UI/locale/content 감사도 남아 있다. 단순히 파일을 쪼개거나 허용 목록을 넓혀 수치를 지우지 않았다.

상세 실패 목록과 분류는 `tools/msw/fixtures/architecture_improvement_audit_20260908.json`에 저장했다. 이번에 추가한 구조 회귀 검사는 저장 소유자 13개·화면 30개·SUPPORT 계약 69개·역참조 금지 경계를 검사한다. 전체 릴리스 감사와 별개로 이 검사와 self-call 해석 검사는 통과했다.

## 6. 재검증과 문서 반영

```powershell
node tools/msw/architecture_contract_regression.cjs
node tools/msw/audit_self_call_resolution.cjs
node --test tools/msw/tests/architecture_extract.test.cjs
node tools/msw/combat_regression.cjs
node tools/msw/audit_release.cjs
```

전투 source 또는 Catalog CSV가 바뀌면 새 SourcePin을 계산한 뒤 Maker에서 전체 RunDiagnostics를 실제 실행해야 한다. 기대 JSON과 runtime log를 함께 갱신하고 reason/updatedAt를 남긴다. 핀만 바꾸거나 false 로그를 지우는 것으로 통과시키지 않는다.

구현과 어긋난 서술은 Architecture_Guide, 부록 16·18·19, StateMachine_Matrix, Runtime_UI_Verification에 반영했다. 작업 전부터 변경되어 있던 GDD·UI/기술 부록·StateMachine·데이터 편집 문서·CSV·UI 파일은 보존했다. 이번 구조 변경에 추가 데이터 schema/자산 편집 지침 변경은 필요하지 않았다. Archive와 .ai-bridge는 수정하지 않았다.

최종 Maker Build Logs: 677개 중 **Error 0 / Warning 15**, 변경 전 대비 증가 없음. 빌드/구조 게이트 요약은 `tools/msw/fixtures/architecture_improvement_build_20260908.json`에 기록했다. 실제 검증 종료 뒤 Maker는 Edit mode로 복귀했다. 변경 파일은 작업 트리에 있으며 commit/push는 하지 않았다.


## 후속 코드 리뷰 — 2026-09-08

`PlayerResourceComponent`의 지원 로직 호출 20곳을 `CreateWorkingCopy()`로 바꿨다. 이전 코드는 `GetData()`가 반환한 공유 캐시를 변경하여, 지원 함수가 실패하거나 payload 없이 반환하면 저장된 바이트와 읽기 캐시가 달라질 수 있었다. 변경은 `ApplySupportPayload`의 명시적 결과 게시로만 확정한다. 브랜치 통합 검증은 별도 후속 기록에서 다룬다.


## UI 브랜치 통합 후 검증 (2026-09-08)

이 문서의 당시 결과는 유지한다. 이후 UI 통합에서 추가한 수정, Maker 빌드·런타임 검증, 잔여 릴리스 항목은 [UI 통합 코드 리뷰 및 검증](UI_Branch_Merge_Verification_20260908.md)을 따른다.
