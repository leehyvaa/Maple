# 몬스터 스킬 원본 애니메이션 매핑

2026-09-21 · 몬스터 드롭 스킬 106종 / 메이플스토리 원본 animationclip 106개 / 정지 sprite 0개

기존 정지 이미지·몬스터 몸체 동작 등을 포함한 63개 매칭을 교체했다. 나머지 43개 원본 애니메이션은 유지했다. 모든 클립은 3~52프레임이며 총 1,366프레임이다. 서로 다른 스킬 사이 RUID 및 동일 프레임 집합 중복은 0건이다. 기존 SkillVisualData·UniqueSkillEvolutionData와의 RUID 교집합도 0건이다. 같은 스킬 안에서는 시전·타격·아이콘에 같은 클립을 쓸 수 있다. 패시브 13종의 hitRuid는 비어 있다.

출처는 MSW 공식 리소스 검색 API의 상세 메타데이터와 path/subPath로 확인했다. 105개는 skill 분류이며, 바나나 투척 1개는 mob/파우스트의 실제 바나나 탄환 애니메이션이다. 스킬 이름은 프로젝트 이름이며 원본 메이플 스킬명과 동일하다는 뜻은 아니다. 매핑의 대표 형태는 실제 선택한 원본 연출에 맞췄다.

본부 → **스킬 시연 → 몬스터 스킬 / 전체**에서 이름을 검색해 확인한다. 상태 값은 MAPLE_ANIMATION이며 설명에 메이플 원본과 대표 형태가 표시된다. ImageRUID에 animationclip을 직접 전달하여 네이티브 연속 프레임을 재생한다. thumbnail 접두사나 정지 이미지 전환을 사용하지 않는다.

자체 제작 원화는 Assets/MonsterSkillVFX에 기록으로 보존하며 runtimeApplied=false다. 상세 전용 VFX 기획의 모든 유지·종료 단계, 몬스터 AI 공통 실행, 이동·흡인 기능을 새로 구현한 것은 아니다. 기존 원본 참고용 시연 목록 전체는 이번 교체 범위 밖이다.

## 검증

- Maker Refresh/build: 오류 0건, 기존 경고 17건.
- Maker Play: 원본 animationclip 106개 로드 성공, 실패 0개, 실제 프레임 합계 1,366개.
- Navigate(OPEN_SKILL_SHOWCASE)로 진입 후 106종을 순회했다. 각 스킬의 시전 이펙트에서 SpriteGUIAnimPlayerChangeFrameEvent가 두 번 이상 발생하고 FrameIndex가 증가하는 것을 확인했다: FRAMES_DONE passed=106 failed=0.
- 버섯 드롭킥 대표 재생에서 네이티브 모션 시작과 Charge/Hit 종료 로그를 확인했다. 순회 종료 시 StopPlayback으로 정리했다.
- 스킬 회귀 검사 20개, 애니메이션 검사 6개, 생성기 --check, git diff --check 통과.
- 스킬 ID·효과·수치·드롭 규칙은 변경하지 않았다. 전체 프레임 진행 검증은 화면별 가독성·실전 배치·몬스터 AI 공통 실행의 완료를 뜻하지 않는다.

## 스킬별 매핑

시전·아이콘은 아래 RUID이며, 액티브의 타격도 같은 RUID다. [기계 검증용 출처·전체 프레임](Monster_Skill_Active_RUID_Mapping.json).

