---
id: 632
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/DataStorage"
content_sha256: 4d69fe780f2143b58f1718bce297820978ecd9dcfed42ee1ee77e1e9b469ce0d
info_sha256: 62c8eaa6f09d939646001932b6772b8811cce0aa885df72cdc606cd1cb9f2bdf
member_rows: 4
html_tables: 4
type_badges: ["Deprecated"]
full_official_content: true
---

# DataStorage

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `DataStorage`
- 분류: `Misc / DataStorage`
- 페이지 ID: `632`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 타입 배지: `Deprecated`
- 섹션별 멤버: `Methods` 4
- 배지: `Deprecated` 4, `ServerOnly` 4, `Yield` 2

## 소스

[원본 API JSON](../../_source/api/p632.json) · [원본 content](../../_source/pages/p632.md) · [원본 info](../../_source/info/p632.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/DataStorage)

## 멤버 빠른 찾기

<a id="member-string-getandwait-string-key-0001-ac397591"></a>
### `string GetAndWait(string key)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`, `Yield`
- 설명: 더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 GetAndWait() 함수를 사용하세요.

<a id="member-void-getasync-string-key-func-int32-string-string-callbackfunction-0002-72870d76"></a>
### `void GetAsync(string key, func<int32, string, string> callbackFunction)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`
- 설명: 더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 GetAsync() 함수를 사용하세요.

<a id="member-boolean-setandwait-string-key-string-value-0003-4269e026"></a>
### `boolean SetAndWait(string key, string value)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`, `Yield`
- 설명: 더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 SetAndWait() 함수를 사용하세요.

<a id="member-void-setasync-string-key-string-value-func-int32-string-callbackfunction-0004-897c1efb"></a>
### `void SetAsync(string key, string value, func<int32, string> callbackFunction)`
- 종류: `Methods`
- 배지: `Deprecated`, `ServerOnly`
- 설명: 더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 SetAsync() 함수를 사용하세요.

<!-- OFFICIAL_CONTENT_START postId=632 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

더는 사용하지 않는 타입입니다. 용도에 맞게 DataStorageService의 GetGlobalDataStorage(string), GetUserDataStorage(string), GetCreatorDataStorage(), GetSortableDataStorage(string)를 사용하세요.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">GetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 GetAndWait() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">GetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 GetAsync() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">SetAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 SetAndWait() 함수를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">value</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;int32, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" title="서버 전용 함수입니다. 서버에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. 용도에 맞게 GlobalDataStorage, UserDataStorage, CreatorDataStorage, SortableDataStorage의 SetAsync() 함수를 사용하세요. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=632 -->
