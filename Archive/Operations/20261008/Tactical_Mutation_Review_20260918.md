# 전술행동·변이던전 코드리뷰 및 수정 기록

## 검토 기준

2026-09-18 요청에 따라 `feature/ui4`의 전술행동 커밋 `654b4e0e`와 작업 시작 시점의 변이던전 미스테이지 변경을 함께 검토했다. 기획 기준은 GDD 10의 전술행동 및 변이던전 8.3절이다. 기존 변경을 보존한 상태에서 실제 실행 경로의 결함과 중복 정책을 수정했으며 커밋·스테이징은 하지 않았다.

작업 시작 백업과 테스트 원문은 다음 로컬 폴더에 있다.

```text
C:\Users\k05n1\AppData\Local\Temp\de-tactical-mutation-review-20260918-92jzg1x3
```

`baseline.zip`, `baseline.json`, `status.txt`, `unstaged.patch`, `staged.patch`가 시작 상태다. 현재 Git diff에는 사용자 원래 변경도 포함되므로 이번 리뷰의 순수 변경량은 이 백업과 비교해야 한다. 원래 존재하던 추적·미추적 pyc 파일은 삭제하지 않았다.

## 확인한 문제와 수정

| 영역 | 문제 | 수정 |
| --- | --- | --- |
| 난이도 저장 요청 | `RequestSetMutationConfig`가 요청 레이트 카탈로그에 없어 정상 처리 전에 차단될 수 있었다. | 카탈로그 등록과 추적 가능한 요청 응답 경로를 연결했다. |
| 저장 입력 검증 | 임의 테마·알 수 없는 필드·소수 선택 인덱스·잘못된 JSON을 안전하게 제한하지 않았다. | 테마 5종과 v1 선택 DTO를 검증하고, 저장 복구와 네트워크 검증을 분리했다. JSON 크기 및 파싱 실패도 제한한다. |
| 설정 저장 일관성 | 같은 설정도 다시 저장하고, 별칭 마이그레이션의 변경 여부가 누락되며, 실패한 저장이 UI에서 성공처럼 보일 수 있었다. | 동일 설정은 쓰기·버전 증가를 생략한다. 마이그레이션은 변경 시만 저장한다. 실제 Resource/UoW 경로에서 저장 실패 시 payload/cache가 복원되도록 했다. |
| 자동 설정 전달 | 전략 정규화 과정에서 선택한 변이 설정이 사라지고, legacy 전략 없는 출발에는 설정이 충분히 고정되지 않았다. | 전략 카탈로그는 독립된 설정 DTO를 전달하고, 검증·기본값 결정은 출발 정책이 맡는다. legacy 동작 분류는 유지하며 설정을 frozen environment에 별도 보존한다. |
| 입장 권한 | 클라이언트의 개방 표시만으로는 닫힌 던전 출발이나 일반 던전의 설정 주입을 막지 못했다. | 수동·자동 모두 사전 검사와 실제 출발 직전에 KST 04시 개방 계약 및 설정을 서버에서 검사한다. 이미 처리한 요청은 기존 영수증을 반환한다. |
| 몬스터 등급 | 선택한 몬스터 풀과 전투의 기본 능력치 등급이 달랐으며 차원 보스에도 선택 등급이 전달되지 않았다. | 하급·중급·상급·최상급의 풀과 gradeOrder를 함께 전달하고 보스 선택도 고정된 난이도를 사용한다. |
| 전투 강화 | 커스텀 공격력과 구형 weekly 공격력이 중복 적용되고, 마법 저항은 전투 엔진이 읽지 않는 필드에 적용됐다. | 공유 환경 스냅샷은 구형 공격 플래그를 켜지 않는다. 추가 배율은 한 번만 적용하고 저항은 실제 `resist` 필드를 사용한다. |
| 함정·회복 | 함정 과부하가 실제 피해 경로에 적용되지 않거나, 회복 저하가 구형 70% 수치와 대기 회복 범위를 사용했다. | 실제 함정 피해 연산과 fallback 피해에 배율을 적용한다. 커스텀 회복 저하는 REST만 50%로 만들며 WAIT·매복에는 추가 적용하지 않는다. 구형 weekly 런은 별도 계약을 유지한다. |
| 드롭률 | 정산 쪽 보정만으로는 탐험 중 실제 가방에 넣는 드롭 확률을 보장하지 못했다. | 실제 가방 생성과 정산의 드롭 확률 보정을 공유한다. 확률은 100%를 넘지 않으며 수량 증가로 대체하지 않는다. |
| 라이벌 강화 | `power` 숫자만 올려서는 raw stats와 저장된 공격·마법·HP를 사용하는 실제 전투가 강해지지 않았다. | 기존 매칭 전투력 기반 능력치 환산을 공유 함수로 분리했다. 독립된 사본에 적용하고, 저장된 파생 능력치도 기존 부상·패시브 비율을 보존하며 갱신한다. 신원·스킬·장비는 변경하지 않는다. |
| 일반 정산 | Lua `and/or` 분기의 `false`를 설정 존재로 오판하여 일반 던전에도 기본 변이 메소·경험치 보너스가 붙었다. | 실제 설정 테이블이 있을 때만 변이 보너스를 계산한다. 일반 수동·자동 정산 대조 사례를 추가했다. |
| 전술 명령 | 흔적 지우기가 과거 이동 목표 때문에 이동 명령으로 바뀌고, 매복 회복 실패를 성공으로 처리하거나 오래된 HP 계획을 적용할 수 있었다. | REMOVE_TRACE 명령을 보존한다. 회복 실패를 반환하고 매복 노드 상태를 HP 계획 검증에 포함한다. 매복 강화의 비중첩·노드 이탈 만료를 검증했다. |
| 전술 수치 | 회복·공격·피해 감소 수치의 소유권과 테스트 값이 분산돼 있었다. | 500/2000/2000 basis points를 ExplorationNumericRuleData의 정식 규칙으로 등록하고 테스트도 실제 CSV 값을 읽는다. |
| 편집 UI | 저장 전 낙관적 확정, 늦은 응답의 상태 덮어쓰기, 빈 서버 설정을 병합해 남는 값, 팝업 클릭 관통과 닫기·해제 누락이 있었다. | 요청 ID별 ACK를 수락하고 서버 맵으로 교체한다. 실패 시 이전 설정을 유지하고 timeout에는 조회만 한다. 팝업은 UIBuilder로 클릭 차단·초기 숨김을 설정하고 공통 ESC/외부 클릭 닫기 및 이벤트 해제를 연결했다. |

