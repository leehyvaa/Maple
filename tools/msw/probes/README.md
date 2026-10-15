# MSW 조사 도구

새 실행의 로그·소스 복사본·중간 산출물은 시스템 임시 폴더에 둔다. 아래 기존 명령 중 `ReviewEvidence/`에 출력하는 경로는 Git 제외인 로컬 관측 위치다. 반복 실행 폴더를 강제로 Git에 추가하지 않는다. 실제 회귀가 읽는 과거 입력 3개는 [고정 입력 안내](../fixtures/review_baselines/README.md)에 분리했다.

DB 크레딧 작업의 `credit_checkpoint_payload_probe.py`는 기존 live/frozen 입력의 실제 저장 객체와 v3/v4 코덱을 비교한다. 전체 플레이나 운영 과금 시험은 아니다. `credit_completion_probe.py`는 저장된 전체 검사 결과·현재 입력 SHA·실제 I/O 호출 지점의 관측 연결을 읽고, 현재 진단 helper의 호스트 CPU/회수 후 메모리를 측정한다. 이 helper 측정용 합성 값으로 게임 payload 절감률을 계산하지 않는다.

```powershell
python -B tools/msw/probes/credit_completion_probe.py
# 새 증거 파일에만 저장한다. 기존 파일은 덮어쓰지 않는다.
python -B tools/msw/probes/credit_completion_probe.py --output Docs/Operations/ReviewEvidence/2026-09-19/credit_new_observation.json
```

`--verify --output <새 증거 경로>`는 이 probe에 명시한 영향받는 호스트 검사만 실행하고 같은 위치에 개별 로그와 입력 SHA를 남긴다. 전체 카탈로그 실행이나 Maker 검증이 아니며, 이미 통과한 동일 입력을 반복 실행하기 위한 용도가 아니다. 기존 증거 파일이나 로그가 있으면 덮어쓰지 않는다.

## 하드코딩 튜닝 후보 원장 (2026-09-27)

`tuning_candidate_ledger.cjs`는 [하드코딩 정리 계획](../../../Docs/plan/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md) H1의 줄 단위 판정 원장이다. `--write`는 H2 분류 이전 튜닝 후보(현재 `tuningNumbers`와 H2가 옮긴 네 버킷의 합)에 J1~J8 판정을 붙여 `fixtures/tuning_candidate_ledger.json`을 다시 쓴다. `--check`는 분류기가 코드 유지로 옮긴 모든 숫자가 원장에서 J1~J5인지 대조한다(`tests/tooling/retained_number_patterns.test.cjs`가 같은 검사를 실행한다). 판정 규칙은 분류기(`lib/retained_number_patterns.cjs`)와 따로 작성했고 게임 의미 단어가 더 넓다. 대조 키는 줄 번호가 아니라 파일·메서드·값·같은 줄 안 순번·원문이다. 코드가 바뀌어 원장에 없는 줄은 `unmatched`로 보고만 한다. H3·H4에서 코드를 옮기면 같은 변경에서 `--write`로 다시 만든다.

## 의존 순환 해소 계획 게이트 (2026-09-27)

`dependency_cycle_snapshot.cjs`는 `audit_release.cjs`와 같은 클래스 그래프로 강한 SCC·상호 참조 쌍과 DataStorage 호출 지점을 출력한다. `--write`는 `fixtures/dependency_cycle_baseline.json`·`fixtures/data_storage_call_sites.json`의 `current`만 갱신하고 `p0` 상한은 보존한다. 단계가 끝나 순환이 줄면 같은 변경에서 실행해 래칫을 조인다(`tests/tooling/dependency_cycle_ratchet.test.cjs`).

`dependency_cycle_credit_gate.cjs <단계>`는 `credit_full_flow_probe.py --actual-lifecycle --sorted-host-json`을 새로 실행해 FunctionGroup별 합계·단계별 호출 수·논리/공개 응답/정산 원문 digest를 P0 요약(`fixtures/dependency_cycle_credit_P0.json`)과 비교한다. 증가·감소 모두 실패로 보고하며, 실행한 전체 보고서는 비교 후 지운다. 호스트 포트 기반이며 실제 과금 관측이 아니다.

## 유저 시뮬레이터 기대값 입력 재측정

