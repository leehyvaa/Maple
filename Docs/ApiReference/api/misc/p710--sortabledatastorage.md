---
id: 710
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SortableDataStorage"
content_sha256: a42ea7d92440be123632b0accf469a5c099007e5517abdfbd4b228ee3c360bc7
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 35
html_tables: 35
type_badges: []
full_official_content: true
---

# SortableDataStorage

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SortableDataStorage`
- 분류: `Misc / SortableDataStorage`
- 페이지 ID: `710`
- 멤버 행: `35`
- 원문 HTML 표: `35`
- 섹션별 멤버: `Properties` 1, `Methods` 34
- 배지: `ReadOnly` 1, `ServerOnly` 34, `Yield` 17

## 소스

[원본 API JSON](../../_source/api/p710.json) · [원본 content](../../_source/pages/p710.md) · [원본 info](../../_source/info/p710.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SortableDataStorage)

## 멤버 빠른 찾기

<a id="member-string-name-0001-0c03a9ef"></a>
### `string Name`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: DataStorage의 이름입니다.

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

<a id="member-int32-sortabledatastorageitempages-batchgetandwait-list-string-keys-0004-b737aa1a"></a>
### `int32, SortableDataStorageItemPages BatchGetAndWait(List<string> keys)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들에 해당하는 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchgetasync-list-string-keys-func-int32-list-string-sortabledatastorageit-0005-db576165"></a>
### `void BatchGetAsync(List<string> keys, func<int32, List<string>, SortableDataStorageItemPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들에 해당하는 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-sortabledatastorageitempages-batchgetbyinfoandwait-list-datastoragekeyinfo-0006-7fb13a83"></a>
### `int32, SortableDataStorageItemPages BatchGetByInfoAndWait(List<DataStorageKeyInfo> keyInfos)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchgetbyinfoasync-list-datastoragekeyinfo-keyinfos-func-int32-list-datast-0007-6d5bcc39"></a>
### `void BatchGetByInfoAsync(List<DataStorageKeyInfo> keyInfos, func<int32, List<DataStorageKeyInfo>, SortableDataStorageItemPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-list-string-batchsetandwait-dictionary-string-integer-keyvalues-0008-097eec47"></a>
### `int32, List<string> BatchSetAndWait(Dictionary<string, integer> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchsetasync-dictionary-string-integer-keyvalues-func-int32-list-string-ca-0009-373de994"></a>
### `void BatchSetAsync(Dictionary<string, integer> keyValues, func<int32, List<string>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들로 데이터들을 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-list-datastoragekeyinfo-batchsetbyinfoandwait-dictionary-datastoragekeyinf-0010-a2324f83"></a>
### `int32, List<DataStorageKeyInfo> BatchSetByInfoAndWait(Dictionary<DataStorageKeyInfo, integer> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 DataStorageKeyInfo들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-batchsetbyinfoasync-dictionary-datastoragekeyinfo-integer-keyvalues-func-in-0011-65f326fc"></a>
### `void BatchSetByInfoAsync(Dictionary<DataStorageKeyInfo, integer> keyValues, func<int32, List<DataStorageKeyInfo>> callbackFunction)`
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

