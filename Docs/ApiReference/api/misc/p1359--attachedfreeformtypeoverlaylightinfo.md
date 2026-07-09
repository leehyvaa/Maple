---
id: 1359
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/AttachedFreeformTypeOverlayLightInfo"
content_sha256: 772e2d7d75b52ed49d7c93530cc1a6aff6016ece47cf6626bf3b79e9cdb1806d
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 14
html_tables: 14
type_badges: ["Preview"]
full_official_content: true
---

# AttachedFreeformTypeOverlayLightInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AttachedFreeformTypeOverlayLightInfo`
- 분류: `Misc / AttachedFreeformTypeOverlayLightInfo`
- 페이지 ID: `1359`
- 멤버 행: `14`
- 원문 HTML 표: `14`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 12, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p1359.json) · [원본 content](../../_source/pages/p1359.md) · [원본 info](../../_source/info/p1359.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/AttachedFreeformTypeOverlayLightInfo)

## 멤버 빠른 찾기

<a id="member-color-color-0001-840b984e"></a>
### `Color Color`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원의 색상입니다.

<a id="member-float-falloffdistance-0002-aec9097f"></a>
### `float FalloffDistance`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 Freeform 타입일 때, 빛이 FreeformPoints로부터 얼마나 뻗어 나갈지 결정합니다. 값이 클수록 크기가 커집니다.

<a id="member-float-falloffintensity-0003-ac5ea318"></a>
### `float FalloffIntensity`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 사라지는 곡선의 부드러움을 조절합니다. 값이 클수록 광원의 경계선이 흐릿하고 부드러워 보입니다. 값이 작을수록 광원의 경계선이 날카롭고 또렷하게 보입니다.

<a id="member-list-vector2-freeformpoints-0004-bee4705e"></a>
### `List<Vector2> FreeformPoints`
- 종류: `Properties`
- 배지: 없음
- 설명: Freeform 타입의 광원의 모양을 정의하는 점들입니다. 점의 개수는 2000개를 초과할 수 없습니다.

<a id="member-float-intensity-0005-8c5dab01"></a>
### `float Intensity`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원의 강도입니다.

<a id="member-float-lifetime-0006-b366ed8a"></a>
### `float Lifetime`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 표시될 시간입니다. 적혀있는 시간을 경과하면 생성되었던 광원이 자동으로 사라집니다. 단, 0 이하의 값을 입력할 경우에는 아무리 시간이 지나도 사라지지 않습니다.

<a id="member-int32-lightorder-0007-b5da3e3b"></a>
### `int32 LightOrder`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 라이트 텍스처에 렌더링되는 순서를 결정합니다. 낮은 수의 광원이 먼저 렌더링되고, 높은 수의 광원이 그 위에 렌더링됩니다. OverlapOperation이 AlphaBlend일 때 동작합니다. 예외적으로 Global 타입 광원은 LightOrder를 갖지 않습니다.

<a id="member-vector3-localposition-0008-09735d93"></a>
### `Vector3 LocalPosition`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 위치할 부모 엔티티 공간 상의 좌표입니다.

<a id="member-vector3-localscale-0009-9d475ff4"></a>
### `Vector3 LocalScale`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원에 적용될 부모 엔티티 공간 상의 스케일입니다.

<a id="member-float-localzrotation-0010-9e2c73f1"></a>
### `float LocalZRotation`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원에 적용될 부모 엔티티 공간 상의 Z축 기준 회전값입니다.

<a id="member-overlaylightoverlapoperation-overlapoperation-0011-13f2c73b"></a>
### `OverlayLightOverlapOperation OverlapOperation`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원의 연산 방식입니다. Global 타입 광원은 OverlapOperation을 갖지 않습니다.

<a id="member-entity-parententity-0012-d45be67f"></a>
### `Entity ParentEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: 생성된 광원이 추가될 엔티티입니다.

<a id="member-attachedfreeformtypeoverlaylightinfo-entity-parententity-0013-957f2b3c"></a>
### `AttachedFreeformTypeOverlayLightInfo(Entity parentEntity)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 AttachedFreeformTypeOverlayLightInfo를 초기화합니다.

<a id="member-attachedfreeformtypeoverlaylightinfo-entity-parententity-float-lifetime-vector3--0014-79659d8e"></a>
### `AttachedFreeformTypeOverlayLightInfo(Entity parentEntity, float lifetime, Vector3 localPosition, float localZRotation, Vector3 localScale, Color color, float intensity, OverlayLightOverlapOperation overlapOperation, int32 lightOrder, List<Vector2> freeformPoints, float falloffDistance, float falloffIntensity)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 AttachedFreeformTypeOverlayLightInfo를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1359 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티의 자식으로 스폰될 Freeform 타입의 광원 정보입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1014--color.md>Color</a></span> <span style="font-weight:bold">Color</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 색상입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">FalloffDistance</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 Freeform 타입일 때, 빛이 FreeformPoints로부터 얼마나 뻗어 나갈지 결정합니다. 값이 클수록 크기가 커집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">FalloffIntensity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 사라지는 곡선의 부드러움을 조절합니다. 값이 클수록 광원의 경계선이 흐릿하고 부드러워 보입니다. 값이 작을수록 광원의 경계선이 날카롭고 또렷하게 보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;Vector2&gt;</a></span> <span style="font-weight:bold">FreeformPoints</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Freeform 타입의 광원의 모양을 정의하는 점들입니다. 점의 개수는 2000개를 초과할 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Intensity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 강도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Lifetime</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 표시될 시간입니다. 적혀있는 시간을 경과하면 생성되었던 광원이 자동으로 사라집니다. 단, 0 이하의 값을 입력할 경우에는 아무리 시간이 지나도 사라지지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">LightOrder</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 라이트 텍스처에 렌더링되는 순서를 결정합니다. 낮은 수의 광원이 먼저 렌더링되고, 높은 수의 광원이 그 위에 렌더링됩니다. OverlapOperation이 AlphaBlend일 때 동작합니다. 예외적으로 Global 타입 광원은 LightOrder를 갖지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">LocalPosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 위치할 부모 엔티티 공간 상의 좌표입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">LocalScale</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원에 적용될 부모 엔티티 공간 상의 스케일입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">LocalZRotation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원에 적용될 부모 엔티티 공간 상의 Z축 기준 회전값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">OverlayLightOverlapOperation</span> <span style="font-weight:bold">OverlapOperation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 연산 방식입니다. Global 타입 광원은 OverlapOperation을 갖지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p320--entity.md>Entity</a></span> <span style="font-weight:bold">ParentEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">생성된 광원이 추가될 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">AttachedFreeformTypeOverlayLightInfo</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">parentEntity</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 AttachedFreeformTypeOverlayLightInfo를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">AttachedFreeformTypeOverlayLightInfo</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">parentEntity</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">lifetime</span>, <span style="color:#3167ad">Vector3</span> <span style="font-weight:normal">localPosition</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">localZRotation</span>, <span style="color:#3167ad">Vector3</span> <span style="font-weight:normal">localScale</span>, <span style="color:#3167ad">Color</span> <span style="font-weight:normal">color</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">intensity</span>, <span style="color:#3167ad">OverlayLightOverlapOperation</span> <span style="font-weight:normal">overlapOperation</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">lightOrder</span>, <span style="color:#3167ad">List&lt;Vector2&gt;</span> <span style="font-weight:normal">freeformPoints</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">falloffDistance</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">falloffIntensity</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 AttachedFreeformTypeOverlayLightInfo를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1359 -->
