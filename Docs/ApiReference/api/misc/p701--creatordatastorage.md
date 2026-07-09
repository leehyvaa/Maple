---
id: 701
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CreatorDataStorage"
content_sha256: 21e82356ceffaeadd706bc621dfc9c1ee95b62069bc426a6de47fbcdcfa0b012
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 35
html_tables: 35
type_badges: []
full_official_content: true
---

# CreatorDataStorage

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `CreatorDataStorage`
- 분류: `Misc / CreatorDataStorage`
- 페이지 ID: `701`
- 멤버 행: `35`
- 원문 HTML 표: `35`
- 섹션별 멤버: `Properties` 1, `Methods` 34
- 배지: `ReadOnly` 1, `ServerOnly` 34, `Yield` 17

## 소스

[원본 API JSON](../../_source/api/p701.json) · [원본 content](../../_source/pages/p701.md) · [원본 info](../../_source/info/p701.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CreatorDataStorage)

## 멤버 빠른 찾기

<a id="member-string-name-0001-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 이 CreatorDataStorage의 이름입니다.

<a id="member-int32-list-string-batchdeleteandwait-list-string-keys-0002-e268707b"></a>
### `int32, List<string> BatchDeleteAndWait(List<string> keys)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들로 데이터들을 삭제합니다. 에러 코드와 삭제에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchdeleteasync-list-string-keys-func-int32-list-string-callbackfunction-0003-8ad0be0e"></a>
### `void BatchDeleteAsync(List<string> keys, func<int32, List<string>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들로 데이터들을 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 삭제에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다.

<a id="member-int32-datastorageitempages-batchgetandwait-list-string-keys-0004-0900cbec"></a>
### `int32, DataStorageItemPages BatchGetAndWait(List<string> keys)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들에 해당하는 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchgetasync-list-string-keys-func-int32-list-string-datastorageitempages--0005-9e1d3ae6"></a>
### `void BatchGetAsync(List<string> keys, func<int32, List<string>, DataStorageItemPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들에 해당하는 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-datastorageitempages-batchgetbyinfoandwait-list-datastoragekeyinfo-keyinfo-0006-4d4688a6"></a>
### `int32, DataStorageItemPages BatchGetByInfoAndWait(List<DataStorageKeyInfo> keyInfos)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchgetbyinfoasync-list-datastoragekeyinfo-keyinfos-func-int32-list-datast-0007-37685728"></a>
### `void BatchGetByInfoAsync(List<DataStorageKeyInfo> keyInfos, func<int32, List<DataStorageKeyInfo>, DataStorageItemPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-list-string-batchsetandwait-dictionary-string-string-keyvalues-0008-1ddf6810"></a>
### `int32, List<string> BatchSetAndWait(Dictionary<string, string> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchsetasync-dictionary-string-string-keyvalues-func-int32-list-string-cal-0009-90ab44ed"></a>
### `void BatchSetAsync(Dictionary<string, string> keyValues, func<int32, List<string>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들로 데이터들을 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-list-datastoragekeyinfo-batchsetbyinfoandwait-dictionary-datastoragekeyinf-0010-70f620a5"></a>
### `int32, List<DataStorageKeyInfo> BatchSetByInfoAndWait(Dictionary<DataStorageKeyInfo, string> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 DataStorageKeyInfo들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchsetbyinfoasync-dictionary-datastoragekeyinfo-string-keyvalues-func-int-0011-7b99c323"></a>
### `void BatchSetByInfoAsync(Dictionary<DataStorageKeyInfo, string> keyValues, func<int32, List<DataStorageKeyInfo>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo들로 데이터들을 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 저장에 성공한 DataStorageKeyInfo들과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-deleteandwait-string-key-0012-e0fbbdd8"></a>
### `int32 DeleteAndWait(string key)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키로 데이터를 삭제하고 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-deleteasync-string-key-func-int32-string-callbackfunction-0013-e2611fac"></a>
### `void DeleteAsync(string key, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키로 데이터를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-string-getandwait-string-key-0014-c31e7bc1"></a>
### `int32, string GetAndWait(string key)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키로 데이터를 조회합니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getasync-string-key-func-int32-string-string-callbackfunction-0015-72870d76"></a>
### `void GetAsync(string key, func<int32, string, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키로 데이터를 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-string-getbyinfoandwait-datastoragekeyinfo-keyinfo-0016-be339098"></a>
### `int32, string GetByInfoAndWait(DataStorageKeyInfo keyInfo)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getbyinfoasync-datastoragekeyinfo-keyinfo-func-int32-datastoragekeyinfo-str-0017-f0bc85d7"></a>
### `void GetByInfoAsync(DataStorageKeyInfo keyInfo, func<int32, DataStorageKeyInfo, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-datastorageitempages-getpagesandwait-string-tag-0018-1e423689"></a>
### `int32, DataStorageItemPages GetPagesAndWait(string tag)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 태그를 가진 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getpagesasync-string-tag-func-int32-string-datastorageitempages-callbackfun-0019-b1149f36"></a>
### `void GetPagesAsync(string tag, func<int32, string, DataStorageItemPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 태그를 가진 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 태그, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-datastorageversionpages-getversionsandwait-string-key-sortdirection-sortdi-0020-5ac6ff9e"></a>
### `int32, DataStorageVersionPages GetVersionsAndWait(string key, SortDirection sortDirection, DateTime minDate, DateTime maxDate)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키에 해당하는 데이터의 버전들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getversionsasync-string-key-sortdirection-sortdirection-datetime-mindate-da-0021-b2d32e6e"></a>
### `void GetVersionsAsync(string key, SortDirection sortDirection, DateTime minDate, DateTime maxDate, func<int32, string, DataStorageVersionPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키에 해당하는 데이터의 버전들을 조회합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-setandwait-string-key-string-value-0022-ae650e67"></a>
### `int32 SetAndWait(string key, string value)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키로 데이터를 저장합니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-setasync-string-key-string-value-func-int32-string-callbackfunction-0023-897c1efb"></a>
### `void SetAsync(string key, string value, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키로 데이터를 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-setbyinfoandwait-datastoragekeyinfo-keyinfo-string-value-0024-6f59faa2"></a>
### `int32 SetByInfoAndWait(DataStorageKeyInfo keyInfo, string value)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-setbyinfoasync-datastoragekeyinfo-keyinfo-string-value-func-int32-datastora-0025-3437bf3d"></a>
### `void SetByInfoAsync(DataStorageKeyInfo keyInfo, string value, func<int32, DataStorageKeyInfo> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-list-string-transactdeleteandwait-list-string-keys-0026-5b6e3c42"></a>
### `int32, List<string> TransactDeleteAndWait(List<string> keys)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들로 데이터를 삭제합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작할 수 있습니다.

