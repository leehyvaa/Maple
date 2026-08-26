# Maple Soul Hero 몬스터 시각 감사

- 작성일: 2026-08-26
- 대상: `RootDesk/MyDesk/Data/Catalogs/MonsterVisualData.csv`
- 결론: 현재 61행의 `stand/move/hit/die`가 채워져 있어 이번 도입의 수직 슬라이스 추가·교체는 하지 않는다.

## 집계

| 항목 | 결과 |
|---|---|
| 데이터 행 | 61 |
| `standRuid` 공백 | 0 |
| `moveRuid` 공백 | 0 |
| `hitRuid` 공백 | 0 |
| `dieRuid` 공백 | 0 |
| `attackRuid` 열 | 없음. replay가 lunge + `move`로 공격을 표현하므로 추가하지 않음 |
| 보스 행 | 15 |
| `attackSfxRuid` 공백 | 27 |
| `damageSfxRuid` 공백 | 2 |
| `dieSfxRuid` 공백 | 13 |

## 동일 클립 세트

다음 차원 보스 행은 원본 보스와 같은 `stand/move/hit/die` 세트를 재사용한다. 테마 스킨 재사용이며, 전투 규칙·AI와 무관한 표시 중복이다.

| 공유 세트 | 행 |
|---|---|
| Horntail | `boss_horntail`, `boss_dimensional_underwater` |
| Crimson Balrog | `boss_crimson_balrog`, `boss_dimensional_lava` |
| Zakum | `boss_zakum`, `boss_dimensional_snow` |
| Papulatus | `boss_papulatus`, `boss_dimensional_ruins` |
| Mix Golem | `boss_mix_golem`, `boss_dimensional_forest` |

일반 몬스터 61행 안에는 동일 4슬롯 세트가 없다.

## 판정

- 던전 테마별 일반 몬스터와 보스 실루엣은 이미 구분된다.
- SFX 공백은 시각 클립 공백이 아니며, 이번 Soul Hero 시각 수직 슬라이스의 수용 기준이 아니다.
- 레퍼런스 후보를 런타임 CSV에 넣지 않는다. 사용하지 않은 후보는 로딩 대상이 아니다.

## 롤백

행을 추가하거나 RUID를 교체하지 않았으므로 롤백 대상이 없다.
