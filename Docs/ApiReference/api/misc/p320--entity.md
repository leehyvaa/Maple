---
id: 320
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Entity"
content_sha256: 698441b453738dff1bd045808452ef799ed076a2b9f3291231af9fbb3a8f5fd8
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 70
html_tables: 70
type_badges: []
full_official_content: true
---

# Entity

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Entity`
- 분류: `Misc / Entity`
- 페이지 ID: `320`
- 멤버 행: `70`
- 원문 HTML 표: `70`
- 섹션별 멤버: `Properties` 15, `Methods` 24, `Events` 31
- 배지: `ReadOnly` 10, `ControlOnly` 8, `Deprecated` 1

## 소스

[원본 API JSON](../../_source/api/p320.json) · [원본 content](../../_source/pages/p320.md) · [원본 info](../../_source/info/p320.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Entity)

## 멤버 빠른 찾기

<a id="member-readonlylist-entity-children-0001-3954c71d"></a>
### `ReadOnlyList<Entity> Children`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티의 자식 리스트입니다.

<a id="member-entity-currentmap-0002-45597b2e"></a>
### `Entity CurrentMap`
- 종류: `Properties`
- 배지: 없음
- 설명: 엔티티가 속한 맵입니다.

<a id="member-string-currentmapname-0003-86a53141"></a>
### `string CurrentMapName`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티가 속한 맵의 이름입니다.

<a id="member-entity-currentworld-0004-479f78a9"></a>
### `Entity CurrentWorld`
- 종류: `Properties`
- 배지: 없음
- 설명: 엔티티가 속한 월드 Entity입니다.

<a id="member-boolean-enable-0005-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties`
- 배지: 없음
- 설명: 엔티티가 활성화되어 있는지 여부입니다.

<a id="member-boolean-enabledinhierarchy-0006-ab1c208a"></a>
### `boolean EnabledInHierarchy`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티가 계층 구조에 활성화되어 있는지 여부입니다.

<a id="member-string-id-0007-235956cb"></a>
### `string Id`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티의 식별자입니다.

<a id="member-boolean-localize-0008-0d1c92a4"></a>
### `boolean Localize`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티의 로컬화 여부입니다.

<a id="member-model-model-0009-3bc2157f"></a>
### `Model Model`
- 종류: `Properties`
- 배지: 없음
- 설명: 이 엔티티의 모델입니다.

<a id="member-string-name-0010-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 이 엔티티의 이름입니다.

<a id="member-string-ownerid-0011-53ededb2"></a>
### `string OwnerId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티를 소유한 주인의 Id입니다.

<a id="member-entity-parent-0012-581f006b"></a>
### `Entity Parent`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티의 부모 엔티티입니다.

<a id="member-string-path-0013-af3c4272"></a>
### `string Path`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티의 경로입니다.

<a id="member-boolean-visible-0014-0f4430b3"></a>
### `boolean Visible`
- 종류: `Properties`
- 배지: 없음
- 설명: 엔티티가 보이는지 여부입니다.

<a id="member-boolean-visibleinhierarchy-0015-d3848fe9"></a>
### `boolean VisibleInHierarchy`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 엔티티가 계층 구조에서 보이는지 여부입니다.

<a id="member-component-addcomponent-string-typename-0016-0e24fbe9"></a>
### `Component AddComponent(string typename)`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: typename에 해당하는 컴포넌트를 추가합니다.

<a id="member-component-addcomponent-type-componenttype-0017-37dac581"></a>
### `Component AddComponent(Type componentType)`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: componentType에 해당하는 컴포넌트를 추가합니다.

<a id="member-void-attachchild-entity-child-0018-cc5dd3e7"></a>
### `void AttachChild(Entity child)`
- 종류: `Methods`
- 배지: 없음
- 설명: child를 이 엔티티의 자식으로 편입시킵니다.

<a id="member-boolean-attachto-entity-parent-0019-6a0363c6"></a>
### `boolean AttachTo(Entity parent)`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: 엔티티를 parent의 자식으로 편입시킵니다.

<a id="member-entity-clone-string-name-0020-3c7e15d2"></a>
### `Entity Clone(string name = "")`
- 종류: `Methods`
- 배지: 없음
- 설명: 엔티티를 복제해 소환합니다.

<a id="member-entity-clone-string-name-boolean-posoffset-true-boolean-dynamic-true-0021-8d0105f8"></a>
### `Entity Clone(string name = "", boolean posOffset = true, boolean dynamic = true)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. 다른 Clone(string) 함수를 사용하세요.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0022-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 엔티티에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0023-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 엔티티에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개변수를 전달받습니다.

