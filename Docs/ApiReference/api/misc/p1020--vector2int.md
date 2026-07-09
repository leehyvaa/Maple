---
id: 1020
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Vector2Int"
content_sha256: de01e4478d2ba0318dc0cf5887680e523d54087e9d4a9eb56fc9b9b317ad9628
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 32
html_tables: 32
type_badges: []
full_official_content: true
---

# Vector2Int

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Vector2Int`
- 분류: `Misc / Vector2Int`
- 페이지 ID: `1020`
- 멤버 행: `32`
- 원문 HTML 표: `32`
- 섹션별 멤버: `Properties` 8, `Constructors` 1, `Methods` 13, `Operators` 10
- 배지: `Static` 22, `ReadOnly` 6, `HideFromInspector` 6

## 소스

[원본 API JSON](../../_source/api/p1020.json) · [원본 content](../../_source/pages/p1020.md) · [원본 info](../../_source/info/p1020.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Vector2Int)

## 멤버 빠른 찾기

<a id="member-int32-x-0001-ea1a4d8c"></a>
### `int32 x`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 x축 원소입니다.

<a id="member-int32-y-0002-810a3af8"></a>
### `int32 y`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 x축 원소입니다.

<a id="member-vector2int-down-0003-37c31da3"></a>
### `Vector2Int down`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2Int(0, -1)를 간단히 사용할 수 있습니다.

<a id="member-vector2int-left-0004-93db4223"></a>
### `Vector2Int left`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2Int(-1, 0)를 간단히 사용할 수 있습니다.

<a id="member-vector2int-one-0005-29efbc2c"></a>
### `Vector2Int one`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2Int(1, 1)를 간단히 사용할 수 있습니다.

<a id="member-vector2int-right-0006-76e512b9"></a>
### `Vector2Int right`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2Int(1, 0)를 간단히 사용할 수 있습니다.

<a id="member-vector2int-up-0007-81494c5b"></a>
### `Vector2Int up`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2Int(0, 1)를 간단히 사용할 수 있습니다.

<a id="member-vector2int-zero-0008-7885ec35"></a>
### `Vector2Int zero`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2Int(0, 0)를 간단히 사용할 수 있습니다.

<a id="member-vector2int-int32-x-int32-y-0009-9a44f2e4"></a>
### `Vector2Int(int32 x, int32 y)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 Vector2Int를 초기화합니다.

<a id="member-float-angle-vector2int-b-0010-18ee5f00"></a>
### `float Angle(Vector2Int b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-vector2int-clone-0011-489bd572"></a>
### `Vector2Int Clone()`
- 종류: `Methods`
- 배지: 없음
- 설명: 복사본을 생성합니다.

<a id="member-float-distance-vector2int-b-0012-7fe28cac"></a>
### `float Distance(Vector2Int b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-float-magnitude-0013-806b29c4"></a>
### `float Magnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터의 크기를 구합니다.

<a id="member-float-signedangle-vector2int-to-0014-1d7f7919"></a>
### `float SignedAngle(Vector2Int to)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다.

<a id="member-float-sqrmagnitude-0015-161dbb56"></a>
### `float SqrMagnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-vector2-tovector2-0016-b90b80fd"></a>
### `Vector2 ToVector2()`
- 종류: `Methods`
- 배지: 없음
- 설명: x, y를 원소로 갖는 Vector2 객체를 생성해 반환합니다.

<a id="member-float-angle-vector2int-a-vector2int-b-0017-5bb8bbe1"></a>
### `float Angle(Vector2Int a, Vector2Int b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-float-distance-vector2int-a-vector2int-b-0018-437042a4"></a>
### `float Distance(Vector2Int a, Vector2Int b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-float-magnitude-vector2int-a-0019-e8dbbd5a"></a>
### `float Magnitude(Vector2Int a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터의 크기를 구합니다.

<a id="member-float-signedangle-vector2int-from-vector2int-to-0020-15b42687"></a>
### `float SignedAngle(Vector2Int from, Vector2Int to)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다.

