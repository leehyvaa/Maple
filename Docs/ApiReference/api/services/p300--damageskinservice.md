---
id: 300
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/DamageSkinService"
content_sha256: 753b6225896a848277cac47e94583ac6423e772cd0afce7bcc01e1f2ba5e216a
info_sha256: d3e1ccf80b5ef948337ea2064543f25cff0292b1fdf242fb48b8729449b598f6
member_rows: 9
html_tables: 9
type_badges: ["Abstract"]
full_official_content: true
---

# DamageSkinService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `DamageSkinService`
- 분류: `Services / DamageSkinService`
- 페이지 ID: `300`
- 멤버 행: `9`
- 원문 HTML 표: `9`
- 타입 배지: `Abstract`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 9
- 배지: `ClientOnly` 1

## 소스

[원본 API JSON](../../_source/api/p300.json) · [원본 content](../../_source/pages/p300.md) · [원본 info](../../_source/info/p300.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/DamageSkinService)

## 멤버 빠른 찾기

<a id="member-void-play-entity-targetentity-string-skinid-float-delayperattack-table-any-damag-0001-a6e3280a"></a>
### `void Play(Entity targetEntity, string skinId, float delayPerAttack, table<any> damages, DamageSkinTweenType tweenType, boolean bCritical, Vector2 offset = Vector2(0, 0), Vector2 scale = Vector2(0, 0), float playRate = 1, float alpha = 1, LitMode litMode = LitMode.Default)`
- 종류: `Methods`
- 배지: 없음
- 설명: 대미지 스킨을 재생합니다. scale을 (0, 0)을 지정하거나 생략하면 (1, 1)로 사용됩니다. damages에 들어갈 타입은 integer, DamageSkinTextType입니다. DamageSkinTextType은 지정한 크리티컬 여부가 반영되지 않습니다. playRate가 0보다 작거나 같을 경우 1로 대체됩니다 대미지 스킨 재생 함수에 LitMode를 설정할 수 있습니다. 기본값은 LitMode.Default 입니다.

<a id="member-void-play-entity-targetentity-string-skinid-float-delayperattack-table-any-damag-0002-9c29b1ca"></a>
### `void Play(Entity targetEntity, string skinId, float delayPerAttack, table<any> damages, DamageSkinTweenType tweenType, table<boolean> criticals, Vector2 offset = Vector2(0, 0), Vector2 scale = Vector2(0, 0), float playRate = 1, float alpha = 1, LitMode litMode = LitMode.Default)`
- 종류: `Methods`
- 배지: 없음
- 설명: 대미지 스킨을 크리티컬 여부에 맞춰 재생합니다. scale을 (0, 0)을 지정하거나 생략하면 (1, 1)로 사용됩니다. damages 테이블과 criticals 테이블은 반드시 길이가 같아야 합니다. damages에 들어갈 타입은 integer, DamageSkinTextType입니다. DamageSkinTextType은 지정한 크리티컬 여부가 반영되지 않습니다. playRate가 0보다 작거나 같을 경우 1로 대체됩니다. 대미지 스킨 재생 함수에 LitMode를 설정할 수 있습니다. 기본값은 LitMode.Default 입니다.

<a id="member-void-playtextdamage-entity-targetentity-string-skinid-damageskintexttype-texttyp-0003-272003b5"></a>
### `void PlayTextDamage(Entity targetEntity, string skinId, DamageSkinTextType textType, DamageSkinTweenType tweenType, Vector2 offset = Vector2(0, 0), Vector2 scale = Vector2(0, 0), float playRate = 1, float alpha = 1, LitMode litMode = LitMode.Default)`
- 종류: `Methods`
- 배지: 없음
- 설명: DamageSkinTextType에 맞는 대미지 스킨이 출력됩니다. scale을 (0, 0)을 지정하거나 생략하면 (1, 1)로 사용됩니다. playRate가 0보다 작거나 같을 경우 1로 대체됩니다. 대미지 스킨 재생 함수에 LitMode를 설정할 수 있습니다. 기본값은 LitMode.Default 입니다.

