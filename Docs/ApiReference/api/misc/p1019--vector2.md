---
id: 1019
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Vector2"
content_sha256: 69a70a58014a7c8253134a45768a62d59bd6b6a9868f9847628ad8c1445998dd
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 60
html_tables: 60
type_badges: []
full_official_content: true
---

# Vector2

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Vector2`
- 분류: `Misc / Vector2`
- 페이지 ID: `1019`
- 멤버 행: `60`
- 원문 HTML 표: `60`
- 섹션별 멤버: `Properties` 10, `Constructors` 1, `Methods` 39, `Operators` 10
- 배지: `Static` 37, `ReadOnly` 8, `HideFromInspector` 8

## 소스

[원본 API JSON](../../_source/api/p1019.json) · [원본 content](../../_source/pages/p1019.md) · [원본 info](../../_source/info/p1019.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Vector2)

## 멤버 빠른 찾기

<a id="member-float-x-0001-b8c57684"></a>
### `float x`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 x축 원소입니다.

<a id="member-float-y-0002-6926075f"></a>
### `float y`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 y축 원소입니다.

<a id="member-vector2-down-0003-8fb5951a"></a>
### `Vector2 down`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(0, -1)을 간단히 사용할 수 있습니다.

<a id="member-vector2-left-0004-515c1ee7"></a>
### `Vector2 left`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(-1, 0)을 간단히 사용할 수 있습니다.

<a id="member-vector2-negativeinfinity-0005-d63124ac"></a>
### `Vector2 negativeInfinity`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(-inf, -inf)를 간단히 사용할 수 있습니다.

<a id="member-vector2-one-0006-d0514838"></a>
### `Vector2 one`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(1, 1)을 간단히 사용할 수 있습니다.

<a id="member-vector2-positiveinfinity-0007-1bcb0d8f"></a>
### `Vector2 positiveInfinity`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(inf, inf)를 간단히 사용할 수 있습니다.

<a id="member-vector2-right-0008-286d61c1"></a>
### `Vector2 right`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(1, 0)을 간단히 사용할 수 있습니다.

<a id="member-vector2-up-0009-a7f893be"></a>
### `Vector2 up`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(0, 1)을 간단히 사용할 수 있습니다.

<a id="member-vector2-zero-0010-74c988e1"></a>
### `Vector2 zero`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`, `HideFromInspector`
- 설명: Vector2(0, 0)을 간단히 사용할 수 있습니다.

<a id="member-vector2-float-x-float-y-0011-42aca39a"></a>
### `Vector2(float x, float y)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 Vector2를 초기화합니다.

<a id="member-float-angle-vector2-b-0012-41596585"></a>
### `float Angle(Vector2 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-vector2int-ceiltoint-0013-ce2bc95d"></a>
### `Vector2Int CeilToInt()`
- 종류: `Methods`
- 배지: 없음
- 설명: 각 원소를 올림한 값으로 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector2-clone-0014-7e83c1c4"></a>
### `Vector2 Clone()`
- 종류: `Methods`
- 배지: 없음
- 설명: 복사본을 생성합니다.

<a id="member-float-distance-vector2-b-0015-2dcf1f7a"></a>
### `float Distance(Vector2 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-float-dot-vector2-b-0016-843ecbbe"></a>
### `float Dot(Vector2 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터의 내적을 구합니다.

<a id="member-vector2int-floortoint-0017-a3eb2311"></a>
### `Vector2Int FloorToInt()`
- 종류: `Methods`
- 배지: 없음
- 설명: 각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector2-lerp-vector2-b-float-t-0018-12d0ae9a"></a>
### `Vector2 Lerp(Vector2 b, float t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-vector2-lerpunclamped-vector2-b-float-t-0019-6c68251e"></a>
### `Vector2 LerpUnclamped(Vector2 b, float t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다.

<a id="member-float-magnitude-0020-806b29c4"></a>
### `float Magnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터의 크기를 구합니다.

<a id="member-vector2-normalize-0021-3bbce6ae"></a>
### `Vector2 Normalize()`
- 종류: `Methods`
- 배지: 없음
- 설명: 방향이 같고 크기가 1인 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-perpendicular-0022-ad48b809"></a>
### `Vector2 Perpendicular()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터를 반시계 방향으로 90도 회전시킨 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-project-vector2-b-0023-863f5e1d"></a>
### `Vector2 Project(Vector2 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터를 b에 사영한 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-reflect-vector2-normal-0024-fc67bfff"></a>
### `Vector2 Reflect(Vector2 normal)`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터를 법선 normal에 반사시킨 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2int-roundtoint-0025-71350bdf"></a>
### `Vector2Int RoundToInt()`
- 종류: `Methods`
- 배지: 없음
- 설명: 각 원소를 반올림한 값으로 Vector2Int 객체를 생성해 반환합니다.

