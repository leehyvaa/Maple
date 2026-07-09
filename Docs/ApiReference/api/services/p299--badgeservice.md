---
id: 299
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/BadgeService"
content_sha256: 57466de85e1289617449c5f0d18b20ac0a7b3411aefb1a7b5e411b158dc66695
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 11
html_tables: 11
type_badges: []
full_official_content: true
---

# BadgeService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `BadgeService`
- 분류: `Services / BadgeService`
- 페이지 ID: `299`
- 멤버 행: `11`
- 원문 HTML 표: `11`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 11
- 배지: `ServerOnly` 1, `Yield` 4

## 소스

[원본 API JSON](../../_source/api/p299.json) · [원본 content](../../_source/pages/p299.md) · [원본 info](../../_source/info/p299.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/BadgeService)

## 멤버 빠른 찾기

<a id="member-boolean-awardbadgeandwait-string-userid-string-badgeid-0001-0d73e9c3"></a>
### `boolean AwardBadgeAndWait(string userId, string badgeId)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 유저에게 배지를 지급하고 지급 성공 여부를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 메이커 환경에서는 지급 받을 수 없는 상태의 배지도 테스트를 위해 지급 받을 수 있습니다.

<a id="member-badgeinfo-getbadgeinfoandwait-string-badgeid-0002-738936f4"></a>
### `BadgeInfo GetBadgeInfoAndWait(string badgeId)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 배지의 정보를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. 출시된 월드에서는 Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있습니다.

<a id="member-void-getbadgeinfoasync-string-badgeid-func-string-badgeinfo-callback-0003-f660ddc1"></a>
### `void GetBadgeInfoAsync(string badgeId, func<string, BadgeInfo> callback)`
- 종류: `Methods`
- 배지: 없음
- 설명: 배지의 정보를 얻습니다. 이 작업은 비동기로 수행되며, 지정한 callback으로 결과를 받아볼 수 있습니다. callback의 첫 번째 매개 변수는 배지의 Id, 두 번째는 배지의 정보입니다. 출시된 월드에서는 Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있습니다.

<a id="member-badgeinfopages-getbadgeinfosandwait-table-badgegrade-badgegrades-badgestatus-bad-0004-2192249f"></a>
### `BadgeInfoPages GetBadgeInfosAndWait(table<BadgeGrade> badgeGrades, BadgeStatus badgeStatus)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 검색 조건에 부합하는 배지들의 정보를 확인할 수 있는 객체를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. badgeGrades에 nil 지정 시 모든 등급의 배지를 검색하고, badgeStatus에 nil 지정 시 검색 가능한 모든 상태의 배지가 검색됩니다. 출시된 월드에서는Waiting, Ing, End 상태의 배지만 검색 가능하고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 배지가 검색 가능합니다.

<a id="member-boolean-userhasbadgeandwait-string-userid-string-badgeid-0005-ba88db74"></a>
### `boolean UserHasBadgeAndWait(string userId, string badgeId)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 유저가 배지를 가지고 있는지 확인합니다. 수행하는 동안 스크립트 실행을 중단합니다. 제작 중인 월드에서는 배지를 하나도 가지지 않은 채로 시작합니다.

<a id="member-void-userhasbadgeasync-string-userid-string-badgeid-func-string-string-boolean-c-0006-5bf77ca8"></a>
### `void UserHasBadgeAsync(string userId, string badgeId, func<string, string, boolean> callback)`
- 종류: `Methods`
- 배지: 없음
- 설명: 유저가 배지를 가지고 있는지 확인합니다. 이 작업은 비동기로 수행되며, 지정한 callback으로 결과를 받아볼 수 있습니다. 첫 번째 매개 변수는 유저의 Id이고, 두 번째는 배지의 Id, 세 번째는 배지를 가지고 있는지 여부입니다. 제작 중인 월드에서는 배지가 없는 상태로 시작합니다.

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

<!-- OFFICIAL_CONTENT_START postId=299 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저가 배지를 획득할 수 있게 하거나 배지 정보를 조회하는 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">AwardBadgeAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">badgeId</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저에게 배지를 지급하고 지급 성공 여부를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 메이커 환경에서는 지급 받을 수 없는 상태의 배지도 테스트를 위해 지급 받을 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p626--badgeinfo.md>BadgeInfo</a></span></span> <span style="font-weight:bold">GetBadgeInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">badgeId</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 정보를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. 출시된 월드에서는 Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetBadgeInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">badgeId</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;string, BadgeInfo&gt;</span></span> <span style="font-weight:normal">callback</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 정보를 얻습니다. 이 작업은 비동기로 수행되며, 지정한 callback으로 결과를 받아볼 수 있습니다. callback의 첫 번째 매개 변수는 배지의 Id, 두 번째는 배지의 정보입니다. 출시된 월드에서는 Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 배지의 정보를 얻을 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p627--badgeinfopages.md>BadgeInfoPages</a></span></span> <span style="font-weight:bold">GetBadgeInfosAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;BadgeGrade&gt;</a></span></span> <span style="font-weight:normal">badgeGrades</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p847--badgestatus.md>BadgeStatus</a></span></span> <span style="font-weight:normal">badgeStatus</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">검색 조건에 부합하는 배지들의 정보를 확인할 수 있는 객체를 얻습니다. 수행하는 동안 스크립트 실행을 중단합니다. badgeGrades에 nil 지정 시 모든 등급의 배지를 검색하고, badgeStatus에 nil 지정 시 검색 가능한 모든 상태의 배지가 검색됩니다. 출시된 월드에서는Waiting, Ing, End 상태의 배지만 검색 가능하고, 제작 중인 월드에서는 Register, Waiting, Ing, End 상태의 배지가 검색 가능합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">UserHasBadgeAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">badgeId</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저가 배지를 가지고 있는지 확인합니다. 수행하는 동안 스크립트 실행을 중단합니다. 제작 중인 월드에서는 배지를 하나도 가지지 않은 채로 시작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UserHasBadgeAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">badgeId</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;string, string, boolean&gt;</span></span> <span style="font-weight:normal">callback</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저가 배지를 가지고 있는지 확인합니다. 이 작업은 비동기로 수행되며, 지정한 callback으로 결과를 받아볼 수 있습니다. 첫 번째 매개 변수는 유저의 Id이고, 두 번째는 배지의 Id, 세 번째는 배지를 가지고 있는지 여부입니다. 제작 중인 월드에서는 배지가 없는 상태로 시작합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

#### GetBadgeInfosAndWait
조건에 해당하는 배지들을 검색할 수 있습니다.
이 함수가 리턴하는 BadgeInfoPages 타입의 객체는 검색된 결과가 많을 경우 결과를 페이지 단위로 나눠 구할 수 있게 해줍니다.

```lua
Method:
void SearchAvailableNormalRareBadges ()
{
	-- 노멀, 레어 등급이고 획득 가능 상태인 배지를 검색합니다.
	local pages = _BadgeService:GetBadgeInfosAndWait({BadgeGrade.Normal, BadgeGrade.Rare}, BadgeStatus.Ing)
	  
	while true do
		local pageDatas = pages:GetCurrentPageDatas()
	       
		for _, badge in ipairs(pageDatas) do
			-- 검색된 배지의 정보
			log("Badge Id: " .. badge.Id .. " Name: " .. badge.Name .. " Grade: " .. tostring(badge.Grade))
		end
	       
		if pages.IsLastPage then
			break
		end
		      
		pages:MoveToNextPageAndWait()
	end
}
```

# SeeAlso
* [배지 관리하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p663.md)
* [배지 등록하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p656.md)
* [배지 서비스 활용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p664.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=299 -->
