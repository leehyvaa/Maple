---
id: 1018
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SyncList-1"
content_sha256: 6dec333b34b39fe5d75939499cd579cfcae638b6d2543fde74c776ec6b167686
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 12
html_tables: 12
type_badges: []
full_official_content: true
---

# SyncList<V>

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SyncList<V>`
- 분류: `Misc / SyncList<V>`
- 페이지 ID: `1018`
- 멤버 행: `12`
- 원문 HTML 표: `12`
- 섹션별 멤버: `Properties` 1, `Methods` 11
- 배지: `ReadOnly` 1

## 소스

[원본 API JSON](../../_source/api/p1018.json) · [원본 content](../../_source/pages/p1018.md) · [원본 info](../../_source/info/p1018.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SyncList-1)

## 멤버 빠른 찾기

<a id="member-number-count-0001-3cfc90b7"></a>
### `number Count`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: List에 포함된 요소의 개수를 가져옵니다.

<a id="member-boolean-contains-v-item-0002-7160a995"></a>
### `boolean Contains(V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: List에 포함된 요소 수를 가져옵니다.

<a id="member-number-indexof-v-item-0003-d731b6fd"></a>
### `number IndexOf(V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: List에서 처음 나오는 요소의 인덱스를 반환합니다.

<a id="member-table-totable-0004-3886dd18"></a>
### `table ToTable()`
- 종류: `Methods`
- 배지: 없음
- 설명: List에 포함된 요소를 가진 table을 생성합니다.

<a id="member-void-add-v-item-0005-22544ff2"></a>
### `void Add(V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: 요소를 List의 끝부분에 추가합니다.

<a id="member-void-addrange-table-items-0006-d0b13b20"></a>
### `void AddRange(table items)`
- 종류: `Methods`
- 배지: 없음
- 설명: table의 요소를 List의 끝에 추가합니다.

<a id="member-void-clear-0007-56766c39"></a>
### `void Clear()`
- 종류: `Methods`
- 배지: 없음
- 설명: List에서 요소를 모두 제거합니다.

<a id="member-void-insert-number-index-v-item-0008-0045f112"></a>
### `void Insert(number index, V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: List의 지정된 인덱스에 요소를 삽입합니다.

<a id="member-number-lastindexof-v-item-0009-bb42cc3d"></a>
### `number LastIndexOf(V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: List에서 마지막으로 나오는 요소의 인덱스를 반환합니다.

<a id="member-boolean-remove-v-item-0010-94dacd22"></a>
### `boolean Remove(V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: List에서 맨 처음 발견되는 특정 요소를 제거합니다.

<a id="member-void-removeat-number-index-0011-10021f98"></a>
### `void RemoveAt(number index)`
- 종류: `Methods`
- 배지: 없음
- 설명: List의 지정된 인덱스에 있는 요소를 제거합니다.

<a id="member-void-removerange-number-index-number-count-0012-d8f9a914"></a>
### `void RemoveRange(number index, number count)`
- 종류: `Methods`
- 배지: 없음
- 설명: List에서 지정된 범위만큼 요소를 제거합니다.

<!-- OFFICIAL_CONTENT_START postId=1018 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

동적 크기를 가지는 배열입니다. 1부터 시작하는 인덱스로 요소에 접근할 수 있으며 데이터 추가, 제거, 검색 기능을 제공합니다. 배열에 추가할 수 있는 데이터 타입을 V로 표현합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">Count</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에 포함된 요소의 개수를 가져옵니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Contains</span>(<span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에 포함된 요소 수를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">IndexOf</span>(<span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에서 처음 나오는 요소의 인덱스를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:bold">ToTable</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에 포함된 요소를 가진 table을 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Add</span>(<span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">요소를 List의 끝부분에 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AddRange</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:normal">items</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">table의 요소를 List의 끝에 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Clear</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에서 요소를 모두 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Insert</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List의 지정된 인덱스에 요소를 삽입합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">LastIndexOf</span>(<span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에서 마지막으로 나오는 요소의 인덱스를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Remove</span>(<span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에서 맨 처음 발견되는 특정 요소를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveAt</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">index</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List의 지정된 인덱스에 있는 요소를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveRange</span>(<span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">index</span>, <span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:normal">count</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에서 지정된 범위만큼 요소를 제거합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1018 -->