`ev_pipeline/`은 good-player 기대값 시나리오(`tools/msw/balance/scenarios/ev_profiles_365.json`)의 입력을 다시 측정한다. 자동 탐험 배치로 탈출·전투 수·φ를 측정하고, 벤치 결과로 승률 곡선을 만든 뒤 시나리오를 재생성한다. 등급별 위험도 환산도 포함한다. 순서와 명령은 [인계서](../../../Docs/plan/User_Simulator_EV_Handoff_20260927.md) §4를 따르고, 배치 결과는 시스템 임시 폴더에 둔다.

## 탐험 저장·세션 순서·지속 용량

`credit_dual_codec_probe.py --output <새 임시 JSON 경로>`는 현재 출정 압축·기록 분리를 유지한
동일한 계정에서 `EnableAccountPacked8191Writes`와 `EnableRecordShapeWrites`를 함께 껐을 때와
켰을 때를 비교한다. 전투 prefix 재사용 기준은 변경 전 16,000B와 현재 12,000B를 각각 명시한다.
13개 도메인·공개 응답·난수/세션·보존 기록·명령 시각의 동등성과
출정→진행→정산→ACK→퇴장→콜드 로드의 비용을 기록한다. 함수 그룹별 증감과 원본 저장
이벤트를 남기므로 Set 절감에 Delete 증가를 합쳐 숨기지 않는다. 모델상의 탐험 진행 시간과
전체 수명주기를 구별하며, 실제 과금·실제 클라이언트 쾌적함·10크레딧/분 달성의 증거는 아니다.

`credit_buffered_exploration_probe.py --output <새 임시 JSON 경로>`는 현재 13도메인 계정의
출정→실제 자동 진행→정산/사실 처리→ACK→퇴장→재접속/정산 기록 읽기를 연결한다.
같은 현재 출정본에서 매 명령 저장과 메모리/고정 입력 저장을 비교하며 과거 Git 개정판과의 비교는 아니다.
실제 30초 체크포인트 메서드를 호출하고, 단계 간격은 1.25초 응답 대기와 0.1초 poll을 반영한
1.3초로 둔다. 전투 ACK 대기는 0초인 **수요 상한 모델**이므로 실제 전투 재생 시간·native 처리량을 뜻하지 않는다.
최종 13개 도메인·공개 응답·전투/난수·보존 기록·명령 시각을 대조하고 소스 변경 시 판정을 거절한다.
기존 순수 명령 출력 연속성 지표는 타이머의 저장 표현 변경을 제외하며, 그 변경은 별도 checkpointAttempts에 남는다.

같은 도구의 `--compare-records`는 양쪽 모두 30초 버퍼 저장·고정 입력 분리를 사용하고,
진행 기록 분리·완료 checkpoint 외부화·정산 사실 단일 commit의 세 writer만 비교한다.
`creditDeltas`에 Get/Set/Delete/ListSorted 차이를 별도로 기록한다. 불변 기록 분리에 따른
Delete 증가는 별도 예산의 명시적 교환 비용이며 Set 절감에 숨겨 합산하지 않는다.
10 Set/유저/분 충족은 결과로 판단하며, 이 표본이나 native 대기 0 모델만으로 보장하지 않는다.

### 저장 구조 개편의 사전 비용 판정

`credit_persistence_representation_probe.py`는 위 연결 실행에서 출정과 실제 체크포인트 저장 시점의
논리 상태·원문·불변 기록을 수집한다. 수집 자체의 추가 I/O가 없음을 검사하며,
현재 제품 설정과 같이 **출정부터** `Packed8191WritesEnabled`를 켠다.
`credit_full_flow_probe.py`의 `current_dispatch_writer=True`가 이 선택이다.
기존 비교 모드의 공통 출정은 역사적 비교를 위해 압축을 끈 기본값을 유지하므로,
그 총비용을 현재 제품 설정의 총비용으로 인용하지 않는다.

`credit_persistence_candidate_probe.py`는 수집한 합성 입력에서 누적 after-image와
배열 행/전투 actor 템플릿 표현을 만들고 원본 복원 후 기존 mLua 코덱을 호스트에서 실행해 바이트를 센다.
체크포인트 본문과 각 기록에 가장 작은 후보를 선택한 **낙관적 부분합**이며,
owner·출정/정산/ACK·기준본 쓰기/통합·보관·실패 재시도 비용을 완결해서 계산하지 않는다.
부분합이 목표를 넘어가면 이 후보의 전면 전환을 중단하는 근거로만 사용한다.
모든 저장 구조의 달성 불가능성이나 native 과금·처리량을 입증하지 않는다.

