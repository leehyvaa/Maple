---
id: 642
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldShopProductPages"
content_sha256: 43f12d51b22584314f52ec3d19110678a241fc076b54685f886d687171f3f4c8
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# WorldShopProductPages

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WorldShopProductPages`
- 분류: `Misc / WorldShopProductPages`
- 페이지 ID: `642`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 1, `Methods` 2
- 배지: `Yield` 1

## 소스

[원본 API JSON](../../_source/api/p642.json) · [원본 content](../../_source/pages/p642.md) · [원본 info](../../_source/info/p642.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldShopProductPages)

## 멤버 빠른 찾기

<a id="member-boolean-islastpage-0001-4313bb47"></a>
### `boolean IsLastPage`
- 종류: `Properties`
- 배지: 없음
- 설명: 현재 페이지가 검색 결과의 마지막 페이지인지 확인합니다.

<a id="member-table-worldshopproduct-getcurrentpagedatas-0002-3590de69"></a>
### `table<WorldShopProduct> GetCurrentPageDatas()`
- 종류: `Methods`
- 배지: 없음
- 설명: 검색 결과 중 현재 페이지의 상품 정보 목록을 구합니다. 한 페이지에는 최대 25개의 검색 결과가 포함됩니다.

<a id="member-void-movetonextpageandwait-0003-87cd4dba"></a>
### `void MoveToNextPageAndWait()`
- 종류: `Methods`
- 배지: `Yield`
- 설명: 검색 결과의 다음 페이지로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<!-- OFFICIAL_CONTENT_START postId=642 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

WorldShopService에서 검색한 상품 목록을 페이지 단위로 조회합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLastPage</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 페이지가 검색 결과의 마지막 페이지인지 확인합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;WorldShopProduct&gt;</a></span></span> <span style="font-weight:bold">GetCurrentPageDatas</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">검색 결과 중 현재 페이지의 상품 정보 목록을 구합니다. 한 페이지에는 최대 25개의 검색 결과가 포함됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">MoveToNextPageAndWait</span>() <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">검색 결과의 다음 페이지로 이동합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=642 -->
