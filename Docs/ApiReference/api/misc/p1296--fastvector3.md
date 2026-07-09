---
id: 1296
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/FastVector3"
content_sha256: a988c62fb41cf6b63f3bad13e43834cf4e626e9302d35ce669670f2b8bac0011
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 64
html_tables: 64
type_badges: []
full_official_content: true
---

# FastVector3

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `FastVector3`
- 분류: `Misc / FastVector3`
- 페이지 ID: `1296`
- 멤버 행: `64`
- 원문 HTML 표: `64`
- 섹션별 멤버: `Properties` 13, `Constructors` 2, `Methods` 41, `Operators` 8
- 배지: `Static` 38, `ReadOnly` 10

## 소스

[원본 API JSON](../../_source/api/p1296.json) · [원본 content](../../_source/pages/p1296.md) · [원본 info](../../_source/info/p1296.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/FastVector3)

## 멤버 빠른 찾기

<a id="member-number-x-0001-1a0f191a"></a>
### `number x`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 x축 원소입니다.

<a id="member-number-y-0002-dd55ac04"></a>
### `number y`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 y축 원소입니다.

<a id="member-number-z-0003-068c189f"></a>
### `number z`
- 종류: `Properties`
- 배지: 없음
- 설명: 벡터의 z축 원소입니다.

<a id="member-fastvector3-back-0004-2b375383"></a>
### `FastVector3 back`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(0, 0, -1)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-down-0005-14be7448"></a>
### `FastVector3 down`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(0, -1, 0)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-forward-0006-47949479"></a>
### `FastVector3 forward`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(0, 0, 1)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-left-0007-e2978d14"></a>
### `FastVector3 left`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(-1, 0, 0)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-negativeinfinity-0008-a81c24d0"></a>
### `FastVector3 negativeInfinity`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(-inf, -inf, -inf)를 간단히 사용할 수 있습니다.

<a id="member-fastvector3-one-0009-0e2733e2"></a>
### `FastVector3 one`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(1, 1, 1)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-positiveinfinity-0010-c1041d55"></a>
### `FastVector3 positiveInfinity`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(inf, inf, inf)를 간단히 사용할 수 있습니다.

<a id="member-fastvector3-right-0011-31d9c9c4"></a>
### `FastVector3 right`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(1, 0, 0)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-up-0012-e1caf713"></a>
### `FastVector3 up`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(0, 1, 0)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-zero-0013-e450341e"></a>
### `FastVector3 zero`
- 종류: `Properties`
- 배지: `Static`, `ReadOnly`
- 설명: FastVector3(0, 0, 0)을 간단히 사용할 수 있습니다.

<a id="member-fastvector3-number-x-number-y-number-z-0014-d25be73b"></a>
### `FastVector3(number x, number y, number z)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 FastVector3을 초기화합니다.

<a id="member-fastvector3-vector3-vector3-0015-1b1fa1c6"></a>
### `FastVector3(Vector3 vector3)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 FastVector3을 초기화합니다.

<a id="member-number-angle-fastvector3-b-0016-59d6b43a"></a>
### `number Angle(FastVector3 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-fastvector3-clone-0017-e2d5d2de"></a>
### `FastVector3 Clone()`
- 종류: `Methods`
- 배지: 없음
- 설명: 복사본을 생성합니다.

<a id="member-fastvector3-cross-fastvector3-b-0018-09b30cf2"></a>
### `FastVector3 Cross(FastVector3 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터를 외적한 FastVector3 객체를 생성해 반환합니다.

<a id="member-number-distance-fastvector3-b-0019-7e919798"></a>
### `number Distance(FastVector3 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-number-dot-fastvector3-b-0020-113dfd1b"></a>
### `number Dot(FastVector3 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터의 내적을 구합니다.

<a id="member-fastvector3-lerp-fastvector3-b-number-t-0021-eab4b3c1"></a>
### `FastVector3 Lerp(FastVector3 b, number t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-fastvector3-lerpunclamped-fastvector3-b-number-t-0022-39db1ef2"></a>
### `FastVector3 LerpUnclamped(FastVector3 b, number t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다.

<a id="member-number-magnitude-0023-87116902"></a>
### `number Magnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터의 크기를 구합니다.

