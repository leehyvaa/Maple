---
id: 1164
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/NexonOtpStateType"
content_sha256: d84d7cf5ae995458065e08613cc46168401839f25351a5034a52236ee62a75b3
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 3
type_badges: []
full_official_content: true
---

# NexonOtpStateType

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `NexonOtpStateType`
- 분류: `Enums / NexonOtpStateType`
- 페이지 ID: `1164`
- 멤버 행: `5`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Members` 3, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p1164.json) · [원본 content](../../_source/pages/p1164.md) · [원본 info](../../_source/info/p1164.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/NexonOtpStateType)

## 멤버 빠른 찾기

<a id="member-unknown-0001-bc7819b3"></a>
### `Unknown`
- 종류: `Members`
- 배지: 없음
- 설명: 시스템 장애로 2차 인증 사용 여부 값을 받을 수 없습니다.
- 값: -1

<a id="member-inactive-0002-09af574c"></a>
### `Inactive`
- 종류: `Members`
- 배지: 없음
- 설명: 2차 인증을 사용하지 않는 계정입니다. 한국 계정의 경우 넥슨 OTP를 사용하지 않는 계정을 의미합니다. 글로벌 계정의 경우 2차 인증 수단 모드를 사용하지 않는 계정을 의미합니다.
- 값: 0

<a id="member-active-0003-a733b809"></a>
### `Active`
- 종류: `Members`
- 배지: 없음
- 설명: 2차 인증을 마친 경우 반환되는 값입니다. 한국 계정의 경우 넥슨 OTP를 사용합니다. 글로벌 계정의 경우 SMS 또는 Google Authenticator 인증을 사용합니다.
- 값: 1

<a id="member-nexonotpstatetype-castfrom-number-value-0004-fc1f0248"></a>
### `NexonOtpStateType CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-nexonotpstatetype-castfrom-string-value-0005-1b4915dd"></a>
### `NexonOtpStateType CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=1164 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저의 2차 인증 사용 여부를 나타냅니다. 2차 인증은 계정 종류마다 다른 방식으로 적용됩니다.\n한국 계정은 넥슨 OTP를 2차 인증 수단으로 사용합니다.\n글로벌 계정은 SMS, Google Authenticator를 2차 인증 수단으로 사용합니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Unknown</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">-1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">시스템 장애로 2차 인증 사용 여부 값을 받을 수 없습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Inactive</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2차 인증을 사용하지 않는 계정입니다.
한국 계정의 경우 넥슨 OTP를 사용하지 않는 계정을 의미합니다.
글로벌 계정의 경우 2차 인증 수단 모드를 사용하지 않는 계정을 의미합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Active</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2차 인증을 마친 경우 반환되는 값입니다.
한국 계정의 경우 넥슨 OTP를 사용합니다. 글로벌 계정의 경우 SMS 또는 Google Authenticator 인증을 사용합니다.
</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">NexonOtpStateType</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">NexonOtpStateType</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1164 -->
