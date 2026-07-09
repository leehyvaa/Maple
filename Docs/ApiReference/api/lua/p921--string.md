---
id: 921
category: "Lua"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Lua/string"
content_sha256: 3466c46b58f1ac356426e6cd38b6f39f1596ae27d9d0bc46b9c704289b76c084
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 37
html_tables: 37
type_badges: []
full_official_content: true
---

# string

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `string`
- 분류: `Lua / string`
- 페이지 ID: `921`
- 멤버 행: `37`
- 원문 HTML 표: `37`
- 섹션별 멤버: `Functions` 37
- 배지: `Static` 19

## 소스

[원본 API JSON](../../_source/api/p921.json) · [원본 content](../../_source/pages/p921.md) · [원본 info](../../_source/info/p921.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Lua/string)

## 멤버 빠른 찾기

<a id="member-string-upper-0001-e76f1dbc"></a>
### `string upper()`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열을 대문자로 변환하여 반환합니다.

<a id="member-string-lower-0002-6801ae66"></a>
### `string lower()`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열을 소문자로 변환하여 반환합니다.

<a id="member-string-integer-gsub-string-pattern-any-repl-integer-n-0003-5d0f1973"></a>
### `string, integer gsub(string pattern, any repl, integer n)`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. n은 최대 치환 횟수입니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-integer-gsub-string-pattern-any-repl-0004-a8262efc"></a>
### `string, integer gsub(string pattern, any repl)`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-integer-integer-find-string-pattern-integer-init-1-boolean-plain-false-0005-f4eecb1d"></a>
### `integer, integer find(string pattern, integer init = 1, boolean plain = false)`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열에서 pattern의 첫 번째 일치 위치를 찾습니다. 일치하는 부분을 발견하면 문자열의 시작 부분과 끝 부분의 인덱스를 반환합니다. 그렇지 않다면 nil을 반환합니다. init을 통해 시작할 위치를 지정할 수 있습니다. plain에 true 값을 주면 패턴 검사를 수행하지 않습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-reverse-0006-f5f8c06c"></a>
### `string reverse()`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열의 문자를 반대로 변환하여 문자열을 반환합니다.

<a id="member-string-format-any...-args-0007-13b127cb"></a>
### `string format(any... args)`
- 종류: `Functions`
- 배지: 없음
- 설명: 형식이 지정된 문자열을 만들어 반환합니다.

<a id="member-integer...-byte-integer-i-1-integer-j-i-0008-8a054404"></a>
### `integer... byte(integer i = 1, integer j = i)`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열의 숫자 코드를 반환합니다. i에 시작 인덱스와 j에 끝 인덱스를 지정하면 숫자 코드 목록을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-integer-len-0009-07376961"></a>
### `integer len()`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열의 길이를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-rep-integer-n-string-sep-0010-369e0550"></a>
### `string rep(integer n, string sep = "")`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열의 사본 n개를 sep를 구분자로 하여 이어 붙인 문자열을 반환합니다.

<a id="member-func-gmatch-string-pattern-0011-c5153cf9"></a>
### `func gmatch(string pattern)`
- 종류: `Functions`
- 배지: 없음
- 설명: 반복자 함수를 반환합니다. 호출할 때마다 문자열에 대한 pattern의 다음 일치 부분을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-match-string-pattern-integer-init-1-0012-a16a67f1"></a>
### `string match(string pattern, integer init = 1)`
- 종류: `Functions`
- 배지: 없음
- 설명: 문자열에서 pattern의 첫 번째 일치 부분을 반환합니다. init은 탐색을 시작할 위치입니다.

<a id="member-string-pack-any...-args-0013-ebe22fd9"></a>
### `string pack(any... args)`
- 종류: `Functions`
- 배지: 없음
- 설명: 형식 문자열에 따라 만들어진 바이너리 문자열을 반환합니다.

