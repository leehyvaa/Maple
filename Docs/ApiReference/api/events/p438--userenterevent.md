---
id: 438
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UserEnterEvent"
content_sha256: 4a6ffaa25313a2691b9dd681e1ae5f408b47073ca7e34f7dcc1dff6fc2a755a4
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# UserEnterEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UserEnterEvent`
- 분류: `Events / UserEnterEvent`
- 페이지 ID: `438`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 섹션별 멤버: `Properties` 2, `Constructors` 2

## 소스

[원본 API JSON](../../_source/api/p438.json) · [원본 content](../../_source/pages/p438.md) · [원본 info](../../_source/info/p438.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/UserEnterEvent)

## 멤버 빠른 찾기

<a id="member-string-profilecode-0001-07847ebd"></a>
### `string ProfileCode`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 프로필 코드입니다.

<a id="member-string-userid-0002-01a76de4"></a>
### `string UserId`
- 종류: `Properties`
- 배지: 없음
- 설명: 유저의 고유 식별자입니다.

<a id="member-userenterevent-iuser-user-0003-043302b0"></a>
### `UserEnterEvent(IUser user)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UserEnterEvent를 초기화합니다.

<a id="member-userenterevent-string-userid-nil-string-profilecode-nil-0004-d5742f30"></a>
### `UserEnterEvent(string userId = nil, string profileCode = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 UserEnterEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=438 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저가 입장할 때 UserService에서 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* UserService <img src="../../assets/media/f22351ca3bbffaec-Server.svg" alt="Space:Server" title="Server에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ProfileCode</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 프로필 코드입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">UserId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 고유 식별자입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UserEnterEvent</span>(<span style="color:#3167ad">IUser</span> <span style="font-weight:normal">user</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UserEnterEvent를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">UserEnterEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">userId</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">profileCode</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 UserEnterEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=438 -->