<a id="member-fastvector3-normalize-0024-bc409ec3"></a>
### `FastVector3 Normalize()`
- 종류: `Methods`
- 배지: 없음
- 설명: 방향이 같고 크기가 1인 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-project-fastvector3-b-0025-30dcf8f3"></a>
### `FastVector3 Project(FastVector3 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터를 b에 사영한 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-projectonplane-fastvector3-planenormal-0026-b132dc81"></a>
### `FastVector3 ProjectOnPlane(FastVector3 planeNormal)`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터를 평면에 사영한 FastVector3 객체를 생성해 반환합니다. planeNormal은 평면의 법선 벡터입니다.

<a id="member-fastvector3-reflect-fastvector3-normal-0027-b26317a4"></a>
### `FastVector3 Reflect(FastVector3 normal)`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터를 평면에 반사시킨 FastVector3 객체를 생성해 반환합니다. normal은 평면의 법선 벡터입니다.

<a id="member-number-signedangle-fastvector3-to-fastvector3-axis-0028-76c3c4f1"></a>
### `number SignedAngle(FastVector3 to, FastVector3 axis)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이의 각도를 구합니다. axis를 기준으로 from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다.

<a id="member-fastvector3-slerp-fastvector3-b-number-t-0029-df95d9f1"></a>
### `FastVector3 Slerp(FastVector3 b, number t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-fastvector3-slerpunclamped-fastvector3-b-number-t-0030-28deaaa0"></a>
### `FastVector3 SlerpUnclamped(FastVector3 b, number t)`
- 종류: `Methods`
- 배지: 없음
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다.

<a id="member-number-sqrmagnitude-0031-8357870e"></a>
### `number SqrMagnitude()`
- 종류: `Methods`
- 배지: 없음
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-fastvector2-tovector2-0032-cbf459e0"></a>
### `FastVector2 ToVector2()`
- 종류: `Methods`
- 배지: 없음
- 설명: x, y를 원소로 가지는 FastVector2 객체를 생성해 반환합니다.

<a id="member-void-add-fastvector3-b-0033-3195df30"></a>
### `void Add(FastVector3 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 값을 더합니다. += 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-void-sub-fastvector3-b-0034-8d747efd"></a>
### `void Sub(FastVector3 b)`
- 종류: `Methods`
- 배지: 없음
- 설명: 값을 뺍니다. -= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-void-mul-number-num-0035-40651c14"></a>
### `void Mul(number num)`
- 종류: `Methods`
- 배지: 없음
- 설명: 값을 곱합니다. *= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-void-div-number-num-0036-c85827ec"></a>
### `void Div(number num)`
- 종류: `Methods`
- 배지: 없음
- 설명: 값을 나눕니다. /= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-number-angle-fastvector3-a-fastvector3-b-0037-c6f86708"></a>
### `number Angle(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다.

<a id="member-fastvector3-cross-fastvector3-a-fastvector3-b-0038-60b74653"></a>
### `FastVector3 Cross(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터를 외적한 FastVector3 객체를 생성해 반환합니다.

<a id="member-number-distance-fastvector3-a-fastvector3-b-0039-2a09c8fb"></a>
### `number Distance(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 거리를 구합니다.

<a id="member-number-dot-fastvector3-a-fastvector3-b-0040-dbb24689"></a>
### `number Dot(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터의 내적을 구합니다.

<a id="member-fastvector3-lerp-fastvector3-a-fastvector3-b-0041-d73d1d4d"></a>
### `FastVector3 Lerp(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-fastvector3-lerpunclamped-fastvector3-a-fastvector3-b-number-t-0042-5b6d4f13"></a>
### `FastVector3 LerpUnclamped(FastVector3 a, FastVector3 b, number t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다.

<a id="member-number-magnitude-fastvector3-a-0043-6a5ac596"></a>
### `number Magnitude(FastVector3 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터의 크기를 구합니다.

