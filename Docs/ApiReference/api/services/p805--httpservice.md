---
id: 805
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/HttpService"
content_sha256: 3cc8bd1bd2f073f453c2dfcde0220cc3808f4634fc41c3c34924753cebe0eb0f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 12
html_tables: 12
type_badges: []
full_official_content: true
---

# HttpService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `HttpService`
- 분류: `Services / HttpService`
- 페이지 ID: `805`
- 멤버 행: `12`
- 원문 HTML 표: `12`
- 상속 출처: `Service`
- 섹션별 멤버: `Properties` 1, `Methods` 11
- 배지: `ServerOnly` 3, `Yield` 3

## 소스

[원본 API JSON](../../_source/api/p805.json) · [원본 content](../../_source/pages/p805.md) · [원본 info](../../_source/info/p805.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/HttpService)

## 멤버 빠른 찾기

<a id="member-boolean-httpenabled-0001-9bb828ee"></a>
### `boolean httpEnabled`
- 종류: `Properties`
- 배지: 없음
- 설명: http:// 프로토콜을 허용합니다. 기본값은 false이며 출시 게임에서는 https:// 프로토콜을 사용할 것을 권장합니다.

<a id="member-string-getandwait-string-url-dictionary-string-string-headers-nil-0002-7edf04c3"></a>
### `string GetAndWait(string url, Dictionary<string, string> headers = nil)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: HTTP Get 요청을 보내고 application/json 응답을 받아옵니다. 헤더에 담을 데이터는 key - value 형태의 테이블로 만들어 headers로 전달합니다.

<a id="member-table-jsondecode-string-input-0003-01f7dbab"></a>
### `table JSONDecode(string input)`
- 종류: `Methods`
- 배지: 없음
- 설명: Json 문자열을 Lua 테이블로 변환합니다.

<a id="member-string-jsonencode-table-input-0004-7d83c178"></a>
### `string JSONEncode(table input)`
- 종류: `Methods`
- 배지: 없음
- 설명: Lua 테이블을 Json 문자열로 변환합니다.

<a id="member-string-postandwait-string-url-string-content-httpcontenttype-contenttype-httpcon-0005-4ff4cd30"></a>
### `string PostAndWait(string url, string content, HttpContentType contentType = HttpContentType.ApplicationJson, Dictionary<string, string> headers = nil)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: HTTP Post 요청을 보내고 응답을 받아옵니다. content의 형식은 application/json, application/x-www-form-urlencoded, plain/text를 지원합니다. 헤더에 담을 데이터는 key - value 형태의 테이블로 만들어 headers로 전달합니다.

<a id="member-string-requestandwait-string-url-string-httpmethod-nil-string-content-nil-dictio-0006-87e9a354"></a>
### `string RequestAndWait(string url, string httpMethod = nil, string content = nil, Dictionary<string, string> headers = nil)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: HTTP 요청을 보내고 응답을 받아옵니다. httpMethod는 get, post, put, delete, head를 지원합니다. content의 형식은 반드시 headers에 명시해야 합니다.

<a id="member-string-urlencode-string-input-0007-1c08b58a"></a>
### `string UrlEncode(string input)`
- 종류: `Methods`
- 배지: 없음
- 설명: Url에 포함된 한글, 공백, 특수문자 등을 이스케이프 문자로 치환합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0008-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0009-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0010-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0011-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0012-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=805 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

HTTP 요청을 보내는 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">httpEnabled</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">http:// 프로토콜을 허용합니다. 기본값은 false이며 출시 게임에서는 https:// 프로토콜을 사용할 것을 권장합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">url</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">headers</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">HTTP Get 요청을 보내고 application/json 응답을 받아옵니다. 헤더에 담을 데이터는 key - value 형태의 테이블로 만들어 headers로 전달합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:bold">JSONDecode</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">input</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Json 문자열을 Lua 테이블로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">JSONEncode</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">input</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Lua 테이블을 Json 문자열로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">PostAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">url</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">content</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p870--httpcontenttype.md>HttpContentType</a></span></span> <span style="font-weight:normal">contentType</span> = <span style="font-weight:normal">HttpContentType.ApplicationJson</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">headers</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">HTTP Post 요청을 보내고 응답을 받아옵니다. content의 형식은 application/json, application/x-www-form-urlencoded, plain/text를 지원합니다. 헤더에 담을 데이터는 key - value 형태의 테이블로 만들어 headers로 전달합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">RequestAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">url</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">httpMethod</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">content</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">headers</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">HTTP 요청을 보내고 응답을 받아옵니다. httpMethod는 get, post, put, delete, head를 지원합니다. content의 형식은 반드시 headers에 명시해야 합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">UrlEncode</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">input</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Url에 포함된 한글, 공백, 특수문자 등을 이스케이프 문자로 치환합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# 유의 사항

1. HttpMethod Get/Post만 지원합니다.
2. PostAsync 전송 타입(HttpContentType)은 3가지입니다.

	* application/json
	* application/x-www-urlencoded
	* text/plain

3. 분당 최대 120회의 Http요청으로 제한합니다. 초과할 경우 30초간 HttpService요청이 불가능합니다. 
4. 각 요청당 Timeout은 30초입니다.
5. Tls1.2 이상만 지원합니다. Tls1.0, Tls1.1의 경우 통신 시도를 하면 오류가 발생합니다.
6. 80, 443을 제외한 1024 미만 포트에서는 사용이 제한됩니다. (＜1024) MSW 임베디드 서버 지정 대역은 30011 ~ 30019입니다.
7. 응답 버퍼는 10MB로 제한합니다.


# Examples
Http 요청을 보내고, 응답을 받는 예제입니다.

```lua
Method:
[server only]
void GetAndWait()
{
	local headers = {["header1"] = "value1", ["header2"] = "value2"}
	local response = _HttpService:GetAndWait("Http://WebUrl", headers)
	
	log(response)
}
 
[server only]
void PostAndWait()
{
	local headers = {["header1"] = "value1", ["header2"] = "value2"}
	local content = {["id"] = "msw123", ["password"] = "abcd1234"}
	local contentJson = _HttpService:JSONEncode(content)
	local response = _HttpService:PostAndWait("Http://WebUrl", contentJson, HttpContentType.ApplicationJson, headers)
	 
	log(response)
}
 
[server only]
void RequestAndWai ()
{
	-- 반드시 헤더에 content-type이 포함되어 있어야 합니다.
	local headers = {["content-type"] = "application/json", ["header1"] = "value1", ["header2"] = "value2"}
	local content = {["id"] = "msw123", ["password"] = "abcd1234"}
	local contentJson = _HttpService:JSONEncode(content)
	local response = _HttpService:RequestAndWait("Http://WebUrl", "POST", contentJson, headers)
	 
	log(response)
}
```


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=805 -->
