---
id: 645
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/WorldShopService"
content_sha256: fda4a6ed22497c457a641d8bcac3c7f468e1d7708ef0c46caf26b46e0cac8463
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 10
html_tables: 10
type_badges: []
full_official_content: true
---

# WorldShopService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WorldShopService`
- 분류: `Services / WorldShopService`
- 페이지 ID: `645`
- 멤버 행: `10`
- 원문 HTML 표: `10`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 10
- 배지: `Yield` 3, `ClientOnly` 1, `ServerOnly` 1

## 소스

[원본 API JSON](../../_source/api/p645.json) · [원본 content](../../_source/pages/p645.md) · [원본 info](../../_source/info/p645.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/WorldShopService)

## 멤버 빠른 찾기

<a id="member-worldshopproduct-getproductandwait-string-productid-0001-d83a9bc3"></a>
### `WorldShopProduct GetProductAndWait(string productId)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 상품의 정보를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. 출시된 월드에서는 Waiting, Ing, End 상태의 상품의 정보를 얻을 수 있고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 상품의 정보를 얻을 수 있습니다.

<a id="member-worldshopproductpages-getproductsandwait-worldshopproducttype-producttype-worlds-0002-8bf605e8"></a>
### `WorldShopProductPages GetProductsAndWait(WorldShopProductType productType, WorldShopProductStatus productStatus)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 검색 조건에 부합하는 상품들의 정보를 확인할 수 있는 객체를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. productType에 nil 지정 시 모든 종류의 상품을 검색하고, productStatus에 nil 지정 시 검색 가능한 모든 상품이 검색됩니다. 출시된 월드에서는 Waiting, Ing, End 상태의 상품만 검색이 가능하고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 상품이 검색 가능합니다.

<a id="member-void-promptpurchase-string-productid-0003-2687cec3"></a>
### `void PromptPurchase(string productId)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 상품 구매 창을 출력합니다. 구매할 수 없는 상품이라면 구매 불가 사유가 출력됩니다.

<a id="member-void-setprocesspurchasecallback-func-worldshoppurchaseinfo-boolean-callback-0004-c23c2a74"></a>
### `void SetProcessPurchaseCallback(func<WorldShopPurchaseInfo> -> boolean callback)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 상품 구매가 발생했을 때 상품을 지급하는 callback을 지정합니다.callback은 전달받은 WorldShopPurchaseInfo로 구매 정보를 확인하고 상품 지급에 성공하면 true, 그렇지 않으면 false를 반환해야 합니다. true를 반환하지 않은 구매인 경우 구매 유저가 월드에 재입장했을 때 상품 지급 callback이 다시 실행됩니다.

<a id="member-boolean-userhaspassandwait-string-userid-string-productid-0005-3fc58c17"></a>
### `boolean UserHasPassAndWait(string userId, string productId)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 유저가 이용권을 보유하고 있는지 확인합니다. 수행하는 동안 스크립트 실행을 중단합니다. 제작 중인 월드에서는 모든 이용권을 보유하지 않은 상태로 실행합니다.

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

<!-- OFFICIAL_CONTENT_START postId=645 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유료 재화를 통한 월드 내 상품 구매 관련 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p641--worldshopproduct.md>WorldShopProduct</a></span></span> <span style="font-weight:bold">GetProductAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">productId</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 정보를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. 출시된 월드에서는 Waiting, Ing, End 상태의 상품의 정보를 얻을 수 있고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 상품의 정보를 얻을 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p642--worldshopproductpages.md>WorldShopProductPages</a></span></span> <span style="font-weight:bold">GetProductsAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p910--worldshopproducttype.md>WorldShopProductType</a></span></span> <span style="font-weight:normal">productType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p909--worldshopproductstatus.md>WorldShopProductStatus</a></span></span> <span style="font-weight:normal">productStatus</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">검색 조건에 부합하는 상품들의 정보를 확인할 수 있는 객체를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. productType에 nil 지정 시 모든 종류의 상품을 검색하고, productStatus에 nil 지정 시 검색 가능한 모든 상품이 검색됩니다. 출시된 월드에서는 Waiting, Ing, End 상태의 상품만 검색이 가능하고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 상품이 검색 가능합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PromptPurchase</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">productId</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품 구매 창을 출력합니다. 구매할 수 없는 상품이라면 구매 불가 사유가 출력됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetProcessPurchaseCallback</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;WorldShopPurchaseInfo&gt; -&gt; boolean</span></span> <span style="font-weight:normal">callback</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품 구매가 발생했을 때 상품을 지급하는 callback을 지정합니다.<br/>callback은 전달받은 WorldShopPurchaseInfo로 구매 정보를 확인하고 상품 지급에 성공하면 true, 그렇지 않으면 false를 반환해야 합니다. true를 반환하지 않은 구매인 경우 구매 유저가 월드에 재입장했을 때 상품 지급 callback이 다시 실행됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">UserHasPassAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">productId</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저가 이용권을 보유하고 있는지 확인합니다. 수행하는 동안 스크립트 실행을 중단합니다. 제작 중인 월드에서는 모든 이용권을 보유하지 않은 상태로 실행합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

#### SetProcessPurchaseCallback
구매가 발생했을 때 상품 지급을 실행할 함수와 이 함수를 `WorldShopService`에 등록하는 예제입니다.
상품 지급 함수는 월드가 생성될 때 등록되고 계속 유지되어야 하므로 Logic으로 작성하는 것을 권장합니다. 상품 지급은 서버에서 진행되므로 함수 등록도 서버에서 수행되어야 합니다.

