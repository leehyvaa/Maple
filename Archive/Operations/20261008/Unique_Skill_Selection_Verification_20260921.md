# 고유스킬 선택·전승 검증 — 2026-09-21

## 적용 범위

- 10계통 × 5단계에서 해금 이력과 장착한 단계 ID를 분리한다. 정비에서 해금한 단계 중 하나를 선택하고 승급 후에도 선택을 유지한다.
- 일반 슬롯은 0~4차 승급에 따라 1~5개다. 탐험 및 시설 작업 중 고유스킬 변경은 서버에서도 차단한다.
- 은퇴 목록은 해금한 고유스킬과 해금된 일반 슬롯의 장착 스킬을 표시한다. 5등급 고유·몬스터 스킬은 표시하되 선택 불가이며, 선택한 1~4등급은 하락 없이 교관 전승으로 저장한다. 재전승에도 같은 규칙을 적용한다.
- 일반 슬롯에 장착한 전승 고유스킬의 전투 효과를 연결했다. 고유 슬롯과 전승 액티브/혼합은 MP 3을 공유한다. 고유 슬롯부터 일반 슬롯 순으로 발동 가능한 스킬을 순환하며, 패시브·조건 미충족 스킬을 건너뛴다. MP는 발동 성공 시에만 소비한다.
- 각 단계의 지속 효과·예약 타격·충전·버프는 별도 상태다. 같은 정확한 단계 ID는 중복 적용하지 않는다. 전투 스냅샷과 공개 대전 스냅샷에 전승 단계 ID를 보존한다.
- 리플레이 규칙 버전은 `placement-hex-56-inherited-unique-v11`이다. 기존 버전은 기존 정책대로 결과만 표시한다.

## 호스트 회귀 검사

실제 mLua 메서드와 CSV를 Lua 5.4 하네스에서 실행했다. 네이티브 저장/UI는 아래 Maker 검사와 구분한다.

| 검사 | 통과 수 | 범위 |
|---|---:|---|
| unique_selection_inheritance_regression.py | 8 | 전 계통/승급의 선택·복원, 잠금·버전, 승급 및 초과 XP 중복 해금 방지, 후보/등급 제한, 교관 저장·재전승, 전투/공개 스냅샷 |
| exploration/inherited_unique_combat_regression.py | 6 | 전승 가능 40단계 초기화, MP 순환, 조건·봉인, 패시브 혼합, 복수 지속 피해, 공명 단계별 상태 |
| exploration/combat_evolution_deadline_regression.py | 8 | 예약 효과·만료·사망 정리, 빈 틱 건너뛰기, 리플레이 버전 |
| storage/content_manifest_startup_regression.py | 10 | 변경된 요청 카탈로그와 실제 데이터 매니페스트 정합성 |
| ui/passive_presentation_regression.py | 6 | 패시브 연출과 액티브 동작·MP 분리 |
| ui/skill_retirement_regression.py | 5 | 구형 고유/일반 스킬 이관, 전승 예외 보존과 반복 이관 |
| lifecycle/retirement_claim_retry_regression.py | 5 | 은퇴 수령 재시도 및 중복 처리 |
| level_up_monster_skill_regression.py | 9 | 승급별 레벨업 등급 확률과 5등급 제외 |
| monster_skill_regression.py | 20 | 기존 몬스터 스킬 동작 |

합계 77개 통과. 추가 스냅샷 검사는 하네스의 단일 행 복합 대입 변환 한계로 첫 로드가 실패했다. 테스트 안에서 해당 메서드의 다중 행 표현식 전체를 보존해 변환한 뒤 8개 모두 통과했다. Maker 빌드 결과와 구분한다.

UIBuilder로 은퇴 목록을 작성했다. ui_lint: 오류 0, 기존 DefaultShow 경고 1, 기존 항목 정보 20. preview_ui_layout의 좌표·크기 표로 2열 × 5행과 하단 선택/확정 영역을 점검했다. 버튼 높이는 88px다. 이 검사는 실제 기기에서의 글자 가독성 평가를 대신하지 않는다.

