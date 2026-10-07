# 성장·전투·콘텐츠 분석 도구

실행 코드, 시나리오와 재사용 입력만 프로젝트에 둔다. 최종 결과의 진입점은 [SimulationReports](../../../SimulationReports/README.md)다. 오래된 실행 폴더를 도구의 필수 입력처럼 계속 유지하지 않는다.

## 현재 사용하는 경로

| 목적 | 도구·자료 |
|---|---|
| 성장 계산기 | workbench.py / SimulationReports/index.html |
| 실제 탐험 기반 장기 성장·경제 | capture → cohort → good-player, content-pacing-current |
| 전투력 단독·시너지 측정 | power_value / [POWER_VALUE.md](POWER_VALUE.md) |
| 장비 수치 조정 | equipment-current-audit / [POWER_BALANCE.md](POWER_BALANCE.md) |
| 스킬 반복 조정 | power_skill_iterative / skill-iterative-audit |
| 몬스터 스펙 | monster_attrition_balance → monster_attrition_publish → monster_attrition_refine → monster_attrition_report |

장비의 현재 승인 수치를 과거 수학 fitting으로 덮어쓰지 않는다. 공개 점수와 내부 매칭·개별 전투 기여는 구분한다. 전투력 고정 기준은 ../fixtures/public_power_reference.json, 기믹 수치 예제는 ../fixtures/skill_mechanics_scalar_cases.json, 몬스터 기준 소대는 ../fixtures/monster_attrition_reference.json이다.

## 실행과 결과 위치

~~~powershell
# 사용법 확인 (시뮬레이션을 시작하지 않음)
python -B -m tools.msw.balance --help
# 현재 입력을 새 외부 폴더에 동결
python -B -m tools.msw.balance capture --out <외부작업폴더>/snapshot
# 원래 스냅샷과 시나리오를 사용해 연구 실행
python -B -m tools.msw.balance cohort --snapshot <외부작업폴더>/snapshot --scenario <scenario.json> --out <외부작업폴더>/reference
python -B -m tools.msw.balance good-player --snapshot <외부작업폴더>/snapshot --scenario <scenario.json> --reference <외부작업폴더>/reference --out <외부작업폴더>/result
# 계산기 입력 갱신: 기본 외부 스냅샷 경로 사용
python -B -m tools.msw.balance.workbench
~~~

세부 인자는 각 도구의 --help를 사용한다. 위 명령은 안내이며 문서를 열거나 정리 작업을 수행할 때 자동 실행하지 않는다. 기존 --out 경로 호환성은 유지하지만 새 연구에 tools/msw/balance/runs/를 사용하지 않는다.

workbench의 기본 스냅샷 위치는 %LOCALAPPDATA%/DungeonExplorers/simulation-runs/이며 --work-root로 지정할 수 있다. 입력자료.json은 PC별 위치이므로 Git 제외다. 새 결과를 채택할 때는 보고서뿐 아니라 원입력·시드·시나리오·발행 기록을 함께 보존한다.

## 상세 문서

- [POWER_BALANCE.md](POWER_BALANCE.md): 현재 장비·스킬 정책과 과거 방법의 구분
- [POWER_VALUE.md](POWER_VALUE.md): 단독 70%·재현된 시너지 30%의 평가 의미
- [POWER_SIMULATOR.md](POWER_SIMULATOR.md), [POWER_STUDY.md](POWER_STUDY.md): 지원하는 비교 실험 방법. 예전 실행 결과는 복구본/Git 이력에서 조회
- [ACCELERATION_VALIDATION.md](ACCELERATION_VALIDATION.md): 가속 모델의 가정과 비교 범위
- [현재 콘텐츠 소모 속도](../../../SimulationReports/content-pacing-current/README.md): 최신 재측정 입력과 실행 순서

## 검사와 보존 경계

분석 도구를 변경했을 때만 관련 tests/를 선택한다. 게임 코드 변경마다 연구 전체나 모든 시뮬레이터 검사를 돌리지 않는다. 라이브 보호·기능별 회귀의 실행 정책은 [검사 안내](../tests/README.md)를 따른다.

호스트의 전투 실행, 수학적 예상, 실제 Maker/게시 환경 결과는 별도 근거다. 과거 PASS나 오래된 입력을 현재 소스의 검증 결과로 바꾸어 쓰지 않는다. 이 도구는 실제 유저 DB를 초기화하거나 운영 계정으로 실험하지 않는다.
