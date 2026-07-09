---
id: 655
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/ComponentRef"
content_sha256: 14ce924006c47a5ca602c0f9a759e90f9445ef9ea3562567a1810c3d8a20633c
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# ComponentRef

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ComponentRef`
- 분류: `Misc / ComponentRef`
- 페이지 ID: `655`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 섹션별 멤버: `Properties` 2, `Constructors` 2
- 배지: `ReadOnly` 2

## 소스

[원본 API JSON](../../_source/api/p655.json) · [원본 content](../../_source/pages/p655.md) · [원본 info](../../_source/info/p655.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/ComponentRef)

## 멤버 빠른 찾기

<a id="member-string-entityid-0001-72ba0a3b"></a>
### `string EntityId`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 참조하고 있는 Component를 가진 Entity의 Id입니다.

<a id="member-string-typename-0002-7f07d29f"></a>
### `string TypeName`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 참조하고 있는 Component의 타입명입니다.

<a id="member-componentref-component-component-0003-f1656e95"></a>
### `ComponentRef(Component component)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 component를 참조하는 ComponentRef를 초기화합니다.

<a id="member-componentref-string-entityid-type-componenttype-0004-0b753bf3"></a>
### `ComponentRef(string entityId, Type componentType)`
- 종류: `Constructors`
- 배지: 없음
- 설명: entityId, componentType가 가리키는 컴포넌트를 참조하는 ComponentRef를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=655 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

컴포넌트를 참조합니다. 컴포넌트의 Id를 갖고 있다가 실제로 접근이 필요할 때 컴포넌트를 찾습니다. 사용법은 Component 타입과 똑같습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">EntityId</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">참조하고 있는 Component를 가진 Entity의 Id입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">TypeName</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">참조하고 있는 Component의 타입명입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ComponentRef</span>(<span style="color:#3167ad">Component</span> <span style="font-weight:normal">component</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 component를 참조하는 ComponentRef를 초기화합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ComponentRef</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">entityId</span>, <span style="color:#3167ad">Type</span> <span style="font-weight:normal">componentType</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">entityId, componentType가 가리키는 컴포넌트를 참조하는 ComponentRef를 초기화합니다. </td> </tr> </tbody> </table>

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span>
* [프로퍼티](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p205.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=655 -->