<a id="member-fastvector3-normalize-fastvector3-a-0044-78ae01a9"></a>
### `FastVector3 Normalize(FastVector3 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 방향이 같고 크기가 1인 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-project-fastvector3-a-fastvector3-b-0045-b1ad0c07"></a>
### `FastVector3 Project(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터를 b에 사영한 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-projectonplane-fastvector3-vector-fastvector3-planenormal-0046-080ebbf2"></a>
### `FastVector3 ProjectOnPlane(FastVector3 vector, FastVector3 planeNormal)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터를 평면에 사영한 FastVector3 객체를 생성해 반환합니다. planeNormal은 평면의 법선 벡터입니다.

<a id="member-fastvector3-reflect-fastvector3-vector-fastvector3-normal-0047-9f182b05"></a>
### `FastVector3 Reflect(FastVector3 vector, FastVector3 normal)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터를 평면에 반사시킨 FastVector3 객체를 생성해 반환합니다. normal은 평면의 법선 벡터입니다.

<a id="member-number-signedangle-fastvector3-from-fastvector3-to-fastvector3-axis-0048-41e83c9d"></a>
### `number SignedAngle(FastVector3 from, FastVector3 to, FastVector3 axis)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이의 각도를 구합니다. axis를 기준으로 from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다.

<a id="member-fastvector3-slerp-fastvector3-a-fastvector3-b-number-t-0049-fb21f256"></a>
### `FastVector3 Slerp(FastVector3 a, FastVector3 b, number t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다.

<a id="member-fastvector3-slerpunclamped-fastvector3-a-fastvector3-b-number-t-0050-29273f20"></a>
### `FastVector3 SlerpUnclamped(FastVector3 a, FastVector3 b, number t)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다.

<a id="member-number-sqrmagnitude-fastvector3-a-0051-bfde713c"></a>
### `number SqrMagnitude(FastVector3 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 벡터 크기의 제곱을 구합니다.

<a id="member-fastvector2-tovector2-fastvector3-a-0052-a87efdde"></a>
### `FastVector2 ToVector2(FastVector3 a)`
- 종류: `Methods`
- 배지: `Static`
- 설명: x, y를 원소로 가지는 FastVector2 객체를 생성해 반환합니다.

<a id="member-void-add-fastvector3-a-fastvector3-b-0053-77df7162"></a>
### `void Add(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 값을 더합니다. += 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-void-sub-fastvector3-a-fastvector3-b-0054-fbd60b9c"></a>
### `void Sub(FastVector3 a, FastVector3 b)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 값을 뺍니다. -= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-void-mul-fastvector3-a-number-num-0055-045bb1c5"></a>
### `void Mul(FastVector3 a, number num)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 값을 곱합니다. *= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-void-div-fastvector3-a-number-num-0056-e3fb5361"></a>
### `void Div(FastVector3 a, number num)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 값을 나눕니다. /= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다.

<a id="member-fastvector3-addition-fastvector3-left-fastvector3-right-0057-0a0f9531"></a>
### `FastVector3 Addition(FastVector3 left, FastVector3 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터를 더한 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-division-fastvector3-left-number-right-0058-35810dc8"></a>
### `FastVector3 Division(FastVector3 left, number right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수로 나눈 FastVector3 객체를 생성해 반환합니다.

<a id="member-boolean-equality-fastvector3-left-fastvector3-right-0059-a8e278e1"></a>
### `boolean Equality(FastVector3 left, FastVector3 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다.

<a id="member-boolean-inequality-fastvector3-left-fastvector3-right-0060-cf3b8095"></a>
### `boolean Inequality(FastVector3 left, FastVector3 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다.

<a id="member-fastvector3-multiply-number-left-fastvector3-right-0061-0901134e"></a>
### `FastVector3 Multiply(number left, FastVector3 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-multiply-fastvector3-left-number-right-0062-ce1606d3"></a>
### `FastVector3 Multiply(FastVector3 left, number right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 벡터를 실수배 한 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-subtraction-fastvector3-left-fastvector3-right-0063-39a5e8f2"></a>
### `FastVector3 Subtraction(FastVector3 left, FastVector3 right)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 두 벡터를 뺀 FastVector3 객체를 생성해 반환합니다.

<a id="member-fastvector3-unarynegation-fastvector3-value-0064-2e7ba015"></a>
### `FastVector3 UnaryNegation(FastVector3 value)`
- 종류: `Operators`
- 배지: `Static`
- 설명: 역벡터를 나타내는 FastVector3 객체를 생성해 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1296 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

