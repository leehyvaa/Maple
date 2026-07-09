---
id: 403
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ChatBalloonEvent"
content_sha256: ec068a9f6ecbaa8a2820e7751d50169ff4cb75386764c3e83fed19226f210e05
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# ChatBalloonEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ChatBalloonEvent`
- 분류: `Events / ChatBalloonEvent`
- 페이지 ID: `403`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 섹션별 멤버: `Properties` 3, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p403.json) · [원본 content](../../_source/pages/p403.md) · [원본 info](../../_source/info/p403.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ChatBalloonEvent)

## 멤버 빠른 찾기

<a id="member-string-message-0001-862a4f0b"></a>
### `string Message`
- 종류: `Properties`
- 배지: 없음
- 설명: 말풍선에 표시되는 내용입니다.

<a id="member-string-sendername-0002-e1235073"></a>
### `string SenderName`
- 종류: `Properties`
- 배지: 없음
- 설명: 말풍선을 발생시킨 Entity의 이름입니다.

<a id="member-string-userid-0003-01a76de4"></a>
### `string UserId`
- 종류: `Properties`
- 배지: 없음
- 설명: 말풍선을 발생시킨 유저의 Id입니다.

<a id="member-chatballoonevent-string-message-nil-string-sendername-nil-string-userid-nil-0004-061c513e"></a>
### `ChatBalloonEvent(string message = nil, string senderName = nil, string userId = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 ChatBalloonEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=403 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

말풍선이 나타날 때 생기는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* ChatBalloonComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Message</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">말풍선에 표시되는 내용입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">SenderName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">말풍선을 발생시킨 Entity의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">UserId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">말풍선을 발생시킨 유저의 Id입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ChatBalloonEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">message</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">senderName</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">userId</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 ChatBalloonEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=403 -->
