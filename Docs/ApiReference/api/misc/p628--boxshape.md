---
id: 628
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/BoxShape"
content_sha256: 00d2cb64e50f7c109d0a428ebb162738697ced654b0e7b07ab98185cb775c9ed
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# BoxShape

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `BoxShape`
- 분류: `Misc / BoxShape`
- 페이지 ID: `628`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 상속 출처: `Shape`
- 섹션별 멤버: `Properties` 3, `Constructors` 2
- 배지: `Deprecated` 1

## 소스

[원본 API JSON](../../_source/api/p628.json) · [원본 content](../../_source/pages/p628.md) · [원본 info](../../_source/info/p628.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/BoxShape)

## 멤버 빠른 찾기

<a id="member-float-angle-0001-f47117b1"></a>
### `float Angle`
- 종류: `Properties`
- 배지: 없음
- 설명: 회전된 각도입니다.

<a id="member-vector2-size-0002-939d7d15"></a>
### `Vector2 Size`
- 종류: `Properties`
- 배지: 없음
- 설명: 직사각형의 폭과 높이입니다.

<a id="member-vector2-position-0003-5d5fc9d6"></a>
### `Vector2 Position`
- 종류: `Properties` · 상속: `Shape`
- 배지: 없음
- 설명: 모양의 월드 좌표상 위치입니다.

<a id="member-boxshape-vector2-size-float-angle-0004-66fe8e08"></a>
### `BoxShape(Vector2 size, float angle)`
- 종류: `Constructors`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 생성자입니다.

<a id="member-boxshape-vector2-position-vector2-size-float-angle-0005-f83509cd"></a>
### `BoxShape(Vector2 position, Vector2 size, float angle)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 BoxShape를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=628 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

충돌과 관련된 기능에 활용할 수 있는 직사각형 모양을 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Angle</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">회전된 각도입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Size</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">직사각형의 폭과 높이입니다. </td> </tr> </tbody> </table>

##### inherited from Shape:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Position</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">모양의 월드 좌표상 위치입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">BoxShape</span>(<span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">angle</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 생성자입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">BoxShape</span>(<span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">angle</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 BoxShape를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=628 -->
