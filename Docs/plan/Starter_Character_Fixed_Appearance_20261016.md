# 시작 대원 3명 고정 외형 계획 (2026-10-16)

브랜치: `feature/CharacterAppearance` (기준 `develop` `293d3983c`)

## 병합 확정 정책 (2026-10-19)

신규 계정에 최초 지급하는 3명만 최종 팔라딘·보우마스터·썬콜 외형을 적용한다. 기본 스탯은 기존 합계 42 프리셋을 유지한다. 기존 계정의 외형·스탯·성장·보유 대원은 변경하지 않으며, 은퇴·방출·양도로 없어진 시작 대원도 재지급하지 않는다. 기존 유저의 외형 변경권 지원은 별도 운영 지급으로 대응한다. 필수 시작 외형 행이나 파츠가 없으면 신규 계정 생성을 거부하며 랜덤 외형으로 대체하지 않는다. 이하 2026-10-16의 파츠 비교·설계 기록에서 초기 후보와 결정 대기 항목은 당시 검토 내용이고, 현재 구현 기준은 이 확정 정책과 `StarterAppearanceData.csv`다.

## 0. 진행 상황 (2026-10-16 구현)

결정: 권장안대로 진행했다. D1 정찰 시작 무기는 검 유지, D2 신규 계정만, D3 외형 변경권으로 변경 가능, D5 이름은 계정마다 랜덤 유지, D6 마법 고유 스킬 유지. D4는 고른 파츠가 모두 이미 `AvatarPartPoolData`의 일반 후보라서 별도 작업이 없다(스카우트 랜덤 외형에서도 지금처럼 나올 수 있음).

구현:

- `RootDesk/MyDesk/Data/Catalogs/StarterAppearanceData.csv`(+`.userdataset`, `serveronly=false`)와 `DataSetManifestData` 등록.
- `Character/Catalog/StarterAppearanceCatalogLogic.mlua`: 표를 읽고 검증(필수 부위, coat/pants↔longcoat 배타).
- `CharacterGenerationCatalogLogic.BuildFixedAppearance`: RUID를 풀 번호로 바꿔 외형 변경과 같은 `BuildAppearanceFromSelection` 경로로 레코드를 만든다. 장신구·귀는 비운다. 풀에 없는 RUID가 있으면 nil → 랜덤으로 돌아간다.
- `CharacterDataSupportLogic.BuildStarterRoster`: 고정 외형 우선, 없으면 기존 랜덤.
- 스킬 시연: 오른쪽 위 `외형:` 버튼(`patch_skill_showcase_starter_look.cjs`)으로 기본 → 전위 → 정찰 → 마법 딜러 외형을 순환한다. 무기는 장면 설정의 무기 선택을 그대로 쓴다.
- 회귀 테스트 `tools/msw/tests/lifecycle/starter_fixed_appearance_regression.py`.

고른 파츠(1차, 사용자 확인 후 조정):

| 부위 | 전위 · 금발 기사 | 정찰 · 붉은 머리 궁수 | 마법 딜러 · 하늘색 머리 마법사 |
|---|---|---|---|
| body | 크림 피부 | 크림 피부 | 크림 피부 |
| hair | 노란색 귀공자 머리 | 빨간색 포니테일 | 파란색 생머리 그녀 헤어 |
| face | 진지한 얼굴 | 생긋 얼굴 | 헤헤 얼굴 |
| cap | 오렌지 골든서클릿 | 그린 페더햇 | 블랙나비리본 머리띠 |
| cape | 빨간색 수호의 망토 | 검은색 모험가의 망토 | — |
| coat / pants | — | 그린 헌터스 아머 / 흰색 가람 바지 | — |
| longcoat | 화이트 크로스 체인메일 | — | 화이트 칼라프 |
| glove | 흰 무늬 반장갑 | 그린 디로스 | 흰 무늬 반장갑 |
| shoes | 모험가 팔라딘 부츠 | 모험가 신궁 부츠 | 검정 애나멜 구두 |

엘프 귀(정찰)는 아바타 검색에서 후보를 찾지 못해 비워 두었다.

### 2차: 캐시 아이템 계열로 교체 (2026-10-16)

