---
id: 916
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RigidbodyDetachEvent"
content_sha256: a0f531511842d194a1f3362ffa9208cc4d0a8bac03836136e85a11179b8029bb
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# RigidbodyDetachEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RigidbodyDetachEvent`
- 분류: `Events / RigidbodyDetachEvent`
- 페이지 ID: `916`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p916.json) · [원본 content](../../_source/pages/p916.md) · [원본 info](../../_source/info/p916.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RigidbodyDetachEvent)

## 멤버 빠른 찾기

<a id="member-entity-detachedentity-0001-23bc911f"></a>
### `Entity DetachedEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: 떼어진 엔티티입니다.

<a id="member-rigidbodydetachevent-entity-detachedentity-nil-0002-fd66f1f3"></a>
### `RigidbodyDetachEvent(Entity detachedEntity = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 RigidbodyDetachEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=916 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티가 RigidbodyComponent:Detach()를 통해 Attach 상태가 해제될 때 발생하는 이벤트입니다. 플레이어는 클라이언트에서 발생하고, 그 외의 엔티티는 서버 공간에서 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* RigidbodyComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">DetachedEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">떼어진 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">RigidbodyDetachEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">detachedEntity</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 RigidbodyDetachEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=916 -->
