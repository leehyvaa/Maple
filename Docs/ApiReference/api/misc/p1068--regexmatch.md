---
id: 1068
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/RegexMatch"
content_sha256: 1bbca258aef4df4786b5b073b60d3c250447cf75fec523c1cf2f023389b2891b
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 9
html_tables: 9
type_badges: []
full_official_content: true
---

# RegexMatch

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RegexMatch`
- 분류: `Misc / RegexMatch`
- 페이지 ID: `1068`
- 멤버 행: `9`
- 원문 HTML 표: `9`
- 섹션별 멤버: `Properties` 5, `Methods` 4
- 배지: `ReadOnly` 5

## 소스

[원본 API JSON](../../_source/api/p1068.json) · [원본 content](../../_source/pages/p1068.md) · [원본 info](../../_source/info/p1068.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/RegexMatch)

## 멤버 빠른 찾기

<a id="member-int32-index-0001-19d3d4eb"></a>
### `int32 Index`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 원 문자열에서 캡처된 부분 문자열의 첫 번째 위치 인덱스를 가져옵니다.

<a id="member-int32-length-0002-be332903"></a>
### `int32 Length`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 캡처된 부분 문자열의 길이를 가져옵니다.

<a id="member-string-name-0003-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 그룹의 이름입니다.

<a id="member-boolean-success-0004-fad5709e"></a>
### `boolean Success`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 일치 작업의 성공 여부를 반환합니다.

<a id="member-string-text-0005-b38d49a7"></a>
### `string Text`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 캡처된 부분 문자열을 가져옵니다.

<a id="member-table-regexcapture-getcaptures-0006-b2564241"></a>
### `table<RegexCapture> GetCaptures()`
- 종류: `Methods`
- 배지: 없음
- 설명: 캡처링 그룹을 사용해 일치시킨 모든 캡처를 가져옵니다.

<a id="member-table-getgroups-0007-351e218d"></a>
### `table GetGroups()`
- 종류: `Methods`
- 배지: 없음
- 설명: 정규식으로 일치시킨 모든 그룹을 가져옵니다.

<a id="member-regexmatch-nextmatch-0008-b8808496"></a>
### `RegexMatch NextMatch()`
- 종류: `Methods`
- 배지: 없음
- 설명: 마지막으로 일치한 항목 다음 문자에서 시작해 다음 일치 항목에 대한 결과와 새로운 RegexMatch를 가져옵니다. 실패 시 nil을 반환합니다.

<a id="member-string-result-string-replacement-0009-24fd07e1"></a>
### `string Result(string replacement)`
- 종류: `Methods`
- 배지: 없음
- 설명: 단일 일치 항목을 지정된 대체 패턴으로 변경해 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1068 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

정규식으로 찾은 단일 일치 항목의 결과입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Index</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">원 문자열에서 캡처된 부분 문자열의 첫 번째 위치 인덱스를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Length</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">캡처된 부분 문자열의 길이를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">그룹의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Success</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">일치 작업의 성공 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Text</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">캡처된 부분 문자열을 가져옵니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;RegexCapture&gt;</a></span></span> <span style="font-weight:bold">GetCaptures</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">캡처링 그룹을 사용해 일치시킨 모든 캡처를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:bold">GetGroups</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">정규식으로 일치시킨 모든 그룹을 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">RegexMatch</span></span> <span style="font-weight:bold">NextMatch</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">마지막으로 일치한 항목 다음 문자에서 시작해 다음 일치 항목에 대한 결과와 새로운 RegexMatch를 가져옵니다. 실패 시 nil을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">Result</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">replacement</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">단일 일치 항목을 지정된 대체 패턴으로 변경해 반환합니다. </td> </tr> </tbody> </table>

# SeeAlso
* [정규식](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1041.md)
* [정규식 언어](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1043.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1068 -->
