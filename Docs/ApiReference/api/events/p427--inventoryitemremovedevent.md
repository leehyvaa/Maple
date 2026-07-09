---
id: 427
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/InventoryItemRemovedEvent"
content_sha256: 952178e300138b404f613487f6631902e0c497604b96390fa1a044baaf116aa7
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# InventoryItemRemovedEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `InventoryItemRemovedEvent`
- 분류: `Events / InventoryItemRemovedEvent`
- 페이지 ID: `427`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 상속 출처: `InventoryItemEvent`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p427.json) · [원본 content](../../_source/pages/p427.md) · [원본 info](../../_source/info/p427.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/InventoryItemRemovedEvent)

## 멤버 빠른 찾기

<a id="member-entity-entity-0001-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `InventoryItemEvent`
- 배지: 없음
- 설명: 발생된 Inventory의 엔티티입니다.

<a id="member-list-item-items-0002-4dc372a0"></a>
### `List<Item> Items`
- 종류: `Properties` · 상속: `InventoryItemEvent`
- 배지: 없음
- 설명: 갱신된 Item의 리스트입니다.

<a id="member-inventoryitemremovedevent-entity-inventoryentity-nil-list-item-items-nil-0003-db77fd40"></a>
### `InventoryItemRemovedEvent(Entity inventoryEntity = nil, List<Item> items = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 InventoryItemRemovedEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=427 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

인벤토리의 아이템이 제거되었을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* InventoryComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties

##### inherited from InventoryItemEvent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">발생된 Inventory의 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1012--list-1.md>List&lt;Item&gt;</a></span> <span style="font-weight:bold">Items</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">갱신된 Item의 리스트입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">InventoryItemRemovedEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">inventoryEntity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">List&lt;Item&gt;</span> <span style="font-weight:normal">items</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 InventoryItemRemovedEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=427 -->
