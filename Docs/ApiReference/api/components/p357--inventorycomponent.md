---
id: 357
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/InventoryComponent"
content_sha256: aea9d638a1a31bb5d095ccb4e939bce27739f0bdb935a8455ff6fba3462e3411
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 12
html_tables: 12
type_badges: []
full_official_content: true
---

# InventoryComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `InventoryComponent`
- 분류: `Components / InventoryComponent`
- 페이지 ID: `357`
- 멤버 행: `12`
- 원문 HTML 표: `12`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 4, `Methods` 4, `Events` 4
- 배지: `ReadOnly` 3, `HideFromInspector` 2, `Sync` 1

## 소스

[원본 API JSON](../../_source/api/p357.json) · [원본 content](../../_source/pages/p357.md) · [원본 info](../../_source/info/p357.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/InventoryComponent)

## 멤버 빠른 찾기

<a id="member-boolean-isinitialized-0001-a83fd7b6"></a>
### `boolean IsInitialized`
- 종류: `Properties`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 인벤토리의 초기화가 완료 여부를 확인합니다. 초기화된 이후 InventoryComponent 관련 기능이 정상 작동하게 됩니다.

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

<a id="member-table-item-getitemlist-0005-620cb6be"></a>
### `table<Item> GetItemList()`
- 종류: `Methods`
- 배지: 없음
- 설명: 소유한 아이템들을 가져옵니다.

<a id="member-table-item-getitemswithtype-type-itemtype-0006-5b921647"></a>
### `table<Item> GetItemsWithType(Type itemType)`
- 종류: `Methods`
- 배지: 없음
- 설명: 소유한 아이템들 중 입력한 타입의 아이템을 가져옵니다.

<a id="member-boolean-isclient-0007-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0008-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-inventoryitemaddedevent-0009-48fbceee"></a>
### `InventoryItemAddedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 인벤토리의 아이템이 추가되었을 때 발생하는 이벤트입니다.

<a id="member-inventoryiteminitevent-0010-07f02eb0"></a>
### `InventoryItemInitEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 인벤토리가 초기화되었을 때 발생하는 이벤트입니다. 이 이벤트가 발생한 이후 InventoryComponent 관련 기능이 정상 작동하게 됩니다.

<a id="member-inventoryitemmodifiedevent-0011-c4bcb832"></a>
### `InventoryItemModifiedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 인벤토리의 아이템이 수정되었을 때 발생하는 이벤트입니다.

<a id="member-inventoryitemremovedevent-0012-273ceeda"></a>
### `InventoryItemRemovedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 인벤토리의 아이템이 제거되었을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=357 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

소유한 아이템들을 관리하는 컴포넌트입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsInitialized</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인벤토리의 초기화가 완료 여부를 확인합니다. 초기화된 이후 InventoryComponent 관련 기능이 정상 작동하게 됩니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Item&gt;</a></span></span> <span style="font-weight:bold">GetItemList</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">소유한 아이템들을 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Item&gt;</a></span></span> <span style="font-weight:bold">GetItemsWithType</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">itemType</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">소유한 아이템들 중 입력한 타입의 아이템을 가져옵니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p419--inventoryitemaddedevent.md>InventoryItemAddedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인벤토리의 아이템이 추가되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p436--inventoryiteminitevent.md>InventoryItemInitEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인벤토리가 초기화되었을 때 발생하는 이벤트입니다. 이 이벤트가 발생한 이후 InventoryComponent 관련 기능이 정상 작동하게 됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p445--inventoryitemmodifiedevent.md>InventoryItemModifiedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인벤토리의 아이템이 수정되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p427--inventoryitemremovedevent.md>InventoryItemRemovedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인벤토리의 아이템이 제거되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

인벤토리에 아이템이 추가, 제거되거나 변경 사항이 생기면 `InventoryComponent`는 해당하는 이벤트를 발생시킵니다.
`ItemService`의 예제 코드를 예시로 각 이벤트의 호출 시점을 살펴보면 다음과 같습니다.

```lua
Event Handler:
[self]
HandleTriggerEnterEvent (TriggerEnterEvent event)
{
	-- Parameters
	local TriggerBodyEntity = event.TriggerBodyEntity
	--------------------------------------------------------
	if self:IsClient() then
	    return
	end
	 
	local inventory = self.Entity.InventoryComponent
	local items = inventory:GetItemList()
	 
	if TriggerBodyEntity.Name == "Get Item" then
	    local newItem = _ItemService:CreateItem(TestItem, "Test Item", inventory)
	    newItem.ItemCount = 3
	elseif TriggerBodyEntity.Name == "Give Item" then
	    if #items > 0 then
	        items[1].ItemCount = items[1].ItemCount - 1
	        if items[1].ItemCount == 0 then
	            _ItemService:RemoveItem(items[1])
	        end
	    end
	elseif TriggerBodyEntity.Name == "Trash Can" then
	    if #items > 0 then
	        _ItemService:RemoveItem(items[1])
	    end
	end
}
```

`_ItemService:CreateItem` 함수와 `_ItemService:RemoveItem` 함수로 인해 인벤토리에 아이템이 추가, 제거될 때  
각각 `InventoryItemAddedEvent`, `InventoryItemRemovedEvent` 이벤트가 발생합니다.

```lua
Event Handler:
[self]
HandleInventoryItemAddedEvent (InventoryItemAddedEvent event)
{
	-- Parameters
	local Entity = event.Entity
	local Items = event.Items
	--------------------------------------------------------
	if self:IsServer() then
	    return
	end
	 
	log("[Get Item]")
}

[self]
HandleInventoryItemRemovedEvent (InventoryItemRemovedEvent event)
{
	-- Parameters
	local Entity = event.Entity
	local Items = event.Items
	--------------------------------------------------------
	if self:IsServer() then
	    return
	end
	 
	log("[Item Removed]")
}
```

ItemCount 프로퍼티 값이 변할 때 `InventoryItemModifiedEvent` 이벤트가 발생합니다. 그 외 이벤트가 발생하는 경우는 아래와 같습니다.
* 아이템의 소유자(Owner)가 변경될 때
* 아이템 타입의 프로퍼티 값이 변경될 때

```lua
Event Handler:
[self]
HandleInventoryItemModifiedEvent (InventoryItemModifiedEvent event)
{
	-- Parameters
	local Entity = event.Entity
	local Items = event.Items
	--------------------------------------------------------
	if self:IsServer() then
	    return
	end
	 
	log ("[Give Item]")
}
```
인벤토리는 게임을 나가도 계속 유지됩니다. 게임에 입장하면 발생하는 `InventoryItemInitEvent` 이벤트에서 아이템 목록을 확인합니다.

```lua
Event Handler:
[self]
HandleInventoryItemInitEvent (InventoryItemInitEvent event)
{
	-- Parameters
	local Entity = event.Entity
	local Items = event.Items
	--------------------------------------------------------
	if self:IsServer() then
	    return
	end
	 
	log("[Current Items]")
	for i = 1, #Items do
	    log("Item" .. i .. ": ", Items[i].ItemDataTableName)
	end	
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../events/p419--inventoryitemaddedevent.md>InventoryItemAddedEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p436--inventoryiteminitevent.md>InventoryItemInitEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p445--inventoryitemmodifiedevent.md>InventoryItemModifiedEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p427--inventoryitemremovedevent.md>InventoryItemRemovedEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p430--triggerenterevent.md>TriggerEnterEvent</a></span>
* <span style="color:#3167ad"><a href=../services/p310--itemservice.md>ItemService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=357 -->