`MutationDifficultyPolicyLogic`에 입력 정규화·검증·진입 설정·공유 환경 생성을 모았다. `AutoExplorationPolicyCatalogLogic`은 전술 전략 데이터 전달만 맡으며 난이도 정책을 직접 호출하지 않는다. `AsyncSnapshotLogic`은 기존 생성 라이벌과 커스텀 강화가 같은 능력치 환산을 사용하게 한다. 신규 클래스 3종의 역할 및 관련 회귀 테스트를 카탈로그에 등록했다. GDD 10과 Architecture Guide에도 동일 계약을 반영했다.

## 실제 검증 결과

집중 실행 원문은 `final-*.log`, 요약은 `final-targeted-summary.json`이다. **15개 Python 스위트 153/153 + 아키텍처 계약 검사 1개 = 집중 16/16 스위트 통과**다.

| 테스트 | 통과 |
| --- | ---: |
| mutation_entry_contract_regression | 12/12 |
| mutation_gameplay_regression | 9/9 |
| mutation_difficulty_editor_regression | 6/6 |
| tactical_action_ambush_regression | 9/9 |
| npc_command_normalization_regression | 5/5 |
| exploration_journal_regression | 33/33 |
| auto_decision_cache_regression | 4/4 |
| live_auto_bag_rewards_regression | 10/10 |
| cargo_plunder_parity_regression | 9/9 |
| auto_manual_reward_parity_regression | 3/3 |
| abandon_run_experience_regression | 5/5 |
| dimensional_invasion_review_regression | 8/8 |
| ui_request_ownership_regression | 7/7 |
| live_auto_bag_ui_regression | 7/7 |
| optimization_regression | 26/26 |
| architecture_contract_regression | PASS |

