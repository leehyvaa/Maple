# 부록 02. DB 테이블 명세

> 관련 본문: `2.2 유저 데이터 DB 구조`, `4. 캐릭터 시스템`, `5. 캐릭터 획득 · 육성 시스템`, `6.3 자동 탐험`, `6.4 수동 탐험`

이 문서는 구현용 데이터베이스 초안입니다. 실제 DBMS에 맞춰 타입명은 조정할 수 있지만, 저장해야 하는 정보의 경계는 이 문서를 기준으로 합니다.

## 공통 규칙

- 모든 주요 테이블은 `id`, `created_at`, `updated_at`을 가집니다.
- 보상, 경험치, 부상, 탐험 결과에 영향을 주는 데이터는 서버 DB 또는 서버가 통제하는 저장소에 저장합니다.
- 유저 로컬 PC는 화면 표시와 입력용 임시 상태만 가질 수 있습니다.
- 스냅샷/리플레이처럼 크기가 커질 수 있는 데이터는 초기에는 DB JSON/Blob, 규모가 커지면 오브젝트 스토리지에 저장하고 DB에는 `storage_key`만 둡니다.

## 계정/탐험대

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `users` | `id`, `display_name`, `created_at`, `last_login_at`, `status` | 유저 계정 |
| `expeditions` | `id`, `user_id`, `name`, `level`, `current_alliance_id` | 유저 개인 단위인 탐험대 |
| `user_resources` | `user_id`, `resource_type`, `amount` | 캐릭터 성장 재화, 탐험대 성장 재화, 거점 꾸미기 재화, 연맹 공헌 재화 등 |
| `expedition_progress` | `expedition_id`, `key`, `value_json` | 튜토리얼, 해금 상태, 계정 단위 진행도 |

## 캐릭터

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `characters` | `id`, `user_id`, `name`, `role_label`, `potential`, `ability`, `level`, `exp`, `promotion_count`, `injury_state`, `personality_tag_id`, `unique_skill_id`, `unique_skill_level`, `growth_policy_id`, `status` | 캐릭터 기본 정보. 고유 스킬 레벨은 Lv1~4 |
| `character_stats` | `character_id`, `str`, `agi`, `int`, `vit`, `sense`, `luck` | 6대 기본 스탯. 장비/버프/마법각인은 포함하지 않음 |
| `character_history` | `id`, `character_id`, `event_type`, `payload_json`, `created_at` | 성장 히스토리, 보스 처치, 주요 탐험 기록 |
| `character_bonds` | `character_a_id`, `character_b_id`, `bond_level`, `run_count`, `last_event_at` | 유대 레벨과 관계 기록 |
| `character_affinity` | `character_id`, `affinity_level`, `affinity_exp` | 탐험대장과의 호감도 |

## 스카우트 영입

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `scout_facilities` | `expedition_id`, `level`, `slot_count`, `preferred_growth_policy_id`, `updated_at` | 탐험대의 스카우트 건물 상태. 최대 Lv10, 슬롯 최대 3개 |
| `scout_requests` | `id`, `expedition_id`, `slot_index`, `status`, `building_level_snapshot`, `preferred_growth_policy_id`, `started_at`, `complete_at`, `claimed_at`, `roll_seed`, `roll_result_json`, `result_character_id`, `instant_complete_used` | 진행 중/완료된 스카우트 요청. 시작 시 건물 레벨과 선호 설정을 스냅샷으로 저장 |

## 성장방침/교관

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `growth_policies` | `id`, `user_id`, `character_id`, `policy_type`, `main_stats_json`, `sub_stats_json`, `other_stats_json` | 프리셋 또는 커스텀 성장방침 |
| `coaches` | `id`, `user_id`, `source_character_id`, `coach_trait_stat`, `coach_grade`, `source_ability`, `inherited_skill_id`, `inherited_skill_level`, `inherited_skill_source_type`, `created_at` | 은퇴 캐릭터에서 전환된 교관. 전승 스킬은 은퇴 시 1개 확정 |
| `coach_assignments` | `coach_id`, `character_id`, `assigned_at` | 유닛 1명당 교관 1명 배정. 동일 교관 중복 배정 불가 |