기본 장비 위주의 1차 조합이 밋밋해서, 이름이 있는 세트형 아이템(빛의 기사단, 바람의 기사, 여왕의 야회 등)으로 역할별 후보 2개를 더 만들고 Maker에서 3배 확대해 비교했다. 일러스트에 가장 가까운 조합을 적용(`char-*` 행)하고 나머지는 스킬 시연 비교용 `preview-*` 행으로 남겼다. 모든 파츠는 `AvatarPartPoolData`에 있다.

| 행 | 조합 | 비교 메모 |
|---|---|---|
| `char-guardian` (적용) | 노란색 바브드 레프 헤어 · 천사의 헤일로 · 빛의 기사단복 · 빛의 기사 망토 · 흰 무늬 반장갑 · 빛의 기사단화 | 흰·금 기사 제복과 망토, 머리 위 헤일로 |
| `preview-guardian-a` | 1차 기본 장비 조합 | 골든서클릿 + 체인메일 |
| `preview-guardian-c` | 노란색 삐친 머리 · 엔젤 윙 밴드 · 세인트 루미너스 · 불의 기사 망토 · 실버 워 부츠 | 날개 머리띠, 흰 튜닉 |
| `char-scout` (적용, 3차) | 빨간색 웨이브 포니테일 · 그린 폴레패더햇 · 로얄 어드벤처 슈트(궁수) · 엘븐 스피릿 망토 · 그린 아르시나 · 모험가 보우마스터 부츠 | 큰 해적풍 모자, 휘날리는 녹색 망토 |
| `preview-scout-a` | 1차 기본 장비 조합 | |
| `preview-scout-c` | 빨간색 하이포니 헤어 · 그린 페더햇 · 그린 엘소르 + 흰색 가람 바지 · 바람의 기사 망토 · 그린 디로스 · 와일드헌터 부츠 | 긴 붉은 머리, 깃털 모자, 녹색·금색 상의 |
| `preview-mage-b` | 파란색 러블리 레이디 헤어 · 블랙 리본 헤어핀 · 여왕의 야회 · 페어리테일 망토 · 블루 루티아 · 흰양말 별구두 | 앞머리 있는 긴 파란 머리, 큰 검은 리본, 흰 드레스 |
| `preview-mage-a` | 1차 기본 장비 조합 | |
| `preview-mage-c` | 파란색 긴 생머리 · 블랙나비리본 머리띠 · 시크릿 레이디 · 천사 미카엘의 날개 · 니삭스 별구두 | 짧아 보이는 머리, 날개 망토 |
| `preview-mage-d` | 파란색 긴 생머리 · 눈의 여왕 왕관 · 스노우 댄서 · 스노우 엔젤 · 웨딩 장갑 · 눈송이 부츠 | 얼음 왕관과 흰 베일, 빛나는 눈 날개 |
| `preview-mage-e` | 파란색 프린세스 헤어 · 다이아몬드 티아라 · 별빛 대공녀 · 샤키엘의 날개 · 레이든 장갑 · 베릴 부츠 | 아주 옅은 하늘색 긴 머리, 흰 드레스 |
| `preview-mage-f` | 파란색 생머리 그녀 헤어 · 화이트 드레시 리본 · 마법학교 보라 교복 · 스노우 윈디 머플러 · 흰 무늬 반장갑 · 흰양말 별구두 | 큰 흰 리본, 보라 교복, 눈꽃 머플러 |
| `char-mage` (적용, 3차) | 파란색 러블리 레이디 헤어 · 얼음꽃 · 천사의 옷 · 천사의 속삭임 · 화이트 키티걸 장갑 · 상콤 따끈부츠 | 앞머리 있는 긴 파란 머리, 눈꽃 머리핀, 흰 천사 드레스와 큰 날개 |

3차(2026-10-16): 사용자 의견으로 정찰은 로얄 어드벤처 궁수(이전 `preview-scout-b`)로 바꾸고, 마법 딜러는 얼음·눈 테마 후보 D~G를 새로 비교해 G(천사의 옷)를 적용했다. 여왕의 야회는 `preview-mage-b`로 남겼다.

