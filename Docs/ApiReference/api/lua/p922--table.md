---
id: 922
category: "Lua"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Lua/table"
content_sha256: 68b96bc23b62f5a480384df508bab484f19b4049aa91172c7cc3761b907e2ce9
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 14
html_tables: 14
type_badges: []
full_official_content: true
---

# table

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `table`
- 분류: `Lua / table`
- 페이지 ID: `922`
- 멤버 행: `14`
- 원문 HTML 표: `14`
- 섹션별 멤버: `Functions` 14
- 배지: `Static` 14

## 소스

[원본 API JSON](../../_source/api/p922.json) · [원본 content](../../_source/pages/p922.md) · [원본 info](../../_source/info/p922.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Lua/table)

## 멤버 빠른 찾기

<a id="member-string-concat-table-table-string-sep-integer-i-1-integer-j-table-0001-bd8ffc06"></a>
### `string concat(table table, string sep = "", integer i = 1, integer j = #table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 테이블의 요소를 연결하여 문자열을 만듭니다. 각 요소 사이에 배치되는 구분 기호를 지정할 수 있고 범위를 지정할 수 있습니다.

<a id="member-void-insert-table-table-any-value-0002-7c972057"></a>
### `void insert(table table, any value)`
- 종류: `Functions`
- 배지: `Static`
- 설명: table 끝에 값을 추가합니다

<a id="member-void-insert-table-table-integer-pos-any-value-0003-3debb453"></a>
### `void insert(table table, integer pos, any value)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 지정한 위치에 값을 추가합니다.

<a id="member-any-remove-table-table-integer-pos-table-0004-033e9ba4"></a>
### `any remove(table table, integer pos = #table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 테이블에서 값을 제거하고 제거된 요소의 값을 반환합니다. pos를 함께 전달하면 특정 위치의 값을 제거합니다.

<a id="member-void-sort-table-table-func-comp-0005-59bf5c7c"></a>
### `void sort(table table, func comp)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 테이블을 정렬합니다. comp에 따라 테이블이 정렬됩니다.

<a id="member-void-sort-table-table-0006-48b63309"></a>
### `void sort(table table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 테이블을 정렬합니다.

<a id="member-table-move-table-a1-integer-f-integer-e-integer-t-table-a2-a1-0007-666a21f1"></a>
### `table move(table a1, integer f, integer e, integer t, table a2 = a1)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 테이블 a1에서 테이블 a2로 요소를 이동시킵니다. a2[t], · · · = a1[f], · · · , a1[e]과 같은 다중 할당과 동일한 작업을 수행합니다. 요소 이동 후 a2를 반환합니다.

<a id="member-table-pack-any...-args-0008-27dde6c8"></a>
### `table pack(any... args)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 모든 인수가 숫자 키에 순서대로 저장되고 필드 "n"에 모든 인수 개수가 포함된 새로운 테이블을 반환합니다.

<a id="member-any...-unpack-table-table-integer-i-1-integer-j-table-0009-10328813"></a>
### `any... unpack(table table, integer i = 1, integer j = #table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: t에서 각 요소를 반환합니다. i에 시작 인덱스, j에 마지막 인덱스를 지정할 수 있습니다.

<a id="member-table-keys-table-table-0010-474d7245"></a>
### `table keys(table table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 지정한 테이블의 키 목록을 반환합니다.

<a id="member-table-values-table-table-0011-36eed19d"></a>
### `table values(table table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 지정한 테이블의 값 목록을 반환합니다.

<a id="member-void-clear-table-table-0012-1fa6420c"></a>
### `void clear(table table)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 지정한 테이블 내의 모든 키 값을 nil로 설정합니다.

<a id="member-void-initialize-table-t1-table-t2-0013-03643f80"></a>
### `void initialize(table t1, table t2)`
- 종류: `Functions`
- 배지: `Static`
- 설명: t1을 t2의 요소로 초기화합니다.

<a id="member-table-create-integer-size-any-value-nil-0014-7e383db7"></a>
### `table create(integer size, any value = nil)`
- 종류: `Functions`
- 배지: `Static`
- 설명: 입력한 size로 배열 테이블을 생성합니다. value로 테이블의 값을 초기화 할 수 있습니다.

<!-- OFFICIAL_CONTENT_START postId=922 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)


# Functions
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=p921--string.md>string</a></span></span> <span style="font-weight:bold">concat</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=p921--string.md>string</a></span></span> <span style="font-weight:normal">sep</span> = <span style="font-weight:normal">""</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">i</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">j</span> = <span style="font-weight:normal">#table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블의 요소를 연결하여 문자열을 만듭니다. 각 요소 사이에 배치되는 구분 기호를 지정할 수 있고 범위를 지정할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">insert</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">table 끝에 값을 추가합니다 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">insert</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">pos</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">value</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 위치에 값을 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:bold">remove</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">pos</span> = <span style="font-weight:normal">#table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블에서 값을 제거하고 제거된 요소의 값을 반환합니다. pos를 함께 전달하면 특정 위치의 값을 제거합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">sort</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">comp</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블을 정렬합니다. comp에 따라 테이블이 정렬됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">sort</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블을 정렬합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:bold">move</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">a1</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">f</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">e</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">t</span>, <span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">a2</span> = <span style="font-weight:normal">a1</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">테이블 a1에서 테이블 a2로 요소를 이동시킵니다. a2[t], · · · = a1[f], · · · , a1[e]과 같은 다중 할당과 동일한 작업을 수행합니다. 요소 이동 후 a2를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:bold">pack</span>(<span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:normal">args</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">모든 인수가 숫자 키에 순서대로 저장되고 필드 "n"에 모든 인수 개수가 포함된 새로운 테이블을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">any...</span></span> <span style="font-weight:bold">unpack</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">i</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">j</span> = <span style="font-weight:normal">#table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">t에서 각 요소를 반환합니다. i에 시작 인덱스, j에 마지막 인덱스를 지정할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:bold">keys</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 테이블의 키 목록을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:bold">values</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 테이블의 값 목록을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">clear</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">table</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 테이블 내의 모든 키 값을 nil로 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">initialize</span>(<span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">t1</span>, <span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:normal">t2</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">t1을 t2의 요소로 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">table</span></span> <span style="font-weight:bold">create</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad"><span style="color:#3167ad">any</span></span> <span style="font-weight:normal">value</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" title="static 함수로써, 인스턴스를 통해 사용할 수 없고 타입 이름을 통해 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">입력한 size로 배열 테이블을 생성합니다. value로 테이블의 값을 초기화 할 수 있습니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=922 -->