<a id="member-boolean-destroy-0024-6956685e"></a>
### `boolean Destroy()`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: 엔티티를 소멸시킵니다.

<a id="member-boolean-destroy-float-delayseconds-0025-1779680b"></a>
### `boolean Destroy(float delaySeconds)`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: 엔티티를 delaySeconds(초) 후 소멸시킵니다.

<a id="member-boolean-detach-0026-6a7862bb"></a>
### `boolean Detach()`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: 엔티티를 부모로부터 떼내어 현재 속한 맵의 자식으로 편입시킵니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0027-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0028-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-entity-getchild-string-id-boolean-recursive-false-0029-7eb129f0"></a>
### `Entity GetChild(string id, boolean recursive = false)`
- 종류: `Methods`
- 배지: 없음
- 설명: id를 통해 해당하는 자식을 찾아 반환합니다.

<a id="member-entity-getchildbyname-string-name-boolean-recursive-false-0030-7b3ce9e0"></a>
### `Entity GetChildByName(string name, boolean recursive = false)`
- 종류: `Methods`
- 배지: 없음
- 설명: name에 해당하는 이름인 자식 엔티티를 찾아 반환합니다.

<a id="member-table-component-getchildcomponentsbytypename-string-typename-boolean-recursive-f-0031-4bc6157d"></a>
### `table<Component> GetChildComponentsByTypeName(string typename, boolean recursive = false)`
- 종류: `Methods`
- 배지: 없음
- 설명: 자식들이 가진 컴포넌트 중 typename에 해당하는 타입의 컴포넌트들을 찾아 반환합니다.

<a id="member-component-getcomponent-string-typename-0032-b15067d5"></a>
### `Component GetComponent(string typename)`
- 종류: `Methods`
- 배지: 없음
- 설명: 타입의 이름이 typename인 컴포넌트를 찾아 반환합니다.

<a id="member-component-getcomponent-type-componenttype-0033-2ece5a47"></a>
### `Component GetComponent(Type componentType)`
- 종류: `Methods`
- 배지: 없음
- 설명: componentType을 찾아 반환합니다.

<a id="member-component-getfirstchildcomponentbytypename-string-typename-boolean-recursive-fal-0034-84111736"></a>
### `Component GetFirstChildComponentByTypeName(string typename, boolean recursive = false)`
- 종류: `Methods`
- 배지: 없음
- 설명: 자식들의 컴포넌트 중 타입이 typename인 첫 번째 컴포넌트를 찾아 반환합니다.

<a id="member-boolean-removecomponent-string-typename-0035-7c6c5a73"></a>
### `boolean RemoveComponent(string typename)`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: typename에 해당하는 컴포넌트를 제거합니다.

<a id="member-boolean-removecomponent-type-componenttype-0036-0bc85631"></a>
### `boolean RemoveComponent(Type componentType)`
- 종류: `Methods`
- 배지: `ControlOnly`
- 설명: componentType에 해당하는 컴포넌트를 제거합니다.

<a id="member-void-sendevent-eventtype-sendevent-0037-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<a id="member-void-setenable-boolean-enable-boolean-reset-false-boolean-shouldsync-true-0038-33f51354"></a>
### `void SetEnable(boolean enable, boolean reset = false, boolean shouldSync = true)`
- 종류: `Methods`
- 배지: 없음
- 설명: 활성화 여부를 설정합니다. reset이 true일 경우 기존 활성화 여부와 설정할 값이 같더라도 활성화 이벤트를 처리합니다. shouldSync가 true일 경우, 활성화 여부를 동기화합니다.

<a id="member-void-setvisible-boolean-visible-boolean-reset-false-boolean-shouldsync-true-0039-1795e04c"></a>
### `void SetVisible(boolean visible, boolean reset = false, boolean shouldSync = true)`
- 종류: `Methods`
- 배지: 없음
- 설명: 보임 여부를 설정합니다. reset이 true일 경우 기존 보임 여부와 설정할 값이 같더라도 보임 이벤트를 처리합니다. shouldSync가 true일 경우, 보임 여부를 동기화합니다.

<a id="member-componentenabledinhierarchychangedevent-0040-dfdec9b1"></a>
### `ComponentEnabledInHierarchyChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 컴포넌트의 EnableInHierarchy가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-entityaddchildrenevent-0041-0d03b582"></a>
### `EntityAddChildrenEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티에 자식 엔티티가 추가되었을 때 발생하는 이벤트입니다.

