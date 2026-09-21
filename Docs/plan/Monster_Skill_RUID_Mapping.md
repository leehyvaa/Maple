# 몬스터 스킬 실제 RUID 매핑

2026-09-21: 몬스터 드롭 스킬 106종의 caster/hit/icon을 실제 교체했다. 자체 제작 sprite 54종과 공식 리소스 52종을 사용하며, 실제 사용 RUID는 143개다. 서로 다른 몬스터 스킬 사이의 RUID 중복은 0건이며 기존 SkillVisualData·UniqueSkillEvolutionData와의 교집합도 0건이다. 같은 스킬 안의 역할 간 재사용은 허용한다. 패시브 13종은 hitRuid가 비어 있다.

자체 제작 리소스는 단일 sprite이며 프레임 0을 시전, 프레임 1을 타격(액티브만)·아이콘에 사용한다. 프레임 2를 포함한 연속 애니메이션이나 기획의 전체 시전·유지·종료 패키지를 완성했다는 의미는 아니다. 몬스터 AI의 공통 스킬 실행 연결과 실제 전투의 모든 결과 cue 검증은 남아 있다.

Maker Refresh/build: 오류 0, 기존 경고 17. Play에서 카탈로그 106종 로드·중복 없음, 143개 리소스의 타입 및 실제 로드 완료를 확인했다. Navigate(OPEN_SKILL_SHOWCASE) 진입, 버섯 드롭킥 새 RUID 재생 및 Charge/Hit 종료 로그를 확인했다. 전체 106종의 화면 품질을 개별 실사한 것은 아니다.

[기계 판독 원장과 출처](Monster_Skill_Active_RUID_Mapping.json) · [적용 전 검색 기록](Monster_Skill_RUID_Evidence.json) · [원화 등록 원장](../../Assets/MonsterSkillVFX/manifest.json)

스킬 시연에서 몬스터 스킬 / 전체를 선택하고 이름으로 검색한다. 현재 적용 상태는 CUSTOM_SPRITE 또는 DEDICATED_RESOURCE다. 이름의 대표 형태(버섯, 포자, 주먹, 뿌리, 날개, 닻 등)를 기준으로 선정했으며 일반 숫자·무관한 소환물 후보는 제외했다. 기존 일반·고유 스킬끼리의 재사용 및 원본 참고 클립 목록은 이번 106종 교체 범위 밖이다.

