---
id: 917
category: "Lua"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Lua/global"
content_sha256: 4736c6ad59c76aa233770f9eecdf2bbb1d93a01f7688ae3e16d6ddd10fb9bfbf
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 25
html_tables: 25
type_badges: []
full_official_content: true
---

# global

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `global`
- 분류: `Lua / global`
- 페이지 ID: `917`
- 멤버 행: `25`
- 원문 HTML 표: `25`
- 섹션별 멤버: `Functions` 25
- 배지: `Static` 25

## 소스

[원본 API JSON](../../_source/api/p917.json) · [원본 content](../../_source/pages/p917.md) · [원본 info](../../_source/info/p917.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Lua/global)

## 멤버 빠른 찾기

<a id="member-any-assert-any-v-string-message-assertion-failed-0001-35e72898"></a>
### `any assert(any v, string message = "assertion failed!")`
- 종류: `Functions`
- 배지: `Static`
- 설명: v의 값이 false 또는 nil이면 error를 호출합니다. 그렇지 않다면 인수 전체를 반환합니다. 오류의 경우 message가 오류 객체가 되며 인수가 없으면 "assertion failed!"을 사용합니다

<a id="member-void-error-string-message-integer-level-1-0002-3730b90f"></a>
### `void error(string message, integer level = 1)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 함수를 종료하고 에러 메시지를 반환합니다.

<a id="member-any-collectgarbage-string-opt-collect-any-arg-nil-0003-18f48902"></a>
### `any collectgarbage(string opt = "collect", any arg = nil)`
- 종류: `Functions`
- 배지: `Static`
- 설명: garbage collector의 포괄적 인터페이스입니다. opt에 따라서 다양한 기능을 수행합니다.

<a id="member-any-getmetatable-any-object-0004-0724eedf"></a>
### `any getmetatable(any object)`
- 종류: `Functions`
- 배지: `Static`
- 설명: object에 메타테이블이 없으면 nil을 반환합니다. 메타테이블에 __metatable 필드가 있으면 연계된 값을 반환합니다. 그 외에는 object의 메타테이블을 반환합니다.

<a id="member-func-any-integer-ipairs-any-t-0005-ff412735"></a>
### `func, any, integer ipairs(any t)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 반복자 함수, t, 숫자 0을 반환합니다. 반복문에서 사용할 때 숫자 인덱스와 요소를 반복할 수 있습니다.

<a id="member-any-any-next-table-table-any-index-nil-0006-c3e137c6"></a>
### `any, any next(table table, any index = nil)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 테이블의 다음 키와 요소를 반환합니다. Index가 지정된 경우 index를 기반으로 다음 키와 요소를 반환합니다. 숫자 인덱스의 경우에도 인덱스가 나오는 순서는 알 수 없습니다.

<a id="member-func-any-any-pairs-any-t-0007-88ed11fe"></a>
### `func, any, any pairs(any t)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 반복자 함수, t, nil을 반환합니다. 반복문에서 사용할 때 t의 키와 요소를 반복할 수 있습니다.

<a id="member-boolean-any...-pcall-func-f-any...-args-0008-7ed79fd6"></a>
### `boolean, any... pcall(func f, any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 주어진 인수들을 가지고 함수 f를 보호 모드로 호출합니다. f 안에서 오류가 발생하더라도 외부로 전달되지 않습니다. 대신 pcall이 오류를 잡아서 상태 코드를 반환합니다. 첫 번째 결과는 오류가 없으면 true를 반환하고, 두 번째 결과는 함수의 결괏값을 반환합니다. 오류 발생 시 false와 오류 메시지를 반환합니다.

<a id="member-void-print-any...-args-0009-15436ed5"></a>
### `void print(any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 임의 개수의 인수를 받아 tostring 함수로 각 인수를 문자열로 변환한 값을 출력합니다.

<a id="member-boolean-rawequal-any-v1-any-v2-0010-faf54ea8"></a>
### `boolean rawequal(any v1, any v2)`
- 종류: `Functions`
- 배지: `Static`
- 설명: __eq 메타메소드 호출 없이 v1이 v2와 같은지 확인합니다.

<a id="member-any-rawget-table-table-any-index-0011-e207543c"></a>
### `any rawget(table table, any index)`
- 종류: `Functions`
- 배지: `Static`
- 설명: __index 메타메소드 호출 없이 t[index]의 진짜 값을 얻습니다.

