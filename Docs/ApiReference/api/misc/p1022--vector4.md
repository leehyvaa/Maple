---
id: 1022
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Vector4"
content_sha256: 535381cb9d1c83a652eaa7dc9d099bf3091d064ca80dee09f81064914c9d9a75
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 34
html_tables: 34
type_badges: []
full_official_content: true
---

# Vector4

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Vector4`
- 분류: `Misc / Vector4`
- 페이지 ID: `1022`
- 멤버 행: `34`
- 원문 HTML 표: `34`
- 섹션별 멤버: `Properties` 8, `Constructors` 1, `Methods` 17, `Operators` 8
- 배지: `Static` 20, `ReadOnly` 4, `HideFromInspector` 4

## 소스

[원본 API JSON](../../_source/api/p1022.json) · [원본 content](../../_source/pages/p1022.md) · [원본 info](../../_source/info/p1022.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Vector4)

## 멤버 빠른 찾기

<a id="member-float-w-0001-fdef5081"></a>
### `float w`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 w축 원소입니다.

<a id="member-float-x-0002-b8c57684"></a>
### `float x`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 x축 원소입니다.

<a id="member-float-y-0003-6926075f"></a>
### `float y`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 y축 원소입니다.

<a id="member-float-z-0004-4786919c"></a>
### `float z`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 z축 원소입니다.

<a id="member-vector4-negativeinfinity-0005-5cd60c71"></a>
### `Vector4 negativeInfinity`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector4(-inf, -inf, -inf, -inf)를 간단히 사용할 수 있습니다.

<a id="member-vector4-one-0006-91918418"></a>
### `Vector4 one`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector4(1, 1, 1, 1)을 간단히 사용할 수 있습니다.

<a id="member-vector4-positiveinfinity-0007-d7aebc1b"></a>
### `Vector4 positiveInfinity`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector4(inf, inf, inf, inf)를 간단히 사용할 수 있습니다.

<a id="member-vector4-zero-0008-a4f5c089"></a>
### `Vector4 zero`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector4(0, 0, 0, 0)을 간단히 사용할 수 있습니다.

<a id="member-vector4-float-x-float-y-float-z-float-w-0009-44d87341"></a>
### `Vector4(float x, float y, float z, float w)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 Vector4를 초기화합니다.

<a id="member-vector4-clone-0010-2d85f9c3"></a>
### `Vector4 Clone()`
- 종류: `Methods`
- 배지: 없음
- 설명: 복사본을 생성합니다.

<a id="member-float-distance-vector4-b-0011-5050384a"></a>
### `float Distance(Vector4 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-float-dot-vector4-b-0012-4c8b632d"></a>
### `float Dot(Vector4 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터의 내적을 구합니다.

<a id="member-vector4-lerp-vector4-b-float-t-0013-aeec50d1"></a>
### `Vector4 Lerp(Vector4 b, float t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-vector4-lerpunclamped-vector4-b-float-t-0014-d4ade20f"></a>
### `Vector4 LerpUnclamped(Vector4 b, float t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다.

<a id="member-float-magnitude-0015-806b29c4"></a>
### `float Magnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터의 크기를 구합니다.

<a id="member-vector4-normalize-0016-4114da74"></a>
### `Vector4 Normalize()`
- 종류: `Methods`
- 배지: 없음
- 설명: 방향이 같고 크기가 1인 Vector4 객체를 생성해 반환합니다.

<a id="member-vector4-project-vector4-b-0017-d5b663c7"></a>
### `Vector4 Project(Vector4 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터를 b에 사영한 Vector4 객체를 생성해 반환합니다.

<a id="member-float-sqrmagnitude-0018-161dbb56"></a>
### `float SqrMagnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-float-distance-vector4-a-vector4-b-0019-29b9c1e6"></a>
### `float Distance(Vector4 a, Vector4 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-float-dot-vector4-a-vector4-b-0020-aaa0b173"></a>
### `float Dot(Vector4 a, Vector4 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터의 내적을 구합니다.