<a id="member-void-transactdeleteasync-list-string-keys-func-int32-list-string-callbackfunctio-0027-08f7bb2a"></a>
### `void TransactDeleteAsync(List<string> keys, func<int32, List<string>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들로 데이터를 삭제합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 key까지 조작할 수 있습니다.

<a id="member-int32-list-string-transactsetandwait-dictionary-string-string-keyvalues-0028-7a801b96"></a>
### `int32, List<string> TransactSetAndWait(Dictionary<string, string> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들로 데이터를 저장합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<a id="member-void-transactsetasync-dictionary-string-string-keyvalues-func-int32-list-string--0029-8e6da6b8"></a>
### `void TransactSetAsync(Dictionary<string, string> keyValues, func<int32, List<string>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<a id="member-int32-list-datastoragekeyinfo-transactsetbyinfoandwait-dictionary-datastoragekey-0030-0360fe7d"></a>
### `int32, List<DataStorageKeyInfo> TransactSetByInfoAndWait(Dictionary<DataStorageKeyInfo, string> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 모든 데이터 저장에 성공하면 에러 코드와 성공한 DataStorageKeyInfo를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<a id="member-void-transactsetbyinfoasync-dictionary-datastoragekeyinfo-string-keyvalues-func--0031-9a5091e6"></a>
### `void TransactSetByInfoAsync(Dictionary<DataStorageKeyInfo, string> keyValues, func<int32, List<DataStorageKeyInfo>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 DataStorageKeyInfo들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<a id="member-int32-string-updateandwait-string-key-string-expectedvalue-string-newvalue-0032-b5b65bb9"></a>
### `int32, string UpdateAndWait(string key, string expectedValue, string newValue)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: key에 해당하는 값을 newValue로 갱신합니다. 작업이 성공하면 에러 코드와 갱신된 값을 반환합니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000)와 기존 값을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-updateasync-string-key-string-expectedvalue-string-newvalue-func-int32-stri-0033-5709b15d"></a>
### `void UpdateAsync(string key, string expectedValue, string newValue, func<int32, string, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: key에 해당하는 값을 newValue로 갱신합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 callbackFunction으로 전달된 함수가 호출됩니다. 작업이 성공하면 callbackFunction의 매개 변수로 에러 코드, 키, 갱신된 값이 전달됩니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000), 키, 기존 값이 전달됩니다.

