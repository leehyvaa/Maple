---
id: 596
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/AvatarStateAnimationComponent"
content_sha256: ec1949e02ad776207a3e029eaf8c085b81ba80b5579011e1a7c62cbbdeaef404
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 15
html_tables: 15
type_badges: []
full_official_content: true
---

# AvatarStateAnimationComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AvatarStateAnimationComponent`
- 분류: `Components / AvatarStateAnimationComponent`
- 페이지 ID: `596`
- 멤버 행: `15`
- 원문 HTML 표: `15`
- 상속 출처: `Component`, `StateAnimationComponent`
- 섹션별 멤버: `Properties` 7, `Methods` 7, `Events` 1
- 배지: `Sync` 4, `ReadOnly` 3, `HideFromInspector` 1, `ScriptOverridable` 3

## 소스

[원본 API JSON](../../_source/api/p596.json) · [원본 content](../../_source/pages/p596.md) · [원본 info](../../_source/info/p596.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/AvatarStateAnimationComponent)

## 멤버 빠른 찾기

<a id="member-syncdictionary-string-string-actionsheet-0001-274751bd"></a>
### `SyncDictionary<string, string> ActionSheet`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 애니메이션의 이름과 AnimationClip이 매핑된 table입니다. IsLegacy의 값이 true일 때 사용됩니다.

<a id="member-boolean-islegacy-0002-686000a8"></a>
### `boolean IsLegacy`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: Legacy 시스템을 지원할지를 설정합니다. 이전 시스템은 더 이상 지원하지 않으며, 추후 삭제 예정입니다.

<a id="member-syncdictionary-string-avatarbodyactionelement-statetoavatarbodyactionsheet-0003-09111c3c"></a>
### `SyncDictionary<string, AvatarBodyActionElement> StateToAvatarBodyActionSheet`
- 종류: `Properties`
- 배지: `Sync`
- 설명: 상태의 이름과 AvatarBodyActionState가 매핑된 table입니다. IsLegacy의 값이 false일 때 사용됩니다.

<a id="member-syncdictionary-string-string-actionsheet-0004-274751bd"></a>
### `SyncDictionary<string, string> ActionSheet`
- 종류: `Properties` · 상속: `StateAnimationComponent`
- 배지: `Sync`
- 설명: 애니메이션의 이름과 AnimationClip이 매핑된 table입니다. IsLegacy의 값이 true일 때 사용됩니다.

<a id="member-boolean-enable-0005-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0006-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0007-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-receivestatechangeevent-ieventsender-sender-statechangeevent-stateevent-0008-7017c542"></a>
### `void ReceiveStateChangeEvent(IEventSender sender, StateChangeEvent stateEvent)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: StateChangeEvent를 받았을 때 처리하는 함수입니다. 기본적으로 State에 매핑된 AnimationClip을 재생하는 AnimationClipEvent를 발생시킵니다.

<a id="member-void-receivestatechangeevent-ieventsender-sender-statechangeevent-stateevent-0009-7017c542"></a>
### `void ReceiveStateChangeEvent(IEventSender sender, StateChangeEvent stateEvent)`
- 종류: `Methods` · 상속: `StateAnimationComponent`
- 배지: `ScriptOverridable`
- 설명: StateChangeEvent를 받았을 때 처리하는 함수입니다. 기본적으로 State에 매핑된 AnimationClip을 재생하는 AnimationClipEvent를 발생시킵니다.

<a id="member-void-removeactionsheet-string-key-0010-6d905f8e"></a>
### `void RemoveActionSheet(string key)`
- 종류: `Methods` · 상속: `StateAnimationComponent`
- 배지: 없음
- 설명: StateToAvatarBodyActionSheet에서 key에 해당하는 요소를 제거합니다. IsLegacy 값이 true면 ActionSheet에서 요소를 제거합니다.