<a id="member-integer-packsize-0014-fb1e9166"></a>
### `integer packsize()`
- 종류: `Functions`
- 배지: 없음
- 설명: 형식 문자열로 string.pack할 때의 문자열 크기를 반환합니다. 형식 문자열에 가변 길이 옵션 's'. 'z'를 사용할 수 없습니다.

<a id="member-string-sub-integer-i-integer-j-1-0015-ffda4c8d"></a>
### `string sub(integer i, integer j = -1)`
- 종류: `Functions`
- 배지: 없음
- 설명: i부터 j까지의 문자열을 반환합니다.

<a id="member-any...-unpack-string-s-integer-pos-1-0016-34585156"></a>
### `any... unpack(string s, integer pos = 1)`
- 종류: `Functions`
- 배지: 없음
- 설명: 형식 문자열에 따라 string.pack을 통해 패킹된 문자열을 반환합니다. pos를 통해 시작 인덱스를 설정할 수 있습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-integer-compare-string-s-0017-7d20d792"></a>
### `integer compare(string s)`
- 종류: `Functions`
- 배지: 없음
- 설명: 두 문자열을 비교합니다. 두 문자열이 동일할 경우 0, 첫 번째 문자열이 더 낮은 경우 0보다 낮은 수를 반환하고 두 번째 문자열이 더 낮은 경우 0보다 큰 수를 반환합니다.

<a id="member-boolean-equals-string-s-0018-aec16729"></a>
### `boolean equals(string s)`
- 종류: `Functions`
- 배지: 없음
- 설명: 두 문자열이 동일한지 확인합니다.

<a id="member-string-upper-string-s-0019-e0cf2382"></a>
### `string upper(string s)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s를 대문자로 변환해 반환합니다.

<a id="member-string-lower-string-s-0020-9649381a"></a>
### `string lower(string s)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s를 소문자로 변환해 반환합니다.

<a id="member-string-integer-gsub-string-s-string-pattern-any-repl-integer-n-0021-e6bf88fe"></a>
### `string, integer gsub(string s, string pattern, any repl, integer n)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. n은 최대 치환 횟수입니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-integer-gsub-string-s-string-pattern-any-repl-0022-a480c8d4"></a>
### `string, integer gsub(string s, string pattern, any repl)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-integer-integer-find-string-s-string-pattern-integer-init-1-boolean-plain-false-0023-cc7b25f4"></a>
### `integer, integer find(string s, string pattern, integer init = 1, boolean plain = false)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s에서 pattern의 첫 번째 일치 위치를 찾습니다. 일치하는 부분을 발견하면 s의 시작 부분과 끝 부분의 인덱스를 반환합니다. 그렇지 않다면 nil을 반환합니다. init을 통해 시작할 위치를 지정할 수 있습니다. plain에 true 값을 주면 패턴 검사를 수행하지 않습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-reverse-string-s-0024-806d2253"></a>
### `string reverse(string s)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s의 문자를 반대로 변환하여 문자열을 반환합니다.

<a id="member-string-format-string-fmt-any...-args-0025-6c0f032c"></a>
### `string format(string fmt, any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 형식이 지정된 문자열을 만들어 반환합니다.

<a id="member-string-char-integer...-args-0026-0b02c500"></a>
### `string char(integer... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 인수로 전달된 숫자 코드를 나타내는 문자열을 생성합니다.

<a id="member-integer...-byte-string-s-integer-i-1-integer-j-i-0027-73816ae2"></a>
### `integer... byte(string s, integer i = 1, integer j = i)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s의 숫자 코드를 반환합니다. i에 시작 인덱스와 j에 끝 인덱스를 지정하면 숫자 코드 목록을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-integer-len-string-s-0028-f6dd415d"></a>
### `integer len(string s)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 전달된 문자열의 길이를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-rep-string-s-integer-n-string-sep-0029-2c2ed2a0"></a>
### `string rep(string s, integer n, string sep = "")`
- 종류: `Functions`
- 배지: `Static`
- 설명: s의 사본 n개를 sep를 구분자로 하여 이어 붙인 문자열을 반환합니다.