주의: `AvatarPartCategoryData`에서 망토(`cape`)는 `cashOnly`(캐시 전용 등 장식)다. 시작 대원 셋 모두 망토를 착용한 채로 지급되므로, 망토를 캐시 상품으로 판매할 계획이면 시작 대원 망토를 빼는 것을 검토한다.

## 1. 목표

처음 들어온 계정이 자동으로 받는 시작 대원 3명(전위·정찰·마법 딜러)의 외형을 **계정마다 다른 랜덤 외형**에서 **로딩 화면 일러스트의 세 인물과 같은 고정 외형**으로 바꾼다.

- 모든 신규 계정이 같은 세 인물로 시작한다. 시작 사양(어빌·고유 스킬·잠재력)이 이미 고정이므로 외형까지 고정해 "로딩 화면의 그 파티"로 인식되게 한다.
- 고정은 **생성 시점**에만 적용한다. 이후 외형 변경권으로 바꾸는 기능은 그대로 둔다(결정 필요 D3).
- 스카우트로 영입하는 대원은 지금처럼 랜덤 외형을 유지한다.

## 2. 현재 구조

### 2.1 시작 대원 생성 흐름 (서버)

1. `Shared/Persistence/PlayerDBManagerComponent.mlua:161-179` `MigrateBootstrapPayloads`: 저장 데이터가 하나도 없으면(`foundCount == 0`) `BuildFirstLoginPayloads`를 호출하고 `DE-PH3 FIRST_BOOTSTRAP`을 남긴다.
2. `Player/Application/AccountInitializationLogic.mlua:5-32`: `_CharacterDataSupportLogic:BuildStarterRoster(ownerProfileCode)` 결과를 `Characters` 키에, 소대를 `Squads` 키에 쓴다.
3. `Character/Domain/CharacterDataSupportLogic.mlua:246-314` `BuildStarterRoster`: `StarterRosterData` 행마다 다음을 만든다.
   - 능력치: `_CharacterTemplateCatalogLogic:Get(templateId)` (`CharacterTemplateData.csv`)
   - 시드: `generationSeed = StableHash(ownerProfileCode .. ":starter:" .. characterId)` (282행). **계정 코드가 들어가서 계정마다 다르다.**
   - 이름: `GetUniqueBaseName(characterMap, generationSeed)` (287행). `CharacterNamePoolData`에서 시드로 뽑는다.
   - 외형: `appearance = BuildAppearance(generationSeed, nil, nil, nil)` (292-293행). 랜덤 생성이다.
   - 잠재력: 첫 번째(전위) 75, 나머지 70 (`ResolveStarterHighPotentialIndex`, 234행).

`StarterRosterData.csv`의 세 행은 다음과 같다.

| sortOrder | characterId | templateId | scoutTemplateId | uniqueSkillId | roleTag | attackType |
|---|---|---|---|---|---|---|
| 1 | `char-guardian` | `starter_guardian` | `CHAR_GUARDIAN` | `unique_v2_bulwark_s1` | FRONTLINE | PHYSICAL |
| 2 | `char-scout` | `starter_scout` | `CHAR_SCOUT` | `unique_v2_flurry_s1` | SCOUT | PHYSICAL |
| 3 | `char-mage` | `starter_mage` | `CHAR_MAGE` | `unique_v2_ignition_s1` | MAGE | MAGICAL |

### 2.2 외형 데이터 구조

