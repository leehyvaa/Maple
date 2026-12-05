# 메이플 사운드 RUID·전체 화면 적용 계획

작성: 2026-09-29. 코드 반영: 2026-10-01. AudioCueData·BGMTrackData와 클라이언트 재생 경로를 연결했다. 호스트 회귀 검증과 Maker 실제 청취·빌드 검증은 구분한다.

공식 MSW 리소스 검색 API를 msw-search 래퍼로 조회하고, 공통/BGM 후보와 스킬 원본 팩을 상세 조회하여 존재·오디오 유형·길이를 확인했다. 현재 AudioCueData의 고유 효과음은 182개이며, 아래 표는 공통 효과음과 BGM의 대표 목록이다. 전체 효과음 출처는 `../Assets/AudioCueSources.json`에 기록한다. 누락 0건. 검색 설명과 길이를 기준으로 고른 **청취 전 후보**이며 실제 음질·음량·루프 연결부·기기별 재생은 Maker에서 확인해야 한다. 표의 한글 이름은 이 게임에서의 추천 용도다. 원작 곡명이나 특정 보스의 원작 전용 OST라는 의미가 아니다. API가 반환한 식별자는 별도로 기록했다. SNOW_BGM과 LUCID_BGM은 같은 기괴한 벨·현악 분위기의 후보를 공유한다.

2026-09-30 공통 효과음 재선정: 기존 승리음은 DEFEAT에 이관하고 VICTORY·UI_REWARD_FANFARE는 새 팡파르를 공유한다. COIN_PICKUP·LOOT_PICKUP, 상태 분류의 BUFF_APPLY·DEBUFF_APPLY·HEAL_BUFF, 버튼 분류의 나머지 9개 고정 cue를 교체했다. UI_CODEX_OPEN·UI_PANEL_SLIDE·UI_REPORT_OPEN은 유지한다. 각 cue의 sourceLabel과 occupancyMs는 새 공식 음원 설명·길이를 반영한다. 스킬별 603개 phase cue와 동적 RUID 슬롯은 그대로다.

2026-10-01 효과음 변경: COMBAT_REPORT_READY(전투 보고서 준비), ADVICE_SHOW(안내 표시), UI_BACK(뒤로가기), UI_NOTICE_BANNER(알림), LOOT_PICKUP(전리품 획득)을 각각 짧은 차임·기본 클릭·기본 클릭·디지털 알림·아이템 획득으로 교체했다. 공식 상세의 길이에 맞춰 occupancyMs를 올림 보정했으며 기존 음량과 중복 재생 정책을 유지한다.

`BGMTrackData.startSeconds`는 최초 시작 및 반복 복귀 위치(초)다. EXPLORATION=16, NODE_DANGER=5이며 나머지는 0이다. 2026-10-04부터 THEME_FOREST/SNOW/LAVA/RUINS/CANYON 5행은 기존 협곡 음원(7586bf26fa90474fa04bf5d4204c30ce)을 0초부터 공유한다. trackId와 stateKey는 테마별로 유지하며 향후 각 행의 ruid·시작 위치를 개별 교체할 수 있다. `BGMStateLogic`은 0초 곡을 SoundService.PlayBGM으로 재생하고 SetBGMVolume으로 음량을 조절한다. 오프셋 곡은 상시 활성 `CommonBackgroundUI/BGMSpeaker`의 독립 SoundComponent(Bgm=false)를 사용한다. 음량 0에서 Play를 먼저 요청하고 클립 로드·재생 시작을 확인한 뒤 SetTimePosition으로 이동하여 현재 Master×BGM×트랙 음량을 복원한다. 서비스의 사전 로드만으로 컴포넌트 준비가 끝났다고 가정하지 않으며, 로드 확인 후 Play를 다시 호출하지 않는다. 오프셋 곡은 종료 감지 후 같은 절차로 지정 지점부터 반복한다. UI 참조가 늦으면 경로로 다시 연결하고, 15초 대기 실패 후에는 다음 동일 상태 요청으로 재시도할 수 있다. 대화·관리·상점·소셜은 ApplyState에서 HOME으로 통합하여 화면 이동 중 위치와 진행 중인 페이드를 유지한다. 사운드 시연도 같은 시작 위치를 사용하며, 정지·선택 변경·세션 종료는 로딩과 반복을 취소한다.

## 추천 구성

본부는 편안하게, 탐험 노드 지도는 낮은 긴장감을 계속 유지하고, 전투에서 리듬을 올린다. 노드마다 BGM을 처음부터 다시 재생하지 않는다. 전투 노드의 일반 클릭·가리키기를 제외한 사용자 조작에는 해당 의미의 피드백을 연결하되, 한 번의 클릭에서 공통 클릭·위젯 클릭·화면 클릭이 겹쳐 재생되지 않도록 한 경로가 소유한다.

