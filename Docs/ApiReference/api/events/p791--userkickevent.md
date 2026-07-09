---
id: 791
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UserKickEvent"
content_sha256: ff51377101326b68b3a1a59fceab701592072709bc2d3eef038f0ba817d6a519
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# UserKickEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UserKickEvent`
- 분류: `Events / UserKickEvent`
- 페이지 ID: `791`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 섹션별 멤버: `Properties` 3, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p791.json) · [원본 content](../../_source/pages/p791.md) · [원본 info](../../_source/info/p791.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UserKickEvent)

## 멤버 빠른 찾기

<a id="member-kickreason-kickreason-0001-08185a54"></a>
### `KickReason KickReason`
- 종류: `Properties`
- 배지: 없음
- 설명: 추방 사유입니다.

<a id="member-string-profilecode-0002-07847ebd"></a>
### `string ProfileCode`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 프로필 코드입니다.

<a id="member-string-userid-0003-01a76de4"></a>
### `string UserId`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 고유 식별자입니다.

<a id="member-userkickevent-iuser-user-0004-7efd4827"></a>
### `UserKickEvent(IUser user)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UserKickEvent를 초기화합니다.

<a id="member-userkickevent-kickreason-kickreason-kickreason.profanity-string-userid-nil-strin-0005-f7620853"></a>
### `UserKickEvent(KickReason kickReason = KickReason.Profanity, string userId = nil, string profileCode = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UserKickEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=791 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저가 추방되었을 때 발생하는 이벤트입니다. 서버에서만 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* UserService <img src="../../assets/media/f22351ca3bbffaec-Server.svg" alt="Space:Server" title="Server에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p876--kickreason.md>KickReason</a></span> <span style="font-weight:bold">KickReason</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">추방 사유입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ProfileCode</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 프로필 코드입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">UserId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 고유 식별자입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UserKickEvent</span>(<span style="color:#3167ad">IUser</span> <span style="font-weight:normal">user</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UserKickEvent를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UserKickEvent</span>(<span style="color:#3167ad">KickReason</span> <span style="font-weight:normal">kickReason</span> = <span style="font-weight:normal">KickReason.Profanity</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">userId</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">profileCode</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UserKickEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=791 -->
