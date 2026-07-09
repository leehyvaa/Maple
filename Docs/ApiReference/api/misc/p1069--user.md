---
id: 1069
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/User"
content_sha256: 7d6e40c9bdba446a7f91d743693e504da0172e8dec67ad067541d8202bd2c897
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 7
html_tables: 7
type_badges: []
full_official_content: true
---

# User

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `User`
- 분류: `Misc / User`
- 페이지 ID: `1069`
- 멤버 행: `7`
- 원문 HTML 표: `7`
- 섹션별 멤버: `Properties` 6, `Methods` 1
- 배지: `ReadOnly` 6, `ServerOnly` 1

## 소스

[원본 API JSON](../../_source/api/p1069.json) · [원본 content](../../_source/pages/p1069.md) · [원본 info](../../_source/info/p1069.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/User)

## 멤버 빠른 찾기

<a id="member-nexonotpstatetype-nexonotpstate-0001-fab262b8"></a>
### `NexonOtpStateType NexonOtpState`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 유저의 넥슨 OTP 사용 여부입니다.

<a id="member-string-nickname-0002-48fcc498"></a>
### `string Nickname`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 유저의 닉네임입니다.

<a id="member-string-nugu-0003-68dc30a6"></a>
### `string Nugu`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 동일한 네트워크 환경에서 메이플스토리 월드 서비스에 접근한 사용자를 식별하기 위한 임의의 값입니다. Nugu 값은 일정 시간이 지나면 임의로 재생성되며, 이전에 생성된 값이 재사용 될 수 있습니다. 재사용되는 값의 경우 다른 식별 정보를 가리킬 수 있습니다. 서버 실행 공간에서만 사용할 수 있으며, 클라이언트 실행 공간에서 Nugu는 항상 빈값입니다.

<a id="member-string-profilecode-0004-07847ebd"></a>
### `string ProfileCode`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 유저의 프로필 코드입니다.

<a id="member-accounttrustlevel-useraccounttrustlevel-0005-04e428ea"></a>
### `AccountTrustLevel UserAccountTrustLevel`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 유저의 인증 레벨입니다.

<a id="member-string-userid-0006-01a76de4"></a>
### `string UserId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 유저의 고유 식별자입니다. Client 실행제어 함수의 targetUserId 매개 변수에 활용할 수 있습니다.

<a id="member-accountregion-getaccountregion-0007-30058146"></a>
### `AccountRegion GetAccountRegion()`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 유저 계정이 가입된 지역을 나타냅니다. 지역에 따라 계정을 구분하고 싶을 때 활용할 수 있습니다. 메이커에서는 항상 AccountRegion.Unknown을 반환합니다.예를 들어, 지역마다 다른 콘텐츠를 제공하거나 월드 이벤트의 시작과 종료 시간을 다르게 설정할 수 있습니다.

<!-- OFFICIAL_CONTENT_START postId=1069 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저의 정보입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p1164--nexonotpstatetype.md>NexonOtpStateType</a></span> <span style="font-weight:bold">NexonOtpState</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 넥슨 OTP 사용 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Nickname</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 닉네임입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Nugu</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">동일한 네트워크 환경에서 메이플스토리 월드 서비스에 접근한 사용자를 식별하기 위한 임의의 값입니다. Nugu 값은 일정 시간이 지나면 임의로 재생성되며, 이전에 생성된 값이 재사용 될 수 있습니다. 재사용되는 값의 경우 다른 식별 정보를 가리킬 수 있습니다. 서버 실행 공간에서만 사용할 수 있으며, 클라이언트 실행 공간에서 Nugu는 항상 빈값입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ProfileCode</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 프로필 코드입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p1139--accounttrustlevel.md>AccountTrustLevel</a></span> <span style="font-weight:bold">UserAccountTrustLevel</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 인증 레벨입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">UserId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 고유 식별자입니다. Client 실행제어 함수의 targetUserId 매개 변수에 활용할 수 있습니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1309--accountregion.md>AccountRegion</a></span></span> <span style="font-weight:bold">GetAccountRegion</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저 계정이 가입된 지역을 나타냅니다. 지역에 따라 계정을 구분하고 싶을 때 활용할 수 있습니다. 메이커에서는 항상 AccountRegion.Unknown을 반환합니다.<br/>예를 들어, 지역마다 다른 콘텐츠를 제공하거나 월드 이벤트의 시작과 종료 시간을 다르게 설정할 수 있습니다. </td> </tr> </tbody> </table>

# Examples
특정 유저의 Nugu 값을 출력하는 예제입니다.


```lua
Method:
void Server(string userId)
{
	---@type table<string, User>
	local users = _UserService.Users
	local user = users[userId]

	if user == nil then
		return
	end
	  
	log("user.Nugu: ".. user.Nugu)
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../enums/p1309--accountregion.md>AccountRegion</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1069 -->
