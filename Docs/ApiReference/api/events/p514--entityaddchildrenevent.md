---
id: 514
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityAddChildrenEvent"
content_sha256: 7f5ee7621f464c28ccb601983f90777977b4582a8e351597c84ff65d79dc3d7f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# EntityAddChildrenEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `EntityAddChildrenEvent`
- 분류: `Events / EntityAddChildrenEvent`
- 페이지 ID: `514`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 상속 출처: `EntityEventType`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p514.json) · [원본 content](../../_source/pages/p514.md) · [원본 info](../../_source/info/p514.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityAddChildrenEvent)

## 멤버 빠른 찾기

<a id="member-entity-addedchildren-0001-a9bc6829"></a>
### `Entity AddedChildren`
- 종류: `Properties`
- 배지: 없음
- 설명: 추가된 자식 엔티티입니다.

<a id="member-entity-entity-0002-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `EntityEventType`
- 배지: 없음
- 설명: 이벤트를 발생시킨 엔티티입니다.

<a id="member-entityaddchildrenevent-entity-entity-nil-entity-addedchildren-nil-0003-0b2bc173"></a>
### `EntityAddChildrenEvent(Entity entity = nil, Entity addedChildren = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 EntityAddChildrenEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=514 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티에 자식 엔티티가 추가되었을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* MODEntity <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">AddedChildren</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">추가된 자식 엔티티입니다. </td> </tr> </tbody> </table>

##### inherited from EntityEventType:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킨 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">EntityAddChildrenEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Entity</span> <span style="font-weight:normal">addedChildren</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 EntityAddChildrenEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=514 -->
