---
id: 1326
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ComponentEnabledInHierarchyChangedEvent"
content_sha256: 5a06da17040338c9ecbecf5e35df97f105e1a8e4602769fead81f402b25a92d7
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# ComponentEnabledInHierarchyChangedEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ComponentEnabledInHierarchyChangedEvent`
- 분류: `Events / ComponentEnabledInHierarchyChangedEvent`
- 페이지 ID: `1326`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 상속 출처: `EntityEventType`
- 섹션별 멤버: `Properties` 3, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1326.json) · [원본 content](../../_source/pages/p1326.md) · [원본 info](../../_source/info/p1326.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/ComponentEnabledInHierarchyChangedEvent)

## 멤버 빠른 찾기

<a id="member-string-componentname-0001-0b813a58"></a>
### `string ComponentName`
- 종류: `Properties`
- 배지: 없음
- 설명: 이벤트가 발생한 컴포넌트의 이름입니다.

<a id="member-boolean-enabledinhierarchy-0002-ab1c208a"></a>
### `boolean EnabledInHierarchy`
- 종류: `Properties`
- 배지: 없음
- 설명: 컴포넌트의 EnabledInHierarchy 값입니다.

<a id="member-entity-entity-0003-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `EntityEventType`
- 배지: 없음
- 설명: 이벤트를 발생시킨 엔티티입니다.

<a id="member-componentenabledinhierarchychangedevent-entity-entity-nil-boolean-enabledinhiera-0004-9b44ce33"></a>
### `ComponentEnabledInHierarchyChangedEvent(Entity entity = nil, boolean enabledInHierarchy = false, string componentName = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로ComponentEnabledInHierarchyChangedEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1326 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

컴포넌트의 EnableInHierarchy가 변경되었을 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* MODEntity <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ComponentName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트가 발생한 컴포넌트의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnabledInHierarchy</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트의 EnabledInHierarchy 값입니다. </td> </tr> </tbody> </table>

##### inherited from EntityEventType:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킨 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">ComponentEnabledInHierarchyChangedEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">boolean</span> <span style="font-weight:normal">enabledInHierarchy</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad">string</span> <span style="font-weight:normal">componentName</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로ComponentEnabledInHierarchyChangedEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1326 -->