- 전투 노드: 전투 노드(NODE)에서는 AudioCueLogic이 UI_CLICK_PRIMARY·UI_CLICK·UI_CLICK_DYNAMIC·UI_HOVER를 요청 시점과 지연 재생 시점 모두 차단한다. 일반 버튼·캐릭터 선택·드래그·위젯 입력음이 전투 연출에 섞이지 않으며, 타격·스킬·보고서 열기 등 의미 효과음은 유지한다. 노드를 벗어나면 일반 입력음이 다시 적용된다. 일반 클릭 2개 cue는 공식 Universal Resource Collection의 Button Click SFX 972843e759204d3e9ad84e7d3fa94f83(0.261초, 점유 262ms; 메이플스토리 원본 BtMouseClick과의 동일성은 미확인)을 사용한다.
- 본부·편성·정비: HOME_BGM. 버튼은 UI_CLICK, 저장/편성 확정은 UI_CONFIRM.
- 탐험 노드 지도: **던전 테마 BGM**을 사용한다. 이동 박동 효과음은 제거했다.
- 위험 노드·보스 접근: NODE_DANGER_BGM으로 전환. 보스 공개 경고 효과음은 제거했다.
- 숲·설원·용암·유적·협곡의 개별 활동 장면: 테마 BGM. 일반 노드 지도와 같은 테마 음악을 유지한다.
- 일반 전투: BATTLE_BGM. 일반/히든 보스: BOSS_BGM. 차원 보스: 스우 전자 비트, 데미안 기타·브라스, 루시드 기괴한 벨, 윌 신비한 오케스트라 후보.
- 종료: 승리/패배 단발음 후 지도 또는 본부 음악으로 복귀. 결과창과 보고서가 같은 결과음을 두 번 재생하지 않는다.

## 검증된 RUID 후보

효과음 별칭은 AudioCueData의 cueKey로 등록했다. BGM 별칭은 BGMTrackData의 상태별 트랙에 연결한다(HOME_BGM→HOME, NODE_BGM→EXPLORATION, BATTLE_BGM→COMBAT, 테마→THEME_*, 차원→COMBAT_*). 기존 UI_CLICK_PRIMARY 등 호환 cue key도 유지한다.

