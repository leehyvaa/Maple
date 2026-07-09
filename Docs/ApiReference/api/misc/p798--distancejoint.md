---
id: 798
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/DistanceJoint"
content_sha256: b8a0231c5905f6e06d3d2f359aaecb5e6097f72e12f51dbd5493e618d3f0d073
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 7
html_tables: 7
type_badges: []
full_official_content: true
---

# DistanceJoint

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `DistanceJoint`
- 분류: `Misc / DistanceJoint`
- 페이지 ID: `798`
- 멤버 행: `7`
- 원문 HTML 표: `7`
- 섹션별 멤버: `Properties` 5, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p798.json) · [원본 content](../../_source/pages/p798.md) · [원본 info](../../_source/info/p798.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/DistanceJoint)

## 멤버 빠른 찾기

<a id="member-boolean-collideconnected-0001-4d2d2a90"></a>
### `boolean CollideConnected`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다.

<a id="member-float-length-0002-17f62169"></a>
### `float Length`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 두 Entity가 유지할 거리를 설정합니다.

<a id="member-vector2-localanchora-0003-92e4cb6a"></a>
### `Vector2 LocalAnchorA`
- 종류: `Properties`
- 배지: 없음
- 설명: JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-vector2-localanchorb-0004-0bcd4375"></a>
### `Vector2 LocalAnchorB`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다.

<a id="member-entityref-targetentityref-0005-87396627"></a>
### `EntityRef TargetEntityRef`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결할 Entity를 설정합니다.

<a id="member-distancejoint-0006-43109c60"></a>
### `DistanceJoint()`
- 종류: `Constructors`
- 배지: 없음
- 설명: 기본값으로 DistanceJoint를 초기화합니다.

<a id="member-distancejoint-distancejoint-joint-0007-d3ae2185"></a>
### `DistanceJoint(DistanceJoint joint)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 joint와 동일한 값으로 DistanceJoint를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=798 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

두 Entity의 거리가 일정하게 유지되도록 합니다. 마치 두 Entity가 막대기로 연결해둔 것처럼 동작하게 됩니다. DistanceJointComponent의 Joints에 추가해 사용합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">CollideConnected</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Length</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity가 유지할 거리를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorA</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorB</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p635--entityref.md>EntityRef</a></span> <span style="font-weight:bold">TargetEntityRef</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결할 Entity를 설정합니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DistanceJoint</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">기본값으로 DistanceJoint를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">DistanceJoint</span>(<span style="color:#3167ad">DistanceJoint</span> <span style="font-weight:normal">joint</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 joint와 동일한 값으로 DistanceJoint를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=798 -->
