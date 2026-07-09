---
id: 526
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityWorldChangedEvent"
content_sha256: 50f142c6b94e33666b2e53d543de6bff9b087d1d4082f613def5c58ed5f2c82a
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 4
html_tables: 4
type_badges: []
full_official_content: true
---

# EntityWorldChangedEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `EntityWorldChangedEvent`
- 분류: `Events / EntityWorldChangedEvent`
- 페이지 ID: `526`
- 멤버 행: `4`
- 원문 HTML 표: `4`
- 상속 출처: `EntityEventType`
- 섹션별 멤버: `Properties` 3, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p526.json) · [원본 content](../../_source/pages/p526.md) · [원본 info](../../_source/info/p526.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/EntityWorldChangedEvent)

## 멤버 빠른 찾기

<a id="member-entity-newworld-0001-63d19eb9"></a>
### `Entity NewWorld`
- 종류: `Properties`
- 배지: 없음
- 설명: 엔티티가 새로 속한 월드 엔티티입니다.

<a id="member-entity-oldworld-0002-47751afc"></a>
### `Entity OldWorld`
- 종류: `Properties`
- 배지: 없음
- 설명: 엔티티가 전에 속했던 월드 엔티티입니다.

<a id="member-entity-entity-0003-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `EntityEventType`
- 배지: 없음
- 설명: 이벤트를 발생시킨 엔티티입니다.

<a id="member-entityworldchangedevent-entity-entity-nil-entity-oldworld-nil-entity-newworld-ni-0004-ea17982b"></a>
### `EntityWorldChangedEvent(Entity entity = nil, Entity oldWorld = nil, Entity newWorld = nil)`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 EntityWorldChangedEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=526 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

엔티티가 속한 월드가 변경될 때 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* MODEntity <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">NewWorld</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 새로 속한 월드 엔티티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">OldWorld</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 전에 속했던 월드 엔티티입니다. </td> </tr> </tbody> </table>

##### inherited from EntityEventType:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킨 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">EntityWorldChangedEvent</span>(<span style="color:#3167ad">Entity</span> <span style="font-weight:normal">entity</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Entity</span> <span style="font-weight:normal">oldWorld</span> = <span style="font-weight:normal">nil</span>, <span style="color:#3167ad">Entity</span> <span style="font-weight:normal">newWorld</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 EntityWorldChangedEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=526 -->