- 생성: `Character/Catalog/CharacterGenerationCatalogLogic.mlua` `BuildAppearance`(774행)·`BuildAppearanceFromSelection`(790행) → `Character/Catalog/CharacterAppearanceGenerationSupportLogic.mlua` `Build`(203)·`BuildSelected`(242)·`Assemble`(174-199).
- 파츠 후보: `AvatarPartPoolData.csv` (`category, sortOrder, ruid, presentationTag, outfitSetId, enabled, variantGroupId, colorHex, displayName, colorVariantOnly`). 부위별 정책은 `AvatarPartCategoryData.csv`가 갖는다(무기·보조무기·두손무기는 `generationEligible=false`). 확률·가중치는 `CharacterGenerationRuleData.csv`.
- 저장 형태 (`characters[].appearance`, DataStorage `Characters` 키):
  - 버전·시드: `schemaVersion, poolVersion, seed, appearanceStyle, outfitSetId, outfitMode`
  - 후보 번호: `hairIndex, faceIndex, outfitIndex, capIndex, coatIndex, longcoatIndex, pantsIndex, gloveIndex, shoesIndex, capeIndex, bodyIndex, eyeAccessoryIndex, faceAccessoryIndex, earAccessoryIndex, earIndex`
  - RUID: `bodyRuid, hairRuid, faceRuid, capRuid, capeRuid, coatRuid, longcoatRuid, pantsRuid, gloveRuid, shoesRuid, eyeAccessoryRuid, faceAccessoryRuid, earAccessoryRuid, earRuid` (+ 무기 슬롯)
  - 외형 변경 화면에서 날개 `wingCosmeticId`가 추가된다.
- 표시: `Character/Domain/AvatarEquipmentAppearanceLogic.mlua:84-113` `Build`가 `AvatarVisualData`(템플릿 폴백)를 먼저 깔고 저장된 `appearance`를 키별로 덮는다. **무기 슬롯은 장착 무기에서만 온다.** 클라이언트에는 `renderAppearance`로 내려가고(`PlayerClientSnapshotProjectorLogic.mlua:155,283,450`), `Character/UI/AvatarAppearanceUILogic.mlua:178-214` `Apply`가 `CostumeManagerComponent.UseCustomEquipOnly=true`와 `Custom*Equip`에 넣는다.
- 기존 고정 외형 데이터: `AvatarVisualData.csv` (`templateId, bodyRuid, hairRuid, faceRuid, coatRuid, pantsRuid, longcoatRuid, shoesRuid`). `CHAR_GUARDIAN/SCOUT/MAGE` 세 행이 있지만 **폴백 전용**이라 저장된 랜덤 외형에 가려진다. 모자·장갑·망토·장신구 열이 없다.

### 2.3 외형 변경

- 클라이언트: `Character/UI/CharacterAppearanceSelectionSupportLogic.mlua` `CycleAppearance`(481-525)가 부위별 후보를 **풀의 번호로** 순환한다. 선택은 16개 부위를 `|`로 이은 코드(`AppearanceSelectionCode`, 332-349)로 서버에 간다.
- 서버: `Character/Application/CharacterMetaApplicationLogic.mlua:535-614` `HandleCustomizeParts`가 `appearance_token` 1개를 쓰고 `character.appearance`를 바꾼다.

### 2.4 로딩 화면의 세 인물

- 한 장의 정적 일러스트다(아바타 렌더러가 아님). `LoadingScreenData.csv`의 테마별 RUID를 `IllustratedLoadingLogic.mlua`가 `LoadingRoot/Artwork`에 넣는다.

| 테마 | ruid | phoneRuid | tabletRuid |
|---|---|---|---|
| FOREST | `56e0993fe4b648f0b58961c515b51bc1` | `e3e29a87d12e422385e1b8e8764619d6` | `c221202e5ce54f3bb66283fada4038cf` |
| SNOW | `4d1b786e5b264394b7020e441632ef0d` | `169236c30cad475b9642b8a40cbc9d28` | `705f6b05ef704a64b97733f413258d31` |
| RUINS (LAVA·CANYON 공용) | `e62a7380be03459993aafc3feea0a735` | `73faeed6eaf040b3b0aec93975f85302` | `ff059566b9614ed48b8e040c83d13981` |

- 원본: `Assets/Loading/forest.png`·`snow.png`·`ruins.png` (`Assets/Loading/manifest.json`, `README.md`). 세 인물의 이름·직업을 적은 문서는 없다. 아래 3장의 묘사는 forest·snow 원본을 직접 보고 정리했다.

## 3. 목표 외형 (일러스트 → 대원 매핑)

| 대원 | 일러스트 인물 | 근거 |
|---|---|---|
| 전위 `char-guardian` | 금발 기사 | 검·갑옷·붉은 망토 → 최전방 |
| 정찰 `char-scout` | 붉은 머리 궁수 | 녹색 정찰복·활·가벼운 차림 → 정찰 |
| 마법 딜러 `char-mage` | 하늘색 머리 얼음 마법사 | 지팡이·마법서 → 마법 |