```powershell
$creditProbeDir = Join-Path ([System.IO.Path]::GetTempPath()) ('msw-credit-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $creditProbeDir | Out-Null
python -B tools/msw/probes/credit_persistence_representation_probe.py --output "$creditProbeDir/representation.json" --fixture "$creditProbeDir/fixture.json"
python -B tools/msw/probes/credit_persistence_candidate_probe.py --fixture "$creditProbeDir/fixture.json" --output "$creditProbeDir/candidates.json"
python -B tools/msw/tests/tooling/persistence_candidate_probe_regression.py
```

출력 파일은 새 경로만 허용한다. fixture는 합성 계정의 전체 논리 값이므로 일반 보고에는 크기·해시·판정만 인용한다.
제품 DataStorage에 접근하거나 Writer를 전환하지 않는다. 2026-09-24 시도는
[사전 비용 기준 미충족](../../../Archive/Operations/20261008/Reviews/2026-09-24/Credit_Persistence_Redesign_Feasibility.md)으로 제품 이행에 들어가지 않았다.

`credit_exploration_cycle_probe.py`는 실제 전투 출력과 현재 SaveSession/코덱/coordinator를 연결한다. move/battle/ACK/cold reconnect/terminal cleanup을 같은 입력으로 비교하며, 생성 동결 세션 옵션도 사용한다. producer가 보관하는 `lastCombatReplay`까지 포함한다. 스케줄러의 비전투 효과·일부 계정 수집·native JSON/저장/시계는 명시적 포트이고, 초기 계정/전체 로그인 훅·에너지 출발·보상/RunHistory/fact 정산은 비교 밖이다. 해당 구간을 포함한 전체 게임 비용으로 표현하지 않는다.

```powershell
python -B tools/msw/probes/credit_exploration_cycle_probe.py --output Docs/Operations/ReviewEvidence/2026-09-19/cycle_new.json
python -B tools/msw/probes/credit_session_order_probe.py
python -B tools/msw/probes/credit_capacity_scenario.py tools/msw/fixtures/review_baselines/db_credit_last_replay_green.log
```

`credit_session_order_probe.py`는 실제 coordinator와 계정 gate를 사용하되 늦은 native 쓰기의 허용/거절은 포트로 구분한다. 허용 포트의 반례는 실제 플랫폼 취약점 확정이 아니라 필요한 native 보장을 지정한다. `credit_capacity_scenario.py`는 월드 단일 예산, 독립 함수 그룹, 2분분 버퍼와 장기 정리 수요를 계산한다. 가상 N/활동률/단계율은 운영 목표나 실측이 아니며, 누락 비용이 있으면 운영 합격을 생성하지 않는다.

## 고아 체크포인트의 오프라인 점검

`credit_checkpoint_inventory.py`는 **읽기 전용** export 검사다. 입력은 한 계정에 대해 다음 필드를 갖는다.

```text
schemaVersion: 1
roots: { 현재 PersistenceDomainData의 모든 enabled domainKey: 논리 JSON 객체 }
auxiliaryRoots: [ RunHistory/auto-snapshot 등에서 이어지는 보조 manifest의 논리 객체 ]
protectedReferences: [ 준비 중 본문·불확실 커밋·읽기 중 참조의 {prefix,count,bytes} ]
checkpoints: [ {reference:{prefix,count,bytes}, storedChunkBytes:[각 실제 청크 UTF-8 바이트], value:복원한 논리 객체} ]
inventoryComplete: boolean
auxiliaryReferenceCoverageComplete: boolean
writersAndReadersQuiescent: boolean
```

```powershell
python -B tools/msw/probes/credit_checkpoint_inventory.py Docs/Operations/ReviewEvidence/2026-09-19/account_export.json --output Docs/Operations/ReviewEvidence/2026-09-19/inventory_review_new.json
```

