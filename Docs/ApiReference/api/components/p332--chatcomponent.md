---
id: 332
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/ChatComponent"
content_sha256: dcbb2207fcfaf7951f035e3226b210fc515cc388bdf5f2a3d822f09655a12f13
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 13
html_tables: 13
type_badges: []
full_official_content: true
---

# ChatComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ChatComponent`
- 분류: `Components / ChatComponent`
- 페이지 ID: `332`
- 멤버 행: `13`
- 원문 HTML 표: `13`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 10, `Methods` 2, `Events` 1
- 배지: `MakerOnly` 3, `Sync` 1, `ReadOnly` 2, `HideFromInspector` 1

## 소스

[원본 API JSON](../../_source/api/p332.json) · [원본 content](../../_source/pages/p332.md) · [원본 info](../../_source/info/p332.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/ChatComponent)

## 멤버 빠른 찾기

<a id="member-float-chatemotionduration-0001-824bf01e"></a>
### `float ChatEmotionDuration`
- 종류: `Properties`
- 배지: 없음
- 설명: 아바타 감정 표현 지속 시간을 설정합니다.

<a id="member-boolean-enablevoicechat-0002-e05196f6"></a>
### `boolean EnableVoiceChat`
- 종류: `Properties`
- 배지: `MakerOnly`
- 설명: 보이스 채팅 버튼의 표시 및 사용 여부를 설정합니다.

<a id="member-boolean-expand-0003-40a19ff6"></a>
### `boolean Expand`
- 종류: `Properties`
- 배지: 없음
- 설명: 채팅창을 펼칠 수 있는 기능입니다.

<a id="member-boolean-hideworldchatbutton-0004-138d62d1"></a>
### `boolean HideWorldChatButton`
- 종류: `Properties`
- 배지: `MakerOnly`
- 설명: 월드 채팅 버튼을 숨기는 기능입니다.

<a id="member-boolean-messagealignbottom-0005-b190b392"></a>
### `boolean MessageAlignBottom`
- 종류: `Properties`
- 배지: `MakerOnly`
- 설명: 월드 채팅 메세지를 하단을 기준으로 정렬하는 기능입니다.

<a id="member-boolean-usechatballoon-0006-763e8ce4"></a>
### `boolean UseChatBalloon`
- 종류: `Properties`
- 배지: 없음
- 설명: 플레이어의 채팅 메세지를 말풍선으로 표현할 수 있는 기능입니다.

<a id="member-boolean-usechatemotion-0007-0910f4c0"></a>
### `boolean UseChatEmotion`
- 종류: `Properties`
- 배지: 없음
- 설명: 채팅으로 아바타 감정 표현을 사용할 수 있는 기능입니다.

<a id="member-boolean-enable-0008-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0009-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0010-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-boolean-isclient-0011-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0012-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-chatevent-0013-729af66f"></a>
### `ChatEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 대화가 입력되었을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=332 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

플레이어끼리 소통을 할 수 있는 채팅 기능을 지원해주는 컴포넌트입니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ChatEmotionDuration</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">아바타 감정 표현 지속 시간을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableVoiceChat</span> <img src="../../assets/media/88e6ef3fd8bd5fa6-MakerOnly.svg" alt="MakerOnly" title="메이커에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">보이스 채팅 버튼의 표시 및 사용 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Expand</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">채팅창을 펼칠 수 있는 기능입니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">HideWorldChatButton</span> <img src="../../assets/media/88e6ef3fd8bd5fa6-MakerOnly.svg" alt="MakerOnly" title="메이커에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 채팅 버튼을 숨기는 기능입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">MessageAlignBottom</span> <img src="../../assets/media/88e6ef3fd8bd5fa6-MakerOnly.svg" alt="MakerOnly" title="메이커에서만 사용할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">월드 채팅 메세지를 하단을 기준으로 정렬하는 기능입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">UseChatBalloon</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">플레이어의 채팅 메세지를 말풍선으로 표현할 수 있는 기능입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">UseChatEmotion</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">채팅으로 아바타 감정 표현을 사용할 수 있는 기능입니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p603--chatevent.md>ChatEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대화가 입력되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

`EmotionalType`의 텍스트 길이만큼 `ChatEmotionDuration`과 `ChatBalloonComponent`의 `ShowDuration`을 변경하는 예제입니다. `ChatEvent`를 통해 EmotionalType이 메시지에 포함되었는지 확인합니다.

```lua
Event Handler:
[self]
HandleChatEvent (ChatEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: ChatComponent
	-- Space: Client
	---------------------------------------------------------
	 
	-- Parameters
	local Message = event.Message
	local SenderName = event.SenderName
	local UserId = event.UserId
	---------------------------------------------------------
	 
	local localId = _UserService.LocalPlayer.OwnerId
	if string.compare(localId, UserId) == false then
		return
	end
	 
	local lowerMessage = string.lower(Message)
	 
	local findEmotion = EmotionalType.Invalid
	local len = 23
	for i = 1, len do
		local key = string.lower(tostring(EmotionalType.CastFrom(i)))
	 
		if lowerMessage:find(key, 1, true ) then
			log("onChat Find : ", key)
			findEmotion = EmotionalType.CastFrom(i)
		end
	end
	 
	if findEmotion == EmotionalType.Invalid then
		return
	end
	 
	local chatComponent = self.Entity.ChatComponent
	local duration = #tostring(findEmotion)
	if chatComponent then
		chatComponent.UseChatEmotion = true
		chatComponent.ChatEmotionDuration = duration
	end
	 
	local balloonComponent = _UserService.LocalPlayer.ChatBalloonComponent
	if balloonComponent then
		balloonComponent.ShowDuration = duration
	end
	 
	 
	log("OnChatEvent ", Message, " duration :", duration)
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p356--chatballooncomponent.md>ChatBalloonComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p861--emotionaltype.md>EmotionalType</a></span>
* <span style="color:#3167ad"><a href=../events/p603--chatevent.md>ChatEvent</a></span>
* <span style="color:#3167ad"><a href=../services/p311--userservice.md>UserService</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=332 -->
