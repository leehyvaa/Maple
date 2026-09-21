# 몬스터 스킬 106종 RUID 후보 매칭 장부

작성일: 2026-09-18 · 갱신: 2026-09-21 · **54종 전용 원화 등록 / 게임 데이터 미적용 / 완성 클립 검증 전**

## 1. 결과와 읽는 방법

현재 **기존 부분 후보 52종, 전용 원화 프레임 등록 54종**이다. 기존 미매칭 48종과 출처 보류 6종을 신규 제작으로 보완했다. 54종에 3개 프레임 슬롯(162장)을 마련하고 같은 스킬 안의 동일 이미지를 공유해 **고유 PNG 리소스 137개**를 현재 월드 소유 그룹의 sprite/skill에 등록했다.

**완성 애니메이션 패키지 0종, 게임 적용 0종**이다. 신규 RUID는 sprite이며 animationclip이 아니다. 원화 실루엣은 검토했으나, 문서의 전체 시전·타격·유지·종료 연출과 실제 결과 cue 연결은 남아 있다. 미매칭 원화 보완을 전체 전용 이펙트 완성으로 해석하지 않는다.

- **부분 후보 (52)**: 기존 공식 리소스 재료 후보. 전체 패키지 검수 필요.
- **전용 원화 등록 (54)**: 실제 발급된 sprite RUID와 PNG·SVG·해시 확보. 클립 조립 전.
- 종전 출처 보류 후보는 근거 JSON의 previousSearchCandidate에 보존했다. 새 원화의 출처는 프로젝트 자체 제작 소스다.
- [프레임별 RUID·제작 결과](../../Assets/MonsterSkillVFX/README.md), [전체 미리보기](../../Assets/MonsterSkillVFX/index.html), [등록 원장](../../Assets/MonsterSkillVFX/manifest.json).

AI_KO 태그는 검색 서버가 생성한 설명이며 실제 이미지 판독의 증거가 아니다. 프레임 수는 상세 API의 배열 길이이고 초 단위 재생 길이가 아니다. 기본 크기는 API 메타데이터이며 개별 프레임 크기·피벗은 다를 수 있다. 미리보기 링크는 원본 GIF 확인용이다.

## 2. 매칭 원칙과 중복 검사

- [106종 전용 이펙트 기획](Monster_Skill_Unique_VFX_Plan.md)의 이름·실루엣·기능 제한을 유지한다. 후보에 맞추어 스킬명을 바꾸거나 기능을 추가하지 않는다.
- 같은 스킬을 몬스터와 대원이 사용할 때 같은 최종 패키지를 쓴다. 서로 다른 skillId에는 주 클립을 중복 배정하지 않는다.
- 현재 고유 10계열의 UniqueSkillEvolutionData, 일반 스킬의 SkillVisualData, 공통 자산 PresentationAssetData의 RUID와 대조했다. 후보 간 RUID 중복 0건, 이 세 파일과의 RUID 충돌 0건이다. 형태·동일 이미지 재등록 중복 검수는 남아 있다.
- body stand/move/hit1/die1을 스킬 효과로 배정하지 않았다. skill 팩의 mob 경로는 대상 부착 연출일 수 있으므로 몬스터 본체 hit1과 구별한다. 차원문 같은 소환 객체는 별도 내용 검수가 필요하다.
- 검색의 effect 타입은 오디오이므로 후보에서 제외했다. 팩 ID·아이콘 RUID도 전투 클립 칸에 넣지 않는다.
- 현재 게임의 106종 ALTERNATIVE 상태와 기존 RUID는 유지한다. 이번 장부의 부분 후보를 곧바로 전용 이펙트 완료로 승격하지 않는다.

## 3. 106종 매칭표

각 번호는 원본 기획서의 VFX-M 번호다. 출처·크기·프레임·미리보기는 다음 절에서 같은 번호로 연결된다. 빈 역할은 다른 스킬의 범용 클립으로 자동 보충하지 않는다.

