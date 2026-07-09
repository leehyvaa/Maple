---
id: 802
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/RevoluteJoint"
content_sha256: 591484e5a73e8d9181a6ef2170c942f7171ababb9e80c694cfd62656e4cb2bcd
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 12
html_tables: 12
type_badges: []
full_official_content: true
---

# RevoluteJoint

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RevoluteJoint`
- 분류: `Misc / RevoluteJoint`
- 페이지 ID: `802`
- 멤버 행: `12`
- 원문 HTML 표: `12`
- 섹션별 멤버: `Properties` 10, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p802.json) · [원본 content](../../_source/pages/p802.md) · [원본 info](../../_source/info/p802.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/RevoluteJoint)

## 멤버 빠른 찾기

<a id="member-boolean-collideconnected-0001-4d2d2a90"></a>
### `boolean CollideConnected`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다.

<a id="member-vector2-localanchora-0002-92e4cb6a"></a>
### `Vector2 LocalAnchorA`
- 종류: `Properties`
- 배지: 없음
- 설명: JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-vector2-localanchorb-0003-0bcd4375"></a>
### `Vector2 LocalAnchorB`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-float-lowerangle-0004-d32e48e3"></a>
### `float LowerAngle`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity의 최소 상대 각도를 설정합니다.

<a id="member-float-maxmotortorque-0005-ad8b1baf"></a>
### `float MaxMotorTorque`
- 종류: `Properties`
- 배지: 없음
- 설명: 목표 모터 속도에 도달하기 위한 joint의 모터에 적용할 수 있는 최대 힘을 설정합니다.

<a id="member-boolean-motorenable-0006-3c9fa737"></a>
### `boolean MotorEnable`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint의 모터 기능을 사용할지 여부를 설정합니다. true일 경우 MotorSpeed 값에 영향을 받습니다.

<a id="member-float-motorspeed-0007-5e3eddf0"></a>
### `float MotorSpeed`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint의 목표 모터 속도를 설정합니다.

<a id="member-entityref-targetentityref-0008-87396627"></a>
### `EntityRef TargetEntityRef`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결할 Entity를 설정합니다.

<a id="member-float-upperangle-0009-be9bf5b9"></a>
### `float UpperAngle`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity의 최대 상대 각도를 설정합니다.

<a id="member-boolean-uselimits-0010-392e454c"></a>
### `boolean UseLimits`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity의 상대 각도에 제한을 둘지 여부를 설정합니다. true일 경우 LowerAngle과 UpperAngle 값에 영향을 받습니다.

<a id="member-revolutejoint-0011-ab0f64f2"></a>
### `RevoluteJoint()`
- 종류: `Constructors`
- 배지: 없음
- 설명: 기본값으로 RevoluteJoint를 초기화합니다.

<a id="member-revolutejoint-revolutejoint-joint-0012-70f3ecc7"></a>
### `RevoluteJoint(RevoluteJoint joint)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 joint와 동일한 값으로 RevoluteJoint를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=802 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

두 Entity를 한 점에서 연결하고 해당 지점을 기준으로 회전하도록 합니다. RevoluteJointComponent의 Joints에 추가해 사용합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">CollideConnected</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorA</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorB</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">LowerAngle</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity의 최소 상대 각도를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">MaxMotorTorque</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">목표 모터 속도에 도달하기 위한 joint의 모터에 적용할 수 있는 최대 힘을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">MotorEnable</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint의 모터 기능을 사용할지 여부를 설정합니다. true일 경우 MotorSpeed 값에 영향을 받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">MotorSpeed</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint의 목표 모터 속도를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p635--entityref.md>EntityRef</a></span> <span style="font-weight:bold">TargetEntityRef</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결할 Entity를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">UpperAngle</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity의 최대 상대 각도를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">UseLimits</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity의 상대 각도에 제한을 둘지 여부를 설정합니다. true일 경우 LowerAngle과 UpperAngle 값에 영향을 받습니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">RevoluteJoint</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">기본값으로 RevoluteJoint를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">RevoluteJoint</span>(<span style="color:#3167ad">RevoluteJoint</span> <span style="font-weight:normal">joint</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 joint와 동일한 값으로 RevoluteJoint를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=802 -->