| 문서 키 / 추천 위치 | RUID · 공식 조회 | 유형 / 길이 | 검색 식별자 |
|---|---|---|---|
| `COMBAT_REPORT_READY` · 전투 보고서 준비 | [`953145d619214c49940b0d5a19b26db4`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/953145d619214c49940b0d5a19b26db4) | effect / 0.731초 | UI에서 알림이나 성공을 나타내는 밝고 짧은 차임벨 소리 |
| `ADVICE_SHOW` · 안내 표시 | [`972843e759204d3e9ad84e7d3fa94f83`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/972843e759204d3e9ad84e7d3fa94f83) | effect / 0.261초 | 기본 버튼 클릭음 (Button Click SFX) |
| `UI_NOTICE_BANNER` · 알림 | [`a1ee58d11da14d74a18b63e31e1cfd25`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/a1ee58d11da14d74a18b63e31e1cfd25) | effect / 0.653초 | UI에서 발생하는 짧고 경쾌한 디지털 알림음 |
| `UI_CLICK` · 일반 버튼·탭·선택 | [`972843e759204d3e9ad84e7d3fa94f83`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/972843e759204d3e9ad84e7d3fa94f83) | effect / 0.261초 | 공식 Universal Resource Collection - Button Click SFX |
| `UI_CONFIRM` · 확인·완료 | [`3d7ff5f7fb2649c89492863db3836d9e`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/3d7ff5f7fb2649c89492863db3836d9e) | effect / 0.313초 | 깔끔하고 밝은 톤의 UI 알림 또는 확인 효과음 |
| `UI_BACK` | [`972843e759204d3e9ad84e7d3fa94f83`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/972843e759204d3e9ad84e7d3fa94f83) | effect / 0.261초 | 기본 버튼 클릭음 (Button Click SFX) |
| `UI_ERROR` · 불가·오류 | [`81122a7025f84ffbb31b3989476ba080`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/81122a7025f84ffbb31b3989476ba080) | effect / 0.679초 | 짧고 반복적인 전자음 형태의 UI 알림 또는 경고음 |
| `MELEE_SWING` · 근접 평타 휘두르기 | [`d2412f8c15ad404081786334ff9a9b43`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/d2412f8c15ad404081786334ff9a9b43) | effect / 0.758초 | skill/40000.img/skill/400004129 _audio/Use |
| `RANGED_RELEASE` · 원거리 평타 발사 | [`cd8bf4312b064b8780f1f59f0acec8ed`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/cd8bf4312b064b8780f1f59f0acec8ed) | effect / 1.149초 | skill/6410.img/skill/64101002 _audio/Use |
| `MAGIC_RELEASE` · 마법 평타 발사 | [`5fd9ddc5564648d1bffc21f3407ecf51`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/5fd9ddc5564648d1bffc21f3407ecf51) | effect / 0.810초 | skill/200.img/skill/2001008 _audio/Use |
| `BASIC_HIT` · 평타 실제 타격 | [`1f863d10464c4d21be427f14ecf59e12`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/1f863d10464c4d21be427f14ecf59e12) | effect / 0.522초 | skill/131.img/skill/1311012 _audio/Hit |
| `HEAL_BUFF` · 체력 회복·정화 | [`f007cd8dd7f54bceb0e223b47a6487be`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/f007cd8dd7f54bceb0e223b47a6487be) | effect / 1.071초 | 마법적인 에너지가 공명하며 반짝이는 느낌의 스킬 효과음 |
| `MANA_MAGIC` · 마나 회복·충전 | [`ab4202ad4cac42a397a120a335bb038f`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/ab4202ad4cac42a397a120a335bb038f) | effect / 0.888초 | skill/200.img/skill/2001008 _audio/Hit |
| `SHIELD_BLOCK` · 보호막·방어 | [`1b1981304dbf4956af61f3462fa779f4`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/1b1981304dbf4956af61f3462fa779f4) | effect / 0.340초 | skill/40000.img/skill/400001011 _audio/Hit |
| `FIRE_BURST` · 화염·스택 폭발 | [`7e62c74fe418413cb5b85d191fcc1f53`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/7e62c74fe418413cb5b85d191fcc1f53) | effect / 0.888초 | skill/210.img/skill/2101004 _audio/Hit |
| `ICE_BREAK` · 얼음·빙결 타격 | [`768c8b964e154866b2c79dafc1215d17`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/768c8b964e154866b2c79dafc1215d17) | effect / 0.653초 | skill/220.img/skill/2201008 _audio/Hit |
| `ELECTRIC_PROC` · 전기·방전 발동 | [`e8e38d3aaf5e4d5c9f9d735e92679835`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/e8e38d3aaf5e4d5c9f9d735e92679835) | effect / 0.940초 | skill/220.img/skill/2201005 _audio/Hit |
| `POISON_APPLY` · 독·액체 효과 | [`fbc82c9f2524497c81aea0a647043ab9`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/fbc82c9f2524497c81aea0a647043ab9) | effect / 0.549초 | skill/211.img/skill/2111003 _audio/Hit |
| `DEBUFF_APPLY` · 약화·봉인·저주 | [`13c63fa45ad543c8889003b5b9bc7a63`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/13c63fa45ad543c8889003b5b9bc7a63) | effect / 1.045초 | 어둡고 신비로운 분위기의 저음 마법 파동 소리 |
| `BUFF_APPLY` · 강화 버프 | [`a0886159306c47b7973b03898ed5b8f7`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/a0886159306c47b7973b03898ed5b8f7) | effect / 0.888초 | 캐릭터의 능력치가 상승하거나 버프가 적용될 때 발생하는 신비롭고 반짝이는 마법 효과음 |
| `LOOT_PICKUP` | [`f399837e702843abb2c8196829101982`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/f399837e702843abb2c8196829101982) | effect / 0.522초 | 필드에 떨어진 아이템을 획득할 때 발생하는 짧고 경쾌한 효과음 |
| `COIN_PICKUP` · 재화 수령 | [`110f1ed7081c40669be64a4e6bc52319`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/110f1ed7081c40669be64a4e6bc52319) | effect / 0.470초 | 동전이나 작은 금속 물체를 획득할 때 발생하는 짤랑거리는 소리 |
| `VICTORY` · 승리·성장·희귀 보상 | [`655fec4efe3643d88eac1c686e5af922`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/655fec4efe3643d88eac1c686e5af922) | effect / 3.892초 | 레벨 업이나 퀘스트 완료 시 재생되는 밝고 경쾌한 팡파르 효과음 |
| `DEFEAT` · 패배·실패 | [`43d1aef974a9473aaf2efdb6edb18477`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/43d1aef974a9473aaf2efdb6edb18477) | effect / 2.448초 | 레벨 업이나 퀘스트 완료 시 사용되는 밝고 웅장한 오케스트라 팡파르 소리 (요청에 따라 기존 승리음을 패배에 재배정) |
| `HOME_BGM` · 본부·정비 | [`8d329b0f7c38425ea3865dd805facea9`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/8d329b0f7c38425ea3865dd805facea9) | bgm / 74.162초 | sound-304 |
| `NODE_BGM` · 탐험 노드 기본 긴장 | [`fec06ea8a4a943279acfdba9a1f3a1f8`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/fec06ea8a4a943279acfdba9a1f3a1f8) | bgm / 94.981초 | sound-594 |
| `NODE_DANGER_BGM` · 고위험 노드·보스 접근 | [`732c8aeac0624d21bdcfc89bc6244105`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/732c8aeac0624d21bdcfc89bc6244105) | bgm / 144.065초 | sound-237 |
| `FOREST_BGM` · 숲 장면 탐험 | [`86c104bf5ff84f8693a471ef40105975`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/86c104bf5ff84f8693a471ef40105975) | bgm / 135.158초 | sound-283 |
| `SNOW_BGM` · 설원 장면 탐험 | [`a19fe95385bf47279f25655fc1032c98`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/a19fe95385bf47279f25655fc1032c98) | bgm / 92.212초 | sound-356 |
| `LAVA_BGM` · 용암 장면 탐험 | [`6b9c0771ceee4fe998aa7660ca138c3d`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/6b9c0771ceee4fe998aa7660ca138c3d) | bgm / 73.691초 | sound-217 |
| `RUINS_BGM` · 유적 장면 탐험 | [`86d7d753c1f34a9dac6942ffc7735fed`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/86d7d753c1f34a9dac6942ffc7735fed) | bgm / 123.611초 | sound-284 |
| `CANYON_BGM` · 협곡 장면 탐험 | [`7586bf26fa90474fa04bf5d4204c30ce`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/7586bf26fa90474fa04bf5d4204c30ce) | bgm / 102.060초 | sound-241 |
| `BATTLE_BGM` · 일반 전투 | [`ac30e4669c3e445783a0ded36cfa52e2`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/ac30e4669c3e445783a0ded36cfa52e2) | bgm / 145.946초 | sound-383 |
| `BOSS_BGM` · 일반·히든 보스 전투 | [`7743f93c29674b7a96bd6b644f8ba7a0`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/7743f93c29674b7a96bd6b644f8ba7a0) | bgm / 131.291초 | sound-249 |
| `LOTUS_BGM` · 스우 전투 후보 | [`82a6606e1a074934be368b8e4a642b45`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/82a6606e1a074934be368b8e4a642b45) | bgm / 130.534초 | sound-275 |
| `DAMIEN_BGM` · 데미안 전투 후보 | [`1d218b1555594e259e8dd37f205c9be0`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/1d218b1555594e259e8dd37f205c9be0) | bgm / 97.959초 | sound-62 |
| `LUCID_BGM` · 루시드 전투 후보 | [`a19fe95385bf47279f25655fc1032c98`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/a19fe95385bf47279f25655fc1032c98) | bgm / 92.212초 | sound-356 |
| `WILL_BGM` · 윌 전투 후보 | [`80a18b7f3e87412e8e8c487cdb8a065b`](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/80a18b7f3e87412e8e8c487cdb8a065b) | bgm / 153.626초 | sound-268 |

