# Asset Management Guide

## 1. 빠른 교체 파일

실제 M1 화면에서 바로 사용하는 클릭음, 슬라임 애니메이션, 스킬 효과, 투사체, 데미지 스킨은 다음 한 파일에서 관리합니다.

`RootDesk/MyDesk/Data/M2/M2PresentationAssetData.csv`

열의 의미:

| 열 | 용도 | 수정 원칙 |
|---|---|---|
| `assetKey` | 코드가 사용하는 안정 키 | 기존 행에서는 변경하지 않음 |
| `category` | UI, SKILL, MONSTER, PROJECTILE, COMBAT | 필터와 분류용 |
| `ownerId` | 스킬 ID, 몬스터 ID, projectileKind | 콘텐츠 데이터의 ID와 일치시킴 |
| `slot` | EFFECT, PROJECTILE, STAND, MOVE, HIT, DIE 등 | 한 콘텐츠 내부 역할 |
| `displayName` | 사람이 읽는 한글 이름 | 자유롭게 수정 가능 |
| `resourceType` | `sprite`, `animationclip`, `effect`, `avataritem` 등 | 실제 검색 결과 타입과 일치시킴 |
| `ruid` | 적용할 32자리 RUID | 가장 자주 교체하는 값 |
| `rendererUsage` | IMAGE_RUID, SOUND_SERVICE, DATA_REF 등 | 적용 API 계약 |
| `sourcePackId` | 원본 리소스 팩 ID | 같은 몬스터의 다른 동작을 찾을 때 사용 |
| `replaceScope` | 영향을 받는 화면·시스템 | 교체 영향 확인용 |
| `#note` | 유지보수 메모 | 런타임에서 읽지 않는 메모 열 |

`M2PresentationAssetData`는 `serveronly=false`입니다. UI가 클라이언트에서 읽어야 하므로 비공개 전투 수치나 운영 값은 넣지 않습니다.

## 2. 단순 RUID 교체 절차

1. MSW 리소스 검색에서 가능하면 `resource_pack`을 먼저 찾습니다.
2. 팩 내부에서 필요한 stand/move/hit/die 또는 effect/projectile RUID를 찾습니다.
3. 상세 정보에서 실제 `type`을 확인합니다.
4. `M2PresentationAssetData.csv`에서 대상 행의 `ruid`만 교체합니다.
5. `resourceType`과 실제 타입이 다르면 함께 수정합니다.
6. Maker Refresh 후 Build Error가 0인지 확인합니다.
7. Play Test에서 다음 로그를 확인합니다.
   - `M2-ASSET CATALOG_READY side=SERVER count=11`
   - `M2-ASSET CATALOG_READY side=CLIENT count=11`
   - `M2-ASSET PRESENTATION_BOUND keys=10`

빈 RUID나 중복 `assetKey`가 있으면 카탈로그가 로드되지 않고 `M2-ASSET CATALOG_INVALID`가 기록됩니다.

## 3. 새 전투 스킬 추가

Headless 전투에서 실제로 사용하는 스킬은 다음 순서로 추가합니다.

1. `M2CombatSkillData.csv`
   - `ownerKind`, `ownerIndex`, `skillId`, 대상 규칙, windup/recovery/cooldown을 추가합니다.
2. `M2CombatEffectData.csv`
   - 같은 `skillId`로 `root` 노드와 DAMAGE, HEAL, PROJECTILE 등의 자식 노드를 추가합니다.
3. `M2PresentationAssetData.csv`
   - 스킬 효과: `category=SKILL`, `ownerId=<skillId>`, `slot=EFFECT`
   - 투사체: `category=PROJECTILE`, `ownerId=<projectileKind>`, `slot=PROJECTILE`
4. 로컬라이징과 일반 콘텐츠 스킬 목록에도 노출해야 한다면 `M2SkillData.csv`, `M2SkillVisualData.csv`, `M2ContentLocaleKeys.csv`를 함께 추가합니다.

전투 프레젠터는 `skillId`와 `projectileKind`로 카탈로그를 조회합니다. 기존 스킬과 동일한 연출 구조라면 mLua에 캐릭터별 `if` 분기를 추가할 필요가 없습니다.

## 4. 캐릭터·장비·몬스터 교체

### 캐릭터

`M2AvatarVisualData.csv`에서 한 캐릭터의 본체, 헤어, 얼굴, 상의, 하의, 한벌옷, 신발, 한손/두손 무기를 한 행으로 관리합니다.