## 스킬

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `skills` | `id`, `name`, `grade`, `skill_kind`, `active_type`, `tags_json`, `weapon_req`, `main_stat_req_json`, `inheritance_allowed`, `effect_json` | 슬롯 스킬/고유 스킬/전승 스킬 공통 마스터 데이터 |
| `character_slot_skills` | `id`, `character_id`, `skill_id`, `slot_index`, `is_active_equipped`, `source_type`, `inherited_skill_level`, `source_coach_id` | 캐릭터가 보유한 슬롯 스킬. 전승 스킬도 슬롯 스킬로 저장 |
| `skill_fragments` | `user_id`, `skill_grade`, `amount` | 슬롯 만석 시 거부된 스킬 파편 |

## 장비

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `equipment_items` | `id`, `user_id`, `equipment_type`, `equipment_level`, `base_options_json`, `special_options_json`, `bound_state` | 무기/방어구/장신구 인스턴스 |
| `character_equipment` | `character_id`, `equipment_type`, `equipment_id` | 캐릭터 장비 슬롯 3개 |
| `equipment_engravings` | `equipment_id`, `stat_type`, `stat_value`, `source_scroll_id`, `applied_at` | 장비당 1개 마법각인 |
| `engraving_scrolls` | `id`, `user_id`, `stat_type`, `amount` | 마법각인 주문서 보유량 |

## 소대/편성

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `squads` | `id`, `user_id`, `name`, `squad_type`, `ai_directive`, `combat_power_snapshot` | 3인 소대 기본 단위 |
| `squad_members` | `squad_id`, `character_id`, `position_index` | 소대원 순서. 기본 탐험은 3명 |

## 던전 마스터 데이터

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `dungeons` | `id`, `name`, `grade`, `theme`, `timeout_turn`, `boss_id`, `map_pool_id` | 던전 정의 |
| `dungeon_maps` | `id`, `dungeon_id`, `name`, `layout_json` | 고정 맵 후보 |
| `dungeon_nodes` | `id`, `map_id`, `node_type`, `position_json`, `links_json`, `base_payload_json` | 노드 그래프와 노드 기능 |
| `monsters` | `id`, `name`, `grade`, `stats_json`, `element_defense_json`, `attack_patterns_json`, `drop_table_id` | 몬스터 데이터. 속성 방어는 `element_defense_json`, 공격 속성/피해 타입은 `attack_patterns_json`에 저장 |
| `drop_tables` | `id`, `entries_json` | 자원/스킬석/장비 드롭 테이블 |

몬스터 속성 방어 필드 예시:

```json
{
  "element_defense": {
    "fire": "neutral",
    "ice": "neutral",
    "electric": "weak",
    "poison": "resist"
  }
}
```

- 속성 키는 `fire`, `ice`, `electric`, `poison`을 사용합니다.
- 속성 방어 값은 `neutral`, `resist`, `weak`, `immune` 중 하나입니다.
- 누락된 속성 키는 `neutral`로 처리합니다.
- 일반 몬스터는 대부분 모든 속성을 `neutral`로 둡니다.
- 속성 몬스터는 보통 `resist` 1개와 `weak` 1개를 가집니다.
- 특수 속성 몬스터는 `immune` 1개와 `weak` 1개를 가집니다.

몬스터 공격 패턴 필드 예시:

```json
{
  "attack_patterns": [
    {
      "id": "claw",
      "name": "할퀴기",
      "damage_type": "physical",
      "element": "none",
      "element_ratio": 0.0
    },
    {
      "id": "fire_breath",
      "name": "화염 숨결",
      "damage_type": "magic",
      "element": "fire",
      "element_ratio": 0.5
    }
  ]
}
```

- `damage_type`은 `physical` 또는 `magic`을 사용합니다.
- `element`는 `none`, `fire`, `ice`, `electric`, `poison` 중 하나를 사용합니다.
- 일반 몬스터 공격은 대부분 `element: none`, `element_ratio: 0.0`으로 둡니다.
- 테마 던전의 속성 몬스터 공격은 기본적으로 `element_ratio: 0.5`를 사용합니다.
- 물리 속성 공격은 최종 피해의 50%를 물리 피해, 50%를 속성 피해로 나눕니다.
- 마법 속성 공격은 최종 피해의 50%를 마법 피해, 50%를 속성 피해로 나눕니다.

