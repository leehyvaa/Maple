---
id: 1358
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/AttachedGlobalTypeOverlayLightInfo"
content_sha256: 6d1435ae8a1abaffc22b224dba2986b493cf787557c79fff4d71c77bea433f5e
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 6
html_tables: 6
type_badges: ["Preview"]
full_official_content: true
---

# AttachedGlobalTypeOverlayLightInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AttachedGlobalTypeOverlayLightInfo`
- 분류: `Misc / AttachedGlobalTypeOverlayLightInfo`
- 페이지 ID: `1358`
- 멤버 행: `6`
- 원문 HTML 표: `6`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 4, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p1358.json) · [원본 content](../../_source/pages/p1358.md) · [원본 info](../../_source/info/p1358.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/AttachedGlobalTypeOverlayLightInfo)

## 멤버 빠른 찾기

<a id="member-color-color-0001-840b984e"></a>
### `Color Color`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원의 색상입니다.

<a id="member-float-intensity-0002-8c5dab01"></a>
### `float Intensity`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원의 강도입니다.

<a id="member-float-lifetime-0003-b366ed8a"></a>
### `float Lifetime`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 표시될 시간입니다. 적혀있는 시간을 경과하면 생성되었던 광원이 자동으로 사라집니다. 단, 0 이하의 값을 입력할 경우에는 아무리 시간이 지나도 사라지지 않습니다.

<a id="member-entity-parententity-0004-d45be67f"></a>
### `Entity ParentEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: 생성된 광원이 추가될 엔티티입니다.

<a id="member-attachedglobaltypeoverlaylightinfo-entity-parententity-0005-32a74a26"></a>
### `AttachedGlobalTypeOverlayLightInfo(Entity parentEntity)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 AttachedGlobalTypeOverlayLightInfo를 초기화합니다.

<a id="member-attachedglobaltypeoverlaylightinfo-entity-parententity-float-lifetime-color-colo-0006-d4a5a4bb"></a>
### `AttachedGlobalTypeOverlayLightInfo(Entity parentEntity, float lifetime, Color color, float intensity)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 AttachedGlobalTypeOverlayLightInfo를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1358 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티의 자식으로 스폰될 Global 타입의 광원 정보입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1014--color.md>Color</a></span> <span style="font-weight:bold">Color</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 색상입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Intensity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 강도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Lifetime</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 표시될 시간입니다. 적혀있는 시간을 경과하면 생성되었던 광원이 자동으로 사라집니다. 단, 0 이하의 값을 입력할 경우에는 아무리 시간이 지나도 사라지지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p320--entity.md>Entity</a></span> <span style="font-weight:bold">ParentEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">생성된 광원이 추가될 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">AttachedGlobalTypeOverlayLightInfo</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">parentEntity</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 AttachedGlobalTypeOverlayLightInfo를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">AttachedGlobalTypeOverlayLightInfo</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">parentEntity</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">lifetime</span>, <span style="color:#3167ad">Color</span> <span style="font-weight:normal">color</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">intensity</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 AttachedGlobalTypeOverlayLightInfo를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1358 -->
