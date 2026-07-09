---
id: 778
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/PrismaticJointComponent"
content_sha256: 9146eb74367039d46b0f8bc30d3000cddfc4490df073d21929358afd421d77ae
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 19
html_tables: 19
type_badges: []
full_official_content: true
---

# PrismaticJointComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PrismaticJointComponent`
- 분류: `Components / PrismaticJointComponent`
- 페이지 ID: `778`
- 멤버 행: `19`
- 원문 HTML 표: `19`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 4, `Methods` 15
- 배지: `Sync` 2, `ReadOnly` 3, `HideFromInspector` 1

## 소스

[원본 API JSON](../../_source/api/p778.json) · [원본 content](../../_source/pages/p778.md) · [원본 info](../../_source/info/p778.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/PrismaticJointComponent)

## 멤버 빠른 찾기

<a id="member-synclist-prismaticjoint-joints-0001-c8b37e59"></a>
### `SyncList<PrismaticJoint> Joints`
- 종류: `Properties`
- 배지: `Sync`, `ReadOnly`
- 설명: Joint의 정보를 설정합니다.

<a id="member-boolean-enable-0002-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0003-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0004-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-int32-addjoint-entity-targetentity-vector2-localanchora-vector2-localanchorb-vec-0005-2aebbcf4"></a>
### `int32 AddJoint(Entity targetEntity, Vector2 localAnchorA, Vector2 localAnchorB, Vector2 localAxis)`
- 종류: `Methods`
- 배지: 없음
- 설명: Joint를 추가합니다. 성공 시 index, 실패 시 -1을 반환합니다

<a id="member-void-destroyjoint-int32-index-0006-e452ecbe"></a>
### `void DestroyJoint(int32 index)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint를 제거합니다.

<a id="member-int32-getjointscount-0007-adff142a"></a>
### `int32 GetJointsCount()`
- 종류: `Methods`
- 배지: 없음
- 설명: joint 수를 반환합니다.

<a id="member-void-setcollideconnected-int32-index-boolean-collideconnected-0008-04445e74"></a>
### `void SetCollideConnected(int32 index, boolean collideConnected)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 CollideConnected 값을 설정합니다.

<a id="member-void-setlocalanchora-int32-index-vector2-localanchora-0009-b3b052d1"></a>
### `void SetLocalAnchorA(int32 index, Vector2 localAnchorA)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 LocalAnchorA 값을 설정합니다.

<a id="member-void-setlocalanchorb-int32-index-vector2-localanchorb-0010-0f4c2cc1"></a>
### `void SetLocalAnchorB(int32 index, Vector2 localAnchorB)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 LocalAnchorB 값을 설정합니다.

<a id="member-void-setlocalaxis-int32-index-vector2-localaxis-0011-b9e63123"></a>
### `void SetLocalAxis(int32 index, Vector2 localAxis)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 LocalAxis 값을 설정합니다.

<a id="member-void-setlowertranslation-int32-index-float-lowertranslation-0012-1fd3b60c"></a>
### `void SetLowerTranslation(int32 index, float lowerTranslation)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 LowerTranslation 값을 설정합니다.

<a id="member-void-setmaxmotorforce-int32-index-float-maxmotorforce-0013-2c4a5c45"></a>
### `void SetMaxMotorForce(int32 index, float maxMotorForce)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 MaxMotorForce 값을 설정합니다.

<a id="member-void-setmotorenable-int32-index-boolean-enable-0014-c3f33532"></a>
### `void SetMotorEnable(int32 index, boolean enable)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 MotorEnable 값을 설정합니다.

<a id="member-void-setmotorspeed-int32-index-float-speed-0015-b7215063"></a>
### `void SetMotorSpeed(int32 index, float speed)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 MotorSpeed 값을 설정합니다.

<a id="member-void-setuppertranslation-int32-index-float-uppertranslation-0016-4744db4e"></a>
### `void SetUpperTranslation(int32 index, float upperTranslation)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 UpperTranslation 값을 설정합니다.

<a id="member-void-setuselimits-int32-index-boolean-uselimits-0017-ff456ecf"></a>
### `void SetUseLimits(int32 index, boolean useLimits)`
- 종류: `Methods`
- 배지: 없음
- 설명: 순번이 index에 해당하는 Joint의 UseLimits 값을 설정합니다.

<a id="member-boolean-isclient-0018-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0019-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=778 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

PrismaticJoint를 생성, 삭제할 수 있습니다. 연결된 강체가 특정 축 방향으로만 상대적 이동하도록 제한할 수 있습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1018--synclist-1.md>SyncList&lt;PrismaticJoint&gt;</a></span> <span style="font-weight:bold">Joints</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint의 정보를 설정합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">AddJoint</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">localAnchorA</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">localAnchorB</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">localAxis</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Joint를 추가합니다. 성공 시 index, 실패 시 -1을 반환합니다 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DestroyJoint</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">GetJointsCount</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">joint 수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetCollideConnected</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">collideConnected</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 CollideConnected 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetLocalAnchorA</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">localAnchorA</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 LocalAnchorA 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetLocalAnchorB</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">localAnchorB</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 LocalAnchorB 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetLocalAxis</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">localAxis</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 LocalAxis 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetLowerTranslation</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">lowerTranslation</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 LowerTranslation 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetMaxMotorForce</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">maxMotorForce</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 MaxMotorForce 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetMotorEnable</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">enable</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 MotorEnable 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetMotorSpeed</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">speed</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 MotorSpeed 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetUpperTranslation</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">upperTranslation</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 UpperTranslation 값을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetUseLimits</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">useLimits</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">순번이 index에 해당하는 Joint의 UseLimits 값을 설정합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Examples 

W, S를 누르면 SetMotorSpeed 값을 변경합니다. `PrismaticJointComponent`의 `UpperTranslation`, `LowerTranslation`의 값만큼만 TargetEntityRef로 설정한 Entity가 올라가고 내려갑니다.


#### SetMotorSpeed

```lua
Method:
[server]
void GoUp ()
{
	self.Entity.PrismaticJointComponent:SetMotorSpeed(1, 3)
}

[server]
void GoDown ()
{
	self.Entity.PrismaticJointComponent:SetMotorSpeed(1, -3)
}


Event Handler:
[service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: InputService
	-- Space: Client
	---------------------------------------------------------
	
	-- Parameters
	local key = event.key
	---------------------------------------------------------
	if key == KeyboardKey.W then
		self:GoUp()
	elseif key == KeyboardKey.S then
		self:GoDown()
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=../services/p306--inputservice.md>InputService</a></span>
* [다양한 물리 joint 활용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p760.md)
* [물리 사용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p757.md)
* [엔티티에 물리 적용하기 ](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p761.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=778 -->
