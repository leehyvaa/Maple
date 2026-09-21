# 몬스터 스킬 전용 원화 제작·등록

2026-09-21 · **54종 / 162 프레임 슬롯 / 고유 sprite 137개 등록**

기획의 미매칭 48종과 출처 보류 6종을 대상으로 제작했다. 각 원화는 128×128 투명 PNG이며 64×64 논리 픽셀 격자를 사용한다. 같은 스킬 내부에서 동일한 프레임은 같은 RUID를 사용한다. 서로 다른 스킬의 PNG 해시·RUID 중복은 없다.

[전체 원화 보기](index.html) · [등록 원장](manifest.json) · [기획](../../Docs/plan/Monster_Skill_Unique_VFX_Plan.md)

## 등록 상태와 남은 작업

- 실제 월드 소유 그룹의 sprite/skill에 등록. Point / Clamp / 중심 피벗(0.5, 0.5).
- 아래 RUID는 단일 PNG의 sprite RUID다. 완성 animationclip RUID로 사용하지 않는다.
- 세 프레임은 실루엣·변형 검토용 원화 초안이다. 부드러운 동작의 중간 프레임, 스킬별 시전·타격·상태·종료 클립은 추가 제작·조립 대상이다. 프레임 차이가 없는 항목은 정적 레이어로 사용한다.
- 실제 결과 cue, 3타 순서, 빗나감·면역, 지속시간과 종료 정리는 게임 연결 단계에서 검증한다. 원화의 장식 수로 타수를 판정하지 않는다.
- 공식 가이드와 현재 MCP를 확인했으나 animationclip 생성 API는 제공되지 않는다. Maker AnimationClip Editor의 타임라인 조립·업로드가 남아 있다. 현재 Maker MCP 입력은 Play 입력이므로 해당 에디터를 조작할 수 없다.
- 후속 적용: 54종 원화가 실제 코드·CSV의 시전/타격/아이콘에 연결되었다. 프레임 0/1만 사용하며 프레임 2는 제작 소스로 보존한다. [현재 매핑](../../Docs/plan/Monster_Skill_RUID_Mapping.md)을 참조한다. 단일 sprite 재생과 완성 애니메이션 패키지는 구분한다.

## 프레임 RUID

