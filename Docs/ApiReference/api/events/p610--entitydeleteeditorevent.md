---
id: 610
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityDeleteEditorEvent"
content_sha256: e53871b34cd1ff4e5ccdabf6abe56b0a6ed09a9a5a441f323c4e12326f0a80f2
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 2
html_tables: 2
type_badges: []
full_official_content: true
---

# EntityDeleteEditorEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `EntityDeleteEditorEvent`
- 분류: `Events / EntityDeleteEditorEvent`
- 페이지 ID: `610`
- 멤버 행: `2`
- 원문 HTML 표: `2`
- 섹션별 멤버: `Properties` 1, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p610.json) · [원본 content](../../_source/pages/p610.md) · [원본 info](../../_source/info/p610.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityDeleteEditorEvent)

## 멤버 빠른 찾기

<a id="member-string-entityname-0001-8f775be2"></a>
### `string EntityName`
- 종류: `Properties`
- 배지: 없음
- 설명: 삭제된 엔티티의 이름입니다.

<a id="member-entitydeleteeditorevent-string-entityname-nil-0002-58edb90d"></a>
### `EntityDeleteEditorEvent(string entityName = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 EntityDeleteEditorEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=610 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티가 삭제되었을 때 발생하는 에디터 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* EditorService <img src="../../assets/media/1213e23efde7aac4-Editor.svg" alt="Space:Editor" title="Editor에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">EntityName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">삭제된 엔티티의 이름입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">EntityDeleteEditorEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">entityName</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 EntityDeleteEditorEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=610 -->