| 키 / 스킬 | 대표 형태 | 종류 | 시전 RUID | 타격 RUID | 아이콘 RUID |
|---|---|---|---|---|---|
| VFX-M001 말랑한 완충 | 투명 젤리 주머니 | sprite | f0c7bbd42495406cb1f441f6aadeb668 | — | 44387d0bee7c4f3295aa9b95704f2381 |
| VFX-M002 버섯 드롭킥 | 버섯 갓 아래 두 발 실루엣 | sprite | f8050a65fa704e36aec9bb83399e1096 | d358007b838041a0b48edafc97df44e4 | d358007b838041a0b48edafc97df44e4 |
| VFX-M003 쇠약 포자 | 속이 빈 포자낭 세 송이 | sprite | 0700372c9a244f4a9552280f59316e12 | c1e97116fe5d4aa7b2497a2cb5e9b5ff | c1e97116fe5d4aa7b2497a2cb5e9b5ff |
| VFX-M004 뿔 조준탄 | 뿔 모양 나선 탄두 | animationclip | ba8294a21ebc46ff973720b12a95f34b | ba8294a21ebc46ff973720b12a95f34b | ba8294a21ebc46ff973720b12a95f34b |
| VFX-M005 뿌리 매복 | 갈라진 흙과 뿌리 갈고리 | animationclip | 2fe94d156a8d4ef49ddf8f275caed4d3 | 2fe94d156a8d4ef49ddf8f275caed4d3 | 2fe94d156a8d4ef49ddf8f275caed4d3 |
| VFX-M006 암흑 뿌리장 | 검은 뿌리 격자 | sprite | cbe216f1d5724a0bade3122d6152b620 | b1ec50a32be349c38980b65e18ce8254 | b1ec50a32be349c38980b65e18ce8254 |
| VFX-M007 대지의 철권 | 거대한 층상 암석 주먹 | animationclip | 5d01aef1ac7947f5bb76e0f293c47496 | 5d01aef1ac7947f5bb76e0f293c47496 | 5d01aef1ac7947f5bb76e0f293c47496 |
| VFX-M008 균열 압쇄 | 마주 보는 두 균열 절벽 | animationclip | a57b2b9413674f93af076bbf95d509ea | a57b2b9413674f93af076bbf95d509ea | a57b2b9413674f93af076bbf95d509ea |
| VFX-M009 포식자의 분쇄 | 큰 눈동자를 감싼 분쇄 턱 | sprite | a4f3a0e9985b4fa684078dcd0f9b833a | a7344e0635534bf7a2cfd99f8f8afeb3 | a7344e0635534bf7a2cfd99f8f8afeb3 |
| VFX-M010 포식 돌진 | 외눈 타원형 돌진 잔상 | sprite | 03de61f3bc17478497b251ba26cccb73 | afc919237dca4e3cb3dc0b3611cdfb92 | afc919237dca4e3cb3dc0b3611cdfb92 |
| VFX-M011 저주의 응시 | 금이 간 세로 동공 | animationclip | 141fa09846db4bb19b5721cf17a535db | 141fa09846db4bb19b5721cf17a535db | 141fa09846db4bb19b5721cf17a535db |
| VFX-M012 저주 비늘 | 뒤집히는 저주 비늘 한 장 | sprite | 21210b216b4945ee8c8a37f00afec228 | — | a73fca86b5ad48dfb0389568c528f918 |
| VFX-M013 암석 봉쇄 | 서로 엇갈린 암석 빗장 | animationclip | 2c6d4bdde47c4488be8229bbe8a25e91 | 2c6d4bdde47c4488be8229bbe8a25e91 | 2c6d4bdde47c4488be8229bbe8a25e91 |
| VFX-M014 혼합 암석피부 | 서로 다른 세 광물 판 | sprite | 0bb9c7050e0f45cbad32cdcc21a4e5c4 | — | 343568bf10d04243bb13c64e394c52cd |
| VFX-M015 구리 송곳니 | 구리 송곳 쌍 | sprite | 49980704d3684ef7b2d4d74d95a94429 | 341c6f8ce9dc44808c6a463114e55820 | 341c6f8ce9dc44808c6a463114e55820 |
| VFX-M016 구리 비늘 | 엇갈린 구리 비늘 띠 | sprite | de2c4c955ab343909cde909ef02d27e0 | — | 67559948ef9e4e28bc3e64488b6de8b9 |
| VFX-M017 서리 사냥꾼의 포효 | 서리 사냥개 주둥이 파형 | animationclip | 2ba56ab60ac04120b4b65d12a8de09f7 | 2ba56ab60ac04120b4b65d12a8de09f7 | 2ba56ab60ac04120b4b65d12a8de09f7 |
| VFX-M018 잿빛 날개 | 접히는 잿빛 날개 한 쌍 | animationclip | ff9bf9c0d2974e8496832a85941cdbd8 | ff9bf9c0d2974e8496832a85941cdbd8 | ff9bf9c0d2974e8496832a85941cdbd8 |
| VFX-M019 균열 탐지파 | 분절된 탐지 부채 | sprite | 2ba4b3beab8d4221a82afdb682811d55 | d7d8304588284c48a272086678deffd9 | d7d8304588284c48a272086678deffd9 |
| VFX-M020 약탈자의 조준 | 엇갈린 삼각 조준기 | animationclip | af6bac609e1549e58eb0208d2d21b73f | af6bac609e1549e58eb0208d2d21b73f | af6bac609e1549e58eb0208d2d21b73f |
| VFX-M021 집행 낙인 | 집행자의 사각 인장 | animationclip | fbf390036fa64466a778b75bbc5948d1 | fbf390036fa64466a778b75bbc5948d1 | fbf390036fa64466a778b75bbc5948d1 |
| VFX-M022 발화 표식 | 불씨가 둘러싼 작은 심장 문양 | sprite | 3ebb5d2551e44359b2affa0a85aadc33 | 84f8fbe62adc4dd7800f06b98d71f56e | 84f8fbe62adc4dd7800f06b98d71f56e |
| VFX-M023 암흑 충각 | 흑요석 충각 | animationclip | 26c5b3bf34e942b6bcd25786b751a217 | 26c5b3bf34e942b6bcd25786b751a217 | 26c5b3bf34e942b6bcd25786b751a217 |
| VFX-M024 열풍 창격 | 열기로 휘어진 창날 | animationclip | 0a677798d89042e0bd09db3a225cc0bc | 0a677798d89042e0bd09db3a225cc0bc | 0a677798d89042e0bd09db3a225cc0bc |
| VFX-M025 용의 과열 | 용 비늘 사이 과열 통풍구 | animationclip | e6ef9054835849f1b4dd660dd827bb9f | e6ef9054835849f1b4dd660dd827bb9f | e6ef9054835849f1b4dd660dd827bb9f |
| VFX-M026 지옥 분화 | 세 갈래 지옥 분화구 | animationclip | 809f9080e1c240658953b7e9af3a9c2d | 809f9080e1c240658953b7e9af3a9c2d | 809f9080e1c240658953b7e9af3a9c2d |
| VFX-M027 꺼지지 않는 심지 | 꺼져 가는 양초 심지 | sprite | d0fb8537497e4c7ebdf2dfadb7becfc4 | — | 87b2604188f5423aab4f518adcbdb92a |
| VFX-M028 멧돼지 박치기 | 멧돼지 이마 충격선 | sprite | 8484bbf7caa643d38ac16d9bbd4f4dcb | 8484bbf7caa643d38ac16d9bbd4f4dcb | 8484bbf7caa643d38ac16d9bbd4f4dcb |
| VFX-M029 불타는 엄니 | 불붙은 두 엄니 | sprite | e28f80db171a4efaa1a313f62f4e9c90 | c13d44836ca64fe494b33b34609972cf | c13d44836ca64fe494b33b34609972cf |
| VFX-M030 비룡 발톱 | 두 번 긁는 비룡 발톱 | animationclip | ef7a2162736b473384d8a0f5b669a330 | ef7a2162736b473384d8a0f5b669a330 | ef7a2162736b473384d8a0f5b669a330 |
| VFX-M031 철갑 축전 | 사각 철갑 축전판 | animationclip | cacfba0787ef49c8a95bad80614d25fe | — | cacfba0787ef49c8a95bad80614d25fe |
| VFX-M032 잿불 폭발 | 손바닥 크기 재 주머니 | sprite | 964d73fda43c41e388309ce4fbec39b4 | 964d73fda43c41e388309ce4fbec39b4 | 964d73fda43c41e388309ce4fbec39b4 |
| VFX-M033 마그마 파동 | 낮은 마그마 전선 | animationclip | ee5623e8a1484333a899545ad07469fd | ee5623e8a1484333a899545ad07469fd | ee5623e8a1484333a899545ad07469fd |
| VFX-M034 차원 분화 | 거꾸로 솟는 차원 화산 | sprite | 652e66f2035d4864a1c22be6e65a4c68 | d1ad4c9ba0aa413d8df02b9cb15277f5 | d1ad4c9ba0aa413d8df02b9cb15277f5 |
| VFX-M035 작열 핵탄 | 동심층이 드러난 작열 핵 | animationclip | 0ae01124c2294b8d8a620ab6f02da4e0 | 0ae01124c2294b8d8a620ab6f02da4e0 | 0ae01124c2294b8d8a620ab6f02da4e0 |
| VFX-M036 용염 낙인 | 용의 이빨 모양 불도장 | sprite | e112215fd4c04dbdae7dea705cd0dade | e112215fd4c04dbdae7dea705cd0dade | e112215fd4c04dbdae7dea705cd0dade |
| VFX-M037 작은 불숨 | 짧은 숨결 불꽃 혀 | sprite | 631fd6c889074cc296f34418e009fbb5 | e00cfb4edb0146e997cb3e288a3d1a3c | e00cfb4edb0146e997cb3e288a3d1a3c |
| VFX-M038 응축 화염폭탄 | 검은 띠로 묶인 압축 폭탄 | sprite | b14f98471f324c61a5d49005f6189c37 | fb493384ff6847ee8d206c922209d3a5 | fb493384ff6847ee8d206c922209d3a5 |
| VFX-M039 불씨 수류탄 | 불씨가 새는 주철 수류탄 | sprite | 1866cb1bc8e94967b13b747ec60f9924 | 1866cb1bc8e94967b13b747ec60f9924 | 1866cb1bc8e94967b13b747ec60f9924 |
| VFX-M040 해적의 철벽 룬 | 닻 문양 철벽 판 | sprite | ede94eea604748bf9e49a0a855923a66 | ede94eea604748bf9e49a0a855923a66 | ede94eea604748bf9e49a0a855923a66 |
| VFX-M041 해적의 경계 | 반달 망원경 경계선 | sprite | c0342be8c6714ab1a21e45f30795c9cf | — | c0342be8c6714ab1a21e45f30795c9cf |
| VFX-M042 심층 마력 교란 | 엇박자로 회전하는 마력 톱니 | animationclip | a500cb76dde245a68451d2eacdb1f20b | a500cb76dde245a68451d2eacdb1f20b | a500cb76dde245a68451d2eacdb1f20b |
| VFX-M043 마력 찌르기 | 바늘 같은 마력 침 | animationclip | fa43c1e478c94d8499646eeadc7540e1 | fa43c1e478c94d8499646eeadc7540e1 | fa43c1e478c94d8499646eeadc7540e1 |
| VFX-M044 화염견 충돌 | 달리는 화염견 앞발 | sprite | f5ae2283c9404d85b060dfe086440e96 | 2af2b3e84213438db5715619aa197e3f | 2af2b3e84213438db5715619aa197e3f |
| VFX-M045 심해 압력포 | 압축 수구 포구 | animationclip | 2e64d1aa15e5468196879831bceeb6bb | 2e64d1aa15e5468196879831bceeb6bb | 2e64d1aa15e5468196879831bceeb6bb |
| VFX-M046 공허 추적 낙인 | 빈 중심을 도는 추적 마름모 | sprite | 88853f9905df407bbd08202febdb04a2 | ba16ad2cd98b47ab93abc957c8fb5035 | ba16ad2cd98b47ab93abc957c8fb5035 |
| VFX-M047 공허 관통사격 | 중간이 끊긴 공허 탄도 | animationclip | bced169e3de443e286676577368ac303 | bced169e3de443e286676577368ac303 | bced169e3de443e286676577368ac303 |
| VFX-M048 침공 명령 | 침공 지휘 깃발 | sprite | 677f63a431fe45caa39fbcea962e89dc | 677f63a431fe45caa39fbcea962e89dc | 677f63a431fe45caa39fbcea962e89dc |
| VFX-M049 심연의 재생 | 안으로 흐르는 심연 꽃잎 | sprite | 5a786c8c7bb4400090dfc5cc262a0311 | — | 0f74b1e7f857434cab3a1574b58538f2 |
| VFX-M050 수호 룬 | 박쥐 날개 귀퉁이의 수호 문자 | animationclip | 421fedbca937461f93fa9da01d8af9fb | 421fedbca937461f93fa9da01d8af9fb | 421fedbca937461f93fa9da01d8af9fb |
| VFX-M051 마력 분쇄권 | 깨진 마력 결정 주먹 | sprite | 26c8ece04ae940aa9646526227981465 | 26c8ece04ae940aa9646526227981465 | 26c8ece04ae940aa9646526227981465 |
| VFX-M052 압쇄 이빨 | 넓적한 압쇄 어금니 | sprite | 610cdbfe877d4197ab3fcae5b5ef86e8 | 4c3ac0bd109a44a299bd551b5ced6833 | 4c3ac0bd109a44a299bd551b5ced6833 |
| VFX-M053 망령의 봉인 | 헝겊 망령 봉인띠 | sprite | 4c1fd2373aef495a82764af4d03607c4 | 4c1fd2373aef495a82764af4d03607c4 | 4c1fd2373aef495a82764af4d03607c4 |
| VFX-M054 망각의 파동 | 기억 조각의 소실파 | sprite | 964cc4f0753b419d92f7d1fbdde4ae4a | 964cc4f0753b419d92f7d1fbdde4ae4a | 964cc4f0753b419d92f7d1fbdde4ae4a |
| VFX-M055 봉마 참격 | 잘린 부적의 참격 | animationclip | 6f5989a9732948c4838a6bf5019c543c | 6f5989a9732948c4838a6bf5019c543c | 6f5989a9732948c4838a6bf5019c543c |
| VFX-M056 시간의 함몰 | 바늘이 없는 시계 분지 | sprite | 4e9f7f6466724d399d76c116c6a6a958 | 85dfa584805448709642655dd5cbcf23 | 85dfa584805448709642655dd5cbcf23 |
| VFX-M057 악의의 시선 | 가느다란 악의의 눈썹 | animationclip | 540d05529dea47b684abdfbdad406611 | 540d05529dea47b684abdfbdad406611 | 540d05529dea47b684abdfbdad406611 |
| VFX-M058 바나나 투척 | 노란 바나나 한 송이 | animationclip | 2821dbf936f04e43a441f6b6d110aad2 | 2821dbf936f04e43a441f6b6d110aad2 | 2821dbf936f04e43a441f6b6d110aad2 |
| VFX-M059 부패 바나나 | 물러진 반쪽 바나나 | sprite | 361f5ea088fc4bfc8ec5cc98d64328cf | 361f5ea088fc4bfc8ec5cc98d64328cf | 361f5ea088fc4bfc8ec5cc98d64328cf |
| VFX-M060 돌주먹 | 둥근 화강암 주먹 | animationclip | b42e730969a0462fa8541ba728877ba2 | b42e730969a0462fa8541ba728877ba2 | b42e730969a0462fa8541ba728877ba2 |
| VFX-M061 냉안 파동 | 차가운 눈의 렌즈 파면 | animationclip | 0662626356534aa7acb8a008d29fc207 | 0662626356534aa7acb8a008d29fc207 | 0662626356534aa7acb8a008d29fc207 |
| VFX-M062 차원 왜곡 | 접힌 차원 사각면 | animationclip | 1d2b7772e7ca450b8f2b9261240cb49c | 1d2b7772e7ca450b8f2b9261240cb49c | 1d2b7772e7ca450b8f2b9261240cb49c |
| VFX-M063 암석 탄환 | 각진 조약돌 탄환 | sprite | 68648a64d9b44561944ebfb021fc6c97 | 7e53e2d5e9bc4bbb9630d1cf9c82e273 | 7e53e2d5e9bc4bbb9630d1cf9c82e273 |
| VFX-M064 어둠의 온기 | 솜털 같은 어둠 목도리 | animationclip | 1a33ef157e3f4b4a917161a99b93e39d | — | 1a33ef157e3f4b4a917161a99b93e39d |
| VFX-M065 여우불 삼연격 | 꼬리 셋 달린 여우불 | sprite | ed890bb7eeb74516b7acc754edc31f5a | 13238abf074f43ec924a689648374e13 | 13238abf074f43ec924a689648374e13 |
| VFX-M066 여우불 | 한 가닥 여우불 꼬리 | animationclip | c24459ea426341e0afe3b0807d76870c | c24459ea426341e0afe3b0807d76870c | c24459ea426341e0afe3b0807d76870c |
| VFX-M067 도깨비 방망이 | 혹 달린 도깨비 방망이 | sprite | 17a4b5c5689a4c3dbb1de0c35f8b3146 | 17a4b5c5689a4c3dbb1de0c35f8b3146 | 17a4b5c5689a4c3dbb1de0c35f8b3146 |
| VFX-M068 도깨비 재주 | 도깨비 손수건 매듭 | sprite | fdc92651b54245c1a4ddda0f4d0fea17 | — | 8149dee1e68346b688c633fec608153b |
| VFX-M069 죽음의 숨결 | 갈비뼈 틈의 죽음 안개 | animationclip | 832edb63832a445285a7212c89ecc8d5 | 832edb63832a445285a7212c89ecc8d5 | 832edb63832a445285a7212c89ecc8d5 |
| VFX-M070 썩은 손아귀 | 다섯 갈래 썩은 손 | sprite | e7be317cde7a49dcba2062d8ab143f7c | e7be317cde7a49dcba2062d8ab143f7c | e7be317cde7a49dcba2062d8ab143f7c |
| VFX-M071 봉인 룬 폭쇄 | 겹부적 룬의 파편꽃 | animationclip | 104ba1d23535458396575ba529fd2ac9 | 104ba1d23535458396575ba529fd2ac9 | 104ba1d23535458396575ba529fd2ac9 |
| VFX-M072 엘리쟈의 봉인 | 종이꽃 봉인 매듭 | sprite | a66a62bc8a2e43df882724c9b0f682e1 | ae63ee2aa44c43c2bc2ea1f29115577c | ae63ee2aa44c43c2bc2ea1f29115577c |
| VFX-M073 악마의 꼬리 | 갈고리 끝 악마 꼬리 | animationclip | 84d1352463dc4add9f0b14a62f3e226d | 84d1352463dc4add9f0b14a62f3e226d | 84d1352463dc4add9f0b14a62f3e226d |
| VFX-M074 사신의 봉마검 | 사신 얼굴이 비치는 봉마검 | animationclip | 5e83172ebd224d768fefdccaf9c0fee3 | 5e83172ebd224d768fefdccaf9c0fee3 | 5e83172ebd224d768fefdccaf9c0fee3 |
| VFX-M075 빙판 돌진 | 스케이트 날 같은 빙판 궤적 | animationclip | 0c8c8e6462264e00baaa4c6279a9a997 | 0c8c8e6462264e00baaa4c6279a9a997 | 0c8c8e6462264e00baaa4c6279a9a997 |
| VFX-M076 합동 급강하 | 큰 발과 작은 발의 겹실루엣 | sprite | 7ef8620ac9c045f095ed6569a434b3ad | 372c7fdd302c4ba8aa5eb2f11bc5cfbb | 372c7fdd302c4ba8aa5eb2f11bc5cfbb |
| VFX-M077 혹한의 예고 | 발자국을 따라 켜지는 서리 점 | sprite | cbc5976825e142f1a918f80ab941aa03 | bb76fbb279214217b5236efc5710a905 | bb76fbb279214217b5236efc5710a905 |
| VFX-M078 빙벽 강타 | 비껴 세운 얼음 벽판 | sprite | 9ab1ba29133c4cb1ab924a4eb1bd9638 | 9ab1ba29133c4cb1ab924a4eb1bd9638 | 9ab1ba29133c4cb1ab924a4eb1bd9638 |
| VFX-M079 절대 빙벽 | 성채 모양 절대 빙벽 | sprite | f11f553f4f3541ada08c1546b20e7313 | ef18ac61ddf04ede90ebbc59f49a09bc | ef18ac61ddf04ede90ebbc59f49a09bc |
| VFX-M080 영도의 물결 | 평행한 영도 수면 | sprite | ac1b4e19f6224351bd9b7ddcc02428d4 | ac1b4e19f6224351bd9b7ddcc02428d4 | ac1b4e19f6224351bd9b7ddcc02428d4 |
| VFX-M081 설원의 추격 | 늑대 발자국 추격띠 | sprite | 13bc6b40eab24a91a446b84a8750a8d7 | — | 13bc6b40eab24a91a446b84a8750a8d7 |
| VFX-M082 얼어붙은 집념 | 금 간 얼음 사슬 | sprite | bb0529617f2445bebf6625cd81271c01 | — | fe62a7dedf0d4c8583b28e63b614c856 |
| VFX-M083 눈뭉치 드롭 | 포슬포슬한 눈뭉치 | animationclip | d496fde97610478397780d4c514e8093 | d496fde97610478397780d4c514e8093 | d496fde97610478397780d4c514e8093 |
| VFX-M084 서리 이빨 | 서리 송곳 두 개 | sprite | 8b77aa60c924423a880b472b5a370d58 | f6c8439357f04a688fabe3ecf6b123ac | f6c8439357f04a688fabe3ecf6b123ac |
| VFX-M085 서리 돌풍 | 휘어진 서리 바람 띠 | sprite | 91ca3df2e6564100a1884ef548cdcee6 | 91ca3df2e6564100a1884ef548cdcee6 | 91ca3df2e6564100a1884ef548cdcee6 |
| VFX-M086 눈사태 포효 | 눈사태를 실은 포효 전선 | animationclip | cd9797ec4032419ab8f22f458d451a00 | cd9797ec4032419ab8f22f458d451a00 | cd9797ec4032419ab8f22f458d451a00 |
| VFX-M087 차원 눈보라 | 육각 틈에서 새는 역눈보라 | sprite | 4f72c6db8f4143d698655b889839548e | 85be5aec47ab4d819ae4da0b86989483 | 85be5aec47ab4d819ae4da0b86989483 |
| VFX-M088 침식 추격 | 검은 갈퀴 추격선 | animationclip | cd439c6df64545f2b0c3a2a0eecba4cf | cd439c6df64545f2b0c3a2a0eecba4cf | cd439c6df64545f2b0c3a2a0eecba4cf |
| VFX-M089 침식 냉기포 | 분리된 포신 냉기포 | animationclip | 1802028ec8cd4767b042c83a475f6564 | 1802028ec8cd4767b042c83a475f6564 | 1802028ec8cd4767b042c83a475f6564 |
| VFX-M090 감독관의 위압 | 낮게 내려앉는 감독관 눈금 | sprite | ebb4b389adc9469c9d439d6bec615980 | 48d0f42107be42cea2fcb81973aa68f7 | 48d0f42107be42cea2fcb81973aa68f7 |
| VFX-M091 심연 빙참 | 빈 중심을 가진 얼음 칼날 | animationclip | d7abae02f8f3407c8c03cc76c7aecd45 | d7abae02f8f3407c8c03cc76c7aecd45 | d7abae02f8f3407c8c03cc76c7aecd45 |
| VFX-M092 삼두 용성 | 삼두 용의 세 갈래 별빛 | animationclip | 6f57f0b6c80d4833bd3395918f632f10 | 6f57f0b6c80d4833bd3395918f632f10 | 6f57f0b6c80d4833bd3395918f632f10 |
| VFX-M093 뼈갑옷 | 갈비뼈 갑주 | sprite | 7cef4c27cf6a4eb0ae5ca3ee615fb1de | b2b1544e2606457da1b30c0ce12656cd | b2b1544e2606457da1b30c0ce12656cd |
| VFX-M094 해류 연쇄 | 상어 지느러미 해류 매듭 | animationclip | 7436a933545d41eba1b7e82ea21186a1 | 7436a933545d41eba1b7e82ea21186a1 | 7436a933545d41eba1b7e82ea21186a1 |
| VFX-M095 침묵의 날갯짓 | 붉은 깃털 침묵 부채 | animationclip | 30a3d2043993469599a237a5fcb830ae | 30a3d2043993469599a237a5fcb830ae | 30a3d2043993469599a237a5fcb830ae |
| VFX-M096 갑각 돌진 | 갑각 전면 충돌판 | sprite | 20f838e6bbfe4a8293ec0d164e54273a | eba0e4cf360147808a6919f2051ea0ca | eba0e4cf360147808a6919f2051ea0ca |
| VFX-M097 심해 포식 | 심해 괴수의 원형 아가리 | animationclip | c799c5b21ad7447db663ae23f4c74949 | c799c5b21ad7447db663ae23f4c74949 | c799c5b21ad7447db663ae23f4c74949 |
| VFX-M098 사각 찌르기 | 사각에서 드러나는 얇은 침 | sprite | 60761e333b724201ba953d58959ea50a | 50d302f0b8e346edb519b3823e8cf402 | 50d302f0b8e346edb519b3823e8cf402 |
| VFX-M099 촉수 연타 | 세 마디 촉수 | sprite | 34683e8ff96b41389f5f7b321fa9398f | aae60f8c9c49404db875ddb7b1e0441f | aae60f8c9c49404db875ddb7b1e0441f |
| VFX-M100 단단한 껍질 | 닫히는 단단한 조개껍질 | animationclip | eb63a5c160a5420fa54ebe14ee61cf4f | — | eb63a5c160a5420fa54ebe14ee61cf4f |
| VFX-M101 집게 끊기 | 가위 모양 집게 끝 | sprite | c9d9c7c7cbc746c59057e0462fa4a677 | c9d9c7c7cbc746c59057e0462fa4a677 | c9d9c7c7cbc746c59057e0462fa4a677 |
| VFX-M102 외계 광선 | 중앙 렌즈 외계 광선 | animationclip | ee5fbbd914f64238a5e2d5eac3c3e5f3 | ee5fbbd914f64238a5e2d5eac3c3e5f3 | ee5fbbd914f64238a5e2d5eac3c3e5f3 |
| VFX-M103 역류 | 반대로 흐르는 물갈퀴 파면 | sprite | f3b02838187a41a9a4a87c1bfffbd673 | f3b02838187a41a9a4a87c1bfffbd673 | f3b02838187a41a9a4a87c1bfffbd673 |
| VFX-M104 소용돌이 결박 | 끈처럼 감기는 수직 물기둥 | animationclip | 20f2f3cacd1d43e2bd8cffa3c7f49535 | 20f2f3cacd1d43e2bd8cffa3c7f49535 | 20f2f3cacd1d43e2bd8cffa3c7f49535 |
| VFX-M105 차원 해일 | 접힌 문에서 쏟는 차원 해일 | animationclip | 447e2d501cbb42aca4c010b5b8aae1fa | 447e2d501cbb42aca4c010b5b8aae1fa | 447e2d501cbb42aca4c010b5b8aae1fa |
| VFX-M106 심연 급습 | 찢긴 천처럼 접히는 심연 궤적 | animationclip | f068027f21604b999a1489f5c4897e16 | f068027f21604b999a1489f5c4897e16 | f068027f21604b999a1489f5c4897e16 |