<a id="member-integer-rawlen-any-v-0012-7ca0d3d0"></a>
### `integer rawlen(any v)`
- 종류: `Functions`
- 배지: `Static`
- 설명: __len 메타메소드 호출 없이 v의 길이를 반환합니다.

<a id="member-table-rawset-table-table-any-index-any-value-0013-38cc4954"></a>
### `table rawset(table table, any index, any value)`
- 종류: `Functions`
- 배지: `Static`
- 설명: __newindex 메타메소드 호출 없이 t[index]의 값을 value로 설정하고 테이블을 반환합니다.

<a id="member-any...-select-any-index-any...-args-0014-725287ce"></a>
### `any... select(any index, any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: index가 수라면 index번째 뒤의 인수들을 반환합니다. 음수는 인덱스를 끝에서부터 거꾸로 셉니다. index가 수가 아니라면 문자열 "#"이어야 하고 나머지 인수들의 총개수를 반환합니다.

<a id="member-table-setmetatable-table-table-table-metatable-0015-575eb693"></a>
### `table setmetatable(table table, table metatable)`
- 종류: `Functions`
- 배지: `Static`
- 설명: t의 메타테이블을 설정하고 t를 반환합니다.

<a id="member-number-tonumber-any-e-integer-base-10-0016-0ca6054b"></a>
### `number tonumber(any e, integer base = 10)`
- 종류: `Functions`
- 배지: `Static`
- 설명: e를 number로 변환하고 반환합니다. 변환이 불가능하면 nil을 반환합니다. base로 진법을 지정할 수 있습니다.

<a id="member-string-tostring-any-v-0017-1f25ffb3"></a>
### `string tostring(any v)`
- 종류: `Functions`
- 배지: `Static`
- 설명: v를 문자열로 변환합니다. v의 메타테이블에 __tostring 필드가 있으면 v를 매개 변수로 호출하고 결과를 반환합니다.

<a id="member-string-type-any-v-0018-d25a8a61"></a>
### `string type(any v)`
- 종류: `Functions`
- 배지: `Static`
- 설명: v의 타입을 문자열 형태로 반환합니다.

<a id="member-boolean-any...-xpcall-func-f-func-msgh-any...-args-0019-10d499c6"></a>
### `boolean, any... xpcall(func f, func msgh, any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: pcall 함수와 동일하게 사용합니다. 다만, 새 메시지 핸들러 msgh를 설정할 수 있습니다.

<a id="member-table-enum-table-table-0020-0a1af946"></a>
### `table enum(table table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 지정된 테이블의 키와 값을 교환 후 테이블을 반환합니다.

<a id="member-void-wait-number-seconds-0021-447864de"></a>
### `void wait(number seconds)`
- 종류: `Functions`
- 배지: `Static`
- 설명: seconds 동안 현재 스크립트의 실행을 중단합니다.

<a id="member-boolean-isvalid-any-object-0022-c5747cd0"></a>
### `boolean isvalid(any object)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 객체 내부의 상태가 유효한지 확인합니다. nil 여부와 Entity, Component의 삭제 여부를 확인할 수 있습니다.

<a id="member-void-log-any...-args-0023-612f2b80"></a>
### `void log(any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: tostring 함수로 각 인수를 문자열로 변환한 값을 정보 로그로 출력합니다.

<a id="member-void-log_warning-any...-args-0024-e0dc046d"></a>
### `void log_warning(any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: tostring 함수로 각 인수를 문자열로 변환한 값을 경고 로그로 출력합니다.

<a id="member-void-log_error-any...-args-0025-3db013b3"></a>
### `void log_error(any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: tostring 함수로 각 인수를 문자열로 변환한 값을 오류 로그로 출력합니다.

<!-- OFFICIAL_CONTENT_START postId=917 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)


