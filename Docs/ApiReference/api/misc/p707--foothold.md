---
id: 707
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Foothold"
content_sha256: 3d582a59cba28bca33e243d47b03642a102a52ddd988072cc1bc9248de985fdf
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 15
html_tables: 15
type_badges: []
full_official_content: true
---

# Foothold

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Foothold`
- 분류: `Misc / Foothold`
- 페이지 ID: `707`
- 멤버 행: `15`
- 원문 HTML 표: `15`
- 섹션별 멤버: `Properties` 9, `Methods` 6
- 배지: `ReadOnly` 9

## 소스

[원본 API JSON](../../_source/api/p707.json) · [원본 content](../../_source/pages/p707.md) · [원본 info](../../_source/info/p707.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Foothold)

## 멤버 빠른 찾기

<a id="member-vector2-endpoint-0001-dba0e85a"></a>
### `Vector2 EndPoint`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Foothold의 끝점을 나타냅니다. 항상 StartPoint보다 오른쪽에 있습니다.

<a id="member-int32-id-0002-2d14ee9b"></a>
### `int32 Id`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Foothold의 Id입니다. 발판을 저장할 때 부여됩니다.

<a id="member-boolean-isdynamic-0003-bede2946"></a>
### `boolean IsDynamic`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Foothold가 동적 Foothold인지 여부를 나타냅니다.

<a id="member-float-length-0004-17f62169"></a>
### `float Length`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Foothold의 길이입니다.

<a id="member-int32-nextfootholdid-0005-1231e7a3"></a>
### `int32 NextFootholdId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 다음 Foothold의 Id입니다. 항상 이 Foothold보다 오른쪽에 위치합니다.

<a id="member-string-ownerid-0006-53ededb2"></a>
### `string OwnerId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 이 Foothold를 소유한 Entity의 Id입니다. 그 Entity는 TileMapComponent, CustomFootholdComponent 중 하나를 가지고 있습니다.

<a id="member-int32-previousfootholdid-0007-35c25c87"></a>
### `int32 PreviousFootholdId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 이전 Foothold의 Id입니다. 항상 이 Foothold보다 왼쪽에 위치합니다.

<a id="member-vector2-startpoint-0008-4d65fba8"></a>
### `Vector2 StartPoint`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Foothold의 시작점을 나타냅니다. 항상 EndPoint보다 왼쪽에 있습니다.

<a id="member-vector2-variance-0009-32161890"></a>
### `Vector2 Variance`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Foothold의 끝점에서 시작점까지의 변화량을 의미합니다. 기울기를 알 수 있습니다.

<a id="member-vector2-getcenter-0010-6dfbbd99"></a>
### `Vector2 GetCenter()`
- 종류: `Methods`
- 배지: 없음
- 설명: Foothold 중앙의 위치를 반환합니다.

<a id="member-float-getheight-0011-e5e56e64"></a>
### `float GetHeight()`
- 종류: `Methods`
- 배지: 없음
- 설명: Foothold의 높이를 반환합니다.

<a id="member-float-getwidth-0012-0f6bea79"></a>
### `float GetWidth()`
- 종류: `Methods`
- 배지: 없음
- 설명: Foothold의 너비를 반환합니다.

<a id="member-float-getybyx-float-x-0013-d7bcabd7"></a>
### `float GetYByX(float x)`
- 종류: `Methods`
- 배지: 없음
- 설명: Foothold의 X축 값이 x일 때의 Y축 값을 반환합니다.

<a id="member-boolean-ishorizontal-0014-44b5efa0"></a>
### `boolean IsHorizontal()`
- 종류: `Methods`
- 배지: 없음
- 설명: Foothold가 수평 Foothold인지 여부를 반환합니다.

<a id="member-boolean-isvertical-0015-9a87b792"></a>
### `boolean IsVertical()`
- 종류: `Methods`
- 배지: 없음
- 설명: Foothold가 수직 Foothold인지 여부를 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=707 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

발판의 여러 정보를 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">EndPoint</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 끝점을 나타냅니다. 항상 StartPoint보다 오른쪽에 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Id</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 Id입니다. 발판을 저장할 때 부여됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsDynamic</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold가 동적 Foothold인지 여부를 나타냅니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Length</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 길이입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">NextFootholdId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다음 Foothold의 Id입니다. 항상 이 Foothold보다 오른쪽에 위치합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">OwnerId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 Foothold를 소유한 Entity의 Id입니다. 그 Entity는 TileMapComponent, CustomFootholdComponent 중 하나를 가지고 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">PreviousFootholdId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이전 Foothold의 Id입니다. 항상 이 Foothold보다 왼쪽에 위치합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">StartPoint</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 시작점을 나타냅니다. 항상 EndPoint보다 왼쪽에 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Variance</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 끝점에서 시작점까지의 변화량을 의미합니다. 기울기를 알 수 있습니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">GetCenter</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold 중앙의 위치를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">GetHeight</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 높이를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">GetWidth</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 너비를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">GetYByX</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">x</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold의 X축 값이 x일 때의 Y축 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsHorizontal</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold가 수평 Foothold인지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsVertical</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Foothold가 수직 Foothold인지 여부를 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=707 -->