<a id="member-float-sqrmagnitude-vector2int-a-0021-f77192e2"></a>
### `float SqrMagnitude(Vector2Int a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-vector2-tovector2-vector2int-a-0022-08086784"></a>
### `Vector2 ToVector2(Vector2Int a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: x, y를 원소로 갖는 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2int-addition-vector2int-left-vector2int-right-0023-f66b4837"></a>
### `Vector2Int Addition(Vector2Int left, Vector2Int right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: x, y를 원소로 갖는 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2int-division-vector2int-left-int32-right-0024-fce19688"></a>
### `Vector2Int Division(Vector2Int left, int32 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수로 나눈 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector2int-division-vector2int-left-vector2int-right-0025-4558b857"></a>
### `Vector2Int Division(Vector2Int left, Vector2Int right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 같은 요소끼리 나눈 값으로 Vector2Int 객체를 생성해 반환합니다. 연산 결과는 Vector2Int(left.x / right.x, left.y / right.y)입니다.

<a id="member-boolean-equality-vector2int-left-vector2int-right-0026-1a766f97"></a>
### `boolean Equality(Vector2Int left, Vector2Int right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다.

<a id="member-boolean-inequality-vector2int-left-vector2int-right-0027-eb06cf1d"></a>
### `boolean Inequality(Vector2Int left, Vector2Int right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다.

<a id="member-vector2int-multiply-int32-left-vector2int-right-0028-630f0029"></a>
### `Vector2Int Multiply(int32 left, Vector2Int right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector2int-multiply-vector2int-left-int32-right-0029-4ab94e98"></a>
### `Vector2Int Multiply(Vector2Int left, int32 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector2int-multiply-vector2int-left-vector2int-right-0030-7036a14d"></a>
### `Vector2Int Multiply(Vector2Int left, Vector2Int right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 같은 요소끼리 곱한 값으로 Vector2Int 객체를 생성해 반환합니다. 연산 결과는 Vector2Int(left.x * right.x, left.y * right.y)입니다.

<a id="member-vector2int-subtraction-vector2int-left-vector2int-right-0031-dbd75e27"></a>
### `Vector2Int Subtraction(Vector2Int left, Vector2Int right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터를 뺀 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector2int-unarynegation-vector2int-value-0032-e4dfb1c1"></a>
### `Vector2Int UnaryNegation(Vector2Int value)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 역벡터를 나타내는 Vector2Int 객체를 생성해 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1020 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

2차원 정수형 벡터입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">x</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 x축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">y</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 x축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2Int</span> <span style="font-weight:bold">down</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"> Vector2Int(0, -1)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2Int</span> <span style="font-weight:bold">left</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2Int(-1, 0)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2Int</span> <span style="font-weight:bold">one</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2Int(1, 1)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2Int</span> <span style="font-weight:bold">right</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"> Vector2Int(1, 0)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2Int</span> <span style="font-weight:bold">up</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2Int(0, 1)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2Int</span> <span style="font-weight:bold">zero</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2Int(0, 0)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">Vector2Int</span>(<span style="color:#3167ad">int32</span> <span style="font-weight:normal">x</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">y</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 Vector2Int를 초기화합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Clone</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">복사본을 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Magnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SignedAngle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">to</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SqrMagnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">ToVector2</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">x, y를 원소로 갖는 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Magnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SignedAngle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">to</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SqrMagnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:bold">ToVector2</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">x, y를 원소로 갖는 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>

# Operators
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Addition</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">x, y를 원소로 갖는 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Division</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수로 나눈 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Division</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 요소끼리 나눈 값으로 Vector2Int 객체를 생성해 반환합니다. 연산 결과는 Vector2Int(left.x / right.x, left.y / right.y)입니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Equality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Inequality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 요소끼리 곱한 값으로 Vector2Int 객체를 생성해 반환합니다. 연산 결과는 Vector2Int(left.x * right.x, left.y * right.y)입니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">Subtraction</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 뺀 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:bold">UnaryNegation</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2Int</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">역벡터를 나타내는 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1020 -->