<a id="member-entitybeginplayevent-0042-fcc08b71"></a>
### `EntityBeginPlayEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 BeginPlay 시점에 발생하는 이벤트입니다.

<a id="member-entitychangedparentevent-0043-b3b2cbc4"></a>
### `EntityChangedParentEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 부모 엔티티가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-entityenabledinhierarchychangedevent-0044-2092a8fb"></a>
### `EntityEnabledInHierarchyChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 EnabledInHierarchy가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-entityendplayevent-0045-c6cc482d"></a>
### `EntityEndPlayEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 EndPlay 시점에 발생하는 이벤트입니다.

<a id="member-entityfinishedconstructevent-0046-725a7c9c"></a>
### `EntityFinishedConstructEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 구성이 완료되었을 때 발생하는 이벤트입니다.

<a id="member-entitymapchangedevent-0047-bc5238f1"></a>
### `EntityMapChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 속한 맵이 변경되었을 때 발생하는 이벤트입니다.

<a id="member-entitypostaddorigincomponentsevent-0048-536ccf4e"></a>
### `EntityPostAddOriginComponentsEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 원본 모델의 컴포넌트들을 추가한 후 발생하는 이벤트입니다.

<a id="member-entitypostapplychangedpropertiesevent-0049-b798ea51"></a>
### `EntityPostApplyChangedPropertiesEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 변경된 프로퍼티들의 값이 적용된 이후 발생하는 이벤트입니다.

<a id="member-entitypostattachentityevent-0050-4ba53cfa"></a>
### `EntityPostAttachEntityEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 다른 엔티티에게로 붙을 때 발생하는 이벤트입니다. EntityChangedParentEvent로 대체 사용을 권장합니다.

<a id="member-entitypostchangedpathevent-0051-8807915d"></a>
### `EntityPostChangedPathEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 경로가 변경된 이후 발생하는 이벤트입니다.

<a id="member-entitypostdeserializecomponentsevent-0052-274de401"></a>
### `EntityPostDeserializeComponentsEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 역직렬화가 끝난 이후 발생하는 이벤트입니다.

<a id="member-entitypostfilloriginpropertiesevent-0053-5cd3c0a0"></a>
### `EntityPostFillOriginPropertiesEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 원본 모델의 프로퍼티 값이 채워진 이후 발생하는 이벤트입니다.

<a id="member-entitypostinitadditionalcomponentsevent-0054-a3c4190e"></a>
### `EntityPostInitAdditionalComponentsEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 추가적인 컴포넌트들이 초기화된 이후 발생하는 이벤트입니다.

<a id="member-entitypostinitsyncedevent-0055-363c8b8b"></a>
### `EntityPostInitSyncedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 InitSynced가 완료된 이후 발생하는 이벤트입니다.

<a id="member-entitypostinitsyncevent-0056-820dd505"></a>
### `EntityPostInitSyncEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 InitSync가 완료된 이후 발생하는 이벤트입니다.

<a id="member-entitypostmodelsetevent-0057-ee2c4177"></a>
### `EntityPostModelSetEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 대상 Model 설정 후 발생하는 이벤트입니다.

<a id="member-entitypostoriginsetevent-0058-51d31958"></a>
### `EntityPostOriginSetEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 원본 모델이 설정된 이후 발생하는 이벤트입니다.

<a id="member-entityposttransforminitevent-0059-a2f273bd"></a>
### `EntityPostTransformInitEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 Transform 초기화가 끝난 이후 발생하는 이벤트입니다.

<a id="member-entitypreapplychangedpropertiesevent-0060-910a84d1"></a>
### `EntityPreApplyChangedPropertiesEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 변경된 프로퍼티들의 값이 적용되기 이전에 발생하는 이벤트입니다.

<a id="member-entitypreattachentityevent-0061-29846433"></a>
### `EntityPreAttachEntityEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 다른 엔티티에게로 붙기 이전에 발생하는 이벤트입니다.

<a id="member-entitypredeserializecomponentsevent-0062-3038f2e9"></a>
### `EntityPreDeserializeComponentsEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 역직렬화가 시작되기 이전에 발생하는 이벤트입니다.

<a id="member-entityprefilloriginpropertiesevent-0063-de9d6d0d"></a>
### `EntityPreFillOriginPropertiesEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 원본 모델의 프로퍼티 값이 채워지기 전 발생하는 이벤트입니다.