### 3.1 전위 — 금발 기사

| 부위 | 목표 모습 | 찾을 키워드 |
|---|---|---|
| hair | 짧고 삐친 금발 | 금발 짧은 머리, blond spiky |
| face | 푸른 눈, 진지한 표정 | 진지한 눈, 파란 눈 |
| cap | 은색 날개 장식 서클릿(머리띠형 투구) | 날개 서클릿, 날개 머리띠 |
| coat / pants 또는 longcoat | 금테 흰·은 판금 갑옷, 검은 안감 | 기사 갑옷, 판금, 성기사 |
| cape | 붉은 망토(안쪽 금색 문양) | 붉은 망토 |
| glove | 흰 건틀릿 | 기사 장갑 |
| shoes | 흰·금 판금 장화 | 기사 부츠 |
| weapon (장비) | 금 장식 한손 대검 | 장착 무기 `wp_sword_1302000` 유지 |

### 3.2 정찰 — 붉은 머리 궁수

| 부위 | 목표 모습 | 찾을 키워드 |
|---|---|---|
| hair | 길게 묶은 붉은 포니테일 | 빨간 머리 포니테일 |
| face | 초록 눈, 밝은 표정 | 초록 눈, 웃는 얼굴 |
| ear | 뾰족 귀(엘프 귀) | 엘프 귀 |
| cap | 흰 깃털 달린 녹색 모자 + 금 머리 장식 | 깃털 모자, 로빈후드 모자 |
| coat / pants | 녹색 정찰복 튜닉, 갈색 벨트, 흰 바지 | 궁수 옷, 녹색 튜닉 |
| cape | 검은 망토(안쪽 녹색) | 검은 망토 |
| glove | 녹색 손가락 없는 장갑 | 손가락 없는 장갑 |
| shoes | 흰 끈 부츠 | 흰 부츠 |
| weapon (장비) | 금 장식 활 | **결정 필요 D1** (현재 시작 무기는 검) |

### 3.3 마법 딜러 — 하늘색 머리 얼음 마법사

| 부위 | 목표 모습 | 찾을 키워드 |
|---|---|---|
| hair | 앞머리 있는 긴 하늘색 생머리 | 파란 긴 머리, 앞머리 |
| face | 보라·회색 눈, 웃는 표정 | 큰 눈 웃는 얼굴 |
| cap 또는 faceAccessory | 검은 리본 머리띠 | 검은 리본 머리띠 |
| longcoat | 흰 바탕 하늘색 문양 소매 넓은 로브 + 검은 원피스 | 마법사 로브, 흰 로브 |
| glove | 흰 팔토시(소매 아래) | 흰 장갑 |
| shoes | 흰 니삭스 + 검은 메리제인 | 검은 구두 |
| weapon (장비) | 눈꽃 결정 지팡이 | 장착 무기 `wp_staff_1382000` 유지 (일러스트와 모양은 다름) |

> MSW 아바타 아이템에 일러스트와 똑같은 옷은 없다. "색·실루엣·상징 소품(서클릿·깃털 모자·리본·망토)"이 맞는 아이템을 고르는 것이 목표다. 망토·모자처럼 실루엣을 크게 바꾸는 부위를 먼저 고르고, 같은 색 계열로 나머지를 맞춘다.

## 4. 구현 방안

### 4.1 데이터: `StarterAppearanceData.csv` 신설 (권장)

`RootDesk/MyDesk/Data/Catalogs/StarterAppearanceData.csv` (+ `.userdataset`)를 새로 만든다. 행은 시작 대원 1명, 열은 저장 스키마의 RUID 필드와 같게 둔다.

```
characterId,appearanceStyle,bodyRuid,hairRuid,faceRuid,capRuid,capeRuid,coatRuid,longcoatRuid,pantsRuid,gloveRuid,shoesRuid,eyeAccessoryRuid,faceAccessoryRuid,earAccessoryRuid,earRuid,enabled,maintainerNote
char-guardian,MASCULINE,...
char-scout,FEMININE,...
char-mage,FEMININE,...
```

