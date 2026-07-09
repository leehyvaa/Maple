---
id: 962
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UserDisconnectEvent"
content_sha256: d68b5907df2a8fa7f18aa23e28ca711c42fb228d5960dc772077d8b8f0aa6cc8
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 6
html_tables: 6
type_badges: []
full_official_content: true
---

# UserDisconnectEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UserDisconnectEvent`
- 분류: `Events / UserDisconnectEvent`
- 페이지 ID: `962`
- 멤버 행: `6`
- 원문 HTML 표: `6`
- 섹션별 멤버: `Properties` 4, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p962.json) · [원본 content](../../_source/pages/p962.md) · [원본 info](../../_source/info/p962.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UserDisconnectEvent)

## 멤버 빠른 찾기

<a id="member-string-disconnectmapname-0001-7a15fc79"></a>
### `string DisconnectMapName`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 접속이 끊겼던 맵의 이름입니다.

<a id="member-string-profilecode-0002-07847ebd"></a>
### `string ProfileCode`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 프로필 코드입니다.

<a id="member-datetime-timenetworkclosed-0003-9dfe4d99"></a>
### `DateTime TimeNetworkClosed`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 접속이 끊겼던 시간입니다.

<a id="member-string-userid-0004-01a76de4"></a>
### `string UserId`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 고유 식별자입니다.

<a id="member-userdisconnectevent-iuser-user-0005-46205b9f"></a>
### `UserDisconnectEvent(IUser user)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UserDisconnectEvent를 초기화합니다.

<a id="member-userdisconnectevent-string-disconnectmapname-nil-datetime-timenetworkclosed-nil--0006-39a8e6d0"></a>
### `UserDisconnectEvent(string disconnectMapName = nil, DateTime timeNetworkClosed = nil, string userId = nil, string profileCode = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UserDisconnectEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=962 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저의 네트워크 접속이 불안정하여 끊겼을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* UserService <img src="../../assets/media/f22351ca3bbffaec-Server.svg" alt="Space:Server" title="Server에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">DisconnectMapName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 접속이 끊겼던 맵의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ProfileCode</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 프로필 코드입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p695--datetime.md>DateTime</a></span> <span style="font-weight:bold">TimeNetworkClosed</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 접속이 끊겼던 시간입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">UserId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 고유 식별자입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UserDisconnectEvent</span>(<span style="color:#3167ad">IUser</span> <span style="font-weight:normal">user</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UserDisconnectEvent를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UserDisconnectEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">disconnectMapName</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">DateTime</span> <span style="font-weight:normal">timeNetworkClosed</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">userId</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">profileCode</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UserDisconnectEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=962 -->
