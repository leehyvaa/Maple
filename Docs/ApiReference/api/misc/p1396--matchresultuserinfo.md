---
id: 1396
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/MatchResultUserInfo"
content_sha256: d6917f98b6f385969cec5a98c9291de5cdb6ad9959fcf9cb8d1bebb39a6f6849
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 4
html_tables: 4
type_badges: ["Preview"]
full_official_content: true
---

# MatchResultUserInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `MatchResultUserInfo`
- 분류: `Misc / MatchResultUserInfo`
- 페이지 ID: `1396`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 4
- 배지: `ReadOnly` 4

## 소스

[원본 API JSON](../../_source/api/p1396.json) · [원본 content](../../_source/pages/p1396.md) · [원본 info](../../_source/info/p1396.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/MatchResultUserInfo)

## 멤버 빠른 찾기

<a id="member-string-extras-0001-c215b60a"></a>
### `string Extras`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 매칭을 요청할 때 저장한 추가 데이터입니다.

<a id="member-matchresulttype-matchresult-0002-655e648b"></a>
### `MatchResultType MatchResult`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 승패 여부입니다.

<a id="member-string-profilecode-0003-07847ebd"></a>
### `string ProfileCode`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 유저의 프로필 코드입니다.

<a id="member-int32-score-0004-94476061"></a>
### `int32 Score`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 경기 결과를 반영하여 새로 계산된 점수입니다.

<!-- OFFICIAL_CONTENT_START postId=1396 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

경기 종료 후 유저의 승패 여부와 점수 등의 정보를 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Extras</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">매칭을 요청할 때 저장한 추가 데이터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p1380--matchresulttype.md>MatchResultType</a></span> <span style="font-weight:bold">MatchResult</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">승패 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ProfileCode</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">유저의 프로필 코드입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Score</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">경기 결과를 반영하여 새로 계산된 점수입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1396 -->
