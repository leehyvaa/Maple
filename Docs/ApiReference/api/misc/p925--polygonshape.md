---
id: 925
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PolygonShape"
content_sha256: 36a51790af59f6da7d930187d52d60016e75aa927fbeec018521542a8aca9238
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# PolygonShape

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PolygonShape`
- 분류: `Misc / PolygonShape`
- 페이지 ID: `925`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 상속 출처: `Shape`
- 섹션별 멤버: `Properties` 3, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p925.json) · [원본 content](../../_source/pages/p925.md) · [원본 info](../../_source/info/p925.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PolygonShape)

## 멤버 빠른 찾기

<a id="member-float-angle-0001-f47117b1"></a>
### `float Angle`
- 종류: `Properties`
- 배지: 없음
- 설명: 회전된 각도입니다.

<a id="member-list-vector2-points-0002-9f539a88"></a>
### `List<Vector2> Points`
- 종류: `Properties`
- 배지: 없음
- 설명: 다각형을 이루는 점들의 월드 좌표상 위치입니다.

<a id="member-vector2-position-0003-5d5fc9d6"></a>
### `Vector2 Position`
- 종류: `Properties` · 상속: `Shape`
- 배지: 없음
- 설명: 모양의 월드 좌표상 위치입니다.

<a id="member-polygonshape-vector2-position-list-vector2-points-float-angle-0004-37e5d1ff"></a>
### `PolygonShape(Vector2 position, List<Vector2> points, float angle)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 PolygonShape를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=925 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

충돌 관련 기능에 활용하는 다각형 모양을 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Angle</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">회전된 각도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;Vector2&gt;</a></span> <span style="font-weight:bold">Points</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다각형을 이루는 점들의 월드 좌표상 위치입니다. </td> </tr> </tbody> </table>

##### inherited from Shape:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Position</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">모양의 월드 좌표상 위치입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">PolygonShape</span>(<span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad">List&lt;Vector2&gt;</span> <span style="font-weight:normal">points</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">angle</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 PolygonShape를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=925 -->