## 버튼과 모든 조작의 사운드 적용 범위

| 화면·조작 | 사용할 후보 | 재생 조건·횟수 |
|---|---|---|
| 공통 버튼, 메뉴, 탭, 목록 항목, 페이지, 필터, 정렬, 검색 실행 | UI_CLICK | 실제 입력을 수락했을 때 1회. 화면 재렌더링은 무음 |
| 버튼 hover·키보드 포커스·아이콘 툴팁 진입 | UI_CLICK | 작은 음량, 서로 다른 항목으로 진입할 때 1회. 같은 항목 위 매 프레임 반복 금지 |
| 확인·적용·저장·구매·판매·강화·우편 발송 | UI_CLICK → UI_CONFIRM 또는 UI_ERROR | 누를 때 클릭, 서버 처리 결과 때 성공/실패. 성공 응답 이전에 성공음 금지 |
| 닫기·취소·뒤로·상세창 닫기·ESC | UI_BACK | 해당 동작 수락 시 1회 |
| 비활성 버튼·재화 부족·사용 불가·입력 오류 | UI_ERROR | 사용 시도/검증 실패를 수신하는 경로에서 1회. 중복 에러 토스트와 공유 |
| 체크박스·토글·라디오·배속 0.5/1/2 | UI_CLICK | 실제 값이 바뀔 때 1회 |
| 음량 슬라이더 | UI_CLICK | 드래그 종료 또는 키보드 변경 묶음 종료 시 1회. master=0이면 설정 존중 |
| 스크롤·드롭다운·텍스트 입력 | UI_CLICK | 드롭다운 열기/선택, 스크롤 시작/페이지 이동, 입력 확정에만. 픽셀·문자마다 재생하지 않음 |
| 대원 선택·편성·장비/스킬 장착·교체 | UI_CLICK / UI_CONFIRM / UI_ERROR | 선택은 클릭, 드롭/장착 성공은 확인, 잘못된 위치는 오류 |
| 배치 드래그 시작/드롭·진형 변경 | UI_CLICK / UI_CONFIRM / UI_ERROR | 시작과 결과에 각 1회. 드래그 중 매 위치 갱신은 무음 |
| 던전 선택·출정·노드 선택·이벤트 선택지 | UI_CLICK | 선택/요청 수락 시 1회. 실제 이동 연출에 별도 효과음 없음 |
| 노드 이동·전투 준비·전투 시작·후퇴·귀환 | UI_CONFIRM | 실제 상태 전환에 맞춤. BGM 소유자는 전환 완료 상태를 따른다 |
| 몬스터 우클릭·버프 아이콘 탭·+N·상세 페이지 | UI_CLICK / UI_BACK | 상세가 실제 열림/선택 변경/닫힘에 1회. 초상화 갱신·남은 시간 갱신은 무음 |
| 상자·아이템·골드·희귀 보상·대원 성장 | LOOT_PICKUP / COIN_PICKUP / VICTORY | 수령 결과 확인 시. 묶음 수령은 대표음 1회 |
| 회복·휴식·정화·치료 완료 | HEAL_BUFF | 실제 회복 결과/완료 시 1회 |
| 우편 도착·예약 공지·운영 알림 | UI_CONFIRM | 새 알림에 1회, 목록 재조회/재접속 중복 알림 방지 |
| 운영자 재화 복원·회수·권한 변경·이벤트 예약 | UI_CLICK → UI_CONFIRM 또는 UI_ERROR | 확인창과 서버 결과 경로 구분. 운영자에게만 재생 |

