---
id: 714
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Tweener"
content_sha256: 7066e6e6106685e249fbf6454da9803a7c4ffd9d329c98a7a337afb0d1f0896f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 23
html_tables: 23
type_badges: []
full_official_content: true
---

# Tweener

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `Tweener`
- 분류: `Misc / Tweener`
- 페이지 ID: `714`
- 멤버 행: `23`
- 원문 HTML 표: `23`
- 섹션별 멤버: `Properties` 8, `Methods` 15
- 배지: `ReadOnly` 3, `Deprecated` 5

## 소스

[원본 API JSON](../../_source/api/p714.json) · [원본 content](../../_source/pages/p714.md) · [원본 info](../../_source/info/p714.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/Tweener)

## 멤버 빠른 찾기

<a id="member-boolean-autodestroy-0001-e3c13c19"></a>
### `boolean AutoDestroy`
- 종류: `Properties`
- 배지: 없음
- 설명: 트윈이 완료된 후 자동 파괴 여부를 설정합니다.

<a id="member-int32-currentloopcount-0002-ffad8055"></a>
### `int32 CurrentLoopCount`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 트윈에 설정된 반복 재생 횟수 중 몇 번째 재생인지를 나타냅니다. 첫 번째 재생 시 값은 1입니다.

<a id="member-float-delay-0003-df05bd99"></a>
### `float Delay`
- 종류: `Properties`
- 배지: 없음
- 설명: 트윈의 총 재생 시간에서 재생 지연 시간을 설정합니다.길이가 5초인 Tweener에 Delay를 2초로 설정하면 3초 동안만 Tween을 재생합니다.

<a id="member-easetype-easetype-0004-fc691956"></a>
### `EaseType EaseType`
- 종류: `Properties`
- 배지: 없음
- 설명: 현재 Tweener의 운동 타입을 설정합니다.

<a id="member-boolean-isplaying-0005-4c9c961e"></a>
### `boolean IsPlaying`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 Tweener가 재생 중인지 여부를 확인합니다.

<a id="member-int32-loopcount-0006-3821017b"></a>
### `int32 LoopCount`
- 종류: `Properties`
- 배지: 없음
- 설명: 트윈의 반복 재생 횟수를 정의합니다. -1인 경우 무한히 반복합니다.

<a id="member-tweenlooptype-looptype-0007-c5316647"></a>
### `TweenLoopType LoopType`
- 종류: `Properties`
- 배지: 없음
- 설명: 현재 Tweener의 반복 타입을 설정합니다.Restart: 트윈의 순차 재생만 반복합니다.PingPong: 트윈의 순차 재생과 역 재생을 반복합니다.

<a id="member-float-progressrate-0008-a9b909fb"></a>
### `float ProgressRate`
- 종류: `Properties`
- 배지: `ReadOnly`
- 설명: 현재 트윈의 재생 진행 상태를 나타냅니다. 0이 재생 시작이며 1이 재생 완료 상태를 의미합니다.

<a id="member-void-complete-0009-326dc4b7"></a>
### `void Complete()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 즉시 완료합니다.

<a id="member-void-destroy-0010-c898d84c"></a>
### `void Destroy()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 파괴합니다.

<a id="member-void-pause-0011-bcc3f444"></a>
### `void Pause()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 일시정지합니다.

<a id="member-void-play-0012-7bbb9c2e"></a>
### `void Play()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 재생합니다.

<a id="member-void-restart-0013-0a07d844"></a>
### `void Restart()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 처음부터 재시작합니다.

<a id="member-void-resume-0014-cb48a611"></a>
### `void Resume()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 재개합니다. 트윈이 시작하지 않았다면 Start()와 동일하게 작동합니다.

<a id="member-void-reverse-0015-ce15cdfe"></a>
### `void Reverse()`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 종료값을 맞바꿉니다.

