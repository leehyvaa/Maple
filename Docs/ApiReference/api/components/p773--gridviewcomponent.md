---
id: 773
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/GridViewComponent"
content_sha256: 6281a6015a519982d348ba6c23bba38f639fc3ff016ba931e6089236e34f4720
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 31
html_tables: 31
type_badges: []
full_official_content: true
---

# GridViewComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `GridViewComponent`
- 분류: `Components / GridViewComponent`
- 페이지 ID: `773`
- 멤버 행: `31`
- 원문 HTML 표: `31`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 21, `Methods` 9, `Events` 1
- 배지: `HideFromInspector` 4, `Sync` 1, `ReadOnly` 2

## 소스

[원본 API JSON](../../_source/api/p773.json) · [원본 content](../../_source/pages/p773.md) · [원본 info](../../_source/info/p773.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/GridViewComponent)

## 멤버 빠른 찾기

<a id="member-vector2-cellsize-0001-62d41ebf"></a>
### `Vector2 CellSize`
- 종류: `Properties`
- 배지: 없음
- 설명: 자식 UI Entity의 고정 크기입니다.

<a id="member-int32-fixedcount-0002-a01d91ae"></a>
### `int32 FixedCount`
- 종류: `Properties`
- 배지: 없음
- 설명: 고정된 행 혹은 열의 개수를 설정합니다.

<a id="member-gridviewfixedtype-fixedtype-0003-f10be719"></a>
### `GridViewFixedType FixedType`
- 종류: `Properties`
- 배지: 없음
- 설명: 행을 고정할지 열을 고정할지 설정합니다.

<a id="member-horizontalscrollbardirection-horizontalscrollbardirection-0004-b36a5e03"></a>
### `HorizontalScrollBarDirection HorizontalScrollBarDirection`
- 종류: `Properties`
- 배지: 없음
- 설명: 가로 스크롤바의 방향입니다.

<a id="member-entity-itementity-0005-23e2946e"></a>
### `Entity ItemEntity`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 자식 UI Entity 생성 시 복제될 원본입니다. ItemEntity로 설정된 엔티티는 disable 됩니다.

<a id="member-func-int32-entity-onclear-0006-73a80d78"></a>
### `func<int32, Entity> OnClear`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 자식 UI Entity가 사용되지 않을 때 호출되는 콜백입니다. 자식 UI Entity의 인덱스와 UI Entity가 전달됩니다.

<a id="member-func-int32-entity-onrefresh-0007-a1cb8001"></a>
### `func<int32, Entity> OnRefresh`
- 종류: `Properties`
- 배지: `HideFromInspector`
- 설명: 자식 UI Entity가 재사용될 때 호출되는 콜백입니다. 자식 UI Entity 의 인덱스와 UI Entity가 전달됩니다.

<a id="member-rectoffset-padding-0008-555c8245"></a>
### `RectOffset Padding`
- 종류: `Properties`
- 배지: 없음
- 설명: 그리드뷰의 상하좌우 여유 공간을 설정합니다.

<a id="member-color-scrollbarbackgroundcolor-0009-1e4f0f1a"></a>
### `Color ScrollBarBackgroundColor`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤바의 배경 색상입니다.

<a id="member-dataref-scrollbarbackgroundimageruid-0010-b520da8e"></a>
### `DataRef ScrollBarBackgroundImageRUID`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤바의 배경 이미지입니다.

<a id="member-color-scrollbarhandlecolor-0011-3ca17b51"></a>
### `Color ScrollBarHandleColor`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤바의 핸들 색상입니다.

<a id="member-dataref-scrollbarhandleimageruid-0012-34a0f388"></a>
### `DataRef ScrollBarHandleImageRUID`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤바의 핸들 이미지입니다.

<a id="member-float-scrollbarthickness-0013-55a6f729"></a>
### `float ScrollBarThickness`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤바 영역의 두께입니다.

<a id="member-scrollbarvisibility-scrollbarvisible-0014-b7ff6ac9"></a>
### `ScrollBarVisibility ScrollBarVisible`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤바의 표시 여부를 설정합니다.

<a id="member-vector2-spacing-0015-fdfacffa"></a>
### `Vector2 Spacing`
- 종류: `Properties`
- 배지: 없음
- 설명: 자식 UI Entity간의 간격입니다.

