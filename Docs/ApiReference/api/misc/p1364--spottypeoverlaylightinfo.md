---
id: 1364
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SpotTypeOverlayLightInfo"
content_sha256: dec01d851c9464dff4443cc1415af55591e56f5df2e1a48a781fdd2d7b7b3b4f
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 15
html_tables: 15
type_badges: ["Preview"]
full_official_content: true
---

# SpotTypeOverlayLightInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SpotTypeOverlayLightInfo`
- 분류: `Misc / SpotTypeOverlayLightInfo`
- 페이지 ID: `1364`
- 멤버 행: `15`
- 원문 HTML 표: `15`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 13, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p1364.json) · [원본 content](../../_source/pages/p1364.md) · [원본 info](../../_source/info/p1364.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SpotTypeOverlayLightInfo)

## 멤버 빠른 찾기

<a id="member-color-color-0001-840b984e"></a>
### `Color Color`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원의 색상입니다.

<a id="member-float-falloffintensity-0002-ac5ea318"></a>
### `float FalloffIntensity`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 사라지는 곡선의 부드러움을 조절합니다. 값이 클수록 광원의 경계선이 흐릿하고 부드러워 보입니다. 값이 작을수록 광원의 경계선이 날카롭고 또렷하게 보입니다.

<a id="member-float-innerradius-0003-87316c41"></a>
### `float InnerRadius`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 Spot 타입일 때 최대 밝기를 갖는 내부 광원 영역의 반경입니다. OuterRadius보다 큰 값을 가질 수 없습니다.

<a id="member-entity-instigator-0004-ff4df50c"></a>
### `Entity Instigator`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 생성될 맵에 소속된 엔티티입니다.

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

<a id="member-float-outerradius-0008-85c25632"></a>
### `float OuterRadius`
- 종류: `Properties`
- 배지: 없음
- 설명: Spot 타입 광원의 크기를 결정하는 외부 반경입니다. InnerRadius의 끝에서부터 빛이 감쇠되기 시작하여 이 반지름에 도달하면 빛의 강도가 0%가 됩니다.

<a id="member-overlaylightoverlapoperation-overlapoperation-0009-13f2c73b"></a>
### `OverlayLightOverlapOperation OverlapOperation`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원의 연산 방식입니다. Global 타입 광원은 OverlapOperation을 갖지 않습니다.

<a id="member-float-spotinnerangle-0010-334e81f0"></a>
### `float SpotInnerAngle`
- 종류: `Properties`
- 배지: 없음
- 설명: Spot 타입 광원의 내부 각도입니다. 각도가 클수록 간격이 넓어집니다. 내부 각도에 있는 모든 픽셀은 빛의 강도가 100%로 적용됩니다. SpotOuterAngle보다 큰 값을 가질 수 없습니다.

<a id="member-float-spotouterangle-0011-00048606"></a>
### `float SpotOuterAngle`
- 종류: `Properties`
- 배지: 없음
- 설명: Spot 타입 광원의 외부 각도입니다. 값이 클수록 각도가 넓어집니다. SpotInnerAngle의 끝에서부터 빛이 감쇠되기 시작하여 SpotOuterAngle에 도달하면 빛의 강도는 0%가 됩니다.

<a id="member-vector3-worldposition-0012-66c4ae2e"></a>
### `Vector3 WorldPosition`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원이 위치할 월드 공간 상의 좌표입니다.

<a id="member-float-worldzrotation-0013-003b1ea5"></a>
### `float WorldZRotation`
- 종류: `Properties`
- 배지: 없음
- 설명: 광원에 적용될 월드 공간 상의 Z축 기준 회전값입니다.

<a id="member-spottypeoverlaylightinfo-entity-instigator-0014-6e934ac8"></a>
### `SpotTypeOverlayLightInfo(Entity instigator)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 SpotTypeOverlayLightInfo를 초기화합니다.

<a id="member-spottypeoverlaylightinfo-entity-instigator-float-lifetime-vector3-worldposition--0015-1fac8b25"></a>
### `SpotTypeOverlayLightInfo(Entity instigator, float lifetime, Vector3 worldPosition, float worldZRotation, Color color, float intensity, OverlayLightOverlapOperation overlapOperation, int32 lightOrder, float innerRadius, float outerRadius, float spotInnerAngle, float spotOuterAngle, float falloffIntensity)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 SpotTypeOverlayLightInfo를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1364 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

맵에 스폰할 Spot 타입의 광원 정보입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1014--color.md>Color</a></span> <span style="font-weight:bold">Color</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 색상입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">FalloffIntensity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 사라지는 곡선의 부드러움을 조절합니다. 값이 클수록 광원의 경계선이 흐릿하고 부드러워 보입니다. 값이 작을수록 광원의 경계선이 날카롭고 또렷하게 보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">InnerRadius</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 Spot 타입일 때 최대 밝기를 갖는 내부 광원 영역의 반경입니다. OuterRadius보다 큰 값을 가질 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p320--entity.md>Entity</a></span> <span style="font-weight:bold">Instigator</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 생성될 맵에 소속된 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Intensity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 강도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Lifetime</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 표시될 시간입니다. 적혀있는 시간을 경과하면 생성되었던 광원이 자동으로 사라집니다. 단, 0 이하의 값을 입력할 경우에는 아무리 시간이 지나도 사라지지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">LightOrder</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 라이트 텍스처에 렌더링되는 순서를 결정합니다. 낮은 수의 광원이 먼저 렌더링되고, 높은 수의 광원이 그 위에 렌더링됩니다. OverlapOperation이 AlphaBlend일 때 동작합니다. 예외적으로 Global 타입 광원은 LightOrder를 갖지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">OuterRadius</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Spot 타입 광원의 크기를 결정하는 외부 반경입니다. InnerRadius의 끝에서부터 빛이 감쇠되기 시작하여 이 반지름에 도달하면 빛의 강도가 0%가 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">OverlayLightOverlapOperation</span> <span style="font-weight:bold">OverlapOperation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원의 연산 방식입니다. Global 타입 광원은 OverlapOperation을 갖지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">SpotInnerAngle</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Spot 타입 광원의 내부 각도입니다. 각도가 클수록 간격이 넓어집니다. 내부 각도에 있는 모든 픽셀은 빛의 강도가 100%로 적용됩니다. SpotOuterAngle보다 큰 값을 가질 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">SpotOuterAngle</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Spot 타입 광원의 외부 각도입니다. 값이 클수록 각도가 넓어집니다. SpotInnerAngle의 끝에서부터 빛이 감쇠되기 시작하여 SpotOuterAngle에 도달하면 빛의 강도는 0%가 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span> <span style="font-weight:bold">WorldPosition</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원이 위치할 월드 공간 상의 좌표입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">WorldZRotation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">광원에 적용될 월드 공간 상의 Z축 기준 회전값입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SpotTypeOverlayLightInfo</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">instigator</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 SpotTypeOverlayLightInfo를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SpotTypeOverlayLightInfo</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">instigator</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">lifetime</span>, <span style="color:#3167ad">Vector3</span> <span style="font-weight:normal">worldPosition</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">worldZRotation</span>, <span style="color:#3167ad">Color</span> <span style="font-weight:normal">color</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">intensity</span>, <span style="color:#3167ad">OverlayLightOverlapOperation</span> <span style="font-weight:normal">overlapOperation</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">lightOrder</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">innerRadius</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">outerRadius</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">spotInnerAngle</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">spotOuterAngle</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">falloffIntensity</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 SpotTypeOverlayLightInfo를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1364 -->
