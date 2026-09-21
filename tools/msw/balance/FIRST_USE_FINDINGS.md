# 첫 사용 관측: 입장 에너지 10 → 9

## 질문과 근거 범위

같은 초기 계정·seed 11·행동 정책에서 입장 에너지를 10에서 9로 낮추면,
하루 15분 접속하는 세 프로필의 초기 2일 플레이 횟수와 재화 흐름이 바뀌는가?

이 문서의 수치는 `runs/acceleration_first_use_20260921_01/actual/baseline/report.json`과
`candidate/report.json`이라는 두 완료된 EXACT 보고서에서 읽었다.
같은 기준의 별도 재실행도 `baseline_replay_check.json`에서 세 계정 모두 일치했다.
전체 workflow의 인수 여부는 해당 폴더의 최종 `workflow_result.json`과 recorder 종료 기록으로 판단한다.
이 관측 문서 자체가 이후 sweep·정밀 재검증·agent-pack의 실행 완료를 대신하지 않는다.
이후 동일 동결 도구로 일곱 보고서 workflow의 parent/child exit 0과
`PASS_BOUNDED_FIRST_USE_EXACT_VALIDATION`까지 실제 회수했다. 상세 버전·해시와 인수 한계는
`ACCELERATION_VALIDATION.md`의 「첫 사용 전체 workflow 실제 인수」에 기록했다.

기준 snapshot:
`327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62`

후보 snapshot:
`4e3f91be5aa54355e1693cbd29543baf079482db3257bf371ab9ba790e85310d`

변경 셀은 분석 사본의 `PlayerResourceRuleData`에서
`ruleId=ENERGY_COST_PER_EXPEDITION`, `numberValue`, 10 → 9 한 곳이다.
운영 CSV와 원래 snapshot은 변경하지 않았다. EXACT이므로 모델 bank도 사용하지 않았다.

## 관측 결과

| 프로필 | 탐험 정산 기준 → 후보 | 리그 완료 기준 → 후보 | 종료 에너지 기준 → 후보 | 관측한 제한 |
|---|---:|---:|---:|---|
| free | 2 → 2 | 2 → 2 | 100 → 100 | 첫날 치료 작업 잠금; 다음 날 접속시간 사용 |
| energy_budget | 2 → 2 | 2 → 2 | 260 → 264 | 첫날 치료 작업 잠금; 다음 날 접속시간 사용 |
| engraving_budget | 4 → 4 | 2 → 2 | 240 → 246 | 두 날 모두 접속시간 사용; 보호 각인용 메소 부족 4회 |

세 프로필 모두 기준·후보의 원장은 PASS였다. 무료/에너지 프로필의 일반 치료 시작과 수령은
각각 1회였고, 후보에서도 같았다. 캐릭터 레벨·경험치·관측 재료·목표 상태는 바뀌지 않았다.
`level_2`만 REACHED이고 `settlement_6`, `expedition_2`, `promotion_1`, `diamond`는
이 2일 관측기간 안에 도달하지 않은 CENSORED다. 실행 오류나 장기 달성 불가능을 뜻하지 않는다.

실제 `comparison/goal_results.csv`에서도 미정산 online 활동 0이라는 hard 목표 3개는 PASS지만,
2일 내 정산 6회와 첫 승급이라는 soft 목표 6개는 모두 FAIL이다. workflow의 실행 성공이나
sweep의 hard-constraint 판정을 이 여섯 기획 목표의 달성으로 바꿔 읽으면 안 된다.

에너지 순변동은 탐험뿐 아니라 리그에서도 줄었다. free/energy는 탐험 -20 → -18,
리그 -20 → -18이며, engraving은 탐험 -40 → -36, 리그 -20 → -18이었다.
무료 프로필은 자연 회복 +39 → +35와 회복 기회 손실 440 → 444가 함께 관측되어
종료 잔액은 100으로 같았다. 회복 기회 손실은 실제 지갑에서 차감한 에너지가 아니다.

## 왜 플레이 횟수가 늘지 않았는가