<a id="member-int32-string-updatebyinfoandwait-datastoragekeyinfo-keyinfo-string-expectedvalue-0034-c9f67695"></a>
### `int32, string UpdateByInfoAndWait(DataStorageKeyInfo keyInfo, string expectedValue, string newValue)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: DataStorageKeyInfo에 해당하는 값을 newValue로 갱신합니다. 작업이 성공하면 에러 코드와 갱신된 값을 반환합니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000)와 기존 값을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-updatebyinfoasync-datastoragekeyinfo-keyinfo-string-expectedvalue-string-ne-0035-99617911"></a>
### `void UpdateByInfoAsync(DataStorageKeyInfo keyInfo, string expectedValue, string newValue, func<int32, DataStorageKeyInfo, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: DataStorageKeyInfo에 해당하는 값을 newValue로 갱신합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 callbackFunction으로 전달된 함수가 호출됩니다. 작업이 성공하면 callbackFunction의 매개 변수로 에러 코드, DataStorageKeyInfo, 갱신된 값이 전달됩니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000), DataStorageKeyInfo, 기존 값이 전달됩니다.

<!-- OFFICIAL_CONTENT_START postId=701 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

이 저장소는 크리에이터가 소유한 모든 월드에서 사용 가능하고, 저장된 데이터를 공유합니다. 메이커와 출시 환경은 저장소를 공유하지 않습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 CreatorDataStorage의 이름입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">BatchDeleteAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 삭제합니다. 에러 코드와 삭제에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchDeleteAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 삭제에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p703--datastorageitempages.md>DataStorageItemPages</a></span></span> <span style="font-weight:bold">BatchGetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들에 해당하는 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchGetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;, DataStorageItemPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들에 해당하는 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p703--datastorageitempages.md>DataStorageItemPages</a></span></span> <span style="font-weight:bold">BatchGetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:normal">keyInfos</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchGetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:normal">keyInfos</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;DataStorageKeyInfo&gt;, DataStorageItemPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">BatchSetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchSetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:bold">BatchSetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 DataStorageKeyInfo들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchSetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;DataStorageKeyInfo&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 저장에 성공한 DataStorageKeyInfo들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">DeleteAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 삭제하고 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 조회합니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, DataStorageKeyInfo, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p703--datastorageitempages.md>DataStorageItemPages</a></span></span> <span style="font-weight:bold">GetPagesAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tag</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 태그를 가진 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetPagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tag</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, DataStorageItemPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 태그를 가진 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 태그, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p706--datastorageversionpages.md>DataStorageVersionPages</a></span></span> <span style="font-weight:bold">GetVersionsAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p894--sortdirection.md>SortDirection</a></span></span> <span style="font-weight:normal">sortDirection</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">minDate</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">maxDate</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키에 해당하는 데이터의 버전들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetVersionsAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p894--sortdirection.md>SortDirection</a></span></span> <span style="font-weight:normal">sortDirection</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">minDate</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">maxDate</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, DataStorageVersionPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키에 해당하는 데이터의 버전들을 조회합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">SetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 저장합니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">SetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, DataStorageKeyInfo&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">TransactDeleteAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 삭제합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TransactDeleteAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 삭제합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 key까지 조작할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">TransactSetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 저장합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TransactSetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:bold">TransactSetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 모든 데이터 저장에 성공하면 에러 코드와 성공한 DataStorageKeyInfo를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TransactSetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, string&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;DataStorageKeyInfo&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 DataStorageKeyInfo들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">UpdateAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">expectedValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">newValue</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">key에 해당하는 값을 newValue로 갱신합니다. 작업이 성공하면 에러 코드와 갱신된 값을 반환합니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000)와 기존 값을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UpdateAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">expectedValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">newValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">key에 해당하는 값을 newValue로 갱신합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 callbackFunction으로 전달된 함수가 호출됩니다. 작업이 성공하면 callbackFunction의 매개 변수로 에러 코드, 키, 갱신된 값이 전달됩니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000), 키, 기존 값이 전달됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">UpdateByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">expectedValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">newValue</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DataStorageKeyInfo에 해당하는 값을 newValue로 갱신합니다. 작업이 성공하면 에러 코드와 갱신된 값을 반환합니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000)와 기존 값을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">UpdateByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">expectedValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">newValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, DataStorageKeyInfo, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DataStorageKeyInfo에 해당하는 값을 newValue로 갱신합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 callbackFunction으로 전달된 함수가 호출됩니다. 작업이 성공하면 callbackFunction의 매개 변수로 에러 코드, DataStorageKeyInfo, 갱신된 값이 전달됩니다. 기존 값이 expectedValue와 다르면 에러 코드 UpdateApiFailed(2000000),  DataStorageKeyInfo, 기존 값이 전달됩니다. </td> </tr> </tbody> </table>