## Maker 실행

환경: CoreVersion 26.7.0.0, map01/MapleTile(0), Maker MCP. 최종 순서는 stop → clear_logs → refresh → build 로그 → play → normal 로그 및 Navigate 경로 확인 → stop이다.

- 최종 빌드: Error 0, Warning 36. 최종 Play의 normal 로그: Error 0.
- 기존 계정 재접속: `LOAD_OK keys=13 migratedKeys=0 schemaMigrated=0`. 앞선 실행에서 선택 필드가 보충된 뒤 재접속 시 추가 마이그레이션은 없었다.
- 정비 진입: `TRANSITION_DONE action=OPEN_MANAGEMENT layer=MODAL screen=MANAGEMENT`, 이어서 `DE-MAINT DATA_READY`.
- 앞선 실행에서 실제 보유 대원 SCOUT_JOB_2의 고유 슬롯 선택·확인창과 `EquipUniqueSkill ok=true code=OK`, `SKILL_LOADOUT_SAVED` 응답 확인. 해당 대원은 0차 승급이므로 같은 1등급 재선택이었다. 서로 다른 단계 변경·직렬화 복원은 호스트 회귀 검사로 검증했다.
- 은퇴 화면은 `Navigate(OPEN_RETIREMENT, payload)`로 진입하고 `TRANSITION_DONE ... screen=RETIREMENT`를 확인했다. 보유 계정 대신 4차 승급 검증용 입력으로 목록과 비활성화·선택 상태를 검사했다.
- 선택 메서드 직접 실행은 BindRetirementButtons가 같은 메서드를 호출함을 확인한 뒤 사용했다. 렌더 텍스트·선택·버튼 활성 상태를 로그/단언으로 확인했으며, 스크린샷에서 내용을 추정하지 않았다.

최종 긍정 로그:

```text
DE-VERIFY FINAL_RETIREMENT PASS owner=RETIREMENT rows=10 allowed=8 blockedGrades=5,5 selected=unique_v2_vitality_s4
DE-VERIFY FINAL_SHARED_MP PASS states=3 pool=3 casts=unique_v2_vitality_s1,unique_v2_gravity_s2,unique_v2_vitality_s1 haste=800
```

은퇴 안내 실제 Text 값: “전승스킬을 등록할 수 있습니다. 해금한 고유스킬과 장착한 일반스킬 중 하나를 선택하세요.” 및 “5등급 고유·일반스킬은 전승할 수 없습니다. 선택한 스킬은 등급 하락 없이 그대로 전승됩니다.”

공유 MP 검사는 계정과 분리한 합성 전투 유닛으로 실제 Initialize/TryCast를 실행했다. 액티브 2개와 패시브 1개의 효과·MP 소비·3회 순환을 확인했다. 실제 계정 대원을 은퇴시키지는 않았으며, 교관 생성과 등급 유지 저장은 실제 ClaimJob_HandleRetire의 호스트 회귀 검사로 확인했다.

앞선 탐색 실행에서 검증 스크립트의 중첩 테이블 JSONEncode 실패와 후속 nil 관찰 오류가 있었다. 제품 스크립트 오류로 세지 않았고, 검증 입력을 리터럴 JSON으로 바꿔 Navigate 완료 후 상태를 검사했다. 최종 깨끗한 재실행에는 두 오류가 없다. 전체 50단계 Maker smoke 완료 로그는 확보하지 않았으므로 통과로 주장하지 않는다.

## 판정과 범위

이번 고유 선택·은퇴 전승·공유 MP 기능 검사는 통과했다. 기획서, 성장/스킬/화면/런타임 부록, Architecture_Guide, StateMachine_Matrix, DATA_EDIT_HERE 및 개발 명세를 함께 갱신했다. 기존 Lv5 전용 효과 밸런스와 전체 출시 검증 상태는 이 기능 검사로 완료 처리하지 않는다. Maker는 편집 모드로 돌려놓았다.
