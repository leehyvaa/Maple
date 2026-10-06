# 채광·캐릭터 전투 배경 및 발판 RUID 후보

2026-10-05 갱신 — 사용자 첨부 6장을 시각 기준으로 적용. **5개 테마·5개 변형**으로 관리한다. 설원 B는 사용자의 삭제 요청으로 제외했다. 이전 지역명 중심의 후보보다 아래 이미지 기준을 우선한다.

## 1. 확정된 테마 연결

| 사용자 이미지 | 테마 | 시각 기준 |
|---|---|---|
| 1번 | 용암 | 붉은 균열의 검은 암벽, 뒤에서 빛나는 주황 용암, 검은 암석 바닥. 일반 폐광 목재 배경은 제외. |
| 2번 | 협곡 | 페리온 계열 황갈색 절벽과 돌 지면. 용암·회색 황혼 페리온 톤은 사용하지 않는다. |
| 3번 | 설원 A · 눈 덮인 숲 | 짙은 녹색 침엽수, 두꺼운 눈, 회색 바위와 눈 덮인 가지. 단순 설산 원경만으로 대체하지 않는다. |
| 5번 | 유적 | 야외의 무너진 회녹색 석조 성·아치·성벽과 황갈색 바위. 기존 어두운 실내 석벽·문양 패널은 주 배경에서 제외. |
| 6번 | 숲 | 밝은 초록 거목, 덩굴, 흰 햇살과 안개, 잎이 풍성한 가지 발판. darkforesthut 계열은 추천에서 제외. |

이 문서는 **시각 방향·리소스 후보·광맥/이벤트 UI 적용 결과**를 기록한다. 모든 RUID는 공식 API에서 확인한 sprite이며 완성 맵·배경 template RUID가 아니다. 같은 원본 계열 확인과 첨부 장면 전체의 동일 원본 확인은 다르다. 아래 후보를 조합해 UI 배경과 발판 그림으로 적용했으며, 물리 충돌용 Foothold는 추가하지 않았다. 현재 적용·검증 범위는 §10~11을 따른다. §2~7 표는 최초 검색 후보이며 현재 적용 목록은 §11 및 JSON의 appliedAssets다.


## 2. 용암 — 1번 이미지

붉은 균열의 검은 암벽, 뒤에서 빛나는 주황 용암, 검은 암석 바닥. 일반 폐광 목재 배경은 제외.

[사용자 참고 이미지](../Assets/BackgroundRUID_20261005/reference-01.png)

| 역할 | 후보 | RUID | 원본 크기 | 확인 범위 |
|---|---|---|---|---|
| 배경·중경 후보 | 용암 암벽 | `81decc4e38fc4141b44050a657882335` | 440×608 px | 시련의 동굴1 계열 확인 |
| 배경·중경 후보 | 용암 암벽 변형 | `1f968af81a2d404b880ab5a1e73e6702` | 408×608 px | 시련의 동굴1·3 계열 확인 |
| 발판 후보 | 용암 발판 후보 | `465f1a7339954365ab80be7fb5b5f415` | 256×52 px | moltenRock 계열. 상단 석재 모양은 첨부와 차이 있음 |

