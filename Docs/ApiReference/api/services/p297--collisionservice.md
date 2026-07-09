---
id: 297
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/CollisionService"
content_sha256: 5d537bef0e319b79eb9b5875835bcf512ad7f544fcad8ea6e7d69a75accc25e2
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 10
html_tables: 10
type_badges: []
full_official_content: true
---

# CollisionService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `CollisionService`
- 분류: `Services / CollisionService`
- 페이지 ID: `297`
- 멤버 행: `10`
- 원문 HTML 표: `10`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 10
- 배지: `Deprecated` 1

## 소스

[원본 API JSON](../../_source/api/p297.json) · [원본 content](../../_source/pages/p297.md) · [원본 info](../../_source/info/p297.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/CollisionService)

## 멤버 빠른 찾기

<a id="member-table-collisiongroup-getcollisiongroupswith-collisiongroup-filtercollisiongroup-0001-aa25b383"></a>
### `table<CollisionGroup> GetCollisionGroupsWith(CollisionGroup filterCollisionGroup)`
- 종류: `Methods`
- 배지: 없음
- 설명: filterCollisionGroup과 충돌하는 충돌 그룹들을 테이블로 얻어옵니다.

<a id="member-collisionmapservice-getmapservicefor-entity-entity-0002-ab0ec862"></a>
### `CollisionMapService GetMapServiceFor(Entity entity)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. GetSimulator(Entity) 함수를 사용하세요.

<a id="member-collisionsimulator-getsimulator-entity-entity-0003-f0e517b5"></a>
### `CollisionSimulator GetSimulator(Entity entity)`
- 종류: `Methods`
- 배지: 없음
- 설명: 엔티티를 담당하는 CollisionSimulator를 얻습니다.

<a id="member-collisionsimulator-getsimulator-string-mapname-0004-0d1d25a4"></a>
### `CollisionSimulator GetSimulator(string mapName)`
- 종류: `Methods`
- 배지: 없음
- 설명: mapName에 해당하는 맵의 CollisionSimulator를 얻습니다.

<a id="member-boolean-iscollidablebetweencollisiongroups-collisiongroup-collisiongroup1-collis-0005-340d77f3"></a>
### `boolean IsCollidableBetweenCollisionGroups(CollisionGroup collisionGroup1, CollisionGroup collisionGroup2)`
- 종류: `Methods`
- 배지: 없음
- 설명: 입력한 두 충돌 그룹이 서로 충돌하는지 여부를 확인합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0006-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0007-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0008-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0009-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0010-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=297 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

충돌 관련 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;CollisionGroup&gt;</a></span></span> <span style="font-weight:bold">GetCollisionGroupsWith</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">filterCollisionGroup</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">filterCollisionGroup과 충돌하는 충돌 그룹들을 테이블로 얻어옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p630--collisionmapservice.md>CollisionMapService</a></span></span> <span style="font-weight:bold">GetMapServiceFor</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. GetSimulator(Entity) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p631--collisionsimulator.md>CollisionSimulator</a></span></span> <span style="font-weight:bold">GetSimulator</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 담당하는 CollisionSimulator를 얻습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p631--collisionsimulator.md>CollisionSimulator</a></span></span> <span style="font-weight:bold">GetSimulator</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">mapName에 해당하는 맵의 CollisionSimulator를 얻습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsCollidableBetweenCollisionGroups</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup1</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup2</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 두 충돌 그룹이 서로 충돌하는지 여부를 확인합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

엔티티 주위 반경 1 이내에 있는 `TriggerComponent`를 찾아 엔티티 이름을 출력하는 예제입니다. `CollisionService`를 이용해 엔티티가 속한 맵의 `CollisionSimulator`를 얻어올 수 있습니다.

```lua
Method:
[server only]
void OnBeginPlay ()
{
        local simulator = _CollisionService:GetSimulator(self.Entity)
        local transform = self.Entity.TransformComponent
         
        -- TriggerComponent의 충돌 그룹 기본값은 'TriggerBox'입니다.
        local overlaps = simulator:OverlapCircleAll("TriggerBox", transform.WorldPosition:ToVector2(), 1)
 
        for i = 1, #overlaps do
            local trigger = overlaps[i]
 
            if trigger.Entity == self.Entity then
                continue
            end
 
            if trigger.EnableInHierarchy == false then
                continue
            end
 
            log (trigger.Entity.Name)
        end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p475--triggercomponent.md>TriggerComponent</a></span>
* <span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span>
* <span style="color:#3167ad"><a href=../misc/p631--collisionsimulator.md>CollisionSimulator</a></span>
* [엔티티의 충돌](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p175.md)
* [충돌 그룹 만들기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p754.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=297 -->
