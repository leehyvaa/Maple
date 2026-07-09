---
id: 926
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PurchaseLogPages"
content_sha256: e100bc03757102e12dd55a8a0280f66bc58b6baa5705d9cc8bb951590a781a75
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# PurchaseLogPages

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PurchaseLogPages`
- 분류: `Misc / PurchaseLogPages`
- 페이지 ID: `926`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 1, `Methods` 2
- 배지: `ReadOnly` 1, `ServerOnly` 2, `Yield` 1

## 소스

[원본 API JSON](../../_source/api/p926.json) · [원본 content](../../_source/pages/p926.md) · [원본 info](../../_source/info/p926.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/PurchaseLogPages)

## 멤버 빠른 찾기

<a id="member-boolean-islastpage-0001-4313bb47"></a>
### `boolean IsLastPage`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 페이지가 결과의 마지막 페이지인지 여부를 나타냅니다.

<a id="member-table-string-getcurrentpagedatas-0002-694479a3"></a>
### `table<string> GetCurrentPageDatas()`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 현재 페이지의 내용을 반환합니다. 한 페이지에는 최대 1000개의 항목이 포함될 수 있습니다.

<a id="member-void-movetonextpageandwait-0003-87cd4dba"></a>
### `void MoveToNextPageAndWait()`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 다음 페이지로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<!-- OFFICIAL_CONTENT_START postId=926 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

LogStorageService에서 검색한 월드 상품 구매 기록을 페이지 단위로 조회합니다. 임시 제공 기능이며 사용을 권장하지 않습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLastPage</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 페이지가 결과의 마지막 페이지인지 여부를 나타냅니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">GetCurrentPageDatas</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 페이지의 내용을 반환합니다. 한 페이지에는 최대 1000개의 항목이 포함될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">MoveToNextPageAndWait</span>() <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다음 페이지로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=926 -->