<a id="member-int32-integer-getandwait-string-key-0014-44078181"></a>
### `int32, integer GetAndWait(string key)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키로 데이터를 조회합니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getasync-string-key-func-int32-string-integer-callbackfunction-0015-d4c4cdfc"></a>
### `void GetAsync(string key, func<int32, string, integer> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키로 데이터를 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-integer-getbyinfoandwait-datastoragekeyinfo-keyinfo-0016-974483ac"></a>
### `int32, integer GetByInfoAndWait(DataStorageKeyInfo keyInfo)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getbyinfoasync-datastoragekeyinfo-keyinfo-func-int32-datastoragekeyinfo-int-0017-191a7a7f"></a>
### `void GetByInfoAsync(DataStorageKeyInfo keyInfo, func<int32, DataStorageKeyInfo, integer> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-sortabledatastorageitempages-getpagesandwait-string-tag-0018-acc65ad5"></a>
### `int32, SortableDataStorageItemPages GetPagesAndWait(string tag)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 태그를 가진 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getpagesasync-string-tag-func-int32-string-sortabledatastorageitempages-cal-0019-b0ab6476"></a>
### `void GetPagesAsync(string tag, func<int32, string, SortableDataStorageItemPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 태그를 가진 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 태그, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-sortabledatastorageitempages-getsortedandwait-sortdirection-sortdirection--0020-b258d6e7"></a>
### `int32, SortableDataStorageItemPages GetSortedAndWait(SortDirection sortDirection, integer min, integer max)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 데이터들을 정렬된 순서로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. min, max로 설정한 범위 내의 데이터들을 조회할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getsortedasync-sortdirection-sortdirection-integer-min-integer-max-func-int-0021-b53c44af"></a>
### `void GetSortedAsync(SortDirection sortDirection, integer min, integer max, func<int32, SortableDataStorageItemPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 데이터들을 정렬된 순서로 조회합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. min, max로 설정한 범위 내의 데이터들을 조회할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-datastorageversionpages-getversionsandwait-string-key-sortdirection-sortdi-0022-5ac6ff9e"></a>
### `int32, DataStorageVersionPages GetVersionsAndWait(string key, SortDirection sortDirection, DateTime minDate, DateTime maxDate)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키에 해당하는 데이터의 버전들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-getversionsasync-string-key-sortdirection-sortdirection-datetime-mindate-da-0023-b2d32e6e"></a>
### `void GetVersionsAsync(string key, SortDirection sortDirection, DateTime minDate, DateTime maxDate, func<int32, string, DataStorageVersionPages> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키에 해당하는 데이터의 버전들을 조회합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-integer-increaseandwait-string-key-integer-delta-0024-ecbec24e"></a>
### `int32, integer IncreaseAndWait(string key, integer delta)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키에 해당하는 데이터의 값을 delta만큼 증가시킵니다. 작업이 완료되면 에러 코드와 갱신된 값을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-increaseasync-string-key-integer-delta-func-int32-string-integer-callbackfu-0025-a033dc1d"></a>
### `void IncreaseAsync(string key, integer delta, func<int32, string, integer> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키에 해당하는 데이터의 값을 delta만큼 증가시킵니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 갱신된 값과 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-setandwait-string-key-integer-value-0026-c87934fb"></a>
### `int32 SetAndWait(string key, integer value)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키로 데이터를 저장합니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-setasync-string-key-integer-value-func-int32-string-callbackfunction-0027-8b91fd8d"></a>
### `void SetAsync(string key, integer value, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키로 데이터를 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-setbyinfoandwait-datastoragekeyinfo-keyinfo-integer-value-0028-001ee8dc"></a>
### `int32 SetByInfoAndWait(DataStorageKeyInfo keyInfo, integer value)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다.

<a id="member-void-setbyinfoasync-datastoragekeyinfo-keyinfo-integer-value-func-int32-datastor-0029-d16d78c6"></a>
### `void SetByInfoAsync(DataStorageKeyInfo keyInfo, integer value, func<int32, DataStorageKeyInfo> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo와 함께 callbackFunction으로 전달된 함수가 호출됩니다.

<a id="member-int32-list-string-transactdeleteandwait-list-string-keys-0030-5b6e3c42"></a>
### `int32, List<string> TransactDeleteAndWait(List<string> keys)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들로 데이터를 삭제합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작할 수 있습니다.

<a id="member-void-transactdeleteasync-list-string-keys-func-int32-list-string-callbackfunctio-0031-08f7bb2a"></a>
### `void TransactDeleteAsync(List<string> keys, func<int32, List<string>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들로 데이터를 삭제합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 key까지 조작할 수 있습니다.

