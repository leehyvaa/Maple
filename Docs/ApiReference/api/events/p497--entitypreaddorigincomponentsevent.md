---
id: 497
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityPreAddOriginComponentsEvent"
content_sha256: 2fdc760ed6d1b61e00a542a09d266fa498107ab9cab20ab281f532f94b77ee2a
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# EntityPreAddOriginComponentsEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `EntityPreAddOriginComponentsEvent`
- 분류: `Events / EntityPreAddOriginComponentsEvent`
- 페이지 ID: `497`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 상속 출처: `EntityEventType`
- 섹션별 멤버: `Properties` 3, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p497.json) · [원본 content](../../_source/pages/p497.md) · [원본 info](../../_source/info/p497.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityPreAddOriginComponentsEvent)

## 멤버 빠른 찾기

<a id="member-list-string-componentsinfo-0001-034f9039"></a>
### `List<string> ComponentsInfo`
- 종류: `Properties`
- 배지: 없음
- 설명: 제작자가 사용할 수 없는 기능입니다.

<a id="member-entityorigintype-origintype-0002-ec51716b"></a>
### `EntityOriginType OriginType`
- 종류: `Properties`
- 배지: 없음
- 설명: 제작자가 사용할 수 없는 기능입니다.

<a id="member-entity-entity-0003-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `EntityEventType`
- 배지: 없음
- 설명: 이벤트를 발생시킨 엔티티입니다.

<a id="member-entitypreaddorigincomponentsevent-entity-entity-nil-entityorigintype-origintype--0004-40dd4bb5"></a>
### `EntityPreAddOriginComponentsEvent(Entity entity = nil, EntityOriginType originType = EntityOriginType.None, List<string> componentsInfo = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 EntityPreAddOriginComponentsEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=497 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티의 원본 모델이 포함한 컴포넌트들을 추가하기 이전에 발생하는 이벤트입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1012--list-1.md>List&lt;string&gt;</a></span> <span style="font-weight:bold">ComponentsInfo</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">제작자가 사용할 수 없는 기능입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">EntityOriginType</span> <span style="font-weight:bold">OriginType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">제작자가 사용할 수 없는 기능입니다. </td> </tr> </tbody> </table>

##### inherited from EntityEventType:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킨 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">EntityPreAddOriginComponentsEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">EntityOriginType</span> <span style="font-weight:normal">originType</span> = <span style="font-weight:normal">EntityOriginType.None</span>, <span style="color:#3167ad">List&lt;string&gt;</span> <span style="font-weight:normal">componentsInfo</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 EntityPreAddOriginComponentsEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=497 -->
