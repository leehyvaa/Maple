# 성장·경제·플레이타임 분석 도구

이 폴더는 **운영 게임과 분리된 호스트 분석 도구**입니다. 현재 mLua와 CSV를 읽기 전용 스냅샷으로 고정하고,
실제 계정 생성·탐험·정산·성장 메서드를 호출하여 가상 계정의 상태를 이어갑니다.
CSV 숫자만 합산한 결과를 플레이 검증이라고 부르지 않습니다. Native MSW/Maker 실행 결과도 아닙니다.

## 기본 실행

저장소 루트에서 Python과 기존 호스트 테스트의 `lupa` 의존성을 사용합니다.
새 서버, 실서비스 DB, 결제 계정 또는 API 키가 필요하지 않습니다.

```powershell
python -m pip install -r tools/msw/security_test_requirements.txt
python -B -m tools.msw.balance --help
python -B -m tools.msw.balance capture --out tools/msw/balance/runs/inputs_01
python -B -m tools.msw.balance check --snapshot tools/msw/balance/runs/inputs_01 --scenario tools/msw/balance/scenarios/smoke.json
python -B -m tools.msw.balance run --snapshot tools/msw/balance/runs/inputs_01 --scenario tools/msw/balance/scenarios/smoke.json --out tools/msw/balance/runs/smoke_01
```

출력 디렉터리는 비어 있어야 합니다. 기존 결과에 덮어쓰기하지 않습니다.
실행 도중 소스 스냅샷이나 분석 코드가 변경되면 그 실행은 실패합니다. 테스트와 데이터 편집은 최종 비교 실행과 분리합니다.

`smoke.json`은 작은 실행 확인용입니다. 5분이라는 탐험 시간은 **명시적 가정**이며 실제 플레이 시간 측정값이 아닙니다.
`three_profiles.json`은 유한 결정 예산과 동일 접속시간을 비교하는 편집 가능한 예시입니다.
이 파일이 존재한다는 것만으로 7일 전체 실행이나 모든 고과금 성장 경로를 검증한 것은 아닙니다.

## 어떤 결과가 나오는가

| 파일 | 내용 |
|---|---|
| `dashboard.html` | 외부 서버 없이 열리는 목표 기간·성장·달성률·경제·병목 화면 |
| `report.json` | 전체 결과, 시나리오, 실행 버전, 표본 계정, 검증 범위 |
| `targets.csv` | 목표별 P10/P50/P90, 도달 계정 수, 미달성·UNKNOWN |
| `daily.csv`, `characters.csv` | 계정·날짜별 대원 레벨, 승급, 경험치, 능력치와 관측 상태 |
| `daily_resources.csv`, `economy.csv` | 재화별 보유량, 실제 순변화와 소비/공급 사유 |
| `events.jsonl`, `events.csv` | 행동과 정산의 시간순 원장. 출처와 전후 상태 포함 |
| `bottlenecks.csv` | 실제로 막힌 조건, 영향받은 계정 수, 부족 재료 |
| `metric_catalog.json` | 관측된 시계열의 경로·단위·집계 해석 |
| `coverage.json` | 실제 실행된 경로, 미지원 경로, 입력 가정 |
| `input_manifest.json`, `scenario.json` | 재현에 사용한 정확한 입력 |
| `data/atlas.json` | 관련 CSV 원본 행, 정확한 행·열·파일 해시, 정적 코드 참조 |
| `data/knobs.csv` | 수정 후보 숫자와 JSON 내부 위치, 현재값, 제약 |
| `data/resource_flows.csv` | 몬스터 드롭·승급 소모·상점 교환의 데이터 연결 |

`knobs`의 정적 참조는 **이 숫자가 어디에서 사용될 수 있는지**를 찾는 도구이지,
모든 행이 해당 실행에서 사용되었다는 증거가 아닙니다. `enabled=false`, 과거 호환 수치,
기획 목표와 실제 보상 수치를 구별해야 합니다.