전체 조작 적용은 공통 위젯과 화면별 수동 입력을 함께 점검한다. 접근 불가능한 비활성 버튼은 별도 입력 수신 설계 없이 소리가 나지 않으므로, 금지 사유를 보여주는 클릭 수신 영역 또는 공통 검증 실패 이벤트를 연결한다.

## 기본 공격 사운드

| 종류 | 시작·발사 | 실제 명중 | 연결·주의 |
|---|---|---|---|
| 검·단검·도끼 등 근접 | MELEE_SWING | BASIC_HIT | WINDUP은 예고 소리, 타격은 실제 피해 적용/연출 착탄 시점. 회피·취소에는 타격음 없음 |
| 활·투척 등 원거리 | RANGED_RELEASE | BASIC_HIT | 공통 발사 후보다. 원작 활시위 전용음으로 확인한 것은 아님. PROJECTILE 실제 출발 1회, PROJECTILE_IMPACT 1회 |
| 지팡이·마법탄 | MAGIC_RELEASE | MANA_MAGIC 또는 BASIC_HIT | 실제 발사/명중을 나눔. 피해 타입 또는 검증된 장비 외형을 기준으로 선택 |
| 몬스터 몸통 평타 | 기존 visual.attackSfx | 기존 visual.damageSfx | PresentationAssetCatalogLogic의 해당 몬스터 음을 우선. 없는 경우만 공통 평타 후보 사용 |
| 치명타·넉백 | 기본 발사 유지 | BASIC_HIT을 조금 강조 | 치명타가 확정됐을 때만. 같은 타격에 일반음·강조음을 중복 쌓지 않음 |

장비 외형의 애니메이션 선택 규칙은 바꾸지 않는다. 사운드만 장비/피해 계열로 선택하며, 몬스터 고유 공격음과 공통 대체음을 동시에 내지 않는다.

## 스킬 사운드

| 스킬 계열·사건 | 권장 후보 | 재생 시점 |
|---|---|---|
| 화염·점화·폭탄 | MAGIC_RELEASE → FIRE_BURST | 시전 확정 → 실제 폭발/명중 |
| 얼음·빙결 | MANA_MAGIC → ICE_BREAK | 시전 → 빙결 타격. 단순 둔화는 DEBUFF_APPLY |
| 전기·방전·스우 | ELECTRIC_PROC | 실제 방전/레이저 발동. 긴 소리여서 매 평타 대체로 쓰지 않음 |
| 독·중독·독 장판 | POISON_APPLY | 최초 부여/장판 생성. 매 DOT tick 대신 간격 제한 |
| 체력 회복 증가·회복·흡혈 | HEAL_BUFF | 버프 신규 적용 또는 유효 회복 시. 지속 회복은 묶어서 재생 |
| 마나 회복 증가·충전 | MANA_MAGIC | 신규 적용/충전 완료. 자연 마나 회복 매 tick은 무음 |
| 체력 회복 감소·마나 감소·봉인·약화 | DEBUFF_APPLY | 실제 상태 적용 성공. 갱신만 된 동일 상태는 간격 제한 |
| 스턴·구속·넉백 | BASIC_HIT / DEBUFF_APPLY | 실제 제어 효과 성공 시. 면역/저항에는 성공음 없음 |
| 보호막·피해 감소 | BUFF_APPLY, SHIELD_BLOCK | 생성/강화에 버프음, 막아낸 타격에 방어음. 무효 피해마다 난사 금지 |
| 공격력·속도 증가 버프 | BUFF_APPLY | 신규 버프/실제 단계 상승 1회 |
| 버프 제거·디버프 정화 | HEAL_BUFF / DEBUFF_APPLY | 제거 성공 시. 만료된 목록 재렌더링은 무음 |
| 스택 획득 | 작은 BUFF_APPLY 또는 UI_CLICK | 실제 스택 수 증가 시, 짧은 전역 간격으로 제한 |
| 임계 스택 발동 | MAGIC_RELEASE → 계열별 FIRE_BURST/ELECTRIC_PROC/ICE_BREAK | STACK_PROC의 procId당 1회. 날아가는 이펙트 출발과 도착에 나눔 |
| 차원 보스 강력한 패턴 | 계열별 타격음 | 별도 경고음 없이 실제 발동에 타격. 데미안 화염, 루시드 마법, 윌 저주 계열 후보 |

