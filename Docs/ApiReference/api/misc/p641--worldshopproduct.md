---
id: 641
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldShopProduct"
content_sha256: b1dbec89030b82c953a558f3c31fa320b70e11dcfe3f08c1e903d6237be46273
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 10
html_tables: 10
type_badges: []
full_official_content: true
---

# WorldShopProduct

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WorldShopProduct`
- 분류: `Misc / WorldShopProduct`
- 페이지 ID: `641`
- 멤버 행: `10`
- 원문 HTML 표: `10`
- 섹션별 멤버: `Properties` 10

## 소스

[원본 API JSON](../../_source/api/p641.json) · [원본 content](../../_source/pages/p641.md) · [원본 info](../../_source/info/p641.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldShopProduct)

## 멤버 빠른 찾기

<a id="member-string-description-0001-16eb7a6d"></a>
### `string Description`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품의 설명입니다.

<a id="member-datetime-endsalesperiod-0002-4ca2ddd1"></a>
### `DateTime EndSalesPeriod`
- 종류: `Properties`
- 배지: 없음
- 설명: 판매 종료 일시입니다. HasSalesPeriod가 true일 때만 유효한 값을 가집니다.

<a id="member-boolean-hassalesperiod-0003-c770dfbd"></a>
### `boolean HasSalesPeriod`
- 종류: `Properties`
- 배지: 없음
- 설명: 판매 기간이 설정되어 있는지 확인합니다.

<a id="member-string-id-0004-235956cb"></a>
### `string Id`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품의 식별자입니다.

<a id="member-string-name-0005-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품의 이름입니다.

<a id="member-int32-price-0006-1fcdd0e7"></a>
### `int32 Price`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품의 가격입니다.

<a id="member-datetime-startsalesperiod-0007-1bc471c5"></a>
### `DateTime StartSalesPeriod`
- 종류: `Properties`
- 배지: 없음
- 설명: 판매 시작 일시입니다. HasSalesPeriod가 true일 때만 유효한 값을 가집니다.

<a id="member-worldshopproductstatus-status-0008-86c3fa8b"></a>
### `WorldShopProductStatus Status`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품의 판매 상태입니다.

<a id="member-string-thumbnailruid-0009-d4fa0a36"></a>
### `string ThumbnailRUID`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품의 섬네일 이미지의 RUID입니다.

<a id="member-worldshopproducttype-type-0010-4751dd62"></a>
### `WorldShopProductType Type`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품의 종류입니다.

<!-- OFFICIAL_CONTENT_START postId=641 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

WorldShopService를 통해 얻은 상품의 정보입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Description</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 설명입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span> <span style="font-weight:bold">EndSalesPeriod</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">판매 종료 일시입니다. HasSalesPeriod가 true일 때만 유효한 값을 가집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">HasSalesPeriod</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">판매 기간이 설정되어 있는지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Id</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 식별자입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Price</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 가격입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span> <span style="font-weight:bold">StartSalesPeriod</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">판매 시작 일시입니다. HasSalesPeriod가 true일 때만 유효한 값을 가집니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p909--worldshopproductstatus.md>WorldShopProductStatus</a></span> <span style="font-weight:bold">Status</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 판매 상태입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ThumbnailRUID</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 섬네일 이미지의 RUID입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p910--worldshopproducttype.md>WorldShopProductType</a></span> <span style="font-weight:bold">Type</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품의 종류입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=641 -->
