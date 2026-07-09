---
id: 631
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CollisionSimulator"
content_sha256: 73c11d7566fe5ac2124c9c588058b25207ca74a0f37200b6c67fcfa8ffa14d79
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 29
html_tables: 29
type_badges: []
full_official_content: true
---

# CollisionSimulator

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `CollisionSimulator`
- 분류: `Misc / CollisionSimulator`
- 페이지 ID: `631`
- 멤버 행: `29`
- 원문 HTML 표: `29`
- 섹션별 멤버: `Methods` 29

## 소스

[원본 API JSON](../../_source/api/p631.json) · [원본 content](../../_source/pages/p631.md) · [원본 info](../../_source/info/p631.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CollisionSimulator)

## 멤버 빠른 찾기

<a id="member-component-overlap-collisiongroup-collisiongroup-shape-shape-0001-f7682a23"></a>
### `Component Overlap(CollisionGroup collisionGroup, Shape shape)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-component-overlap-string-collisiongroupname-shape-shape-0002-dff1fdba"></a>
### `Component Overlap(string collisionGroupName, Shape shape)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-component-overlap-table-groups-shape-shape-0003-d199ed11"></a>
### `Component Overlap(table groups, Shape shape)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 첫 번째 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소로 이루어진 순차 테이블입니다.

<a id="member-table-component-overlapall-collisiongroup-collisiongroup-shape-shape-0004-196101fc"></a>
### `table<Component> OverlapAll(CollisionGroup collisionGroup, Shape shape)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 모든 컴포넌트를 찾아 반환합니다.

<a id="member-table-component-overlapall-string-collisiongroupname-shape-shape-0005-f5b89e63"></a>
### `table<Component> OverlapAll(string collisionGroupName, Shape shape)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 모든 컴포넌트를 찾아 반환합니다.

<a id="member-table-component-overlapall-table-groups-shape-shape-0006-6155c87b"></a>
### `table<Component> OverlapAll(table groups, Shape shape)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 모든 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다.

<a id="member-int32-overlapallfast-collisiongroup-collisiongroup-shape-shape-table-outputlist-0007-a93b7422"></a>
### `int32 OverlapAllFast(CollisionGroup collisionGroup, Shape shape, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다.

<a id="member-int32-overlapallfast-string-collisiongroupname-shape-shape-table-outputlist-0008-75f4434c"></a>
### `int32 OverlapAllFast(string collisionGroupName, Shape shape, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다.

<a id="member-int32-overlapallfast-table-groups-shape-shape-table-outputlist-0009-100bb60a"></a>
### `int32 OverlapAllFast(table groups, Shape shape, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 모양과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다.

<a id="member-component-overlapbox-string-collisiongroupname-vector2-position-vector2-size-flo-0010-8287a628"></a>
### `Component OverlapBox(string collisionGroupName, Vector2 position, Vector2 size, float angle)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 직사각형 충돌체와 겹치는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-table-component-overlapboxall-string-collisiongroupname-vector2-position-vector2-0011-5b31675d"></a>
### `table<Component> OverlapBoxAll(string collisionGroupName, Vector2 position, Vector2 size, float angle)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 직사각형 충돌체와 겹치는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-int32-overlapboxallfast-string-collisiongroupname-vector2-position-vector2-size--0012-6df248d1"></a>
### `int32 OverlapBoxAllFast(string collisionGroupName, Vector2 position, Vector2 size, float angle, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 직사각형 충돌체와 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다.

<a id="member-component-overlapcircle-string-collisiongroupname-vector2-position-float-radius-0013-6e472058"></a>
### `Component OverlapCircle(string collisionGroupName, Vector2 position, float radius)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 원형 충돌체와 겹치는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-table-component-overlapcircleall-string-collisiongroupname-vector2-position-floa-0014-7426ce9b"></a>
### `table<Component> OverlapCircleAll(string collisionGroupName, Vector2 position, float radius)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 원형 충돌체와 겹치는 모든 컴포넌트를 찾아 반환합니다.

<a id="member-int32-overlapcircleallfast-string-collisiongroupname-vector2-position-float-radi-0015-2da98eba"></a>
### `int32 OverlapCircleAllFast(string collisionGroupName, Vector2 position, float radius, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 원형 충돌체와 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다.

<a id="member-table-component-overlaplineall-string-collisiongroupname-vector2-point1-vector2--0016-4869f183"></a>
### `table<Component> OverlapLineAll(string collisionGroupName, Vector2 point1, Vector2 point2)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 선과 겹치는 모든 컴포넌트를 찾아 반환합니다.

