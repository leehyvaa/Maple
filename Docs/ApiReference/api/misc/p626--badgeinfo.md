---
id: 626
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/BadgeInfo"
content_sha256: 9d44091f89cdfd113815347305be8c9b0e3ae672c12038f61579b1a12262e9a2
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 9
html_tables: 9
type_badges: []
full_official_content: true
---

# BadgeInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `BadgeInfo`
- 분류: `Misc / BadgeInfo`
- 페이지 ID: `626`
- 멤버 행: `9`
- 원문 HTML 표: `9`
- 섹션별 멤버: `Properties` 9
- 배지: `ReadOnly` 9

## 소스

[원본 API JSON](../../_source/api/p626.json) · [원본 content](../../_source/pages/p626.md) · [원본 info](../../_source/info/p626.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/BadgeInfo)

## 멤버 빠른 찾기

<a id="member-string-description-0001-16eb7a6d"></a>
### `string Description`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 배지의 설명입니다.

<a id="member-datetime-endacquisitionperiod-0002-313409e7"></a>
### `DateTime EndAcquisitionPeriod`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 획득 종료 일시입니다. HasAcquisitionPeriod가 true일 때만 유효한 값을 가집니다.

<a id="member-badgegrade-grade-0003-b4886eab"></a>
### `BadgeGrade Grade`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 배지의 등급입니다.

<a id="member-boolean-hasacquisitionperiod-0004-5f1468c8"></a>
### `boolean HasAcquisitionPeriod`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 획득 기간이 존재하는지 확인합니다.

<a id="member-string-id-0005-235956cb"></a>
### `string Id`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 배지의 Id입니다.

<a id="member-string-name-0006-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 배지의 이름입니다.

<a id="member-datetime-startacquisitionperiod-0007-f636922d"></a>
### `DateTime StartAcquisitionPeriod`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 획득 시작 일시입니다. HasAcquisitionPeriod가 true일 때만 유효한 값을 가집니다.

<a id="member-badgestatus-status-0008-dcfbe227"></a>
### `BadgeStatus Status`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 배지의 획득 가능 상태입니다.

<a id="member-string-thumbnailruid-0009-d4fa0a36"></a>
### `string ThumbnailRUID`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 배지의 섬네일 이미지의 RUID입니다.

<!-- OFFICIAL_CONTENT_START postId=626 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

배지의 정보를 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Description</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 설명입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span> <span style="font-weight:bold">EndAcquisitionPeriod</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">획득 종료 일시입니다. HasAcquisitionPeriod가 true일 때만 유효한 값을 가집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p846--badgegrade.md>BadgeGrade</a></span> <span style="font-weight:bold">Grade</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 등급입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">HasAcquisitionPeriod</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">획득 기간이 존재하는지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Id</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span> <span style="font-weight:bold">StartAcquisitionPeriod</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">획득 시작 일시입니다. HasAcquisitionPeriod가 true일 때만 유효한 값을 가집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p847--badgestatus.md>BadgeStatus</a></span> <span style="font-weight:bold">Status</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 획득 가능 상태입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ThumbnailRUID</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">배지의 섬네일 이미지의 RUID입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=626 -->
