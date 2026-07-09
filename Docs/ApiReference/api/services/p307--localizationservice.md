---
id: 307
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/LocalizationService"
content_sha256: 47ed299c70438d3ee32b5d4970e7800525fa3a30fe4123c54bd07a655b20ccba
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 11
html_tables: 11
type_badges: []
full_official_content: true
---

# LocalizationService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `LocalizationService`
- 분류: `Services / LocalizationService`
- 페이지 ID: `307`
- 멤버 행: `11`
- 원문 HTML 표: `11`
- 상속 출처: `Service`
- 섹션별 멤버: `Properties` 2, `Methods` 9
- 배지: `ReadOnly` 2, `ClientOnly` 4

## 소스

[원본 API JSON](../../_source/api/p307.json) · [원본 content](../../_source/pages/p307.md) · [원본 info](../../_source/info/p307.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/LocalizationService)

## 멤버 빠른 찾기

<a id="member-string-currentlocaleid-0001-d51a85fe"></a>
### `string CurrentLocaleId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 클라이언트의 현재 언어 코드입니다. 출시 월드에서는 '월드 언어' 메뉴에서 선택한 언어이며, 메이커에서는 '테스트 플레이 언어' 옵션에서 설정한 언어입니다.

<a id="member-translator-localtranslator-0002-b77cb83a"></a>
### `Translator LocalTranslator`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: CurrentLocaleId에 해당하는 Translator 객체입니다.

<a id="member-string-gettext-string-key-0003-cf37ba2f"></a>
### `string GetText(string key)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 번역 테이블에서 key행 CurrentLocaleId열 텍스트를 찾아 반환합니다.

<a id="member-string-gettextformat-string-key-any...-args-0004-a499fb36"></a>
### `string GetTextFormat(string key, any... args)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 번역 테이블에서 key행 CurrentLocaleId열 텍스트를 찾아 args로 전달한 값들을 형식에 맞게 채워넣은 결과를 반환합니다.

<a id="member-translator-gettranslatorforlocale-string-localeid-0005-b1c48f67"></a>
### `Translator GetTranslatorForLocale(string localeId)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: localeId에 해당하는 Translator 객체를 반환합니다.

<a id="member-string-smartformat-string-format-any...-args-0006-c594d836"></a>
### `string SmartFormat(string format, any... args)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: CurrentLocaleId에 기반하여 format 텍스트에 args로 전달한 값들을 형식에 맞게 채워넣은 결과를 반환합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0007-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0008-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0009-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0010-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0011-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=307 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

텍스트 번역 관련 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">CurrentLocaleId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">클라이언트의 현재 언어 코드입니다. 출시 월드에서는 '월드 언어' 메뉴에서 선택한 언어이며, 메이커에서는 '테스트 플레이 언어' 옵션에서 설정한 언어입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p460--translator.md>Translator</a></span> <span style="font-weight:bold">LocalTranslator</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">CurrentLocaleId에 해당하는 Translator 객체입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetText</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">번역 테이블에서 key행 CurrentLocaleId열 텍스트를 찾아 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetTextFormat</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">번역 테이블에서 key행 CurrentLocaleId열 텍스트를 찾아 args로 전달한 값들을 형식에 맞게 채워넣은 결과를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p460--translator.md>Translator</a></span></span> <span style="font-weight:bold">GetTranslatorForLocale</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">localeId</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">localeId에 해당하는 Translator 객체를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">SmartFormat</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">format</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">CurrentLocaleId에 기반하여 format 텍스트에 args로 전달한 값들을 형식에 맞게 채워넣은 결과를 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples
LocaleDataSet에서 텍스트를 조회하고 포맷에 맞게 변환하는 예제입니다. LocaleDataSet에 아래와 같이 내용을 작성해 예제를 사용할 수 있습니다.

| Key | Source | Note | ko | en |
| --- | --- | --- | --- | --- |
| TEXT_TEST1 | Default Text | 일반 텍스트 예제 | 안녕 | Hello |
| TEXT_TEST2 | Default Text | 간단한 포맷 예제 | 안녕, {0}! | Hello, {0}! |
| TEXT_TEST3 | Default Text | 스마트 포맷 예제(한국어) | 안녕, {0}{0:hpp:아\|야}! | 	Hello, {0}! |
| TEXT_TEST4 | Default Text | 스마트 포맷 예제(영어) | 나는 사과 {0}개를 갖고 있다. | I have {0:p:an apple\|{} apples}. |


```lua
Method:
[clinet only]
void OnBeginPlay()
{
	-- 현재 언어 설정에 해당하는 컬럼의 텍스트를 가져옵니다.
	local plainText = _LocalizationService:GetText("TEXT_TEST1")
	 
	-- 영어(en) 컬럼을 조회하는 Translator.
	local enTranslator = _LocalizationService:GetTranslatorForLocale("en")
	 
	-- 현재 언어 설정(ko)에 해당하는 컬럼을 조회하는 Translator.
	local koTranslator = _LocalizationService.LocalTranslator
	
	local formatTextEn = enTranslator:GetTextFormat("TEXT_TEST2", "world")
	local formatTextKo = koTranslator:GetTextFormat("TEXT_TEST2", "세상")
	local formatTextHpp1 = koTranslator:GetTextFormat("TEXT_TEST3", "세상")
	local formatTextHpp2 = koTranslator:GetTextFormat("TEXT_TEST3", "세계")
	local formatTextPlural1 = enTranslator:GetTextFormat("TEXT_TEST4", 1)
	local formatTextPlural2 = enTranslator:GetTextFormat("TEXT_TEST4", 2)
	 
	log("plainText: ", plainText)
	log("formatText: ", formatTextEn, "/", formatTextKo)
	log("Hpp format: ", formatTextHpp1, "/", formatTextHpp2)
	log("Plural format: ", formatTextPlural1, "/", formatTextPlural2)
	 
	-- 현재 언어 설정(ko)을 따라 문자열에 값을 채워 넣습니다.
	log(_LocalizationService:SmartFormat("안녕, {0:hpp:{}아|{}야}!", "친구"))
	log(_LocalizationService:SmartFormat("안녕, {0}{0:hpp:아|야}!", "세상"))
	 
	-- Result --
	-- plainText:   Hello
	-- formatText:  Hello, world!   /   안녕, 세상!
	-- Hpp format:  안녕, 세상아!    /   안녕, 세계야!
	-- Plural format:   I have an apple.    /   I have 2 apples.
	 
	-- 안녕, 친구야!
	-- 안녕, 세상아!
}
```

# SeeAlso
* [로컬라이징의 이해](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p951.md)
* [포맷에 맞게 로컬라이징하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p968.md)
* [LocaleDataSet](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1120.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=307 -->
