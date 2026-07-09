---
id: 1172
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/PixelGUIRendererComponent"
content_sha256: 9747e79ea995c45ca2245f2a6634aa81c542345d69e19aa761522c9e48a3963d
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 24
html_tables: 24
type_badges: ["Preview"]
full_official_content: true
---

# PixelGUIRendererComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PixelGUIRendererComponent`
- 분류: `Components / PixelGUIRendererComponent`
- 페이지 ID: `1172`
- 멤버 행: `24`
- 원문 HTML 표: `24`
- 타입 배지: `Preview`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 10, `Methods` 12, `Events` 2
- 배지: `ReadOnly` 5, `Sync` 1, `HideFromInspector` 1, `ClientOnly` 10

## 소스

[원본 API JSON](../../_source/api/p1172.json) · [원본 content](../../_source/pages/p1172.md) · [원본 info](../../_source/info/p1172.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/PixelGUIRendererComponent)

## 멤버 빠른 찾기

<a id="member-int32-height-0001-d83a83ed"></a>
### `int32 Height`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트의 세로 길이입니다.

<a id="member-boolean-ignoremaplayercheck-0002-fd6014cd"></a>
### `boolean IgnoreMapLayerCheck`
- 종류: `Properties`
- 배지: 없음
- 설명: SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다.

<a id="member-int32-orderinlayer-0003-6e358d3f"></a>
### `int32 OrderInLayer`
- 종류: `Properties`
- 배지: 없음
- 설명: 같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다.

<a id="member-boolean-overridesorting-0004-93b28a12"></a>
### `boolean OverrideSorting`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: SortingLayer 및 OrderInLayer 값을 임의로 설정할지 여부를 결정합니다.

<a id="member-boolean-raycasttarget-0005-9a3f0431"></a>
### `boolean RaycastTarget`
- 종류: `Properties`
- 배지: 없음
- 설명: true로 설정할 경우 경우 화면 터치 또는 마우스 클릭 대상이 됩니다. 뒤에 가려진 UI는 입력을 받지 못합니다.

<a id="member-string-sortinglayer-0006-6adc8ef8"></a>
### `string SortingLayer`
- 종류: `Properties`
- 배지: 없음
- 설명: 2개 이상의 엔티티가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다.

<a id="member-int32-width-0007-48cfb997"></a>
### `int32 Width`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 스프라이트의 가로 길이입니다.

<a id="member-boolean-enable-0008-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0009-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0010-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-fillcolor-color-color-0011-1482bd50"></a>
### `void FillColor(Color color)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 스프라이트 전체의 색을 변경합니다.

<a id="member-color-getpixel-int32-x-int32-y-0012-2673f4ef"></a>
### `Color GetPixel(int32 x, int32 y)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 원하는 위치의 픽셀 값을 반환합니다. 좌측 하단이 (1, 1)입니다.

<a id="member-table-color-getpixels-0013-cdfa6f41"></a>
### `table<Color> GetPixels()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 스프라이트의 모든 픽셀 값을 반환합니다. 행 우선입니다.(Row-major)

<a id="member-table-integer-getpixelsasrgbaint-0014-98a283ed"></a>
### `table<integer> GetPixelsAsRGBAInt()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 정수로 나타낸 RGBA로 모든 픽셀 값을 반환합니다. 행 우선입니다.(Row-major)

<a id="member-void-resetwithcolor-int32-width-int32-height-color-color-0015-6f6e3350"></a>
### `void ResetWithColor(int32 width, int32 height, Color color)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 스프라이트를 입력한 크기에 맞게 재설정하고, color 색으로 채웁니다.

<a id="member-void-resetwithcolors-int32-width-int32-height-table-color-pixels-0016-12562376"></a>
### `void ResetWithColors(int32 width, int32 height, table<Color> pixels)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 스프라이트를 입력한 크기에 맞게 재설정하고, 입력한 테이블의 값들로 픽셀들의 값을 설정합니다. 테이블 요소의 개수는 반드시 전체 픽셀 개수(Width*Height)와 같아야 합니다. 행 우선입니다.(Row-major)

<a id="member-void-setalpha-float-alpha-0017-92effb67"></a>
### `void SetAlpha(float alpha)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 스프라이트 전체의 알파 값을 변경합니다.

<a id="member-void-setpixel-int32-x-int32-y-color-color-0018-61dc6fda"></a>
### `void SetPixel(int32 x, int32 y, Color color)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 입력한 위치의 픽셀 값을 설정합니다. 좌측 하단이 (1, 1)입니다.

<a id="member-void-setpixels-table-color-pixels-0019-3c6a9bbd"></a>
### `void SetPixels(table<Color> pixels)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 입력한 테이블의 값들로 픽셀들의 값을 설정합니다. 테이블 요소의 개수는 반드시 전체 픽셀 개수(Width*Height)와 같아야 하고 행 우선입니다.(Row-major)

