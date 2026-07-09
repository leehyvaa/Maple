---
id: 340
category: "Components"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/AttackComponent"
content_sha256: 96d78cdee6d66b9a122ac4272d25f9b6e3d46fc38a2b513fd8b0657c81e8f39f
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 16
html_tables: 16
type_badges: []
full_official_content: true
---

# AttackComponent

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `AttackComponent`
- 분류: `Components / AttackComponent`
- 페이지 ID: `340`
- 멤버 행: `16`
- 원문 HTML 표: `16`
- 상속 출처: `Component`
- 섹션별 멤버: `Properties` 3, `Methods` 12, `Events` 1
- 배지: `Sync` 1, `ReadOnly` 2, `HideFromInspector` 1, `ScriptOverridable` 6

## 소스

[원본 API JSON](../../_source/api/p340.json) · [원본 content](../../_source/pages/p340.md) · [원본 info](../../_source/info/p340.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Components/AttackComponent)

## 멤버 빠른 찾기

<a id="member-boolean-enable-0001-7f254d42"></a>
### `boolean Enable`
- 종류: `Properties` · 상속: `Component`
- 배지: `Sync`
- 설명: 컴포넌트 활성화 여부를 확인합니다.

<a id="member-boolean-enableinhierarchy-0002-b7b4cf30"></a>
### `boolean EnableInHierarchy`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다.

<a id="member-entity-entity-0003-45466671"></a>
### `Entity Entity`
- 종류: `Properties` · 상속: `Component`
- 배지: `ReadOnly`
- 설명: 이 컴포넌트를 소유한 엔티티입니다.

<a id="member-table-component-attack-shape-shape-string-attackinfo-collisiongroup-collisiongro-0004-a109078c"></a>
### `table<Component> Attack(Shape shape, string attackInfo, CollisionGroup collisionGroup = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: shape 영역 안에 있는 HitComponent의 OnHit(Entity, Integer, boolean, string, int32) 함수를 호출하고 HitEvent를 발생시킵니다. 공격 대상으로 판정된 HitComponent를 모두 반환합니다.attackInfo는 사용자 정의 데이터로 공격을 직접 구현할 때 크리에이터가 원하는 용도에 맞게 활용할 수있습니다. 활용 시 함수를 재정의해야 합니다.

<a id="member-table-component-attack-vector2-size-vector2-offset-string-attackinfo-collisiongr-0005-5234eee3"></a>
### `table<Component> Attack(Vector2 size, Vector2 offset, string attackInfo, CollisionGroup collisionGroup = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: 사각형 영역을 지정할 수 있는 Attack 함수입니다. size는 사각형의 크기, offset은 엔티티 사각형의 중심 위치입니다.

<a id="member-void-attackfast-shape-shape-string-attackinfo-collisiongroup-collisiongroup-nil-0006-f90b1c4b"></a>
### `void AttackFast(Shape shape, string attackInfo, CollisionGroup collisionGroup = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: 반환 값이 없는 Attack 함수입니다. 불필요한 table 객체 생성을 줄여 월드 성능을 개선할 수 있습니다.

<a id="member-table-component-attackfrom-vector2-size-vector2-position-string-attackinfo-colli-0007-bf862b59"></a>
### `table<Component> AttackFrom(Vector2 size, Vector2 position, string attackInfo, CollisionGroup collisionGroup = nil)`
- 종류: `Methods`
- 배지: 없음
- 설명: 사각형 영역을 지정할 수 있는 Attack 함수입니다. size는 사각형의 크기, position은 월드 좌표 기준 사각형의 중심 위치입니다.

<a id="member-boolean-calccritical-entity-attacker-entity-defender-string-attackinfo-0008-29de041b"></a>
### `boolean CalcCritical(Entity attacker, Entity defender, string attackInfo)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 크리티컬 공격 여부를 결정합니다. 기본 동작은 항상 false를 반환하므로 크리티컬 공격을 하지 않습니다.

