---
id: 800
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PrismaticJoint"
content_sha256: 3b4b46fee8bd1e3bce532934d9b740ba1afef61a5bbfd63961489f9475ab3443
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 13
html_tables: 13
type_badges: []
full_official_content: true
---

# PrismaticJoint

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PrismaticJoint`
- 분류: `Misc / PrismaticJoint`
- 페이지 ID: `800`
- 멤버 행: `13`
- 원문 HTML 표: `13`
- 섹션별 멤버: `Properties` 11, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p800.json) · [원본 content](../../_source/pages/p800.md) · [원본 info](../../_source/info/p800.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PrismaticJoint)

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

<a id="member-vector2-localaxis-0004-bd7a756b"></a>
### `Vector2 LocalAxis`
- 종류: `Properties`
- 배지: 없음
- 설명: PrismaticJoint의 제한 축을 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-float-lowertranslation-0005-f94441bd"></a>
### `float LowerTranslation`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity의 최소 상대적 축이동 가능 범위를 설정합니다.

<a id="member-float-maxmotorforce-0006-363a9337"></a>
### `float MaxMotorForce`
- 종류: `Properties`
- 배지: 없음
- 설명: 목표 모터 속도에 도달하기 위한 joint의 모터에 적용할 수 있는 최대 힘을 설정합니다.

<a id="member-boolean-motorenable-0007-3c9fa737"></a>
### `boolean MotorEnable`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint의 모터 기능을 사용할지 여부를 설정합니다. True일 경우 Joint가 MotorSpeed 값에 영향을 받습니다.

<a id="member-float-motorspeed-0008-5e3eddf0"></a>
### `float MotorSpeed`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint의 목표 모터 속도를 설정합니다.

<a id="member-entityref-targetentityref-0009-87396627"></a>
### `EntityRef TargetEntityRef`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결할 Entity를 설정합니다.

<a id="member-float-uppertranslation-0010-e65d461f"></a>
### `float UpperTranslation`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity의 최대 상대적 축이동 가능 범위를 설정합니다.

<a id="member-boolean-uselimits-0011-392e454c"></a>
### `boolean UseLimits`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity의 상대적 축이동 가능 범위에 제한을 둘지 여부를 설정합니다.

<a id="member-prismaticjoint-0012-eb0aa3f0"></a>
### `PrismaticJoint()`
- 종류: `Constructors`
- 배지: 없음
- 설명: 기본값으로 PrismaticJoint를 초기화합니다.

<a id="member-prismaticjoint-prismaticjoint-joint-0013-c71a0130"></a>
### `PrismaticJoint(PrismaticJoint joint)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 joint와 동일한 값으로 PrismaticJoint를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=800 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

두 Entity가 특정 축을 따라서만 상대적 이동하도록 합니다. PrismaticJointComponent의 Joints에 추가해 사용합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">CollideConnected</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorA</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorB</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAxis</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">PrismaticJoint의 제한 축을 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">LowerTranslation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity의 최소 상대적 축이동 가능 범위를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">MaxMotorForce</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">목표 모터 속도에 도달하기 위한 joint의 모터에 적용할 수 있는 최대 힘을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">MotorEnable</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint의 모터 기능을 사용할지 여부를 설정합니다. True일 경우 Joint가 MotorSpeed 값에 영향을 받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">MotorSpeed</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint의 목표 모터 속도를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p635--entityref.md>EntityRef</a></span> <span style="font-weight:bold">TargetEntityRef</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결할 Entity를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">UpperTranslation</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity의 최대 상대적 축이동 가능 범위를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">UseLimits</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity의 상대적 축이동 가능 범위에 제한을 둘지 여부를 설정합니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">PrismaticJoint</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">기본값으로 PrismaticJoint를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">PrismaticJoint</span>(<span style="color:#3167ad">PrismaticJoint</span> <span style="font-weight:normal">joint</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 joint와 동일한 값으로 PrismaticJoint를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=800 -->
