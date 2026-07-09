---
id: 454
category: "Misc"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CompositeNode"
content_sha256: 5e30709de13e4c805a710b15bdd1e90da0018d05d5fe07f40e3e209fa4bea5b4
info_sha256: d3e1ccf80b5ef948337ea2064543f25cff0292b1fdf242fb48b8729449b598f6
member_rows: 10
html_tables: 10
type_badges: ["Abstract"]
full_official_content: true
---

# CompositeNode

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `CompositeNode`
- 분류: `Misc / CompositeNode`
- 페이지 ID: `454`
- 멤버 행: `10`
- 원문 HTML 표: `10`
- 타입 배지: `Abstract`
- 상속 출처: `BTNode`
- 섹션별 멤버: `Properties` 4, `Methods` 6
- 배지: `Deprecated` 1, `ReadOnly` 1, `HideFromInspector` 1

## 소스

[원본 API JSON](../../_source/api/p454.json) · [원본 content](../../_source/pages/p454.md) · [원본 info](../../_source/info/p454.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/CompositeNode)

## 멤버 빠른 찾기

<a id="member-boolean-exclusiveexecutionwhenrunning-0001-d0cc9976"></a>
### `boolean ExclusiveExecutionWhenRunning`
- 종류: `Properties` · 상속: `BTNode`
- 배지: `Deprecated`
- 설명: 더는 사용하지 않는 프로퍼티입니다.

<a id="member-func-initfunction-0002-ff9f8ff3"></a>
### `func InitFunction`
- 종류: `Properties` · 상속: `BTNode`
- 배지: 없음
- 설명: 초기화 시점에 호출되는 함수입니다.

<a id="member-string-name-0003-0c03a9ef"></a>
### `string Name`
- 종류: `Properties` · 상속: `BTNode`
- 배지: 없음
- 설명: 이 노드의 이름입니다.

<a id="member-aicomponent-parentai-0004-718d4c7c"></a>
### `AIComponent ParentAI`
- 종류: `Properties` · 상속: `BTNode`
- 배지: `ReadOnly`, `HideFromInspector`
- 설명: 이 노드를 가진 AIComponent입니다.

<a id="member-void-attachchild-btnode-node-0005-e1ee871d"></a>
### `void AttachChild(BTNode node)`
- 종류: `Methods`
- 배지: 없음
- 설명: node를 자식 노드로 추가합니다.

<a id="member-void-attachchildat-btnode-node-int32-index-0006-6b9ecf1d"></a>
### `void AttachChildAt(BTNode node, int32 index)`
- 종류: `Methods`
- 배지: 없음
- 설명: index 위치에 node를 자식 노드로 추가합니다. index는 1부터 시작합니다.

<a id="member-boolean-detachchild-btnode-node-0007-f3bb170c"></a>
### `boolean DetachChild(BTNode node)`
- 종류: `Methods`
- 배지: 없음
- 설명: node를 자식 노드에서 제거합니다.

<a id="member-boolean-detachchild-string-nodename-0008-e3fd6615"></a>
### `boolean DetachChild(string nodeName)`
- 종류: `Methods`
- 배지: 없음
- 설명: 이름이 nodeName인 노드를 찾아 자식 노드에서 제거합니다.

<a id="member-void-detachchildat-int32-index-0009-2e628e00"></a>
### `void DetachChildAt(int32 index)`
- 종류: `Methods`
- 배지: 없음
- 설명: index 위치에 있는 노드를 자식 노드에서 제거합니다. index는 1부터 시작합니다.

<a id="member-behaviourtreestatus-behave-float-deltatime-0010-1cd953e2"></a>
### `BehaviourTreeStatus Behave(float deltaTime)`
- 종류: `Methods` · 상속: `BTNode`
- 배지: 없음
- 설명: 노드를 실행합니다. deltaTime은 이전 프레임과 현재 프레임 사이에 흐른 시간입니다. 단위는 초입니다.

<!-- OFFICIAL_CONTENT_START postId=454 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/641a29bf543a7135-Abstract.svg" alt="Abstract" title="Component 생성이 불가능한 추상화된 API를 의미합니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

여러 개의 자식 노드를 가질 수 있는 노드입니다. 자식 노드들의 실행을 제어합니다.
# Properties

##### inherited from BTNode:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">boolean</span> <span style="font-weight:bold">ExclusiveExecutionWhenRunning</span> <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" title="더는 사용하지 않는 API입니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">더는 사용하지 않는 프로퍼티입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad">func</span> <span style="font-weight:bold">InitFunction</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">초기화 시점에 호출되는 함수입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span> <span style="font-weight:bold">Name</span>  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 노드의 이름입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><a href=../components/p361--aicomponent.md>AIComponent</a></span> <span style="font-weight:bold">ParentAI</span> <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" title="값이 읽기 전용입니다. 덮어쓸 수 없습니다." data-nodeid="4"> <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" title="메이커의 프로퍼티 창에 이 프로퍼티가 노출되지 않습니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이 노드를 가진 AIComponent입니다. </td> </tr> </tbody> </table>

# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AttachChild</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p455--btnode.md>BTNode</a></span></span> <span style="font-weight:normal">node</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">node를 자식 노드로 추가합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">AttachChildAt</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p455--btnode.md>BTNode</a></span></span> <span style="font-weight:normal">node</span>, <span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">index 위치에 node를 자식 노드로 추가합니다. index는 1부터 시작합니다.  </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DetachChild</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=p455--btnode.md>BTNode</a></span></span> <span style="font-weight:normal">node</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">node를 자식 노드에서 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DetachChild</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">nodeName</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이름이 nodeName인 노드를 찾아 자식 노드에서 제거합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">DetachChildAt</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">index</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">index 위치에 있는 노드를 자식 노드에서 제거합니다. index는 1부터 시작합니다. </td> </tr> </tbody> </table>

##### inherited from BTNode:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p849--behaviourtreestatus.md>BehaviourTreeStatus</a></span></span> <span style="font-weight:bold">Behave</span>(<span style="color:#3167ad"><span style="color:#3167ad">float</span></span> <span style="font-weight:normal">deltaTime</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">노드를 실행합니다. deltaTime은 이전 프레임과 현재 프레임 사이에 흐른 시간입니다. 단위는 초입니다. </td> </tr> </tbody> </table>


[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=454 -->