<a id="member-float-signedangle-vector2-to-0026-88451d3f"></a>
### `float SignedAngle(Vector2 to)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다.

<a id="member-vector2-slerp-vector2-b-float-t-0027-d90b60fc"></a>
### `Vector2 Slerp(Vector2 b, float t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-vector2-slerpunclamped-vector2-b-float-t-0028-d47feb7f"></a>
### `Vector2 SlerpUnclamped(Vector2 b, float t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다.

<a id="member-float-sqrmagnitude-0029-161dbb56"></a>
### `float SqrMagnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-vector2int-tovector2int-0030-3796833c"></a>
### `Vector2Int ToVector2Int()`
- 종류: `Methods`
- 배지: 없음
- 설명: 각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector3-tovector3-0031-97c6ec07"></a>
### `Vector3 ToVector3()`
- 종류: `Methods`
- 배지: 없음
- 설명: x, y를 원소로 갖고 z=0인 Vector3 객체를 생성해 반환합니다.

<a id="member-float-angle-vector2-a-vector2-b-0032-5f8aeedd"></a>
### `float Angle(Vector2 a, Vector2 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-vector2int-ceiltoint-vector2-a-0033-834eef68"></a>
### `Vector2Int CeilToInt(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 각 원소를 올림한 값으로 Vector2Int 객체를 생성해 반환합니다.

<a id="member-float-distance-vector2-a-vector2-b-0034-baf36a78"></a>
### `float Distance(Vector2 a, Vector2 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-float-dot-vector2-a-vector2-b-0035-2cf2d887"></a>
### `float Dot(Vector2 a, Vector2 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터의 내적을 구합니다.

<a id="member-vector2int-floortoint-vector2-a-0036-e87e442b"></a>
### `Vector2Int FloorToInt(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다.

<a id="member-vector2-lerp-vector2-a-vector2-b-float-t-0037-b77ce045"></a>
### `Vector2 Lerp(Vector2 a, Vector2 b, float t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-vector2-lerpunclamped-vector2-a-vector2-b-float-t-0038-a6d6d07b"></a>
### `Vector2 LerpUnclamped(Vector2 a, Vector2 b, float t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다.

<a id="member-float-magnitude-vector2-a-0039-24fb5db3"></a>
### `float Magnitude(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터의 크기를 구합니다.

<a id="member-vector2-normalize-vector2-a-0040-275ec265"></a>
### `Vector2 Normalize(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 방향이 같고 크기가 1인 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-perpendicular-vector2-a-0041-3d3fbc09"></a>
### `Vector2 Perpendicular(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터를 반시계 방향으로 90도 회전시킨 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-project-vector2-a-vector2-b-0042-83594dc7"></a>
### `Vector2 Project(Vector2 a, Vector2 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: a를 b에 사영한 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-reflect-vector2-vector-vector2-normal-0043-f4f5cf32"></a>
### `Vector2 Reflect(Vector2 vector, Vector2 normal)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터를 법선 normal에 반사시킨 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2int-roundtoint-vector2-a-0044-9c9dd0e5"></a>
### `Vector2Int RoundToInt(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 각 원소를 반올림한 값으로 Vector2Int 객체를 생성해 반환합니다.

<a id="member-float-signedangle-vector2-from-vector2-to-0045-596a564d"></a>
### `float SignedAngle(Vector2 from, Vector2 to)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다.

<a id="member-vector2-slerp-vector2-a-vector2-b-float-t-0046-bc846eb8"></a>
### `Vector2 Slerp(Vector2 a, Vector2 b, float t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-vector2-slerpunclamped-vector2-a-vector2-b-float-t-0047-fa0d044c"></a>
### `Vector2 SlerpUnclamped(Vector2 a, Vector2 b, float t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다.

<a id="member-float-sqrmagnitude-vector2-a-0048-474fba55"></a>
### `float SqrMagnitude(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-vector2int-tovector2int-vector2-a-0049-4788647f"></a>
### `Vector2Int ToVector2Int(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다

<a id="member-vector3-tovector3-vector2-a-0050-a1e2d8bf"></a>
### `Vector3 ToVector3(Vector2 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: x, y를 원소로 갖고 z=0인 Vector3 객체를 생성해 반환합니다.

