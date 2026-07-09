---
id: 1065
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Regex"
content_sha256: 3a5cfca8ad093290dc19c0a7a7402508b722cb4ec0a4ec64b4dbeb2c784ddd35
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 23
html_tables: 23
type_badges: []
full_official_content: true
---

# Regex

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Regex`
- 분류: `Misc / Regex`
- 페이지 ID: `1065`
- 멤버 행: `23`
- 원문 HTML 표: `23`
- 섹션별 멤버: `Properties` 1, `Constructors` 2, `Methods` 20
- 배지: `ReadOnly` 1

## 소스

[원본 API JSON](../../_source/api/p1065.json) · [원본 content](../../_source/pages/p1065.md) · [원본 info](../../_source/info/p1065.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Regex)

## 멤버 빠른 찾기

<a id="member-boolean-isrighttoleft-0001-71042990"></a>
### `boolean IsRightToLeft`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 정규식 매치 방향이 오른쪽에서 왼쪽인지를 확인합니다.

<a id="member-regex-string-pattern-0002-1d4e603a"></a>
### `Regex(string pattern)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 기본값으로 Regex를 초기화합니다.

<a id="member-regex-string-pattern-regexoption-options-0003-317b5cb4"></a>
### `Regex(string pattern, RegexOption options)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 pattern, options 값으로 Regex를 초기화합니다.

<a id="member-table-string-getgroupnames-0004-022b733b"></a>
### `table<string> GetGroupNames()`
- 종류: `Methods`
- 배지: 없음
- 설명: 정규식에 대한 그룹 이름들을 반환합니다.

<a id="member-table-int32-getgroupnumbers-0005-d696fcca"></a>
### `table<int32> GetGroupNumbers()`
- 종류: `Methods`
- 배지: 없음
- 설명: 정규식에 대한 그룹 번호들을 반환합니다.

<a id="member-string-groupnamefromnumber-int32-number-0006-96084bc7"></a>
### `string GroupNameFromNumber(int32 number)`
- 종류: `Methods`
- 배지: 없음
- 설명: 그룹 번호가 number인 그룹의 이름을 가져옵니다. 일치하는 항목이 없는 경우 nil을 반환합니다.

<a id="member-int32-groupnumberfromname-string-name-0007-20fd57b5"></a>
### `int32 GroupNumberFromName(string name)`
- 종류: `Methods`
- 배지: 없음
- 설명: 그룹 이름이 name인 그룹의 번호를 가져옵니다. 일치하는 항목이 없는 경우 -1을 반환합니다.

<a id="member-boolean-ismatch-string-origin-0008-bbfc43e2"></a>
### `boolean IsMatch(string origin)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 항목이 있는지 확인합니다.

<a id="member-boolean-ismatch-string-origin-int32-startindex-0009-eed05d64"></a>
### `boolean IsMatch(string origin, int32 startIndex)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장의 startIndex부터 정규식 패턴과 일치하는 항목이 있는지 확인합니다.

<a id="member-regexmatch-match-string-origin-0010-b34f3aa7"></a>
### `RegexMatch Match(string origin)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 첫 번째 항목을 검색합니다. 실패 시 nil을 반환합니다.

<a id="member-regexmatch-match-string-origin-int32-startindex-0011-55a78d91"></a>
### `RegexMatch Match(string origin, int32 startIndex)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 startIndex부터 정규식 패턴과 일치하는 첫 번째 항목을 검색합니다. 실패 시 nil이 반환됩니다.

<a id="member-regexmatch-match-string-origin-int32-startindex-int32-length-0012-31e1412c"></a>
### `RegexMatch Match(string origin, int32 startIndex, int32 length)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 startIndex부터 지정된 길이의 문자열 내에서 정규식 패턴에 일치하는 첫 번째 항목을 검색합니다. 정규식 실패 시 nil이 반환됩니다.

<a id="member-table-regexmatch-matches-string-origin-0013-c18d0333"></a>
### `table<RegexMatch> Matches(string origin)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 모든 항목을 검색합니다.

<a id="member-table-regexmatch-matches-string-origin-int32-startindex-0014-7365a451"></a>
### `table<RegexMatch> Matches(string origin, int32 startIndex)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장의 startIndex부터 정규식 패턴과 일치하는 모든 항목을 검색합니다.

<a id="member-string-replace-string-origin-string-replacement-0015-923bd282"></a>
### `string Replace(string origin, string replacement)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 모든 항목을 replacement으로 변경합니다. 실패 시 nil을 반환합니다.

<a id="member-string-replace-string-origin-string-replacement-int32-count-0016-78dddefb"></a>
### `string Replace(string origin, string replacement, int32 count)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 항목을 지정된 개수까지 replacement 으로 변경합니다. 실패 시 nil을 반환합니다.

<a id="member-string-replace-string-origin-string-replacement-int32-count-int32-startindex-0017-b72e601b"></a>
### `string Replace(string origin, string replacement, int32 count, int32 startIndex)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 startIndex부터 정규식 패턴과 일치하는 항목을 찾습니다. 찾은 항목을 지정된 개수까지 replacement으로 변경합니다. 실패 시 nil을 반환합니다.

<a id="member-string-replacebyevaluator-string-origin-func-regexmatch-string-evaluator-0018-5adc3ade"></a>
### `string ReplaceByEvaluator(string origin, func<RegexMatch> -> string evaluator)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 모든 항목을 evaluator로 반환된 문자열로 변경합니다. 실패 시 nil을 반환합니다.