# Functions
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:bold">assert</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">v</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p921--string.md>string</a></span></span> <span style="font-weight:normal">message</span> = <span style="font-weight:normal">"assertion failed!"</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">v의 값이 false 또는 nil이면 error를 호출합니다. 그렇지 않다면 인수 전체를 반환합니다. 오류의 경우 message가 오류 객체가 되며 인수가 없으면 "assertion failed!"을 사용합니다 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">error</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p921--string.md>string</a></span></span> <span style="font-weight:normal">message</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">level</span> = <span style="font-weight:normal">1</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">함수를 종료하고 에러 메시지를 반환합니다.   </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:bold">collectgarbage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p921--string.md>string</a></span></span> <span style="font-weight:normal">opt</span> = <span style="font-weight:normal">"collect"</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">arg</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">garbage collector의 포괄적 인터페이스입니다. opt에 따라서 다양한 기능을 수행합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:bold">getmetatable</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">object</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">object에 메타테이블이 없으면 nil을 반환합니다. 메타테이블에 __metatable 필드가 있으면 연계된 값을 반환합니다. 그 외에는 object의 메타테이블을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">func</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">ipairs</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">반복자 함수, t, 숫자 0을 반환합니다. 반복문에서 사용할 때 숫자 인덱스와 요소를 반복할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:bold">next</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">index</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블의 다음 키와 요소를 반환합니다. Index가 지정된 경우 index를 기반으로 다음 키와 요소를 반환합니다. 숫자 인덱스의 경우에도 인덱스가 나오는 순서는 알 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">func</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:bold">pairs</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">t</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">반복자 함수, t, nil을 반환합니다. 반복문에서 사용할 때 t의 키와 요소를 반복할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:bold">pcall</span>(<span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">f</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">주어진 인수들을 가지고 함수 f를 보호 모드로 호출합니다. f 안에서 오류가 발생하더라도 외부로 전달되지 않습니다. 대신 pcall이 오류를 잡아서 상태 코드를 반환합니다. 첫 번째 결과는 오류가 없으면 true를 반환하고, 두 번째 결과는 함수의 결괏값을 반환합니다. 오류 발생 시 false와 오류 메시지를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">print</span>(<span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">임의 개수의 인수를 받아 tostring 함수로 각 인수를 문자열로 변환한 값을 출력합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">rawequal</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">v1</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">v2</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">__eq 메타메소드 호출 없이 v1이 v2와 같은지 확인합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:bold">rawget</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">index</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">__index 메타메소드 호출 없이 t[index]의 진짜 값을 얻습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">rawlen</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">v</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">__len 메타메소드 호출 없이 v의 길이를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:bold">rawset</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">__newindex 메타메소드 호출 없이 t[index]의 값을 value로 설정하고 테이블을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:bold">select</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">index가 수라면 index번째 뒤의 인수들을 반환합니다. 음수는 인덱스를 끝에서부터 거꾸로 셉니다. index가 수가 아니라면 문자열 "#"이어야 하고 나머지 인수들의 총개수를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:bold">setmetatable</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:normal">metatable</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">t의 메타테이블을 설정하고 t를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">tonumber</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">e</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">base</span> = <span style="font-weight:normal">10</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">e를 number로 변환하고 반환합니다. 변환이 불가능하면 nil을 반환합니다. base로 진법을 지정할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p921--string.md>string</a></span></span> <span style="font-weight:bold">tostring</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">v</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">v를 문자열로 변환합니다. v의 메타테이블에 __tostring 필드가 있으면 v를 매개 변수로 호출하고 결과를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p921--string.md>string</a></span></span> <span style="font-weight:bold">type</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">v</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">v의 타입을 문자열 형태로 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:bold">xpcall</span>(<span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">f</span>, <span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">msgh</span>, <span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">pcall 함수와 동일하게 사용합니다. 다만, 새 메시지 핸들러 msgh를 설정할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:bold">enum</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p922--table.md>table</a></span></span> <span style="font-weight:normal">table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정된 테이블의 키와 값을 교환 후 테이블을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">wait</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">seconds</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">seconds 동안 현재 스크립트의 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">isvalid</span>(<span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">object</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">객체 내부의 상태가 유효한지 확인합니다. nil 여부와 Entity, Component의 삭제 여부를 확인할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">log</span>(<span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">tostring 함수로 각 인수를 문자열로 변환한 값을 정보 로그로 출력합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">log_warning</span>(<span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">tostring 함수로 각 인수를 문자열로 변환한 값을 경고 로그로 출력합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">log_error</span>(<span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">tostring 함수로 각 인수를 문자열로 변환한 값을 오류 로그로 출력합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=917 -->