- `templateId`는 `M2StarterRosterData.csv`의 `scoutTemplateId`와 연결됩니다.
- 한손 무기와 두손 무기를 동시에 채우지 않습니다.
- `avataritem`은 Costume 장착에는 plain RUID를 사용합니다.

### 장비

`M2EquipmentVisualData.csv`에서 다음 두 값을 함께 관리합니다.

- `avatarItemRuid`: 실제 캐릭터 장착용 plain RUID
- `iconImageRuid`: UI 아이콘용 `thumbnail://<avatarItemRuid>`

### 몬스터

`M2MonsterVisualData.csv`에서 stand/move/hit/die를 한 행으로 관리합니다. 같은 몬스터의 동작은 가능하면 동일한 resource pack에서 선택합니다.

현재 M1 슬라임은 실제 화면의 빠른 교체를 위해 `M2PresentationAssetData.csv`에도 명시되어 있습니다. M1 행을 바꾸면 플레이 화면이 바뀌며, 전체 32종의 기본 외형은 `M2MonsterVisualData.csv`에서 관리합니다.

## 5. Renderer 계약

| 대상 | 입력 형식 |
|---|---|
| Sprite/Image renderer의 sprite | plain sprite RUID |
| Sprite/Image renderer의 animationclip | plain animationclip RUID, 프레임 직접 재생 |
| avataritem UI 아이콘 | `thumbnail://<RUID>` |
| CostumeManager 장착 | plain avataritem RUID |
| SoundService | plain effect/bgm/voice RUID |
| DamageSkin DataRef | plain RUID를 `DataRef(...)`로 변환 |

`avataritem`, `skeleton`을 `ImageRUID`에 plain RUID로 넣으면 아무 오류 없이 보이지 않을 수 있습니다.

## 6. UI 에셋 교체

`.ui`에 직접 박혀 있는 패널, 프레임, 버튼 이미지는 정적 레이아웃 자산입니다.

- Maker UI 편집기 또는 UIBuilder를 사용합니다.
- `.ui` JSON을 텍스트로 직접 수정하지 않습니다.
- 같은 스타일의 여러 버튼을 바꿀 때는 하나씩 다른 RUID를 넣지 말고 동일한 스타일 RUID로 통일합니다.
- 런타임에 교체할 필요가 있는 이미지만 `M2PresentationAssetData.csv` 키로 승격합니다.

## 7. 맵 에셋 교체

`map01`은 MapleTile(`TileMapMode=0`)로 가져온 MapleStory 맵이며, 발판·로프·타일·레이어가 서로 연결된 importer 관리 구조입니다.

- 배경 하나를 바꾸려고 `map/map01.map`의 RUID를 일괄 치환하지 않습니다.
- 전체 환경을 바꾸려면 Maker의 MapleStory 맵 가져오기 기능으로 새 맵을 가져온 뒤 게임용 map 엔트리를 교체합니다.
- 일부 장식만 반복 배치할 때는 `.model`을 하나 만들고 model instance로 배치합니다.
- 맵을 교체한 뒤에는 foothold, 플레이어 시작 위치, 전투 배경 가림, UI SafeArea를 다시 검증합니다.

## 8. 파일별 역할 요약

| 파일 | 담당 |
|---|---|
| `M2PresentationAssetData.csv` | 현재 화면에서 자주 바꾸는 Hot-swap 에셋 |
| `M2SkillVisualData.csv` | 전체 스킬 56종의 애니메이션·효과 계약 |
| `M2MonsterVisualData.csv` | 전체 몬스터 32종의 동작 세트 |
| `M2AvatarVisualData.csv` | 캐릭터 조립 파츠 |
| `M2EquipmentVisualData.csv` | 장비 착용 RUID와 아이콘 |
| `M1MonsterData.csv` | M1 몬스터 수치와 원본 팩 추적 |
| `ui/*.ui` | 정적 UI 프레임·버튼·패널 이미지 |
| `map/*.map` | 가져온 맵 인스턴스와 환경 구조 |

## 9. 안정 키 규칙

- 전역: `UI.CLICK_PRIMARY`, `COMBAT.DEFAULT_DAMAGE_SKIN`
- 몬스터: `MONSTER.<ID>.<ACTION>`
- 스킬: `SKILL.<ROLE>.<SLOT>` 또는 조회용 `ownerId=<skillId>`
- 투사체: `PROJECTILE.<KIND>.DEFAULT`

기존 `assetKey`를 바꾸면 코드와 저장 데이터가 아니라 프레젠테이션 조회가 깨집니다. 이름을 예쁘게 바꾸고 싶다면 `displayName`만 수정합니다.