<a id="member-vector2-addition-vector2-left-vector2-right-0051-90965131"></a>
### `Vector2 Addition(Vector2 left, Vector2 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터를 더한 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-division-vector2-left-float-right-0052-5ffc436b"></a>
### `Vector2 Division(Vector2 left, float right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수로 나눈 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-division-vector2-left-vector2-right-0053-63af3c55"></a>
### `Vector2 Division(Vector2 left, Vector2 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 같은 요소끼리 나눈 값으로 Vector2 객체를 생성해 반환합니다. 연산 결과는 Vector2(left.x / right.x, left.y / right.y)입니다.

<a id="member-boolean-equality-vector2-left-vector2-right-0054-0425d1fd"></a>
### `boolean Equality(Vector2 left, Vector2 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다.

<a id="member-boolean-inequality-vector2-left-vector2-right-0055-078ab931"></a>
### `boolean Inequality(Vector2 left, Vector2 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다.

<a id="member-vector2-multiply-float-left-vector2-right-0056-8d8c0593"></a>
### `Vector2 Multiply(float left, Vector2 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-multiply-vector2-left-float-right-0057-a0f7241f"></a>
### `Vector2 Multiply(Vector2 left, float right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-multiply-vector2-left-vector2-right-0058-a1960a82"></a>
### `Vector2 Multiply(Vector2 left, Vector2 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 같은 요소끼리 곱한 값으로 Vector2 객체를 생성해 반환합니다. 연산 결과는 Vector2(left.x * right.x, left.y * right.y)입니다.

<a id="member-vector2-subtraction-vector2-left-vector2-right-0059-d1d7f6b1"></a>
### `Vector2 Subtraction(Vector2 left, Vector2 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터를 뺀 Vector2 객체를 생성해 반환합니다.

<a id="member-vector2-unarynegation-vector2-value-0060-2d343c8b"></a>
### `Vector2 UnaryNegation(Vector2 value)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 역벡터를 나타내는 Vector2 객체를 생성해 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1019 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

2차원 벡터입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">x</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 x축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">y</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 y축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">down</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(0, -1)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">left</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(-1, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">negativeInfinity</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(-inf, -inf)를 간단히 사용할 수 있습니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">one</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(1, 1)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">positiveInfinity</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(inf, inf)를 간단히 사용할 수 있습니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">right</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(1, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">up</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(0, 1)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Vector2</span> <span style="font-weight:bold">zero</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Vector2(0, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">Vector2</span>(<span style="color:#3167ad">float</span> <span style="font-weight:normal">x</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">y</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 Vector2를 초기화합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">CeilToInt</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 올림한 값으로 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Clone</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">복사본을 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">FloorToInt</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Lerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">LerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Magnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Normalize</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방향이 같고 크기가 1인 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Perpendicular</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 반시계 방향으로 90도 회전시킨 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Project</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 b에 사영한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Reflect</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">normal</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 법선 normal에 반사시킨 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">RoundToInt</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 반올림한 값으로 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SignedAngle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">to</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Slerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">SlerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SqrMagnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">ToVector2Int</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToVector3</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">x, y를 원소로 갖고 z=0인 Vector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">CeilToInt</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 올림한 값으로 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">FloorToInt</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Lerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">LerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Magnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Normalize</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방향이 같고 크기가 1인 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Perpendicular</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 반시계 방향으로 90도 회전시킨 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Project</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">a를 b에 사영한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Reflect</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">vector</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">normal</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 법선 normal에 반사시킨 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">RoundToInt</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 반올림한 값으로 Vector2Int 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SignedAngle</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">to</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Slerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">SlerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">SqrMagnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1020--vector2int.md>Vector2Int</a></span></span> <span style="font-weight:bold">ToVector2Int</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">각 원소를 내림한 값으로 Vector2Int 객체를 생성해 반환합니다 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:bold">ToVector3</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">x, y를 원소로 갖고 z=0인 Vector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>

# Operators
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Addition</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 더한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Division</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수로 나눈 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Division</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 요소끼리 나눈 값으로 Vector2 객체를 생성해 반환합니다. 연산 결과는 Vector2(left.x / right.x, left.y / right.y)입니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Equality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Inequality</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"> 두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">같은 요소끼리 곱한 값으로 Vector2 객체를 생성해 반환합니다. 연산 결과는 Vector2(left.x * right.x, left.y * right.y)입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">Subtraction</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 뺀 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:bold">UnaryNegation</span>(<span style="color:#3167ad"><span style="color:#3167ad">Vector2</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">역벡터를 나타내는 Vector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1019 -->