- **용암 암벽**: `map/back/moltenrock.img` / `back/16`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/81decc4e38fc4141b44050a657882335.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/81decc4e38fc4141b44050a657882335).
- **용암 암벽 변형**: `map/back/moltenrock.img` / `back/17`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/1f968af81a2d404b880ab5a1e73e6702.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/1f968af81a2d404b880ab5a1e73e6702).
- **용암 발판 후보**: `map/obj/dungeon2.img` / `moltenRock/foot/0/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/465f1a7339954365ab80be7fb5b5f415.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/465f1a7339954365ab80be7fb5b5f415).

**현재 적용/차이:** 천장과 기둥은 화면 상단 밖에서 시작해 지면 안쪽까지 이어진다. 주황 균열의 검은 암반 5개는 측면 테두리를 잘라 반전 경계를 맞추고 갈색으로 착색했다. aswan 암반은 첨부 바닥의 동일 원본이 아닌 대체 리소스다.

## 3. 협곡 — 2번 이미지

페리온 계열 황갈색 절벽과 돌 지면. 용암·회색 황혼 페리온 톤은 사용하지 않는다.

[사용자 참고 이미지](../Assets/BackgroundRUID_20261005/reference-02.png)

| 역할 | 후보 | RUID | 원본 크기 | 확인 범위 |
|---|---|---|---|---|
| 배경·중경 후보 | 하늘·먼 바위산 | `f5d1dcae46024ea6b9749916d9e32a0e` | 900×884 px | 페리온 지역 확인 |
| 배경·중경 후보 | 황갈색 절벽 | `9fc69afa85ad46ef8269661fbf17b988` | 584×588 px | 페리온 지역 확인. 첨부 질감과 유사 |
| 발판 후보 | 수평 바위 발판 후보 | `37a0d8cf54244df38cfcd1fbb62a5224` | 164×64 px | 유적 발굴지 계열 대체 |

- **하늘·먼 바위산**: `map/back/dryrock.img` / `back/1`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/f5d1dcae46024ea6b9749916d9e32a0e.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/f5d1dcae46024ea6b9749916d9e32a0e).
- **황갈색 절벽**: `map/obj/acc1.img` / `dryRock/rock/5/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/9fc69afa85ad46ef8269661fbf17b988.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/9fc69afa85ad46ef8269661fbf17b988).
- **수평 바위 발판 후보**: `map/obj/guild.img` / `syarenian/rock/4/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/37a0d8cf54244df38cfcd1fbb62a5224.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/37a0d8cf54244df38cfcd1fbb62a5224).

**현재 적용/차이:** 양쪽 황갈색 암벽과 가운데 하늘 공간, 오른쪽 목재 계단·밧줄·해골로 협곡을 구성한다. 바닥은 평평한 윗면 12개와 연속 암반 11개를 연결한다.

## 4. 설원 A · 눈 덮인 숲 — 3번 이미지

짙은 녹색 침엽수, 두꺼운 눈, 회색 바위와 눈 덮인 가지. 단순 설산 원경만으로 대체하지 않는다.

[사용자 참고 이미지](../Assets/BackgroundRUID_20261005/reference-03.png)

| 역할 | 후보 | RUID | 원본 크기 | 확인 범위 |
|---|---|---|---|---|
| 배경·중경 후보 | 눈 덮인 숲·절벽 원경 | `27721aff5d384303a182f221ea20973d` | 600×248 px | 늑대의 영역 / snowyLightRock2 계열 확인 |
| 배경·중경 후보 | 눈 덮인 침엽수 | `ec47a1a1f3e7441082d03bd09afd4499` | 232×396 px | snowyLightrock 계열 확인 |
| 발판 후보 | 눈 덮인 석재 발판 후보 | `d1ee0fabf9f3468aa7b5b9ba6a4e305f` | 296×92 px | 오르비스탑 대체. 첨부의 자연 바위와 차이 있음 |

- **눈 덮인 숲·절벽 원경**: `map/back/snowylightrock2.img` / `back/26`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/27721aff5d384303a182f221ea20973d.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/27721aff5d384303a182f221ea20973d).
- **눈 덮인 침엽수**: `map/obj/dungeon2.img` / `snowyLightrock/nature/17/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/ec47a1a1f3e7441082d03bd09afd4499.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/ec47a1a1f3e7441082d03bd09afd4499).
- **눈 덮인 석재 발판 후보**: `map/obj/tower.img` / `skyStation/foot1/3/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/d1ee0fabf9f3468aa7b5b9ba6a4e305f.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/d1ee0fabf9f3468aa7b5b9ba6a4e305f).

**현재 적용/차이:** snowyLightrock 자연 눈 바위의 잘린 면은 화면 밖으로 보내고 자연 끝을 안쪽으로 향하게 했다. 다리 양끝 기둥은 눈 바위에 닿는다. 하단 눈 바위 4개는 측면 경계를 자른 반전 조합이다.

## 5. 설원 B 삭제

4번 이미지의 빙항 변형은 현재 시연·광맥·소대 조우·일반 이벤트·프레젠테이션 CSV에서 삭제했다. 설원 장면은 3번 이미지의 SNOW_FOREST 하나만 사용한다. 기존 참고 PNG는 검색 기록으로만 보존한다.

## 6. 유적 — 5번 이미지

야외의 무너진 회녹색 석조 성·아치·성벽과 황갈색 바위. 기존 어두운 실내 석벽·문양 패널은 주 배경에서 제외.

[사용자 참고 이미지](../Assets/BackgroundRUID_20261005/reference-05.png)

| 역할 | 후보 | RUID | 원본 크기 | 확인 범위 |
|---|---|---|---|---|
| 배경·중경 후보 | 무너진 석조 아치 | `e32b0217930c4b2981428ce888cf246a` | 256×260 px | dryRock/castle 계열. 첨부 오른쪽 아치와 유사 |
| 배경·중경 후보 | 석조 성탑 후보 | `30d3e141d9d6421ea2b9913816253dc9` | 604×928 px | 샤레니안 왕궁 계열 대체. 중앙 폐성 동일 원본 미확인 |
| 발판 후보 | 황갈색 바위 발판 후보 | `37a0d8cf54244df38cfcd1fbb62a5224` | 164×64 px | 유적 발굴지 계열 확인 |

- **무너진 석조 아치**: `map/obj/acc1.img` / `dryRock/castle/7/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/e32b0217930c4b2981428ce888cf246a.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/e32b0217930c4b2981428ce888cf246a).
- **석조 성탑 후보**: `map/obj/demensionlibrary6.img` / `Outside/castle/0/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/30d3e141d9d6421ea2b9913816253dc9.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/30d3e141d9d6421ea2b9913816253dc9).
- **황갈색 바위 발판 후보**: `map/obj/guild.img` / `syarenian/rock/4/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/37a0d8cf54244df38cfcd1fbb62a5224.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/37a0d8cf54244df38cfcd1fbb62a5224).

