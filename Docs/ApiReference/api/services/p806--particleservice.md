---
id: 806
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ParticleService"
content_sha256: ace512bbb2030f0ecfc823a930b480cc28c8096186dcecd2a8d5f7b45f4dac32
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 12
html_tables: 12
type_badges: []
full_official_content: true
---

# ParticleService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ParticleService`
- 분류: `Services / ParticleService`
- 페이지 ID: `806`
- 멤버 행: `12`
- 원문 HTML 표: `12`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 12

## 소스

[원본 API JSON](../../_source/api/p806.json) · [원본 content](../../_source/pages/p806.md) · [원본 info](../../_source/info/p806.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ParticleService)

## 멤버 빠른 찾기

<a id="member-integer-playareaparticle-areaparticletype-particletype-vector2-areasize-entity-i-0001-f7073062"></a>
### `integer PlayAreaParticle(AreaParticleType particleType, Vector2 areaSize, Entity instigator, Vector3 position, float zRotation, Vector3 scale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 맵의 고정된 위치에 AreaParticle을 재생하고 이펙트를 제거하기 위한 일련번호를 반환합니다. areaSize 값으로 생성 범위를 지정합니다. 생성 실패 시 0을 반환합니다.

<a id="member-integer-playareaparticleattached-areaparticletype-particletype-vector2-areasize--0002-ac2fa773"></a>
### `integer PlayAreaParticleAttached(AreaParticleType particleType, Vector2 areaSize, Entity parentEntity, Vector3 localPosition, float localZRotation, Vector3 localScale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: parentEntity에 부착된 AreaParticle을 재생하고 파티클를 제거하기 위한 일련번호를 반환합니다. areaSize 값으로 생성 범위를 지정합니다. 생성 실패 시 0을 반환합니다.

<a id="member-integer-playbasicparticle-basicparticletype-particletype-entity-instigator-vecto-0003-2ecccade"></a>
### `integer PlayBasicParticle(BasicParticleType particleType, Entity instigator, Vector3 position, float zRotation, Vector3 scale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 맵의 고정된 위치에 BasicParticle을 재생하고 이펙트를 제거하기 위한 일련번호를 반환합니다. 생성 실패 시 0을 반환합니다.

<a id="member-integer-playbasicparticleattached-basicparticletype-particletype-entity-parenten-0004-ca634c4c"></a>
### `integer PlayBasicParticleAttached(BasicParticleType particleType, Entity parentEntity, Vector3 localPosition, float localZRotation, Vector3 localScale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: parentEntity에 부착된 BasicParticle을 재생하고 파티클를 제거하기 위한 일련번호를 반환합니다. 생성 실패 시 0을 반환합니다.

<a id="member-integer-playspriteparticle-spriteparticletype-particletype-string-spriteruid-ent-0005-28279c90"></a>
### `integer PlaySpriteParticle(SpriteParticleType particleType, string spriteRUID, Entity instigator, Vector3 position, float zRotation, Vector3 scale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: 현재 맵의 고정된 위치에 SpriteParticle을 재생하고 이펙트를 제거하기 위한 일련번호를 반환합니다. spriteRUID 값으로 파티클의 스프라이트를 지정합니다. 생성 실패 시 0을 반환합니다.

<a id="member-integer-playspriteparticleattached-spriteparticletype-particletype-string-sprite-0006-387ca1f6"></a>
### `integer PlaySpriteParticleAttached(SpriteParticleType particleType, string spriteRUID, Entity parentEntity, Vector3 localPosition, float localZRotation, Vector3 localScale, boolean isLoop = false, Dictionary<string, any> options = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: parentEntity에 부착된 SpriteParticle을 재생하고 파티클를 제거하기 위한 일련번호를 반환합니다. spriteRUID 값으로 파티클의 스프라이트를 지정합니다. 생성 실패 시 0을 반환합니다.

<a id="member-void-removeparticle-integer-serial-0007-2126fd76"></a>
### `void RemoveParticle(integer serial)`
- 종류: `Methods`
- 배지: 없음
- 설명: 파티클 재생 시 얻은 일련번호로 해당 이펙트를 제거합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0008-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0009-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0010-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0011-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0012-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=806 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