위 export 파일은 수집해야 하는 예시이며 생성된 운영 데이터가 아니다. 참조된 모든 본문과 구간을 추적하고 준비/불확실/read pin을 보호한다. 누락 root·보조 자료·청크, 모순 메타데이터, 미해석 reference 문자열, 잘못된 manifest, 입력/깊이/방문 상한 도달 시 후보를 보류한다. 기본 상한은 입력 16MiB·10000본문·깊이64·방문1000000이다. 출력의 `deletionAuthorized`는 항상 false이며 실제 DB/삭제/apply 기능은 없다. 입력의 완전성·정지 상태 boolean은 도구가 증명한 사실이 아니다.

운영 수집자는 현재/과거 호환 참조와 종료되지 않은 native 쓰기/읽기 수명을 먼저 확인해야 한다. 현재 포인터에 없거나 오래됐다는 사실만으로 삭제하지 않는다. 점검 출력은 제한된 운영 증거로 취급하며 일반 플레이 로그나 클라이언트에 공개하지 않는다. 비용 모델은 export된 청크의 키별 Get와 후보 Delete의 보수적 키 수뿐이고, root/보조 manifest 읽기·namespace 목록 페이지·재시도 비용은 별도다. 삭제를 미루는 것만으로 총비용이 감소하지 않는다.

원인을 관측하거나 가설을 재현하는 도구다. 회귀 테스트는 [../tests/](../tests/README.md), 실행 결과와 과거 분석 근거는 [검토 증거](../../../Docs/Operations/ReviewEvidence/README.md)에 둔다.

시설 영수증의 일회성 `lifecycle_start_receipt_eviction_probe_20260913.py`는 2026-09-23에 정리했다. 기존 5개 입력은 [lifecycle_start_cost_binding_regression.py](../tests/lifecycle/lifecycle_start_cost_binding_regression.py)의 영수증 퇴거·중복·신규 행동·잔액 부족 검사에 포함되어 있고, 저장 실패 복원·구형 영수증 호환도 같은 회귀에서 확인한다. 과거 조사 코드는 Git 이력에서 조회한다.

```powershell
python -B tools/msw/tests/lifecycle/lifecycle_start_cost_binding_regression.py
```

## v3: inline 저장·추가 세션/백업 비용·현재 입력 검증

`credit_inline_cycle_probe.py`는 현재 v4/구간/마지막 본문 재사용을 양쪽 모두 켠 같은 입력에서 `InlineSessionWritesEnabled=false/true`를 비교한다. 초기 세션은 양쪽 모두 기존 방식으로 생성하고 첫 명령부터 inline을 켠다. 작은/생성 동결/큰 전투 입력별 command 수·전체 복원·공개 DTO 해시·잔여 checkpoint 키를 대조하며, 1~5회(기본3) 실행 순서를 교대한다. 필드별 본문뿐 아니라 다른 작업과 JSON escape를 포함한 전체 PendingJobs 바이트·키 생성/삭제·콜드 재접속 비용을 출력한다. 전체 로그인·실제 보상/RunHistory/fact 정산·고아 발견은 이 비교의 밖이다. 일부 입력에서 얻은 최소 1크레딧을 모든 계정·행동으로 일반화하지 않는다.

`credit_full_flow_probe.py`는 로그인 훅·출발·정산·퇴장 제품 경계의 저장값/영수증 연결과 남은 포트를 명시한다. `fullFlowComplete=false` 또는 `continuousAccount=false`인 자료는 전체 게임 비용이 아니다. 독립적인 옛 replay 로그를 최신 inline 효과로 바꾸어 부르지 않도록 정확한 입력 경로/해시를 남긴다.

`credit_authored_exploration_flow_probe.py`는 앞 출발 단계가 실제 저장한 job/session을 현재 자동 탐험 스케줄러에 넣고, 생성된 전투와 ACK를 이어 간다. 저장 후 임의로 ID를 재생성하거나 완료 상태를 덮어쓰는 것은 연결 검증이 아니다. 입력 카탈로그/원어 실행 서비스/계정 수집의 호스트 포트와 미측정 정산·복구 범위는 결과를 읽을 때 함께 확인한다. 동일 바이트 경계의 통과를 실제 월드 전체 부하 합격으로 확대하지 않는다.