**현재 적용/차이:** 중앙 회녹색 성채의 전면·탑·돌 띠를 연결하고 양옆 돌출 암벽, 왼쪽 돌계단·목재 지지대, 오른쪽 석조 아치를 배치한다. 바닥은 협곡과 같은 평평한 윗면·연속 암반 조합이다. 중앙 폐성 전체의 동일 원본은 아니며 같은 지역 계열의 조합이다.

## 7. 숲 — 6번 이미지

밝은 초록 거목, 덩굴, 흰 햇살과 안개, 잎이 풍성한 가지 발판. darkforesthut 계열은 추천에서 제외.

[사용자 참고 이미지](../Assets/BackgroundRUID_20261005/reference-06.png)

| 역할 | 후보 | RUID | 원본 크기 | 확인 범위 |
|---|---|---|---|---|
| 배경·중경 후보 | 밝은 초록 거목 줄기 | `ad3adc7868734552aa27e89c59b2fac9` | 276×400 px | shinewood / 엘리니아 계열 확인 |
| 배경·중경 후보 | 덩굴 감긴 나무 줄기 | `d047e27980324a0ab5974b6146156f9f` | 208×604 px | shinewood / 남쪽숲·초록나무줄기 계열 확인 |
| 발판 후보 | 이끼 낀 가지 발판 후보 | `0cdcca6a43304e1bac075ea35433d474` | 488×112 px | rootabyss 계열 임시 후보. 첨부보다 잎이 적고 어두움 |

