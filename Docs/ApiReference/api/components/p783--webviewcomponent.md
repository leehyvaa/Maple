---
id: 783
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/WebViewComponent"
content_sha256: 155beb466bb8357345e96342d6af14b825a7d8226e4c0438984aea9c3d00377a
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 31
html_tables: 31
type_badges: []
full_official_content: true
---

# WebViewComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WebViewComponent`
- 분류: `Components / WebViewComponent`
- 페이지 ID: `783`
- 멤버 행: `31`
- 원문 HTML 표: `31`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 14, `Methods` 10, `Events` 7
- 배지: `Sync` 9, `ReadOnly` 2, `HideFromInspector` 1, `Client` 1

## 소스

[원본 API JSON](../../_source/api/p783.json) · [원본 content](../../_source/pages/p783.md) · [원본 info](../../_source/info/p783.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/WebViewComponent)

## 멤버 빠른 찾기

<a id="member-boolean-clickingenabled-0001-7224a0ab"></a>
### `boolean ClickingEnabled`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 웹뷰에서 클릭을 가능하게 할지 여부입니다.

<a id="member-dragmode-dragmode-0002-a5fd720c"></a>
### `DragMode DragMode`
- 종류: `Properties`
- 배지: 없음
- 설명: 웹뷰 내에서 드래그했을 때 어떻게 동작할지 설정합니다.

<a id="member-float-dragthreshold-0003-8e684195"></a>
### `float DragThreshold`
- 종류: `Properties`
- 배지: 없음
- 설명: 드래그 시 클릭으로 인식하지 않게 만들기 위한 임곗값입니다. 수치가 매우 높으면 드래그가 클릭으로 인식될 수 있습니다.

<a id="member-boolean-hoveringenabled-0004-769f8de3"></a>
### `boolean HoveringEnabled`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 마우스를 웹뷰 위에 올려놓았을 때 웹 요소와 상호작용 가능 여부를 설정합니다.

<a id="member-boolean-ignoremaplayercheck-0005-fd6014cd"></a>
### `boolean IgnoreMapLayerCheck`
- 종류: `Properties`
- 배지: `Sync`
- 설명: SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다.

<a id="member-int32-orderinlayer-0006-6e358d3f"></a>
### `int32 OrderInLayer`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다.

<a id="member-int32-pixelperunit-0007-d062f77e"></a>
### `int32 PixelPerUnit`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 1 Unit 당 표시될 픽셀의 수 입니다. 100부터 500까지의 값을 사용합니다.

<a id="member-boolean-scrollingenabled-0008-91eb630b"></a>
### `boolean ScrollingEnabled`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 웹뷰에서 스크롤 가능 여부를 설정합니다.

<a id="member-float-scrollsensitivity-0009-05ca4610"></a>
### `float ScrollSensitivity`
- 종류: `Properties`
- 배지: 없음
- 설명: 마우스 휠로 페이지를 스크롤 할 때 얼마나 많이 스크롤 될지 결정합니다.

<a id="member-string-sortinglayer-0010-6adc8ef8"></a>
### `string SortingLayer`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 2개 이상의 엔티티가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다.

<a id="member-string-url-0011-7486091b"></a>
### `string Url`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 웹 페이지의 주소입니다. Url을 변경하면 해당 웹 페이지를 불러옵니다. 변경 횟수는 1분 당 10회로 제한됩니다. 프로토콜은 http, https만 사용할 수 있습니다.

<a id="member-boolean-enable-0012-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0013-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0014-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-click-vector2-normalizedposition-0015-610d6b3f"></a>
### `void Click(Vector2 normalizedPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 주어진 위치를 클릭합니다.

<a id="member-void-goback-0016-e54fe49b"></a>
### `void GoBack()`
- 종류: `Methods`
- 배지: 없음
- 설명: 방문 기록의 이전 페이지로 이동합니다.

<a id="member-void-goforward-0017-d913afde"></a>
### `void GoForward()`
- 종류: `Methods`
- 배지: 없음
- 설명: 방문 기록의 다음 페이지로 이동합니다.

<a id="member-void-reload-string-targetuserid-nil-0018-72ae5f92"></a>
### `void Reload(string targetUserId = nil)`
- 종류: `Methods`
- 배지: `Client`
- 설명: 현재 페이지를 다시 로드합니다.

<a id="member-void-scroll-vector2-scrolldelta-0019-ae73bba2"></a>
### `void Scroll(Vector2 scrollDelta)`
- 종류: `Methods`
- 배지: 없음
- 설명: 주어진 scrollDelta만큼 스크롤 합니다. scrollDelta는 정규화된 값입니다.

<a id="member-void-scrollat-vector2-scrolldelta-vector2-normalizedposition-0020-06bee7dc"></a>
### `void ScrollAt(Vector2 scrollDelta, Vector2 normalizedPosition)`
- 종류: `Methods`
- 배지: 없음
- 설명: 주어진 위치에서 scrollDelta만큼 스크롤 합니다. scrollDelta와 point는 정규화된 값입니다.