<a id="member-int32-totalcount-0016-082a425f"></a>
### `int32 TotalCount`
- 종류: `Properties`
- 배지: 없음
- 설명: GridView에 표시될 자식 UI Entity의 총개수입니다.

<a id="member-boolean-usescroll-0017-6304809b"></a>
### `boolean UseScroll`
- 종류: `Properties`
- 배지: 없음
- 설명: 스크롤 기능 사용 여부를 설정합니다.

<a id="member-verticalscrollbardirection-verticalscrollbardirection-0018-2c47f2f5"></a>
### `VerticalScrollBarDirection VerticalScrollBarDirection`
- 종류: `Properties`
- 배지: 없음
- 설명: 세로 스크롤바의 방향입니다.

<a id="member-boolean-enable-0019-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0020-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0021-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-vector2-getscrollnormalizedposition-0022-a315ad7a"></a>
### `Vector2 GetScrollNormalizedPosition()`
- 종류: `Methods`
- 배지: 없음
- 설명: 스크롤바의 정규화된 위치를 반환합니다.

<a id="member-float-getscrollnormalizedposition-uitransformaxis-axis-0023-f580fbab"></a>
### `float GetScrollNormalizedPosition(UITransformAxis axis)`
- 종류: `Methods`
- 배지: 없음
- 설명: 지정한 방향 스크롤바의 정규화된 위치를 반환합니다.

<a id="member-void-refresh-boolean-resetpos-true-boolean-force-false-0024-36267c24"></a>
### `void Refresh(boolean resetPos = true, boolean force = false)`
- 종류: `Methods`
- 배지: 없음
- 설명: GridView의 자식 UI Entity를 전체 갱신합니다. resetPos가 true라면 갱신 후 스크롤 위치를 초기화합니다.

<a id="member-void-refreshindex-int32-index-0025-2cd6deb7"></a>
### `void RefreshIndex(int32 index)`
- 종류: `Methods`
- 배지: 없음
- 설명: 특정 index의 자식 UI Entity를 갱신합니다. 자식 UI Entity의 index와 UI Entity가 OnRefresh 콜백을 통해 호출됩니다.

<a id="member-void-resetscrollposition-uitransformaxis-axis-0026-1ec45e58"></a>
### `void ResetScrollPosition(UITransformAxis axis)`
- 종류: `Methods`
- 배지: 없음
- 설명: 지정한 축의 스크롤바 위치를 처음 위치인 위쪽으로 이동합니다.

<a id="member-void-setscrollnormalizedposition-uitransformaxis-axis-float-value-0027-1f401cc8"></a>
### `void SetScrollNormalizedPosition(UITransformAxis axis, float value)`
- 종류: `Methods`
- 배지: 없음
- 설명: 지정한 축의 스크롤바 위치를 지정한 정규화된 위치로 이동합니다. 위쪽이 0, 아래쪽이 1입니다.

<a id="member-void-setscrollpositionbyitemindex-int32-index-0028-dbef77e6"></a>
### `void SetScrollPositionByItemIndex(int32 index)`
- 종류: `Methods`
- 배지: 없음
- 설명: 스크롤바 위치를 특정 index의 자식 UI Entity가 보이는 위치로 이동합니다.

<a id="member-boolean-isclient-0029-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0030-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-scrollpositionchangedevent-0031-ae35deca"></a>
### `ScrollPositionChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 스크롤이 가능한 UI Entity에서 스크롤 위치가 변경될 때 발생하는 이벤트입니다. UI Entity에 ScrollLayoutGroupComponent 또는 GridViewComponent가 있어야 이벤트가 발생합니다.

<!-- OFFICIAL_CONTENT_START postId=773 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