3차원 벡터입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">x</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 x축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">y</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 y축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">z</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 z축 원소입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">back</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(0, 0, -1)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">down</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(0, -1, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">forward</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(0, 0, 1)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">left</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(-1, 0, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">negativeInfinity</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(-inf, -inf, -inf)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">one</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(1, 1, 1)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">positiveInfinity</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(inf, inf, inf)를 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">right</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(1, 0, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">up</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(0, 1, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">FastVector3</span> <span style="font-weight:bold">zero</span> <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 프로퍼티로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">FastVector3(0, 0, 0)을 간단히 사용할 수 있습니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">FastVector3</span>(<span style="color:#3167ad">number</span> <span style="font-weight:normal">x</span>, <span style="color:#3167ad">number</span> <span style="font-weight:normal">y</span>, <span style="color:#3167ad">number</span> <span style="font-weight:normal">z</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 FastVector3을 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">FastVector3</span>(<span style="color:#3167ad">Vector3</span> <span style="font-weight:normal">vector3</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 FastVector3을 초기화합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Clone</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">복사본을 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Cross</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 외적한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Lerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">LerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Magnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Normalize</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방향이 같고 크기가 1인 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Project</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 b에 사영한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">ProjectOnPlane</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">planeNormal</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 평면에 사영한 FastVector3 객체를 생성해 반환합니다. planeNormal은 평면의 법선 벡터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Reflect</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">normal</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 평면에 반사시킨 FastVector3 객체를 생성해 반환합니다. normal은 평면의 법선 벡터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">SignedAngle</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">to</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">axis</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. axis를 기준으로 from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Slerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">SlerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">t</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">SqrMagnitude</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1295--fastvector2.md>FastVector2</a></span></span> <span style="font-weight:bold">ToVector2</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">x, y를 원소로 가지는 FastVector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Add</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 더합니다. += 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Sub</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 뺍니다. -= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Mul</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">num</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 곱합니다. *= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Div</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">num</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 나눕니다. /= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Angle</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. 0부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Cross</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 외적한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Distance</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 거리를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Dot</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터의 내적을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Lerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">LerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 선형 보간한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">Magnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터의 크기를 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Normalize</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">방향이 같고 크기가 1인 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Project</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 b에 사영한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">ProjectOnPlane</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">vector</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">planeNormal</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 평면에 사영한 FastVector3 객체를 생성해 반환합니다. planeNormal은 평면의 법선 벡터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Reflect</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">vector</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">normal</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 평면에 반사시킨 FastVector3 객체를 생성해 반환합니다. normal은 평면의 법선 벡터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">SignedAngle</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">to</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">axis</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이의 각도를 구합니다. axis를 기준으로 from에 대해 to가 이루는 각이 반시계 방향이면 양수, 시계 방향이면 음수입니다. -180부터 180 사이의 값을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Slerp</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다. t는 0부터 1 사이로 고정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">SlerpUnclamped</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터 사이를 t로 구면 선형 보간한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">SqrMagnitude</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터 크기의 제곱을 구합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1295--fastvector2.md>FastVector2</a></span></span> <span style="font-weight:bold">ToVector2</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">x, y를 원소로 가지는 FastVector2 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Add</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 더합니다. += 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Sub</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">b</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 뺍니다. -= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Mul</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">num</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 곱합니다. *= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Div</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">a</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">num</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">값을 나눕니다. /= 연산자와 동일한 기능을 제공하지만 새로운 객체 생성이 없어 빠르게 동작합니다. </td> </tr> </tbody> </table>

# Operators
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Addition</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 더한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Division</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수로 나눈 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Equality</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터가 같은지 비교합니다. 같으면 true, 그렇지 않으면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Inequality</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터가 다른지 비교합니다. 같으면 false, 그렇지 않으면 true를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Multiply</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">벡터를 실수배 한 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">Subtraction</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">left</span>, <span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">right</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 벡터를 뺀 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:bold">UnaryNegation</span>(<span style="color:#3167ad"><span style="color:#3167ad">FastVector3</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">역벡터를 나타내는 FastVector3 객체를 생성해 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1296 -->
