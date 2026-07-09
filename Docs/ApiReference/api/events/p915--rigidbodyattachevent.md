---
id: 915
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RigidbodyAttachEvent"
content_sha256: 507bcd89f303afda74fc49191476d02e970e2ce2487be0bafadf068d41262b37
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# RigidbodyAttachEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RigidbodyAttachEvent`
- 분류: `Events / RigidbodyAttachEvent`
- 페이지 ID: `915`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p915.json) · [원본 content](../../_source/pages/p915.md) · [원본 info](../../_source/info/p915.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RigidbodyAttachEvent)

## 멤버 빠른 찾기

<a id="member-entity-attachedentity-0001-25d4ad4d"></a>
### `Entity AttachedEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: 다른 엔티티가 붙을 기준이 되는 엔티티입니다.

<a id="member-vector2-offset-0002-c44c6788"></a>
### `Vector2 Offset`
- 종류: `Properties`
- 배지: 없음
- 설명: AttachedEntity를 기준으로 부착한 엔티티의 Offset을 설정합니다.

<a id="member-rigidbodyattachevent-entity-attachedentity-nil-vector2-offset-nil-0003-dcf41d2f"></a>
### `RigidbodyAttachEvent(Entity attachedEntity = nil, Vector2 offset = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 RigidbodyAttachEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=915 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티가 RigidbodyComponent:AttachTo(string, Vector3)를 통해 특정 엔티티에 붙었을 때 발생하는 이벤트입니다. 플레이어는 클라이언트에서 발생하고, 그 외의 엔티티는 서버 공간에서 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* RigidbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">AttachedEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다른 엔티티가 붙을 기준이 되는 엔티티입니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span> <span style="font-weight:bold">Offset</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">AttachedEntity를 기준으로 부착한 엔티티의 Offset을 설정합니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">RigidbodyAttachEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">attachedEntity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Vector2</span> <span style="font-weight:normal">offset</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 RigidbodyAttachEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=915 -->
