---
id: 801
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PulleyJoint"
content_sha256: 0abc4db738166b47aa8ed5df6d95a785ddc127b0d635fdf17047ef47345eaf23
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 9
html_tables: 9
type_badges: []
full_official_content: true
---

# PulleyJoint

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PulleyJoint`
- 분류: `Misc / PulleyJoint`
- 페이지 ID: `801`
- 멤버 행: `9`
- 원문 HTML 표: `9`
- 섹션별 멤버: `Properties` 7, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p801.json) · [원본 content](../../_source/pages/p801.md) · [원본 info](../../_source/info/p801.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PulleyJoint)

## 멤버 빠른 찾기

<a id="member-boolean-collideconnected-0001-4d2d2a90"></a>
### `boolean CollideConnected`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다.

<a id="member-vector2-groundanchora-0002-db34c4a0"></a>
### `Vector2 GroundAnchorA`
- 종류: `Properties`
- 배지: 없음
- 설명: JointComponent를 가진 Entity의 GroundAnchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-vector2-groundanchorb-0003-a42dc8b4"></a>
### `Vector2 GroundAnchorB`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 Entity의 GroundAnchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-vector2-localanchora-0004-92e4cb6a"></a>
### `Vector2 LocalAnchorA`
- 종류: `Properties`
- 배지: 없음
- 설명: JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-vector2-localanchorb-0005-0bcd4375"></a>
### `Vector2 LocalAnchorB`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-float-ratio-0006-af3a0d1a"></a>
### `float Ratio`
- 종류: `Properties`
- 배지: 없음
- 설명: PulleyJoint를 이루는 양쪽 가상의 줄의 구속력 비율을 설정합니다.

<a id="member-entityref-targetentityref-0007-87396627"></a>
### `EntityRef TargetEntityRef`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결할 Entity를 설정합니다.

<a id="member-pulleyjoint-0008-3982176c"></a>
### `PulleyJoint()`
- 종류: `Constructors`
- 배지: 없음
- 설명: _원문 설명 없음_

<a id="member-pulleyjoint-pulleyjoint-joint-0009-e873e115"></a>
### `PulleyJoint(PulleyJoint joint)`
- 종류: `Constructors`
- 배지: 없음
- 설명: _원문 설명 없음_

<!-- OFFICIAL_CONTENT_START postId=801 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

두 Entity의 Anchor와 GroundAnchor의 값을 설정해 선을 만들고, 그 선들의 총 합이 일정하게 유지되도록 합니다. 마치 두 Entity가 도르래에 연결된 것처럼 동작하게 됩니다. PullyJointComponent의 Joints에 추가해 사용합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">CollideConnected</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">GroundAnchorA</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">JointComponent를 가진 Entity의 GroundAnchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">GroundAnchorB</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 Entity의 GroundAnchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorA</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorB</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Ratio</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">PulleyJoint를 이루는 양쪽 가상의 줄의 구속력 비율을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p635--entityref.md>EntityRef</a></span> <span style="font-weight:bold">TargetEntityRef</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결할 Entity를 설정합니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">PulleyJoint</span>()  </th> </tr> </thead> <tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">PulleyJoint</span>(<span style="color:#3167ad">PulleyJoint</span> <span style="font-weight:normal">joint</span>)  </th> </tr> </thead> <tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=801 -->