전투 로더는 분리된 `HeadlessCombatHitPipelineLogic`, `HeadlessCombatVitalEffectLogic`, `MonsterSkillV2CombatLogic`, `MonsterSkillV2PassiveLogic`도 실제 소스로 로드한다. 과거 고정 스냅샷을 읽는 balance 호스트만 당시 V1 클래스의 로드를 지원한다. 의존성이 빠진 실행은 비용 표본으로 채택하지 않는다. 분당 예산의 판정 기준은 **30초 체크포인트에서 가장 빠른 정상 플레이의 출정부터 다음 출정까지**다. 기존 78초는 재생 대기를 생략한 진행 모델이며, 전체 사이클 크레딧의 시간 분모로 사용할 수 없다. 재생 시간을 반영할 때도 30초 저장 타이머를 다시 실행해야 하며 기존 저장량에 시간만 더하지 않는다.

`live_inline_checkpoint_credit_regression.py`는 큰 계정에 여러 inline 탐험이 있을 때 필요한 본문만 외부화하는 경계도 검증한다. 현재 owner가 warning 한도 안이고, `2*c(현재 owner) <= 2*c(모든 inline 참조를 뺀 전체 owner) + 남은 본문 c 합`일 때만 중단한다(`c=max(1,ceil(UTF8 bytes/4000))`). 이는 Transact의 2배 비용을 반영한 보수적 비증가 조건이며 Batch에도 안전한 조건이다. 나머지 경우에는 기존 외부화 경로를 유지한다. 잘못된 뒤쪽 작업은 첫 I/O 전에 거절하고, 미확정 owner 결과의 물리/inline 참조를 모두 보존한다. 테스트의 두 작업·padding은 한도 경계 입력이지 실제 플레이 빈도나 일반 절감률 표본이 아니다. 기본 inline writer 활성화 및 native 관문을 대신하지 않는다.

`credit_session_backup_cycle_probe.py`의 현재 세션 부분은 사용자 책임 경계 결정에 따라 retired 호환 타입에 Acquire/Release/OnEndPlay가 없고 자체 세션 I/O가 0회인지 검사한다. 과거 lease 6회 호출 결과를 현행 비용에 합산하지 않는다. 별도의 실제 복구 graph·최초 backup·재사용 검증은 in-memory native 포트를 사용하며, 작은 실제 LIVE_INLINE_V1 전투가 참조한 replay도 backup에 포함되는지 확인한다. 실제 호출 인자/반환 바이트와 진단 버킷을 대조하고 진단 예외·1000005·일반 보고의 비식별성을 검사한다. 플랫폼 계정 소유권을 재구현하지 않으며, 실제 MSW 과금 잔액·native ACK/timeout·플랫폼 내부 다중 서버 순서를 측정했다고 주장하지 않는다.

`credit_live_payload_candidate_probe.py`는 실제 생성 동결/첫 이동 값에서 남은 중복을 비교하는 **미채택 후보 실험**이다. 작은 후보 body만 보고 전체 owner가 4000B 경계를 넘지 않았다고 착각하지 않는다. dispatch snapshot의 불변값을 복원에 재사용하는 후보는 추가 Get, snapshot 수명/정리, 규칙 버전·누락 검증이 필요하다. 현재 실제 값의 동등성만으로 미래 코드 변경 이후 복원까지 입증하지 않는다. 제품 writer는 이 도구 때문에 활성화되지 않는다.

```powershell
python -B tools/msw/probes/credit_inline_cycle_probe.py --repetitions 3 --output Docs/Operations/ReviewEvidence/2026-09-20/inline_new.json
python -B tools/msw/probes/credit_session_backup_cycle_probe.py
python -B tools/msw/probes/credit_live_payload_candidate_probe.py
```

`credit_capacity_scenario.py`는 기존 로그와 inline 비교 JSON을 모두 받는다. 서로 다른 성공 command 수·복원/공개 해시, 중복 입력 행, 측정 중 변경된 입력은 거절한다. JSON에 producer 해시가 있으면 현재 파일과 대조하고, 없는 로그는 현재 소스 검증으로 간주하지 않는다. `--safety-fraction`의 기본 0.75는 **분석 초안**이지 플랫폼 규칙이나 사용자가 확정한 출시 목표가 아니다. `scenario()`의 `extra_per_minute`는 월드 전체 고정 추가 부하이며 유저 수를 다시 곱하지 않고, `burst_credits`는 시작 시점 집중 부하다. 실제 자료가 없는 그룹·추가 부하·burst는 미측정으로 표시한다. 모델에 맞는 부분 부하가 있어도 운영 합격을 생성하지 않는다. 다른 작업이 쓰는 Delete는 정리 가용 예산에서도 차감한다.

