---
id: 927
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/LogStorageService"
content_sha256: abebfa856e8ac73ac620fe9c76e0f4abf96e97213feac85cad7765ff6bc6c064
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 7
html_tables: 7
type_badges: []
full_official_content: true
---

# LogStorageService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `LogStorageService`
- 분류: `Services / LogStorageService`
- 페이지 ID: `927`
- 멤버 행: `7`
- 원문 HTML 표: `7`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 7
- 배지: `ServerOnly` 2, `ReleaseOnly` 2

## 소스

[원본 API JSON](../../_source/api/p927.json) · [원본 content](../../_source/pages/p927.md) · [원본 info](../../_source/info/p927.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/LogStorageService)

## 멤버 빠른 찾기

<a id="member-void-getpurchaselogpagesasync-datetime-fromdate-datetime-todate-func-purchaselog-0001-4c465fb2"></a>
### `void GetPurchaseLogPagesAsync(DateTime fromDate, DateTime toDate, func<PurchaseLogPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`
- 설명: 월드 상품 구매 기록을 불러옵니다. fromDate와 toDate로 불러올 구매 기록의 기간을 설정합니다. 비동기로 수행되며, 작업이 완료되면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 매개변수는 불러온 구매 기록입니다. 제작 중인 월드에서는 동작하지 않습니다. 임시 제공 함수이며 사용을 권장하지 않습니다.

<a id="member-void-logpurchaseinfo-worldshoppurchaseinfo-purchaseinfo-string-message-0002-284bdf2c"></a>
### `void LogPurchaseInfo(WorldShopPurchaseInfo purchaseInfo, string message)`
- 종류: `Methods`
- 배지: `ServerOnly`, `ReleaseOnly`
- 설명: 월드 상품 구매 기록을 저장합니다. 제작 중인 월드에서는 동작하지 않습니다

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0003-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0004-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0005-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0006-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0007-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=927 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

기록을 저장하고 불러옵니다. 제작 중인 월드에서는 동작하지 않습니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetPurchaseLogPagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">fromDate</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">toDate</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;PurchaseLogPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 상품 구매 기록을 불러옵니다. fromDate와 toDate로 불러올 구매 기록의 기간을 설정합니다. 비동기로 수행되며, 작업이 완료되면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 매개변수는 불러온 구매 기록입니다. 제작 중인 월드에서는 동작하지 않습니다. 임시 제공 함수이며 사용을 권장하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">LogPurchaseInfo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p643--worldshoppurchaseinfo.md>WorldShopPurchaseInfo</a></span></span> <span style="font-weight:normal">purchaseInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">message</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a19800834ee54126-ReleaseOnly.svg" alt="ReleaseOnly" title="출시된 월드에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 상품 구매 기록을 저장합니다. 제작 중인 월드에서는 동작하지 않습니다 </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

#### LogPurchaseInfo
구매 정보를 기록하는 예제입니다.

```lua
local processPurchase = function(purchaseInfo)
	_LogStorageService:LogPurchaseInfo(purchaseInfo, "Item purchase completed")
	return true
end
 
_WorldShopService:SetProcessPurchaseCallback(processPurchase)
```

#### GetPurchaseLogPagesAsync
구매 정보를 조회하는 예제입니다.

```lua
local fromDate = DateTime(2023, 11, 25)
local toDate = DateTime(2023, 11, 30)
 
local onComplete = function(purchaseLogPages)

	while true do
		local purchaseLogs = purchaseLogPages:GetCurrentPageDatas()
		         
		for index, purchaseLog in ipairs(purchaseLogs) do
			log(purchaseLog)
		end
		 
		if purchaseLogPages.IsLastPage == true then
			break
		end
	 
		purchaseLogPages:MoveToNextPageAndWait()
	end
end
 
_LogStorageService:GetPurchaseLogPagesAsync(fromDate, toDate, onComplete)
```

# SeeAlso
* <span style="color:#3167ad"><a href=../misc/p695--datetime.md>DateTime</a></span>
* <span style="color:#3167ad"><a href=p645--worldshopservice.md>WorldShopService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=927 -->