| 번호 / 스킬 / skillId | 상태 · 제안 역할 | 후보 RUID | 추가 제작·검수 |
|---|---|---|---|
| VFX-M001 · **말랑한 완충**<br>`skill_monster_mon_slime` | 전용 원화 등록 · 클립 조립 전 | `44387d0bee7c4f3295aa9b95704f2381` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M002 · **버섯 드롭킥**<br>`skill_monster_mon_orange_mushroom` | 전용 원화 등록 · 클립 조립 전 | `d358007b838041a0b48edafc97df44e4` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M003 · **쇠약 포자**<br>`skill_monster_mon_green_mushroom` | 전용 원화 등록 · 클립 조립 전 | `c1e97116fe5d4aa7b2497a2cb5e9b5ff` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M004 · **뿔 조준탄**<br>`skill_monster_mon_horned_mushroom` | 부분 후보 · 타격 | `ba8294a21ebc46ff973720b12a95f34b` | 뿔 형태 부분 후보. 직선 탄두와 단일 적중 분리 필요 |
| VFX-M005 · **뿌리 매복**<br>`skill_monster_mon_stump` | 부분 후보 · 타격 | `92b6cd95184d471383ddfc3e19cce57f` | 흙 솟음 부분 후보. 뿌리 갈고리 추가 제작 |
| VFX-M006 · **암흑 뿌리장**<br>`skill_monster_mon_dark_stump` | 전용 원화 등록 · 클립 조립 전 | `b1ec50a32be349c38980b65e18ce8254` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M007 · **대지의 철권**<br>`skill_monster_boss_mix_golem` | 부분 후보 · 타격 | `c300180177b34a5ca24e4c5074551592` | 암석 충격 부분 후보. 층상 주먹과 주대상 기절 분리 |
| VFX-M008 · **균열 압쇄**<br>`skill_monster_boss_dimensional_forest` | 부분 후보 · 타격 | `a57b2b9413674f93af076bbf95d509ea` | 균열 부분 후보. 마주 닫히는 절벽 추가 제작 |
| VFX-M009 · **포식자의 분쇄**<br>`skill_monster_mon_forest_evil_eye_elite` | 전용 원화 등록 · 클립 조립 전 | `a7344e0635534bf7a2cfd99f8f8afeb3` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M010 · **포식 돌진**<br>`skill_monster_mon_forest_evil_eye` | 전용 원화 등록 · 클립 조립 전 | `afc919237dca4e3cb3dc0b3611cdfb92` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M011 · **저주의 응시**<br>`skill_monster_mon_forest_curse_eye_elite` | 부분 후보 · 표식 도입 | `141fa09846db4bb19b5721cf17a535db` | 균열 눈 부분 후보. 취약 지속 표식 추가 제작 |
| VFX-M012 · **저주 비늘**<br>`skill_monster_mon_forest_curse_eye` | 전용 원화 등록 · 클립 조립 전 | `a73fca86b5ad48dfb0389568c528f918` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M013 · **암석 봉쇄**<br>`skill_monster_mon_forest_mix_golem_elite` | 부분 후보 · 타격 | `540ab29fd6f642dbab082cc8b9433c6f` | 벽돌 솟음 부분 후보. 서로 맞물리는 두 빗장 제작 |
| VFX-M014 · **혼합 암석피부**<br>`skill_monster_mon_forest_mix_golem` | 전용 원화 등록 · 클립 조립 전 | `343568bf10d04243bb13c64e394c52cd` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M015 · **구리 송곳니**<br>`skill_monster_mon_forest_copper_drake_elite` | 전용 원화 등록 · 클립 조립 전 | `341c6f8ce9dc44808c6a463114e55820` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M016 · **구리 비늘**<br>`skill_monster_mon_forest_copper_drake` | 전용 원화 등록 · 클립 조립 전 | `67559948ef9e4e28bc3e64488b6de8b9` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M017 · **서리 사냥꾼의 포효**<br>`skill_monster_mon_forest_wild_kargo_elite` | 부분 후보 · 시전 | `2ba56ab60ac04120b4b65d12a8de09f7` | 냉기 맹수 부분 후보. 포효 1회와 감속 표시 분리 |
| VFX-M018 · **잿빛 날개**<br>`skill_monster_mon_forest_jr_balrog_elite` | 부분 후보 · 방어 발동 | `e5de814392834d32bf688fdd08dd4f68` | 어두운 날개 부분 후보. 방어 지속 외곽선 추가 |
| VFX-M019 · **균열 탐지파**<br>`skill_monster_invader_g1_scout` | 전용 원화 등록 · 클립 조립 전 | `d7d8304588284c48a272086678deffd9` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M020 · **약탈자의 조준**<br>`skill_monster_invader_g1_raider` | 부분 후보 · 조준 | `af6bac609e1549e58eb0208d2d21b73f` | 사각 조준선 후보. 발사와 단일 적중 추가 |
| VFX-M021 · **집행 낙인**<br>`skill_monster_invader_g1_elite` | 부분 후보 · 취약 표식 | `fbf390036fa64466a778b75bbc5948d1` | 사각 문양 후보. 취약 지속시간과 부착 위치 검수 |
| VFX-M022 · **발화 표식**<br>`skill_monster_mon_red_drake` | 전용 원화 등록 · 클립 조립 전 | `84f8fbe62adc4dd7800f06b98d71f56e` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M023 · **암흑 충각**<br>`skill_monster_mon_dark_drake` | 부분 후보 · 타격 | `cca9db1c02e141db82cb1709476d315b` | 검붉은 수정 부분 후보. 전방 충각 실루엣 제작 |
| VFX-M024 · **열풍 창격**<br>`skill_monster_mon_red_centaur` | 부분 후보 · 시전 | `0a677798d89042e0bd09db3a225cc0bc` | 창 잔상 부분 후보. 열풍과 실제 1타 범위 표현 추가 |
| VFX-M025 · **용의 과열**<br>`skill_monster_mon_manon` | 부분 후보 · 강화 발동 | `e6ef9054835849f1b4dd660dd827bb9f` | 붉은 용 형상 부분 후보. 공격처럼 보이지 않게 강화 외곽선 제작 |
| VFX-M026 · **지옥 분화**<br>`skill_monster_boss_crimson_balrog` | 부분 후보 · 타격 | `809f9080e1c240658953b7e9af3a9c2d` | 불기둥 부분 후보. 실제 3타 큐에 분리하고 화상 유지 금지 |
| VFX-M027 · **꺼지지 않는 심지**<br>`skill_monster_mon_fire_pyrope` | 전용 원화 등록 · 클립 조립 전 | `87b2604188f5423aab4f518adcbdb92a` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M028 · **멧돼지 박치기**<br>`skill_monster_mon_wild_boar` | 전용 원화 등록 · 클립 조립 전 | `8484bbf7caa643d38ac16d9bbd4f4dcb` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M029 · **불타는 엄니**<br>`skill_monster_mon_fire_boar` | 전용 원화 등록 · 클립 조립 전 | `c13d44836ca64fe494b33b34609972cf` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M030 · **비룡 발톱**<br>`skill_monster_mon_drake` | 부분 후보 · 타격 | `ef7a2162736b473384d8a0f5b669a330` | 발톱 부분 후보. 비룡 실루엣과 실제 2타 동기화 필요 |
| VFX-M031 · **철갑 축전**<br>`skill_monster_mon_iron_mutt` | 부분 후보 · 축전 발동 | `cacfba0787ef49c8a95bad80614d25fe` | 금속 결합 부분 후보. 저장 단계와 다음 기본 공격 방출 추가 |
| VFX-M032 · **잿불 폭발**<br>`skill_monster_mon_fallen_imp` | 전용 원화 등록 · 클립 조립 전 | `964d73fda43c41e388309ce4fbec39b4` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M033 · **마그마 파동**<br>`skill_monster_boss_jr_balrog` | 부분 후보 · 타격 | `ee5623e8a1484333a899545ad07469fd` | 용암 부분 후보. 수평 능선은 별도 제작하고 1타 유지 |
| VFX-M034 · **차원 분화**<br>`skill_monster_boss_dimensional_lava` | 전용 원화 등록 · 클립 조립 전 | `d1ad4c9ba0aa413d8df02b9cb15277f5` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M035 · **작열 핵탄**<br>`skill_monster_mon_lava_fire_stone_ball` | 부분 후보 · 타격 | `0ae01124c2294b8d8a620ab6f02da4e0` | 화염 적중 부분 후보. 핵탄 투사체와 취약 표식 추가 |
| VFX-M036 · **용염 낙인**<br>`skill_monster_mon_lava_red_drake_elite` | 전용 원화 등록 · 클립 조립 전 | `e112215fd4c04dbdae7dea705cd0dade` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M037 · **작은 불숨**<br>`skill_monster_mon_lava_red_drake` | 전용 원화 등록 · 클립 조립 전 | `e00cfb4edb0146e997cb3e288a3d1a3c` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M038 · **응축 화염폭탄**<br>`skill_monster_mon_lava_fire_bomb_elite` | 전용 원화 등록 · 클립 조립 전 | `fb493384ff6847ee8d206c922209d3a5` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M039 · **불씨 수류탄**<br>`skill_monster_mon_lava_fire_bomb` | 전용 원화 등록 · 클립 조립 전 | `1866cb1bc8e94967b13b747ec60f9924` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M040 · **해적의 철벽 룬**<br>`skill_monster_mon_lava_pirate_elite` | 부분 후보 · 방어 발동 | `00ae467b50df468b899607774f6015b2` | 닻 부분 후보. 공격형 원본을 방어 룬으로 그대로 사용 금지 |
| VFX-M041 · **해적의 경계**<br>`skill_monster_mon_lava_pirate` | 전용 원화 등록 · 클립 조립 전 | `c0342be8c6714ab1a21e45f30795c9cf` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M042 · **심층 마력 교란**<br>`skill_monster_mon_lava_deep_buffoon_elite` | 부분 후보 · 봉인 도입 | `59528c52197d4d8e84c8d8de0196b5a8` | 톱니 부분 후보. 멈춤·깨짐 및 봉인 표식 제작 |
| VFX-M043 · **마력 찌르기**<br>`skill_monster_mon_lava_deep_buffoon` | 부분 후보 · 타격 | `fa43c1e478c94d8499646eeadc7540e1` | 마력 가시 부분 후보. 단일 찌르기와 봉인 표식 추가 |
| VFX-M044 · **화염견 충돌**<br>`skill_monster_mon_lava_fire_dog_elite` | 전용 원화 등록 · 클립 조립 전 | `2af2b3e84213438db5715619aa197e3f` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M045 · **심해 압력포**<br>`skill_monster_mon_lava_pianus_elite` | 부분 후보 · 타격 | `2e64d1aa15e5468196879831bceeb6bb` | 물 적중 부분 후보. 압축 포탄과 약화 표시 제작 |
| VFX-M046 · **공허 추적 낙인**<br>`skill_monster_invader_g2_scout` | 전용 원화 등록 · 클립 조립 전 | `ba16ad2cd98b47ab93abc957c8fb5035` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M047 · **공허 관통사격**<br>`skill_monster_invader_g2_raider` | 부분 후보 · 투사체 | `bced169e3de443e286676577368ac303` | 어두운 탄환 부분 후보. 1명 적중 후 종료하고 관통하지 않음 |
| VFX-M048 · **침공 명령**<br>`skill_monster_invader_g2_elite` | 부분 후보 · 강화 발동 | `822114dde43b4fd1a2a7c0e0b5710e6d` | 깃발 부분 후보. 본인 강화로만 표시하고 아군 버프 오해 방지 |
| VFX-M049 · **심연의 재생**<br>`skill_monster_invader_g4_scout` | 전용 원화 등록 · 클립 조립 전 | `0f74b1e7f857434cab3a1574b58538f2` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M050 · **수호 룬**<br>`skill_monster_mon_stige` | 부분 후보 · 방어 발동 | `85892d0668324190bd34397d0b412909` | 박쥐 날개·문자 부분 후보. 물리 방어 지속 표시 필요 |
| VFX-M051 · **마력 분쇄권**<br>`skill_monster_mon_dark_stone_golem` | 전용 원화 등록 · 클립 조립 전 | `26c8ece04ae940aa9646526227981465` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M052 · **압쇄 이빨**<br>`skill_monster_mon_evil_eye` | 전용 원화 등록 · 클립 조립 전 | `4c3ac0bd109a44a299bd551b5ced6833` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M053 · **망령의 봉인**<br>`skill_monster_mon_jr_wraith` | 전용 원화 등록 · 클립 조립 전 | `4c1fd2373aef495a82764af4d03607c4` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M054 · **망각의 파동**<br>`skill_monster_boss_skelegon` | 전용 원화 등록 · 클립 조립 전 | `964cc4f0753b419d92f7d1fbdde4ae4a` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M055 · **봉마 참격**<br>`skill_monster_mon_thanatos` | 부분 후보 · 타격 | `6f5989a9732948c4838a6bf5019c543c` | 부적 부분 후보. 참격 실루엣 추가 제작 |
| VFX-M056 · **시간의 함몰**<br>`skill_monster_boss_papulatus` | 전용 원화 등록 · 클립 조립 전 | `85dfa584805448709642655dd5cbcf23` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M057 · **악의의 시선**<br>`skill_monster_mon_curse_eye` | 부분 후보 · 약화 도입 | `540d05529dea47b684abdfbdad406611` | 눈 형상 부분 후보. 저주의 응시와 실루엣·궤적 차별화 추가 |
| VFX-M058 · **바나나 투척**<br>`skill_monster_mon_lupin` | 부분 후보 · 투사체 | `2821dbf936f04e43a441f6b6d110aad2` | 회전 바나나 후보. 포물선 이동과 1회 적중을 별도 연결 |
| VFX-M059 · **부패 바나나**<br>`skill_monster_mon_zombie_lupin` | 전용 원화 등록 · 클립 조립 전 | `361f5ea088fc4bfc8ec5cc98d64328cf` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M060 · **돌주먹**<br>`skill_monster_mon_stone_golem` | 부분 후보 · 시전 | `b42e730969a0462fa8541ba728877ba2` | 돌손 부분 후보. 마법 구체 없이 수평 주먹으로 표현 가능한지 검수 |
| VFX-M061 · **냉안 파동**<br>`skill_monster_mon_cold_eye` | 부분 후보 · 타격 | `0662626356534aa7acb8a008d29fc207` | 눈꽃 부분 후보. 눈 실루엣 파면 추가, 감속 표식 금지 |
| VFX-M062 · **차원 왜곡**<br>`skill_monster_boss_dimensional_ruins` | 부분 후보 · 시전 | `7eeda3e4ef51433ca41947597d0f61b1` | 사각 역장 부분 후보. 판 접힘 제작, 순간이동 금지 |
| VFX-M063 · **암석 탄환**<br>`skill_monster_mon_ruins_stone_ball` | 전용 원화 등록 · 클립 조립 전 | `7e53e2d5e9bc4bbb9630d1cf9c82e273` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M064 · **어둠의 온기**<br>`skill_monster_mon_ruins_dark_leatty` | 부분 후보 · 방어 발동 | `ada62a58501e431d8601e09288565ecb` | 어두운 안개 부분 후보. 회복 없이 방어 윤곽으로 제작 |
| VFX-M065 · **여우불 삼연격**<br>`skill_monster_mon_ruins_samiho_elite` | 전용 원화 등록 · 클립 조립 전 | `13238abf074f43ec924a689648374e13` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M066 · **여우불**<br>`skill_monster_mon_ruins_samiho` | 부분 후보 · 투사체 | `c24459ea426341e0afe3b0807d76870c` | 꼬리 달린 여우불 후보. 단일 S자 궤적 검수 및 1타 연결 |
| VFX-M067 · **도깨비 방망이**<br>`skill_monster_mon_ruins_blin_elite` | 전용 원화 등록 · 클립 조립 전 | `17a4b5c5689a4c3dbb1de0c35f8b3146` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M068 · **도깨비 재주**<br>`skill_monster_mon_ruins_blin` | 전용 원화 등록 · 클립 조립 전 | `8149dee1e68346b688c633fec608153b` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M069 · **죽음의 숨결**<br>`skill_monster_mon_ruins_coolie_zombie_elite` | 부분 후보 · 약화 도입 | `832edb63832a445285a7212c89ecc8d5` | 해골 안개 부분 후보. 직접 타격 없이 호흡·약화 표현으로 제한 |
| VFX-M070 · **썩은 손아귀**<br>`skill_monster_mon_ruins_coolie_zombie` | 전용 원화 등록 · 클립 조립 전 | `e7be317cde7a49dcba2062d8ab143f7c` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M071 · **봉인 룬 폭쇄**<br>`skill_monster_mon_ruins_eliza_elite` | 부분 후보 · 봉인 대상 강조 | `104ba1d23535458396575ba529fd2ac9` | 룬 부분 후보. 파편꽃 별도 제작, 봉인 해제처럼 표현 금지 |
| VFX-M072 · **엘리쟈의 봉인**<br>`skill_monster_mon_ruins_eliza` | 전용 원화 등록 · 클립 조립 전 | `ae63ee2aa44c43c2bc2ea1f29115577c` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M073 · **악마의 꼬리**<br>`skill_monster_mon_ruins_crimson_balrog_elite` | 부분 후보 · 시전 | `0331523714ae480ebc4120a8b3228714` | 갈고리 부분 후보. 꼬리 곡선 제작 및 1타 연결 |
| VFX-M074 · **사신의 봉마검**<br>`skill_monster_mon_ruins_thanatos_elite` | 부분 후보 · 타격 | `251e9c11a1aa4f61950cb2d6426949c4` | 어두운 검 부분 후보. 해골 반사와 봉인 검흔 제작 |
| VFX-M075 · **빙판 돌진**<br>`skill_monster_mon_dark_pepe` | 부분 후보 · 시전 | `0c8c8e6462264e00baaa4c6279a9a997` | 냉기 궤적 부분 후보. 낮은 빙판 궤적으로 재구성 필요 |
| VFX-M076 · **합동 급강하**<br>`skill_monster_mon_yeti_pepe` | 전용 원화 등록 · 클립 조립 전 | `372c7fdd302c4ba8aa5eb2f11bc5cfbb` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M077 · **혹한의 예고**<br>`skill_monster_mon_hector` | 전용 원화 등록 · 클립 조립 전 | `bb76fbb279214217b5236efc5710a905` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M078 · **빙벽 강타**<br>`skill_monster_mon_dark_yeti` | 전용 원화 등록 · 클립 조립 전 | `9ab1ba29133c4cb1ab924a4eb1bd9638` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M079 · **절대 빙벽**<br>`skill_monster_boss_zakum` | 전용 원화 등록 · 클립 조립 전 | `ef18ac61ddf04ede90ebbc59f49a09bc` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M080 · **영도의 물결**<br>`skill_monster_mon_blue_centaur` | 전용 원화 등록 · 클립 조립 전 | `ac1b4e19f6224351bd9b7ddcc02428d4` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M081 · **설원의 추격**<br>`skill_monster_mon_white_fang` | 전용 원화 등록 · 클립 조립 전 | `13bc6b40eab24a91a446b84a8750a8d7` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M082 · **얼어붙은 집념**<br>`skill_monster_mon_coolie_zombie` | 전용 원화 등록 · 클립 조립 전 | `fe62a7dedf0d4c8583b28e63b614c856` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M083 · **눈뭉치 드롭**<br>`skill_monster_mon_jr_yeti` | 부분 후보 · 시전 | `38da27636e00492a8ea8528fb3b14f00` | 눈덩이 부분 후보. 단일 낙하와 눈가루 1타 분리 필요 |
| VFX-M084 · **서리 이빨**<br>`skill_monster_mon_ice_drake` | 전용 원화 등록 · 클립 조립 전 | `f6c8439357f04a688fabe3ecf6b123ac` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M085 · **서리 돌풍**<br>`skill_monster_mon_yeti` | 전용 원화 등록 · 클립 조립 전 | `91ca3df2e6564100a1884ef548cdcee6` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M086 · **눈사태 포효**<br>`skill_monster_boss_snowman` | 부분 후보 · 타격 | `cd9797ec4032419ab8f22f458d451a00` | 눈사태 후보. 1회 파면과 주대상 기절만 연결 |
| VFX-M087 · **차원 눈보라**<br>`skill_monster_boss_dimensional_snow` | 전용 원화 등록 · 클립 조립 전 | `85be5aec47ab4d819ae4da0b86989483` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M088 · **침식 추격**<br>`skill_monster_invader_g3_scout` | 부분 후보 · 시전 | `cd439c6df64545f2b0c3a2a0eecba4cf` | 어두운 궤적 부분 후보. 갈퀴·침식 표식 추가 |
| VFX-M089 · **침식 냉기포**<br>`skill_monster_invader_g3_raider` | 부분 후보 · 타격 | `1802028ec8cd4767b042c83a475f6564` | 냉기 적중 부분 후보. 분절 포신·탄판 제작 |
| VFX-M090 · **감독관의 위압**<br>`skill_monster_invader_g3_elite` | 전용 원화 등록 · 클립 조립 전 | `48d0f42107be42cea2fcb81973aa68f7` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M091 · **심연 빙참**<br>`skill_monster_invader_g4_elite` | 부분 후보 · 타격 | `d7abae02f8f3407c8c03cc76c7aecd45` | 얼음 칼날 부분 후보. 빈 ㄱ자 실루엣 제작, 빙결 표식 금지 |
| VFX-M092 · **삼두 용성**<br>`skill_monster_boss_horntail` | 부분 후보 · 시전 | `aa3784d325b046c0866a395ca4cb6437` | 세 별빛 부분 후보. 삼두 용 실루엣 제작 및 실제 3타 연결 |
| VFX-M093 · **뼈갑옷**<br>`skill_monster_mon_bonefish` | 전용 원화 등록 · 클립 조립 전 | `b2b1544e2606457da1b30c0ce12656cd` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M094 · **해류 연쇄**<br>`skill_monster_mon_shark` | 부분 후보 · 연쇄 이동 | `7436a933545d41eba1b7e82ea21186a1` | 상어·물보라 부분 후보. 대상 간 물 리본과 80% 감쇠 순서 추가 |
| VFX-M095 · **침묵의 날갯짓**<br>`skill_monster_mon_blood_harp` | 부분 후보 · 시전 | `b26300be00ae4179b2ba38175fbdc392` | 붉은 깃털 부분 후보. 봉인 표시 별도 제작, 회복/출혈 연출 금지 |
| VFX-M096 · **갑각 돌진**<br>`skill_monster_mon_krilla` | 전용 원화 등록 · 클립 조립 전 | `eba0e4cf360147808a6919f2051ea0ca` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M097 · **심해 포식**<br>`skill_monster_boss_leviathan` | 부분 후보 · 타격 | `fdd33381bc0c4abeaa96a5a6726a86e1` | 물고기 입 부분 후보. 심해 원형 아가리 제작, 흡인·즉사 표현 금지 |
| VFX-M098 · **사각 찌르기**<br>`skill_monster_mon_cyti` | 전용 원화 등록 · 클립 조립 전 | `50d302f0b8e346edb519b3823e8cf402` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M099 · **촉수 연타**<br>`skill_monster_mon_octopus` | 전용 원화 등록 · 클립 조립 전 | `aae60f8c9c49404db875ddb7b1e0441f` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M100 · **단단한 껍질**<br>`skill_monster_mon_krapi` | 부분 후보 · 보호막 발동 | `eb63a5c160a5420fa54ebe14ee61cf4f` | 조개 모티프 부분 후보. 공격 섬광 원본 그대로 방어 연출로 사용 금지 |
| VFX-M101 · **집게 끊기**<br>`skill_monster_mon_cickle` | 전용 원화 등록 · 클립 조립 전 | `c9d9c7c7cbc746c59057e0462fa4a677` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M102 · **외계 광선**<br>`skill_monster_mon_martian` | 부분 후보 · 시전 | `35c59858c44e47e188eaf38395446029` | UFO 광선 부분 후보. 렌즈와 단일 직선 빔 구성 필요 |
| VFX-M103 · **역류**<br>`skill_monster_mon_kappa` | 전용 원화 등록 · 클립 조립 전 | `f3b02838187a41a9a4a87c1bfffbd673` (sprite, 대표 프레임) | 전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음. |
| VFX-M104 · **소용돌이 결박**<br>`skill_monster_boss_water_spirit` | 부분 후보 · 타격 | `20f2f3cacd1d43e2bd8cffa3c7f49535` | 물보라 부분 후보. 수직 물끈·주대상 매듭 제작 |
| VFX-M105 · **차원 해일**<br>`skill_monster_boss_dimensional_underwater` | 부분 후보 · 시전 | `8e94f0e8629f4f05b75cd0984496183f` | 차원문 부분 후보. 해일 별도 제작, 한자 문양 적합성 검수 |
| VFX-M106 · **심연 급습**<br>`skill_monster_invader_g4_raider` | 부분 후보 · 타격 | `f068027f21604b999a1489f5c4897e16` | 균열 소멸 부분 후보. 접힌 천 궤적과 찢김 제작 |

