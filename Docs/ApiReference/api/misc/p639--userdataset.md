---
id: 639
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/UserDataSet"
content_sha256: 667e63ae617060796e64ae1411c387526f13fdb47a6dcea9d8a13b51174ec667
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 12
html_tables: 12
type_badges: []
full_official_content: true
---

# UserDataSet

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `UserDataSet`
- 분류: `Misc / UserDataSet`
- 페이지 ID: `639`
- 멤버 행: `12`
- 원문 HTML 표: `12`
- 섹션별 멤버: `Properties` 4, `Methods` 8
- 배지: `ReadOnly` 4, `HideFromInspector` 3

## 소스

[원본 API JSON](../../_source/api/p639.json) · [원본 content](../../_source/pages/p639.md) · [원본 info](../../_source/info/p639.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/UserDataSet)

## 멤버 빠른 찾기

<a id="member-readonlylist-string-columns-0001-01675d3c"></a>
### `ReadOnlyList<string> Columns`
- 종류: `Properties`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 데이터 테이블의 각 열의 내용을 담고 있는 리스트입니다.

<a id="member-string-id-0002-235956cb"></a>
### `string Id`
- 종류: `Properties`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 데이터 테이블의 Id입니다.

<a id="member-string-name-0003-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 데이터 테이블의 이름입니다.

<a id="member-boolean-serveronly-0004-d0698b9e"></a>
### `boolean ServerOnly`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 데이터 테이블 서버 전용 여부를 설정합니다. true일 경우 서버에서만 사용할 수 있습니다.

<a id="member-userdatarow-findrow-string-columnname-string-value-0005-af98cd5f"></a>
### `UserDataRow FindRow(string columnName, string value)`
- 종류: `Methods`
- 배지: 없음
- 설명: columnName에 해당하는 열의 셀들 중 값이 value와 같은 행을 가져옵니다. 없을 경우 nil이 반환됩니다.

<a id="member-table-userdatarow-getallrow-0006-f4313e1c"></a>
### `table<UserDataRow> GetAllRow()`
- 종류: `Methods`
- 배지: 없음
- 설명: 테이블의 모든 행의 내용을 가져옵니다.

<a id="member-string-getcell-int32-row_1based-int32-col_1based-0007-2d24d13e"></a>
### `string GetCell(int32 row_1based, int32 col_1based)`
- 종류: `Methods`
- 배지: 없음
- 설명: 테이블의 셀 내용을 가져옵니다. 범위 밖의 셀에 접근하는 경우, nil이 반환됩니다.

<a id="member-string-getcell-int32-row_1based-string-columnname-0008-bd3cedfb"></a>
### `string GetCell(int32 row_1based, string columnName)`
- 종류: `Methods`
- 배지: 없음
- 설명: 테이블의 셀 내용을 가져옵니다. 범위 밖의 셀에 접근하는 경우, nil이 반환됩니다.

<a id="member-table-string-getcolumn-int32-index_1based-0009-09ecffdd"></a>
### `table<string> GetColumn(int32 index_1based)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 열의 내용을 가져옵니다. 범위 밖의 열에 접근하는 경우, nil이 반환됩니다.

<a id="member-table-string-getcolumn-string-columnname-0010-ee4e6e36"></a>
### `table<string> GetColumn(string columnName)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 열의 내용을 가져옵니다. 범위 밖의 열에 접근하는 경우, nil이 반환됩니다.

<a id="member-userdatarow-getrow-int32-index_1based-0011-a770e8d8"></a>
### `UserDataRow GetRow(int32 index_1based)`
- 종류: `Methods`
- 배지: 없음
- 설명: 해당 행의 내용을 가져옵니다. 범위 밖의 행에 접근하는 경우, nil이 반환됩니다.

<a id="member-int32-getrowcount-0012-0a33d7e2"></a>
### `int32 GetRowCount()`
- 종류: `Methods`
- 배지: 없음
- 설명: 테이블의 행 개수를 가져옵니다.

<!-- OFFICIAL_CONTENT_START postId=639 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저가 제작한 데이터 테이블입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p1024--readonlylist-1.md>ReadOnlyList&lt;string&gt;</a></span> <span style="font-weight:bold">Columns</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">데이터 테이블의 각 열의 내용을 담고 있는 리스트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Id</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">데이터 테이블의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">데이터 테이블의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ServerOnly</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">데이터 테이블 서버 전용 여부를 설정합니다. true일 경우 서버에서만 사용할 수 있습니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p715--userdatarow.md>UserDataRow</a></span></span> <span style="font-weight:bold">FindRow</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">columnName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">columnName에 해당하는 열의 셀들 중 값이 value와 같은 행을 가져옵니다. 없을 경우 nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;UserDataRow&gt;</a></span></span> <span style="font-weight:bold">GetAllRow</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블의 모든 행의 내용을 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetCell</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">row_1based</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">col_1based</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블의 셀 내용을 가져옵니다. 범위 밖의 셀에 접근하는 경우, nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetCell</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">row_1based</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">columnName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블의 셀 내용을 가져옵니다. 범위 밖의 셀에 접근하는 경우, nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">GetColumn</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index_1based</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 열의 내용을 가져옵니다. 범위 밖의 열에 접근하는 경우, nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">GetColumn</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">columnName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 열의 내용을 가져옵니다. 범위 밖의 열에 접근하는 경우, nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p715--userdatarow.md>UserDataRow</a></span></span> <span style="font-weight:bold">GetRow</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index_1based</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">해당 행의 내용을 가져옵니다. 범위 밖의 행에 접근하는 경우, nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">GetRowCount</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블의 행 개수를 가져옵니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=639 -->