# Examples

#### SetAndWait
데이터를 저장하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local errorCode = ds:SetAndWait("key", "value")
 
if errorCode ~= 0 then
    error("Failed to SetAndWait. Error : " + tostring(errorCode))
    return
end
```

#### GetAndWait
데이터를 불러오는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local errorCode, value = ds:GetAndWait("key")
 
if errorCode ~= 0 then
    error("Failed to GetAndWait. Error : " + tostring(errorCode))
    return
end
```

#### DeleteAndWait
데이터를 제거하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local errorCode = ds:DeleteAndWait("key")
 
if errorCode ~= 0 then
    error("Failed to DeleteAndWait. Error : " + tostring(errorCode))
    return
end
```

#### SetAsync
데이터를 비동기로 저장하는 예제입니다.

```lua

local ds = _DataStorageService:GetCreatorDataStorage()
 
ds:SetAsync("key", "value", function(errorCode, key)
    -- 작업이 완료되면 호출됩니다.
     if errorCode ~= 0 then
        error("Failed to SetAsync. Error : " + tostring(errorCode))
        return
    end
end)
```

#### GetAsync
데이터를 비동기로 불러오는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
ds:GetAsync("key", function(errorCode, key, value)
    -- 작업이 완료되면 호출됩니다.
    if errorCode ~= 0 then
        error("Failed to GetAsync. Error : " + tostring(errorCode))
        return
    end
end)
```

#### DeleteAsync
데이터를 비동기로 제거하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
ds:DeleteAsync("key", function(errorCode, key)
    -- 작업이 완료되면 호출됩니다. 
    if errorCode ~= 0 then
        error("Failed to DeleteAsync. Error : " + tostring(errorCode))
        return
    end
end)
```

#### SetByInfoAndWait
데이터를 DataStorageKeyInfo를 통해 저장하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local keyInfo = DataStorageKeyInfo("Key", "Version", "Tag")
local errorCode = ds:SetByInfoAndWait(keyInfo, "Value")
 
if errorCode ~= 0 then
    error("Failed to SetByInfoAndWait. Error : " + tostring(errorCode))
    return
end
```

#### GetByInfoAndWait
데이터를 DataStorageKeyInfo를 통해 가져오는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local keyInfo = DataStorageKeyInfo("Key", "Version", "Tag")
local errorCode, value = ds:GetByInfoAndWait(keyInfo)
 
if errorCode ~= 0 then
    error("Failed to GetByInfoAndWait. Error : " + tostring(errorCode))
    return
end
```

#### BatchSetAndWait
데이터를 일괄로 저장하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local keyValues = {}
keyValues["Key1"] = "Value1"
keyValues["Key2"] = "Value2"
 
local errorCode, keys = ds:BatchSetAndWait(keyValues)
 
if errorCode ~= 0 then
    error("Failed to BatchSetAndWait. Error : " + tostring(errorCode))
    return
end
```

#### BatchGetAndWait
데이터를 일괄로 가져오는 예제입니다.    

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local keys = {}
table.insert(keys, "Key1")
table.insert(keys, "Key2")
 
local getResultCode, pages = ds:BatchGetAndWait(keys)
if getResultCode ~= 0 then
    error("Failed to BatchGetAndWait. Error : " + tostring(getResultCode))
    return
end
 
