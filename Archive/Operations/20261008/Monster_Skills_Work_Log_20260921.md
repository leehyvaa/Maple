# 몬스터 스킬·스킬북·전용 이펙트 작업 기록

2026-09-21 · 작업 브랜치: `feature/battleSystem`

## 사용자 목표

몬스터가 사용하는 대표 스킬을 처치 후 같은 스킬북으로 획득하고, 대원이 습득·장착하여 사용한다. 획득한 스킬들을 연계해 시너지를 구성하며, 서로 다른 스킬은 이름과 실제 효과에 맞는 전용 이펙트로 구별한다.

## 이번까지 반영한 내용

| 구분 | 반영 내용 | 현재 한계 |
|---|---|---|
| 스킬 정의 | 몬스터 106종에 1개씩 스킬 배정. 일반 액티브 78·패시브 13·궁극 15. 기존 일반 슬롯 39종과 합쳐 서버 정의 145종 | 몬스터 AI가 같은 공통 정의를 직접 사용하는 연결은 남음 |
| 전투 효과 | 단일·범위·연쇄·연타, 약화·취약·감속·기절·봉인·화상, 방어·회복·보호막·조건부 패시브, 숙련도·리플레이 경로 연결 | 로컬 회귀 검증 범위. Maker 전체 전투 검증 전 |
| 스킬북 드롭 | 106종 대표 책 매핑. 기본 106행·히든 15행을 포함한 스킬북 121행, 전체 드롭 720행. 지급·소모·동일 스킬 습득 경로 연결 | 실제 몬스터 스킬 시전 여부는 드롭 조건으로 검사하지 않음 |
| 침공·차원 보스 | 스킬북 보상 출처 연결 및 기존 파편·결정 중복 지급 방지 | 실제 처치·저장 검증 전 |
| 스킬 시연 | 몬스터 106종 목록, 유형·이름·몬스터·ID 검색, 페이지·이전/다음·반복·순회, 스킬북 확률·수량·등급 정보 표시 | 현재 재생은 기존 대체 클립. 새 원화 및 몬스터/대원 비교 연결 전 |
| 시너지 기획 | 몬스터 사용 → 같은 책 획득 → 대원 사용 → 스킬 간 연계의 의도로 문서 정정 | C번호 조합의 실행 조건·타깃·우선순위 및 추가 규칙 구현·검증 전 |
| 전용 VFX 기획 | 106종의 실루엣·궤적·타격·상태·종료 조건 작성, 이름과 실제 기능 일치 규칙 정리 | 전용 패키지 전체 완성은 아님 |
| RUID 조사 | 기존 부분 후보 52종 보존. 재검색 151개 질의와 부적합 후보의 탈락 사유 기록 | 기존 후보 전체 시각 검수 전 |
| 신규 원화 | 미매칭 48종·출처 보류 6종에 전용 원화 제작. 162 프레임 슬롯, 고유 PNG 137개를 월드 소유 그룹 `D3vBO`의 `sprite/skill`에 등록 | `sprite` 등록이며 완성 `animationclip` 등록·게임 적용은 0종 |

기존 고유 스킬 10계열은 유지한다. 이번 신규 원화 제작으로 전투 수치·드롭률을 바꾸거나, 원화를 기존 전투 RUID 칸에 넣지 않았다.

## 기본 스킬북 확률

부록 12의 출처 등급·종류별 기획값을 적용했다. 성공 시 1권이며 최종 보상 보정 전 확률이다.

| 출처 등급 | 일반 | 엘리트 | 보스 |
|---|---:|---:|---:|
| LOW | 4% | 18% | 35% |
| MID | 6% | 25% | 50% |
| HIGH | 9% | 35% | 65% |
| TOP | 12% | 50% | 80% |

히든의 기존 확률·수량·등급 제한, 일반 재처치 감쇠 규칙과 비스킬 보상은 유지한다. 세부 조건은 [구현 기록](../../../Docs/plan/Monster_Skill_Implementation.md)을 따른다.

## 파일과 편집 기준

