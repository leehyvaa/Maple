---
id: 1341
category: "Events"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SkeletonAnimationTimelineEvent"
content_sha256: dc3b17f3cc47e588f2e9f6431e42e9f94e5e66a45e7f01c3e15a9cc296ddb97e
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 10
html_tables: 10
type_badges: ["Preview"]
full_official_content: true
---

# SkeletonAnimationTimelineEvent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SkeletonAnimationTimelineEvent`
- 분류: `Events / SkeletonAnimationTimelineEvent`
- 페이지 ID: `1341`
- 멤버 행: `10`
- 원문 HTML 표: `10`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 9, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1341.json) · [원본 content](../../_source/pages/p1341.md) · [원본 info](../../_source/info/p1341.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Events/SkeletonAnimationTimelineEvent)

## 멤버 빠른 찾기

<a id="member-skeletonanimationclip-animationclip-0001-ed26a166"></a>
### `SkeletonAnimationClip AnimationClip`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션 정보입니다.

<a id="member-string-audiopath-0002-961ee23c"></a>
### `string AudioPath`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트의 AudioPath 데이터입니다.

<a id="member-float-balance-0003-b03873cf"></a>
### `float Balance`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트의 Balance 데이터입니다.

<a id="member-string-eventname-0004-f8362fd1"></a>
### `string EventName`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트의 이름입니다.

<a id="member-float-float-0005-68e6d561"></a>
### `float Float`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트의 Float 데이터입니다.

<a id="member-int32-int-0006-99ccc85a"></a>
### `int32 Int`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트의 Int 데이터입니다.

<a id="member-string-string-0007-db8950c7"></a>
### `string String`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트의 String 데이터입니다.

<a id="member-float-time-0008-dc6df240"></a>
### `float Time`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트가 발생한 재생 시간입니다.

<a id="member-float-volume-0009-b2ba596f"></a>
### `float Volume`
- 종류: `Properties`
- 배지: 없음
- 설명: 타임라인 이벤트의 Volume 데이터입니다.

<a id="member-skeletonanimationtimelineevent-0010-c1ac322a"></a>
### `SkeletonAnimationTimelineEvent()`
- 종류: `Constructors`
- 배지: 없음
- 설명: SkeletonAnimationTimelineEvent를 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1341 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

스켈레톤 애니메이션이 재생 중일 때, 애니메이션 타임라인에 등록된 이벤트가 감지되면 발생하는 이벤트입니다.<br/><br/>이 Event는 아래 API에 의해 발생합니다.
* SkeletonGUIRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">
* SkeletonRendererComponent <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" title="Client에서 이벤트가 발생합니다." data-nodeid="4">


# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p1342--skeletonanimationclip.md>SkeletonAnimationClip</a></span> <span style="font-weight:bold">AnimationClip</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 정보입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">AudioPath</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트의 AudioPath 데이터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Balance</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트의 Balance 데이터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">EventName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Float</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트의 Float 데이터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">Int</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트의 Int 데이터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">String</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트의 String 데이터입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Time</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트가 발생한 재생 시간입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Volume</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타임라인 이벤트의 Volume 데이터입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SkeletonAnimationTimelineEvent</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">SkeletonAnimationTimelineEvent를 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1341 -->
