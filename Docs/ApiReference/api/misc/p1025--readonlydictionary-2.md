---
id: 1025
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/ReadOnlyDictionary-2"
content_sha256: 3dd8534c59843e97f75b9f1984c300fc8ad160fce16d94072e933db4258b9a0a
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 6
html_tables: 6
type_badges: []
full_official_content: true
---

# ReadOnlyDictionary<K,V>

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ReadOnlyDictionary<K,V>`
- 분류: `Misc / ReadOnlyDictionary<K,V>`
- 페이지 ID: `1025`
- 멤버 행: `6`
- 원문 HTML 표: `6`
- 섹션별 멤버: `Properties` 3, `Methods` 3
- 배지: `ReadOnly` 3

## 소스

[원본 API JSON](../../_source/api/p1025.json) · [원본 content](../../_source/pages/p1025.md) · [원본 info](../../_source/info/p1025.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/ReadOnlyDictionary-2)

## 멤버 빠른 찾기

<a id="member-number-count-0001-3cfc90b7"></a>
### `number Count`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Dictionary에 포함된 키와 값 쌍의 수를 가져옵니다.

<a id="member-table-keys-0002-c097526d"></a>
### `table Keys`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Dictionary의 키를 포함하는 table을 가져옵니다.

<a id="member-table-values-0003-19704992"></a>
### `table Values`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Dictionary의 값을 포함하는 table을 가져옵니다.

<a id="member-boolean-containskey-k-key-0004-5a4a2fd2"></a>
### `boolean ContainsKey(K key)`
- 종류: `Methods`
- 배지: 없음
- 설명: Dictioanry에 지정된 키 포함하는지 확인합니다.

<a id="member-table-totable-0005-3886dd18"></a>
### `table ToTable()`
- 종류: `Methods`
- 배지: 없음
- 설명: Dictionary에 포함된 키와 값을 가진 table을 생성합니다.

<a id="member-boolean-v-trygetvalue-k-key-0006-170b511e"></a>
### `boolean, V TryGetValue(K key)`
- 종류: `Methods`
- 배지: 없음
- 설명: 지정한 키와 연결된 값을 가져옵니다.

<!-- OFFICIAL_CONTENT_START postId=1025 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

키와 값으로 데이터를 저장하는 해시 테이블입니다. 데이터 추가, 제거, 검색 기능을 제공하고 특히 검색 시 성능이 뛰어납니다. 키들은 각각 고유한 값을 가져야 하며, nil을 허용하지 않습니다. 해시 테이블에 추가할 수 있는 키의 타입을 K, 값의 타입을 V으로 표현합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">number</span> <span style="font-weight:bold">Count</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Dictionary에 포함된 키와 값 쌍의 수를 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span> <span style="font-weight:bold">Keys</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Dictionary의 키를 포함하는 table을 가져옵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span> <span style="font-weight:bold">Values</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Dictionary의 값을 포함하는 table을 가져옵니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">ContainsKey</span>(<span style="color:#3167ad"><span style="color:#3167ad">K</span></span> <span style="font-weight:normal">key</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Dictioanry에 지정된 키 포함하는지 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span></span> <span style="font-weight:bold">ToTable</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Dictionary에 포함된 키와 값을 가진 table을 생성합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span>, <span style="color:#3167ad"><span style="color:#3167ad">V</span></span> <span style="font-weight:bold">TryGetValue</span>(<span style="color:#3167ad"><span style="color:#3167ad">K</span></span> <span style="font-weight:normal">key</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 키와 연결된 값을 가져옵니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1025 -->
