---
id: 485
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Item"
content_sha256: beb280deedaf1273c378af2e2b1d4a4d7830851bda177ac92149ac24df947b56
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 9
html_tables: 9
type_badges: []
full_official_content: true
---

# Item

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Item`
- 분류: `Misc / Item`
- 페이지 ID: `485`
- 멤버 행: `9`
- 원문 HTML 표: `9`
- 섹션별 멤버: `Properties` 8, `Methods` 1
- 배지: `ReadOnly` 7

## 소스

[원본 API JSON](../../_source/api/p485.json) · [원본 content](../../_source/pages/p485.md) · [원본 info](../../_source/info/p485.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Item)

## 멤버 빠른 찾기

<a id="member-string-description-0001-16eb7a6d"></a>
### `string Description`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: UserItemDataSet 테이블에 정의된 아이템의 설명입니다.

<a id="member-string-guid-0002-7b6b1615"></a>
### `string GUID`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 아이템의 GUID입니다.

<a id="member-string-iconruid-0003-d4a4cbdd"></a>
### `string IconRUID`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: UserItemDataSet 테이블에 정의된 아이템의 IconRUID입니다.

<a id="member-int32-itemcount-0004-d516e31d"></a>
### `int32 ItemCount`
- 종류: `Properties`
- 배지: 없음
- 설명: 아이템의 수량입니다.

<a id="member-string-itemdatatablename-0005-8037267d"></a>
### `string ItemDataTableName`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: UserItemDataSet 테이블에 정의된 아이템의 이름입니다.

<a id="member-userdatarow-itemtabledata-0006-282639ee"></a>
### `UserDataRow ItemTableData`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: UserItemDataSet 테이블에 정의된 아이템 데이터입니다.

<a id="member-string-itemtypename-0007-ae257d9b"></a>
### `string ItemTypeName`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 아이템의 스크립트 타입명입니다.

<a id="member-string-owner-0008-7995c92f"></a>
### `string Owner`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 아이템의 소유자입니다. UserID 또는 InventoryComponentID를 반환합니다.

<a id="member-int32-getsize-0009-7b02a8ff"></a>
### `int32 GetSize()`
- 종류: `Methods`
- 배지: 없음
- 설명: 아이템 데이터의 크기를 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=485 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

월드 내의 아이템을 나타냅니다. 아이템의 구성 정보를 포함합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Description</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UserItemDataSet 테이블에 정의된 아이템의 설명입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">GUID</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아이템의 GUID입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">IconRUID</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UserItemDataSet 테이블에 정의된 아이템의 IconRUID입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">ItemCount</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아이템의 수량입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ItemDataTableName</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UserItemDataSet 테이블에 정의된 아이템의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p715--userdatarow.md>UserDataRow</a></span> <span style="font-weight:bold">ItemTableData</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">UserItemDataSet 테이블에 정의된 아이템 데이터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ItemTypeName</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아이템의 스크립트 타입명입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Owner</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아이템의 소유자입니다. UserID 또는 InventoryComponentID를 반환합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">GetSize</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아이템 데이터의 크기를 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=485 -->