## AI 에이전트에게 느낌을 전달하는 흐름

예를 들어 “초반은 시원하게 성장하되 2차 승급 재료 때문에 너무 오래 막히지 않았으면 한다”는 원문을
텍스트 파일로 저장한 뒤, 같은 입력 스냅샷의 결과와 함께 패키지로 만듭니다.

```powershell
python -B -m tools.msw.balance agent-pack --snapshot tools/msw/balance/runs/inputs_01 --report tools/msw/balance/runs/smoke_01/report.json --intent-file tools/msw/balance/scenarios/intent.example.txt --out tools/msw/balance/runs/design_packet_01
```

에이전트는 원문 → 대상 프로필과 목표 사건 → 명시적 P50/P90·실패율·접속 부담 기준 → 실제 병목 →
정확한 CSV 변경 셀 → 같은 시드의 변경 전후 결과 순서로 작업해야 합니다.
이 도구는 주관적 문장을 임의의 목표 일수로 바꾸거나, 모델/API를 몰래 호출하지 않습니다.
`intent_contract.json`의 주제 분류는 검색 힌트이고 `goals.example.json`의 null은 아직 결정되지 않은 값입니다.

### 분석용 변경안

```json
{
  "schema_version": 1,
  "base_snapshot_id": "정확한 입력 해시",
  "intent": "같은 접속시간에서 입장 비용 민감도를 비교",
  "changes": [{
    "table": "PlayerResourceRuleData",
    "selector": {"ruleId": "ENERGY_COST_PER_EXPEDITION"},
    "column": "numberValue",
    "old_value": "10",
    "new_value": 9,
    "rationale": "설계 확정안이 아니라 단일 변수 영향도 비교"
  }]
}
```

```powershell
python -B -m tools.msw.balance overlay --snapshot tools/msw/balance/runs/inputs_01 --changes changes.json --out tools/msw/balance/runs/candidate_inputs_01
python -B -m tools.msw.balance run --snapshot tools/msw/balance/runs/candidate_inputs_01 --scenario tools/msw/balance/scenarios/smoke.json --out tools/msw/balance/runs/candidate_01
python -B -m tools.msw.balance compare --baseline tools/msw/balance/runs/smoke_01/report.json --candidate tools/msw/balance/runs/candidate_01/report.json --out tools/msw/balance/runs/comparison_01
```

원본 `RootDesk`에는 쓰지 않습니다. 오래된 `old_value`, 잘못된 확률 합계, 0인 회복 간격,
ID·호환 스키마·활성 여부·기획 합격 목표 변경은 거절합니다.
JSON 셀 내부 숫자는 `json_pointer`로 정확히 지정할 수 있습니다.

### 목표 검사와 제한된 후보 탐색

`compare --goals <goals.json>`은 실제 목표 통계가 기준에 맞는지 검사합니다.
`sweep`은 최대 6개 수치의 명시적 후보 목록을 조합하되 최대 32개 후보까지만 실행합니다.
자동으로 무한 탐색하거나 결과를 운영 데이터에 반영하지 않습니다.
UNKNOWN은 성공 판정이나 최적 후보로 처리하지 않습니다.

```json
{
  "schema_version": 1,
  "goals": [{
    "id": "first-settlement-in-session",
    "profile_id": "free",
    "target_id": "first_settlement",
    "statistic": "p50_days",
    "operator": "<=",
    "value": 1,
    "priority": "hard",
    "rationale": "예시 시나리오의 첫 접속일 안에 첫 정산이 가능한지 확인"
  }]
}
```

## 시나리오의 축

과금과 접속시간은 분리합니다. 같은 seed는 같은 초기 계정 생성 조건을 사용합니다.
예산을 바꾸면서 초기 캐릭터 운까지 달라지지 않게 합니다.

