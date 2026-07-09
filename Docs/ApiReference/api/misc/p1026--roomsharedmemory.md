---
id: 1026
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/RoomSharedMemory"
content_sha256: 0633ccda05cac589a47c954660e7cdfa16164f905ccc081cfa5078a6169fb4d2
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 21
html_tables: 21
type_badges: []
full_official_content: true
---

# RoomSharedMemory

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `RoomSharedMemory`
- 분류: `Misc / RoomSharedMemory`
- 페이지 ID: `1026`
- 멤버 행: `21`
- 원문 HTML 표: `21`
- 섹션별 멤버: `Properties` 1, `Methods` 20
- 배지: `ReadOnly` 1, `ServerOnly` 20, `Yield` 10

## 소스

[원본 API JSON](../../_source/api/p1026.json) · [원본 content](../../_source/pages/p1026.md) · [원본 info](../../_source/info/p1026.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/RoomSharedMemory)

## 멤버 빠른 찾기

<a id="member-string-name-0001-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 공유 메모리의 이름입니다.

<a id="member-dictionary-string-sharedvariableresult-batchcreatevariableandwait-dictionary-str-0002-f992f476"></a>
### `Dictionary<string, SharedVariableResult> BatchCreateVariableAndWait(Dictionary<string, string> nameValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 이름, 값 쌍들로 변수들을 할당합니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchcreatevariableasync-dictionary-string-string-namevalues-func-dictionar-0003-e43e31f7"></a>
### `void BatchCreateVariableAsync(Dictionary<string, string> nameValues, func<Dictionary<string, SharedVariableResult>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 이름, 값 쌍들로 변수들을 할당합니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-dictionary-string-sharedmemoryresultcode-batchdeletevariableandwait-list-string--0004-ec7dcd9a"></a>
### `Dictionary<string, SharedMemoryResultCode> BatchDeleteVariableAndWait(List<string> names)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 이름들에 해당하는 변수들을 삭제합니다. 변수 이름과 결과 코드 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchdeletevariableasync-list-string-names-func-dictionary-string-sharedmem-0005-6f576238"></a>
### `void BatchDeleteVariableAsync(List<string> names, func<Dictionary<string, SharedMemoryResultCode>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 이름들에 해당하는 변수들을 삭제합니다. 작업이 완료되면 변수 이름과 결과 코드 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-dictionary-string-sharedvariableresult-batchgetvariableandwait-list-string-names-0006-68c99a4f"></a>
### `Dictionary<string, SharedVariableResult> BatchGetVariableAndWait(List<string> names)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 이름들에 해당하는 변수들의 정보를 얻어옵니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchgetvariableasync-list-string-names-func-dictionary-string-sharedvariab-0007-8854af55"></a>
### `void BatchGetVariableAsync(List<string> names, func<Dictionary<string, SharedVariableResult>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 이름들에 해당하는 변수들의 정보를 얻어옵니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-dictionary-string-sharedvariableresult-batchsetvariableandwait-dictionary-string-0008-d1f1325e"></a>
### `Dictionary<string, SharedVariableResult> BatchSetVariableAndWait(Dictionary<string, string> nameValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 이름, 값 쌍들로 변수가 없으면 새 변수들을 할당합니다. 이미 있으면 기존 변수들의 값을 수정합니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchsetvariableasync-dictionary-string-string-namevalues-func-dictionary-s-0009-ca091b53"></a>
### `void BatchSetVariableAsync(Dictionary<string, string> nameValues, func<Dictionary<string, SharedVariableResult>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 이름, 값 쌍들로 변수가 없으면 새 변수들을 할당합니다. 이미 있으면 기존 변수들의 값을 수정합니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-dictionary-string-sharedvariableresult-batchupdatevariableandwait-dictionary-sha-0010-077ae736"></a>
### `Dictionary<string, SharedVariableResult> BatchUpdateVariableAndWait(Dictionary<SharedVariableKeyInfo, string> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 SharedVariableKeyInfo들에 해당하는 변수들의 값을 수정합니다. SharedVariableKeyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchupdatevariableasync-dictionary-sharedvariablekeyinfo-string-keyvalues--0011-c2cc2f6b"></a>
### `void BatchUpdateVariableAsync(Dictionary<SharedVariableKeyInfo, string> keyValues, func<Dictionary<string, SharedVariableResult>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 SharedVariableKeyInfo들에 해당하는 변수들의 값을 수정합니다. SharedVariableKeyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-sharedvariableresult-createvariableandwait-string-name-string-value-0012-ca2222a6"></a>
### `SharedVariableResult CreateVariableAndWait(string name, string value)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 변수를 할당합니다. 요청 결과는 반환된 객체로 확인할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-createvariableasync-string-name-string-value-func-sharedvariableresult-call-0013-ff743c92"></a>
### `void CreateVariableAsync(string name, string value, func<SharedVariableResult> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 변수를 할당합니다. 작업이 완료되면 결과와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-sharedmemoryresultcode-deletevariableandwait-string-name-0014-d25c0f2b"></a>
### `SharedMemoryResultCode DeleteVariableAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 변수를 삭제합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deletevariableasync-string-name-func-sharedmemoryresultcode-callbackfunctio-0015-2832a780"></a>
### `void DeleteVariableAsync(string name, func<SharedMemoryResultCode> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 변수를 삭제합니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-sharedvariableresult-getvariableandwait-string-name-0016-21565808"></a>
### `SharedVariableResult GetVariableAndWait(string name)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 변수 정보를 얻어옵니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getvariableasync-string-name-func-sharedvariableresult-callbackfunction-0017-429677cd"></a>
### `void GetVariableAsync(string name, func<SharedVariableResult> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 변수 정보를 얻어옵니다. 작업이 완료되면 결과 코드, 변수 정보와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-sharedvariableresult-setvariableandwait-string-name-string-value-0018-be0c1ed9"></a>
### `SharedVariableResult SetVariableAndWait(string name, string value)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 변수가 없으면 새 변수를 할당합니다. 이미 있으면 기존 변수의 값을 수정합니다. 요청 결과는 반환된 객체로 확인할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-setvariableasync-string-name-string-value-func-sharedvariableresult-callbac-0019-0bd9b4c6"></a>
### `void SetVariableAsync(string name, string value, func<SharedVariableResult> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 변수가 없으면 새 변수를 할당합니다. 이미 있으면 기존 변수의 값을 수정합니다. 작업이 완료되면 결과와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-sharedvariableresult-updatevariableandwait-sharedvariablekeyinfo-keyinfo-string--0020-043ed4c3"></a>
### `SharedVariableResult UpdateVariableAndWait(SharedVariableKeyInfo keyInfo, string value)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 변수 값을 수정합니다. keyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-updatevariableasync-sharedvariablekeyinfo-keyinfo-string-value-func-sharedv-0021-b40138d1"></a>
### `void UpdateVariableAsync(SharedVariableKeyInfo keyInfo, string value, func<SharedVariableResult> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 변수 값을 수정합니다. keyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 작업이 완료되면 결과 코드, 최신 변수 정보와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<!-- OFFICIAL_CONTENT_START postId=1026 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

