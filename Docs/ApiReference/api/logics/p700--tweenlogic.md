---
id: 700
category: "Logics"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Logics/TweenLogic"
content_sha256: cd341d81ecff800e8a293ac3b058d3751840b436d92eccf94485d3351f703ad9
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 20
html_tables: 20
type_badges: []
full_official_content: true
---

# TweenLogic

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `TweenLogic`
- 분류: `Logics / TweenLogic`
- 페이지 ID: `700`
- 멤버 행: `20`
- 원문 HTML 표: `20`
- 상속 출처: `Logic`
- 섹션별 멤버: `Methods` 20

## 소스

[원본 API JSON](../../_source/api/p700.json) · [원본 content](../../_source/pages/p700.md) · [원본 info](../../_source/info/p700.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Logics/TweenLogic)

## 멤버 빠른 찾기

<a id="member-float-ease-float-startvalue-float-endvalue-float-duration-easetype-type-float-tw-0001-7011b874"></a>
### `float Ease(float startValue, float endValue, float duration, EaseType type, float tweenTime)`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 끝값 사이의 보간을 수행합니다. tweenTime을 duration으로 나눈 값으로 보간을 수행합니다. duration이 0인 경우 endValue를 반환하며, tweenTime이 0보다 작거나 duration보다 큰 경우 예상치 못한 값이 반환될 수 있습니다.

<a id="member-tweener-makenativetween-float-startvalue-float-endvalue-float-duration-easetype--0002-7d5310b9"></a>
### `Tweener MakeNativeTween(float startValue, float endValue, float duration, EaseType type, Component targetComponent, string methodName)`
- 종류: `Methods`
- 배지: 없음
- 설명: 네이티브 컴포넌트의 메소드를 자동으로 호출하여 시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다. targetComponent에는 네이티브 컴포넌트만 지정할 수 있습니다. methodName에는 해당 컴포넌트에 있는 메소드 중 타입이 void이고, float 하나를 매개 변수로 받는 메소드를 지정해야 합니다. MakeTween()을 사용하는 것보다 성능이 뛰어납니다.

<a id="member-tweener-maketween-float-startvalue-float-endvalue-float-duration-easetype-type-f-0003-acbf9698"></a>
### `Tweener MakeTween(float startValue, float endValue, float duration, EaseType type, func<float> tweenFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다.

<a id="member-tweener-maketween-vector2-startvalue-vector2-endvalue-float-duration-easetype-ty-0004-f49ec0ef"></a>
### `Tweener MakeTween(Vector2 startValue, Vector2 endValue, float duration, EaseType type, func<Vector2> tweenFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다.

<a id="member-tweener-maketween-vector3-startvalue-vector3-endvalue-float-duration-easetype-ty-0005-2c1e62f1"></a>
### `Tweener MakeTween(Vector3 startValue, Vector3 endValue, float duration, EaseType type, func<Vector3> tweenFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다.

<a id="member-tweener-moveoffset-entity-entity-vector2-offset-float-duration-easetype-type-0006-4ff7bb8a"></a>
### `Tweener MoveOffset(Entity entity, Vector2 offset, float duration, EaseType type)`
- 종류: `Methods`
- 배지: 없음
- 설명: entity를 현재 위치 기준으로 offset만큼 이동시키는 Tweener를 생성하고 재생합니다.

<a id="member-tweener-moveto-entity-entity-vector2-destination-float-duration-easetype-type-0007-253ecded"></a>
### `Tweener MoveTo(Entity entity, Vector2 destination, float duration, EaseType type)`
- 종류: `Methods`
- 배지: 없음
- 설명: entity를 목적지까지 이동시키는 Tweener를 생성하고 재생합니다.

<a id="member-tweener-playtween-float-startvalue-float-endvalue-float-duration-easetype-type-f-0008-bb715af0"></a>
### `Tweener PlayTween(float startValue, float endValue, float duration, EaseType type, func<float> tweenFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 끝값 사이의 보간을 수행하는 Tweener를 만들고 재생합니다. Tweener는 수행하는 동안 보간된 값을 매개 변수로 하여 tweenFunction을 호출합니다.