| 키 · 스킬 | 실제 연출 | 프레임 | 원본 RUID | 원본 경로 |
|---|---|---:|---|---|
| VFX-M001 · 말랑한 완충 | 물방울 보호막 | 8 | `53e7aaf6b3f1401ba1909ebeebd337ab` | skill/23111005/repeat |
| VFX-M002 · 버섯 드롭킥 | 버섯 도약 충격 | 8 | `06de1f81ae0d447facde5f657cbc035e` | skill/80002379/special2 |
| VFX-M003 · 쇠약 포자 | 녹색 독성 구체 | 7 | `06639a3eee074d158251c1a76abf8d40` | level/23/bounceBall |
| VFX-M004 · 뿔 조준탄 | 뿔 모양 나선 탄두 | 7 | `ba8294a21ebc46ff973720b12a95f34b` | skill/23111002/mob |
| VFX-M005 · 뿌리 매복 | 솟아나는 나무 정령 | 25 | `76b546550bc94ab19c7742062df444ae` | skill/400021131/start/2 |
| VFX-M006 · 암흑 뿌리장 | 어둠의 뿌리 장막 | 24 | `a77ea54c400e4b56a44ed05091a0ae53` | level/1/areaWarning |
| VFX-M007 · 대지의 철권 | 대지 정령의 돌주먹 | 24 | `b7a214ba11a3492998fe4aeff8b51532` | skill/400021131/loop/0 |
| VFX-M008 · 균열 압쇄 | 마주 보는 두 균열 절벽 | 52 | `a57b2b9413674f93af076bbf95d509ea` | skill/142121030/effect/0 |
| VFX-M009 · 포식자의 분쇄 | 포식하는 송곳니 | 11 | `0e5ffd0bc56847f28f3d37d38811ad2e` | level/18/affected |
| VFX-M010 · 포식 돌진 | 검은 맹수 돌진 | 8 | `2ba2e856858e47f6a0caeff74fc53c72` | skill/31141006/shootobj/layerList/b1 |
| VFX-M011 · 저주의 응시 | 금이 간 세로 동공 | 9 | `141fa09846db4bb19b5721cf17a535db` | skill/142121007/effect |
| VFX-M012 · 저주 비늘 | 붉은 저주 비석 | 16 | `2fc4480a8cdc4a08bb0bcdc3bd1ac0b5` | skill/80002632/repeat |
| VFX-M013 · 암석 봉쇄 | 회전하는 암석 구체 | 8 | `392c47a376b34aaabf555360c07a4b13` | skill/142120000/effect/50/hold |
| VFX-M014 · 혼합 암석피부 | 녹색 기운의 돌갑옷 | 10 | `2cbce3c2960146a6aff002f4598dcc60` | skill/162101012/hit/1 |
| VFX-M015 · 구리 송곳니 | 황금 맹수의 송곳니 | 10 | `8000c3fb623548faa06e93490bc45d12` | skill/80001929/effect |
| VFX-M016 · 구리 비늘 | 금속 방어 기운 | 17 | `f0bd35068a21402da67580701367d894` | skill/1141002/effect1 |
| VFX-M017 · 서리 사냥꾼의 포효 | 서리 사냥개 주둥이 파형 | 16 | `2ba56ab60ac04120b4b65d12a8de09f7` | skill/33141501/repeat |
| VFX-M018 · 잿빛 날개 | 접히는 잿빛 날개 한 쌍 | 10 | `ff9bf9c0d2974e8496832a85941cdbd8` | skill/31101003/effect |
| VFX-M019 · 균열 탐지파 | 균열의 감지 눈 | 4 | `913bf7204a7b4725afcaf61952060b2b` | skill/1311012/hit/0 |
| VFX-M020 · 약탈자의 조준 | 엇갈린 삼각 조준기 | 7 | `af6bac609e1549e58eb0208d2d21b73f` | skill/35110017/mob |
| VFX-M021 · 집행 낙인 | 집행자의 사각 인장 | 8 | `fbf390036fa64466a778b75bbc5948d1` | skill/3320001/mob/3 |
| VFX-M022 · 발화 표식 | 불타는 조준 표식 | 26 | `36b61c4ba2f04ea791ef95b621aa3815` | 100025/level/11/areaWarning |
| VFX-M023 · 암흑 충각 | 흑요석 충각 | 8 | `26c5b3bf34e942b6bcd25786b751a217` | skill/1311012/effect |
| VFX-M024 · 열풍 창격 | 화염 창날 | 3 | `ba5335861bac490bb376c6279d8afdbe` | skill/80003324/special/0 |
| VFX-M025 · 용의 과열 | 용 비늘 사이 과열 통풍구 | 10 | `e6ef9054835849f1b4dd660dd827bb9f` | skill/63141107/effect0 |
| VFX-M026 · 지옥 분화 | 세 갈래 지옥 분화구 | 35 | `809f9080e1c240658953b7e9af3a9c2d` | skill/12141006/effect |
| VFX-M027 · 꺼지지 않는 심지 | 불꽃 무기 강화 | 20 | `61819a2196c041c7b7fe7e64a0a496c2` | skill/80000365/effect |
| VFX-M028 · 멧돼지 박치기 | 돼지 돌격 | 4 | `73c7a872dde04264bc812e86b0c3fe8d` | skill/80002286/summon/summoned |
| VFX-M029 · 불타는 엄니 | 붉은 화염 발톱 | 7 | `80be75f481a9405a8c4e38559afb7cbc` | skill/25121007/hit/0 |
| VFX-M030 · 비룡 발톱 | 두 번 긁는 비룡 발톱 | 11 | `ef7a2162736b473384d8a0f5b669a330` | skill/64101001/effect |
| VFX-M031 · 철갑 축전 | 사각 철갑 축전판 | 9 | `cacfba0787ef49c8a95bad80614d25fe` | skill/35120018/special |
| VFX-M032 · 잿불 폭발 | 잿불 폭탄 폭발 | 29 | `8d68bab12b1740d98eb8ef77788ddb59` | skill/35141501/tile/0/5 |
| VFX-M033 · 마그마 파동 | 낮은 마그마 전선 | 14 | `ee5623e8a1484333a899545ad07469fd` | skill/25111206/tile/0/0 |
| VFX-M034 · 차원 분화 | 차원 에너지 분출 | 13 | `2b4d91d58a8d4953bf8ee3b7586ff35d` | skill/400011102/effect |
| VFX-M035 · 작열 핵탄 | 동심층이 드러난 작열 핵 | 10 | `0ae01124c2294b8d8a620ab6f02da4e0` | skill/12141007/hit/0 |
| VFX-M036 · 용염 낙인 | 불꽃 용 문양 | 4 | `cf62da2698044b179b8736faad90736b` | skill/61001005/CharLevel/30/effect |
| VFX-M037 · 작은 불숨 | 용의 화염 숨결 | 37 | `4a47a77dfbcb4fd0a6cf2b19fd201ca6` | dragonBreath |
| VFX-M038 · 응축 화염폭탄 | 응축된 검붉은 화염 폭발 | 15 | `44c40d0026f04147b9da96e003ad71fe` | skill/4221019/hit/6 |
| VFX-M039 · 불씨 수류탄 | 심지 폭탄 폭발 | 15 | `64e22b729afd4cea9145bc5391f375ab` | skill/35121011/summon/attack1 |
| VFX-M040 · 해적의 철벽 룬 | 돌벽 방어 룬 | 15 | `e82d6af13a7c4d7388e88e4dfe5853f2` | skill/1301006/effect |
| VFX-M041 · 해적의 경계 | 교차 권총의 경계 문양 | 10 | `0d7c355c69d0458db46602266ad5aed7` | skill/5201012/effect |
| VFX-M042 · 심층 마력 교란 | 엇박자로 회전하는 마력 톱니 | 10 | `a500cb76dde245a68451d2eacdb1f20b` | skill/151101000/hit/0 |
| VFX-M043 · 마력 찌르기 | 바늘 같은 마력 침 | 6 | `fa43c1e478c94d8499646eeadc7540e1` | skill/400051023/hit/0 |
| VFX-M044 · 화염견 충돌 | 화염 맹수 돌진 | 5 | `3f70e5914ad64ee18cb74bd0a24480e3` | skill/61111221/effect |
| VFX-M045 · 심해 압력포 | 압축 수구 포구 | 11 | `2e64d1aa15e5468196879831bceeb6bb` | skill/162121004/hit/0 |
| VFX-M046 · 공허 추적 낙인 | 공허의 추적 화살 | 8 | `2b0524a14f7449e3b2780656fba6a2cb` | skill/65101100/effect |
| VFX-M047 · 공허 관통사격 | 중간이 끊긴 공허 탄도 | 6 | `bced169e3de443e286676577368ac303` | skill/14001024/effect0 |
| VFX-M048 · 침공 명령 | 어둠의 명령 룬 | 5 | `8b78f22025ea44f9b235fc7fa39b3cf0` | skill/400021087/customEffect/end/1 |
| VFX-M049 · 심연의 재생 | 심연의 회복 기운 | 18 | `1547dcb4b8d14d21927237a69400ca87` | skill/400011057/effect |
| VFX-M050 · 수호 룬 | 박쥐 날개 귀퉁이의 수호 문자 | 8 | `421fedbca937461f93fa9da01d8af9fb` | skill/11101006/effect0 |
| VFX-M051 · 마력 분쇄권 | 마력 주먹 강타 | 18 | `9bb28f1a288346e48cc05c59e9997d98` | skill/155101005/effect1 |
| VFX-M052 · 압쇄 이빨 | 날카로운 이빨의 압쇄 | 12 | `0a8cd9b51d374c43bdcb00e5c1f7f438` | 100018/level/1/effect |
| VFX-M053 · 망령의 봉인 | 백색 망령 출현 | 7 | `d5cb4521be7d4f58a61eaf71e3b183b7` | skill/400001065/special/0/start |
| VFX-M054 · 망각의 파동 | 보랏빛 망각 파동 | 10 | `5eb8e0aade314db1b4d0991c38e092af` | skill/65001004/effectCash3_ |
| VFX-M055 · 봉마 참격 | 잘린 부적의 참격 | 7 | `6f5989a9732948c4838a6bf5019c543c` | skill/80001836/keydownend |
| VFX-M056 · 시간의 함몰 | 차원 시계 | 24 | `e6e9c397108e47d6bf8ca3bb076c6d65` | level/2/effect/loop |
| VFX-M057 · 악의의 시선 | 가느다란 악의의 눈썹 | 14 | `540d05529dea47b684abdfbdad406611` | skill/4341002/repeat |
| VFX-M058 · 바나나 투척 | 파우스트의 바나나 탄환 | 4 | `2821dbf936f04e43a441f6b6d110aad2` | attack1/info/ball |
| VFX-M059 · 부패 바나나 | 부패 독구름 | 14 | `87d6743a14f943edb3727139eec786b3` | skill/2111010/special/1 |
| VFX-M060 · 돌주먹 | 둥근 화강암 주먹 | 16 | `b42e730969a0462fa8541ba728877ba2` | skill/162121022/keydown |
| VFX-M061 · 냉안 파동 | 차가운 눈의 렌즈 파면 | 8 | `0662626356534aa7acb8a008d29fc207` | skill/80002338/affected/2 |
| VFX-M062 · 차원 왜곡 | 접힌 차원 사각면 | 10 | `1d2b7772e7ca450b8f2b9261240cb49c` | skill/27141003/hit/0 |
| VFX-M063 · 암석 탄환 | 날아가는 바위 탄환 | 15 | `2735abaf5add4fa79329f4cb5785373b` | skill/162121022/keydownend |
| VFX-M064 · 어둠의 온기 | 솜털 같은 어둠 목도리 | 9 | `1a33ef157e3f4b4a917161a99b93e39d` | skill/31211002/effect |
| VFX-M065 · 여우불 삼연격 | 여우불 타격 | 7 | `76f73986bf1248caba605b867cf16ca5` | skill/25120001/effect |
| VFX-M066 · 여우불 | 한 가닥 여우불 꼬리 | 4 | `c24459ea426341e0afe3b0807d76870c` | skill/80001741/ball2 |
| VFX-M067 · 도깨비 방망이 | 황금 망치 강타 | 18 | `907230b25fb843beb9801aaff9248571` | skill/1241000/effect/0 |
| VFX-M068 · 도깨비 재주 | 회전하는 마법 지팡이 | 7 | `072ed2b035d44caa9a463b8cdc8a0f07` | level/13/affected |
| VFX-M069 · 죽음의 숨결 | 갈비뼈 틈의 죽음 안개 | 6 | `832edb63832a445285a7212c89ecc8d5` | skill/80001826/mob |
| VFX-M070 · 썩은 손아귀 | 솟아나는 어둠의 손 | 23 | `17a064feab81481685352ba57c00f991` | level/6/variableAttack/attack |
| VFX-M071 · 봉인 룬 폭쇄 | 겹부적 룬의 파편꽃 | 8 | `104ba1d23535458396575ba529fd2ac9` | skill/80001431/mob |
| VFX-M072 · 엘리쟈의 봉인 | 붉은 봉인 모래시계 | 28 | `28c9533bbbd843e5831a6ce0036518d7` | skill/155121007/effect |
| VFX-M073 · 악마의 꼬리 | 굽은 악마의 꼬리 참격 | 4 | `621263b42b824803bb37e15a18a6046a` | skill/31000004/CharLevel/30/effect |
| VFX-M074 · 사신의 봉마검 | 사신 얼굴이 비치는 봉마검 | 19 | `5e83172ebd224d768fefdccaf9c0fee3` | skill/32110017/summon/attack1 |
| VFX-M075 · 빙판 돌진 | 스케이트 날 같은 빙판 궤적 | 5 | `0c8c8e6462264e00baaa4c6279a9a997` | skill/80001937/effect |
| VFX-M076 · 합동 급강하 | 급강하 지면 충격 | 11 | `41af2dfa3b934cdc8928ed4216232a4d` | skill/101120100/effect |
| VFX-M077 · 혹한의 예고 | 서리 결정 예고 | 9 | `2c60ef3500cc43b69da36d6d362c4ccb` | skill/400021067/summon/summoned |
| VFX-M078 · 빙벽 강타 | 빙하 충격 | 24 | `e49f0c030953431896103a4baa6103f0` | skill/2220014/hit/5 |
| VFX-M079 · 절대 빙벽 | 얼음 방벽 | 8 | `3643cd884eea4e5a8264737143cc6d44` | skill/80001735/effect |
| VFX-M080 · 영도의 물결 | 차가운 물결 | 20 | `615b14f8bc2a41c3a72f7e601948f89d` | skill/25141001/keydownend |
| VFX-M081 · 설원의 추격 | 설원 질주 | 41 | `2f53b95ae9f047bd9a07d874347c29f9` | skill/80001668/effect |
| VFX-M082 · 얼어붙은 집념 | 얼음 방패 | 14 | `ab6b858a5e9d4a929e5d6289933215d7` | skill/80002687/affected |
| VFX-M083 · 눈뭉치 드롭 | 포슬포슬한 눈뭉치 | 3 | `d496fde97610478397780d4c514e8093` | 02070008/bullet |
| VFX-M084 · 서리 이빨 | 얼음 송곳니 정령 | 8 | `5f2da800b1d045dfaffce73aa418aaa3` | skill/164111007/summon/move |
| VFX-M085 · 서리 돌풍 | 쌍날 서리 돌풍 | 14 | `938c6f9d944f4ebcb65aafd0b2ebf6b8` | skill/80001930/effect |
| VFX-M086 · 눈사태 포효 | 눈사태를 실은 포효 전선 | 34 | `cd9797ec4032419ab8f22f458d451a00` | skill/80002344/effect |
| VFX-M087 · 차원 눈보라 | 차원의 얼음 결정 | 14 | `4835f99f026649de9176063e83117825` | skill/400011122/special0/1 |
| VFX-M088 · 침식 추격 | 검은 갈퀴 추격선 | 11 | `cd439c6df64545f2b0c3a2a0eecba4cf` | skill/64001000/effect |
| VFX-M089 · 침식 냉기포 | 분리된 포신 냉기포 | 10 | `1802028ec8cd4767b042c83a475f6564` | skill/15101028/hit/0 |
| VFX-M090 · 감독관의 위압 | 어둠의 눈 위압 | 16 | `f13d1b5bf12645829fe4f70accc888c7` | skill/400001065/special/0/loop |
| VFX-M091 · 심연 빙참 | 빈 중심을 가진 얼음 칼날 | 4 | `d7abae02f8f3407c8c03cc76c7aecd45` | skill/36141007/mob2/end |
| VFX-M092 · 삼두 용성 | 용의 검붉은 기운 | 25 | `46c1beb987124deab1c29cafd5a55323` | skill/63141101/effect |
| VFX-M093 · 뼈갑옷 | 해골 방어 두루마리 | 8 | `8b9d72d42bd64d719b51a79d82fccf63` | skill/4121021/mob |
| VFX-M094 · 해류 연쇄 | 상어 지느러미 해류 매듭 | 13 | `7436a933545d41eba1b7e82ea21186a1` | skill/15121001/effect |
| VFX-M095 · 침묵의 날갯짓 | 붉은 깃털 침묵 부채 | 18 | `30a3d2043993469599a237a5fcb830ae` | skill/61141002/effect0 |
| VFX-M096 · 갑각 돌진 | 갑각 돌진 궤적 | 12 | `4ba6ac9165734d4ea517430b65ea474d` | skill/155101100/effect |
| VFX-M097 · 심해 포식 | 심해 괴수의 원형 아가리 | 6 | `c799c5b21ad7447db663ae23f4c74949` | skill/400051016/shootobj/layerList/b1 |
| VFX-M098 · 사각 찌르기 | 사각 참격 | 8 | `41e78028c9af49db9f39ddcb0cbf5603` | skill/4341004/effect |
| VFX-M099 · 촉수 연타 | 보라색 촉수 채찍 | 6 | `e3e758fd21ba491ba4d09d78b4bc139e` | skill/80001837/hit/0 |
| VFX-M100 · 단단한 껍질 | 닫히는 단단한 조개껍질 | 7 | `eb63a5c160a5420fa54ebe14ee61cf4f` | skill/33121005/hit/0 |
| VFX-M101 · 집게 끊기 | 닫히는 집게 이빨 | 10 | `811937a0977542478121f69b77fa07e5` | skill/64121001/tile/100/start |
| VFX-M102 · 외계 광선 | 중앙 렌즈 외계 광선 | 20 | `ee5fbbd914f64238a5e2d5eac3c3e5f3` | skill/36141000/mob |
| VFX-M103 · 역류 | 역류하는 물 충격 | 7 | `e1e6ebd278b7446fbc05006701fec2e6` | skill/21141501/hit/0 |
| VFX-M104 · 소용돌이 결박 | 끈처럼 감기는 수직 물기둥 | 13 | `20f2f3cacd1d43e2bd8cffa3c7f49535` | skill/400051015/effect0 |
| VFX-M105 · 차원 해일 | 차원 해일 파동 | 6 | `9b0cfadc750f4757a85fb563184001d1` | skill/400041082/hit/0 |
| VFX-M106 · 심연 급습 | 찢긴 천처럼 접히는 심연 궤적 | 8 | `f068027f21604b999a1489f5c4897e16` | skill/14141015/summon/die |
