---
id: 1393
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/MatchInfo"
content_sha256: 9a05a48fe47e8e260ee58daaade3d9016c8cd632cddb99846312886d99cae35e
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 4
html_tables: 4
type_badges: ["Preview"]
full_official_content: true
---

# MatchInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `MatchInfo`
- 분류: `Misc / MatchInfo`
- 페이지 ID: `1393`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 4
- 배지: `ReadOnly` 4

## 소스

[원본 API JSON](../../_source/api/p1393.json) · [원본 content](../../_source/pages/p1393.md) · [원본 info](../../_source/info/p1393.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/MatchInfo)

## 멤버 빠른 찾기

<a id="member-matchuserinfo-away-0001-4113ef51"></a>
### `MatchUserInfo Away`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 자동으로 지정된 어웨이 유저입니다. 어웨이 유저는 홈 유저의 차례가 끝날 때까지 기다려야 합니다.

<a id="member-matchuserinfo-home-0002-5085fca5"></a>
### `MatchUserInfo Home`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 자동으로 지정된 홈 유저입니다. 홈 유저는 먼저 선공 기회를 갖습니다.

<a id="member-string-profilecode-0003-07847ebd"></a>
### `string ProfileCode`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 매칭을 요청한 유저의 프로필 코드입니다.

<a id="member-matchmakingresultcode-resultcode-0004-76227ef3"></a>
### `MatchmakingResultCode ResultCode`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 매칭 결과 코드입니다.

<!-- OFFICIAL_CONTENT_START postId=1393 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

매칭이 성사된 경기의 정보입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1395--matchuserinfo.md>MatchUserInfo</a></span> <span style="font-weight:bold">Away</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자동으로 지정된 어웨이 유저입니다. 어웨이 유저는 홈 유저의 차례가 끝날 때까지 기다려야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1395--matchuserinfo.md>MatchUserInfo</a></span> <span style="font-weight:bold">Home</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">자동으로 지정된 홈 유저입니다. 홈 유저는 먼저 선공 기회를 갖습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ProfileCode</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">매칭을 요청한 유저의 프로필 코드입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p1382--matchmakingresultcode.md>MatchmakingResultCode</a></span> <span style="font-weight:bold">ResultCode</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">매칭 결과 코드입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1393 -->