## 4. 실제 리소스 상세와 출처

아래 출처는 getResource(clip) → findPacksContaining(clip, limit=3) → getResource(pack)의 실제 응답이다. 팩 ID와 요소 경로를 짝으로 기록했다. 태그에 적힌 원본 경로와 포함 팩 경로가 다를 수 있으며, 복수 팩 공유 자체는 새 RUID를 뜻하지 않는다.

| 번호 | 팩 ID / 요소 경로 | 메타데이터 | 원본 미리보기 |
|---|---|---|---|
| VFX-M004 | `skill/2311.img/skill/23111002`<br>`mob` | animationclip · 56×68 · 7프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/ba8294a21ebc46ff973720b12a95f34b.gif) |
| VFX-M005 | `skill/800033.img/skill/80003399`<br>`effect0` | animationclip · 529×222 · 15프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/92b6cd95184d471383ddfc3e19cce57f.gif) |
| VFX-M007 | `skill/40000.img/skill/400004138`<br>`hit/0` | animationclip · 92×85 · 6프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/c300180177b34a5ca24e4c5074551592.gif) |
| VFX-M008 | `skill/14212.img/skill/142120030`<br>`effect/0` | animationclip · 314×339 · 52프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/a57b2b9413674f93af076bbf95d509ea.gif) |
| VFX-M011 | `skill/14212.img/skill/142121007`<br>`effect` | animationclip · 180×192 · 9프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/141fa09846db4bb19b5721cf17a535db.gif) |
| VFX-M013 | `skill/6412.img/skill/64121022`<br>`effect0` | animationclip · 188×144 · 11프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/540ab29fd6f642dbab082cc8b9433c6f.gif) |
| VFX-M017 | `skill/3314.img/skill/33141501`<br>`repeat` | animationclip · 243×260 · 16프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/2ba56ab60ac04120b4b65d12a8de09f7.gif) |
| VFX-M018 | `skill/40002.img/skill/400021122`<br>`special3` | animationclip · 280×502 · 40프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/e5de814392834d32bf688fdd08dd4f68.gif) |
| VFX-M020 | `skill/3511.img/skill/35110017`<br>`mob` | animationclip · 80×68 · 7프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/af6bac609e1549e58eb0208d2d21b73f.gif) |
| VFX-M021 | `skill/332.img/skill/3320001`<br>`mob/3` | animationclip · 88×88 · 8프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/fbf390036fa64466a778b75bbc5948d1.gif) |
| VFX-M023 | `skill/40005.img/skill/400051079`<br>`effect` | animationclip · 706×430 · 10프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/cca9db1c02e141db82cb1709476d315b.gif) |
| VFX-M024 | `skill/800033.img/skill/80003316`<br>`afterimage/swordTS/stabO1/1` | animationclip · 72×36 · 2프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0a677798d89042e0bd09db3a225cc0bc.gif) |
| VFX-M025 | `skill/6314.img/skill/63140107`<br>`effect0` | animationclip · 171×174 · 10프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/e6ef9054835849f1b4dd660dd827bb9f.gif) |
| VFX-M026 | `skill/1214.img/skill/12141006`<br>`effect` | animationclip · 647×529 · 35프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/809f9080e1c240658953b7e9af3a9c2d.gif) |
| VFX-M030 | `skill/6410.img/skill/64101001`<br>`effect` | animationclip · 414×387 · 11프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/ef7a2162736b473384d8a0f5b669a330.gif) |
| VFX-M031 | `skill/3512.img/skill/35120018`<br>`special` | animationclip · 171×169 · 9프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/cacfba0787ef49c8a95bad80614d25fe.gif) |
| VFX-M033 | `skill/2511.img/skill/25111206`<br>`tile/0/0` | animationclip · 510×149 · 14프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/ee5623e8a1484333a899545ad07469fd.gif) |
| VFX-M035 | `skill/1214.img/skill/12141007`<br>`hit/0` | animationclip · 254×223 · 10프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0ae01124c2294b8d8a620ab6f02da4e0.gif) |
| VFX-M040 | `skill/40000.img/skill/400004175`<br>`effect` | animationclip · 130×190 · 9프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/00ae467b50df468b899607774f6015b2.gif) |
| VFX-M042 | `skill/3312.img/skill/33121005`<br>`effect0` | animationclip · 133×97 · 25프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/59528c52197d4d8e84c8d8de0196b5a8.gif) |
| VFX-M043 | `skill/40005.img/skill/400051023`<br>`hit/0` | animationclip · 246×237 · 6프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/fa43c1e478c94d8499646eeadc7540e1.gif) |
| VFX-M045 | `skill/16212.img/skill/162120002`<br>`hit/0` | animationclip · 158×189 · 11프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/2e64d1aa15e5468196879831bceeb6bb.gif) |
| VFX-M047 | `skill/1400.img/skill/14001024`<br>`effect0` | animationclip · 429×163 · 6프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/bced169e3de443e286676577368ac303.gif) |
| VFX-M048 | `skill/40000.img/skill/400001017`<br>`special0` | animationclip · 555×408 · 9프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/822114dde43b4fd1a2a7c0e0b5710e6d.gif) |
| VFX-M049 | **출처 미확보**<br>태그 경로: `level/30/affected` | animationclip · 52×52 · 12프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0254adbf87414e7dbbd25b7ac83d3582.gif) |
| VFX-M050 | `skill/3110.img/skill/31101003`<br>`effect0` | animationclip · 166×131 · 15프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/85892d0668324190bd34397d0b412909.gif) |
| VFX-M052 | **출처 미확보**<br>태그 경로: `level/18/affected`, `level/20/affected` | animationclip · 121×121 · 11프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0e5ffd0bc56847f28f3d37d38811ad2e.gif) |
| VFX-M053 | **출처 미확보**<br>태그 경로: `level/1/loop`, `level/2/loop` | animationclip · 1503×573 · 16프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/2c8783461aa448e79258288fc6e8fd26.gif) |
| VFX-M055 | `skill/800018.img/skill/80001836`<br>`keydownend` | animationclip · 209×69 · 7프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/6f5989a9732948c4838a6bf5019c543c.gif) |
| VFX-M056 | **출처 미확보**<br>태그 경로: `skill/11111008/mob`, `skill/1121016/mob` | animationclip · 42×42 · 6프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/6f7581973c574104ad5483804cdac97c.gif) |
| VFX-M057 | `skill/40000.img/skill/400004128`<br>`repeat` | animationclip · 96×133 · 14프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/540d05529dea47b684abdfbdad406611.gif) |
| VFX-M058 | `mob/9500308.img`<br>`attack1/info/ball` | animationclip · 35×40 · 4프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/2821dbf936f04e43a441f6b6d110aad2.gif) |
| VFX-M060 | `skill/16212.img/skill/162121022`<br>`keydown` | animationclip · 257×148 · 16프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/b42e730969a0462fa8541ba728877ba2.gif) |
| VFX-M061 | `skill/800016.img/skill/80001651`<br>`mob/2` | animationclip · 100×95 · 8프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0662626356534aa7acb8a008d29fc207.gif) |
| VFX-M062 | `skill/3612.img/skill/36121013`<br>`effect_ple/pre` | animationclip · 331×294 · 12프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/7eeda3e4ef51433ca41947597d0f61b1.gif) |
| VFX-M064 | `skill/1412.img/skill/14121004`<br>`mob/50` | animationclip · 44×21 · 8프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/ada62a58501e431d8601e09288565ecb.gif) |
| VFX-M066 | `skill/800017.img/skill/80001741`<br>`ball2` | animationclip · 60×44 · 4프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/c24459ea426341e0afe3b0807d76870c.gif) |
| VFX-M069 | `skill/800018.img/skill/80001826`<br>`mob` | animationclip · 52×47 · 6프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/832edb63832a445285a7212c89ecc8d5.gif) |
| VFX-M070 | **출처 미확보**<br>태그 경로: `end`, `level/6/variableAttack/end` | animationclip · 547×343 · 7프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/393af786a2e34b08a981270ee734346b.gif) |
| VFX-M071 | `skill/800014.img/skill/80001429`<br>`mob` | animationclip · 110×69 · 8프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/104ba1d23535458396575ba529fd2ac9.gif) |
| VFX-M073 | `skill/132.img/skill/1321052`<br>`effect` | animationclip · 144×122 · 13프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0331523714ae480ebc4120a8b3228714.gif) |
| VFX-M074 | `skill/132.img/skill/1321020`<br>`special` | animationclip · 369×285 · 14프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/251e9c11a1aa4f61950cb2d6426949c4.gif) |
| VFX-M075 | `skill/800019.img/skill/80001937`<br>`effect` | animationclip · 286×122 · 5프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0c8c8e6462264e00baaa4c6279a9a997.gif) |
| VFX-M082 | **출처 미확보**<br>태그 경로: `level/7/tile/1` | animationclip · 108×92 · 2프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/29aef10fa981487182dd2e5df0f3d322.gif) |
| VFX-M083 | `skill/13500.img/skill/135001012`<br>`effect` | animationclip · 295×214 · 15프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/38da27636e00492a8ea8528fb3b14f00.gif) |
| VFX-M086 | `skill/800023.img/skill/80002344`<br>`effect` | animationclip · 601×375 · 34프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/cd9797ec4032419ab8f22f458d451a00.gif) |
| VFX-M088 | `skill/6400.img/skill/64001000`<br>`effect` | animationclip · 444×205 · 11프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/cd439c6df64545f2b0c3a2a0eecba4cf.gif) |
| VFX-M089 | `skill/1510.img/skill/15100027`<br>`hit/0` | animationclip · 171×149 · 10프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/1802028ec8cd4767b042c83a475f6564.gif) |
| VFX-M091 | `skill/3614.img/skill/36141007`<br>`mob2/end` | animationclip · 77×117 · 4프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/d7abae02f8f3407c8c03cc76c7aecd45.gif) |
| VFX-M092 | `skill/40000.img/skill/400004433`<br>`effect0` | animationclip · 112×122 · 12프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/aa3784d325b046c0866a395ca4cb6437.gif) |
| VFX-M094 | `skill/1512.img/skill/15121001`<br>`effect` | animationclip · 442×183 · 13프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/7436a933545d41eba1b7e82ea21186a1.gif) |
| VFX-M095 | `skill/3111.img/skill/31111003`<br>`affected` | animationclip · 114×98 · 13프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/b26300be00ae4179b2ba38175fbdc392.gif) |
| VFX-M097 | `skill/800013.img/skill/80001321`<br>`effect` | animationclip · 411×382 · 13프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/fdd33381bc0c4abeaa96a5a6726a86e1.gif) |
| VFX-M100 | `skill/3312.img/skill/33121005`<br>`hit/0` | animationclip · 166×159 · 7프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/eb63a5c160a5420fa54ebe14ee61cf4f.gif) |
| VFX-M102 | `skill/800023.img/skill/80002301`<br>`summon/attack2/info/effect` | animationclip · 1374×1011 · 6프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/35c59858c44e47e188eaf38395446029.gif) |
| VFX-M104 | `skill/40005.img/skill/400051015`<br>`effect0` | animationclip · 386×111 · 13프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/20f2f3cacd1d43e2bd8cffa3c7f49535.gif) |
| VFX-M105 | `skill/16412.img/skill/164121006`<br>`summon/stand` | animationclip · 496×433 · 12프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/8e94f0e8629f4f05b75cd0984496183f.gif) |
| VFX-M106 | `skill/1414.img/skill/14141012`<br>`summon/die` | animationclip · 130×144 · 8프레임 | [GIF](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/f068027f21604b999a1489f5c4897e16.gif) |