<a id="member-void-setactionsheet-string-key-string-animationclipruid-0011-4b233aab"></a>
### `void SetActionSheet(string key, string animationClipRuid)`
- 종류: `Methods` · 상속: `StateAnimationComponent`
- 배지: 없음
- 설명: StateToAvatarBodyActionSheet에 요소를 추가합니다. 요소로 추가되는 AvatarBodyActionElement 객체의 AvatarBodyActionStateName 프로퍼티 값은 animationClipRuid, PlayerRate 프로퍼티 값은 1이 됩니다. IsLegacy의 값이 true면 ActionSheet에 요소를 추가합니다.

<a id="member-string-statestringtoanimationkey-string-statename-0012-fd5d16ab"></a>
### `string StateStringToAnimationKey(string stateName)`
- 종류: `Methods` · 상속: `StateAnimationComponent`
- 배지: `ScriptOverridable`
- 설명: State에 매핑된 Animation의 이름을 반환합니다.

<a id="member-boolean-isclient-0013-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0014-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-bodyactionstatechangeevent-0015-2b15e0c5"></a>
### `BodyActionStateChangeEvent`
- 종류: `Events`
- 배지: 없음
- 설명: BodyAction의 상태가 변경되었을 때 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=596 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

아바타의 상태 변화에 따라 재생될 애니메이션을 지정합니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1017--syncdictionary-2.md>SyncDictionary&lt;string, string&gt;</a></span> <span style="font-weight:bold">ActionSheet</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션의 이름과 AnimationClip이 매핑된 table입니다. IsLegacy의 값이 true일 때 사용됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsLegacy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Legacy 시스템을 지원할지를 설정합니다. 이전 시스템은 더 이상 지원하지 않으며, 추후 삭제 예정입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1017--syncdictionary-2.md>SyncDictionary&lt;string, AvatarBodyActionElement&gt;</a></span> <span style="font-weight:bold">StateToAvatarBodyActionSheet</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">상태의 이름과 AvatarBodyActionState가 매핑된 table입니다. IsLegacy의 값이 false일 때 사용됩니다. </td> </tr> </tbody> </table>

##### inherited from StateAnimationComponent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1017--syncdictionary-2.md>SyncDictionary&lt;string, string&gt;</a></span> <span style="font-weight:bold">ActionSheet</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션의 이름과 AnimationClip이 매핑된 table입니다. IsLegacy의 값이 true일 때 사용됩니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ReceiveStateChangeEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">IEventSender</span></span> <span style="font-weight:normal">sender</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p407--statechangeevent.md>StateChangeEvent</a></span></span> <span style="font-weight:normal">stateEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">StateChangeEvent를 받았을 때 처리하는 함수입니다. 기본적으로 State에 매핑된 AnimationClip을 재생하는 AnimationClipEvent를 발생시킵니다. </td> </tr> </tbody> </table>

##### inherited from StateAnimationComponent:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ReceiveStateChangeEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">IEventSender</span></span> <span style="font-weight:normal">sender</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p407--statechangeevent.md>StateChangeEvent</a></span></span> <span style="font-weight:normal">stateEvent</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">StateChangeEvent를 받았을 때 처리하는 함수입니다. 기본적으로 State에 매핑된 AnimationClip을 재생하는 AnimationClipEvent를 발생시킵니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveActionSheet</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">StateToAvatarBodyActionSheet에서 key에 해당하는 요소를 제거합니다. IsLegacy 값이 true면 ActionSheet에서 요소를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetActionSheet</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">animationClipRuid</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">StateToAvatarBodyActionSheet에 요소를 추가합니다. 요소로 추가되는 AvatarBodyActionElement 객체의 AvatarBodyActionStateName 프로퍼티 값은 animationClipRuid, PlayerRate 프로퍼티 값은 1이 됩니다. IsLegacy의 값이 true면 ActionSheet에 요소를 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">StateStringToAnimationKey</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">stateName</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">State에 매핑된 Animation의 이름을 반환합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p408--bodyactionstatechangeevent.md>BodyActionStateChangeEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">BodyAction의 상태가 변경되었을 때 발생하는 이벤트입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=596 -->