`policy`는 탐험 지침 `SAFE/FAST/TREASURE/BOSS`, `growth_policy`는 레벨업 선택 방침입니다.
`skill_priority`와 `equipment_policy`는 유저의 행동 가정입니다. 이런 선호를 실제 측정된 최적 전략으로 부르지 않습니다.
`scheduled_actions`는 날짜·분 단위로 실제 지원 액션을 예약하는 시나리오 입력입니다. 현실 알림을 만들지 않습니다.

초기 결정은 유한한 초기 조건입니다. 월정액은 보유를 가정하되 지급과 배율은 원본 규칙을 사용합니다.
실제 결제 검증·월 예산→플랫폼 결제액 환산과는 다릅니다. 지원되지 않는 소비 정책은 결과에서 구별해야 합니다.
차원 결정 1개→에너지100은 사용자 제안 규칙으로 `energy_exchange.mode=SCENARIO_RULE`을 명시해야 합니다.
원본에 구현된 교환이라고 주장하지 않습니다.

## 결과 해석의 필수 구분

**입력 에너지 공급량 ≠ 실제 입장 횟수 ≠ 실제 클리어 횟수**입니다.
월정액·레벨업으로 에너지가 상한을 넘으면 자연회복 기회 손실이 발생하지만 초과 에너지를 삭제하지 않습니다.
손실은 실제 지갑 차감 원장과 분리합니다.

**달력 경과일 ≠ 실제 접속시간 ≠ 능동 조작시간 ≠ 호스트 계산시간**입니다.
승급 준비는 다른 대원과 병렬로 진행될 수 있고 재료·경험치를 같은 탐험에서 얻으므로,
필요 시간들을 단순 합산하지 않습니다. 접속하지 않은 동안 월정액 일일 보상을 새로 지급하지 않습니다.

**미달성(CENSORED)** 은 관측 종료까지 목표에 도달하지 않았다는 뜻입니다.
**UNKNOWN** 은 필요한 경로·입력·검증이 없어 판정하지 못했다는 뜻입니다.
목표 달성자만 모아 계산한 평균을 전체 유저 P90으로 내놓지 않습니다.
확률 구간은 시드 표본의 불확실성일 뿐, 모델·접속시간 가정의 정확성을 보장하지 않습니다.

**던전 권장 전투력은 승률 공식이 아닙니다.** 실제 소대·스킬·장비·행동·전투 결과를 사용합니다.
최상급 전체·다이아 경쟁·모든 스킬 조합을 검증했다고 하려면 해당 실제 경로와 표본이 별도로 필요합니다.

## 구조와 변경 경계

`catalog_snapshot` → `runtime_adapter` / `domain_actions` → `account_simulator` / `player_policies`
→ `metrics` / `report` → `compare` / `search` / `agent_interface`.

기존 `credit_*` 실행 기반을 **고정된 입력 트리에서 읽기 전용으로 재사용**합니다.
코덱, 계정 저장, 보상 정산, 권한 검증의 제품 함수를 분석 편의를 위해 수정하지 않습니다.
Native JSON·시계·파일 조회·메모리 저장 포트와 실제 게임 로직의 경계를 보고서에 남깁니다.

## 테스트

```powershell
python -B -m unittest discover -s tools/msw/balance/tests -p "test_*.py" -v
```

분석 수학·변경안 검증 테스트의 작은 합성 입력은 플레이 결과 표본에 포함하지 않습니다.
실제 연결 테스트는 `runs/baseline_inputs` 스냅샷을 요구합니다. 없으면 먼저 capture를 실행하거나
테스트의 고정 입력 경로를 의도적으로 지정해야 합니다. 외부 제품 코드를 변경해 테스트를 맞추지 않습니다.

현재 구현에서 실제로 통과한 검증과 아직 검증하지 못한 범위는 `VALIDATION.md` 및 각 실행의
`coverage.json`으로 확인합니다. 경로가 코드에 등록되어 있다는 사실과 실제 시나리오에서 실행되었다는 사실은 다릅니다.
