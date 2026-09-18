# 검토 증거 색인

회귀 테스트의 실행 결과, Maker 로그, 코드 검토 근거를 보관한다. 현재 게임 코드의 정답이나 최신 검증 결과는 각 보고서의 대상 버전·실행 시각·검증 범위로 판단한다.

## 위치와 사용법

- 실행할 검증 코드: [tools/msw/tests](../../../tools/msw/tests/README.md). Maker용 `.lua` 검증 스니펫도 기존 테스트 위치에 남아 있다.
- 원인 조사·관측 도구: [tools/msw/probes](../../../tools/msw/probes/README.md). 관측 결과를 회귀 PASS로 해석하지 않는다.
- 사람이 읽는 검토 결론: `Docs/Operations/Reviews/`의 [보고서 목록](../README.md#날짜별-검토-보고서), [Control](../Continuous_Review_Control.md), [Status](../Continuous_Review_Status.md).
- 원본 JSON·로그: 이 폴더의 날짜별 하위 폴더. 날짜는 기존 파일명의 날짜를 사용하며, 날짜가 없는 파일은 `undated/`에 둔다. 이전 날짜를 추정해 붙이지 않는다.

## 2026-09-18 전체 호스트 회귀 재검증

[전체 재검증 보고서](../Reviews/2026-09-18/Host_Suite_Completion.md)는 이전 `65/80` 중간 기록과 구분되는 현재 트리 검증이다. [수정 전 88/90](2026-09-18/host_suite_completion_before.json)을 확인한 뒤 UI의 실제 메서드 연결 누락과 약탈 복구 fixture의 필수 세션 필드 누락을 보완했다. [최종 전체 실행 90/90](2026-09-18/host_suite_completion_after.json)은 원래 실행기 한 번의 결과이며, [전후 무결성 기록](2026-09-18/host_suite_completion_integrity.json)상 종료 코드 0·입력 1,868개 변경 없음·HEAD/인덱스 동일이다. [시작 작업 보존 기록](2026-09-18/host_suite_completion_preservation.json)도 함께 남겼다. Maker 전용5개와 별도 릴리스 감사는 이 호스트 통과 범위에 포함하지 않는다.

## 2026-09-17 전체 호스트 회귀 확인

[71/71 전체 실행 요약](2026-09-17/host_71_verification_91456.json)은 실행 세션91456의 최종 출력 선택 필드·그룹 집계·종료 코드와 Git 확인을 기록한다. 개별 재실행의 합산이 아닌 전체 실행기 한 번의 결과다. 전체 원시 로그나 소스 해시 스냅샷은 아니며, Maker 전용5개와 실제 엔진 통합 검증은 포함하지 않는다. 현재 해석은 [감사 보고서](../../Architecture_Audit_Report.md)의 최종 확인 절을 따른다.

## 2026-09-13 위치 정리

현재 미커밋 증거 28개와 이전 커밋의 증거 21개, 총 49개를 이동했다. 원문 바이트와 SHA-256은 모두 보존한다. 조사 Python 1개도 같은 폴더 깊이의 `tools/msw/probes/`로 이동해 프로젝트 루트·하네스 탐색 방식은 유지한다.

`combat_expected_fingerprints.json`, `exploration_node_layout_expected.json`, 회귀가 직접 읽는 `combat_determinism_runtime.log`는 `tools/msw/fixtures/`에 유지한다. `log_tier_inventory.json`도 기존 인벤토리 생성 도구가 관리하는 스냅샷이므로 이번 역사적 증거 이동에서 제외했다. 회귀 코드·실행기·Maker 검증 스니펫은 내용과 기존 경로를 유지한다. 게임 구현 변경이 없어 기획문서 영향 없음.

이동 검증: 증거 49개와 조사 도구 1개의 이동 전후 SHA-256 일치, 기존 테스트 폴더 파일 60개와 남겨 둔 fixture 12개 원문 보존을 확인했다. 이동한 probe를 프로젝트 밖 작업 디렉터리에서 실행해 5개 입력 결과와 기존 증거 덮어쓰기 거절을 확인했다. 관련 시설 시작 비용 회귀 5개 및 전투 fixture 회귀도 통과했다. 변경한 문서 링크 94개를 확인했다. 게임 소스 변경이 없는 파일 정리이며 이번 작업에서는 Maker를 다시 실행하지 않았다.

## 이전 경로와 해시를 읽는 규칙

아래 표는 이전 경로→현재 파일의 위치 대응표다. 옛 보고서의 소스 해시 키, inline 실행문, 당시 Git 상태에 포함된 경로는 **당시 기록**이므로 JSON·로그 안에서 일괄 치환하지 않았다. 옛 경로가 현재 없으면 이 표에서 먼저 찾고, 이동을 파일 유실이나 미완료 작업으로 판단하지 않는다. 과거 해시를 현재 값으로 재작성하거나 이미 끝난 검토를 위치 변경만으로 재개하지 않는다.

이후에는 의미 있는 변경의 재현·전후 결과·환경·제외 범위를 한 보고서에 연결한다. 반복 검색·대기·같은 PASS 출력마다 새 보고서를 만들지 않는다. 임시 출력은 시스템 임시 폴더에 두고, 재사용할 근거만 날짜별 폴더에 고유한 이름으로 저장한다. 원본을 덮어쓰지 않는다.

## 파일 색인

| 이전 경로 | 현재 원본 |
|---|---|
| `tools/msw/tests/auto_levelup_replay_review_20260913.json` | [2026-09-13/auto_levelup_replay_review_20260913.json](2026-09-13/auto_levelup_replay_review_20260913.json) |
| `tools/msw/tests/auto_mixed_job_migration_probe_20260913.json` | [2026-09-13/auto_mixed_job_migration_probe_20260913.json](2026-09-13/auto_mixed_job_migration_probe_20260913.json) |
| `tools/msw/tests/auto_settlement_final_retry_review_20260913.json` | [2026-09-13/auto_settlement_final_retry_review_20260913.json](2026-09-13/auto_settlement_final_retry_review_20260913.json) |
| `tools/msw/tests/campaign_revoke_review_20260913.json` | [2026-09-13/campaign_revoke_review_20260913.json](2026-09-13/campaign_revoke_review_20260913.json) |
| `tools/msw/tests/dimensional_invasion_review_runtime.log` | [undated/dimensional_invasion_review_runtime.log](undated/dimensional_invasion_review_runtime.log) |
| `tools/msw/tests/dimensional_invasion_runtime.log` | [undated/dimensional_invasion_runtime.log](undated/dimensional_invasion_runtime.log) |
| `tools/msw/tests/engraving_refine_review_20260913.json` | [2026-09-13/engraving_refine_review_20260913.json](2026-09-13/engraving_refine_review_20260913.json) |
| `tools/msw/tests/exploration_minigame_maker_review_20260912.json` | [2026-09-12/exploration_minigame_maker_review_20260912.json](2026-09-12/exploration_minigame_maker_review_20260912.json) |
| `tools/msw/tests/facility_upgrade_retry_review_20260913.json` | [2026-09-13/facility_upgrade_retry_review_20260913.json](2026-09-13/facility_upgrade_retry_review_20260913.json) |
| `tools/msw/tests/growth_policy_auto_review_20260913.json` | [2026-09-13/growth_policy_auto_review_20260913.json](2026-09-13/growth_policy_auto_review_20260913.json) |
| `tools/msw/tests/injury_facility_completion_review_20260913.json` | [2026-09-13/injury_facility_completion_review_20260913.json](2026-09-13/injury_facility_completion_review_20260913.json) |
| `tools/msw/tests/injury_remedy_review_20260913.json` | [2026-09-13/injury_remedy_review_20260913.json](2026-09-13/injury_remedy_review_20260913.json) |
| `tools/msw/tests/inventory_dismantle_review_20260913.json` | [2026-09-13/inventory_dismantle_review_20260913.json](2026-09-13/inventory_dismantle_review_20260913.json) |
| `tools/msw/tests/levelup_commit_retry_review_20260913.json` | [2026-09-13/levelup_commit_retry_review_20260913.json](2026-09-13/levelup_commit_retry_review_20260913.json) |
| `tools/msw/tests/lifecycle_cancel_refund_review_20260913.json` | [2026-09-13/lifecycle_cancel_refund_review_20260913.json](2026-09-13/lifecycle_cancel_refund_review_20260913.json) |
| `tools/msw/tests/lifecycle_start_receipt_eviction_probe_20260913.json` | [2026-09-13/lifecycle_start_receipt_eviction_probe_20260913.json](2026-09-13/lifecycle_start_receipt_eviction_probe_20260913.json) |
| `tools/msw/tests/lifecycle_start_retained_retry_review_20260913.json` | [2026-09-13/lifecycle_start_retained_retry_review_20260913.json](2026-09-13/lifecycle_start_retained_retry_review_20260913.json) |
| `tools/msw/tests/loop_unstaged_review_20260913.json` | [2026-09-13/loop_unstaged_review_20260913.json](2026-09-13/loop_unstaged_review_20260913.json) |
| `tools/msw/tests/mail_working_copy_review_20260913.json` | [2026-09-13/mail_working_copy_review_20260913.json](2026-09-13/mail_working_copy_review_20260913.json) |
| `tools/msw/tests/npc_command_normalization_maker_review_20260913.json` | [2026-09-13/npc_command_normalization_maker_review_20260913.json](2026-09-13/npc_command_normalization_maker_review_20260913.json) |
| `tools/msw/tests/objective_claim_cache_review_20260913.json` | [2026-09-13/objective_claim_cache_review_20260913.json](2026-09-13/objective_claim_cache_review_20260913.json) |
| `tools/msw/tests/objective_claim_cycle_review_20260913.json` | [2026-09-13/objective_claim_cycle_review_20260913.json](2026-09-13/objective_claim_cycle_review_20260913.json) |
| `tools/msw/tests/personal_mail_ack_review_20260913.json` | [2026-09-13/personal_mail_ack_review_20260913.json](2026-09-13/personal_mail_ack_review_20260913.json) |
| `tools/msw/tests/promotion_accelerator_deadline_review_20260913.json` | [2026-09-13/promotion_accelerator_deadline_review_20260913.json](2026-09-13/promotion_accelerator_deadline_review_20260913.json) |
| `tools/msw/tests/release_auto_occupancy_review_20260913.json` | [2026-09-13/release_auto_occupancy_review_20260913.json](2026-09-13/release_auto_occupancy_review_20260913.json) |
| `tools/msw/tests/release_reservation_failure_review_20260913.json` | [2026-09-13/release_reservation_failure_review_20260913.json](2026-09-13/release_reservation_failure_review_20260913.json) |
| `tools/msw/tests/retirement_auto_occupancy_review_20260913.json` | [2026-09-13/retirement_auto_occupancy_review_20260913.json](2026-09-13/retirement_auto_occupancy_review_20260913.json) |
| `tools/msw/tests/retirement_claim_retry_review_20260913.json` | [2026-09-13/retirement_claim_retry_review_20260913.json](2026-09-13/retirement_claim_retry_review_20260913.json) |
| `tools/msw/tests/scout_instant_deadline_review_20260913.json` | [2026-09-13/scout_instant_deadline_review_20260913.json](2026-09-13/scout_instant_deadline_review_20260913.json) |
| `tools/msw/tests/scout_instant_job_binding_review_20260913.json` | [2026-09-13/scout_instant_job_binding_review_20260913.json](2026-09-13/scout_instant_job_binding_review_20260913.json) |
| `tools/msw/tests/skill_fragment_exchange_review_20260913.json` | [2026-09-13/skill_fragment_exchange_review_20260913.json](2026-09-13/skill_fragment_exchange_review_20260913.json) |
| `tools/msw/tests/skill_mastery_spend_review_20260913.json` | [2026-09-13/skill_mastery_spend_review_20260913.json](2026-09-13/skill_mastery_spend_review_20260913.json) |
| `tools/msw/tests/unstaged_change_review_20260913.json` | [2026-09-13/unstaged_change_review_20260913.json](2026-09-13/unstaged_change_review_20260913.json) |
| `tools/msw/fixtures/architecture_improvement_audit_20260908.json` | [2026-09-08/architecture_improvement_audit_20260908.json](2026-09-08/architecture_improvement_audit_20260908.json) |
| `tools/msw/fixtures/architecture_improvement_build_20260908.json` | [2026-09-08/architecture_improvement_build_20260908.json](2026-09-08/architecture_improvement_build_20260908.json) |
| `tools/msw/fixtures/architecture_improvement_runtime_20260908.log` | [2026-09-08/architecture_improvement_runtime_20260908.log](2026-09-08/architecture_improvement_runtime_20260908.log) |
| `tools/msw/fixtures/combat_entry_diagnosis_20260908.log` | [2026-09-08/combat_entry_diagnosis_20260908.log](2026-09-08/combat_entry_diagnosis_20260908.log) |
| `tools/msw/fixtures/expedition_header_runtime_20260910.log` | [2026-09-10/expedition_header_runtime_20260910.log](2026-09-10/expedition_header_runtime_20260910.log) |
| `tools/msw/fixtures/exploration_resource_delta_runtime_20260910.json` | [2026-09-10/exploration_resource_delta_runtime_20260910.json](2026-09-10/exploration_resource_delta_runtime_20260910.json) |
| `tools/msw/fixtures/illustrated_loading_runtime_20260910.json` | [2026-09-10/illustrated_loading_runtime_20260910.json](2026-09-10/illustrated_loading_runtime_20260910.json) |
| `tools/msw/fixtures/monthly_pass_runtime_20260910.json` | [2026-09-10/monthly_pass_runtime_20260910.json](2026-09-10/monthly_pass_runtime_20260910.json) |
| `tools/msw/fixtures/objectives_runtime_20260910.log` | [2026-09-10/objectives_runtime_20260910.log](2026-09-10/objectives_runtime_20260910.log) |
| `tools/msw/fixtures/ui_merge_archive_runtime_20260908.log` | [2026-09-08/ui_merge_archive_runtime_20260908.log](2026-09-08/ui_merge_archive_runtime_20260908.log) |
| `tools/msw/fixtures/ui_merge_audit_20260908.json` | [2026-09-08/ui_merge_audit_20260908.json](2026-09-08/ui_merge_audit_20260908.json) |
| `tools/msw/fixtures/ui_merge_build_20260908.json` | [2026-09-08/ui_merge_build_20260908.json](2026-09-08/ui_merge_build_20260908.json) |
| `tools/msw/fixtures/ui_merge_codec_runtime_20260908.log` | [2026-09-08/ui_merge_codec_runtime_20260908.log](2026-09-08/ui_merge_codec_runtime_20260908.log) |
| `tools/msw/fixtures/ui_merge_initial_runtime_20260908.log` | [2026-09-08/ui_merge_initial_runtime_20260908.log](2026-09-08/ui_merge_initial_runtime_20260908.log) |
| `tools/msw/fixtures/ui_merge_runtime_20260908.log` | [2026-09-08/ui_merge_runtime_20260908.log](2026-09-08/ui_merge_runtime_20260908.log) |
| `tools/msw/fixtures/weapon_launch_runtime.log` | [undated/weapon_launch_runtime.log](undated/weapon_launch_runtime.log) |

조사 도구의 이전 경로 `tools/msw/tests/lifecycle_start_receipt_eviction_probe_20260913.py`는 [현재 도구](../../../tools/msw/probes/lifecycle_start_receipt_eviction_probe_20260913.py)로 이동했다. 도구는 이동 직전 원문과 동일하다. 과거 수정 전 보고서의 해시는 해당 시점의 코드에 대한 기록이며 현재 도구 해시와 같다고 가정하지 않는다.