<a id="member-void-preloadasync-string-skinid-func-boolean-completecallback-0004-6e445f9d"></a>
### `void PreloadAsync(string skinId, func<boolean> completeCallback)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: skinId에 맞는 대미지 스킨을 미리 불러옵니다. 이 함수는 비동기로 실행되며 completeCallback을 통해 작업 완료를 통지받을 수 있습니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0005-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0006-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0007-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0008-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0009-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=300 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/641a29bf543a7135-Abstract.svg" alt="Abstract" title="Component 생성이 불가능한 추상화된 API를 의미합니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

대미지 스킨 관련 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Play</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">skinId</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">delayPerAttack</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;any&gt;</a></span></span> <span style="font-weight:normal">damages</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p858--damageskintweentype.md>DamageSkinTweenType</a></span></span> <span style="font-weight:normal">tweenType</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">bCritical</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">offset</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">scale</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">playRate</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">alpha</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1352--litmode.md>LitMode</a></span></span> <span style="font-weight:normal">litMode</span> = <span style="font-weight:normal">LitMode.Default</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대미지 스킨을 재생합니다. scale을 (0, 0)을 지정하거나 생략하면 (1, 1)로 사용됩니다.  damages에 들어갈 타입은 integer, DamageSkinTextType입니다. DamageSkinTextType은 지정한 크리티컬 여부가 반영되지 않습니다. playRate가 0보다 작거나 같을 경우 1로 대체됩니다 대미지 스킨 재생 함수에 LitMode를 설정할 수 있습니다. 기본값은 LitMode.Default 입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">Play</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">skinId</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">delayPerAttack</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;any&gt;</a></span></span> <span style="font-weight:normal">damages</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p858--damageskintweentype.md>DamageSkinTweenType</a></span></span> <span style="font-weight:normal">tweenType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;boolean&gt;</a></span></span> <span style="font-weight:normal">criticals</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">offset</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">scale</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">playRate</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">alpha</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1352--litmode.md>LitMode</a></span></span> <span style="font-weight:normal">litMode</span> = <span style="font-weight:normal">LitMode.Default</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대미지 스킨을 크리티컬 여부에 맞춰 재생합니다. scale을 (0, 0)을 지정하거나 생략하면 (1, 1)로 사용됩니다. damages 테이블과 criticals 테이블은 반드시 길이가 같아야 합니다. damages에 들어갈 타입은 integer, DamageSkinTextType입니다. DamageSkinTextType은 지정한 크리티컬 여부가 반영되지 않습니다. playRate가 0보다 작거나 같을 경우 1로 대체됩니다. 대미지 스킨 재생 함수에 LitMode를 설정할 수 있습니다. 기본값은 LitMode.Default 입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PlayTextDamage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">targetEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">skinId</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p857--damageskintexttype.md>DamageSkinTextType</a></span></span> <span style="font-weight:normal">textType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p858--damageskintweentype.md>DamageSkinTweenType</a></span></span> <span style="font-weight:normal">tweenType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">offset</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">scale</span> = <span style="font-weight:normal">Vector2(0, 0)</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">playRate</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">alpha</span> = <span style="font-weight:normal">1</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1352--litmode.md>LitMode</a></span></span> <span style="font-weight:normal">litMode</span> = <span style="font-weight:normal">LitMode.Default</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">DamageSkinTextType에 맞는 대미지 스킨이 출력됩니다. scale을 (0, 0)을 지정하거나 생략하면 (1, 1)로 사용됩니다. playRate가 0보다 작거나 같을 경우 1로 대체됩니다. 대미지 스킨 재생 함수에 LitMode를 설정할 수 있습니다. 기본값은 LitMode.Default 입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">PreloadAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">skinId</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;boolean&gt;</span></span> <span style="font-weight:normal">completeCallback</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">skinId에 맞는 대미지 스킨을 미리 불러옵니다. 이 함수는 비동기로 실행되며 completeCallback을 통해 작업 완료를 통지받을 수 있습니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples

```lua
Event Handler:
[self]
HandleTriggerEnterEvent (TriggerEnterEvent event)
{
	--------------- Native Event Sender Info ----------------
	-- Sender: TriggerComponent
	-- Space: Server, Client
	---------------------------------------------------------
	
	-- Parameters
	local TriggerBodyEntity = event.TriggerBodyEntity
	---------------------------------------------------------
	_DamageSkinService:Play(TriggerBodyEntity, "000000", 0.05, {1, 2, 3}, DamageSkinTweenType.Default, false)
}
```


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=300 -->
