---
id: 1139
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/AccountTrustLevel"
content_sha256: 148b240e70349f94bb5a247ce9a988b8b5cb7318fc30d245f325717700179f6a
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 6
html_tables: 3
type_badges: []
full_official_content: true
---

# AccountTrustLevel

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AccountTrustLevel`
- 분류: `Enums / AccountTrustLevel`
- 페이지 ID: `1139`
- 멤버 행: `6`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Members` 4, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p1139.json) · [원본 content](../../_source/pages/p1139.md) · [원본 info](../../_source/info/p1139.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/AccountTrustLevel)

## 멤버 빠른 찾기

<a id="member-level0-0001-1731e96b"></a>
### `Level0`
- 종류: `Members`
- 배지: 없음
- 설명: 한국 계정의 경우 e-mail 인증을 하지 않은 계정입니다. 글로벌 계정의 경우 계정 보안 설정에서 SMS와 Google Authenticator 가 모두 활성화되어 있지 않은 계정입니다.
- 값: 0

<a id="member-level1-0002-ea742fae"></a>
### `Level1`
- 종류: `Members`
- 배지: 없음
- 설명: 한국 계정의 경우 e-mail 인증을 완료한 계정입니다. 글로벌 계정의 경우 계정 보안 설정에서 SMS와 Google Authenticator 중 1개만 활성화되었거나 Phone Number가 등록되지 않은 계정입니다. 현재 Level 0과 Level 1을 구분하는 기능은 미구현 되었으므로 Level 1도 UserAccountTrustLevel 값이 0으로 반환됩니다. Level 0과 Level 1을 구분하는 기능은 추후 업데이트 예정입니다.
- 값: 1

<a id="member-level2-0003-bf5d9f50"></a>
### `Level2`
- 종류: `Members`
- 배지: 없음
- 설명: 한국 계정의 경우 e-mail 인증 및 본인 확인을 완료한 계정입니다. 글로벌 계정의 경우, 계정 보안 설정에서 SMS와 Google Authenticator가 활성화되어 있으며, Phone Number도 등록된 계정입니다.
- 값: 2

<a id="member-unknown-0004-bc7819b3"></a>
### `Unknown`
- 종류: `Members`
- 배지: 없음
- 설명: 시스템 장애로 인증 레벨 값을 받을 수 없는 상태입니다.
- 값: 1000000

<a id="member-accounttrustlevel-castfrom-number-value-0005-6946bab2"></a>
### `AccountTrustLevel CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-accounttrustlevel-castfrom-string-value-0006-23c5fb17"></a>
### `AccountTrustLevel CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=1139 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

유저 계정의 인증 레벨입니다. 계정 종류마다 계정 인증 방식이 다르게 적용됩니다.\n한국 계정은 넥슨 OTP를 2차 인증 수단으로 사용합니다.\n글로벌 계정의 경우 SMS, Google Authenticator를 2차 인증 수단으로 사용합니다.\n지정된 레벨에 부합하지 않는 유저에게 계정 종류별 확인해야 하는 항목을 안내하는 것을 권장합니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Level0</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">한국 계정의 경우 e-mail 인증을 하지 않은 계정입니다.
글로벌 계정의 경우 계정 보안 설정에서 SMS와 Google Authenticator 가 모두 활성화되어 있지 않은 계정입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Level1</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">한국 계정의 경우 e-mail 인증을 완료한 계정입니다.
글로벌 계정의 경우 계정 보안 설정에서 SMS와 Google Authenticator 중 1개만 활성화되었거나 Phone Number가 등록되지 않은 계정입니다.
현재 Level 0과 Level 1을 구분하는 기능은 미구현 되었으므로 Level 1도 UserAccountTrustLevel 값이 0으로 반환됩니다. Level 0과 Level 1을 구분하는 기능은 추후 업데이트 예정입니다. </td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Level2</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">한국 계정의 경우 e-mail 인증 및 본인 확인을 완료한 계정입니다.
글로벌 계정의 경우, 계정 보안 설정에서 SMS와 Google Authenticator가 활성화되어 있으며, Phone Number도 등록된 계정입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Unknown</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1000000</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">시스템 장애로 인증 레벨 값을 받을 수 없는 상태입니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">AccountTrustLevel</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">AccountTrustLevel</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1139 -->