현재 입력의 판정에는 `--require-current-source`를 사용한다. 이 옵션은 producer 파일이 바뀌거나 해시가 없는 자료를 출력 파일 생성 전에 거절한다. 옵션 없이 과거 자료를 재분석하는 동작은 유지되지만 `sourceValidation`과 `currentSourceRequired`를 반드시 함께 읽는다. 현재 해시 일치도 미측정 단계나 native 보장까지 증명하지 않는다.

```powershell
# inline_new.json은 위에서 실제 생성한 입력이어야 한다.
python -B tools/msw/probes/credit_capacity_scenario.py Docs/Operations/ReviewEvidence/2026-09-20/inline_new.json --require-current-source --safety-fraction 0.75 --output Docs/Operations/ReviewEvidence/2026-09-20/capacity_new.json
```

`credit_completion_probe.py --catalog-suite`는 기존 `run_architecture_review.cjs`를 그대로 실행하며 임의로 테스트를 생략하거나 assertion을 바꾸지 않는다. 실행 전 원본/추가 파일 해시와 HEAD/branch/index를 `<이름>_inputs.json`, 원문은 `<이름>.log`, 실제 terminal JSON과 시작/종료 입력 차이는 지정한 output에 저장한다. 생성 증거·역사 자료·pycache를 감시에서 제외한다. 추가되거나 삭제된 입력도 변경으로 센다. `unchangedInputHostPass`는 원래 runner 성공·일치하는 terminal 결과·변경 입력0을 모두 요구한다. HEAD 변경 사실은 별도 표시하고 내용 해시와 구별한다. 이미 검증된 같은 입력은 재사용하고, 새 공통 저장 변경 뒤에는 전체 catalog 검증을 수행한다. 기본 모드의 `fullHostEvidence`는 기존 2026-09-19 실행을 현재 입력과 대조하는 **이력**이며 현재 전체 실행이 아니다.

```powershell
python -B tools/msw/probes/credit_completion_probe.py --catalog-suite all --output Docs/Operations/ReviewEvidence/2026-09-20/catalog_new.json
```

모든 명령은 호스트 전용이다. 실제 Maker/출시 DataStorage·세션 경쟁·정책·운영 부하는 별도 실행 관문으로 남긴다.

## 완료 기록 태그 조회 계측

`credit_tagged_storage_ports.py`는 호스트 저장소에 `BatchSetByInfoAndWait`와 `GetPagesAndWait`를 연결한다. 실제 ByInfo 쓰기의 키·빈 버전·태그와 원문 해시만 기록하며, 새 cold 핸들에서도 같은 메타데이터를 사용한다. `credit_storage_prototype_capture.py`는 이를 `nativeTagMetadata`로 내보내고 후속 실행에서 복원한다. 태그 없는 과거 입력에 메타데이터를 추정해서 붙이지 않는다.

`credit_full_flow_probe.py`와 `credit_connected_bootstrap_probe.py`는 태그 조회를 별도 List 그룹으로 계산한다. 값 크기·키 수·호출 수를 관측하되 List에는 요청당 1만 적용한다. 전체 사이클의 단계별 합계에도 List를 유지한다. 이는 공식 과금 규칙을 호스트 호출에 적용한 모델이며 플랫폼 과금 잔액 실측이 아니다. 완료 본문만 새 prefix로 묶으며 여러 탐험의 저널을 공유하거나 진행 저장 주기를 바꾸는 포트가 아니다.

## UI 구조 단일 파일 점검 (2026-09-28)

`ui_structure_inspect.cjs --ui <파일.ui>`는 한 `.ui` 파일의 구조 관찰(`inspectUiStructure`)과 개수 관찰을 JSON으로 출력한다. 인자 없는 전체 실행을 거부하는 조사 도구라 릴리스 게이트(`audit_*`)가 아니다. 예전 이름 `tools/msw/audit_ui_structure.cjs`가 게이트 이름 규칙에 걸려 `GATE_SCRIPT_UNWIRED`로 보고되던 것을 이 위치로 옮겼다. 전체 UI 판정은 `audit_ui_qa.cjs`와 `audit_ui_motion_input.cjs`가 게이트에서 실행한다.