```lua
Method:
[server only]
void OnBeginPlay ()
{
	-- 상품 지급 콜백을 등록합니다.
	_WorldShopService:SetProcessPurchaseCallback(self.ProcessPurchase)
}

[server only]
boolean ProcessPurchase (any purchaseInfo)
{
	log("Process purchase. PurchaseId: " .. purchaseInfo.PurchaseId .. ", UserId: " .. purchaseInfo.UserId .. ", ProductId: " .. purchaseInfo.ProductId .. ", OrderNumber: " .. tostring(purchaseInfo.OrderNumber))
	return true
}
```

#### SetProcessPurchaseCallback
상품 지급 함수는 `WorldShopPurchaseInfo`를 매개 변수로 받고 boolean을 반환해야 합니다.
`WorldShopPurchaseInfo`에는 구매한 유저, 구매한 상품과 같은 처리할 구매의 정보가 들어있습니다. 이를 이용해 상품을 지급하거나 지급하지 않을지 여부를 결정합니다.
상품 지급이 정상적으로 진행되어 구매를 완료시키려면 true를 리턴합니다. 만약 상품을 지급할 수 없다고 판단되어 정상적인 구매 과정을 수행할 수 없다면 false를 리턴합니다. false를 리턴한 구매의 경우, 구매를 수행한 유저가 다음에 월드에 접속했을 때 다시 상품 지급을 시도하게 됩니다.

```lua
Method:
[server only]
void OnBeginPlay ()
{
	-- 상품 ID별 지급 함수 테이블을 구성합니다.
	-- 이 예제에서 지급 함수는 유저 Entity를 인자로 받고 지급 성공 여부를 boolean으로 리턴합니다.
	self._T.productPurchaseFunctions = {}
	  
	-- ID가 "000000"인 상품은 유저에게 1000 코인을 지급합니다.
	self._T.productPurchaseFunctions["000000"] = function(userEntity) return self:GiveCoin1000(userEntity) end
	  
	-- 상품 지급 콜백 등록
	_WorldShopService:SetProcessPurchaseCallback(self.ProcessPurchase)
}

[server only]
boolean ProcessPurchase (any purchaseInfo)
{
	local userEntity = _UserService:GetUserEntityByUserId(purchaseInfo.UserId)
	 
	if not _EntityService:IsValid(userEntity) then
		-- 구매 유저의 엔티티를 찾을 수 없어 지급 실패
		log_error("Process purchase failed. Cannot find user entity. UserId: " .. purchaseInfo.UserId)
		return false
	end
	 
	local productPurchaseFunction = self._T.productPurchaseFunctions[purchaseInfo.ProductId]
	 
	if productPurchaseFunction == nil then
		-- 상품 ID에 대한 지급 함수를 찾을 수 없어 실패
		log_error("Process purchase failed. Cannot find product purchase function. ProductId: " .. purchaseInfo.ProductId)
		return false
	end
	 
	-- 상품 지급을 시도합니다.
	-- success: 오류 없이 함수 호출에 성공했는지 여부
	-- result: 함수 호출에 성공했다면 함수 리턴값(상품 지급 여부). 함수 호출에서 오류가 있었다면 오류 메시지
	local success, result = pcall(productPurchaseFunction, userEntity)
	 
	if success and result then
		-- 오류가 발생하지 않았고, 상품 지급에 성공했습니다.
		-- 이후에 성공한 구매 내역들을 확인할 수 있도록 기록을 남깁니다.
		_LogStorageService:LogPurchaseInfo(purchaseInfo, "Success")
		return true
	else
		-- 상품 지급에 실패했습니다.
		log_error("Process purchase failed. Product purchase function failed. PurchaseId: " .. purchaseInfo.PurchaseId .. ", UserId: " .. purchaseInfo.UserId .. ", ProductId: " .. purchaseInfo.ProductId .. ", OrderNumber: " .. tostring(purchaseInfo.OrderNumber) .. ", Result: " .. tostring(result))
		return false
	end
}

[server only]
boolean GiveCoin1000 (EntityRef userEntity)
{
	local walletComponent = userEntity.WalletComponent
	 
	if walletComponent == nil then
		return false
	end
	 
	-- 유저에게 1000 코인 지급
	walletComponent:AddCoin(1000)
	 
	-- 상품 지급 성공
	return true
}
```

#### GetProductsAndWait
`GetProductsAndWait()` 함수를 이용해 조건에 해당하는 상품들을 검색할 수 있습니다.
이 함수가 리턴하는 `WorldShopProductPages` 타입의 객체는 검색된 결과가 많을 경우 결과를 페이지 단위로 나눠 구할 수 있게 해줍니다.

```lua
Method:
void SearchOnSaleItems ()
{
	-- 상품 종류가 아이템이고, 판매 상태가 판매 중인 상품을 검색합니다.
	local pages = _WorldShopService:GetProductsAndWait(WorldShopProductType.Item, WorldShopProductStatus.Ing)
	 
	while true do
		local pageDatas = pages:GetCurrentPageDatas()
	     
		for _, product in ipairs(pageDatas) do
			-- 검색된 상품의 정보
			log("Product Id: " .. product.Id .. ", Name: " .. product.Name .. ", Price: " .. tostring(product.Price))
		end
		     
		if pages.IsLastPage then
			break
		end
		    
		pages:MoveToNextPageAndWait()
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../misc/p643--worldshoppurchaseinfo.md>WorldShopPurchaseInfo</a></span>
* <span style="color:#3167ad"><a href=p313--entityservice.md>EntityService</a></span>
* <span style="color:#3167ad"><a href=p927--logstorageservice.md>LogStorageService</a></span>
* <span style="color:#3167ad"><a href=p311--userservice.md>UserService</a></span>
* [월드 숍 서비스 활용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p659.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=645 -->