<a id="member-tweener-playtween-vector2-startvalue-vector2-endvalue-float-duration-easetype-ty-0009-b406e3f6"></a>
### `Tweener PlayTween(Vector2 startValue, Vector2 endValue, float duration, EaseType type, func<Vector2> tweenFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 끝값 사이의 보간을 수행하는 Tweener를 만들고 재생합니다. Tweener는 수행하는 동안 보간된 값을 매개 변수로 하여 tweenFunction을 호출합니다.

<a id="member-tweener-playtween-vector3-startvalue-vector3-endvalue-float-duration-easetype-ty-0010-ab27bc92"></a>
### `Tweener PlayTween(Vector3 startValue, Vector3 endValue, float duration, EaseType type, func<Vector3> tweenFunction)`
- 종류: `Methods`
- 배지: 없음
- 설명: 시작값과 끝값 사이의 보간을 수행하는 Tweener를 만들고 재생합니다. Tweener는 수행하는 동안 보간된 값을 매개 변수로 하여 tweenFunction을 호출합니다.

<a id="member-tweener-rotatearoundoffset-entity-entity-float-angle-vector2-offset-boolean-look-0011-227a6f19"></a>
### `Tweener RotateAroundOffset(Entity entity, float angle, Vector2 offset, boolean lookOffset, float duration, EaseType type)`
- 종류: `Methods`
- 배지: 없음
- 설명: entity를 offset을 축으로 angle만큼 반시계 방향으로 회전시키는 Tweener를 생성하고 재생합니다.

<a id="member-tweener-rotateto-entity-entity-float-angle-float-duration-easetype-type-0012-40ca2f20"></a>
### `Tweener RotateTo(Entity entity, float angle, float duration, EaseType type)`
- 종류: `Methods`
- 배지: 없음
- 설명: entity를 angle만큼 반시계 방향으로 회전시키는 Tweener를 생성하고 재생합니다.

