---
id: 959
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RigidbodyClimbableAttachStartEvent"
content_sha256: ddefd3a9c5bcd7d389eb7662e0383240371e7113cecd5a442c97e2218fa99688
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# RigidbodyClimbableAttachStartEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RigidbodyClimbableAttachStartEvent`
- 분류: `Events / RigidbodyClimbableAttachStartEvent`
- 페이지 ID: `959`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p959.json) · [원본 content](../../_source/pages/p959.md) · [원본 info](../../_source/info/p959.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/RigidbodyClimbableAttachStartEvent)

## 멤버 빠른 찾기

<a id="member-entity-attachedentity-0001-25d4ad4d"></a>
### `Entity AttachedEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: Avatar가 탈 사다리, 로프 엔티티입니다.

<a id="member-rigidbodyclimbableattachstartevent-entity-attachedentity-nil-0002-86ef3f9e"></a>
### `RigidbodyClimbableAttachStartEvent(Entity attachedEntity = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 RigidbodyClimbableAttachStartEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=959 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

Avatar가 사다리, 로프를 타기 전에 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* RigidbodyComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">AttachedEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Avatar가 탈 사다리, 로프 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">RigidbodyClimbableAttachStartEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">attachedEntity</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 RigidbodyClimbableAttachStartEvent를 초기화합니다. </td> </tr> </tbody> </table>

# Examples

플레이어가 사다리에 붙을 때 플레이어 엔티티의 자식 오브젝트들 중 `SpriteRendererComponent`를 가지고 있다면 해당 컴포넌트의 레이어도 함께 변경하는 예제입니다.

```lua
Method:
[server]
void ChangedChildSortingLayer (Entity attachedEntity)
{
	for i, j in ipairs(self.Entity:GetChildComponentsByTypeName("SpriteRendererComponent"))  do
		j.Entity.SpriteRendererComponent.SortingLayer =     attachedEntity.ClimbableSpriteRendererComponent.SortingLayer
	end
}

Event Handler:
[self]
HandleRigidbodyClimbableAttachStartEvent (RigidbodyClimbableAttachStartEvent event)
{
	-- Parameters
	local AttachedEntity = event.AttachedEntity
	--------------------------------------------------------
	 
	self:ChangeChildSortingLayer(AttachedEntity)
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p377--climbablespriterenderercomponent.md>ClimbableSpriteRendererComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p385--spriterenderercomponent.md>SpriteRendererComponent</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=959 -->
