# 스킬 아이콘

고유스킬 50종의 기존 공식 아이콘을 기준으로, 아이콘 자리에 들어갔던 전투 애니메이션 미리보기 50종을 전용 정적 그림으로 교체합니다. 고유스킬과 정상적인 공식 스킬 아이콘은 유지합니다.

- 형식: 32×32 RGBA PNG, 둥근 사각 테두리 바깥 모서리 투명, 테두리 안쪽은 공식 아이콘처럼 밝은 배경. 큰 단일 사물 또는 흰 인물이 슬롯 대부분을 채우며, 굵은 외곽선·2~3단계 명암·최소한의 주변 효과로 32px에서도 의미가 보이도록 합니다.
- 제작: 내장 `imagegen`으로 개별 생성하고, 투명 여백을 정리한 뒤 nearest 방식으로 32px에 맞춥니다. 생성 문구와 참조 RUID는 `manifest.json`에 보관합니다.
- 등록: 그룹 **D3vBO**, `sprite/skill`, Point 필터·Clamp·중앙 피벗.
- 정본: `manifest.json`과 PNG. `apply_catalog.py`는 `master/monster_skills.json`·`master/monster_skill_animations.json`의 **iconRuid만** 바꾸고 `master/skill_icons.json`에 정적 원본을 기록합니다. 시전·타격 애니메이션과 게임 효과는 유지합니다.
- 반영: `python -X utf8 Assets/UI/SkillIcons/apply_catalog.py` → `node tools/msw/builders/generate_monster_skills.cjs --publish` → Maker Refresh.
- 검수: `audit.json`은 전체 스킬별 판정입니다. `node tools/msw/builders/build_skill_icon_review.cjs`로 전체 스킬 비교 화면을 다시 생성할 수 있습니다. GameCatalog는 업로드한 정확한 PNG를 사용합니다.

`tools/msw/builders/lib/skill_icons.cjs`는 전 스킬의 독립된 정적 sprite 원본, 크기, PNG 해시와 RUID 중복을 검사합니다. 애니메이션 RUID를 아이콘에 다시 넣으면 생성이 실패합니다.

검증: 전체 스킬 201종의 RUID·PNG 해시가 각각 독립적입니다. 이번 교체의 Maker client 검증에서 전용 50종과 공용 18종 모두 실제 로드되어 32×32임을 확인했습니다. 대표 전용 스킬 HUD 조회 5개와 공용/별칭 조회 21개가 새 RUID와 일치했습니다. 기존 공식 아이콘 151종은 이전 배정을 유지합니다. HTML은 교체 스킬 50개 + 공개 공용 16개를 모두 32px 원본으로 로드하며 JS 오류가 없습니다. 이번 그림 교체 후 아이콘 계약 회귀 4개와 공용 아이콘 별칭·이벤트 연결 회귀를 통과했습니다. 시전·타격 자료와 스킬 효과 수치는 수정 전 자료와 동일합니다.
