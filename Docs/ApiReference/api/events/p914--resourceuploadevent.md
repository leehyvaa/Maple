---
id: 914
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ResourceUploadEvent"
content_sha256: 172159961cd9b9f3e62505d706c36a6277b8ed485fd0fbc7fb2c2c90a4971b4f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# ResourceUploadEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ResourceUploadEvent`
- 분류: `Events / ResourceUploadEvent`
- 페이지 ID: `914`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p914.json) · [원본 content](../../_source/pages/p914.md) · [원본 info](../../_source/info/p914.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ResourceUploadEvent)

## 멤버 빠른 찾기

<a id="member-string-ruid-0001-a10b3e06"></a>
### `string RUID`
- 종류: `Properties`
- 배지: 없음
- 설명: 업로드된 리소스의 RUID입니다.

<a id="member-string-userid-0002-01a76de4"></a>
### `string UserId`
- 종류: `Properties`
- 배지: 없음
- 설명: 리소스를 업로드한 유저의 ID입니다.

<a id="member-resourceuploadevent-string-userid-nil-string-ruid-nil-0003-9ab1dda8"></a>
### `ResourceUploadEvent(string userId = nil, string ruid = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 ResourceUploadeEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=914 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

월드 플레이 중 생성된 리소스 업로드에 성공했을 때 ResourceService에서 발생하는 이벤트입니다. 이 이벤트는 리소스가 업로드된 월드의 모든 서버에서 발생합니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* ResourceService <img src="../../assets/media/f22351ca3bbffaec-Server.svg" alt="Space:Server" title="Server에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">RUID</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">업로드된 리소스의 RUID입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">UserId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">리소스를 업로드한 유저의 ID입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ResourceUploadEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">userId</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">ruid</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 ResourceUploadeEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=914 -->
