---
id: 367
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/StateAnimationComponent"
content_sha256: 5c08b7a0cc14b829b26c9b1ccebb9c39e845690e5c580f6cea35a0731953d46e
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 11
html_tables: 11
type_badges: []
full_official_content: true
---

# StateAnimationComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `StateAnimationComponent`
- 분류: `Components / StateAnimationComponent`
- 페이지 ID: `367`
- 멤버 행: `11`
- 원문 HTML 표: `11`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 4, `Methods` 6, `Events` 1
- 배지: `Sync` 2, `ReadOnly` 2, `HideFromInspector` 1, `ScriptOverridable` 2

## 소스

[원본 API JSON](../../_source/api/p367.json) · [원본 content](../../_source/pages/p367.md) · [원본 info](../../_source/info/p367.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/StateAnimationComponent)

## 멤버 빠른 찾기

<a id="member-syncdictionary-string-string-actionsheet-0001-274751bd"></a>
### `SyncDictionary<string, string> ActionSheet`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 애니메이션의 이름과 AnimationClip이 매핑된 table입니다. IsLegacy의 값이 true일 때 사용됩니다.

<a id="member-boolean-enable-0002-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0003-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0004-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-receivestatechangeevent-ieventsender-sender-statechangeevent-stateevent-0005-7017c542"></a>
### `void ReceiveStateChangeEvent(IEventSender sender, StateChangeEvent stateEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: StateChangeEvent를 받았을 때 처리하는 함수입니다. 기본적으로 State에 매핑된 AnimationClip을 재생하는 AnimationClipEvent를 발생시킵니다.

<a id="member-void-removeactionsheet-string-key-0006-6d905f8e"></a>
### `void RemoveActionSheet(string key)`
- 종류: `Methods`
- 배지: 없음
- 설명: StateToAvatarBodyActionSheet에서 key에 해당하는 요소를 제거합니다. IsLegacy 값이 true면 ActionSheet에서 요소를 제거합니다.

<a id="member-void-setactionsheet-string-key-string-animationclipruid-0007-4b233aab"></a>
### `void SetActionSheet(string key, string animationClipRuid)`
- 종류: `Methods`
- 배지: 없음
- 설명: StateToAvatarBodyActionSheet에 요소를 추가합니다. 요소로 추가되는 AvatarBodyActionElement 객체의 AvatarBodyActionStateName 프로퍼티 값은 animationClipRuid, PlayerRate 프로퍼티 값은 1이 됩니다. IsLegacy의 값이 true면 ActionSheet에 요소를 추가합니다.

<a id="member-string-statestringtoanimationkey-string-statename-0008-fd5d16ab"></a>
### `string StateStringToAnimationKey(string stateName)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: State에 매핑된 Animation의 이름을 반환합니다.

<a id="member-boolean-isclient-0009-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0010-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-animationclipevent-0011-e3730a82"></a>
### `AnimationClipEvent`
- 종류: `Events`
- 배지: 없음
- 설명: AnimationClip 변경이 필요할 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=367 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

상태 변화에 따라 재생될 애니메이션을 지정합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1017--syncdictionary-2.md>SyncDictionary&lt;string, string&gt;</a></span> <span style="font-weight:bold">ActionSheet</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션의 이름과 AnimationClip이 매핑된 table입니다. IsLegacy의 값이 true일 때 사용됩니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ReceiveStateChangeEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">IEventSender</span></span> <span style="font-weight:normal">sender</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p407--statechangeevent.md>StateChangeEvent</a></span></span> <span style="font-weight:normal">stateEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">StateChangeEvent를 받았을 때 처리하는 함수입니다. 기본적으로 State에 매핑된 AnimationClip을 재생하는 AnimationClipEvent를 발생시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveActionSheet</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">StateToAvatarBodyActionSheet에서 key에 해당하는 요소를 제거합니다. IsLegacy 값이 true면 ActionSheet에서 요소를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetActionSheet</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">animationClipRuid</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">StateToAvatarBodyActionSheet에 요소를 추가합니다. 요소로 추가되는 AvatarBodyActionElement 객체의 AvatarBodyActionStateName 프로퍼티 값은 animationClipRuid, PlayerRate 프로퍼티 값은 1이 됩니다. IsLegacy의 값이 true면 ActionSheet에 요소를 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">StateStringToAnimationKey</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">stateName</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">State에 매핑된 Animation의 이름을 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p404--animationclipevent.md>AnimationClipEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">AnimationClip 변경이 필요할 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>

# Examples

몬스터가 무작위 피격 애니메이션을 출력하도록 하는 예제입니다.
몬스터의 기본 `StateAnimationComponent`을 삭제하고, `StateAnimationComponent`를 확장한 아래 Component를 추가합니다. 몬스터를 공격 시 다양한 주황버섯의 피격 애니메이션을 확인할 수 있습니다.

애니메이션 재생이 필요할 때 `StateStringToAnimationKey()` 함수가 호출되기 때문에 `SetRandomHitAnimation`을 미리 호출합니다. `hit` 애니메이션 키에 무작위 애니메이션 클립을 설정함으로써, `hit` 애니메이션을 재생할 때 설정된 애니메이션 클립이 재생됩니다.

```lua
Property:
[None]
table<string> HitAnimations

Method:
void OnBeginPlay ()
{
	table.insert(self.HitAnimations, "000000")
	table.insert(self.HitAnimations, "000000")
	table.insert(self.HitAnimations, "000000")
	table.insert(self.HitAnimations, "000000")
}

void SetRandomHitAnimation ()
{
	self:SetActionSheet("hit", self.HitAnimations[_UtilLogic:RandomIntegerRange(1, #self.HitAnimations)])
}

override string StateStringToAnimationKey (string stateName)
{
	if stateName == "HIT" then
		self:SetRandomHitAnimation()
	end

	return __base:StateStringToAnimationKey(stateName)
}
```




# SeeAlso
* <span style="color:#3167ad"><a href=../logics/p295--utillogic.md>UtilLogic</a></span>
* <span style="color:#3167ad"><a href=../lua/p922--table.md>table</a></span>

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=367 -->
