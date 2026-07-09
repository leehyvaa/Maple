---
id: 1330
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/SkeletonGUIRendererComponent"
content_sha256: 4916b30596eb6b6c03c223db87041fd86f5f826cf277db3d565137b9f43c3b52
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 26
html_tables: 26
type_badges: ["Preview"]
full_official_content: true
---

# SkeletonGUIRendererComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SkeletonGUIRendererComponent`
- 분류: `Components / SkeletonGUIRendererComponent`
- 페이지 ID: `1330`
- 멤버 행: `26`
- 원문 HTML 표: `26`
- 타입 배지: `Preview`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 13, `Methods` 9, `Events` 4
- 배지: `Sync` 1, `ReadOnly` 2, `HideFromInspector` 1, `ClientOnly` 7

## 소스

[원본 API JSON](../../_source/api/p1330.json) · [원본 content](../../_source/pages/p1330.md) · [원본 info](../../_source/info/p1330.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/SkeletonGUIRendererComponent)

## 멤버 빠른 찾기

<a id="member-synclist-string-animationnames-0001-8e1f05c9"></a>
### `SyncList<string> AnimationNames`
- 종류: `Properties`
- 배지: 없음
- 설명: 1번 트랙에 애니메이션을 설정합니다. 애니메이션은 인덱스 순서대로 재생됩니다. 프로퍼티에 값을 추가하거나 제거하면 애니메이션이 처음부터 다시 재생됩니다.

<a id="member-color-color-0002-840b984e"></a>
### `Color Color`
- 종류: `Properties`
- 배지: 없음
- 설명: 색상을 설정합니다.

<a id="member-boolean-flipx-0003-2469c3bc"></a>
### `boolean FlipX`
- 종류: `Properties`
- 배지: 없음
- 설명: X축을 기준으로 반전 여부를 결정합니다.

<a id="member-boolean-flipy-0004-78e3ccfe"></a>
### `boolean FlipY`
- 종류: `Properties`
- 배지: 없음
- 설명: Y축을 기준으로 반전 여부를 결정합니다.

<a id="member-boolean-loop-0005-338ddfe4"></a>
### `boolean Loop`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션 반복 재생 여부를 설정합니다.

<a id="member-float-playrate-0006-5dea5235"></a>
### `float PlayRate`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션 재생 속도를 설정합니다.

<a id="member-preservespritetype-preservemode-0007-a7c5b5a5"></a>
### `PreserveSpriteType PreserveMode`
- 종류: `Properties`
- 배지: 없음
- 설명: 스켈레톤 리소스의 비율, 피봇, 크기 등이 유지되는 방식을 설정합니다.

<a id="member-boolean-raycasttarget-0008-9a3f0431"></a>
### `boolean RaycastTarget`
- 종류: `Properties`
- 배지: 없음
- 설명: true로 설정할 경우 화면 터치 또는 마우스 클릭 대상이 되며, 뒤에 가려진 UI는 화면 터치와 마우스 클릭 입력을 받지 못합니다.

<a id="member-string-skeletonruid-0009-4257d8a5"></a>
### `string SkeletonRUID`
- 종류: `Properties`
- 배지: 없음
- 설명: 스켈레톤 리소스의 RUID를 설정합니다.

<a id="member-synclist-string-skinnames-0010-d117e94d"></a>
### `SyncList<string> SkinNames`
- 종류: `Properties`
- 배지: 없음
- 설명: 스킨을 설정합니다.

<a id="member-boolean-enable-0011-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0012-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0013-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-void-addanimation-skeletonanimationclip-animationclip-0014-cf900bbf"></a>
### `void AddAnimation(SkeletonAnimationClip animationClip)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 트랙에 애니메이션을 추가합니다. 1번 트랙은 사용할 수 없습니다. animationClip에는 트랙 번호, 애니메이션 이름, 기타 속성을 지정합니다. 애니메이션이 처음부터 다시 재생됩니다.

<a id="member-void-addemptyanimation-skeletonanimationclip-animationclip-0015-15afbf37"></a>
### `void AddEmptyAnimation(SkeletonAnimationClip animationClip)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 트랙에 빈 애니메이션을 추가합니다. 1번 트랙은 사용할 수 없습니다. animationClip에는 트랙 번호, 기타 속성을 설정합니다.애니메이션이 처음부터 다시 재생됩니다.

<a id="member-void-cleartrack-int32-trackindex-0016-052656ef"></a>
### `void ClearTrack(int32 trackIndex)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 트랙을 비웁니다. 1번 트랙은 사용할 수 없습니다.

<a id="member-skeletonanimationclip-getcurrentanimation-int32-trackindex-0017-f5f8611d"></a>
### `SkeletonAnimationClip GetCurrentAnimation(int32 trackIndex)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 재생 중인 애니메이션을 반환합니다.

<a id="member-void-setanimation-skeletonanimationclip-animationclip-0018-206463d5"></a>
### `void SetAnimation(SkeletonAnimationClip animationClip)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 트랙을 비우고 애니메이션을 추가합니다. animationClip에는 트랙 번호, 애니메이션 이름, 기타 속성을 지정합니다. 1번 트랙은 사용할 수 없습니다.

<a id="member-void-setattachment-string-slotname-string-attachmentname-0019-22b185d6"></a>
### `void SetAttachment(string slotName, string attachmentName)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 슬롯에 어태치먼트를 붙입니다. attachmentName이 nil이면 슬롯에서 어태치먼트를 제거합니다.