<a id="member-int32-list-string-transactsetandwait-dictionary-string-integer-keyvalues-0032-516cab08"></a>
### `int32, List<string> TransactSetAndWait(Dictionary<string, integer> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 키들로 데이터를 저장합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<a id="member-void-transactsetasync-dictionary-string-integer-keyvalues-func-int32-list-string-0033-f8cee53f"></a>
### `void TransactSetAsync(Dictionary<string, integer> keyValues, func<int32, List<string>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 키들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<a id="member-int32-list-datastoragekeyinfo-transactsetbyinfoandwait-dictionary-datastoragekey-0034-810977d8"></a>
### `int32, List<DataStorageKeyInfo> TransactSetByInfoAndWait(Dictionary<DataStorageKeyInfo, integer> keyValues)`
- 종류: `Methods`
- 배지: `ServerOnly`, `Yield`
- 설명: 입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 모든 데이터 저장에 성공하면 에러 코드와 성공한 DataStorageKeyInfo를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<a id="member-void-transactsetbyinfoasync-dictionary-datastoragekeyinfo-integer-keyvalues-func-0035-1f444ffe"></a>
### `void TransactSetByInfoAsync(Dictionary<DataStorageKeyInfo, integer> keyValues, func<int32, List<DataStorageKeyInfo>> callbackFunction)`
- 종류: `Methods`
- 배지: `ServerOnly`
- 설명: 입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 DataStorageKeyInfo들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.

<!-- OFFICIAL_CONTENT_START postId=710 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

정수형 데이터를 관리하고, 정렬한 데이터를 가져오는 기능이 있는 저장소입니다. 메이커와 출시 환경은 저장소를 공유하지 않습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DataStorage의 이름입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">BatchDeleteAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 삭제합니다. 에러 코드와 삭제에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchDeleteAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 삭제에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p712--sortabledatastorageitempages.md>SortableDataStorageItemPages</a></span></span> <span style="font-weight:bold">BatchGetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들에 해당하는 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchGetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;, SortableDataStorageItemPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들에 해당하는 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p712--sortabledatastorageitempages.md>SortableDataStorageItemPages</a></span></span> <span style="font-weight:bold">BatchGetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:normal">keyInfos</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchGetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:normal">keyInfos</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;DataStorageKeyInfo&gt;, SortableDataStorageItemPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">BatchSetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchSetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터들을 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:bold">BatchSetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 저장합니다. 에러 코드와 저장에 성공한 DataStorageKeyInfo들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">BatchSetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;DataStorageKeyInfo&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터들을 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 저장에 성공한 DataStorageKeyInfo들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">DeleteAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 삭제하고 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DeleteAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 삭제합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">GetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 조회합니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, integer&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">GetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 작업이 완료되면 에러 코드와 데이터를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, DataStorageKeyInfo, integer&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 조회합니다. DataStorageKeyInfo로 가져올 데이터의 자세한 조건을 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo, 데이터와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p712--sortabledatastorageitempages.md>SortableDataStorageItemPages</a></span></span> <span style="font-weight:bold">GetPagesAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tag</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 태그를 가진 데이터들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetPagesAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">tag</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, SortableDataStorageItemPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 태그를 가진 데이터들을 조회합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 태그, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p712--sortabledatastorageitempages.md>SortableDataStorageItemPages</a></span></span> <span style="font-weight:bold">GetSortedAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p894--sortdirection.md>SortDirection</a></span></span> <span style="font-weight:normal">sortDirection</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">min</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">max</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">데이터들을 정렬된 순서로 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. min, max로 설정한 범위 내의 데이터들을 조회할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetSortedAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p894--sortdirection.md>SortDirection</a></span></span> <span style="font-weight:normal">sortDirection</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">min</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">max</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, SortableDataStorageItemPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">데이터들을 정렬된 순서로 조회합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. min, max로 설정한 범위 내의 데이터들을 조회할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p706--datastorageversionpages.md>DataStorageVersionPages</a></span></span> <span style="font-weight:bold">GetVersionsAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p894--sortdirection.md>SortDirection</a></span></span> <span style="font-weight:normal">sortDirection</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">minDate</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">maxDate</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키에 해당하는 데이터의 버전들을 조회합니다. 작업이 완료되면 에러 코드와 조회용 객체를 반환합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetVersionsAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p894--sortdirection.md>SortDirection</a></span></span> <span style="font-weight:normal">sortDirection</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">minDate</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p695--datetime.md>DateTime</a></span></span> <span style="font-weight:normal">maxDate</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, DataStorageVersionPages&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키에 해당하는 데이터의 버전들을 조회합니다. sortDirection으로 오름/내림차순 정렬을 설정할 수 있습니다. minDate, maxDate로 설정한 시간대 내에서 생성된 버전을 조회할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 조회용 객체와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">IncreaseAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">delta</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키에 해당하는 데이터의 값을 delta만큼 증가시킵니다. 작업이 완료되면 에러 코드와 갱신된 값을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">IncreaseAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">delta</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, integer&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키에 해당하는 데이터의 값을 delta만큼 증가시킵니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키, 갱신된 값과 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">SetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 저장합니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키로 데이터를 저장합니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, 키와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">SetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 작업이 완료되면 에러 코드를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p704--datastoragekeyinfo.md>DataStorageKeyInfo</a></span></span> <span style="font-weight:normal">keyInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, DataStorageKeyInfo&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo로 데이터를 저장합니다. DataStorageKeyInfo로 자세한 정보를 설정할 수 있습니다. 이 작업은 비동기로 수행되며, 작업이 완료되면 에러 코드, DataStorageKeyInfo와 함께 callbackFunction으로 전달된 함수가 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">TransactDeleteAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 삭제합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TransactDeleteAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:normal">keys</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 삭제합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 삭제에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 key까지 조작할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;string&gt;</a></span></span> <span style="font-weight:bold">TransactSetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 저장합니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들을 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TransactSetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;string, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;string&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 키들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 키들과 함께 callbackFunction으로 전달한 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p1012--list-1.md>List&lt;DataStorageKeyInfo&gt;</a></span></span> <span style="font-weight:bold">TransactSetByInfoAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 모든 데이터 저장에 성공하면 에러 코드와 성공한 DataStorageKeyInfo를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">TransactSetByInfoAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p1011--dictionary-2.md>Dictionary&lt;DataStorageKeyInfo, integer&gt;</a></span></span> <span style="font-weight:normal">keyValues</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, List&lt;DataStorageKeyInfo&gt;&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 DataStorageKeyInfo들로 데이터를 저장합니다. 이 함수 호출은 비동기로 수행됩니다. 호출에 포함된 모든 작업이 성공하면 에러 코드, 저장에 성공한 DataStorageKeyInfo들과 함께 callbackFunction으로 전달된 함수가 호출됩니다. 모든 작업 중 하나라도 실패한다면, 함수 호출이 실패합니다. 한 번에 최대 20개 Key까지 조작 할 수 있습니다. </td> </tr> </tbody> </table>