<a id="member-void-zoomin-0021-b533ede6"></a>
### `void ZoomIn()`
- 종류: `Methods`
- 배지: 없음
- 설명: 페이지를 조금씩 확대합니다. 줌 상태는 페이지별로 각각 유지됩니다.

<a id="member-void-zoomout-0022-b301c962"></a>
### `void ZoomOut()`
- 종류: `Methods`
- 배지: 없음
- 설명: 페이지를 조금씩 축소합니다. 줌 상태는 페이지별로 각각 유지됩니다.

<a id="member-boolean-isclient-0023-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0024-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-orderinlayerchangedevent-0025-491b88a0"></a>
### `OrderInLayerChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-sortinglayerchangedevent-0026-1416929e"></a>
### `SortingLayerChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 컴포넌트의 SortingLayer가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-webloadcompleteevent-0027-15ea7ab2"></a>
### `WebLoadCompleteEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 웹 페이지 로드 완료 시 발생하는 이벤트입니다.

<a id="member-webloadfailevent-0028-2eec5534"></a>
### `WebLoadFailEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 웹 페이지 로드 실패 시 발생하는 이벤트입니다.

<a id="member-webviewclickedevent-0029-759db73d"></a>
### `WebViewClickedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 웹뷰에 클릭을 입력했을 때 발생하는 이벤트입니다.

<a id="member-webviewpopupclosedevent-0030-b0d6ffc8"></a>
### `WebViewPopupClosedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 열린 웹 페이지가 닫힐 때 발생하는 이벤트입니다.

<a id="member-webviewpopupevent-0031-02fb4e36"></a>
### `WebViewPopupEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 새로운 웹 페이지가 새로운 창으로 열렸을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=783 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

UI와 월드에 웹뷰(WebView)를 배치합니다. 웹 페이지의 조작 가능 여부, 탐색 방법 등을 설정할 수 있습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ClickingEnabled</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">웹뷰에서 클릭을 가능하게 할지 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p859--dragmode.md>DragMode</a></span> <span style="font-weight:bold">DragMode</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">웹뷰 내에서 드래그했을 때 어떻게 동작할지 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">DragThreshold</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">드래그 시 클릭으로 인식하지 않게 만들기 위한 임곗값입니다. 수치가 매우 높으면 드래그가 클릭으로 인식될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">HoveringEnabled</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스를 웹뷰 위에 올려놓았을 때 웹 요소와 상호작용 가능 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IgnoreMapLayerCheck</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SortingLayer에 Map Layer 이름을 지정했을 때 자동 치환을 수행하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">OrderInLayer</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 Layer 내의 우선순위를 결정합니다. 수가 클수록 앞에 보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">PixelPerUnit</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">1 Unit 당 표시될 픽셀의 수 입니다. 100부터 500까지의 값을 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ScrollingEnabled</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">웹뷰에서 스크롤 가능 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ScrollSensitivity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마우스 휠로 페이지를 스크롤 할 때 얼마나 많이 스크롤 될지 결정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">SortingLayer</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">2개 이상의 엔티티가 겹쳤을 때 Sorting Layer에 따라 보이는 우선순위가 결정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Url</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">웹 페이지의 주소입니다. Url을 변경하면 해당 웹 페이지를 불러옵니다. 변경 횟수는 1분 당 10회로 제한됩니다. 프로토콜은 http, https만 사용할 수 있습니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Click</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">normalizedPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">주어진 위치를 클릭합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GoBack</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방문 기록의 이전 페이지로 이동합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GoForward</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방문 기록의 다음 페이지로 이동합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Reload</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">targetUserId</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" title="클라이언트에서 실행되는 함수입니다. 서버에서 호출시, 클라이언트들에게 전달해 호출합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 페이지를 다시 로드합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Scroll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">scrollDelta</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">주어진 scrollDelta만큼 스크롤 합니다. scrollDelta는 정규화된 값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ScrollAt</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">scrollDelta</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">normalizedPosition</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">주어진 위치에서 scrollDelta만큼 스크롤 합니다. scrollDelta와 point는 정규화된 값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomIn</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">페이지를 조금씩 확대합니다. 줌 상태는 페이지별로 각각 유지됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ZoomOut</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">페이지를 조금씩 축소합니다. 줌 상태는 페이지별로 각각 유지됩니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p409--orderinlayerchangedevent.md>OrderInLayerChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Component의 OrderInLayer가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p392--sortinglayerchangedevent.md>SortingLayerChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트의 SortingLayer가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p792--webloadcompleteevent.md>WebLoadCompleteEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">웹 페이지 로드 완료 시 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p793--webloadfailevent.md>WebLoadFailEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">웹 페이지 로드 실패 시 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p794--webviewclickedevent.md>WebViewClickedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">웹뷰에 클릭을 입력했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p795--webviewpopupclosedevent.md>WebViewPopupClosedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">열린 웹 페이지가 닫힐 때 발생하는 이벤트입니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p796--webviewpopupevent.md>WebViewPopupEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">새로운 웹 페이지가 새로운 창으로 열렸을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
`+`, `-`키로 웹뷰 화면을 확대/축소하는 예제입니다. 화면 우측에 주소 입력 UI와 앞으로 가기, 뒤로 가기 버튼이 생성됩니다.
WebViewComponent가 있는 엔티티에 새로운 컴포넌트를 만들어 추가하고, 아래 코드를 작성합니다.