| 제작 키 / 스킬 | 프레임 0 | 프레임 1 (대표) | 프레임 2 |
|---|---|---|---|
| VFX-M001 말랑한 완충 | `f0c7bbd42495406cb1f441f6aadeb668` | `44387d0bee7c4f3295aa9b95704f2381` | `59fb8002672644b3955d9cda1e142f26` |
| VFX-M002 버섯 드롭킥 | `f8050a65fa704e36aec9bb83399e1096` | `d358007b838041a0b48edafc97df44e4` | `c30259ef83924b4d96bbd27ecc33b6ee` |
| VFX-M003 쇠약 포자 | `0700372c9a244f4a9552280f59316e12` | `c1e97116fe5d4aa7b2497a2cb5e9b5ff` | `97a4aef26a4c4aa0829b1e931b907e41` |
| VFX-M006 암흑 뿌리장 | `cbe216f1d5724a0bade3122d6152b620` | `b1ec50a32be349c38980b65e18ce8254` | `704e411148e548c98565e88a2d1b963d` |
| VFX-M009 포식자의 분쇄 | `a4f3a0e9985b4fa684078dcd0f9b833a` | `a7344e0635534bf7a2cfd99f8f8afeb3` | `1043860b0f494eb48063d482c192f447` |
| VFX-M010 포식 돌진 | `03de61f3bc17478497b251ba26cccb73` | `afc919237dca4e3cb3dc0b3611cdfb92` | `3743b829118746d39eab14d8e912ca64` |
| VFX-M012 저주 비늘 | `21210b216b4945ee8c8a37f00afec228` | `a73fca86b5ad48dfb0389568c528f918` | `400b2c78f1e94c6c933937d283637fe2` |
| VFX-M014 혼합 암석피부 | `0bb9c7050e0f45cbad32cdcc21a4e5c4` | `343568bf10d04243bb13c64e394c52cd` | `f7981cd8b75b49048ca0a5c45432285b` |
| VFX-M015 구리 송곳니 | `49980704d3684ef7b2d4d74d95a94429` | `341c6f8ce9dc44808c6a463114e55820` | `adf61f8404284e13b63fb9fcfd75405f` |
| VFX-M016 구리 비늘 | `de2c4c955ab343909cde909ef02d27e0` | `67559948ef9e4e28bc3e64488b6de8b9` | `6adb0db0143843ab848d813cda10ca17` |
| VFX-M019 균열 탐지파 | `2ba4b3beab8d4221a82afdb682811d55` | `d7d8304588284c48a272086678deffd9` | `f2bd3e0519e647e0acbda61db83611d7` |
| VFX-M022 발화 표식 | `3ebb5d2551e44359b2affa0a85aadc33` | `84f8fbe62adc4dd7800f06b98d71f56e` | `3709312a83454d3c9e7eaedeba7c27be` |
| VFX-M027 꺼지지 않는 심지 | `d0fb8537497e4c7ebdf2dfadb7becfc4` | `87b2604188f5423aab4f518adcbdb92a` | `87b2604188f5423aab4f518adcbdb92a` |
| VFX-M028 멧돼지 박치기 | `8484bbf7caa643d38ac16d9bbd4f4dcb` | `8484bbf7caa643d38ac16d9bbd4f4dcb` | `b2afa0e8b5594faebb6165020c3dce8b` |
| VFX-M029 불타는 엄니 | `e28f80db171a4efaa1a313f62f4e9c90` | `c13d44836ca64fe494b33b34609972cf` | `de7f18d8dc8249dab5d3c06f40fa7383` |
| VFX-M032 잿불 폭발 | `964d73fda43c41e388309ce4fbec39b4` | `964d73fda43c41e388309ce4fbec39b4` | `344c59543e93495386f1a0ffaf56ba73` |
| VFX-M034 차원 분화 | `652e66f2035d4864a1c22be6e65a4c68` | `d1ad4c9ba0aa413d8df02b9cb15277f5` | `f19b39b06e00469f87414acfb4ee92a1` |
| VFX-M036 용염 낙인 | `e112215fd4c04dbdae7dea705cd0dade` | `e112215fd4c04dbdae7dea705cd0dade` | `e112215fd4c04dbdae7dea705cd0dade` |
| VFX-M037 작은 불숨 | `631fd6c889074cc296f34418e009fbb5` | `e00cfb4edb0146e997cb3e288a3d1a3c` | `f07acd0ca2ac481ebc500ef447c34b0f` |
| VFX-M038 응축 화염폭탄 | `b14f98471f324c61a5d49005f6189c37` | `fb493384ff6847ee8d206c922209d3a5` | `666b95d242cc4f42a133fde039253c87` |
| VFX-M039 불씨 수류탄 | `1866cb1bc8e94967b13b747ec60f9924` | `1866cb1bc8e94967b13b747ec60f9924` | `d08458eea2a241df9d360c7aa8f4ae16` |
| VFX-M041 해적의 경계 | `c0342be8c6714ab1a21e45f30795c9cf` | `c0342be8c6714ab1a21e45f30795c9cf` | `c0342be8c6714ab1a21e45f30795c9cf` |
| VFX-M044 화염견 충돌 | `f5ae2283c9404d85b060dfe086440e96` | `2af2b3e84213438db5715619aa197e3f` | `5f54cbfc80f04255953cb60417e45b29` |
| VFX-M046 공허 추적 낙인 | `88853f9905df407bbd08202febdb04a2` | `ba16ad2cd98b47ab93abc957c8fb5035` | `4f2fcc4bcdd24b0aaa47371e21dbca69` |
| VFX-M049 심연의 재생 | `5a786c8c7bb4400090dfc5cc262a0311` | `0f74b1e7f857434cab3a1574b58538f2` | `ac48020344704711a686eb422e74d3c7` |
| VFX-M051 마력 분쇄권 | `26c8ece04ae940aa9646526227981465` | `26c8ece04ae940aa9646526227981465` | `50f6ded1aff44f36aba6ef18a07ca671` |
| VFX-M052 압쇄 이빨 | `610cdbfe877d4197ab3fcae5b5ef86e8` | `4c3ac0bd109a44a299bd551b5ced6833` | `b636617ca8bf4510908afcec07542fdc` |
| VFX-M053 망령의 봉인 | `4c1fd2373aef495a82764af4d03607c4` | `4c1fd2373aef495a82764af4d03607c4` | `4c1fd2373aef495a82764af4d03607c4` |
| VFX-M054 망각의 파동 | `964cc4f0753b419d92f7d1fbdde4ae4a` | `964cc4f0753b419d92f7d1fbdde4ae4a` | `f6bb8e1d5ae542d6ae9847ccff235357` |
| VFX-M056 시간의 함몰 | `4e9f7f6466724d399d76c116c6a6a958` | `85dfa584805448709642655dd5cbcf23` | `1620437f932b4de398a50032cf912984` |
| VFX-M059 부패 바나나 | `361f5ea088fc4bfc8ec5cc98d64328cf` | `361f5ea088fc4bfc8ec5cc98d64328cf` | `36af5cbc5041463e9b155a0cf7199dfd` |
| VFX-M063 암석 탄환 | `68648a64d9b44561944ebfb021fc6c97` | `7e53e2d5e9bc4bbb9630d1cf9c82e273` | `69e915448e5c478fa4c158184c2b6923` |
| VFX-M065 여우불 삼연격 | `ed890bb7eeb74516b7acc754edc31f5a` | `13238abf074f43ec924a689648374e13` | `d84092d4f3824f6d867f30f8d038014c` |
| VFX-M067 도깨비 방망이 | `17a4b5c5689a4c3dbb1de0c35f8b3146` | `17a4b5c5689a4c3dbb1de0c35f8b3146` | `a77692532f994fd798b6087701e6be21` |
| VFX-M068 도깨비 재주 | `fdc92651b54245c1a4ddda0f4d0fea17` | `8149dee1e68346b688c633fec608153b` | `cd8a48d90f684d44b9bd163492957f39` |
| VFX-M070 썩은 손아귀 | `e7be317cde7a49dcba2062d8ab143f7c` | `e7be317cde7a49dcba2062d8ab143f7c` | `e7be317cde7a49dcba2062d8ab143f7c` |
| VFX-M072 엘리쟈의 봉인 | `a66a62bc8a2e43df882724c9b0f682e1` | `ae63ee2aa44c43c2bc2ea1f29115577c` | `bd4bd4ae1d02495ab2c9b199d8820b8b` |
| VFX-M076 합동 급강하 | `7ef8620ac9c045f095ed6569a434b3ad` | `372c7fdd302c4ba8aa5eb2f11bc5cfbb` | `43a22a9454a749cfa6d7d021639c8620` |
| VFX-M077 혹한의 예고 | `cbc5976825e142f1a918f80ab941aa03` | `bb76fbb279214217b5236efc5710a905` | `dccab6445eb44d098737c04ce722cad0` |
| VFX-M078 빙벽 강타 | `9ab1ba29133c4cb1ab924a4eb1bd9638` | `9ab1ba29133c4cb1ab924a4eb1bd9638` | `ee188a2297c9491d9aa7a9dce8f0e2ad` |
| VFX-M079 절대 빙벽 | `f11f553f4f3541ada08c1546b20e7313` | `ef18ac61ddf04ede90ebbc59f49a09bc` | `0a4c37b61f814de9bb3b222cb214ec0f` |
| VFX-M080 영도의 물결 | `ac1b4e19f6224351bd9b7ddcc02428d4` | `ac1b4e19f6224351bd9b7ddcc02428d4` | `ac1b4e19f6224351bd9b7ddcc02428d4` |
| VFX-M081 설원의 추격 | `13bc6b40eab24a91a446b84a8750a8d7` | `13bc6b40eab24a91a446b84a8750a8d7` | `13bc6b40eab24a91a446b84a8750a8d7` |
| VFX-M082 얼어붙은 집념 | `bb0529617f2445bebf6625cd81271c01` | `fe62a7dedf0d4c8583b28e63b614c856` | `e6a2d66d08ec4e939c6c12d6cd4f3b68` |
| VFX-M084 서리 이빨 | `8b77aa60c924423a880b472b5a370d58` | `f6c8439357f04a688fabe3ecf6b123ac` | `c0e67e869b9c49a5933d789cd7a2650e` |
| VFX-M085 서리 돌풍 | `91ca3df2e6564100a1884ef548cdcee6` | `91ca3df2e6564100a1884ef548cdcee6` | `a86d6dd120bf46308d814eb2a9d53ace` |
| VFX-M087 차원 눈보라 | `4f72c6db8f4143d698655b889839548e` | `85be5aec47ab4d819ae4da0b86989483` | `d154e11f3a0d4ea5b309514088ed36f2` |
| VFX-M090 감독관의 위압 | `ebb4b389adc9469c9d439d6bec615980` | `48d0f42107be42cea2fcb81973aa68f7` | `66835f6560a0425e9e1b52a4f4669b9f` |
| VFX-M093 뼈갑옷 | `7cef4c27cf6a4eb0ae5ca3ee615fb1de` | `b2b1544e2606457da1b30c0ce12656cd` | `ae0692c4fd73453f80da397b5e7f092a` |
| VFX-M096 갑각 돌진 | `20f838e6bbfe4a8293ec0d164e54273a` | `eba0e4cf360147808a6919f2051ea0ca` | `3871825b68f743f7a8a1148c5afab044` |
| VFX-M098 사각 찌르기 | `60761e333b724201ba953d58959ea50a` | `50d302f0b8e346edb519b3823e8cf402` | `05acf30a6dc0445cb9ad3da466d9e1ce` |
| VFX-M099 촉수 연타 | `34683e8ff96b41389f5f7b321fa9398f` | `aae60f8c9c49404db875ddb7b1e0441f` | `878fd052f2cf4dbb8aa78fad30efbc26` |
| VFX-M101 집게 끊기 | `c9d9c7c7cbc746c59057e0462fa4a677` | `c9d9c7c7cbc746c59057e0462fa4a677` | `db81654cac9f47acaf88fe64fbbaebd1` |
| VFX-M103 역류 | `f3b02838187a41a9a4a87c1bfffbd673` | `f3b02838187a41a9a4a87c1bfffbd673` | `f3b02838187a41a9a4a87c1bfffbd673` |

## 재현과 검수

원본은 각 폴더의 SVG와 PNG다. 생성기는 tools/msw/builders/generate_monster_vfx_art.cjs이며 msw-painter의 render.cjs로 렌더링했다. 등록된 원장이 있으면 생성기는 덮어쓰기를 거부한다. 기존 원장을 보존하고 별도 출력 경로에서 수정본을 검수해야 한다.

검토판: [1](review-1.png), [2](review-2.png), [3](review-3.png). 검토판은 원화의 형태 확인용이며 게임 런타임 검증 증거가 아니다.
