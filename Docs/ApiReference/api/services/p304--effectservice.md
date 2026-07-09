---
id: 304
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/EffectService"
content_sha256: 8923dfdcea1b3edff1ec28160c7b145642b3fd39ff92cd24886792b90d4baf83
info_sha256: d3e1ccf80b5ef948337ea2064543f25cff0292b1fdf242fb48b8729449b598f6
member_rows: 8
html_tables: 8
type_badges: ["Abstract"]
full_official_content: true
---

# EffectService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `EffectService`
- 분류: `Services / EffectService`
- 페이지 ID: `304`
- 멤버 행: `8`
- 원문 HTML 표: `8`
- 타입 배지: `Abstract`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 8

## 소스

[원본 API JSON](../../_source/api/p304.json) · [원본 content](../../_source/pages/p304.md) · [원본 info](../../_source/info/p304.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/EffectService)

## 멤버 빠른 찾기

<a id="member-integer-playeffect-string-animationclipruid-entity-instigator-vector3-position-f-0001-41c768f4"></a>
### `integer PlayEffect(string animationClipRUID, Entity instigator, Vector3 position, float zRotation, Vector3 scale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 맵의 고정된 위치에 이펙트를 재생하고 이펙트를 제거하기 위한 일련 번호를 반환합니다. 이펙트 생성에 실패할 경우 0을 반환합니다. 사용 가능한 옵션은 FlipX, FlipY, SortingLayer, OrderInLayer, Alpha, StartFrameIndex, EndFrameIndex, PlayRate, SyncFlip, Color, MaterialID, IgnoreMapLayerCheck, LitMode가 있습니다.

<a id="member-integer-playeffectattached-string-animationclipruid-entity-parententity-vector3--0002-f1613606"></a>
### `integer PlayEffectAttached(string animationClipRUID, Entity parentEntity, Vector3 localPosition, float localZRotation, Vector3 localScale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: parentEntity에 부착된 이펙트를 재생하고 이펙트를 제거하기 위한 일련 번호를 반환합니다. 이펙트 생성에 실패할 경우 0을 반환합니다. 사용 가능한 옵션은 FlipX, FlipY, SortingLayer, OrderInLayer, Alpha, StartFrameIndex, EndFrameIndex, PlayRate, SyncFlip, Color, MaterialID, IgnoreMapLayerCheck, LitMode가 있습니다.

<a id="member-void-removeeffect-integer-serial-0003-5bbf7a5c"></a>
### `void RemoveEffect(integer serial)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이펙트 재생 시 얻은 일련 번호로 해당 이펙트를 제거합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0004-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0005-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0006-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0007-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0008-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=304 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/641a29bf543a7135-Abstract.svg" alt="Abstract" title="Component 생성이 불가능한 추상화된 API를 의미합니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

이펙트 제어 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlayEffect</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">animationClipRUID</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">instigator</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">zRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">scale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 맵의 고정된 위치에 이펙트를 재생하고 이펙트를 제거하기 위한 일련 번호를 반환합니다. 이펙트 생성에 실패할 경우 0을 반환합니다. 사용 가능한 옵션은 FlipX, FlipY, SortingLayer, OrderInLayer, Alpha, StartFrameIndex, EndFrameIndex, PlayRate, SyncFlip, Color, MaterialID, IgnoreMapLayerCheck, LitMode가 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlayEffectAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">animationClipRUID</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parentEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">localZRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localScale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">parentEntity에 부착된 이펙트를 재생하고 이펙트를 제거하기 위한 일련 번호를 반환합니다. 이펙트 생성에 실패할 경우 0을 반환합니다. 사용 가능한 옵션은 FlipX, FlipY, SortingLayer, OrderInLayer, Alpha, StartFrameIndex, EndFrameIndex, PlayRate, SyncFlip, Color, MaterialID, IgnoreMapLayerCheck, LitMode가 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveEffect</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">serial</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이펙트 재생 시 얻은 일련 번호로 해당 이펙트를 제거합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples
2단 점프와 스킬을 간단하게 만드는 예제입니다.
2단 점프는 공중에서 점프(Alt or Space)를 사용할 때 발동되도록 `InputService`의 이벤트를 사용합니다.  
Q키를 눌렀다가 떼는 순간 스킬을 사용하도록 만들기 위해 `RemoveEffect()`를 사용합니다.

```lua
Property:
[None]
number EffectSerial = 0
  
Event Handler:
[service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	if key == KeyboardKey.Space or key == KeyboardKey.LeftAlt then
		if not self.Entity.RigidbodyComponent:IsOnGround() then
			local lookDirectionX = self.Entity.PlayerControllerComponent.LookDirectionX
			self.Entity.RigidbodyComponent:SetForce(Vector2(lookDirectionX * 5, 3))
		                 
			local options = { ["FlipX"] = lookDirectionX > 0 }
			local pos = self.Entity.TransformComponent.Position
		                 
			_EffectService:PlayEffect("000000", self.Entity, pos, 0, Vector3.one, false, options)
			_EffectService:PlayEffect("000000", self.Entity, pos, 0, Vector3.one, false, options)
		end
	elseif key == KeyboardKey.Q then
		self.EffectSerial = _EffectService:PlayEffectAttached("000000", self.Entity, Vector3.zero, 0, Vector3.one, true)
	end
}
 
[service: InputService]
HandleKeyUpEvent (KeyUpEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	if key == KeyboardKey.Q then
		_EffectService:RemoveEffect(self.EffectSerial)
		             
		local pos = self.Entity.TransformComponent.Position
	
		_EffectService:PlayEffect("000000", self.Entity, pos + Vector3(-4, 0, 0), 0, Vector3.one)
		_EffectService:PlayEffect("000000", self.Entity, pos + Vector3(-2, 0, 0), 0, Vector3.one)
		_EffectService:PlayEffect("000000", self.Entity, pos + Vector3(0, 0, 0), 0, Vector3.one)
		_EffectService:PlayEffect("000000", self.Entity, pos + Vector3(2, 0, 0), 0, Vector3.one)
		_EffectService:PlayEffect("000000", self.Entity, pos + Vector3(4, 0, 0), 0, Vector3.one)
		             
		_EffectService:PlayEffect("000000", self.Entity, pos, 0, Vector3.one)
	end
}
```



# SeeAlso
* <span style="color:#3167ad"><a href=../components/p383--playercontrollercomponent.md>PlayerControllerComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p378--rigidbodycomponent.md>RigidbodyComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=../events/p426--keyupevent.md>KeyUpEvent</a></span>
* [스킬 이펙트를 뿌려보자!](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p70.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=304 -->