검증은 실제 authored mLua 메서드·정책 테이블을 Lua54 호스트에서 실행했다. 네이티브 Entity/JSON·일부 카탈로그 접근·전투 완료·실제 저장 장치는 테스트별 명시한 포트다. UI 구조 검사는 UIBuilder를 사용했다. 테스트 통과를 위해 기존 수치 기대값을 완화하거나 실패 스위트를 제외하지 않았다.

마지막으로 전략 카탈로그가 난이도 정책을 직접 호출하지 않도록 경계를 정리한 뒤 입장 12개·게임플레이 9개·자동 결정 캐시 4개와 아키텍처 계약을 다시 실행해 모두 통과했다(`final-layer-*.log`). `git diff --check`와 `generate_class_roles.cjs --check`도 통과했다. 최종 보존 비교(`final-preservation-summary.json`)는 원본 누락 0, `.codeblock` 변경 0, 이번 작업의 `.ui` 변경은 `MutationDifficultyEditUI.ui` 1개, staged bytes 0, HEAD `654b4e0e22604f1e8242cec6641dd91ac369b7e5` 유지로 확인됐다.

## 전역 실패 및 확인하지 못한 범위

최종 RPC 등록 확인에서 신규 저장 요청 1개에 맞춰 `DataSetManifestData.csv`의 RequestRateLimitData 선언을 128행에서 129행으로 갱신했다. `EXACT` 검사는 유지하고 입장 회귀에 실제 카탈로그 행 수와 선언 일치 검사를 추가했다. 이후 입장 회귀 12/12 및 `git diff --check`를 다시 통과했다.

중간 전체 호스트 실행은 `host-all-first-summary.json` 기준 **65/80 스위트**였다. 이 실행에서 실패한 일반 수동·자동 정산, 탐험 포기 경험치, 차원침입 리뷰 3개는 일반 정산의 변이 보너스 누수를 수정한 뒤 위 집중 실행에서 모두 통과했다. **나머지 전역 실패를 전부 수정하거나 전체 스위트가 통과했다고 해석하면 안 된다.** 중간 전체 실행과 마지막 집중 실행의 테스트 모집단도 다르다.

전체 실행에서 실패했고 이번 집중 실행에서 다시 검증하지 않은 스위트는 스킬 조각 교환, 캐릭터 메타 지갑 영수증, 시설 업그레이드 재시도, 부상 시설 완료, lifecycle 비용 연결, 승급·은퇴 자동 탐험 점유와 은퇴 수령 재시도, gameplay architecture/combat range, combat healing liveness, 전체 UI 리뷰다. 이 실패들의 작업 전 재현 여부를 전부 입증한 것은 아니므로 모두 기존 실패라고 단정하지 않는다. 원문을 보존했다.

`audit_release.cjs`는 작업 전과 수정 후 모두 실패했다. 수정 후 출력에는 클래스 크기·역할 의존성, locale 라우팅·정렬, master hash/생성, 별도 전투·UI·보안 감사 등의 실패가 남는다. 아키텍처 계약 회귀의 PASS는 이 전역 릴리스 감사의 PASS를 의미하지 않는다.

Maker 빌드·Play, 실제 서버/클라이언트 RPC, 엔진의 클릭·ESC 동작, 강제 종료 후 재접속 및 실서비스 DataStorage는 이 환경에서 실행하지 않았다. `.codeblock`을 수동 재생성하지 않았고, 수정한 UI의 빌더 구조 검사와 실제 엔진 렌더 검증은 구분한다.