<a id="member-integer-calcdamage-entity-attacker-entity-defender-string-attackinfo-0009-7581f04e"></a>
### `integer CalcDamage(Entity attacker, Entity defender, string attackInfo)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 대미지 값을 결정합니다. 기본 동작은 항상 1을 반환합니다.

<a id="member-float-getcriticaldamagerate-0010-32cfa98f"></a>
### `float GetCriticalDamageRate()`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 크리티컬 공격일 경우, 기본 대미지 대비 몇 배의 대미지를 줄 것인지 결정합니다. 기본 동작은 항상 2를 반환합니다.

<a id="member-int32-getdisplayhitcount-string-attackinfo-0011-bc8ed5f2"></a>
### `int32 GetDisplayHitCount(string attackInfo)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 한 번의 공격을 몇 개의 히트로 분할하여 표시할 지 결정합니다. 기본 동작은 항상 1을 반환합니다.

<a id="member-boolean-isattacktarget-entity-defender-string-attackinfo-0012-a40c2484"></a>
### `boolean IsAttackTarget(Entity defender, string attackInfo)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: defender가 공격 대상인지 판단합니다. false를 반환하면 Attack(), AttackFrom(), AttackFast() 함수의 공격 대상에서 제외됩니다. 기본 동작은 defender의 StateComponent의 현재 상태가 'DEAD'인 경우, 본인과 상대가 모두 플레이어면서 상대 PlayerComponent의 PVPMode 프로퍼티 값이 false인 경우에 false를 반환합니다.

<a id="member-void-onattack-entity-defender-0013-acb6e2a5"></a>
### `void OnAttack(Entity defender)`
- 종류: `Methods`
- 배지: `ScriptOverridable`
- 설명: 이 엔티티가 공격할 때 호출되는 함수입니다.

<a id="member-boolean-isclient-0014-1a2ed48b"></a>
### `boolean IsClient()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다.

<a id="member-boolean-isserver-0015-824d5918"></a>
### `boolean IsServer()`
- 종류: `Methods` · 상속: `Component`
- 배지: 없음
- 설명: 현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다.

<a id="member-attackevent-0016-00176805"></a>
### `AttackEvent`
- 종류: `Events`
- 배지: 없음
- 설명: 엔티티가 공격할 때 발생하는 이벤트입니다. AttackComponent에서 발생합니다.

<!-- OFFICIAL_CONTENT_START postId=340 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