## 5. 기존 후보의 보류 사유와 유지할 검수 기준

- **버섯 드롭킥**: 이름 검색의 터닝 킥 후보는 에너지 폭발 태그가 나왔고, 형태 검색에는 버섯 본체의 사망/대기 동작이 나왔다. 버섯 갓과 두 발 실루엣을 확보한 것으로 인정하지 않았다.
- **바나나 투척 / 부패 바나나**: 회전 바나나 투사체는 앞 스킬에만 후보로 둔다. 부패 스킬에 색만 바꿔 중복 사용하지 않고, 물러진 반쪽과 으깨짐을 별도 제작한다.
- **여우불 삼연격**: 단일 여우불 후보를 3번 복제하는 방식으로 차별화 완료 처리하지 않는다. 세 호의 형태와 3타 큐를 위한 전용 패키지가 필요하다.
- **말랑한 완충 / 단단한 껍질**: 젤리 몬스터 본체나 공격 섬광은 완성 보호막이 아니다. 눌림·복원 또는 닫힘·유지·해제 단계가 필요하다.
- **철갑 축전 / 해적의 철벽 룬**: 금속 방패/닻 후보만으로 저장·방출이나 방어 지속을 표현할 수 없다. 후보 역할별 미술 조정 후 재검수한다.
- **죽음의 숨결**: 직접 피해가 없으므로 해골 후보를 타격 폭발로 재생하지 않는다.
- **시간의 함몰**: 기존 시계 후보는 출처 보류로 남기고, 바늘 없는 시계 분지 원화를 새로 등록했다. 클립 조립 시 시간 정지·흡인처럼 보이지 않도록 감속 표현을 검수한다.

