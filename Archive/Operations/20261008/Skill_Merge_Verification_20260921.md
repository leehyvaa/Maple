# 스킬 병합 및 검증 기록 — 2026-09-21

대상: `feature/ui4`의 `5de52bce`와 병합 중인 `origin/develop`의 `713cfea42e20dd72588bd5548a365951d00a99a1`.
충돌 15파일(스크립트 6, 문서 8, CSV 1)을 양쪽 기능을 보존하는 방향으로 정리했다. 커밋은 수행하지 않았다.

## 확정 계약

- 캐릭터 고유스킬: 10계열 × Lv1~5 = 50행. 생성 시 Lv1, 4차 승급 후 Lv5. Lv5는 기존 데이터대로 Lv4의 효과·연출을 복제한 독립 행이다.
- 캐릭터 고유 칸의 과거 ID는 친구 코드의 결정적 10계열 배정으로 교체한다. 레벨은 1~5 범위에서 보존한다.
- 구형 일반 장착 스킬은 종류와 가능한 경우 등급을 유지하는 몬스터 스킬로 교체한다. 빈 슬롯, 기존 몬스터 스킬, 숙련도를 보존한다.
- 일반 획득 풀은 몬스터 스킬 106종. 궁극 15종은 유지하고 나머지는 드롭 몬스터의 `sourceGradeOrder`로 재분류했다. 1~5등급 수는 44/23/17/7/15종이다.
- **고유 전승은 예외**다. 교관은 1~4등급 몬스터 스킬 또는 고유스킬을 전승 대상으로 등록할 수 있다. 고유 전승은 일반 슬롯에 장착되며 `source=INHERITED`인 고유 ID·전수 레벨·출처·숙련도를 자동 교체하지 않는다. 같은 이름의 구형 일반 별칭과 고유 별칭이 겹치면 일반 정의를 먼저 판별한다.

## 일반 레벨업 습득

레벨별 습득 성공률·실패 보정·Lv3 최초 보장은 유지한다. 아래 확률은 성공 이후의 등급 추첨이다.

| 승급 | 1등급 | 2등급 | 3등급 | 4등급 | 5등급 |
|---|---:|---:|---:|---:|---:|
| 0 | 80% | 15% | 5% | 0% | 0% |
| 1 | 0% | 80% | 15% | 5% | 0% |
| 2 | 0% | 0% | 80% | 20% | 0% |
| 3·4 | 0% | 0% | 0% | 100% | 0% |

등급 안에서는 동일 확률로 중복 없는 최대 2개 후보를 제시한다. 무기/성장방침 선호 가중치와 하위 등급 보충은 이 경로에 적용하지 않는다. 습득 여부와 등급을 서로 다른 난수 스트림으로 분리했다. 이미 보유했거나 장착할 수 없는 후보는 제외한다. 5등급은 데이터 로드·후보 생성·선택 확정에서 차단한다. 교관 전수의 성공률은 별도이며 고유 전승을 일반 랜덤 후보로 섞지 않는다.

미결 `SKILL_CHOICE`의 구형 일반 후보를 정규화하고 과거 일반 궁극 후보는 4등급으로 교체한다. 고유 전승 후보, 미결 선택 수, 확정된 과거 기록은 보존한다.

## 병합 시 보존한 동작

- 우리 코드의 고유 진화 예약 시각·빈 틱 건너뛰기 수정, 명중 실패/무적 cue, 독립 타격 이펙트와 사망/종료 대기.
- 친구 코드의 몬스터 스킬·드롭 스킬북, 패시브 이펙트 분리, 시연 목록/필터.
- 재생 업데이트 루프는 한 번만 수행하며 배속·일시정지를 공유한다. 몬스터 스프라이트의 스킬 연출 시작과 패시브 정리도 연결했다.
- 합쳐진 전투 규칙 버전은 `placement-hex-56-monster-skills-v10`. 구 리플레이는 재시뮬레이션하지 않고 기존 호환 정책을 따른다.

## 검증 결과

호스트에서는 실제 mLua 메서드와 CSV를 실행하고 네이티브 포트만 대체했다. Maker와 동일한 실행 환경이라는 뜻은 아니다.

| 검사 | 통과 |
|---|---:|
| `level_up_monster_skill_regression.py` | 9 |
| `skill_retirement_regression.py` | 5 |
| `monster_skill_regression.py` | 20 |
| `content_manifest_startup_regression.py` | 10 |
| `growth_settlement_review_regression.py` | 4 |
| `combat_evolution_deadline_regression.py` | 8 |
| `combat_effect_lifetime_regression.py` | 7 |
| `passive_presentation_regression.py` | 6 |

총 69건 통과. 몬스터 생성기 `--check`는 106행 정합성을 확인했다. 새 검사에는 모든 승급의 100개 백분위 경계, 성공한 판정의 등급 분포, 동일 등급 균등 후보, 궁극 차단, 미결 후보 이행, 고유 전승 등록/장착/중복 방지/보존이 포함된다.

Maker Refresh → Build → Play 실행 후 빌드 오류 0, 경고 36이었다. 기록한 실행 로그의 오류는 0이며 시작 스모크에서 성능 경고 1건(`worstRunMs=371`)이 있었다.

실제 Maker 긍정 로그:

```text
DE-TEST MERGE_CATALOG_PASS uniqueStages=50 monsterSkills=106
DE-TEST MERGE_FINAL_GRADE_PASS promotion=0
DE-TEST MERGE_FINAL_GRADE_PASS promotion=1
DE-TEST MERGE_FINAL_GRADE_PASS promotion=2
DE-TEST MERGE_FINAL_GRADE_PASS promotion=3
DE-TEST MERGE_FINAL_GRADE_PASS promotion=4
DE-TEST MERGE_MIGRATION_PASS inheritance=preserved mastery=preserved idempotent=true
DE-TEST MERGE_INHERITANCE_PASS registered=true equipped=true preserved=true
DE-UI OWNER_INVARIANT_OK layer=MODAL screen=SKILL_SHOWCASE modalCount=1
DE-TEST MERGE_SHOWCASE_PASS entries=156 monsterFilter=106 passive=skill_monster_mon_slime
DE-SHOWCASE PASSIVE key=skill_monster_mon_slime trigger=MONSTER_PROC played=true
DE-PASSIVE EFFECT_END skill=skill_monster_mon_slime native=true
DE-TEST MERGE_UNIQUE_SHOWCASE_PASS uniqueFilter=50 stage5=unique_v2_vitality_s5
DE-SHOWCASE PLAY native=true key=unique_v2_vitality_s5 clip=0
```

시연은 `Navigate("OPEN_SKILL_SHOWCASE", "")`로 진입해 소유권을 확인하고 실제 버튼에 연결된 Select/Family 경로를 사용했다. 스크린샷이나 물리 클릭 검증은 하지 않았다. 전수 등록·장착 시험은 분리된 임시 테이블로 수행했다. Maker 시작은 기존 계정 부트스트랩을 실행하므로 보유 스킬 마이그레이션과 기존 저장 경로의 커밋도 실행됐다.

범위: Maker에서 50단계 전투 전수 fixture와 후보 전수 실행의 완료 로그는 확보하지 못했다. 카탈로그·승급 확률·마이그레이션·고유 전승 등록/장착·UI 연출 표본의 확인과 구분한다. 고유 전승의 신규 10계열 효과 발동/MP 공유 정책은 기존 개발 명세의 미정 항목이며 이번 병합에서 새로 설계하지 않았다. 검증 후 Maker는 편집 모드로 돌려놓았다.