위 표는 스킬 ID가 없는 공통 효과의 대체 기준이다. 2026-09-30 음원 교정: 201개 스킬의 603개 phase cue는 168개 고유 음원을 사용한다. 실제 스킬 효과에 맞는 공식 원본 팩의 Use/Hit를 우선하고, 음원이 없거나 시각 팩의 의미가 다르면 같은 공격·속성의 검증된 음원을 지정한다. 난수·ID 해시 배정과 Loop/End의 타격음 전용은 사용하지 않는다. 회복·정화와 스택 발사도 해당 스킬 HIT/CAST를 우선한다. 사용/적중/발동 기본 음량은 0.32/0.36/0.48, 적중 우선순위는 60이다. `soundCategory`는 시연 세부 분류, `sourceLabel`은 실제 음원 출처 이름이며 재생 정책과 별개다. RUID별 공식 유형·초 단위 길이·원본 pack/path는 `Docs/Assets/AudioCueSources.json`에 기록한다. 동일 스킬에 원본 음원이 검증되면 계열 공통음보다 우선한다. 모든 스킬에 서로 다른 RUID를 무리하게 배정하지 않는다. 현재 MonsterSkillData·UniqueSkillEvolutionData의 시각 RUID는 소리가 아니므로 casterRuid/hitRuid를 SoundService에 넘기지 않는다. 구현은 기존 AudioCueData에 `SKILL_CAST:<skillId>`, `SKILL_HIT:<skillId>`, `SKILL_PROC:<skillId>`를 등록하는 방식이다. MonsterSkillData 151개와 UniqueSkillEvolutionData의 단계 ID 50개, 총 201개 ID에 603개 phase cue를 연결한다. 전체 AudioCueData는 637행이며 새 데이터셋을 만들지 않는다. 시전/명중/임계 발동 때 해당 phase만 사용하며, PROC 행이 있다고 모든 스킬에 스택 기믹을 추가하는 것은 아니다.

## 탐험 노드 긴장감·음량 정책

다음 수치는 초기 조정안이며 청취 후 튜닝한다. 최종 SFX = master × sfx × volumeScale, BGM = master × bgm × 장면 기본 음량. UI도 현재는 SFX 버스를 쓴다.

| 그룹 | 기본 음량 | 최소 간격 | 동시 수 / 우선순위 | 반복·정리 |
|---|---:|---:|---|---|
| UI 클릭·hover | 0.30 / 0.10 | 80 / 150ms | 2 / 15 | 단발. hover는 클릭보다 낮음 |
| 확인·취소·오류 | 0.40 | 150ms | 2 / 25 | 요청/조작 단위 중복 방지 |
| 노드 이동 박동 | 0.20 | 1,700ms | 1 / 30 | 이동 시작 1회, 빠른 연속 이동은 합침 |
| 보스 조우 경고 | 0.50 | 3,000ms | 1 / 90 | 조우/패턴 ID당 1회 |
| 평타 시작·명중 | 0.25 / 0.35 | 90 / 100ms | 각 3 / 25·35 | 다수 유닛 동시 타격 감쇠 |
| 스킬 사용·적중 | 0.32 / 0.36 | 150ms | 3 / 55·60 | 스킬 발동 ID·대상·단계로 중복 제거 |
| 스택 발동·보스 주요 타격 | 0.48 | 250ms | 2 / 85 | 취소·리플레이 스킵에서는 미재생 |
| 승리·패배·희귀 보상 | 0.55 | 1,000ms | 1 / 95 | 결과 ID당 1회 |
| 본부 / 노드 / 전투 BGM | 0.25 / 0.22 / 0.32 | 장면 변경 시 | BGM 1개 | 0.4~0.8초 페이드 전환 제안 |

- 캐릭터 선택·탐험 로딩은 EXPLORATION, 로딩 종료 후 기본 노드 지도는 던전 THEME_*를 사용한다. 위험도가 올라가면 NODE_DANGER_BGM으로 **상태 전환할 때만** 바꾼다. 이동할 때마다 처음부터 재생하지 않는다.
- 주변 새/바람/불길은 테마 장면에서 낮게 사용한다. 노드 지도의 긴장감을 흐리지 않도록 새소리 빈도는 낮춘다. 설원·협곡은 바람 공유 가능, 유적은 DEBUFF_APPLY를 매우 낮은 음량의 간헐 잔향 후보로 검토한다.
- BGM은 동시에 하나만. 일반·히든 보스보다 실제 차원 보스 monsterId 매핑이 우선하며 화면 이탈/귀환 시 장면 상태로 복원한다.
- 일시정지 시 새 전투 효과음은 중지하고 BGM은 유지 또는 감쇠한다. 0.5/1/2배속은 cue 시점을 따르되 소리의 피치를 바꾸지 않는다. 스킵은 누락 cue 소리를 한꺼번에 재생하지 않는다.

## 반영된 코드와 소유권