- [스킬·시너지 기획](../../../Docs/plan/Monster_Drop_Skills_and_Synergies_Proposal.md), [구현 기록](../../../Docs/plan/Monster_Skill_Implementation.md)
- [전용 이펙트 기획](../../../Docs/plan/Monster_Skill_Unique_VFX_Plan.md), [RUID 매칭 장부](../../../Docs/plan/Monster_Skill_RUID_Mapping.md)
- [원화·프레임별 RUID](../../../Assets/MonsterSkillVFX/README.md), [미리보기](../../../Assets/MonsterSkillVFX/index.html), [등록 원장](../../../Assets/MonsterSkillVFX/manifest.json), [메타데이터 재조회 근거](../../../Assets/MonsterSkillVFX/registration_metadata.json)
- 스킬 정본: `master/monster_skills.json`. 생성기: `tools/msw/builders/generate_monster_skills.cjs`. Maker 데이터: `MonsterSkillData.csv`와 `.userdataset`.
- 실행 기반: `MonsterSkillCatalogLogic`, `MonsterSkillCombatLogic` 및 기존 전투·보상·시연 경로.
- 원화 SVG·PNG와 제작/문서 생성 도구를 함께 보존한다. 등록 원장이 있으면 원화 생성기는 덮어쓰기를 거부한다.

## 검증과 미완료 범위

2026-09-21 푸시 전 재검증:

- 생성기 `--check`: 106종 정합 통과.
- `monster_skill_regression.py`: 로컬 회귀 검사 19개 통과. Python 3.12 임시 환경에 저장소 명시 의존성 `lupa==2.6`을 설치하여 실행.
- `audit_canonical_dungeon_content.cjs`: 통과. 몬스터 106행·드롭 720행 확인.
- `dimensional_invasion_regression.cjs`: 통과.
- 원화 162장: 128×128 RGBA, SHA-256 일치, 스킬 간 동일 이미지 중복 0건. 고유 RUID 137개와 원장 연결 확인.
- 그룹 메타데이터 재조회 137개 성공. `sprite/skill`, 이름, Point/Clamp, 중심 피벗 확인.
- Git 공백 검사 통과. 이 기록은 Maker 빌드·Play 성공을 뜻하지 않는다.

필수 후속 작업은 몬스터의 공통 스킬 사용 연결, 획득 스킬 간 시너지 실행, 전용 VFX 중간 프레임·역할별 클립 제작, 결과 cue·지속·종료 연결, 본부 스킬 시연과 실제 전투 검증이다. UI 검증 진입은 `_UIScreenStateLogic:Navigate("OPEN_SKILL_SHOWCASE", "")`를 따른다.

현재 리소스 업로드 도구에는 animationclip 생성 기능이 없고 Maker 입력 도구는 Play 입력만 지원한다. 공식 가이드의 AnimationClip Editor 타임라인 조립·업로드는 수행하지 못했다. 새 sprite RUID를 완성 클립으로 간주하지 않는다. 이전 작업 당시의 Maker 도구 미연결 기록과 현재 도구의 기능 제한도 구분한다.

## 후속: 실제 RUID 중복 제거 및 적용

2026-09-21: 몬스터 드롭 스킬 106종의 caster/hit/icon을 실제 교체했다. 자체 제작 sprite 54종과 공식 리소스 52종을 사용하며, 실제 사용 RUID는 143개다. 서로 다른 몬스터 스킬 사이의 RUID 중복은 0건이며 기존 SkillVisualData·UniqueSkillEvolutionData와의 교집합도 0건이다. 같은 스킬 안의 역할 간 재사용은 허용한다. 패시브 13종은 hitRuid가 비어 있다.

자체 제작 리소스는 단일 sprite이며 프레임 0을 시전, 프레임 1을 타격(액티브만)·아이콘에 사용한다. 프레임 2를 포함한 연속 애니메이션이나 기획의 전체 시전·유지·종료 패키지를 완성했다는 의미는 아니다. 몬스터 AI의 공통 스킬 실행 연결과 실제 전투의 모든 결과 cue 검증은 남아 있다.

Maker Refresh/build: 오류 0, 기존 경고 17. Play에서 카탈로그 106종 로드·중복 없음, 143개 리소스의 타입 및 실제 로드 완료를 확인했다. Navigate(OPEN_SKILL_SHOWCASE) 진입, 버섯 드롭킥 새 RUID 재생 및 Charge/Hit 종료 로그를 확인했다. 전체 106종의 화면 품질을 개별 실사한 것은 아니다.

정본·생성 CSV·런타임 카탈로그·시연 설명을 갱신했다. 생성기와 카탈로그는 다른 스킬의 시전/타격/아이콘 RUID 재사용을 거부한다. 일반·고유 스킬 상호 간 및 원본 참고 클립의 중복 제거는 이 106종 작업에 포함하지 않았다.

최종 로컬 검증: monster_skill_regression.py 20개 통과(중복 RUID의 원자적 거부 포함), generate_monster_skills.cjs --check 통과, git diff --check 통과.