- 비운 칸은 "착용 안 함"이다. `coat/pants`와 `longcoat`는 섞지 않는다(`Asset_Management_Guide` 규칙과 같음).
- `AvatarVisualData.csv`를 늘리지 않는 이유: 그 표는 이전 저장 데이터의 폴백이며 모자·망토·장갑·장신구 열이 없다. 폴백 의미를 바꾸면 기존 계정 표시가 함께 바뀐다.
- 검증: `ContentValidatorLogic`에 세 행 존재, RUID 32자리, coat/longcoat 배타 규칙을 추가한다.

### 4.2 코드: 시작 대원만 고정 외형으로 생성

`CharacterDataSupportLogic.BuildStarterRoster`(292-293행)의 `BuildAppearance(generationSeed, nil, nil, nil)`를 다음으로 바꾼다.

1. `StarterAppearanceData`에 해당 `characterId` 행이 있으면 `BuildFixedStarterAppearance(characterId, generationSeed)`로 외형 레코드를 만든다.
2. 레코드는 `Assemble`과 **같은 필드 집합**을 채운다. `seed`는 유지하고, 각 `*Index`는 풀에서 같은 RUID를 찾은 번호로 채운다(못 찾으면 4.3 참고).
3. 행이 없으면 지금처럼 랜덤(`BuildAppearance`)으로 돌아간다. 데이터만 지우면 원래 동작으로 되돌릴 수 있다.

저장 스키마는 바꾸지 않는다. 그래서 클라이언트 투영(`renderAppearance`), 아바타 적용(`AvatarAppearanceUILogic.Apply`), 저장·마이그레이션 코드는 손대지 않는다.

### 4.3 외형 변경 화면과의 호환 (주의)

외형 변경 화면은 부위별 후보를 **풀 번호(`*Index`)로 순환**한다. 고정 외형에 쓴 RUID가 `AvatarPartPoolData`에 없으면 현재 부위 번호를 찾지 못해 순환 시작점이 어긋나거나 미리보기가 첫 후보로 튈 수 있다.

- 권장: 고른 RUID를 `AvatarPartPoolData.csv`에 같은 `category`로 추가한다(`presentationTag`·`outfitSetId` 포함). 그러면 다른 대원도 외형 변경으로 같은 파츠를 고를 수 있다.
- 랜덤 생성에서 이 파츠가 나오지 않게 하려면 별도 플래그가 필요하다(지금 풀에는 "생성 제외, 선택은 가능" 플래그가 없다). 필요하면 `AvatarPartPoolData`에 `generationEligible` 열을 추가한다. **결정 필요 D4.**

### 4.4 적용 범위

- **신규 계정만** 고정 외형을 받는다. 기존 계정의 시작 대원은 이미 저장된 외형을 그대로 쓴다. 기존 계정까지 바꾸려면 저장 데이터 마이그레이션이 필요하다. **결정 필요 D2.**
- 이름은 지금처럼 계정마다 이름 풀에서 뽑는다. 고정 이름이 필요하면 별도 결정. **결정 필요 D5.**

## 5. 작업 순서

1. **파츠 선정 (조사)**: `msw-search`의 아바타 아이템 검색(`search-avatar`, 부위별 `category`)으로 3장의 키워드마다 후보 3~5개를 찾는다. `color_hex`로 색을 걸러 낸다.
2. **시연에서 비교**: 후보 조합을 Maker에서 아바타로 띄워 일러스트와 나란히 비교한다. 이번에 사운드 후보를 시연에 넣은 방식처럼, 기존 외형 변경 미리보기나 테스트 화면을 써서 조합을 바꿔 볼 수 있게 한다. 최종 조합은 사용자가 고른다.
3. **데이터 추가**: `StarterAppearanceData.csv`·`.userdataset` 작성, 고른 파츠를 `AvatarPartPoolData.csv`에 추가.
4. **코드 수정**: `BuildStarterRoster` 분기, `BuildFixedStarterAppearance`, 데이터 로더, 검증 규칙.
5. **테스트**: 회귀 테스트로 다음을 확인한다.
   - 서로 다른 두 `ownerProfileCode`의 시작 대원 외형 RUID가 같고, 데이터 행과 일치한다.
   - 행을 지우면 기존 랜덤 생성으로 돌아간다.
   - 스카우트 영입 외형은 그대로 랜덤이다.
   - 외형 변경 순환의 시작 번호가 고정 외형의 파츠를 가리킨다.
