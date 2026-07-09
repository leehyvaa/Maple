---
id: 478
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Environment"
content_sha256: 246fc0a1bb542636a388799882da162dd571e6048a628b21f53d5a9081e8911b
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 8
html_tables: 8
type_badges: []
full_official_content: true
---

# Environment

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Environment`
- 분류: `Misc / Environment`
- 페이지 ID: `478`
- 멤버 행: `8`
- 원문 HTML 표: `8`
- 섹션별 멤버: `Properties` 1, `Methods` 7
- 배지: `ReadOnly` 1, `ClientOnly` 1

## 소스

[원본 API JSON](../../_source/api/p478.json) · [원본 content](../../_source/pages/p478.md) · [원본 info](../../_source/info/p478.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Environment)

## 멤버 빠른 찾기

<a id="member-string-worldid-0001-2bdb6bbe"></a>
### `string WorldId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 월드의 Id입니다.

<a id="member-string-getapplicationversion-0002-2d16d71e"></a>
### `string GetApplicationVersion()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 실행 중인 어플리케이션의 버전 정보를 반환합니다.

<a id="member-boolean-ismakeredit-0003-88001949"></a>
### `boolean IsMakerEdit()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 환경이 제작 중인 월드이고, 편집 상태인지 여부를 반환합니다.

<a id="member-boolean-ismakerplay-0004-0b1d03fd"></a>
### `boolean IsMakerPlay()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 환경이 제작 중인 월드이고, 플레이 상태인지 여부를 반환합니다.

<a id="member-boolean-ismobileplatform-0005-a359d007"></a>
### `boolean IsMobilePlatform()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 플랫폼이 모바일 플랫폼인지 여부를 반환합니다.

<a id="member-boolean-ispcplatform-0006-67e55932"></a>
### `boolean IsPCPlatform()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 플랫폼이 PC 플랫폼인지 여부를 반환합니다.

<a id="member-boolean-isplay-0007-e03b881b"></a>
### `boolean IsPlay()`
- 종류: `Methods`
- 배지: 없음
- 설명: 플레이 상태인지 여부를 반환합니다.

<a id="member-boolean-ispublishedplay-0008-f9bd7da9"></a>
### `boolean IsPublishedPlay()`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 환경이 출시된 환경이고, 플레이 상태인지 여부를 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=478 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

실행 환경 정보를 제공합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">WorldId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 월드의 Id입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetApplicationVersion</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 중인 어플리케이션의 버전 정보를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsMakerEdit</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 환경이 제작 중인 월드이고, 편집 상태인지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsMakerPlay</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 환경이 제작 중인 월드이고, 플레이 상태인지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsMobilePlatform</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 플랫폼이 모바일 플랫폼인지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsPCPlatform</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 플랫폼이 PC 플랫폼인지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsPlay</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">플레이 상태인지 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsPublishedPlay</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 환경이 출시된 환경이고, 플레이 상태인지 여부를 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=478 -->
