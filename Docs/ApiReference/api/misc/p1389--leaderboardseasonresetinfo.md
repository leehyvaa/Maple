---
id: 1389
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/LeaderboardSeasonResetInfo"
content_sha256: 110130c856df637fb0168b695f78bbf781a71367e04cad2f4dafc3323c753952
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 4
html_tables: 4
type_badges: ["Preview"]
full_official_content: true
---

# LeaderboardSeasonResetInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `LeaderboardSeasonResetInfo`
- 분류: `Misc / LeaderboardSeasonResetInfo`
- 페이지 ID: `1389`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 3, `Constructors` 1
- 배지: `ReadOnly` 1

## 소스

[원본 API JSON](../../_source/api/p1389.json) · [원본 content](../../_source/pages/p1389.md) · [원본 info](../../_source/info/p1389.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/LeaderboardSeasonResetInfo)

## 멤버 빠른 찾기

<a id="member-datetime-resettingat-0001-db7c99bf"></a>
### `DateTime ResettingAt`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 다음 리셋 날짜와 시각입니다. ResetType이 Never일 경우 nil입니다.

<a id="member-leaderboardseasonresettype-resettype-0002-fd81e84c"></a>
### `LeaderboardSeasonResetType ResetType`
- 종류: `Properties`
- 배지: 없음
- 설명: 초기화 방식입니다.

<a id="member-string-schedule-0003-b39172ed"></a>
### `string Schedule`
- 종류: `Properties`
- 배지: 없음
- 설명: 새로운 시즌이 시작되는 주기를 Cron 표현식으로 지정합니다. 예를 들어, '0 9 15 * *'로 설정하면 매달 15일 오전 9시에 리더보드가 초기화되고 새로운 시즌이 시작됩니다.

<a id="member-leaderboardseasonresetinfo-0004-7a8e3f66"></a>
### `LeaderboardSeasonResetInfo()`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 LeaderBoardSeasonResetInfo를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1389 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

리더보드초기화 방식을 나타냅니다. 리더보드가 초기화될 때마다 새 시즌이 시작됩니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span> <span style="font-weight:bold">ResettingAt</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다음 리셋 날짜와 시각입니다. ResetType이 Never일 경우 nil입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p1381--leaderboardseasonresettype.md>LeaderboardSeasonResetType</a></span> <span style="font-weight:bold">ResetType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">초기화 방식입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Schedule</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">새로운 시즌이 시작되는 주기를 Cron 표현식으로 지정합니다. 예를 들어, '0 9 15 * *'로 설정하면 매달 15일 오전 9시에 리더보드가 초기화되고 새로운 시즌이 시작됩니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">LeaderboardSeasonResetInfo</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 LeaderBoardSeasonResetInfo를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1389 -->