- **효과음**: AudioCueLogic의 기존 볼륨·쿨다운·그룹 한도·우선순위를 재사용한다. UI 그룹은 프레임 안에서 우선순위가 높은 요청 하나로 합친다. 네이티브 버튼·기존 PlayClick·UIWidgetSoundCueEvent가 같은 클릭을 중복 재생하지 않는다. 잘못된 동적 RUID는 합치기 전에 거부한다.
- **공통 입력**: UIAudioFeedbackLogic이 /ui의 현재 자식과 EntityAddChildrenEvent로 추가된 컨트롤을 한 번씩 구독한다. ButtonClick, hover, 터치 선택, 드래그 시작, 슬라이더 드래그 종료, 입력 제출/변경 확정, 스크롤 영역의 휠 입력에 연결한다. 엔티티 종료/세션 종료 시 구독을 해제한다. 네이티브 입력 이벤트가 없는 비활성 컨트롤은 새 클릭 영역을 생성하지 않는다.
- **전투**: PlacementCombatPresenterLogic.ApplyCue의 착탄 대기 통과 뒤 GameAudioPresentationLogic.OnCue가 실행된다. 근접 WINDUP, 원거리 PROJECTILE, 스킬 시전, 유효 DAMAGE/HEAL, INSPECTION 효과 증가를 처리한다. MAGIC 투사체는 마법 발사음이며 몬스터 원본 attackSfx/damageSfx를 공통 평타음보다 우선한다. STACK_PROC는 기존 투사체 출발·착탄에 각각 연결한다. 동일 cast/proc ID, 상태 재표시, 회피·0 피해는 재생을 억제한다.
- **중단**: 일시정지·스킵·전투 화면 Stop에서 전투 그룹의 잔류 SFX를 정리한다. 스킵 cue의 suppressAudio를 존중하며 BGM 피치는 배속에 따라 바꾸지 않는다. StopGroups는 다른 그룹이 같은 RUID를 사용 중이면 해당 음원을 끊지 않는다. master/SFX=0은 일회음도 중단하고, 반복음 의도는 음소거 해제 때 복원한다.
- **탐험**: 파티 마커 이동 효과음은 제거했다. 평상 지도는 던전 THEME_*, 침략/폐쇄 경고/현재 보스 노드는 NODE_DANGER다. 활동·이벤트 장면은 THEME_FOREST/SNOW/LAVA/RUINS/CANYON, 환경 효과음 5종과 8초 주기 재생은 제거했으며 활동 장면은 BGM을 사용한다.
- **음악**: 기존 BGMStateLogic이 유일한 PlayBGM 소유자다. GameAudioPresentationLogic은 상태 선택만 보조하며 별도 음악 재생기를 만들지 않는다. BGMTrackData는 19개 상태/19행이다. 같은 RUID를 쓰는 본부·정비·결과 전환이나 같은 지도의 반복 렌더링은 음악을 재시작하지 않는다. 페이드 도중 볼륨 변경과 음소거도 즉시 반영한다.
- **차원 보스**: 실제 SPAWN monsterId의 boss_dimensional_forest/snow/lava/ruins를 각각 LOTUS/DAMIEN/LUCID/WILL로 해석한다. 네 보스의 명중·발동음도 전기/화염/마법/저주로 배정한다. 일반·히든 보스는 BOSS, 일반 전투는 COMBAT이다. 원작 전용 OST임을 의미하지 않는다.
- **결과·알림**: REQUEST_RESULT의 clientActionId를 최대 128개 기억하고 읽기/폴링 성공은 무음 처리한다. 실패는 UI_ERROR, 수령은 LOOT_PICKUP, 판매는 COIN_PICKUP, 치료는 HEAL_BUFF, 그 외 변경 성공은 UI_CONFIRM이다. 수동 탐험은 실제 요청 ID와 명령을 연결하여 휴식·이벤트·미니게임 완료·귀환 등에 응답 이후 피드백을 낸다. WAIT/전투 tick에는 성공음을 내지 않는다. 우편 배지 최초 조회는 무음이며 이후 수량 증가, 새 공지 ID에 알림음을 낸다. 같은 공지/배지 재표시는 무음이다.
- **설정**: AudioSettingsApplicationLogic·ClientAudioSettingsPersistenceLogic의 기존 master/bgm/sfx 저장·복원 경로를 그대로 사용한다. UI는 SFX 버스를 사용한다. UI_REWARD_FANFARE는 검증된 VICTORY 후보로 교체했다.

앞의 전체 조작 표는 UX 목표도 포함한다. 키보드 전용 포커스 이동, 입력 자체를 받지 않는 비활성 버튼, 화면별 ESC/드롭 처리 등은 Maker에서 실제 네이티브/위젯 이벤트 발생 여부를 확인해야 한다. 등록한 RUID의 최종 음량·분위기·루프 품질은 청취 후 확정한다.

## 검증 체크리스트

