---
id: 1024
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/ReadOnlyList-1"
content_sha256: 3826b397ef34b060ced362bca9c578c13b10234e093374316ef02f2fd0ebc38c
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# ReadOnlyList<V>

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ReadOnlyList<V>`
- 분류: `Misc / ReadOnlyList<V>`
- 페이지 ID: `1024`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 섹션별 멤버: `Properties` 1, `Methods` 3
- 배지: `ReadOnly` 1

## 소스

[원본 API JSON](../../_source/api/p1024.json) · [원본 content](../../_source/pages/p1024.md) · [원본 info](../../_source/info/p1024.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/ReadOnlyList-1)

## 멤버 빠른 찾기

<a id="member-number-count-0001-3cfc90b7"></a>
### `number Count`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: List에 포함된 요소의 개수를 가져옵니다

<a id="member-boolean-contains-v-item-0002-7160a995"></a>
### `boolean Contains(V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: List에 요소가 있는지 여부를 확인합니다.

<a id="member-number-indexof-v-item-0003-d731b6fd"></a>
### `number IndexOf(V item)`
- 종류: `Methods`
- 배지: 없음
- 설명: 요소를 처음부터 검색해, List에서 처음으로 발견된 요소의 인덱스를 반환합니다. 발견하지 못할 경우 0을 반환합니다.

<a id="member-table-totable-0004-3886dd18"></a>
### `table ToTable()`
- 종류: `Methods`
- 배지: 없음
- 설명: List를 lua table 타입으로 복제해 반환합니다.

<!-- OFFICIAL_CONTENT_START postId=1024 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

동적 크기를 가지는 배열입니다. 1부터 시작하는 인덱스로 요소에 접근할 수 있으며 데이터 추가, 제거, 검색 기능을 제공합니다. 배열에 추가할 수 있는 데이터 타입을 V로 표현합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">Count</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에 포함된 요소의 개수를 가져옵니다 </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">Contains</span>(<span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List에 요소가 있는지 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">number</span></span> <span style="font-weight:bold">IndexOf</span>(<span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:normal">item</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">요소를 처음부터 검색해, List에서 처음으로 발견된 요소의 인덱스를 반환합니다. 발견하지 못할 경우 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:bold">ToTable</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">List를 lua table 타입으로 복제해 반환합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1024 -->