<a id="member-void-setemptyanimation-skeletonanimationclip-animationclip-0020-618a026f"></a>
### `void SetEmptyAnimation(SkeletonAnimationClip animationClip)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 트랙을 비우고 빈 애니메이션을 추가합니다. animationClip에는 트랙 번호, 기타 속성을 지정합니다. 1번 트랙은 사용할 수 없습니다.

<a id="member-boolean-isclient-0021-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0022-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-skeletonanimationcompleteevent-0023-1559f965"></a>
### `SkeletonAnimationCompleteEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 스켈레톤 애니메이션의 재생이 완료되었을 때 발생하는 이벤트입니다. 반복 재생되는 경우, 재생이 완료될 때마다 발생합니다.

<a id="member-skeletonanimationendevent-0024-19858102"></a>
### `SkeletonAnimationEndEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 스켈레톤 애니메이션이 전환될 때, 종료되는 애니메이션에서 발생하는 이벤트입니다.

<a id="member-skeletonanimationstartevent-0025-3eb42cbd"></a>
### `SkeletonAnimationStartEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 스켈레톤 애니메이션이 전환될 때, 새롭게 재생되는 애니메이션에서 발생하는 이벤트입니다.

<a id="member-skeletonanimationtimelineevent-0026-a7f492d0"></a>
### `SkeletonAnimationTimelineEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 스켈레톤 애니메이션이 재생 중일 때, 애니메이션 타임라인에 등록된 이벤트가 감지되면 발생하는 이벤트입니다.

<!-- OFFICIAL_CONTENT_START postId=1330 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

Spine으로 제작된 스켈레톤 리소스를 UI에 그리고 제어할 수 있는 기능을 제공합니다. Spine 4.1로 제작된 리소스만 사용할 수 있습니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1018--synclist-1.md>SyncList&lt;string&gt;</a></span> <span style="font-weight:bold">AnimationNames</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">1번 트랙에 애니메이션을 설정합니다. 애니메이션은 인덱스 순서대로 재생됩니다. 프로퍼티에 값을 추가하거나 제거하면 애니메이션이 처음부터 다시 재생됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span> <span style="font-weight:bold">Color</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">색상을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">FlipX</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">X축을 기준으로 반전 여부를 결정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">FlipY</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">Y축을 기준으로 반전 여부를 결정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Loop</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 반복 재생 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">PlayRate</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 재생 속도를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p887--preservespritetype.md>PreserveSpriteType</a></span> <span style="font-weight:bold">PreserveMode</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스켈레톤 리소스의 비율, 피봇, 크기 등이 유지되는 방식을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">RaycastTarget</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">true로 설정할 경우 화면 터치 또는 마우스 클릭 대상이 되며, 뒤에 가려진 UI는 화면 터치와 마우스 클릭 입력을 받지 못합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">SkeletonRUID</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스켈레톤 리소스의 RUID를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1018--synclist-1.md>SyncList&lt;string&gt;</a></span> <span style="font-weight:bold">SkinNames</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스킨을 설정합니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AddAnimation</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1342--skeletonanimationclip.md>SkeletonAnimationClip</a></span></span> <span style="font-weight:normal">animationClip</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트랙에 애니메이션을 추가합니다. 1번 트랙은 사용할 수 없습니다. <br/>animationClip에는 트랙 번호, 애니메이션 이름, 기타 속성을 지정합니다. <br/>애니메이션이 처음부터 다시 재생됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AddEmptyAnimation</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1342--skeletonanimationclip.md>SkeletonAnimationClip</a></span></span> <span style="font-weight:normal">animationClip</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트랙에 빈 애니메이션을 추가합니다. 1번 트랙은 사용할 수 없습니다. <br/>animationClip에는 트랙 번호, 기타 속성을 설정합니다.<br/>애니메이션이 처음부터 다시 재생됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">ClearTrack</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">trackIndex</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트랙을 비웁니다. 1번 트랙은 사용할 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1342--skeletonanimationclip.md>SkeletonAnimationClip</a></span></span> <span style="font-weight:bold">GetCurrentAnimation</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">trackIndex</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 재생 중인 애니메이션을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAnimation</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1342--skeletonanimationclip.md>SkeletonAnimationClip</a></span></span> <span style="font-weight:normal">animationClip</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트랙을 비우고 애니메이션을 추가합니다. animationClip에는 트랙 번호, 애니메이션 이름, 기타 속성을 지정합니다. 1번 트랙은 사용할 수 없습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAttachment</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">slotName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attachmentName</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">슬롯에 어태치먼트를 붙입니다. attachmentName이 nil이면 슬롯에서 어태치먼트를 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetEmptyAnimation</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1342--skeletonanimationclip.md>SkeletonAnimationClip</a></span></span> <span style="font-weight:normal">animationClip</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트랙을 비우고 빈 애니메이션을 추가합니다. animationClip에는 트랙 번호, 기타 속성을 지정합니다. 1번 트랙은 사용할 수 없습니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1337--skeletonanimationcompleteevent.md>SkeletonAnimationCompleteEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스켈레톤 애니메이션의 재생이 완료되었을 때 발생하는 이벤트입니다. 반복 재생되는 경우, 재생이 완료될 때마다 발생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1339--skeletonanimationendevent.md>SkeletonAnimationEndEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스켈레톤 애니메이션이 전환될 때, 종료되는 애니메이션에서 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1340--skeletonanimationstartevent.md>SkeletonAnimationStartEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스켈레톤 애니메이션이 전환될 때, 새롭게 재생되는 애니메이션에서 발생하는 이벤트입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p1341--skeletonanimationtimelineevent.md>SkeletonAnimationTimelineEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">스켈레톤 애니메이션이 재생 중일 때, 애니메이션 타임라인에 등록된 이벤트가 감지되면 발생하는 이벤트입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1330 -->