<a id="member-func-gmatch-string-s-string-pattern-0030-6924e397"></a>
### `func gmatch(string s, string pattern)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 반복자 함수를 반환합니다. 호출할 때마다 s에 대한 pattern의 다음 일치 부분을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-string-match-string-s-string-pattern-integer-init-1-0031-96f3ca75"></a>
### `string match(string s, string pattern, integer init = 1)`
- 종류: `Functions`
- 배지: `Static`
- 설명: s에서 pattern의 첫 번째 일치 부분을 반환합니다. init은 탐색을 시작할 위치입니다.

<a id="member-string-pack-string-fmt-any...-args-0032-92b55c04"></a>
### `string pack(string fmt, any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 형식 문자열에 따라 만들어진 바이너리 문자열을 반환합니다.

<a id="member-integer-packsize-string-fmt-0033-21f57144"></a>
### `integer packsize(string fmt)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 형식 문자열로 string.pack할 때의 문자열 크기를 반환합니다. 형식 문자열에 가변 길이 옵션 's'. 'z'를 사용할 수 없습니다.

<a id="member-string-sub-string-s-integer-i-integer-j-1-0034-0653e4bf"></a>
### `string sub(string s, integer i, integer j = -1)`
- 종류: `Functions`
- 배지: `Static`
- 설명: i부터 j까지의 문자열을 반환합니다.

<a id="member-any...-unpack-string-fmt-string-s-integer-pos-1-0035-1ac75462"></a>
### `any... unpack(string fmt, string s, integer pos = 1)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 형식 문자열에 따라 string.pack을 통해 패킹된 문자열을 반환합니다. pos를 통해 시작 인덱스를 설정할 수 있습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다.

<a id="member-integer-compare-string-s1-string-s2-0036-843d112a"></a>
### `integer compare(string s1, string s2)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 두 문자열을 비교합니다. 두 문자열이 동일할 경우 0, 첫 번째 문자열이 더 낮은 경우 0보다 낮은 수를 반환하고 두 번째 문자열이 더 낮은 경우 0보다 큰 수를 반환합니다.

<a id="member-boolean-equals-string-s1-string-s2-0037-06deed2d"></a>
### `boolean equals(string s1, string s2)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 두 문자열이 동일한지 확인합니다.

<!-- OFFICIAL_CONTENT_START postId=921 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)