<a id="member-int32-overlaplineallfast-string-collisiongroupname-vector2-point1-vector2-point2-0017-d62a452d"></a>
### `int32 OverlapLineAllFast(string collisionGroupName, Vector2 point1, Vector2 point2, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 선과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다.

<a id="member-component-overlappoint-collisiongroup-collisiongroup-vector2-point-0018-a3f4a4fe"></a>
### `Component OverlapPoint(CollisionGroup collisionGroup, Vector2 point)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-component-overlappoint-string-collisiongroupname-vector2-point-0019-0f9a4113"></a>
### `Component OverlapPoint(string collisionGroupName, Vector2 point)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-component-overlappoint-table-groups-vector2-point-0020-15638058"></a>
### `Component OverlapPoint(table groups, Vector2 point)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 첫 번째 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다.

<a id="member-table-component-overlappointall-collisiongroup-collisiongroup-vector2-point-0021-2b3f9c87"></a>
### `table<Component> OverlapPointAll(CollisionGroup collisionGroup, Vector2 point)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 모든 컴포넌트를 찾아 반환합니다.

<a id="member-table-component-overlappointall-string-collisiongroupname-vector2-point-0022-be644b86"></a>
### `table<Component> OverlapPointAll(string collisionGroupName, Vector2 point)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 모든 컴포넌트를 찾아 반환합니다.

<a id="member-table-component-overlappointall-table-groups-vector2-point-0023-b678ad58"></a>
### `table<Component> OverlapPointAll(table groups, Vector2 point)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 모든 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다.

<a id="member-int32-overlappointallfast-collisiongroup-collisiongroup-vector2-point-table-outp-0024-f004232c"></a>
### `int32 OverlapPointAllFast(CollisionGroup collisionGroup, Vector2 point, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다.

<a id="member-int32-overlappointallfast-string-collisiongroupname-vector2-point-table-outputli-0025-e9b8a9db"></a>
### `int32 OverlapPointAllFast(string collisionGroupName, Vector2 point, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다.

<a id="member-int32-overlappointallfast-table-groups-vector2-point-table-outputlist-0026-48225857"></a>
### `int32 OverlapPointAllFast(table groups, Vector2 point, table outputList)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 점을 포함하는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다.

<a id="member-component-raycast-collisiongroup-collisiongroup-vector2-origin-vector2-direction-0027-9d934b81"></a>
### `Component Raycast(CollisionGroup collisionGroup, Vector2 origin, Vector2 direction, float distance = 3.4028235E+38)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-component-raycast-string-collisiongroupname-vector2-origin-vector2-direction-flo-0028-0c45bd8d"></a>
### `Component Raycast(string collisionGroupName, Vector2 origin, Vector2 direction, float distance = 3.4028235E+38)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-component-raycast-table-groups-vector2-origin-vector2-direction-float-distance-3-0029-300dff79"></a>
### `Component Raycast(table groups, Vector2 origin, Vector2 direction, float distance = 3.4028235E+38)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫 번째 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다.

<!-- OFFICIAL_CONTENT_START postId=631 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

여러가지 충돌 검사 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">Overlap</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">Overlap</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">Overlap</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">groups</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 첫 번째 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소로 이루어진 순차 테이블입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 모든 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 모든 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">groups</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 모든 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">groups</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 모양과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">OverlapBox</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">angle</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 직사각형 충돌체와 겹치는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapBoxAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">angle</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 직사각형 충돌체와 겹치는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapBoxAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">angle</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 직사각형 충돌체와 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">OverlapCircle</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">radius</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 원형 충돌체와 겹치는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapCircleAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">radius</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 원형 충돌체와 겹치는 모든 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapCircleAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">radius</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 원형 충돌체와 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapLineAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point1</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point2</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 선과 겹치는 모든 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapLineAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point1</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point2</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 선과 겹치는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">OverlapPoint</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">OverlapPoint</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">OverlapPoint</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">groups</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 첫 번째 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapPointAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 모든 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapPointAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 모든 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">OverlapPointAll</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">groups</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 모든 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapPointAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapPointAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">OverlapPointAllFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">groups</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">point</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">outputList</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 점을 포함하는 모든 컴포넌트를 찾고, 그 결과를 outputList에 삽입합니다. 결과의 개수를 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">Raycast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">direction</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">distance</span> = <span style="font-weight:normal">3.4028235E+38</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">Raycast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">collisionGroupName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">direction</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">distance</span> = <span style="font-weight:normal">3.4028235E+38</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">Raycast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">groups</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">direction</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">distance</span> = <span style="font-weight:normal">3.4028235E+38</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 위치에서 direction 방향으로 distance 만큼 이동하는 광선을 쏘고, 이 광선과 충돌하는 첫 번째 컴포넌트를 찾아 반환합니다. groups는 CollisionGroups의 요소들로 이루어진 순차 테이블입니다. </td> </tr> </tbody> </table>

