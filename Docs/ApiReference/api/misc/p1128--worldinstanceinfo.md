---
id: 1128
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldInstanceInfo"
content_sha256: c1c6bbe52f3de96b69425a835deebea0c11f131a96860310ada286bb96273983
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# WorldInstanceInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WorldInstanceInfo`
- 분류: `Misc / WorldInstanceInfo`
- 페이지 ID: `1128`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 섹션별 멤버: `Properties` 4
- 배지: `ReadOnly` 4

## 소스

[원본 API JSON](../../_source/api/p1128.json) · [원본 content](../../_source/pages/p1128.md) · [원본 info](../../_source/info/p1128.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldInstanceInfo)

## 멤버 빠른 찾기

<a id="member-int32-currentusercount-0001-84a88cfa"></a>
### `int32 CurrentUserCount`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 월드 인스턴스에 접속한 유저 수입니다.

<a id="member-string-id-0002-235956cb"></a>
### `string Id`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 월드 인스턴스의 Id입니다.

<a id="member-int32-maxusercount-0003-adfe23af"></a>
### `int32 MaxUserCount`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 월드 인스턴스에 접속할 수 있는 최대 유저 수입니다.

<a id="member-string-shortcode-0004-87347fc3"></a>
### `string ShortCode`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 월드 인스턴스의 식별자나 이름으로 사용할 수 있는 짧은 문자열입니다. 동일한 월드 내에서는 고유함이 보장되지만, 다른 월드 간에는 중복이 발생할 수 있습니다.

<!-- OFFICIAL_CONTENT_START postId=1128 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

WorldInstanceService에서 검색한 월드 인스턴스 목록을 조회합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">CurrentUserCount</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 월드 인스턴스에 접속한 유저 수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Id</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 인스턴스의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">MaxUserCount</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 인스턴스에 접속할 수 있는 최대 유저 수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ShortCode</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 인스턴스의 식별자나 이름으로 사용할 수 있는 짧은 문자열입니다. 동일한 월드 내에서는 고유함이 보장되지만, 다른 월드 간에는 중복이 발생할 수 있습니다. </td> </tr> </tbody> </table>

# SeeAlso
* <span style="color:#3167ad"><a href=../services/p1034--worldinstanceservice.md>WorldInstanceService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1128 -->