HitComponent와 연동해 공격 기능을 구현할 수 있는 인터페이스를 제공합니다.
# Properties

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">Enable</span> <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" title="서버에서 클라이언트로 값이 동기화됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">컴포넌트 활성화 여부를 확인합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">EnableInHierarchy</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">계층 구조상에서 이 컴포넌트가 Enable 상태인지를 반환합니다. Enable이 true일지라도 엔티티의 Enable이 false라면 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span> <span style="font-weight:bold">Entity</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 컴포넌트를 소유한 엔티티입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">Attack</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">shape 영역 안에 있는 HitComponent의 OnHit(Entity, Integer, boolean, string, int32) 함수를 호출하고 HitEvent를 발생시킵니다. 공격 대상으로 판정된 HitComponent를 모두 반환합니다.<br/>attackInfo는 사용자 정의 데이터로 공격을 직접 구현할 때 크리에이터가 원하는 용도에 맞게 활용할 수있습니다. 활용 시 함수를 재정의해야 합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">Attack</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">offset</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">사각형 영역을 지정할 수 있는 Attack 함수입니다. size는 사각형의 크기, offset은 엔티티 사각형의 중심 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AttackFast</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p637--shape.md>Shape</a></span></span> <span style="font-weight:normal">shape</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">반환 값이 없는 Attack 함수입니다. 불필요한 table 객체 생성을 줄여 월드 성능을 개선할 수 있습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;Component&gt;</a></span></span> <span style="font-weight:bold">AttackFrom</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">size</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">position</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p797--collisiongroup.md>CollisionGroup</a></span></span> <span style="font-weight:normal">collisionGroup</span> = <span style="font-weight:normal">nil</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">사각형 영역을 지정할 수 있는 Attack 함수입니다. size는 사각형의 크기, position은 월드 좌표 기준 사각형의 중심 위치입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">CalcCritical</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">attacker</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">defender</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">크리티컬 공격 여부를 결정합니다. 기본 동작은 항상 false를 반환하므로 크리티컬 공격을 하지 않습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">integer</span></span> <span style="font-weight:bold">CalcDamage</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">attacker</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">defender</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">대미지 값을 결정합니다. 기본 동작은 항상 1을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:bold">GetCriticalDamageRate</span>() <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">크리티컬 공격일 경우, 기본 대미지 대비 몇 배의 대미지를 줄 것인지 결정합니다. 기본 동작은 항상 2를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">GetDisplayHitCount</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">한 번의 공격을 몇 개의 히트로 분할하여 표시할 지 결정합니다. 기본 동작은 항상 1을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsAttackTarget</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">defender</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">attackInfo</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">defender가 공격 대상인지 판단합니다. false를 반환하면 Attack(), AttackFrom(), AttackFast() 함수의 공격 대상에서 제외됩니다. 기본 동작은 defender의 StateComponent의 현재 상태가 'DEAD'인 경우, 본인과 상대가 모두 플레이어면서 상대 PlayerComponent의 PVPMode 프로퍼티 값이 false인 경우에 false를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">OnAttack</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p320--entity.md>Entity</a></span></span> <span style="font-weight:normal">defender</span>) <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" title="이 함수를 재정의할 수 있습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 엔티티가 공격할 때 호출되는 함수입니다. </td> </tr> </tbody> </table>

##### inherited from Component:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsClient</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 클라이언트인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsServer</span>()  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 실행 환경이 서버인지 아닌지의 여부를 반환합니다. </td> </tr> </tbody> </table>

# Events
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad;font-weight:bold"><a href=../events/p467--attackevent.md>AttackEvent</a></span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">엔티티가 공격할 때 발생하는 이벤트입니다. AttackComponent에서 발생합니다. </td> </tr> </tbody> </table>

# Examples
 
AttackComponent를 재정의 해 크리에이터가 공격 방식을 직접 구현할 수 있습니다.사각형 영역에 들어온 몬스터에게 공격을 가하는 예제입니다.

```lua
Method:
[server only]
void AttackNormal ()
{
	local attackSize = Vector2(1,1)
	local playerController = self.Entity.PlayerControllerComponent
	 
	if playerController ~= nil then
	local attackOffset = Vector2(0.5 * playerController.LookDirectionX, 0.5)
		self:Attack(attackSize, attackOffset, nil, CollisionGroups.Monster)
	end
}
 
-- 대미지 계산 방법을 정의합니다
override int CalcDamage (Entity attacker,Entity defender,string attackInfo)
{
	return 50
}
 
-- 크리티컬 대미지 계산 방법을 정의합니다.
override boolean CalcCritical (Entity attacker,Entity defender,string attackInfo)
{
	return _UtilLogic:RandomDouble() < 0.3
}
 
-- 크리티컬 데미지 발생 확률을 정의합니다.
override number GetCriticalDamageRate ()
{
	return 2
}

Event Handler:
[self]
HandlePlayerActionEvent (PlayerActionEvent event)
{
	-- Parameters
	local ActionName = event.ActionName
	local PlayerEntity = event.PlayerEntity
	--------------------------------------------------------
	if self:IsClient() then return end
	 
	if ActionName == "Attack" then
		self:AttackNormal()
	end
}
```

# SeeAlso
* <span style="color:#3167ad"><a href=p346--hitcomponent.md>HitComponent</a></span>
* <span style="color:#3167ad"><a href=p383--playercontrollercomponent.md>PlayerControllerComponent</a></span>
* <span style="color:#3167ad"><a href=../services/p297--collisionservice.md>CollisionService</a></span>
* [공격과 피격](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p206.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=340 -->