# Examples

#### OverlapAll

`TriggerComponent`를 가진 주변 Entity를 파괴하는 예제입니다. `TriggerComponent`의 `CollisionGroup`은 기본적으로 `TriggerBox`입니다.

```lua
Method:
[server only]
void OnUpdate (number delta)
{
	local position = self.Entity.TransformComponent.WorldPosition:ToVector2()
	local circleShape = CircleShape(position, 3)
	local simulator = _CollisionService:GetSimulator(self.Entity)
	 
	-- 반경 3 이내에 TriggerComponent를 가진 엔티티를 감지합니다.
	local overlaps = simulator:OverlapAll(CollisionGroups.TriggerBox, circleShape)
	 
	for i, component in pairs(overlaps) do
		if component.EnableInHierarchy == false then
			continue
		end
		 
		if component.Entity ~= self.Entity then
			component.Entity:Destroy()
		end
	end
}
```

#### OverlapAllFast
주변의 `TriggerComponent`를 가진 엔티티를 파괴하는 예제입니다. `OverlapAllFast()` 함수를 사용하면 테이블을 재사용할 수 있습니다.

```lua
Property:
[None]
any CircleShape = nil
[None]
table Overlaps = {}

Method:
[server only]
void OnBeginPlay ()
{
	self.CircleShape = CircleShape(Vector2.zero, 3)
	self.Overlaps = {}
}

[server only]
void OnUpdate (number delta)
{
	local position = self.Entity.TransformComponent.WorldPosition:ToVector2()
	self.CircleShape.Position = position
	local simulator = _CollisionService:GetSimulator(self.Entity)
	 
	simulator:OverlapAllFast(CollisionGroups.TriggerBox, self.CircleShape, self.Overlaps)
	 
	for i, component in pairs(self.Overlaps) do
		if component.Entity ~= self.Entity then
			component.Entity:Destroy()
		end
	end
}
```

#### RayCast
화면을 터치하면 엔티티 중심에서 터치한 곳까지 `Raycast()`를 수행하고, 감지한 엔티티를 파괴하는 예제입니다.

```lua
Method:
[server]
void RaycastAndDestroyEntity (Vector3 endPoint)
{
	local startPoint = self.Entity.TransformComponent.WorldPosition
	local diff = endPoint - startPoint
	local distance = diff:Magnitude()
	local direction = diff:Normalize():ToVector2()
	local origin = startPoint:ToVector2()
	 
	local simulator = _CollisionService:GetSimulator(self.Entity)
	-- 엔티티의 CollisionGroup이 TriggerBox면 자기 자신이 감지될 수 있습니다.
	-- 플레이에 앞서 CollisionGroup을 적절하게 세팅해야 합니다.
	local component = simulator:Raycast(CollisionGroups.TriggerBox, origin, direction, distance)
	 
	if component == nil then
		return
	end
	 
	if component.Entity ~= self.Entity then
		component.Entity:Destroy()
	end
}

Event Handler:
[service: InputService]
HandleScreenTouchEvent (ScreenTouchEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	
	-- Parameters
	local TouchId = event.TouchId
	local TouchPoint = event.TouchPoint
	---------------------------------------------------------
	 
	local endPoint = _UILogic:ScreenToWorldPosition(TouchPoint):ToVector3()
	self:RaycastAndDestroyEntity(endPoint)
}

```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../events/p410--screentouchevent.md>ScreenTouchEvent</a></span>
* <span style="color:#3167ad"><a href=p629--circleshape.md>CircleShape</a></span>
* <span style="color:#3167ad"><a href=p797--collisiongroup.md>CollisionGroup</a></span>
* <span style="color:#3167ad"><a href=p320--entity.md>Entity</a></span>
* <span style="color:#3167ad"><a href=../services/p297--collisionservice.md>CollisionService</a></span>
* <span style="color:#3167ad"><a href=../services/p306--inputservice.md>InputService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=631 -->
