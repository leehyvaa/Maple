---
id: 965
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/InstanceRoom"
content_sha256: d6fd219ce173d6236594de0eac9c5d543d0c7b30a745008724a900791e10d2d1
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# InstanceRoom

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `InstanceRoom`
- 분류: `Misc / InstanceRoom`
- 페이지 ID: `965`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 섹션별 멤버: `Properties` 1, `Methods` 4
- 배지: `ReadOnly` 1, `Yield` 2

## 소스

[원본 API JSON](../../_source/api/p965.json) · [원본 content](../../_source/pages/p965.md) · [원본 info](../../_source/info/p965.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/InstanceRoom)

## 멤버 빠른 찾기

<a id="member-string-instancekey-0001-a53c2cf1"></a>
### `string InstanceKey`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 인스턴스 룸 식별자입니다.

<a id="member-int32-getusercount-0002-b81e3743"></a>
### `int32 GetUserCount()`
- 종류: `Methods`
- 배지: 없음
- 설명: 인스턴스 룸에 속한 유저 수를 반환합니다.

<a id="member-boolean-isvalid-0003-c2b7f1fa"></a>
### `boolean IsValid()`
- 종류: `Methods`
- 배지: 없음
- 설명: 인스턴스 룸이 유효한지 여부를 반환합니다.

<a id="member-boolean-moveuser-string-userid-string-mapname-nil-0004-8514183a"></a>
### `boolean MoveUser(string userId, string mapName = nil)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: userId에 해당하는 유저를 이 인스턴스 룸으로 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-int32-moveusers-table-string-userids-string-mapname-nil-0005-62b38405"></a>
### `int32 MoveUsers(table<string> userIds, string mapName = nil)`
- 종류: `Methods`
- 배지: `Yield`
- 설명: userIds에 해당하는 유저들을 이 인스턴스 룸으로 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다.

<!-- OFFICIAL_CONTENT_START postId=965 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

인스턴스 룸 관련 기능을 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">InstanceKey</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인스턴스 룸 식별자입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">GetUserCount</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인스턴스 룸에 속한 유저 수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsValid</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인스턴스 룸이 유효한지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">MoveUser</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">userId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">userId에 해당하는 유저를 이 인스턴스 룸으로 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">MoveUsers</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:normal">userIds</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">mapName</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">userIds에 해당하는 유저들을 이 인스턴스 룸으로 이동시킵니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=965 -->
