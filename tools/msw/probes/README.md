# MSW 조사 도구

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