6. **런타임 검증**: Maker에서 DataStorage 초기화 → 플레이 → `DE-PH3 FIRST_BOOTSTRAP` 확인 → 세 대원의 `appearance` RUID 로그 확인 → 정비 화면에서 아바타 대분류 확인(스크린샷은 큰 화면 비교만).
7. **문서 갱신**: 6장의 문구를 확인받은 뒤 반영.

## 6. 기획 문서 영향 (확인 후 반영)

현재 기획은 "캐릭터는 생성 시 랜덤한 외형"이다. 기획 의도가 바뀌는 변경이라 아래 문구를 먼저 확인받고 고친다.

| 문서 | 현재 | 바꿀 문구(안) |
|---|---|---|
| `Docs/GameDesignDocument.md` §3.4 | 시작 역할은 전위, 정찰, 마법 딜러 방향으로 고정 | 시작 역할은 전위, 정찰, 마법 딜러 방향으로 고정하고, **외형도 로딩 화면 일러스트의 세 인물(금발 기사·붉은 머리 궁수·하늘색 머리 얼음 마법사)로 모든 신규 계정에 같게 지급** |
| `Docs/GDD_Appendices/09_Character_Growth_Details.md` §4.12 | 캐릭터는 생성 시 **랜덤한 외형** | 스카우트로 영입한 캐릭터는 생성 시 랜덤한 외형, **시작 대원 3명은 고정 외형**(`StarterAppearanceData`)으로 태어나며 둘 다 외형 변경권으로 바꿀 수 있습니다 |
| `Docs/GDD_Appendices/04_Initial_Content_Data.md` "시작 대원 자동 지급" | — | 대원별 고정 외형 표 추가 |
| `Docs/Asset_Management_Guide.md` "시작 캐릭터 아바타" | `AvatarVisualData`는 시작 캐릭터 폴백 | `StarterAppearanceData`가 시작 대원 생성 외형을 소유, `AvatarVisualData`는 폴백 유지 |
| `RootDesk/MyDesk/Data/Catalogs/ASSET_EDIT_HERE.md` | — | `StarterAppearanceData.csv` 편집 위치 추가 |

## 7. 결정 필요 사항

| ID | 질문 | 선택지 | 권장 |
|---|---|---|---|
| D1 | 정찰(붉은 머리 궁수)의 시작 무기를 활로 바꿀까? 현재 시작 무기는 힘 ≥ 지능이면 검이라 정찰도 검을 든다. | ① 외형만 맞추고 검 유지 ② 정찰 시작 무기를 Lv1 활로 변경(사거리·공격 방식이 바뀌는 밸런스 변경) | ①로 먼저 진행하고 ②는 별도 밸런스 작업으로 검토 |
| D2 | 기존 계정의 시작 대원 외형도 바꿀까? | ① 신규 계정만 ② 저장 데이터 마이그레이션으로 기존 계정도 변경 | ① (이미 외형을 바꾼 유저의 선택을 덮지 않음) |
| D3 | 고정 외형을 외형 변경권으로 바꿀 수 있게 둘까? | ① 지금처럼 변경 가능 ② 시작 대원은 변경 잠금 | ① |
| D4 | 고정 외형 파츠를 스카우트 랜덤 생성 후보에도 넣을까? | ① 선택만 가능, 랜덤 생성 제외 ② 랜덤 생성에도 포함 | ① (시작 대원의 개성 유지) |
| D5 | 이름도 고정할까? | ① 지금처럼 계정마다 랜덤 ② 세 인물의 고정 이름 지정 | 사용자 결정 |
| D6 | 마법 딜러의 고유 스킬은 `불씨`(불 속성)인데 일러스트는 얼음 마법사다. 그대로 둘까? | ① 외형만 얼음 계열, 스킬 유지 ② 고유 스킬을 얼음 계열로 교체(밸런스 변경) | ① |