<a id="member-tweener-scaleto-entity-entity-vector2-targetscale-float-duration-easetype-type-0013-8d0450d7"></a>
### `Tweener ScaleTo(Entity entity, Vector2 targetScale, float duration, EaseType type)`
- 종류: `Methods`
- 배지: 없음
- 설명: entity를 targetScale만큼 확대 혹은 축소하는 Tweener를 생성하고 재생합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0014-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0015-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0016-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0017-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-boolean-isclient-0018-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0019-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-void-sendevent-eventtype-sendevent-0020-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Logic`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=700 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

Tween 관련 기능들을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">Ease</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">tweenTime</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 끝값 사이의 보간을 수행합니다. tweenTime을 duration으로 나눈 값으로 보간을 수행합니다. duration이 0인 경우 endValue를 반환하며, tweenTime이 0보다 작거나 duration보다 큰 경우 예상치 못한 값이 반환될 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">MakeNativeTween</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../components/p342--component.md>Component</a></span></span> <span style="font-weight:normal">targetComponent</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">methodName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">네이티브 컴포넌트의 메소드를 자동으로 호출하여 시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다. targetComponent에는 네이티브 컴포넌트만 지정할 수 있습니다. methodName에는 해당 컴포넌트에 있는 메소드 중 타입이 void이고, float 하나를 매개 변수로 받는 메소드를 지정해야 합니다. MakeTween()을 사용하는 것보다 성능이 뛰어납니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">MakeTween</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;float&gt;</span></span> <span style="font-weight:normal">tweenFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">MakeTween</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Vector2&gt;</span></span> <span style="font-weight:normal">tweenFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">MakeTween</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Vector3&gt;</span></span> <span style="font-weight:normal">tweenFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 끝값 사이의 보간을 수행하는 Tweener 객체를 만듭니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">MoveOffset</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">offset</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">entity를 현재 위치 기준으로 offset만큼 이동시키는 Tweener를 생성하고 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">MoveTo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">destination</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">entity를 목적지까지 이동시키는 Tweener를 생성하고 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">PlayTween</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;float&gt;</span></span> <span style="font-weight:normal">tweenFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 끝값 사이의 보간을 수행하는 Tweener를 만들고 재생합니다. Tweener는 수행하는 동안 보간된 값을 매개 변수로 하여 tweenFunction을 호출합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">PlayTween</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Vector2&gt;</span></span> <span style="font-weight:normal">tweenFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 끝값 사이의 보간을 수행하는 Tweener를 만들고 재생합니다. Tweener는 수행하는 동안 보간된 값을 매개 변수로 하여 tweenFunction을 호출합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">PlayTween</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">startValue</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">endValue</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;Vector3&gt;</span></span> <span style="font-weight:normal">tweenFunction</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">시작값과 끝값 사이의 보간을 수행하는 Tweener를 만들고 재생합니다. Tweener는 수행하는 동안 보간된 값을 매개 변수로 하여 tweenFunction을 호출합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">RotateAroundOffset</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">angle</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">offset</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">lookOffset</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">entity를 offset을 축으로 angle만큼 반시계 방향으로 회전시키는 Tweener를 생성하고 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">RotateTo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">angle</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">entity를 angle만큼 반시계 방향으로 회전시키는 Tweener를 생성하고 재생합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p714--tweener.md>Tweener</a></span></span> <span style="font-weight:bold">ScaleTo</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">entity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">targetScale</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">duration</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span></span> <span style="font-weight:normal">type</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">entity를 targetScale만큼 확대 혹은 축소하는 Tweener를 생성하고 재생합니다. </td> </tr> </tbody> </table>

##### inherited from Logic:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

#### MoveOffset
`MoveOffset()` 함수를 활용해 움직임을 구현하는 예제입니다.

```lua
Method:
[server only]
void OnBeginPlay ()
{
	_TweenLogic:MoveOffset(self.Entity, Vector2(6,0), 6, EaseType.QuartEaseIn)
}
```

#### PlayTween
`PlayTween()` 함수를 활용해 움직임을 구현하는 예제입니다.

```lua
Method:
[server only]
void OnBeginPlay ()
{
	local originalPosition = self.Entity.TransformComponent.Position
	local tweenCallback = function (tweenValue)
		self.Entity.TransformComponent.Position = originalPosition + tweenValue:ToVector3()
	end
	_TweenLogic:PlayTween(Vector2(0,0), Vector2(6,0), 6, EaseType.QuartEaseIn, tweenCallback)
}
```

#### Ease
`Ease()` 함수를 활용해 움직임을 구현하는 예제입니다.

```lua
Method:
[server only]
OnBeginPlay ()
{
	self._T.originalPosition = self.Entity.TransformComponent.Position
	self._T.elapsedTime = 0
	self._T.tweenDuration = 6
	self._T.isTweening = true
}
	
[server only]
void OnUpdate (number delta)
{
	if not self._T.isTweening then
		return
	end
	
	self._T.elapsedTime = self._T.elapsedTime + delta
	if self._T.elapsedTime > self._T.tweenDuration then
		self._T.elapsedTime = self._T.tweenDuration
		self._T.isTweening = false
	end
	
	local vectorX = _TweenLogic:Ease(0, 6, self._T.tweenDuration, EaseType.QuartEaseIn, self._T.elapsedTime)
	self.Entity.TransformComponent.Position = self._T.originalPosition + Vector3(vectorX, 0, 0)
}
```

#### MakeNativeTween()
`MakeNativeTween()` 함수를 활용해 `SpriteRendererComponent`의 `SetAlpha()` 함수를 사용하는 예제입니다.

```lua
local tweener = _TweenLogic:MakeNativeTween(1, 0, 3, EaseType.Linear, self.Entity.SpriteRendererComponent, "SetAlpha")
tweener:Play()
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p860--easetype.md>EaseType</a></span>
* [TweenLogic을 활용해 엔티티 제어하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p746.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=700 -->
