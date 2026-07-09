---
id: 305
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/SpawnService"
content_sha256: 441c33ae38c22c45f456b155955d5a82883882a4d6cc64815b22e7f577ded763
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 10
html_tables: 10
type_badges: []
full_official_content: true
---

# SpawnService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SpawnService`
- 분류: `Services / SpawnService`
- 페이지 ID: `305`
- 멤버 행: `10`
- 원문 HTML 표: `10`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 10
- 배지: `Deprecated` 3

## 소스

[원본 API JSON](../../_source/api/p305.json) · [원본 content](../../_source/pages/p305.md) · [원본 info](../../_source/info/p305.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/SpawnService)

## 멤버 빠른 찾기

<a id="member-entity-clone-string-name-entity-original-entity-parent-nil-boolean-posoffset-tru-0001-2d5602ff"></a>
### `Entity Clone(string name, Entity original, Entity parent = nil, boolean posOffset = true, boolean dynamic = true)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. SpawnByEntity(Entity, string, Vector3, Entity, boolean) 함수를 사용하세요.

<a id="member-entity-spawnbyentity-entity-entity-string-name-vector3-spawnposition-entity-pare-0002-9f7e4061"></a>
### `Entity SpawnByEntity(Entity entity, string name, Vector3 spawnPosition, Entity parent = nil, boolean includeChild = true)`
- 종류: `Methods`
- 배지: 없음
- 설명: entity를 바탕으로 새로운 엔티티를 스폰합니다. name은 스폰할 엔티티의 이름, spawnPosition은 위치, parent는 부모 엔티티입니다. nil이면 entity의 부모 엔티티를 부모로 지정합니다. includeChild가 false면 entity의 자식 엔티티는 스폰되지 않습니다.

<a id="member-entity-spawnbyentitytemplate-entity-entitytemplate-string-name-vector3-spawnposi-0003-334a00fa"></a>
### `Entity SpawnByEntityTemplate(Entity entityTemplate, string name, Vector3 spawnPosition, boolean includeChild = true, boolean dynamic = true, boolean needSync = true, boolean nameEditable = true)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. SpawnByEntity(Entity, string, Vector3, Entity, boolean) 함수를 사용하세요.

<a id="member-entity-spawnbymodelid-string-id-string-name-vector3-spawnposition-entity-parent-0004-2b360263"></a>
### `Entity SpawnByModelId(string id, string name, Vector3 spawnPosition, Entity parent)`
- 종류: `Methods`
- 배지: 없음
- 설명: id에 해당하는 모델을 바탕으로 새로운 엔티티를 스폰합니다. name는 스폰할 모델의 이름, spawnPosition은 위치, parent는 부모 엔티티입니다.

<a id="member-entity-spawnbymodelid-string-id-string-name-vector3-spawnposition-entity-parent--0005-d7839b66"></a>
### `Entity SpawnByModelId(string id, string name, Vector3 spawnPosition, Entity parent, string ownerId, boolean dynamic = true, boolean needSync = true, boolean nameEditable = true)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. SpawnByModelId(string, string, Vector3, Entity) 함수를 사용하세요.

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

<!-- OFFICIAL_CONTENT_START postId=305 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티 스폰 관련 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">Clone</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">original</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parent</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">posOffset</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">dynamic</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. SpawnByEntity(Entity, string, Vector3, Entity, boolean) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">SpawnByEntity</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">spawnPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parent</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeChild</span> = <span style="font-weight:normal">true</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">entity를 바탕으로 새로운 엔티티를 스폰합니다. name은 스폰할 엔티티의 이름, spawnPosition은 위치, parent는 부모 엔티티입니다. nil이면 entity의 부모 엔티티를 부모로 지정합니다. includeChild가 false면 entity의 자식 엔티티는 스폰되지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">SpawnByEntityTemplate</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entityTemplate</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">spawnPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeChild</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">dynamic</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">needSync</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">nameEditable</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. SpawnByEntity(Entity, string, Vector3, Entity, boolean) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">SpawnByModelId</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">id</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">spawnPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">id에 해당하는 모델을 바탕으로 새로운 엔티티를 스폰합니다. name는 스폰할 모델의 이름, spawnPosition은 위치, parent는 부모 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:bold">SpawnByModelId</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">id</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">spawnPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parent</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">ownerId</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">dynamic</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">needSync</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">nameEditable</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. SpawnByModelId(string, string, Vector3, Entity) 함수를 사용하세요. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

엔티티 하나를 복제하고, 복제된 엔티티의 자식 엔티티로 모델을 스폰하는 예제입니다.

```lua
Method:
[server only]
void OnBeginPlay()
{
	local entity = _EntityService:GetEntityByPath("Entity Path")
	local clone1 = _SpawnService:SpawnByEntity(entity, "clone1", Vector3(1, 0, 0))
	 
	local modelId = "Model Entry Id"
	local clone2 = _SpawnService:SpawnByModelId(modelId, "clone2", Vector3(0, 1, 0), clone1)
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p313--entityservice.md>EntityService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=305 -->
