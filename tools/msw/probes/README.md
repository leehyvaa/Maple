# MSW 조사 도구

DB 크레딧 작업의 `credit_checkpoint_payload_probe.py`는 기존 live/frozen 입력의 실제 저장 객체와 v3/v4 코덱을 비교한다. 전체 플레이나 운영 과금 시험은 아니다. `credit_completion_probe.py`는 저장된 전체 검사 결과·현재 입력 SHA·실제 I/O 호출 지점의 관측 연결을 읽고, 현재 진단 helper의 호스트 CPU/회수 후 메모리를 측정한다. 이 helper 측정용 합성 값으로 게임 payload 절감률을 계산하지 않는다.

```powershell
python -B tools/msw/probes/credit_completion_probe.py
# 새 증거 파일에만 저장한다. 기존 파일은 덮어쓰지 않는다.
python -B tools/msw/probes/credit_completion_probe.py --output Docs/Operations/ReviewEvidence/2026-09-19/credit_new_observation.json
```

`--verify --output <새 증거 경로>`는 이 probe에 명시한 영향받는 호스트 검사만 실행하고 같은 위치에 개별 로그와 입력 SHA를 남긴다. 전체 카탈로그 실행이나 Maker 검증이 아니며, 이미 통과한 동일 입력을 반복 실행하기 위한 용도가 아니다. 기존 증거 파일이나 로그가 있으면 덮어쓰지 않는다.

## 탐험 저장·세션 순서·지속 용량

`credit_exploration_cycle_probe.py`는 실제 전투 출력과 현재 SaveSession/코덱/coordinator를 연결한다. move/battle/ACK/cold reconnect/terminal cleanup을 같은 입력으로 비교하며, 생성 동결 세션 옵션도 사용한다. producer가 보관하는 `lastCombatReplay`까지 포함한다. 스케줄러의 비전투 효과·일부 계정 수집·native JSON/저장/시계는 명시적 포트이고, 초기 계정/전체 로그인 훅·에너지 출발·보상/RunHistory/fact 정산은 비교 밖이다. 해당 구간을 포함한 전체 게임 비용으로 표현하지 않는다.

```powershell
python -B tools/msw/probes/credit_exploration_cycle_probe.py --output Docs/Operations/ReviewEvidence/2026-09-19/cycle_new.json
python -B tools/msw/probes/credit_session_order_probe.py
python -B tools/msw/probes/credit_capacity_scenario.py Docs/Operations/ReviewEvidence/2026-09-19/db_credit_last_replay_green.log --output Docs/Operations/ReviewEvidence/2026-09-19/capacity_new.json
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

현재 도구 `lifecycle_start_receipt_eviction_probe_20260913.py`는 실제 애플리케이션 메서드를 로컬 하네스에서 실행해 시설 시작 영수증과 재화 영수증의 정리 차이를 관측한다. 5개 입력의 결과를 출력하며 Maker·실제 저장·RPC 검증은 아니다. 수정 전 결함 결과와 현재 정상 결과를 구분한다.

프로젝트 루트에서 실행한다. Python/Lupa 및 기존 `mlua_test_harness.py`를 사용한다.

```powershell
# 기본: 관측 결과를 stdout으로 출력
python -B tools/msw/probes/lifecycle_start_receipt_eviction_probe_20260913.py

# 선택: 아직 존재하지 않는 파일에 저장
python -B tools/msw/probes/lifecycle_start_receipt_eviction_probe_20260913.py --output "$env:TEMP/lifecycle_receipts_new_observation.json"
```

`--output`의 대상 파일이 이미 있으면 거절한다. 과거 증거를 새 결과로 덮어쓰지 말고 새 파일명을 지정한다. 의미 있는 재현 결과만 증거 폴더에 보관한다.

이 도구는 `tools/msw/tests/`에서 같은 깊이의 이 폴더로 이동했다. 코드·프로젝트 루트 탐색·입력·판정은 그대로이며 테스트 실행기에 자동 등록하지 않는다. 관련 회귀는 [lifecycle_start_cost_binding_regression.py](../tests/lifecycle/lifecycle_start_cost_binding_regression.py)다.
