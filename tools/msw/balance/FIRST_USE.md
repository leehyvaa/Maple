# 제한된 첫 사용 범위: 0.3.0-dev2

이 문서는 기존 분석 엔진을 처음 기획 검토에 사용하는 경로를 설명한다.
장기·대량 가속 계획의 전체 완료 또는 실유저 성장 분포의 인증 문서가 아니다.
실행의 인수 여부는 해당 출력의 최종 `workflow_result.json`과 실제 종료 코드로 확인한다.
완료된 기준·후보 보고서로 실제 기획 질문을 해석한 사례는 `FIRST_USE_FINDINGS.md`에 있다.

## 고정 범위

`first_use_validation_workflow`는 무료, 에너지 예산, 각인 예산의 세 프로필을
원래 `natural_week_autoheal.json`의 2일 prefix로 실행한다. 원래 예산, 접속 정책,
성장·장비 정책과 자동 치료를 유지한다. 변경되는 필드는 id, description, runtime,
horizon_days, report_days뿐이며 runtime은 EXACT이다.

정확한 기준 입력 snapshot ID는 다음과 같다.

```text
327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62
```

EXACT는 고정한 원본 mLua의 오프라인 호스트 실행을 뜻한다. MSW/Maker 게시 엔진과의
비트 단위 동등성이나 실제 결제 검증을 뜻하지 않는다. 모델 bank는 이 작업에 사용하지 않는다.

## 실행

현재 실행 중인 동일 검증이 없는지 먼저 확인한다. 저장소 루트에서 새로운 출력 이름을 사용한다.
기존 결과 폴더를 비우거나 과거 기준 입력을 갱신하지 않는다.

```powershell
python -B -X utf8 -m tools.msw.balance.first_use_validation_workflow --snapshot tools/msw/balance/runs/baseline_inputs --out tools/msw/balance/runs/first_use_new
```

`first_use_new`는 새 실행 이름의 예시다. 이미 존재하면 다른 이름을 사용한다.
모든 단계가 끝날 때까지 분석 도구 파일을 수정하지 않는다. 결과 생성 중 수정한 실행은
고정 버전의 비교 증거가 아니다. 작업 중 `workflow_progress.json`만 읽고 완료로 판단하지 않는다.

이 명령은 기준, 입장 에너지 10→9 후보, 별도 기준 재실행, 9/8 후보의 bounded sweep,
같은 후보의 별도 EXACT 재실행과 원문 의도 agent-pack을 연결한다.
운영 CSV는 바꾸지 않으며, 9 또는 8이 게임의 권장 수치라고 자동 판단하지 않는다.
반복 실행 수는 독립 유저 표본 수가 아니다. 후보 재실행의 일치는 인접 상태 근사 정확도 검증이 아니다.

## 결과를 읽는 순서

먼저 `workflow_result.json`의 status, workflow_exit_code, checks와 각 단계의 종료 상태를 본다.
`PASS_BOUNDED_FIRST_USE_EXACT_VALIDATION`과 exit 0은 이 고정 작업 흐름의 통과이며,
후보가 모든 기획 목표를 만족했다는 의미가 아니다. 후보 목표의 FAIL은 그대로 해석한다.

`comparison/`의 기준·후보 비교, `sweep/search_result.json`의 후보별 목표 판정,
기준 및 후보의 상세 report/원장, `agent_pack/`의 원문 의도와 실제 수치 출처를 함께 읽는다.
무료 유저의 목표가 늦다면 먼저 치료 대기, 출전 가능 상태, 접속 시간, 재화와 성장 선택을 구분한다.
관측한 병목 횟수를 각각의 소요일로 더하지 않는다.

호스트 오류, UNKNOWN 또는 불완전 계정은 정상 미달성(CENSORED)이 아니다.
`host_state_unknown` 계정의 옛 상태를 확정 상태로 바꾸거나 같은 치료를 재시도하지 않는다.
일반 대기 치료의 원본 비용 0과 별도의 즉시 완료 비용 견적도 구분한다.

## 같은 고정 범위의 일상 분석

위 일곱 보고서 workflow는 검증용이다. 한 번의 기획 관측마다 기준 반복·전체 sweep까지
모두 실행할 필요는 없다. 실제로 완료한 자연 7일 입력을 그대로 재사용하는 단일 cohort는 다음과 같다.