- [x] 공식 검색/상세 API에서 현행 효과음 185개 고유 RUID의 effect 유형·길이 확인. BGM은 기존 검증을 유지한다. 각 표 행의 링크가 해당 상세 API이며 효과음 전체 출처는 `AudioCueSources.json`에 기록했다.
- [x] 검색 결과가 시각 sprite/animationclip인 항목은 추천 사운드에서 제외.
- 환경음 제거 후 AudioCueData 637행·BGM 19행. 로더·시연 호스트 회귀를 검증하며 Maker 시작·청취 검증은 별도다.
- [x] 2026-09-30 사운드/시연 회귀 25개: 원본 음원 출처·서로 다른 계열 재생·회복/스택 발사 음원·세부 분류/출처 검색/로딩 취소 및 201개 스킬 3 phase, 4차원 보스, UI 중복, 음소거/페이드, 실제 ApplyCue 착탄 대기, pause/skip 정리, 상태·우편·공지 중복, 수동 결과·위험 노드 복원. 네이티브 SoundService/타이머/입력은 테스트 대역이다.
- [x] 기존 BGM route·전투 상세/아이콘·인트로/사망·manifest 포함 총 81개 호스트 테스트 통과. self-call audit 707개 스크립트 오류 0.
- [x] 2026-09-30 Maker Refresh/Play: 효과음 185개 로딩 성공(실패 0), 7개 대표 계열의 서로 다른 RUID·길이·실제 재생 확인. Navigate 진입과 효과음/타격/환경 분류·재생 버튼 실제 클릭 확인. 최종 6개 효과음 하위 분류 및 HEAL·PROC 발사 경로의 해당 스킬 음원 승인 로그 확인. 빌드 오류 0건(기존 경고 52건), 런타임 오류 0건. 음색의 주관적 적합도와 아래 혼잡 상황 청취 검증은 별도다.
- [ ] Maker 청취: 버튼을 20회 연속 눌러 피로도 비교, 평타 10유닛 동시 발동·보스 스킬 중첩 음량 확인.
- [ ] 노드 이동 20회/같은 노드 재표시/고위험 진입·복귀에서 BGM 재시작·박동 중복 없음.
- [ ] 위 전체 조작 표의 PC 마우스·키보드·모바일 입력마다 담당 cue 1개 이상 지정, 중복 클릭음 없음.
- [ ] 일반/히든/차원 보스·승리/패배/후퇴·우편/운영 결과에서 성공·실패 의미와 재생 시점 일치.
- [ ] master/BGM/SFX 각각 0/중간/최대·재접속, 배속/정지/스킵, 장면 이탈 시 잔류음 없음.
- [ ] 실제 루프 경계와 클리핑 검사 후 음량·점유 시간 최종 확정.

2026-10-01 탐험 음악 전환: 캐릭터 선택과 MANUAL/AUTO 로딩 중에는 EXPLORATION을 유지한다. 로딩창 종료 시 현재 화면 음악을 다시 결정하며, 탐험 지도와 활동 장면은 던전의 THEME_FOREST/SNOW/LAVA/RUINS/CANYON을 사용한다. 같은 테마의 지도·활동 전환은 음악을 재시작하지 않는다. 기존 위험 노드(NODE_DANGER)·전투·결과 음악 전환은 유지한다.


2026-10-04 호버 효과음 제거: `AudioCueData.UI_HOVER.enabled=false`로 버튼·슬라이더·터치 영역의 마우스 올림과 같은 cue를 쓰던 휠 피드백 소리를 비활성화한다. UITouchEnter/Exit 구독은 툴팁·포인터 상태 추적에 계속 사용하고 클릭·드래그·확정 효과음은 유지한다. 사운드 시연 목록도 기존 enabled 필터로 이 항목을 제외한다.

2026-10-07 일반 대원 스킬 38개 추가의 현행 범위: MonsterSkillData 189개 + 고유 단계 50개 = 239개 ID, CAST/HIT/PROC 717행, 전체 AudioCueData 782행이다. 기존 668행은 그대로 유지하며 114행만 추가했다. 공식 원본 팩과 별도 audio detail API에서 확인한 새 Use/Hit 18개 음원과 기존 의미 일치 음원을 사용한다. Loop/End를 타격으로 전용하지 않으며 모든 스킬에 다른 RUID를 강제하지 않는다. 위 2026-09-30 수치는 당시 구현 이력이다. 현행 스킬 고유 음원 186개, 전체 고유 효과음 227개다. 실제 청취·Maker 반영 결과는 미확인이다.

> 현재 상태(2026-10-22 CSV 실측): 위 수치는 모두 당시 기록이다. 지금 `AudioCueData`는 834행(스킬 239개 ID × CAST/HIT/PROC 717행 + 공통 67행 + 시연 후보 50행), `BGMTrackData`는 20행이다.

owner3의 보관된 호스트 기록은 후보 출처 메타데이터를 읽기 전용으로 적용한 33개 회귀와 717회 디스패치이며, 합친 실제 체크아웃 메타데이터로 재검증해야 한다. Maker 실제 청취 검증은 수행하지 않았다.
