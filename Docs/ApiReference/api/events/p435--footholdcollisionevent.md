---
id: 435
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/FootholdCollisionEvent"
content_sha256: 88ce3b12a0b2276fc333cb8efcef056b486a4750f6bbfd09e890763d24190b87
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 7
html_tables: 7
type_badges: []
full_official_content: true
---

# FootholdCollisionEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `FootholdCollisionEvent`
- 분류: `Events / FootholdCollisionEvent`
- 페이지 ID: `435`
- 멤버 행: `7`
- 원문 HTML 표: `7`
- 상속 출처: `RigidbodyEvent`
- 섹션별 멤버: `Properties` 6, `Constructors` 1
- 배지: `ReadOnly` 6

## 소스

[원본 API JSON](../../_source/api/p435.json) · [원본 content](../../_source/pages/p435.md) · [원본 info](../../_source/info/p435.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/FootholdCollisionEvent)

## 멤버 빠른 찾기

<a id="member-int32-footholdid-0001-9f511670"></a>
### `int32 FootholdId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 발판의 Id입니다.

<a id="member-vector2-footholdnormal-0002-35013ef4"></a>
### `Vector2 FootholdNormal`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 발판의 법선 방향입니다.

<a id="member-vector2-impactdir-0003-dcd7d9ab"></a>
### `Vector2 ImpactDir`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 충돌 방향을 나타냅니다. 충돌 시의 엔티티 이동 방향입니다.

<a id="member-float-impactforce-0004-b24b16fa"></a>
### `float ImpactForce`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 충돌 시의 엔티티의 이동 속력입니다.

<a id="member-vector2-reflectdir-0005-623bb51b"></a>
### `Vector2 ReflectDir`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 충돌 방향을 발판에 반사시킨 방향입니다.

<a id="member-rigidbodycomponent-rigidbody-0006-e9504ce5"></a>
### `RigidbodyComponent Rigidbody`
- 종류: `Properties` · 상속: `RigidbodyEvent`
- 배지: `ReadOnly`
- 설명: 발생된 엔티티의 RigidbodyComponent입니다.

<a id="member-footholdcollisionevent-rigidbodycomponent-rigidbody-nil-vector2-impactdir-vector-0007-97a86142"></a>
### `FootholdCollisionEvent(RigidbodyComponent rigidbody = nil, Vector2 impactDir = Vector2(0, 0), float impactForce = 0, Vector2 footholdNormal = Vector2(0, 0), Vector2 reflectDir = Vector2(0, 0), int32 footholdId = 0)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 FootholdCollisionEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=435 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

RigidBodyComponent가 발판에 충돌했을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* RigidbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">FootholdId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">발판의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">FootholdNormal</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">발판의 법선 방향입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">ImpactDir</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 방향을 나타냅니다. 충돌 시의 엔티티 이동 방향입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ImpactForce</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 시의 엔티티의 이동 속력입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">ReflectDir</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">충돌 방향을 발판에 반사시킨 방향입니다. </td> </tr> </tbody> </table>

##### inherited from RigidbodyEvent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p378--rigidbodycomponent.md>RigidbodyComponent</a></span> <span style="font-weight:bold">Rigidbody</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">발생된 엔티티의 RigidbodyComponent입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">FootholdCollisionEvent</span>(<span style="color:#3167ad">RigidbodyComponent</span> <span style="font-weight:normal">rigidbody</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">impactDir</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad">float</span> <span style="font-weight:normal">impactForce</span> = <span style="font-weight:normal">0</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">footholdNormal</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">reflectDir</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad">int32</span> <span style="font-weight:normal">footholdId</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 FootholdCollisionEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=435 -->
