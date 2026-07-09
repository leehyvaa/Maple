---
id: 635
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/EntityRef"
content_sha256: 2971001a47610ef90987b72814519d87e508fe38f33a898bf1edce50d7805b69
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 5
html_tables: 5
type_badges: []
full_official_content: true
---

# EntityRef

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `EntityRef`
- 분류: `Misc / EntityRef`
- 페이지 ID: `635`
- 멤버 행: `5`
- 원문 HTML 표: `5`
- 섹션별 멤버: `Properties` 2, `Constructors` 3
- 배지: `ReadOnly` 2, `Deprecated` 2

## 소스

[원본 API JSON](../../_source/api/p635.json) · [원본 content](../../_source/pages/p635.md) · [원본 info](../../_source/info/p635.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/EntityRef)

## 멤버 빠른 찾기

<a id="member-string-entityid-0001-72ba0a3b"></a>
### `string EntityId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 참조하고 있는 Entity의 Id입니다.

<a id="member-string-entitypath-0002-8feb7bf1"></a>
### `string EntityPath`
- 종류: `Properties`
- 배지: `Deprecated`, `ReadOnly`
- 설명: 더는 사용하지 않는 프로퍼티입니다.

<a id="member-entityref-entity-entity-0003-9acade6d"></a>
### `EntityRef(Entity entity)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 entity를 참조하는 EntityRef를 초기화합니다.

<a id="member-entityref-string-entityid-0004-9d385530"></a>
### `EntityRef(string entityId)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 entityId를 가리키는 엔티티를 참조하는 EntityRef를 초기화합니다.

<a id="member-entityref-string-entityid-string-entitypath-0005-31957488"></a>
### `EntityRef(string entityId, string entityPath)`
- 종류: `Constructors`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 생성자입니다.

<!-- OFFICIAL_CONTENT_START postId=635 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티를 참조합니다. 엔티티의 Id를 갖고 있다가 실제로 접근이 필요할 때 엔티티를 찾습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">EntityId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">참조하고 있는 Entity의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">EntityPath</span> <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 프로퍼티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">EntityRef</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 entity를 참조하는 EntityRef를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">EntityRef</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">entityId</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 entityId를 가리키는 엔티티를 참조하는 EntityRef를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">EntityRef</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">entityId</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">entityPath</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 생성자입니다. </td> </tr> </tbody> </table>

# SeeAlso
* <span style="color:#3167ad"><a href=p320--entity.md>Entity</a></span>
* [프로퍼티](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p205.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=635 -->