<a id="member-entitypreinitadditionalcomponentsevent-0064-a3661b6d"></a>
### `EntityPreInitAdditionalComponentsEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 추가적인 컴포넌트들이 초기화되기 이전에 발생하는 이벤트입니다.

<a id="member-entitypreinitsyncevent-0065-2a019b26"></a>
### `EntityPreInitSyncEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 InitSync가 시작되기 이전 발생하는 이벤트입니다.

<a id="member-entitypretransforminitevent-0066-0a936280"></a>
### `EntityPreTransformInitEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 Transform 초기화 이전 발생하는 이벤트입니다.

<a id="member-entityremovechildrenevent-0067-cc880ab5"></a>
### `EntityRemoveChildrenEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 자식 엔티티가 제거된 이후 발생하는 이벤트입니다.

<a id="member-entitysaveloadevent-0068-4676c102"></a>
### `EntitySaveLoadEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 제작자가 사용할 수 없는 기능입니다.

<a id="member-entityvisibleinhierarchychangedevent-0069-355dfa12"></a>
### `EntityVisibleInHierarchyChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티의 VisibleInHierarchy가 변경되었을 때 발생하는 이벤트입니다.

<a id="member-entityworldchangedevent-0070-2ec4c53f"></a>
### `EntityWorldChangedEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 속한 월드가 변경될 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=320 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