<a id="member-string-replacebyevaluator-string-origin-func-regexmatch-string-evaluator-int32-c-0019-61c88da9"></a>
### `string ReplaceByEvaluator(string origin, func<RegexMatch> -> string evaluator, int32 count)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 항목을 지정된 개수까지 evaluator로 반환된 문자열로 변경합니다. 실패 시 nil을 반환합니다.

<a id="member-string-replacebyevaluator-string-origin-func-regexmatch-string-evaluator-int32-c-0020-8403a619"></a>
### `string ReplaceByEvaluator(string origin, func<RegexMatch> -> string evaluator, int32 count, int32 startIndex)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장의 startIndex부터 정규식 패턴과 일치하는 항목을 지정된 개수까지 evaluator로 반환된 문자열로 변경합니다. 실패 시 nil을 반환합니다.

<a id="member-table-string-split-string-origin-0021-93ea8674"></a>
### `table<string> Split(string origin)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴에 일치하는 항목을 기준으로 문자열을 분할합니다. 실패 시 nil을 반환합니다.

<a id="member-table-string-split-string-origin-int32-count-0022-60ab2304"></a>
### `table<string> Split(string origin, int32 count)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장에서 정규식 패턴과 일치하는 항목을 기준으로 문자열을 분할합니다. 지정된 개수까지만 분할합니다. 실패 시 nil을 반환합니다.

<a id="member-table-string-split-string-origin-int32-count-int32-startindex-0023-b6731d77"></a>
### `table<string> Split(string origin, int32 count, int32 startIndex)`
- 종류: `Methods`
- 배지: 없음
- 설명: origin 문장의 startIndex부터 정규식 패턴과 일치하는 항목을 기준으로 문자열을 분할합니다. 지정된 개수까지만 분할합니다. 실패 시 nil을 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1065 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

정규식으로 문자열을 검색하고 치환할 수 있습니다. 정규식은 제한 시간이 있으므로 일정 시간 안에 완료하지 않으면 실패합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsRightToLeft</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정규식 매치 방향이 오른쪽에서 왼쪽인지를 확인합니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">Regex</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">pattern</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">기본값으로 Regex를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">Regex</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">pattern</span>, <span style="color:#3167ad">RegexOption</span> <span style="font-weight:normal">options</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 pattern, options 값으로 Regex를 초기화합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">GetGroupNames</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정규식에 대한 그룹 이름들을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;int32&gt;</a></span></span> <span style="font-weight:bold">GetGroupNumbers</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정규식에 대한 그룹 번호들을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GroupNameFromNumber</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">number</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그룹 번호가 number인 그룹의 이름을 가져옵니다. 일치하는 항목이 없는 경우 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">GroupNumberFromName</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그룹 이름이 name인 그룹의 번호를 가져옵니다. 일치하는 항목이 없는 경우 -1을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsMatch</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 항목이 있는지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsMatch</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장의 startIndex부터 정규식 패턴과 일치하는 항목이 있는지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1068--regexmatch.md>RegexMatch</a></span></span> <span style="font-weight:bold">Match</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 첫 번째 항목을 검색합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1068--regexmatch.md>RegexMatch</a></span></span> <span style="font-weight:bold">Match</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 startIndex부터 정규식 패턴과 일치하는 첫 번째 항목을 검색합니다. 실패 시 nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1068--regexmatch.md>RegexMatch</a></span></span> <span style="font-weight:bold">Match</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">length</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 startIndex부터 지정된 길이의 문자열 내에서 정규식 패턴에 일치하는 첫 번째 항목을 검색합니다. 정규식 실패 시 nil이 반환됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;RegexMatch&gt;</a></span></span> <span style="font-weight:bold">Matches</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 모든 항목을 검색합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;RegexMatch&gt;</a></span></span> <span style="font-weight:bold">Matches</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장의 startIndex부터 정규식 패턴과 일치하는 모든 항목을 검색합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Replace</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">replacement</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 모든 항목을 replacement으로 변경합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Replace</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">replacement</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">count</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 항목을 지정된 개수까지 replacement 으로 변경합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Replace</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">replacement</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">count</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 startIndex부터 정규식 패턴과 일치하는 항목을 찾습니다. 찾은 항목을 지정된 개수까지 replacement으로 변경합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">ReplaceByEvaluator</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;RegexMatch&gt; -&gt; string</span></span> <span style="font-weight:normal">evaluator</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 모든 항목을 evaluator로 반환된 문자열로 변경합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">ReplaceByEvaluator</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;RegexMatch&gt; -&gt; string</span></span> <span style="font-weight:normal">evaluator</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">count</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 항목을 지정된 개수까지 evaluator로 반환된 문자열로 변경합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">ReplaceByEvaluator</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;RegexMatch&gt; -&gt; string</span></span> <span style="font-weight:normal">evaluator</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">count</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장의 startIndex부터 정규식 패턴과 일치하는 항목을 지정된 개수까지 evaluator로 반환된 문자열로 변경합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">Split</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴에 일치하는 항목을 기준으로 문자열을 분할합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">Split</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">count</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장에서 정규식 패턴과 일치하는 항목을 기준으로 문자열을 분할합니다. 지정된 개수까지만 분할합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;string&gt;</a></span></span> <span style="font-weight:bold">Split</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">origin</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">count</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">startIndex</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">origin 문장의 startIndex부터 정규식 패턴과 일치하는 항목을 기준으로 문자열을 분할합니다. 지정된 개수까지만 분할합니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>

# SeeAlso
* [정규식](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1041.md)
* [정규식 언어](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1043.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1065 -->