Room끼리 공유하는 메모리를 나타내는 객체입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">공유 메모리의 이름입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad">SharedVariableResult&gt;</span></span> <span style="font-weight:bold">BatchCreateVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">nameValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름, 값 쌍들로 변수들을 할당합니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchCreateVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">nameValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Dictionary&lt;string, SharedVariableResult&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름, 값 쌍들로 변수들을 할당합니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad">SharedMemoryResultCode&gt;</span></span> <span style="font-weight:bold">BatchDeleteVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">names</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름들에 해당하는 변수들을 삭제합니다. 변수 이름과 결과 코드 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchDeleteVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">names</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Dictionary&lt;string, SharedMemoryResultCode&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름들에 해당하는 변수들을 삭제합니다. 작업이 완료되면 변수 이름과 결과 코드 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad">SharedVariableResult&gt;</span></span> <span style="font-weight:bold">BatchGetVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">names</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름들에 해당하는 변수들의 정보를 얻어옵니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchGetVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">names</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Dictionary&lt;string, SharedVariableResult&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름들에 해당하는 변수들의 정보를 얻어옵니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad">SharedVariableResult&gt;</span></span> <span style="font-weight:bold">BatchSetVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">nameValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름, 값 쌍들로 변수가 없으면 새 변수들을 할당합니다. 이미 있으면 기존 변수들의 값을 수정합니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchSetVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">nameValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Dictionary&lt;string, SharedVariableResult&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 이름, 값 쌍들로 변수가 없으면 새 변수들을 할당합니다. 이미 있으면 기존 변수들의 값을 수정합니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad">SharedVariableResult&gt;</span></span> <span style="font-weight:bold">BatchUpdateVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;SharedVariableKeyInfo, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 SharedVariableKeyInfo들에 해당하는 변수들의 값을 수정합니다. SharedVariableKeyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 변수 이름과 결과 쌍을 담고 있는 table을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchUpdateVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;SharedVariableKeyInfo, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Dictionary&lt;string, SharedVariableResult&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 SharedVariableKeyInfo들에 해당하는 변수들의 값을 수정합니다. SharedVariableKeyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 작업이 완료되면 변수 이름과 결과 쌍을 담고 있는 table과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1029--sharedvariableresult.md>SharedVariableResult</a></span></span> <span style="font-weight:bold">CreateVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수를 할당합니다. 요청 결과는 반환된 객체로 확인할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">CreateVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedVariableResult&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수를 할당합니다. 작업이 완료되면 결과와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1005--sharedmemoryresultcode.md>SharedMemoryResultCode</a></span></span> <span style="font-weight:bold">DeleteVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수를 삭제합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedMemoryResultCode&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수를 삭제합니다. 작업이 완료되면 결과 코드와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1029--sharedvariableresult.md>SharedVariableResult</a></span></span> <span style="font-weight:bold">GetVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수 정보를 얻어옵니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedVariableResult&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수 정보를 얻어옵니다. 작업이 완료되면 결과 코드, 변수 정보와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1029--sharedvariableresult.md>SharedVariableResult</a></span></span> <span style="font-weight:bold">SetVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수가 없으면 새 변수를 할당합니다. 이미 있으면 기존 변수의 값을 수정합니다. 요청 결과는 반환된 객체로 확인할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">name</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedVariableResult&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수가 없으면 새 변수를 할당합니다. 이미 있으면 기존 변수의 값을 수정합니다. 작업이 완료되면 결과와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p1029--sharedvariableresult.md>SharedVariableResult</a></span></span> <span style="font-weight:bold">UpdateVariableAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1028--sharedvariablekeyinfo.md>SharedVariableKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수 값을 수정합니다. keyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UpdateVariableAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1028--sharedvariablekeyinfo.md>SharedVariableKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;SharedVariableResult&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">변수 값을 수정합니다. keyInfo의 ETag가 최신이 아니면 값을 수정하지 않습니다. ETag가 nil 또는 빈 문자열이면 무조건 값을 수정합니다. 작업이 완료되면 결과 코드, 최신 변수 정보와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>

# 제한 사항
RoomSharedMemory를 사용할 때는 아래의 제한 사항을 염두에 두고 사용해야 합니다.

#### 작명 규칙
RoomSharedMemory와 공유 변수 이름은 아래 문자로만 작명할 수 있습니다. 최소 1글자 이상의 이름이어야 하며, 최대 100글자 이름일 수 있습니다.

* 알파벳 대,소문자
* 숫자
* 공백
* _, \, -

#### 수량 및 용량 제한
* 한 월드 당 생성 가능한 RoomSharedMemory는 최대 100개입니다.
* 하나의 공유 변수에 저장할 수 있는 최댓값은 80,000 bytes입니다.
* 공유 메모리 하나의 총 용량은 80MiB를 넘을 수 없습니다.
* 전송할 이벤트 프로퍼티의 총 용량은 80,000 byte를 넘을 수 없습니다.


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1026 -->