## 6. 후속 적용과 검수 순서

1. 신규 등록한 54종의 원화를 바탕으로 중간 프레임과 역할별 클립을 조립한다. 기존 부분 후보 52종의 빠진 요소를 제작·검수한다.
2. 원본 GIF와 Maker 시연에서 역할·실루엣·타수·피벗·밝기를 확인한다. 기존 고유/일반 스킬과 비교하고 같은 모양은 탈락시킨다.
3. 스킬별 최종 시전/타격/투사체/발동/유지/종료 RUID를 확정한다. 미확보 역할과 의도적으로 필요 없는 역할을 구별한다.
4. 구현 작업 시 정본과 생성 데이터에 반영하고 몬스터/대원 공통 재생 경로를 연결한다. 현재 실행 구조로 불가능한 투사체·연쇄·패시브는 구조 확장이 선행된다.
5. 본부 → 스킬 시연 → 몬스터 스킬에서 확인한다. UI 진입은 Navigate("OPEN_SKILL_SHOWCASE", "") 경로를 사용한다. 106종 전수 재생 전에는 완료로 기록하지 않는다.

## 7. 조사 기록

- [기계 판독용 조사 근거](Monster_Skill_RUID_Evidence.json): 106종별 검색어·반환 후보·선정 RUID·AI 태그·팩 경로·상태·추가 제작 항목.
- 공식 리소스 검색 래퍼로 스킬명 팩 검색(topK 3), 소재 재검색, 형태별 animationclip 검색(topK 3)을 수행했다. 일부 몬스터 소재는 mob 팩으로 재검색했다.
- 공식 후보 GIF 일부와 신규 원화 검토판을 확인했다. Maker 실제 재생 검증은 하지 않았다. 원화 검토와 게임 시연 검증을 구분한다.
- [재검색 151개 질의 근거](Monster_Skill_RUID_Research_20260921.json)를 보존했다.
- master, CSV, mlua, UI, 모델, 드롭률은 변경하지 않았다.


## 2026-09-21 신규 제작·등록 검증

54종의 전용 형태를 SVG 픽셀 원화로 작성하고 128×128 투명 PNG로 렌더링했다. 세 검토판에서 전체 프레임을 확인하고 선분 위치 오류를 수정한 최종본을 등록했다. PNG 해시·RUID의 스킬 간 중복은 0건이다. 동일 스킬 내부의 중복 프레임은 허용한다.

등록 도구는 sprite/audioclip/avataritem만 생성하며 animationclip 생성 도구는 노출되지 않았다. 공식 「애니메이션 만들기」는 Maker AnimationClip Editor에서 등록된 스프라이트를 타임라인에 추가하고 업로드하도록 안내한다. Maker 입력 도구는 Play 입력만 지원하므로 이 에디터 업로드를 자동 실행하지 못했다. 따라서 PNG를 완성 클립으로 허위 배정하거나 현재 게임 CSV에 넣지 않았다.

이전 출처 표·검색 수치는 최초 공식 후보 조사 기록이다. 현재 상태와 신규 원화 출처는 위 106종 표 및 원장을 따른다.
