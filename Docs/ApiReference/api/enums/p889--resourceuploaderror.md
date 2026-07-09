---
id: 889
category: "Enums"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/ResourceUploadError"
content_sha256: 11c269fbd1c51d2a48a1c20b5056fcfe253638bba7a3580a21704476a32d541b
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 10
html_tables: 3
type_badges: []
full_official_content: true
---

# ResourceUploadError

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ResourceUploadError`
- 분류: `Enums / ResourceUploadError`
- 페이지 ID: `889`
- 멤버 행: `10`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Members` 8, `Methods` 2
- 배지: `Static` 2

## 소스

[원본 API JSON](../../_source/api/p889.json) · [원본 content](../../_source/pages/p889.md) · [원본 info](../../_source/info/p889.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Enums/ResourceUploadError)

## 멤버 빠른 찾기

<a id="member-success-0001-42a8f651"></a>
### `Success`
- 종류: `Members`
- 배지: 없음
- 설명: 리소스 업로드를 완료했습니다.
- 값: 0

<a id="member-internalerror-0002-1d77d7be"></a>
### `InternalError`
- 종류: `Members`
- 배지: 없음
- 설명: 내부 오류로 인해 리소스 업로드에 실패했습니다.
- 값: 1

<a id="member-validationfailed-0003-d777708a"></a>
### `ValidationFailed`
- 종류: `Members`
- 배지: 없음
- 설명: 제작자의 요청 거부, 요청 확인 중 오류 발생으로 업로드에 실패했습니다.
- 값: 2

<a id="member-alreadyinprogress-0004-17cd96d4"></a>
### `AlreadyInProgress`
- 종류: `Members`
- 배지: 없음
- 설명: 이전에 요청한 업로드가 완료되지 않았습니다. 한 번에 하나의 요청만 수행합니다.
- 값: 3

<a id="member-invalidcontent-0005-481f68df"></a>
### `InvalidContent`
- 종류: `Members`
- 배지: 없음
- 설명: 매개 변수로 받은 리소스가 nil입니다.
- 값: 4

<a id="member-harmfulcontent-0006-becb58be"></a>
### `HarmfulContent`
- 종류: `Members`
- 배지: 없음
- 설명: 유해 리소스로 판단되어 업로드에 실패했습니다.
- 값: 412

<a id="member-toolargecontent-0007-0a591480"></a>
### `TooLargeContent`
- 종류: `Members`
- 배지: 없음
- 설명: 기준 크기를 초과한 리소스로 업로드에 실패했습니다.
- 값: 413

<a id="member-toomanyrequests-0008-786a0f0e"></a>
### `TooManyRequests`
- 종류: `Members`
- 배지: 없음
- 설명: 너무 잦은 요청으로 업로드에 실패했습니다.
- 값: 429

<a id="member-resourceuploaderror-castfrom-number-value-0009-81ae83be"></a>
### `ResourceUploadError CastFrom(number value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 숫자를 해당 타입으로 변환합니다.

<a id="member-resourceuploaderror-castfrom-string-value-0010-1987a808"></a>
### `ResourceUploadError CastFrom(string value)`
- 종류: `Methods`
- 배지: `Static`
- 설명: 문자열을 해당 타입으로 변환합니다.

<!-- OFFICIAL_CONTENT_START postId=889 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

리소스 업로드 성공과 실패 결과를 나타냅니다.
# Members
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px"> <thead> <tr> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">이름</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">값</span></th> <th style ="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">설명</span></th> </tr> </thead> <tbody><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">Success</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">0</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">리소스 업로드를 완료했습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">InternalError</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">1</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">내부 오류로 인해 리소스 업로드에 실패했습니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">ValidationFailed</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">2</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">제작자의 요청 거부, 요청 확인 중 오류 발생으로 업로드에 실패했습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">AlreadyInProgress</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">3</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">이전에 요청한 업로드가 완료되지 않았습니다. 한 번에 하나의 요청만 수행합니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">InvalidContent</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">4</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">매개 변수로 받은 리소스가 nil입니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">HarmfulContent</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">412</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">유해 리소스로 판단되어 업로드에 실패했습니다.</td> </tr><tr style="background-color:#ffffff"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">TooLargeContent</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">413</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">기준 크기를 초과한 리소스로 업로드에 실패했습니다.</td> </tr><tr style="background-color:#f9f9f9"> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal"><span style="font-weight:bold">TooManyRequests</span></td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">429</td> <td style="border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:middle;word-break:normal">너무 잦은 요청으로 업로드에 실패했습니다.</td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">ResourceUploadError</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">숫자를 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">ResourceUploadError</span></span> <span style="font-weight:bold">CastFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 해당 타입으로 변환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=889 -->