```lua
Method:
[client only]
void OnBeginPlay ()
{
	local webview = self.Entity.WebViewComponent
	if webview == nil then
	    log_error("Entity doesn't have WebViewComponent")
	    return
	end
	 
	local webviewGroup = _EntityService:GetEntityByPath("/ui/WebViewGroup")
	if webviewGroup == nil then
	    webviewGroup = _SpawnService:SpawnByModelId("model://uigroup", "WebViewGroup", Vector3.zero, _EntityService:GetEntityByPath("/ui"))
	end
	 
	webviewGroup.Enable = true
	 
	local forwardButton = _SpawnService:SpawnByModelId("model://uibutton", "Button_Forward", Vector3.zero, webviewGroup)
	local backwardButton = _SpawnService:SpawnByModelId("model://uibutton", "Button_Backward", Vector3.zero, webviewGroup)
	local urlInputField = _SpawnService:SpawnByModelId("model://uitext", "UIUrlInputField", Vector3.zero, webviewGroup)
	urlInputField:AddComponent(TextInputComponent)
	 
	forwardButton.UITransformComponent.AlignmentOption = AlignmentType.TopRight
	backwardButton.UITransformComponent.AlignmentOption = AlignmentType.TopRight
	urlInputField.UITransformComponent.AlignmentOption = AlignmentType.TopRight
	 
	forwardButton.UITransformComponent.anchoredPosition = Vector2(-40, -155)
	forwardButton.UITransformComponent.RectSize = Vector2(75, 75)
	forwardButton.UITransformComponent.ZRotation = 90
	forwardButton.SpriteGUIRendererComponent.ImageRUID = "000000"
	 
	backwardButton.UITransformComponent.anchoredPosition = Vector2(-115, -155)
	backwardButton.UITransformComponent.RectSize = Vector2(75, 75)
	backwardButton.UITransformComponent.ZRotation = 90
	backwardButton.SpriteGUIRendererComponent.ImageRUID = "000000"
	backwardButton.SpriteGUIRendererComponent.FlipY = true
	 
	urlInputField.UITransformComponent.Pivot = Vector2(1, 0.5)
	urlInputField.UITransformComponent.anchoredPosition = Vector2(-155, -155)
	urlInputField.UITransformComponent.RectSize = Vector2(500, 75)
	 
	urlInputField.SpriteGUIRendererComponent.ImageRUID = "000000"
	urlInputField.SpriteGUIRendererComponent.Color = Color.white
	urlInputField.TextComponent.Overflow = OverflowType.Truncate
	urlInputField.TextComponent.Padding = RectOffset(15, 15, 15, 15)
	urlInputField.TextComponent.FontColor = Color.white
	urlInputField.TextComponent.Text = webview.Url
	urlInputField.TextInputComponent.Text = webview.Url
	 
	-- 각 UI엔티티들에 이벤트 연결
	urlInputField:ConnectEvent(TextInputEndEditEvent, function (event)
	        webview.Url = event.text
	    end)
	 
	backwardButton:ConnectEvent(ButtonClickEvent, function ()
	        webview:GoBack()
	    end)
	 
	forwardButton:ConnectEvent(ButtonClickEvent, function ()
	        webview:GoForward()
	    end)
	 
	-- 웹 로드 완료 시 InputField를 현재 주소로 갱신
	self.Entity:ConnectEvent(WebLoadCompleteEvent, function ()
	        urlInputField.TextComponent.Text = webview.Url
	    end)
}

Event Handler:
[service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	 
	-- Parameters
	local key = event.key
	---------------------------------------------------------
	if self.Entity.WebViewComponent == nil then
	    return
	end
	 
	-- 플러스, 마이너스 키 입력 시 확대, 축소
	if key == KeyboardKey.Equals or key == KeyboardKey.KeypadPlus then
	    self.Entity.WebViewComponent:ZoomIn()
	end
	 
	if key == KeyboardKey.Minus or key == KeyboardKey.KeypadMinus then
	    self.Entity.WebViewComponent:ZoomOut()
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p387--spriteguirenderercomponent.md>SpriteGUIRendererComponent</a></span>
* <span style="color:#3167ad"><a href=p476--textcomponent.md>TextComponent</a></span>
* <span style="color:#3167ad"><a href=p386--uitransformcomponent.md>UITransformComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../events/p398--buttonclickevent.md>ButtonClickEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span>
* <span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span>
* <span style="color:#3167ad"><a href=../services/p313--entityservice.md>EntityService</a></span>
* <span style="color:#3167ad"><a href=../services/p306--inputservice.md>InputService</a></span>
* <span style="color:#3167ad"><a href=../services/p305--spawnservice.md>SpawnService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=783 -->
