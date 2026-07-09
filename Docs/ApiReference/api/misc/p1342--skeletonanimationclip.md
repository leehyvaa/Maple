---
id: 1342
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SkeletonAnimationClip"
content_sha256: 64503b79f35e66d0553fb34f4dfd8c5d48b79011f5d32c3f5db531ebe09c5277
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 8
html_tables: 8
type_badges: ["Preview"]
full_official_content: true
---

# SkeletonAnimationClip

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `SkeletonAnimationClip`
- 분류: `Misc / SkeletonAnimationClip`
- 페이지 ID: `1342`
- 멤버 행: `8`
- 원문 HTML 표: `8`
- 타입 배지: `Preview`
- 섹션별 멤버: `Properties` 7, `Constructors` 1

## 소스

[원본 API JSON](../../_source/api/p1342.json) · [원본 content](../../_source/pages/p1342.md) · [원본 info](../../_source/info/p1342.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/SkeletonAnimationClip)

## 멤버 빠른 찾기

<a id="member-float-alpha-0001-023e8a06"></a>
### `float Alpha`
- 종류: `Properties`
- 배지: 없음
- 설명: 다른 트랙과 섞이는 비율을 나타냅니다. 기본값은 1입니다.

<a id="member-string-animationname-0002-f9e7147c"></a>
### `string AnimationName`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션 이름입니다.

<a id="member-float-delay-0003-df05bd99"></a>
### `float Delay`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션 재생을 시작하기까지 대기하는 시간입니다. 시간은 초 단위입니다.* Delay가 0이면 이전 애니메이션이 끝나고 재생이 시작됩니다.* Delay가 0보다 크면 이전 애니메이션이 시작되고 Delay 초 후에 재생이 시작됩니다.* Delay가 0보다 작으면 이전 애니메이션이 끝나기 Delay 초 전에 재생이 시작됩니다.

<a id="member-boolean-loop-0004-338ddfe4"></a>
### `boolean Loop`
- 종류: `Properties`
- 배지: 없음
- 설명: 반복 재생 여부입니다.

<a id="member-float-mixduration-0005-77400d78"></a>
### `float MixDuration`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션이 전환될 때 이전 애니메이션과 섞이는 시간입니다. 시간은 초 단위입니다.

<a id="member-float-timescale-0006-98cb5def"></a>
### `float TimeScale`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션 재생 속도입니다. 기본값은 1입니다.

<a id="member-int32-trackindex-0007-aa7dec94"></a>
### `int32 TrackIndex`
- 종류: `Properties`
- 배지: 없음
- 설명: 애니메이션을 재생할 트랙 번호입니다.

<a id="member-skeletonanimationclip-0008-7d6827be"></a>
### `SkeletonAnimationClip()`
- 종류: `Constructors`
- 배지: 없음
- 설명: 지정한 값으로 SkeletonAnimationClip을 초기화합니다.

<!-- OFFICIAL_CONTENT_START postId=1342 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

SkeletonRendererComponent 또는 SkeletonGUIRendererComponent에서 재생되는 애니메이션의 속성을 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Alpha</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">다른 트랙과 섞이는 비율을 나타냅니다. 기본값은 1입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">AnimationName</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Delay</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 재생을 시작하기까지 대기하는 시간입니다. 시간은 초 단위입니다.<br/><br/>* Delay가 0이면 이전 애니메이션이 끝나고 재생이 시작됩니다.<br/>* Delay가 0보다 크면 이전 애니메이션이 시작되고 Delay 초 후에 재생이 시작됩니다.<br/>* Delay가 0보다 작으면 이전 애니메이션이 끝나기 Delay 초 전에 재생이 시작됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Loop</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">반복 재생 여부입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">MixDuration</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션이 전환될 때 이전 애니메이션과 섞이는 시간입니다. 시간은 초 단위입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">TimeScale</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션 재생 속도입니다. 기본값은 1입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">TrackIndex</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">애니메이션을 재생할 트랙 번호입니다. </td> </tr> </tbody> </table>

# Constructors
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="font-weight:bold">SkeletonAnimationClip</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">지정한 값으로 SkeletonAnimationClip을 초기화합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1342 -->
