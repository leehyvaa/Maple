# 라이브 콘텐츠 추가 런북

이 문서는 로컬 정본 수정과 호스트 검사 절차다. 서비스 게시, 실계정 지급, Maker 반영은 별도 승인 없이 하지 않는다.

## 공통 검사

```powershell
node tools/msw/builders/generate_monster_skills.cjs --check
node tools/msw/builders/build_event_effect_data.cjs --check
node tools/msw/builders/generate_content_datasets.cjs --dry-run
```

`--check` 또는 dry-run은 제품 CSV를 쓰지 않는다. 쓰기 반영은 명시적 `--publish`만 한다. `generate_content_datasets.cjs`는 현재 로케일 키 정렬 진단이 있으면 생성 비교 전에 실패한다. 그 실패는 던전 정본 바이트와 별도로 기록한다.

`build_dungeon_hidden_boss_data.cjs`는 CSV를 쓰지 않는다. 실행하면 `REFUSING_WRITE`로 멈춘다.

## 추가 순서

1. 던전: `master/live_dungeon_catalog.json`에 지원 등급·테마·그래프만 추가한다. 코드의 던전 목록은 수정하지 않는다.
2. 몬스터와 대표 스킬: `master/monsters.json`, `master/monster_skills.json`, 직접 작성 `MonsterDropData.csv`에 1:1 행을 넣는다. 총개수 상수는 없다.
3. 고유 계열: `UniqueSkillEvolutionData.csv`에 5단계, 기존 `behaviorKey`, `generationEnabled`를 넣는다. 새 행동이면 전투 분기와 전용 회귀가 따로 필요하다.
4. 재료·소모품: 원장, 표시 카탈로그, `ItemUseData.csv`. 기존 계정에 줄 초기량은 0이다. MASTERY는 `SKILL_SYSTEM_RULE` / `MASTERY_STONE_EXP`만 재사용한다.
5. 장비: 기존 옵션 계약에 맞는 `optionsJson`. 새 op는 `EquipmentOptionContractLogic`과 소비 코드를 함께 추가하기 전에는 거절된다.
6. 기믹: 기존 op 재조합은 `EventEffectData.csv`만 수정한다. 미지원 op는 `UNSUPPORTED_EVENT_OPERATION`이다.

구형 이관 풀 `SkillLegacyPoolData.csv`는 현재 라이브 목록으로 다시 생성하지 않는다.

## 호스트에서 아직 증명하지 않는 것

Maker Refresh/Build/Play, 실제 애니메이션, 화면 Navigate, 재접속 저장, 서비스 배포, 실계정 쓰기는 이 런북의 통과 조건이 아니다.