입력은 하루 900,000ms의 접속, 탐험 300,000ms, 리그 300,000ms를 가정한다.
탐험한 날의 `리그 1회 + 탐험 2회`는 관측한 접속시간 900,000ms를 채웠다.
별도의 하루 2회 탐험 제한을 새로 가정한 것이 아니다.

free/energy의 첫날에는 치료 시작 뒤 `SELECTED_CHARACTER_JOB_LOCKED`가 기록됐다.
이 입력의 보고서에는 에너지 부족 대기가 관측되지 않았다.
따라서 이 조건에서는 에너지를 덜 써도 접속시간과 치료 잠금이 추가 탐험을 막는 관측과 양립한다.
더 긴 접속시간이나 실제로 에너지가 부족한 조건에서의 효과까지 없다고 일반화하지 않는다.

또한 이 셀은 리그 AUTO에도 영향을 준다. 고정 원본의 경로는 다음과 같다.

`Shared/Networking/GameRequestBridgeLeagueLogic.mlua:103–105`
→ `Facility/Application/FacilityJobApplicationLogic.mlua:55–57`
→ `Exploration/State/PendingJobSupportLogic.mlua:180–185`
→ `Player/PlayerResourceSupportLogic.mlua:433–449`.

리그 AUTO 역시 STANDARD 탐험 dispatch의 `ConsumeEnergy`를 거쳐 같은
`ENERGY_COST_PER_EXPEDITION`을 읽는다. 탐험 전용 수치라고 가정하면 리그 효과를 놓친다.
위 경로는 모두 `runs/baseline_inputs/RootDesk/MyDesk/` 아래의 읽기 전용 원본이다.

## 재현성과 한계

동일 seed의 기존 자연 7일 BULK_FAST 기록 중 day 0/1과 이번 EXACT 기준의 day 0/1을
읽기 대조했다. 세 프로필의 공통 보고필드인 탐험/리그 횟수, 시각, 에너지, 메소,
대원 성장·부상·스킬·장비·재료가 일치했다. 이는 공통 보고필드의 동일 입력 대조이며,
모든 내부 상태 비교나 다른 seed·인접 상태 근사의 정확도 인증이 아니다.

상세 수치·파일 해시는
`runs/acceleration_activity_audit_20260921_01/first_use_energy_10_to_9_observed_compare_v2.json`에 있다.
1프로필당 1seed인 작은 사례이므로 모집단 P90이나 권장 운영값을 도출하지 않는다.
이 기록이 보여 주는 기획상의 결과는 **이 고정 2일 조건에서 10 → 9가 에너지 순소모는 줄였지만
탐험·리그·성장 관측치는 늘리지 않았다는 것**이다.

## 별도 자연 30일 관측: 첫 승급이 없었던 이유

보물상자 호스트 의존성을 수정한 뒤 원래 7일 입력을 30일로 확장한 별도 경량 실행도 완료했다.
3계정의 탐험은 각각 34회, 리그 완료는 각각 26회이며 최종 대원 9명 모두 레벨 7/승급 0이었다.
이 실행은 위 2일 EXACT 후보 비교와 다른 검증이며 후보의 30일 효과를 측정한 것은 아니다.

원본 최대 레벨은 10이고 자동 승급 정책은 그 레벨부터 승급 요청을 만든다.
따라서 30일에 승급이 없었던 직접 원인은 레벨 자격 미도달이다.
첫 승급은 원본상 메소 5,000만 필요하고 재료가 없으므로, 이 사례를 첫 승급 재료 공급 부족의
증거로 사용할 수 없다. 후속 승급에는 별도 재료가 필요하지만 이번에는 그 경로에 도달하지 않았다.
승급 목표는 정상 CENSORED이며, 실제 승급 호스트 요청이 0건이므로 그 실행 경로는 미검증이다.

상세 원본 조건과 계정별 수치는
`runs/acceleration_treasure_regression_20260921_02/month30_promotion_boundary_read_review_v1.json`에 있다.