## 탐험 실행 데이터

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `dungeon_runs` | `id`, `owner_user_id`, `mode`, `dungeon_id`, `map_id`, `status`, `started_at`, `complete_available_at`, `finished_at`, `random_seed` | 자동/수동 탐험 1건 |
| `dungeon_run_parties` | `id`, `run_id`, `party_type`, `source_user_id`, `squad_snapshot_key`, `current_node_id`, `supply`, `action_gauge`, `mobility`, `status`, `ai_directive` | 내 소대, 비동기 유저 소대, NPC 소대 |
| `dungeon_run_snapshots` | `run_id`, `snapshot_type`, `storage_key`, `snapshot_json`, `expires_at` | 파견 당시 입력 스냅샷 |
| `dungeon_node_states` | `run_id`, `node_id`, `state_json` | 자원 고갈, 몬스터 복구, 탈출 포트 사용 여부 |
| `dungeon_run_actions` | `id`, `run_id`, `party_id`, `turn`, `action_type`, `payload_json`, `result_json` | 수동/자동 행동 로그 |
| `dungeon_run_events` | `id`, `run_id`, `turn`, `event_type`, `payload_json` | 조우, 기습, 붕괴, 폐쇄, 탈출 로그 |
| `dungeon_results` | `run_id`, `party_id`, `result_type`, `resources_json`, `exp_awards_json`, `injuries_json`, `report_json` | 최종 정산 결과 |

## 전투/보스

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `combat_results` | `id`, `run_id`, `node_id`, `combat_type`, `combat_seed`, `engine_version`, `participants_json`, `initial_state_json`, `result_json`, `event_log_key`, `created_at` | 수동/자동 탐험이 공유하는 서버 전투 엔진 실행 결과 |
| `boss_contributions` | `run_id`, `boss_node_id`, `party_id`, `damage_score`, `tank_score`, `heal_score`, `final_contribution` | 보스 공용 공략 기여도 |

## 연맹/최종 콘텐츠

| 테이블 | 주요 컬럼 | 설명 |
|--------|-----------|------|
| `alliances` | `id`, `name`, `description`, `level`, `join_policy` | 연맹 기본 정보 |
| `alliance_members` | `alliance_id`, `user_id`, `role`, `contribution`, `joined_at` | 연맹 구성원 |
| `alliance_events` | `id`, `alliance_id`, `event_type`, `status`, `score_json` | 연맹 대항전 등 |
| `champions_league_entries` | `id`, `season_id`, `user_id`, `squad_ids_json`, `league_type`, `combat_power_snapshot` | 챔피언스 리그 등록 |

## 구현 메모

- 마스터 데이터(`skills`, `dungeons`, `monsters`, `drop_tables`)는 코드 배포와 분리 가능한 설정 데이터로 관리합니다.
- 던전 실행 중 참조되는 캐릭터/장비/스킬은 원본을 직접 읽지 말고 `dungeon_run_snapshots`의 파견 당시 스냅샷을 기준으로 계산합니다.
- 수동 탐험과 자동 탐험은 동일한 서버 권위 전투 엔진을 사용합니다. 자동 탐험 전용 승률/체력 손실 계산기는 별도로 두지 않습니다.
- `combat_seed`는 던전 랜덤 시드와 전투 발생 순번에서 결정적으로 파생하고, `engine_version`과 함께 저장하여 같은 입력으로 결과를 재현할 수 있어야 합니다.
- `event_log_key`는 이동, 타기팅, 평타, 스킬, 피해, 회복, 상태이상 등 전투 이벤트 로그를 가리킵니다. 작은 로그는 DB JSON으로 저장할 수 있고, 커지면 오브젝트 스토리지에 두고 키만 저장합니다.
- 부상/보상/경험치에 영향을 주는 로그는 최소 7일간 상세 보관합니다.