<a id="member-vector4-lerp-vector4-a-vector4-b-float-t-0021-e8c02567"></a>
### `Vector4 Lerp(Vector4 a, Vector4 b, float t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-vector4-lerpunclamped-vector4-a-vector4-b-float-t-0022-fb00039e"></a>
### `Vector4 LerpUnclamped(Vector4 a, Vector4 b, float t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다.

<a id="member-float-magnitude-vector4-a-0023-5930bc4e"></a>
### `float Magnitude(Vector4 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터의 크기를 구합니다.

<a id="member-vector4-normalize-vector4-a-0024-5481c86c"></a>
### `Vector4 Normalize(Vector4 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 방향이 같고 크기가 1인 Vector4 객체를 생성해 반환합니다.

<a id="member-vector4-project-vector4-a-vector4-b-0025-43270036"></a>
### `Vector4 Project(Vector4 a, Vector4 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: a를 b에 사영한 Vector4 객체를 생성해 반환합니다.

<a id="member-float-sqrmagnitude-vector4-a-0026-615b4480"></a>
### `float SqrMagnitude(Vector4 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-vector4-addition-vector4-left-vector4-right-0027-6ee7d399"></a>
### `Vector4 Addition(Vector4 left, Vector4 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터를 더한 Vector4 객체를 생성해 반환합니다.

<a id="member-vector4-division-vector4-left-float-right-0028-7db63bea"></a>
### `Vector4 Division(Vector4 left, float right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수로 나눈 Vector4 객체를 생성해 반환합니다.

<a id="member-boolean-equality-vector4-left-vector4-right-0029-2dfdeaf5"></a>
### `boolean Equality(Vector4 left, Vector4 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다.

<a id="member-boolean-inequality-vector4-left-vector4-right-0030-a3e16c0a"></a>
### `boolean Inequality(Vector4 left, Vector4 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다.

<a id="member-vector4-multiply-float-left-vector4-right-0031-7d06e461"></a>
### `Vector4 Multiply(float left, Vector4 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 Vector4 객체를 생성해 반환합니다.

<a id="member-vector4-multiply-vector4-left-float-right-0032-6e84b4fc"></a>
### `Vector4 Multiply(Vector4 left, float right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 Vector4 객체를 생성해 반환합니다.

<a id="member-vector4-subtraction-vector4-left-vector4-right-0033-416eda52"></a>
### `Vector4 Subtraction(Vector4 left, Vector4 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터를 뺀 Vector4 객체를 생성해 반환합니다.

<a id="member-vector4-unarynegation-vector4-value-0034-fabc30e7"></a>
### `Vector4 UnaryNegation(Vector4 value)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 역벡터를 나타내는 Vector4 객체를 생성해 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1022 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

4차원 벡터입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">w</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 w축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">x</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 x축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">y</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 y축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">z</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 z축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector4</span> <span style="font-weight:bold">negativeInfinity</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector4(-inf, -inf, -inf, -inf)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector4</span> <span style="font-weight:bold">one</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector4(1, 1, 1, 1)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector4</span> <span style="font-weight:bold">positiveInfinity</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector4(inf, inf, inf, inf)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector4</span> <span style="font-weight:bold">zero</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector4(0, 0, 0, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">Vector4</span>(<span style="color:#3167ad">float</span> <span style="font-weight:normal">x</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">y</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">z</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">w</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 Vector4를 초기화합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Clone</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">복사본을 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Lerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">LerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Magnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Normalize</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방향이 같고 크기가 1인 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Project</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 b에 사영한 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SqrMagnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Lerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">LerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Magnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Normalize</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방향이 같고 크기가 1인 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Project</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">a를 b에 사영한 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SqrMagnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>

# Operators
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Addition</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 더한 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Division</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수로 나눈 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Equality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Inequality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">Subtraction</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 뺀 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:bold">UnaryNegation</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector4</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">역벡터를 나타내는 Vector4 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1022 -->