규격화된 UI Entity들을 Grid 형태로 표현합니다. 화면에 보이는 UI Entity만 생성하고 재사용합니다. 대량의 Grid를 표현하기에 최적화된 형태입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">CellSize</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자식 UI Entity의 고정 크기입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">FixedCount</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">고정된 행 혹은 열의 개수를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p867--gridviewfixedtype.md>GridViewFixedType</a></span> <span style="font-weight:bold">FixedType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">행을 고정할지 열을 고정할지 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p869--horizontalscrollbardirection.md>HorizontalScrollBarDirection</a></span> <span style="font-weight:bold">HorizontalScrollBarDirection</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">가로 스크롤바의 방향입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">ItemEntity</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자식 UI Entity 생성 시 복제될 원본입니다. ItemEntity로 설정된 엔티티는 disable 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">func&lt;int32, Entity&gt;</span> <span style="font-weight:bold">OnClear</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자식 UI Entity가 사용되지 않을 때 호출되는 콜백입니다. 자식 UI Entity의 인덱스와 UI Entity가 전달됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">func&lt;int32, Entity&gt;</span> <span style="font-weight:bold">OnRefresh</span> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자식 UI Entity가 재사용될 때 호출되는 콜백입니다. 자식 UI Entity 의 인덱스와 UI Entity가 전달됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1016--rectoffset.md>RectOffset</a></span> <span style="font-weight:bold">Padding</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그리드뷰의 상하좌우 여유 공간을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span> <span style="font-weight:bold">ScrollBarBackgroundColor</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바의 배경 색상입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p634--dataref.md>DataRef</a></span> <span style="font-weight:bold">ScrollBarBackgroundImageRUID</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바의 배경 이미지입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span> <span style="font-weight:bold">ScrollBarHandleColor</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바의 핸들 색상입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p634--dataref.md>DataRef</a></span> <span style="font-weight:bold">ScrollBarHandleImageRUID</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바의 핸들 이미지입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ScrollBarThickness</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바 영역의 두께입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p891--scrollbarvisibility.md>ScrollBarVisibility</a></span> <span style="font-weight:bold">ScrollBarVisible</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바의 표시 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Spacing</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자식 UI Entity간의 간격입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">TotalCount</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">GridView에 표시될 자식 UI Entity의 총개수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">UseScroll</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤 기능 사용 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p908--verticalscrollbardirection.md>VerticalScrollBarDirection</a></span> <span style="font-weight:bold">VerticalScrollBarDirection</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">세로 스크롤바의 방향입니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">GetScrollNormalizedPosition</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바의 정규화된 위치를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">GetScrollNormalizedPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p957--uitransformaxis.md>UITransformAxis</a></span></span> <span style="font-weight:normal">axis</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 방향 스크롤바의 정규화된 위치를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Refresh</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">resetPos</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">force</span> = <span style="font-weight:normal">false</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">GridView의 자식 UI Entity를 전체 갱신합니다. resetPos가 true라면 갱신 후 스크롤 위치를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RefreshIndex</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 index의 자식 UI Entity를 갱신합니다. 자식 UI Entity의 index와 UI Entity가 OnRefresh 콜백을 통해 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ResetScrollPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p957--uitransformaxis.md>UITransformAxis</a></span></span> <span style="font-weight:normal">axis</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 축의 스크롤바 위치를 처음 위치인 위쪽으로 이동합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetScrollNormalizedPosition</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p957--uitransformaxis.md>UITransformAxis</a></span></span> <span style="font-weight:normal">axis</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">value</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 축의 스크롤바 위치를 지정한 정규화된 위치로 이동합니다. 위쪽이 0, 아래쪽이 1입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetScrollPositionByItemIndex</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤바 위치를 특정 index의 자식 UI Entity가 보이는 위치로 이동합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1054--scrollpositionchangedevent.md>ScrollPositionChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스크롤이 가능한 UI Entity에서 스크롤 위치가 변경될 때 발생하는 이벤트입니다. UI Entity에 ScrollLayoutGroupComponent 또는 GridViewComponent가 있어야 이벤트가 발생합니다. </td> </tr> </tbody> </table>

# Examples
레이아웃에 따라 엔티티를 정렬하는 예제입니다.

```lua
Property:
[None]
GridViewComponent Inventory = nil
[None]
Entity InventorySlot = nil
  
Method:
[client only]
void OnBeginPlay ()
{
	self.Inventory.ItemEntity = self.InventorySlot
	self.Inventory.OnRefresh = self.OnRefresh
	self.Inventory.OnClear = self.OnClear
	self.Inventory.TotalCount = 10
	self.Inventory:Refresh()
}
 
void OnRefresh (number index, Entity entity)
{
	entity:GetChildByName("Name").TextComponent.Text = tostring(index)
}
 
void OnClear (number index, Entity entity)
{
	entity:GetChildByName("Name").TextComponent.Text = ""
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p476--textcomponent.md>TextComponent</a></span>
* <span style="color:#3167ad"><a href=../lua/p917--global.md>global</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=773 -->