<a id="member-void-setpixelsbyrgbaint-table-integer-pixels-0020-8db6ed0e"></a>
### `void SetPixelsByRGBAInt(table<integer> pixels)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 정수로 나타낸 RGBA로 모든 픽셀 값을 설정합니다. 테이블의 길이는 반드시 전체 픽셀 개수(Width*Height)와 같아야 하고 행 우선입니다.(Row-major)

<a id="member-boolean-isclient-0021-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0022-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-orderinlayerchangedevent-0023-491b88a0"></a>
### `OrderInLayerChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-sortinglayerchangedevent-0024-1416929e"></a>
### `SortingLayerChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 컴포넌트의 SortingLayer가 변경되었을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=1172 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

픽셀 값을 지정해 원하는 스프라이트를 UI에 그릴 수 있는 기능을 제공합니다. 크기는 16x16 이하로 사용하는 것을 권장합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Height</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트의 세로 길이입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IgnoreMapLayerCheck</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">OrderInLayer</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">OverrideSorting</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SortingLayer 및 OrderInLayer 값을 임의로 설정할지 여부를 결정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">RaycastTarget</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true로 설정할 경우 경우 화면 터치 또는 마우스 클릭 대상이 됩니다. 뒤에 가려진 UI는 입력을 받지 못합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">SortingLayer</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">2개 이상의 엔티티가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Width</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트의 가로 길이입니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">FillColor</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span></span> <span style="font-weight:normal">color</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트 전체의 색을 변경합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span></span> <span style="font-weight:bold">GetPixel</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">x</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">y</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">원하는 위치의 픽셀 값을 반환합니다. 좌측 하단이 (1, 1)입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Color&gt;</a></span></span> <span style="font-weight:bold">GetPixels</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 스프라이트의 모든 픽셀 값을 반환합니다. 행 우선입니다.(Row-major) </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;integer&gt;</a></span></span> <span style="font-weight:bold">GetPixelsAsRGBAInt</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정수로 나타낸 RGBA로 모든 픽셀 값을 반환합니다. 행 우선입니다.(Row-major) </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ResetWithColor</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">width</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">height</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span></span> <span style="font-weight:normal">color</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트를 입력한 크기에 맞게 재설정하고, color 색으로 채웁니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ResetWithColors</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">width</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">height</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Color&gt;</a></span></span> <span style="font-weight:normal">pixels</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트를 입력한 크기에 맞게 재설정하고, 입력한 테이블의 값들로 픽셀들의 값을 설정합니다. 테이블 요소의 개수는 반드시 전체 픽셀 개수(Width*Height)와 같아야 합니다. 행 우선입니다.(Row-major) </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAlpha</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">alpha</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스프라이트 전체의 알파 값을 변경합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetPixel</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">x</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">y</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span></span> <span style="font-weight:normal">color</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 위치의 픽셀 값을 설정합니다. 좌측 하단이 (1, 1)입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetPixels</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Color&gt;</a></span></span> <span style="font-weight:normal">pixels</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 테이블의 값들로 픽셀들의 값을 설정합니다. 테이블 요소의 개수는 반드시 전체 픽셀 개수(Width*Height)와 같아야 하고 행 우선입니다.(Row-major) </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetPixelsByRGBAInt</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;integer&gt;</a></span></span> <span style="font-weight:normal">pixels</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정수로 나타낸 RGBA로 모든 픽셀 값을 설정합니다. 테이블의 길이는 반드시 전체 픽셀 개수(Width*Height)와 같아야 하고 행 우선입니다.(Row-major) </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p409--orderinlayerchangedevent.md>OrderInLayerChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p392--sortinglayerchangedevent.md>SortingLayerChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트의 SortingLayer가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
F 키를 누르면 픽셀이 무작위로 깜빡이는 예제입니다.

```lua
Property:
[None]
table Puzzle = {}
[None]
PixelGUIRendererComponent PixelGUIRendererComp
[None]
table PuzzlePos = {}

Method:
[client only]
void OnBeginPlay()
{
	self.PixelGUIRendererComp = self.Entity.PixelGUIRendererComponent
	self.PixelGUIRendererComp:FillColor(Color.black)
	  
	for i=1, 9 do
		local xPos = _UtilLogic:RandomIntegerRange(1, self.PixelGUIRendererComp.Width)
		local yPos = _UtilLogic:RandomIntegerRange(1, self.PixelGUIRendererComp.Height)
		self.Puzzles[i] = Vector2(xPos, yPos)
	end
}

[client only]
void StartPuzzle(number index)
{
	if index > #self.Puzzles then 
		return 
	end
	  
	self.PixelGUIRendererComp:SetPixel(self.Puzzles[index].x, self.Puzzles[index].y, Color.yellow)
	wait(0.35)
	self.PixelGUIRendererComp:SetPixel(self.Puzzles[index].x, self.Puzzles[index].y, Color.black)
	wait(0.1)
	self:StartPuzzle(index + 1)
}

EventHandler:
[service: InputService]
HandleKeyDownEvent(KeyDownEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	  
	-- Parameters
	local key = event.key
	---------------------------------------------------------
	if key == KeyboardKey.F then
		self:StartPuzzle(1)
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../logics/p295--utillogic.md>UtilLogic</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1172 -->