파티클을 소환하는 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlayAreaParticle</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p843--areaparticletype.md>AreaParticleType</a></span></span> <span style="font-weight:normal">particleType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">areaSize</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">instigator</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">zRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">scale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 맵의 고정된 위치에 AreaParticle을 재생하고 이펙트를 제거하기 위한 일련번호를 반환합니다. areaSize 값으로 생성 범위를 지정합니다.  생성 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlayAreaParticleAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p843--areaparticletype.md>AreaParticleType</a></span></span> <span style="font-weight:normal">particleType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">areaSize</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parentEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">localZRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localScale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">parentEntity에 부착된 AreaParticle을 재생하고 파티클를 제거하기 위한 일련번호를 반환합니다. areaSize 값으로 생성 범위를 지정합니다. 생성 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlayBasicParticle</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p848--basicparticletype.md>BasicParticleType</a></span></span> <span style="font-weight:normal">particleType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">instigator</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">zRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">scale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 맵의 고정된 위치에 BasicParticle을 재생하고 이펙트를 제거하기 위한 일련번호를 반환합니다. 생성 실패 시 0을 반환합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlayBasicParticleAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p848--basicparticletype.md>BasicParticleType</a></span></span> <span style="font-weight:normal">particleType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parentEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">localZRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localScale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">parentEntity에 부착된 BasicParticle을 재생하고 파티클를 제거하기 위한 일련번호를 반환합니다. 생성 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlaySpriteParticle</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p898--spriteparticletype.md>SpriteParticleType</a></span></span> <span style="font-weight:normal">particleType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">spriteRUID</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">instigator</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">zRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">scale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 맵의 고정된 위치에 SpriteParticle을 재생하고 이펙트를 제거하기 위한 일련번호를 반환합니다. spriteRUID 값으로 파티클의 스프라이트를 지정합니다. 생성 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">PlaySpriteParticleAttached</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p898--spriteparticletype.md>SpriteParticleType</a></span></span> <span style="font-weight:normal">particleType</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">spriteRUID</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">parentEntity</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localPosition</span>, <span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">localZRotation</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span></span> <span style="font-weight:normal">localScale</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">isLoop</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1011--dictionary-2.md>Dictionary&lt;string, any&gt;</a></span></span> <span style="font-weight:normal">options</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">parentEntity에 부착된 SpriteParticle을 재생하고 파티클를 제거하기 위한 일련번호를 반환합니다. spriteRUID 값으로 파티클의 스프라이트를 지정합니다. 생성 실패 시 0을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">RemoveParticle</span>(<span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:normal">serial</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">파티클 재생 시 얻은 일련번호로 해당 이펙트를 제거합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples
플레이어의 더블 점프 및 스킬 이펙트 효과를 파티클로 구현하는 예제입니다.

```lua
Property :
[None]
number ParticleSerial = 0
   
Event Handler:
[service: InputService]
HandleKeyDownEvent (KeyDownEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	if key == KeyboardKey.Space or key == KeyboardKey.LeftAlt then
		if not self.Entity.RigidbodyComponent:IsOnGround() then
		local lookDirectionX = self.Entity.PlayerControllerComponent.LookDirectionX
		self.Entity.RigidbodyComponent:SetForce(Vector2(lookDirectionX * 5, 3))
		                 
		local options = {
			["SortingLayer"] = self.Entity.AvatarRendererComponent.SortingLayer,
			["Color"] = Color(0.25,0.5,0.5,0.8)
		}
		local pos = self.Entity.TransformComponent.Position
		         
		_ParticleService:PlayBasicParticle(BasicParticleType.PillarBurst, self.Entity, pos, 90 * lookDirectionX, Vector3.one, false, options)
		end
	elseif key == KeyboardKey.Q then
		self.ParticleSerial = _ParticleService:PlaySpriteParticleAttached(SpriteParticleType.StreamSharp, "000000", self.Entity, Vector3.zero, 0, Vector3.one, true)
	end
}
  
[service: InputService]
HandleKeyUpEvent (KeyUpEvent event)
{
	-- Parameters
	local key = event.key
	--------------------------------------------------------
	if key == KeyboardKey.Q then
		_ParticleService:RemoveParticle(self.ParticleSerial)
		     
		local pos = self.Entity.TransformComponent.Position
		local options = {
			["SortingLayer"] = self.Entity.AvatarRendererComponent.SortingLayer,
			["Color"] = Color(0.25,0.5,0.5,0.8),
			["ParticleSize"] = 3,
			["ParticleCount"] = 2
		}
		     
		_ParticleService:PlaySpriteParticle(SpriteParticleType.BurstNova, "000000", self.Entity, pos, 0, Vector3.one, false, options)
	end
	}
```

# SeeAlso
* <span style="color:#3167ad"><a href=../components/p769--areaparticlecomponent.md>AreaParticleComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p350--avatarrenderercomponent.md>AvatarRendererComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p770--baseparticlecomponent.md>BaseParticleComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p771--basicparticlecomponent.md>BasicParticleComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p383--playercontrollercomponent.md>PlayerControllerComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p378--rigidbodycomponent.md>RigidbodyComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p782--spriteparticlecomponent.md>SpriteParticleComponent</a></span>
* <span style="color:#3167ad"><a href=../components/p463--transformcomponent.md>TransformComponent</a></span>
* <span style="color:#3167ad"><a href=../enums/p875--keyboardkey.md>KeyboardKey</a></span>
* <span style="color:#3167ad"><a href=../events/p440--keydownevent.md>KeyDownEvent</a></span>
* <span style="color:#3167ad"><a href=../misc/p1014--color.md>Color</a></span>
* <span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span>
* <span style="color:#3167ad"><a href=../misc/p1021--vector3.md>Vector3</a></span>
* <span style="color:#3167ad"><a href=p306--inputservice.md>InputService</a></span>
* [파티클 사용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p1036.md)
* [파티클 활용하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p764.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=806 -->
