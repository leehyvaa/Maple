---
id: 803
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WeldJoint"
content_sha256: 2cb6582989ec1a78f765c647e23a0ea763ce29eff4c1065479043bc980ac2b7e
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 6
html_tables: 6
type_badges: []
full_official_content: true
---

# WeldJoint

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WeldJoint`
- 분류: `Misc / WeldJoint`
- 페이지 ID: `803`
- 멤버 행: `6`
- 원문 HTML 표: `6`
- 섹션별 멤버: `Properties` 4, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p803.json) · [원본 content](../../_source/pages/p803.md) · [원본 info](../../_source/info/p803.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WeldJoint)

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

<a id="member-entityref-targetentityref-0004-87396627"></a>
### `EntityRef TargetEntityRef`
- 종류: `Properties`
- 배지: 없음
- 설명: Joint로 연결할 Entity를 설정합니다.

<a id="member-weldjoint-0005-04429727"></a>
### `WeldJoint()`
- 종류: `Constructors`
- 배지: 없음
- 설명: 기본값으로 WeldJoint를 초기화합니다.

<a id="member-weldjoint-weldjoint-joint-0006-395a70bc"></a>
### `WeldJoint(WeldJoint joint)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 joint와 동일한 값으로 WeldJoint를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=803 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

두 Entity의 상대적 회전 및 이동을 제한합니다. WeldJointComponent의 Joints에 추가해 사용합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">CollideConnected</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 두 Entity가 서로 충돌할지 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorA</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">JointComponent를 가진 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">LocalAnchorB</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결된 Entity의 Anchor를 설정합니다. Entity 기준 상대 좌표를 사용합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p635--entityref.md>EntityRef</a></span> <span style="font-weight:bold">TargetEntityRef</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint로 연결할 Entity를 설정합니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">WeldJoint</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">기본값으로 WeldJoint를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">WeldJoint</span>(<span style="color:#3167ad">WeldJoint</span> <span style="font-weight:normal">joint</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 joint와 동일한 값으로 WeldJoint를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=803 -->