- **밝은 초록 거목 줄기**: `map/back/shinewood.img` / `back/21`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/ad3adc7868734552aa27e89c59b2fac9.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/ad3adc7868734552aa27e89c59b2fac9).
- **덩굴 감긴 나무 줄기**: `map/back/shinewood.img` / `back/10`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/d047e27980324a0ab5974b6146156f9f.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/d047e27980324a0ab5974b6146156f9f).
- **이끼 낀 가지 발판 후보**: `map/obj/rootabyss.img` / `garden/foot/1/0`. [원본 이미지](https://mod-resource-search-images.dn.nexoncdn.co.kr/maplestory_world/0cdcca6a43304e1bac075ea35433d474.png) · [API 상세](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/0cdcca6a43304e1bac075ea35433d474).

**현재 적용/차이:** 기존 거목 원경과 상단 양쪽·하단 잎이 포함된 합성 발판 1개, 위치·크기를 유지한다.

## 8. 적용 기준

- 원경 → 중경(거목·절벽·폐성) → 수평 발판 → 캐릭터·광맥 순으로 구성한다. 참고 이미지의 UI·인물·몬스터·텍스트는 배경 요소로 가져오지 않는다.
- 협곡과 유적은 황갈색 바위 질감을 공유할 수 있다. 협곡은 절벽이 중심이고, 유적은 무너진 석조 건물이 중심이다.
- 설원은 A의 녹색 침엽수·자연 눈 바위만 사용한다. B의 항구 변형은 제거했다.
- 발판은 캐릭터 발 위치와 화면 아래 지면이 맞아야 한다. 반복/크롭/겹침 여부는 실제 화면 크기에서 결정한다. sprite의 foothold 분류만으로 충돌 발판까지 포함됐다고 판단하지 않는다.
- 월드 SpriteRendererComponent.SpriteRUID는 문자열, UI SpriteGUIRendererComponent.ImageRUID는 runtime에서 DataRef(ruid)를 사용한다. 본 목록은 sprite이므로 thumbnail:// 변환은 필요 없다. BackgroundComponent의 배경 template과 구분한다.
- 최초 검색 이후 사용자의 적용 요청에 따라 수동 탐험의 광맥·소대 조우·일반 이벤트 UI와 프레젠테이션 카탈로그에 반영했다. 관리 기준은 [에셋 관리 가이드](../Asset_Management_Guide.md)와 §10을 따른다.

## 9. 이전 추천 교체 및 검증 범위

- 용암: 일반 폐광의 목재 벽 추천을 시련의 동굴 moltenrock 계열로 교체했다.
- 협곡: 페리온 황갈색 절벽을 협곡용으로 명시했다.
- 유적: 어두운 실내 석벽/문양 패널 추천을 야외 아치·석조 성 후보로 교체했다. 중앙 폐성 전체는 미확인이다.
- 숲: darkforesthut의 어두운 숲 추천을 shinewood의 밝은 초록 나무로 교체했다. 이후 §11에서 첨부와 일치하는 거목·잎 발판 조합으로 교체했다.
- 공식 msw-search 래퍼로 검색하고 getResource/getResourceTags로 RUID, type, 크기, path/subPath, 지역 태그를 확인했다. 채택 후보는 원본 썸네일을 육안 대조했다. Maker의 리소스 로드·배경 선택·위치·전환은 §10에서 검증했으며, 참고 스크린샷과 동일한 완성 장면 및 실제 합성 화면의 육안 검수는 미완료다.

## 10. 현재 광맥·이벤트 및 시연 적용

Maker Play 홈의 **배경 시연**은 OPEN_BACKGROUND_SHOWCASE → BACKGROUND_SHOWCASE 경로를 사용한다. 숲·용암·협곡·설원 A·유적 5개 버튼과 광맥/이벤트 모드로 10개 조합을 비교한다. 홈으로 복귀하면 독립 화면 상태를 정리하며 재진입 기본값은 숲·광맥이다. 등록 버튼 콜백은 8개(홈 1+테마 5+모드 2)다. 게시 환경에서는 진입을 차단하며 탐험 시작·사건 판정·보상·저장은 발생하지 않는다.

| 던전 테마/호환 ID | 광맥·소대 접근·일반 이벤트 |
|---|---|
| FOREST | FOREST |
| LAVA / VOLCANO | LAVA |
| CANYON / UNDERWATER | CANYON |
| SNOW / GLACIER | SNOW_FOREST |
| RUINS | RUINS |

LOW/MID/UP/TOP 모든 등급은 같은 테마 그림을 공유한다. UI.SCENE_<variant>.<slot> 35키는 두 프레젠테이션 CSV에서 관리하며 현재 장면이 사용하는 고유 원본은 28종이다. 미사용 호환 슬롯은 별도로 보존한다. 위치·크기·마스크·반전은 공용 빌더가 관리한다. 재생성은 node tools/msw/builders/patch_manual_activity_landscapes.cjs 및 node tools/msw/builders/build_background_showcase.cjs이며 전체 탐험 UI 빌더에도 포함된다.

## 11. 협곡·유적 재구성과 설원 B 제거

숲·용암·설원 A의 기존 이미지·좌표·크기를 유지하고 설원 B를 시연 탭·실제 장면·카탈로그에서 제거했다. SNOW/GLACIER는 광맥·소대 접근·일반 이벤트 모두 SNOW_FOREST를 선택한다. 협곡은 양쪽 황갈색 암벽 사이의 하늘 공간과 오른쪽 목재 계단·밧줄·해골로 구성한다. 유적은 중앙 회녹색 성채의 전면·탑·층별 돌 띠, 양옆 바위 돌출부, 왼쪽 돌계단·목재 지지대, 오른쪽 아치로 구성한다. 협곡·유적의 8열×4줄 돌무더기 바닥을 제거하고 평평한 윗면 SURFACE 12개와 연속 암반 FLOOR 11개로 교체했다. 암반의 투명 측면은 개별 마스크로 잘라 접합부의 빈틈을 없애고 반전 경계를 맞춘다. 실제 원본 sprite는 투명 마스크 아래 Artwork이며 ApplyLandscapeSprite가 Ground 자식 이름의 슬롯을 읽어 FLOOR/SURFACE를 각각 조회한다. 지면은 장식보다 앞에서 그리며 광맥 y=-310·소대 y=-120과 이벤트/제단 숨김·복원 규칙을 유지한다. 발판은 UI 장식이며 물리 Foothold가 아니다.

| 장면 | 수정 범위 |
|---|---|
| FOREST | 기존 장면 그대로 유지 |
| LAVA | 기존 장면 그대로 유지 |
| SNOW_FOREST | 기존 장면 그대로 유지, 설원 이벤트에도 공용 적용 |
| CANYON | 양쪽 암벽·오른쪽 목재 계단 구도로 재구성, 돌무더기 바닥 교체 |
| RUINS | 중앙 폐성·양옆 암벽·계단·지지대·아치 재구성, 돌무더기 바닥 교체 |

FLOOR는 guild/syarenian/rock/8/0의 연속 암반 원본, SURFACE는 guild/syarenian/rock/4/0의 수평 바위 원본이다. 각 원본의 비율을 유지하며 암반은 불투명 중앙 부분만 마스크로 사용한다. 용암·설원 A의 기존 테두리 마스크와 용암 바닥 색상은 유지한다.

![현재 배경 구성](../Assets/BackgroundRUID_20261005/applied-composition.jpg)

위 이미지는 UIBuilder의 실제 좌표·마스크·색상·반전과 원본 sprite를 사용한 **오프라인 합성**이며 Maker 실행 캡처가 아니다. RUID별 상세 출처는 [장식 메타데이터](../Assets/BackgroundRUID_20261005/decoration-assets.json), 현재 슬롯·배치는 [적용 JSON](Battle_Mining_Background_RUID_Catalog_20261005.json)에 기록한다.

현재 검증: 탐험·시연 4개 영역의 sprite 352개에 대해 RUID·반전·투명 마스크·입력 비활성·지면 순서 검사를 통과했다. 숲·용암·설원 A의 모든 하위 엔티티가 수정 전과 동일함을 확인했고 지형 구조 회귀를 통과했다. 로케일 4928키 데이터 감사 통과는 `55f5b668`의 병합 전 결과이며, 아래 develop 병합본의 전체 감사 통과를 뜻하지 않는다. **Maker MCP는 현재 Maker is not running을 반환해 이번 버전의 refresh·빌드·Play 검증은 미완료다.** runtime fixture는 설원 B 부재·시연 10조합/콜백 8개·탐험 64조합·연속 발판 23개를 검사하도록 갱신했다.

2026-10-05 develop 병합: `6d07e817`의 홈·도움말·던전 스킨·보스 표시 변경을 기준으로 배경과 시연 버튼을 다시 적용했다. 관련 변경 영역 밖의 홈 엔티티 260개와 탐험 엔티티 566개는 develop 원본과 동일하며, 5개 테마 장면은 승인된 기존 배치와 동일하다(UUID 제외). develop의 프레젠테이션·로케일 키 CSV 행을 모두 보존했다. 발판 구조·장식 연결·설원 B 삭제·재생성 일관성·지형 배경 회귀 및 HP 피드백 3개 테스트를 통과했다. 전체 데이터 감사는 develop에도 존재하는 로케일 문제로 미통과다(원본 60건, 병합본 34건, 새로 발생한 문제 0건). 홈 도크·던전 UI 스킨·도움말 단계 회귀의 실패도 develop 원본에서 동일하게 재현됐으며 이번 병합에서 해당 구현을 수정하지 않았다.

이전 버전의 실행 이력: 삭제 전 6변형의 Maker 검사는 시연 12조합·콜백 9개, 탐험 64조합·원본 27종 로드, 빌드 오류 0·경고 72·실행 오류 0을 확인했다. 이 수치는 이번 수정 버전의 실행 결과로 사용하지 않는다. 전체 릴리스 감사의 이전 실패와 물리 마우스 입력/실제 화면 검수 미포함도 유지한다.

## 12. 실제 활동 진입 시 배경 적용 보정

2026-10-05: 지도 테마 갱신에만 의존하던 배경 선택을 채광·소대 접근·일반 이벤트 진입에도 연결했다. 현재 Run의 dungeonId를 우선하고 값이 없으면 선택한 던전 ID를 사용한다. 채광은 광맥의 발 위치, 소대 접근은 actorYBase에 PrepareActivityLandscape가 발판을 맞추고 숨겨진 배경 영역을 다시 활성화한다. 일반 이벤트·결과는 ApplyEventLayout에서 현재 테마를 다시 선택하며 제단에서는 기존대로 숨긴다. 이미지·배치·RUID 목록은 변경하지 않았다.

미니게임 테스트의 StartPractice는 서버 미리보기의 theme을 배경에 전달한다. 테스트 종료 시 이전 테마의 활성 상태와 발판 높이를 복원한다. UIBuilder로 읽은 실제 UI 구조와 카탈로그 RUID를 사용한 로컬 Lua 회귀 4개는 수정 전 실패·수정 후 통과했다(채광 재진입, 소대 접근, 제단 후 이벤트 복원, 테스트 테마 적용·종료 복원). 채광 진입은 4등급×8테마/호환 ID와 빈 Run.dungeonId의 선택 던전 대체도 검사했다. 카탈로그 로더 328행·장식 352개·지형 회귀·이벤트 삽화 26종·화면 컨텍스트 회귀도 통과했다. 자동 리플레이 회귀 7개 실패는 develop 원본에서도 동일한 HideAltarPresentation 테스트 포트 누락으로 재현된다. 2026-10-06 Maker 연결 후 stop→clear_logs→refresh→build logs→play 절차로 다시 검증했다. Navigate("OPEN_MANUAL", "")로 진입한 뒤 실제 클라이언트 fixture에서 4등급×8테마×광맥/이벤트 64개 장면과 sprite 28개 로드를 확인했다(DE-TEST LANDSCAPE_PASS).

## 13. 채광 미니게임의 불투명 배경 제거

2026-10-06: 채광 타이밍 화면의 MiniGamePopup(1100×820)이 불투명하고 GameWell(998×414)이 검은 판으로 표시돼, ActivityRoot/Forest의 배경과 발판을 가리고 있었다. ApplyMiniGameView는 ApplyMiniGameBackdrop을 호출해 MINING일 때 팝업 그림의 알파를 0으로 만들고 GameWell·WellEdge·큰 테두리·모서리 장식을 숨긴다. 숲·용암·협곡·설원 A·유적의 UI.SCENE_* 배경과 발판이 채광 진행·결과 표시 중에도 뒤에서 보인다. 제목 판·게이지·점수·진행 표시·입력 버튼은 유지하고 팝업의 터치 수신도 유지한다. LOCKPICK/SPIKE_PATH/ARROW_DODGE로 전환하면 창의 불투명도와 장식을 복원한다.

기본 UI와 patchMinigames/patchManualActivityLandscapes 재생성 경로에도 patchMiningBackdrop을 적용했다. 이번 UI 변경은 9개 가림 요소에 한정되며 기존 885개 엔티티 UUID, 5종 배경의 RUID·좌표·발판 구성을 보존했다. 채광→다른 미니게임→채광의 가림·복원 회귀는 수정 전 실패·수정 후 통과했다. 배경 진입·가림 회귀 5개, 타이밍 회귀 14개, 위험 미니게임의 제스처·충돌 28항목, 장식 sprite 352개, 재생성 일관성·지형 구조 검사를 통과했다. UIBuilder lint는 오류 없이 경고 159개를 보고했다. 2026-10-06 Maker 빌드 오류 0개, 검증 실행 오류 0개를 확인했다. 실제 ApplyMiniGameView의 채광→자물쇠→채광→가시→채광→화살→채광 7회 전환에서 popupAlpha=0/1 복원, 유적 배경 활성 상태, 입력 버튼과 RaycastTarget 유지가 확인됐다(DE-FIX MINING_BACKGROUND_PASS). 발자국은 schemaVersion=1을 포함한 공개 레이아웃에서 12개를 렌더링하고 교차 노드 추가 시 10개로 줄여 겹침을 피했다(DE-FIX FOOTPRINT_PASS). 이는 클라이언트 표시 fixture 검증이며 광맥 명령부터 보상 지급까지의 전체 플레이 검증은 포함하지 않는다.