```powershell
python -B -X utf8 -m tools.msw.balance cohort --snapshot tools/msw/balance/runs/baseline_inputs --scenario tools/msw/balance/runs/acceleration_resume_01/inputs/natural_week_autoheal.json --out tools/msw/balance/runs/natural_week_analysis_new --workers 3
```

이 입력은 BULK_FAST 경량 사건 처리와 VALIDATED 정책을 사용한다. 포함된 기존 bank의 정확한
파일 경로와 입력 snapshot은 유지해야 한다. 현재 자연 7일 관측에서 재사용되지 않은 전투는
원본으로 보충했으며, 같은 seed의 정확 캐시를 다른 상태의 근사 정확도 근거로 삼지 않는다.
새 정책·다른 seed·새 입력 snapshot으로 바꾸면 이 고정 범위의 결과를 그대로 보증하지 않는다.
특히 CSV overlay 이후 이전 bank를 강제로 재사용하지 않는다.

출력의 최종 cohort 상태, 완료 계정 수, `performance.json`, `fidelity_manifest.json`과
계정별 COMMITTED 원장을 함께 확인한다. 중단된 미확정 계정은 현재 초기 seed부터 다시 계산하며,
계정 내부 임의 시점 복원을 제공하는 것은 아니다. 새 출력 폴더를 사용하고 기존 결과는 보존한다.

## 사용 범위 밖

같은 입력의 첫 30일 확장에서는 보물상자 호스트 의존성 누락과 별도 워커 충돌이 관측됐다.
누락된 원본 지원 클래스와 보상 카탈로그를 연결한 후, 같은 입력의 새 30일 실행은
3계정 모두 완료했다. 탐험 102회/리그 78회, 세 원장 PASS이며 세 프로필 모두 최종 레벨 7이다.
출력은 `runs/acceleration_post_treasure_20260921_01/natural_month_cohort_01`에 있다.
수정 후 원래 7일 입력도 이전 검증본과 세 프로필의 의미상 상태·원장 해시가 정확히 일치했다.
다만 과거 native 워커 충돌의 원인은 확정하지 못했으며, 새 30일 1회의 성공을 반복 무중단 보증으로 확대하지 않는다.
과거 실패 원문은 `runs/acceleration_natural_month_20260921_01/terminal_review_v1.json`에 그대로 보존한다.

이 경로는 수천 계정의 장기 성장 분포, 반복 승급, 전체 리그 시즌, 계정 내부 crash/resume,
인접 상태·다른 난수의 근사 정확도 또는 W2/W3·10배 속도를 인수하지 않는다.
이 기능들은 없어졌다는 뜻이 아니라 별도 개발·검증 대상으로 남아 있다는 뜻이다.
검증된 작은 분석부터 사용하되, 분석 범위를 바꾸면 그 범위의 자연 실행과 원장 검증을 다시 수행한다.

실제 종료 결과와 실패 이력은 `ACCELERATION_VALIDATION.md` 및 각 실행의 recorder 기록을 확인한다.

## 완료 cohort의 활동·원장 재검사

이미 끝난 cohort를 다시 시뮬레이션하지 않고, COMMITTED marker와 계정 원장의 해시를 검증하며
치료·성장·탐험·리그·정상 거부·호스트 오류·CENSORED를 분리하는 읽기 전용 도구가 있다.

```powershell
python -B -X utf8 -m tools.msw.balance.activity_audit tools/msw/balance/runs/acceleration_autoheal_repair_20260921_01/natural_week_cohort_02 --output tools/msw/balance/runs/first_use_activity_audit_new.json
```

출력은 원래 cohort 폴더 밖의 새 파일이어야 한다. 기존 감사 파일이나 실행 증거는 덮어쓰지 않는다.
종료 0과 `COMPLETE_EVIDENCE_AUDIT`은 기존 기록의 감사 완료이며 새로운 플레이나 근사 정확도 검증이 아니다.
오류/미완료 감사는 종료 4, 입력 오류는 종료 2로 구분한다. 기록이 없는 READY 전이나 전투 수를
0 또는 성공으로 채우지 않으며, 실제 활동이 없는 계정-일을 게임플레이 처리량으로 계산하지 않는다.