while true do
    -- 현재 페이지의 목록을 가져옵니다.
    local datas = pages:GetCurrentPageDatas()
     
    for _, data in pairs(datas) do
        -- DataStorageItem을 통해 키, 버전, 태그, 값을 조회할 수 있습니다.
        log(data.KeyInfo.Key)
        log(data.KeyInfo.Version)
        log(data.KeyInfo.Tag)
        log(data.Value)
    end
     
    -- 현재 페이지가 마지막 페이지인지 확인합니다.
    if pages.IsLastPage == true then
        break
    end
     
    -- 다음 페이지의 데이터를 미리 불러옵니다. 다음 페이지가 유효하지 않은 경우 조회를 마칩니다.
    local loadResultCode = pages:LoadNextPageAndWait()
    if loadResultCode ~= 0 then
        error("Failed to LoadNextPageAndWait. Error : " + tostring(loadResultCode))
        break
    end
     
    -- 다음 페이지로 이동합니다.
    pages:MoveToNextPageAndWait()
end
```

#### BatchDeleteAndWait
데이터를 일괄로 제거하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local keys = {}
table.insert(keys, "Key1")
table.insert(keys, "Key2")
 
local errorCode, deletedKeys = ds:BatchDeleteAndWait(keys)
 
if errorCode ~= 0 then
    error("Failed to BatchDeleteAndWait. Error : " + tostring(errorCode))
    return
end
```

#### BatchSetByInfoAndWait
DataStorageKeyInfo를 통해 데이터를 일괄로 저장하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local keyInfoValues = {}
local keyInfo1 = DataStorageKeyInfo("Key1", "Version1", "Tag1")
local keyInfo2 = DataStorageKeyInfo("Key2", "Version2", "Tag2")
 
keyInfoValues[keyInfo1] = "Value1"
keyInfoValues[keyInfo2] = "Value2"
 
local errorCode, keyInfos = ds:BatchSetByInfoAndWait(keyInfoValues)
 
if errorCode ~= 0 then
    error("Failed to BatchSetByInfoAndWait. Error : " + tostring(errorCode))
    return
end
```

#### BatchGetByInfoAndWait
DataStorageKeyInfo를 통해 데이터를 일괄로 가져오는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local keyInfos = {}
local keyInfo1 = DataStorageKeyInfo("Key1", "Version1", "Tag1")
local keyInfo2 = DataStorageKeyInfo("Key2", "Version2", "Tag2")
table.insert(keyInfos, keyInfo1)
table.insert(keyInfos, keyInfo2)
 
local getResultCode, pages = ds:BatchGetByInfoAndWait(keyInfos)
if getResultCode ~= 0 then
    error("Failed to BatchGetByInfoAndWait. Error : " + tostring(getResultCode))
    return
end
 
while true do
    -- 현재 페이지의 목록을 가져옵니다.
    local datas = pages:GetCurrentPageDatas()
    for _, data in pairs(datas) do
        -- DataStorageItem을 통해 키, 버전, 태그, 값을 조회할 수 있습니다.
        log(data.KeyInfo.Key)
        log(data.KeyInfo.Version)
        log(data.KeyInfo.Tag)
        log(data.Value)
    end
     
    -- 현재 페이지가 마지막 페이지인지 확인합니다.
    if pages.IsLastPage == true then
        break
    end
     
    -- 다음 페이지의 데이터를 미리 불러옵니다. 다음 페이지가 유효하지 않은 경우 조회를 마칩니다.
    local loadResultCode = pages:LoadNextPageAndWait()
    if loadResultCode ~= 0 then
        error("Failed to LoadNextPageAndWait. Error : " + tostring(loadResultCode))
        break
    end
     
    -- 다음 페이지로 이동합니다.
    pages:MoveToNextPageAndWait()
end
```

#### GetPagesAndWait
태그 값을 통해 데이터를 조회하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local getResultCode, pages = ds:GetPagesAndWait("Tag")
if getResultCode ~= 0 then
    error("Failed to GetPagesAndWait. Error : " + tostring(getResultCode))
    return
end
 
while true do
    -- 현재 페이지의 목록을 가져옵니다.
    local datas = pages:GetCurrentPageDatas()
    for _, data in pairs(datas) do
        -- DataStorageItem을 통해 키, 버전, 태그, 값을 조회할 수 있습니다.
        log(data.KeyInfo.Key)
        log(data.KeyInfo.Tag)
        log(data.KeyInfo.Version)
        log(data.Value)
    end
     
    -- 현재 페이지가 마지막 페이지인지 확인합니다.
    if pages.IsLastPage == true then
        break
    end
     
    -- 다음 페이지의 데이터를 미리 불러옵니다. 다음 페이지가 유효하지 않은 경우 조회를 마칩니다.
    local loadResultCode = pages:LoadNextPageAndWait()
    if loadResultCode ~= 0 then
        error("Failed to LoadNextPageAndWait. Error : " + tostring(loadResultCode))
        break
    end
     
    -- 다음 페이지로 이동합니다.
    pages:MoveToNextPageAndWait()
