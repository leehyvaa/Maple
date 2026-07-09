---
id: 643
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldShopPurchaseInfo"
content_sha256: 3756d42da072458146b665ce240fc6dc3ad4d83aedd169050966eb4685c05bd9
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# WorldShopPurchaseInfo

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `WorldShopPurchaseInfo`
- 분류: `Misc / WorldShopPurchaseInfo`
- 페이지 ID: `643`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 섹션별 멤버: `Properties` 4, `Methods` 1

## 소스

[원본 API JSON](../../_source/api/p643.json) · [원본 content](../../_source/pages/p643.md) · [원본 info](../../_source/info/p643.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/WorldShopPurchaseInfo)

## 멤버 빠른 찾기

<a id="member-integer-ordernumber-0001-0e4b5f4f"></a>
### `integer OrderNumber`
- 종류: `Properties`
- 배지: 없음
- 설명: 주문번호입니다. 무료 상품 구매 시 0으로 지정됩니다.

<a id="member-string-productid-0002-8069e7f5"></a>
### `string ProductId`
- 종류: `Properties`
- 배지: 없음
- 설명: 구매한 상품의 Id입니다.

<a id="member-string-purchaseid-0003-69184162"></a>
### `string PurchaseId`
- 종류: `Properties`
- 배지: 없음
- 설명: 처리할 구매 Id입니다.

<a id="member-string-userid-0004-01a76de4"></a>
### `string UserId`
- 종류: `Properties`
- 배지: 없음
- 설명: 상품을 구매한 유저 Id입니다.

<a id="member-worldshoppurchaseinfo-clone-0005-7bd79f63"></a>
### `WorldShopPurchaseInfo Clone()`
- 종류: `Methods`
- 배지: 없음
- 설명: 복사본을 생성합니다.

<!-- OFFICIAL_CONTENT_START postId=643 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

WorldShopService에서 사용하는 상품의 구매 정보입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">integer</span> <span style="font-weight:bold">OrderNumber</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">주문번호입니다. 무료 상품 구매 시 0으로 지정됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ProductId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">구매한 상품의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">PurchaseId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">처리할 구매 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">UserId</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상품을 구매한 유저 Id입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">WorldShopPurchaseInfo</span></span> <span style="font-weight:bold">Clone</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">복사본을 생성합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=643 -->
