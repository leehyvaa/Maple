---
id: 1015
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Quaternion"
content_sha256: f561a7a182c4e4dcd016affcb6bcb32601ebe7ec288485c4f3c299bf79c9d8a3
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 17
html_tables: 17
type_badges: []
full_official_content: true
---

# Quaternion

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Quaternion`
- 분류: `Misc / Quaternion`
- 페이지 ID: `1015`
- 멤버 행: `17`
- 원문 HTML 표: `17`
- 섹션별 멤버: `Properties` 4, `Constructors` 1, `Methods` 8, `Operators` 4
- 배지: `Static` 8

## 소스

[원본 API JSON](../../_source/api/p1015.json) · [원본 content](../../_source/pages/p1015.md) · [원본 info](../../_source/info/p1015.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Quaternion)

## 멤버 빠른 찾기

<a id="member-float-w-0001-fdef5081"></a>
### `float w`
- 종류: `Properties`
- 배지: 없음
- 설명: 쿼터니언의 w 원소입니다.

<a id="member-float-x-0002-b8c57684"></a>
### `float x`
- 종류: `Properties`
- 배지: 없음
- 설명: 쿼터니언의 x 원소입니다.

<a id="member-float-y-0003-6926075f"></a>
### `float y`
- 종류: `Properties`
- 배지: 없음
- 설명: 쿼터니언의 y 원소입니다.

<a id="member-float-z-0004-4786919c"></a>
### `float z`
- 종류: `Properties`
- 배지: 없음
- 설명: 쿼터니언의 z 원소입니다.

<a id="member-quaternion-float-x-float-y-float-z-float-w-0005-ab48f79c"></a>
### `Quaternion(float x, float y, float z, float w)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 Quaternion을 초기화합니다.

<a id="member-float-angle-quaternion-b-0006-3ee7dd7b"></a>
### `float Angle(Quaternion b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 쿼터니언 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-quaternion-clone-0007-7621635f"></a>
### `Quaternion Clone()`
- 종류: `Methods`
- 배지: 없음
- 설명: 복사본을 생성합니다.

<a id="member-float-dot-quaternion-b-0008-7bc78e75"></a>
### `float Dot(Quaternion b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 쿼터니언의 내적을 구합니다.

<a id="member-quaternion-normalize-0009-051f1910"></a>
### `Quaternion Normalize()`
- 종류: `Methods`
- 배지: 없음
- 설명: 크기가 1이 되도록 정규화한 Quaternion 객체를 생성해 반환합니다.

<a id="member-float-angle-quaternion-a-quaternion-b-0010-85d6dfb5"></a>
### `float Angle(Quaternion a, Quaternion b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 쿼터니언 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-float-dot-quaternion-a-quaternion-b-0011-b676dfe2"></a>
### `float Dot(Quaternion a, Quaternion b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 쿼터니언의 내적을 구합니다.

<a id="member-quaternion-euler-vector3-euler-0012-b3bfb93e"></a>
### `Quaternion Euler(Vector3 euler)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 오일러 각을 쿼터니언으로 변환한 Quaternion 객체를 생성해 반환합니다.

<a id="member-quaternion-normalize-quaternion-q-0013-d6a97921"></a>
### `Quaternion Normalize(Quaternion q)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 크기가 1이 되도록 정규화한 Quaternion 객체를 생성해 반환합니다.

<a id="member-boolean-equality-quaternion-left-quaternion-right-0014-39a2cb20"></a>
### `boolean Equality(Quaternion left, Quaternion right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 쿼터니언이 같은 회전을 나타내는지 확인합니다. 같은 회전을 나타내면 true, 그렇지 않으면 false를 반환합니다. 정확한 비교를 위해서는 두 쿼터니언이 정규화된 상태여야 합니다.

<a id="member-boolean-inequality-quaternion-left-quaternion-right-0015-bd98c388"></a>
### `boolean Inequality(Quaternion left, Quaternion right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 쿼터니언이 다른 회전을 나타내는지 확인합니다. 같은 회전을 나타내면 false, 그렇지 않으면 true를 반환합니다. 정확한 비교를 위해서는 두 쿼터니언이 정규화된 상태여야 합니다.

<a id="member-quaternion-multiply-quaternion-left-quaternion-right-0016-ea3aa93a"></a>
### `Quaternion Multiply(Quaternion left, Quaternion right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 쿼터니언을 곱한 Quaternion 객체를 생성해 반환합니다.

<a id="member-vector3-multiply-quaternion-left-vector3-right-0017-d1d2fcc3"></a>
### `Vector3 Multiply(Quaternion left, Vector3 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 회전시킨 Vector3 객체를 생성해 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1015 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

회전을 표현하는 사원수(쿼터니언)입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">w</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">쿼터니언의 w 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">x</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">쿼터니언의 x 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">y</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">쿼터니언의 y 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">z</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">쿼터니언의 z 원소입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">Quaternion</span>(<span style="color:#3167ad">float</span> <span style="font-weight:normal">x</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">y</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">z</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">w</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 Quaternion을 초기화합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 쿼터니언 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:bold">Clone</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">복사본을 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 쿼터니언의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:bold">Normalize</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">크기가 1이 되도록 정규화한 Quaternion 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 쿼터니언 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 쿼터니언의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:bold">Euler</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">euler</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">오일러 각을 쿼터니언으로 변환한 Quaternion 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:bold">Normalize</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">q</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">크기가 1이 되도록 정규화한 Quaternion 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>

# Operators
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Equality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 쿼터니언이 같은 회전을 나타내는지 확인합니다. 같은 회전을 나타내면 true, 그렇지 않으면 false를 반환합니다. 정확한 비교를 위해서는 두 쿼터니언이 정규화된 상태여야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Inequality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 쿼터니언이 다른 회전을 나타내는지 확인합니다. 같은 회전을 나타내면 false, 그렇지 않으면 true를 반환합니다. 정확한 비교를 위해서는 두 쿼터니언이 정규화된 상태여야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 쿼터니언을 곱한 Quaternion 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">Quaternion</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 회전시킨 Vector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1015 -->