end
```
#### SetByInfoAndWait
버전을 활용하는 예제 코드입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local oldKeyInfo = DataStorageKeyInfo("Key", "OldVersion", "Tag")
local errorCode = ds:SetByInfoAndWait(oldKeyInfo, "OldValue")
if errorCode ~= 0 then
    error("Failed to SetByInfoAndWait. Error : " + tostring(errorCode))
    return
end
 
-- 기존 버전의 "OldValue"값을 덮어 쓰는 대신 새로운 버전을 만들어 저장합니다.
local newKeyInfo = DataStorageKeyInfo("Key", "NewVersion", "Tag")
errorCode = ds:SetByInfoAndWait(newKeyInfo, "NewValue")
if errorCode ~= 0 then
    error("Failed to SetByInfoAndWait. Error : " + tostring(errorCode))
    return
end
 
-- "OldValue" 값은 덮어 씌워진 게 아니기 때문에 아직 유효합니다. "OldVersion"을 지정하여 "OldValue"값을 가져올 수 있습니다.
local getResultCode, oldValue = ds:GetByInfoAndWait(oldKeyInfo)
if getResultCode ~= 0 then
    error("Failed to GetByInfoAndWait. Error : " + tostring(getResultCode))
    return
end
 
-- 과거 버전의 값을 가져와 최신 버전에 덮어씁니다. 이후 값을 불러오는 함수를 호출하면 "NewValue"값이 아닌 "OldValue"값이 반환됩니다.
ds:SetByInfoAndWait(newKeyInfo, oldValue)
```
#### GetVersionsAndWait
일정 기간 내의 버전 정보를 조회하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local minDate = DateTime(2023, 03, 09, 20, 20, 0, 0)
local maxDate = DateTime(2023, 03, 09, 22, 20, 0, 0)
 
-- 값을 저장할 때 버전 값을 함께 지정한 경우에만 조회할 수 있습니다.
local getResultCode, pages = ds:GetVersionsAndWait("Key", SortDirection.Ascending, minDate, maxDate)
if getResultCode ~= 0 then
    error("Failed to GetVersionsAndWait. Error : " + tostring(getResultCode))
    return
end
 
while true do
    local datas = pages:GetCurrentPageDatas()
    for _, data in pairs(datas) do
        -- DataStorageVersionInfo를 통해 생성 시간과 Version 값을 조회할 수 있습니다.
        log(data.CreateTime)
        log(data.Version)
    end
     
    -- IsLastPage 프로퍼티를 통해 현재 페이지가 마지막 페이지인지 확인할 수 있습니다.
    if pages.IsLastPage == true then
        return
    end
     
    -- 다음 페이지의 데이터를 미리 불러옵니다. 다음 페이지가 유효하지 않은 경우 조회를 마칩니다.
    local loadResultCode = pages:LoadNextPageAndWait()
    if loadResultCode ~= 0 then
        error("Failed to LoadNextPageAndWait. Error" + tostring(loadResultCode))
        return
    end
     
    -- 다음 페이지로 이동합니다.
    pages:MoveToNextPageAndWait()
end
```

#### UpdateAndWait
데이터를 업데이트 하는 예제입니다.

```lua
local ds = _DataStorageService:GetCreatorDataStorage()
 
local getResultCode, oldValue = ds:GetAndWait("Key")
if getResultCode ~= 0 then
    error("Failed to GetAndWait. Error : " + tostring(getResultCode))
    return
end
 
-- DataStorage 안에 예상하는 값이 저장되어 있을 경우 "NewValue"를 저장합니다. 다른 값이 저장되어 있을 경우 실패합니다.
local updateResultCode, newValue = ds:UpdateAndWait("Key", oldValue, "NewValue")
 
if updateResultCode ~= 0 then
    error("Failed to UpdateAndWait. Error : " + tostring(updateResultCode))
    return
end)
```

# SeeAlso
* <span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span>
* <span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span>
* <span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span>
* <span style="color:#3167ad"><a href=../services/p309--datastorageservice.md>DataStorageService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=701 -->