# Functions
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">upper</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 대문자로 변환하여 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">lower</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열을 소문자로 변환하여 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">gsub</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">repl</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">n</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. n은 최대 치환 횟수입니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">gsub</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">repl</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">find</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">init</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">plain</span> = <span style="font-weight:normal">false</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열에서 pattern의 첫 번째 일치 위치를 찾습니다. 일치하는 부분을 발견하면 문자열의 시작 부분과 끝 부분의 인덱스를 반환합니다. 그렇지 않다면 nil을 반환합니다. init을 통해 시작할 위치를 지정할 수 있습니다. plain에 true 값을 주면 패턴 검사를 수행하지 않습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">reverse</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열의 문자를 반대로 변환하여 문자열을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">format</span>(<span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식이 지정된 문자열을 만들어 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer...</span></span> <span style="font-weight:bold">byte</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">i</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">j</span> = <span style="font-weight:normal">i</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열의 숫자 코드를 반환합니다. i에 시작 인덱스와 j에 끝 인덱스를 지정하면 숫자 코드 목록을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">len</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열의 길이를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">rep</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">n</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">sep</span> = <span style="font-weight:normal">""</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열의 사본 n개를 sep를 구분자로 하여 이어 붙인 문자열을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:bold">gmatch</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">반복자 함수를 반환합니다. 호출할 때마다 문자열에 대한 pattern의 다음 일치 부분을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">match</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">init</span> = <span style="font-weight:normal">1</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">문자열에서 pattern의 첫 번째 일치 부분을 반환합니다. init은 탐색을 시작할 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">pack</span>(<span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식 문자열에 따라 만들어진 바이너리 문자열을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">packsize</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식 문자열로 string.pack할 때의 문자열 크기를 반환합니다. 형식 문자열에 가변 길이 옵션 's'. 'z'를 사용할 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">sub</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">i</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">j</span> = <span style="font-weight:normal">-1</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">i부터 j까지의 문자열을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:bold">unpack</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">pos</span> = <span style="font-weight:normal">1</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식 문자열에 따라 string.pack을 통해 패킹된 문자열을 반환합니다. pos를 통해 시작 인덱스를 설정할 수 있습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">compare</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 문자열을 비교합니다. 두 문자열이 동일할 경우 0, 첫 번째 문자열이 더 낮은 경우 0보다 낮은 수를 반환하고 두 번째 문자열이 더 낮은 경우 0보다 큰 수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">equals</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 문자열이 동일한지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">upper</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s를 대문자로 변환해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">lower</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s를 소문자로 변환해 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">gsub</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">repl</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">n</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. n은 최대 치환 횟수입니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">gsub</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">repl</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s에서 모든 pattern을 repl로 치환한 문자열과 총 치환 횟수를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">find</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">init</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">plain</span> = <span style="font-weight:normal">false</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s에서 pattern의 첫 번째 일치 위치를 찾습니다. 일치하는 부분을 발견하면 s의 시작 부분과 끝 부분의 인덱스를 반환합니다. 그렇지 않다면 nil을 반환합니다. init을 통해 시작할 위치를 지정할 수 있습니다. plain에 true 값을 주면 패턴 검사를 수행하지 않습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">reverse</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s의 문자를 반대로 변환하여 문자열을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">format</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">fmt</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식이 지정된 문자열을 만들어 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">char</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">인수로 전달된 숫자 코드를 나타내는 문자열을 생성합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer...</span></span> <span style="font-weight:bold">byte</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">i</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">j</span> = <span style="font-weight:normal">i</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s의 숫자 코드를 반환합니다. i에 시작 인덱스와 j에 끝 인덱스를 지정하면 숫자 코드 목록을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">len</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">전달된 문자열의 길이를 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">rep</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">n</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">sep</span> = <span style="font-weight:normal">""</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s의 사본 n개를 sep를 구분자로 하여 이어 붙인 문자열을 반환합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:bold">gmatch</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">반복자 함수를 반환합니다. 호출할 때마다 s에 대한 pattern의 다음 일치 부분을 반환합니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">match</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">init</span> = <span style="font-weight:normal">1</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">s에서 pattern의 첫 번째 일치 부분을 반환합니다. init은 탐색을 시작할 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">pack</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">fmt</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식 문자열에 따라 만들어진 바이너리 문자열을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">packsize</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">fmt</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식 문자열로 string.pack할 때의 문자열 크기를 반환합니다. 형식 문자열에 가변 길이 옵션 's'. 'z'를 사용할 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:bold">sub</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">i</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">j</span> = <span style="font-weight:normal">-1</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">i부터 j까지의 문자열을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:bold">unpack</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">fmt</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">pos</span> = <span style="font-weight:normal">1</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">형식 문자열에 따라 string.pack을 통해 패킹된 문자열을 반환합니다. pos를 통해 시작 인덱스를 설정할 수 있습니다. 인덱스와 길이는 byte 단위이나, 문자열은 가변 길이 인코딩이므로 다국어 사용에 유의가 필요합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">compare</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s1</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s2</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 문자열을 비교합니다. 두 문자열이 동일할 경우 0, 첫 번째 문자열이 더 낮은 경우 0보다 낮은 수를 반환하고 두 번째 문자열이 더 낮은 경우 0보다 큰 수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">equals</span>(<span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s1</span>, <span style="color:#3167ad"><span style="color:#3167ad">string</span></span> <span style="font-weight:normal">s2</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">두 문자열이 동일한지 확인합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=921 -->
