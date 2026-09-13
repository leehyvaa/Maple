# MSW 회귀 테스트

버그 재발을 확인하는 Python·Node 회귀 테스트와 Maker에서 실행하는 Lua 검증 스니펫을 보관한다. 기존 파일명과 실행 경로는 유지한다.

| 자료 | 위치 |
|---|---|
| 실행할 회귀 테스트·기존 실행기 | 이 폴더 |
| 비교 기준·재사용 입력·Maker 입력 스니펫 | `../fixtures/` |
| 원인 조사·관측 도구 | [../probes/](../probes/README.md) |
| 과거 실행 결과·Maker 로그·검토 근거 | [검토 증거 색인](../../../Docs/Operations/ReviewEvidence/README.md) |

프로젝트 루트에서 관련 테스트를 실행한다. Python 테스트는 기존 `mlua_test_harness.py`와 Lupa 의존성을 사용한다.

```powershell
python -B tools/msw/tests/scout_instant_deadline_regression.py
node --test tools/msw/tests/architecture_extract.test.cjs
```

기존 묶음 실행기는 `node tools/msw/tests/run_architecture_review.cjs`다. 이 실행기는 파일 안에 열거한 스위트를 실행하며 이 폴더의 모든 테스트를 자동 검색하지 않는다. 새 개별 회귀를 검증할 때는 해당 파일도 직접 실행한다.

Maker용 `*_runtime.lua`는 Maker MCP의 지정 실행 컨텍스트에서 사용하는 스니펫이다. Python·Node 실행이나 과거 `.log` 열람을 새 Maker 실행 성공으로 보고하지 않는다. 실제 게임 저장·재접속 검증은 각 시험의 범위와 구분한다.

조사 결과 JSON·로그는 테스트 입력이 아니면 이 폴더에 추가하지 않는다. 2026-09-13 정리에서 기존 회귀 코드와 실행 경로는 그대로 보존했다. 옛 보고서가 사라진 경로를 가리키면 증거 색인의 이전 경로 대응표를 먼저 확인한다.
