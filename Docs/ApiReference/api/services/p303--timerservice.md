---
id: 303
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/TimerService"
content_sha256: 51a787bf0a8ae86e3cb5165fc68698843261f5dbf372398fcd7f3406e69a23bd
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 9
html_tables: 9
type_badges: []
full_official_content: true
---

# TimerService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `TimerService`
- 분류: `Services / TimerService`
- 페이지 ID: `303`
- 멤버 행: `9`
- 원문 HTML 표: `9`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 9

## 소스

[원본 API JSON](../../_source/api/p303.json) · [원본 content](../../_source/pages/p303.md) · [원본 info](../../_source/info/p303.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/TimerService)

## 멤버 빠른 찾기

<a id="member-void-cleartimer-integer-id-0001-5fb91d7a"></a>
### `void ClearTimer(integer id)`
- 종류: `Methods`
- 배지: 없음
- 설명: 타이머를 소멸시킵니다.

<a id="member-integer-settimer-iscriptable-scriptable-func-callback-float-intervalseconds-bool-0002-403de227"></a>
### `integer SetTimer(IScriptable scriptable, func callback, float intervalSeconds, boolean isRepeat, float startDelaySeconds = 0)`
- 종류: `Methods`
- 배지: 없음
- 설명: callback으로 전달한 함수를 특정 시점에 호출하도록 타이머를 예약합니다. scriptable은 예약할 액션의 소유자를 넘겨줍니다. 액션의 소유자로는 로직, 컴포넌트를 사용할 수 있습니다. isRepeat가 false인 경우 intervalSeconds 후에 최초 호출됩니다. isRepeat가 true인 경우 startDelaySeconds 후에 최초 호출되고, intervalSeconds 마다 반복 호출됩니다. 타이머 예약 성공 시 타이머의 아이디를 반환하고, 예약 실패 시 0을 반환합니다.

<a id="member-integer-settimeronce-func-callback-float-delayseconds-0003-2b238e3e"></a>
### `integer SetTimerOnce(func callback, float delaySeconds)`
- 종류: `Methods`
- 배지: 없음
- 설명: callback으로 전달한 함수를 delaySeconds 후에 호출합니다. 타이머 예약 성공 시 타이머의 아이디를 반환하고, 예약 실패 시 0을 반환합니다.

<a id="member-integer-settimerrepeat-func-callback-float-intervalseconds-float-startdelaysecon-0004-f413fb0c"></a>
### `integer SetTimerRepeat(func callback, float intervalSeconds, float startDelaySeconds = 0)`
- 종류: `Methods`
- 배지: 없음
- 설명: callback으로 전달한 함수를 startDelaySeconds 후에 intervalSeconds마다 한 번씩 반복해서 호출합니다. 타이머 예약 성공 시 타이머의 아이디를 반환하고, 예약 실패 시 0을 반환합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0005-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0006-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0007-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0008-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0009-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=303 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

함수를 일정 시간 뒤에 호출하거나 반복적으로 호출할 수 있는 타이머 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ClearTimer</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">id</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타이머를 소멸시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SetTimer</span>(<span style="color:#3167ad"><span style="color:#3167ad">IScriptable</span></span> <span style="font-weight:normal">scriptable</span>, <span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">callback</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">intervalSeconds</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isRepeat</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">startDelaySeconds</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">callback으로 전달한 함수를 특정 시점에 호출하도록 타이머를 예약합니다. scriptable은 예약할 액션의 소유자를 넘겨줍니다. 액션의 소유자로는 로직, 컴포넌트를 사용할 수 있습니다. isRepeat가 false인 경우 intervalSeconds 후에 최초 호출됩니다. isRepeat가 true인 경우 startDelaySeconds 후에 최초 호출되고, intervalSeconds 마다 반복 호출됩니다. 타이머 예약 성공 시 타이머의 아이디를 반환하고, 예약 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SetTimerOnce</span>(<span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">callback</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">delaySeconds</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">callback으로 전달한 함수를 delaySeconds 후에 호출합니다. 타이머 예약 성공 시 타이머의 아이디를 반환하고, 예약 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">SetTimerRepeat</span>(<span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">callback</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">intervalSeconds</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">startDelaySeconds</span> = <span style="font-weight:normal">0</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">callback으로 전달한 함수를 startDelaySeconds 후에 intervalSeconds마다 한 번씩 반복해서 호출합니다. 타이머 예약 성공 시 타이머의 아이디를 반환하고, 예약 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

다음은 Entity를 회전시켜 시계의 초침을 구현하는 예제입니다.
Entity를 회전시키는 함수를 1초마다 반복 실행하도록 설정합니다.

```lua
Property:
[None]
integer TimerId = 0

Method:
[server only]
void OnBeginPlay
{
	local repeatFunc = function()
		local transform = self.Entity.TransformComponent
		local zRot = transform.ZRotation
		
		transform.ZRotation = zRot - (360.0 / 60.0)
	end
	
	self.TimerId = _TimerService:SetTimerRepeat(repeatFunc,1.0)
	if self.TimerId == 0 then
		log_error("Timer reservation failed.")
	end
}

[server only]
void OnEndPlay()
{
	if self.TimerId > 0 then
		_TimerService:ClearTimer(self.TimerId)
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* [액션을 예약하고 실행하는 TimerService](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p47.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=303 -->
