---
id: 417
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/PlayerActionEvent"
content_sha256: 46218545f9cce33bbda658ee6c60658d3590570eee0fe0bdb56cf5b37405fd9f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 3
html_tables: 3
type_badges: []
full_official_content: true
---

# PlayerActionEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `PlayerActionEvent`
- 분류: `Events / PlayerActionEvent`
- 페이지 ID: `417`
- 멤버 행: `3`
- 원문 HTML 표: `3`
- 섹션별 멤버: `Properties` 2, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p417.json) · [원본 content](../../_source/pages/p417.md) · [원본 info](../../_source/info/p417.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/PlayerActionEvent)

## 멤버 빠른 찾기

<a id="member-string-actionname-0001-9f3833fe"></a>
### `string ActionName`
- 종류: `Properties`
- 배지: 없음
- 설명: 발생한 Action의 이름입니다

<a id="member-entity-playerentity-0002-65fd9220"></a>
### `Entity PlayerEntity`
- 종류: `Properties`
- 배지: 없음
- 설명: 발생한 플레이어의 엔티티입니다.

<a id="member-playeractionevent-string-actionname-0003-7c4686d7"></a>
### `PlayerActionEvent(string actionName = "")`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 PlayerActionEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=417 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

플레이어가 Action을 사용하면 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* PlayerControllerComponent <img src="../../assets/media/b8260c5e5a7c6586-Server,Client.svg" alt="Space:Server,Client" title="Server, Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">ActionName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">발생한 Action의 이름입니다 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">PlayerEntity</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">발생한 플레이어의 엔티티입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">PlayerActionEvent</span>(<span style="color:#3167ad">string</span> <span style="font-weight:normal">actionName</span> = <span style="font-weight:normal">""</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 PlayerActionEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=417 -->