# Examples

#### IncreaseAndWait
값을 증가시키는 예제입니다.

```lua
local ds = _DataStorageService:GetSortableDataStorage("Storage")
 
-- "Key"에 해당하는 값이 없을 경우 기본 값으로 생성 후 1을 증가시킵니다.
local errorCode, value = ds:IncreaseAndWait("Key", 1)
```
#### IncreaseAsync
값을 비동기로 증가시키는 예제입니다.

```lua
local ds = _DataStorageService:GetSortableDataStorage("Storage")
 
ds:IncreaseAsync("Key", 1, function(errorCode, key, value)
    -- 작업이 완료되면 호출됩니다.
end)
```
#### GetSortedAndWait
데이터를 정렬된 순서로 조회하는 예제입니다.

```lua
local ds = _DataStorageService:GetSortableDataStorage("Storage")
 
-- 데이터들을 정렬된 순서로 가져옵니다.
local errorCode, itemPages = ds:GetSortedAndWait(SortDirection.Ascending, 0, 1000)
 
while true do
    -- GetCurrentPageDatas()로 현재 페이지의 목록을 가져올 수 있습니다.
    local items = itemPages:GetCurrentPageDatas()
    for _, item in pairs(items) do
         -- SortableDataStorageItem을 통해 Key값과 Value값을 조회할 수 있습니다.
        log(item.KeyInfo.Key)
        log(item.KeyInfo.Tag)
        log(item.KeyInfo.Version)
        log(item.Value) 
    end
     
    -- IsLastPage 프로퍼티를 통해 현재 페이지가 마지막 페이지인지 확인할 수 있습니다.
    if itemPages.IsLastPage == true then
        break
    end
     
    -- MoveToNextPageAndWait()로 다음 페이지로 넘어갈 수 있습니다.
    itemPages:MoveToNextPageAndWait()
end
```


# SeeAlso
* <span style="color:#3167ad"><a href=../services/p309--datastorageservice.md>DataStorageService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=710 -->
