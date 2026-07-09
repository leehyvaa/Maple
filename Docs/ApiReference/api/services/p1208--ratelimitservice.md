---
id: 1208
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/RateLimitService"
content_sha256: 061441ddfab8ff813c0c4f88f78929c59b7205d165aae65ccf90220b650a9a84
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 11
html_tables: 11
type_badges: []
full_official_content: true
---

# RateLimitService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RateLimitService`
- 분류: `Services / RateLimitService`
- 페이지 ID: `1208`
- 멤버 행: `11`
- 원문 HTML 표: `11`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 9, `Events` 2
- 배지: `ServerOnly` 4

## 소스

[원본 API JSON](../../_source/api/p1208.json) · [원본 content](../../_source/pages/p1208.md) · [원본 info](../../_source/info/p1208.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/RateLimitService)

## 멤버 빠른 찾기

<a id="member-void-setserverfunctionratelimitforcomponent-string-entityid-string-componentname-0001-9b49fb52"></a>
### `void SetServerFunctionRateLimitForComponent(string entityId, string componentName, string functionName, int32 maxToken, float tokenRefillPerSecond)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 특정 엔티티에 속한 컴포넌트의 server 실행 제어 함수 호출량을 제한합니다. 유저가 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용하면 해당 유저의 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다.

<a id="member-void-setserverfunctionratelimitforlogic-string-logicname-string-functionname-int-0002-2e4d6ee3"></a>
### `void SetServerFunctionRateLimitForLogic(string logicName, string functionName, int32 maxToken, float tokenRefillPerSecond)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 로직의 server 실행 제어 함수 호출량을 제한합니다. 유저가 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용한 유저는 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다.

<a id="member-void-setserverfunctionratelimitforservice-string-servicename-string-functionname-0003-e9b1b96a"></a>
### `void SetServerFunctionRateLimitForService(string serviceName, string functionName, int32 maxToken, float tokenRefillPerSecond)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 서비스의 server 실행 제어 함수 호출량을 제한합니다. 유저가 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용한 유저의 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다.

<a id="member-void-settotalserverfunctionratelimit-int32-maxtoken-float-tokenrefillpersecond-0004-7c8b6b66"></a>
### `void SetTotalServerFunctionRateLimit(int32 maxToken, float tokenRefillPerSecond)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: server 실행 제어 함수들의 총 호출량을 제한합니다. 유저가 컴포넌트, 서비스, 로직의 server 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용한 유저의 모든 server 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다.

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

<a id="member-serverfunctionratelimitevent-0010-5b394b38"></a>
### `ServerFunctionRateLimitEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 특정 컴포넌트, 서비스, 로직의 server 실행 제어 함수의 호출량이 제한을 초과했을 때 발생하는 이벤트입니다.

<a id="member-totalserverfunctionratelimitevent-0011-1c2b3f32"></a>
### `TotalServerFunctionRateLimitEvent`
- 종류: `Events`
- 배지: 없음
- 설명: server 실행 제어 함수의 총 호출량이 제한을 초과했을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=1208 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

스크립트 및 네이티브 API의 사용량을 제한하는 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetServerFunctionRateLimitForComponent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">entityId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">componentName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">functionName</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">maxToken</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">tokenRefillPerSecond</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 엔티티에 속한 컴포넌트의 server 실행 제어 함수 호출량을 제한합니다. 유저가 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용하면 해당 유저의 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetServerFunctionRateLimitForLogic</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">logicName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">functionName</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">maxToken</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">tokenRefillPerSecond</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">로직의 server 실행 제어 함수 호출량을 제한합니다. 유저가 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용한 유저는 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetServerFunctionRateLimitForService</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">serviceName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">functionName</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">maxToken</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">tokenRefillPerSecond</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">서비스의 server 실행 제어 함수 호출량을 제한합니다. 유저가 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용한 유저의 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetTotalServerFunctionRateLimit</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">maxToken</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">tokenRefillPerSecond</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">server 실행 제어 함수들의 총 호출량을 제한합니다. 유저가 컴포넌트, 서비스, 로직의 server 함수를 호출할 때마다 토큰이 1개씩 차감됩니다. 토큰을 모두 사용한 유저의 모든 server 함수 호출이 제한됩니다. maxToken은 최대 토큰 수, tokenRefillPerSecond는 초당 재충전되는 토큰 수입니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1206--serverfunctionratelimitevent.md>ServerFunctionRateLimitEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">특정 컴포넌트, 서비스, 로직의 server 실행 제어 함수의 호출량이 제한을 초과했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1202--totalserverfunctionratelimitevent.md>TotalServerFunctionRateLimitEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">server 실행 제어 함수의 총 호출량이 제한을 초과했을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples
server 함수 제한을 설정하는 예제입니다. 설정한 제한은 해당 룸에서만 동작하기 때문에 Logic에서 관리하는 것을 권장합니다.

```lua
Method:
[server only]
void OnBeginPlay()
{
	-- TeleportService의 TeleportToEntityPath 함수에 제한을 설정합니다.
	_RateLimitService:SetServerFunctionRateLimitForService("TeleportService", "TeleportToEntityPath", 3, 0.1)
	 
	-- 직접 만든 스크립트에도 제한을 설정할 수있습니다.
	_RateLimitService:SetServerFunctionRateLimitForLogic("MyLogic", "MyFunction", 3, 0.1)
	 
	-- 특정 함수가 아닌, 모든 Server 실행 제어 함수의 호출량을 제한할 수도 있습니다.
	_RateLimitService:SetTotalServerFunctionRateLimit(10, 1)
}
 
Event Handler:
[server only] [service: UserService]
HandleUserEnterEvent(UserEnterEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: UserService
	-- Space: Server
	---------------------------------------------------------
	 
	-- Parameters
	local ProfileCode = event.ProfileCode
	local UserId = event.UserId
	---------------------------------------------------------
	
	-- 유저가 입장하면 PlayerComponent의 MoveToEntityByPath 함수에 제한을 설정합니다.
	local userEntity = _UserService:GetUserEntityByUserId(UserId)
	_RateLimitService:SetServerFunctionRateLimitForComponent(userEntity.Id, "PlayerComponent", "MoveToEntityByPath", 3, 0.1)
}
```


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1208 -->