MSW 내에서 존재하는 객체입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1024--readonlylist-1.md>ReadOnlyList&lt;Entity&gt;</a></span> <span style="font-weight:bold">Children</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 자식 리스트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Entity</span> <span style="font-weight:bold">CurrentMap</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 속한 맵입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">CurrentMapName</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 속한 맵의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Entity</span> <span style="font-weight:bold">CurrentWorld</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 속한 월드 Entity입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 활성화되어 있는지 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnabledInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 계층 구조에 활성화되어 있는지 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Id</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 식별자입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Localize</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 로컬화 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Model</span> <span style="font-weight:bold">Model</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 엔티티의 모델입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 엔티티의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">OwnerId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 소유한 주인의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">Entity</span> <span style="font-weight:bold">Parent</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 부모 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Path</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 경로입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Visible</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 보이는지 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">VisibleInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 계층 구조에서 보이는지 여부입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">AddComponent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">typename</span>) <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">typename에 해당하는 컴포넌트를 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">AddComponent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">componentType</span>) <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">componentType에 해당하는 컴포넌트를 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AttachChild</span>(<span style="color:#3167ad"><span style="color:#3167ad">Entity</span></span> <span style="font-weight:normal">child</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">child를 이 엔티티의 자식으로 편입시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">AttachTo</span>(<span style="color:#3167ad"><span style="color:#3167ad">Entity</span></span> <span style="font-weight:normal">parent</span>) <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 parent의 자식으로 편입시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Entity</span></span> <span style="font-weight:bold">Clone</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span> = <span style="font-weight:normal">""</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 복제해 소환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Entity</span></span> <span style="font-weight:bold">Clone</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">posOffset</span> = <span style="font-weight:normal">true</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">dynamic</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 다른 Clone(string) 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 엔티티에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 엔티티에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Destroy</span>() <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 소멸시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Destroy</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">delaySeconds</span>) <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 delaySeconds(초) 후 소멸시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Detach</span>() <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티를 부모로부터 떼내어 현재 속한 맵의 자식으로 편입시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Entity</span></span> <span style="font-weight:bold">GetChild</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">id</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">recursive</span> = <span style="font-weight:normal">false</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">id를 통해 해당하는 자식을 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">Entity</span></span> <span style="font-weight:bold">GetChildByName</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">recursive</span> = <span style="font-weight:normal">false</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">name에 해당하는 이름인 자식 엔티티를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">GetChildComponentsByTypeName</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">typename</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">recursive</span> = <span style="font-weight:normal">false</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자식들이 가진 컴포넌트 중 typename에 해당하는 타입의 컴포넌트들을 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">GetComponent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">typename</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 typename인 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">GetComponent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">componentType</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">componentType을 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:bold">GetFirstChildComponentByTypeName</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">typename</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">recursive</span> = <span style="font-weight:normal">false</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자식들의 컴포넌트 중 타입이 typename인 첫 번째 컴포넌트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">RemoveComponent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">typename</span>) <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">typename에 해당하는 컴포넌트를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">RemoveComponent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">componentType</span>) <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" title="조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">componentType에 해당하는 컴포넌트를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetEnable</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">enable</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">reset</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">shouldSync</span> = <span style="font-weight:normal">true</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">활성화 여부를 설정합니다. reset이 true일 경우 기존 활성화 여부와 설정할 값이 같더라도 활성화 이벤트를 처리합니다. shouldSync가 true일 경우, 활성화 여부를 동기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetVisible</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">visible</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">reset</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">shouldSync</span> = <span style="font-weight:normal">true</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">보임 여부를 설정합니다. reset이 true일 경우 기존 보임 여부와 설정할 값이 같더라도 보임 이벤트를 처리합니다. shouldSync가 true일 경우, 보임 여부를 동기화합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1326--componentenabledinhierarchychangedevent.md>ComponentEnabledInHierarchyChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트의 EnableInHierarchy가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p514--entityaddchildrenevent.md>EntityAddChildrenEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티에 자식 엔티티가 추가되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p502--entitybeginplayevent.md>EntityBeginPlayEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 BeginPlay 시점에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p495--entitychangedparentevent.md>EntityChangedParentEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 부모 엔티티가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1205--entityenabledinhierarchychangedevent.md>EntityEnabledInHierarchyChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 EnabledInHierarchy가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p516--entityendplayevent.md>EntityEndPlayEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 EndPlay 시점에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p496--entityfinishedconstructevent.md>EntityFinishedConstructEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 구성이 완료되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p521--entitymapchangedevent.md>EntityMapChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 속한 맵이 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p515--entitypostaddorigincomponentsevent.md>EntityPostAddOriginComponentsEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 원본 모델의 컴포넌트들을 추가한 후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p504--entitypostapplychangedpropertiesevent.md>EntityPostApplyChangedPropertiesEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 변경된 프로퍼티들의 값이 적용된 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p518--entitypostattachentityevent.md>EntityPostAttachEntityEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 다른 엔티티에게로 붙을 때 발생하는 이벤트입니다. EntityChangedParentEvent로 대체 사용을 권장합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p499--entitypostchangedpathevent.md>EntityPostChangedPathEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 경로가 변경된 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p523--entitypostdeserializecomponentsevent.md>EntityPostDeserializeComponentsEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 역직렬화가 끝난 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p508--entitypostfilloriginpropertiesevent.md>EntityPostFillOriginPropertiesEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 원본 모델의 프로퍼티 값이 채워진 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p519--entitypostinitadditionalcomponentsevent.md>EntityPostInitAdditionalComponentsEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 추가적인 컴포넌트들이 초기화된 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p522--entitypostinitsyncedevent.md>EntityPostInitSyncedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 InitSynced가 완료된 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p505--entitypostinitsyncevent.md>EntityPostInitSyncEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 InitSync가 완료된 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p527--entitypostmodelsetevent.md>EntityPostModelSetEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 대상 Model 설정 후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p513--entitypostoriginsetevent.md>EntityPostOriginSetEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 원본 모델이 설정된 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p510--entityposttransforminitevent.md>EntityPostTransformInitEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 Transform 초기화가 끝난 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p520--entitypreapplychangedpropertiesevent.md>EntityPreApplyChangedPropertiesEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 변경된 프로퍼티들의 값이 적용되기 이전에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p507--entitypreattachentityevent.md>EntityPreAttachEntityEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 다른 엔티티에게로 붙기 이전에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p501--entitypredeserializecomponentsevent.md>EntityPreDeserializeComponentsEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 역직렬화가 시작되기 이전에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p512--entityprefilloriginpropertiesevent.md>EntityPreFillOriginPropertiesEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 원본 모델의 프로퍼티 값이 채워지기 전 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p509--entitypreinitadditionalcomponentsevent.md>EntityPreInitAdditionalComponentsEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 추가적인 컴포넌트들이 초기화되기 이전에 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p500--entitypreinitsyncevent.md>EntityPreInitSyncEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 InitSync가 시작되기 이전 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p506--entitypretransforminitevent.md>EntityPreTransformInitEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 Transform 초기화 이전 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p525--entityremovechildrenevent.md>EntityRemoveChildrenEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 자식 엔티티가 제거된 이후 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p511--entitysaveloadevent.md>EntitySaveLoadEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">제작자가 사용할 수 없는 기능입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1201--entityvisibleinhierarchychangedevent.md>EntityVisibleInHierarchyChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티의 VisibleInHierarchy가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p526--entityworldchangedevent.md>EntityWorldChangedEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 속한 월드가 변경될 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=320 -->