<a id="member-void-rewind-0016-bcc1f6ef"></a>
### `void Rewind()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 초기 상태로 되돌립니다.

<a id="member-void-setautodestroy-boolean-autodestroy-0017-86333aa6"></a>
### `void SetAutoDestroy(boolean autoDestroy)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. AutoDestroy 프로퍼티를 사용하세요.

<a id="member-void-setdelay-float-seconds-0018-4800f897"></a>
### `void SetDelay(float seconds)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. Delay 프로퍼티를 사용하세요.

<a id="member-void-seteasetype-easetype-type-0019-30ca539e"></a>
### `void SetEaseType(EaseType type)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. EaseType 프로퍼티를 사용하세요.

<a id="member-void-setloopcount-int32-loopcount-0020-ffbb6646"></a>
### `void SetLoopCount(int32 loopCount)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. LoopCount 프로퍼티를 사용하세요.

<a id="member-void-setlooptype-tweenlooptype-type-0021-eba2e5a4"></a>
### `void SetLoopType(TweenLoopType type)`
- 종류: `Methods`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 함수입니다. LoopType 프로퍼티를 사용하세요.

<a id="member-void-setonendcallback-func-callback-0022-be79773d"></a>
### `void SetOnEndCallback(func callback)`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈이 완료된 후 호출될 콜백 함수를 설정합니다.

<a id="member-void-stop-0023-48a585dc"></a>
### `void Stop()`
- 종류: `Methods`
- 배지: 없음
- 설명: 트윈을 중지합니다.

<!-- OFFICIAL_CONTENT_START postId=714 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

트윈 동작을 나타냅니다.
# Properties
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">AutoDestroy</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈이 완료된 후 자동 파괴 여부를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">CurrentLoopCount</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈에 설정된 반복 재생 횟수 중 몇 번째 재생인지를 나타냅니다. 첫 번째 재생 시 값은 1입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">Delay</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈의 총 재생 시간에서 재생 지연 시간을 설정합니다.<br/>길이가 5초인 Tweener에 Delay를 2초로 설정하면 3초 동안만 Tween을 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span> <span style="font-weight:bold">EaseType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 Tweener의 운동 타입을 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">IsPlaying</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 Tweener가 재생 중인지 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">int32</span> <span style="font-weight:bold">LoopCount</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈의 반복 재생 횟수를 정의합니다. -1인 경우 무한히 반복합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../enums/p903--tweenlooptype.md>TweenLoopType</a></span> <span style="font-weight:bold">LoopType</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 Tweener의 반복 타입을 설정합니다.<br/>Restart: 트윈의 순차 재생만 반복합니다.<br/>PingPong: 트윈의 순차 재생과 역 재생을 반복합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">float</span> <span style="font-weight:bold">ProgressRate</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 트윈의 재생 진행 상태를 나타냅니다. 0이 재생 시작이며 1이 재생 완료 상태를 의미합니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Complete</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 즉시 완료합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Destroy</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 파괴합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Pause</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 일시정지합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Play</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Restart</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 처음부터 재시작합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Resume</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 재개합니다. 트윈이 시작하지 않았다면 Start()와 동일하게 작동합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Reverse</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 종료값을 맞바꿉니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Rewind</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 초기 상태로 되돌립니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetAutoDestroy</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">autoDestroy</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. AutoDestroy 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetDelay</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">seconds</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. Delay 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetEaseType</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. EaseType 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetLoopCount</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">loopCount</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. LoopCount 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetLoopType</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p903--tweenlooptype.md>TweenLoopType</a></span></span> <span style="font-weight:normal">type</span>) <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 함수입니다. LoopType 프로퍼티를 사용하세요. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetOnEndCallback</span>(<span style="color:#3167ad"><span style="color:#3167ad">func</span></span> <span style="font-weight:normal">callback</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈이 완료된 후 호출될 콜백 함수를 설정합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Stop</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">트윈을 중지합니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=714 -->
