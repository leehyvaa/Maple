---
id: 948
category: "API Reference 가이드라인"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/How-to-use-API-Reference"
content_sha256: e65c843d444f0c9d4840430db89da4eb2b083b589495c55082b776891710550b
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 0
html_tables: 0
type_badges: []
full_official_content: true
---

# API Reference 가이드라인

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `API Reference 가이드라인`
- 분류: `API Reference 가이드라인`
- 페이지 ID: `948`
- 멤버 행: `0`
- 원문 HTML 표: `0`

## 소스

[원본 API JSON](../../_source/api/p948.json) · [원본 content](../../_source/pages/p948.md) · [원본 info](../../_source/info/p948.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/How-to-use-API-Reference)

## 멤버 빠른 찾기

_추출된 멤버 표가 없습니다. 아래 전체 원문을 확인하세요._

<!-- OFFICIAL_CONTENT_START postId=948 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

메이플스토리 월드의 API 레퍼런스는 월드 제작에 필요한 다양한 API와 로그 메시지에 관한 정보를 제공합니다. 

# [Components](../components/p317--components.md)
월드를 제작할 때 엔티티에 추가해 사용하는 기능 단위입니다. 프로퍼티, 함수를 갖고 있습니다.

# [Events](../events/p391--events.md)
월드의 다양한 API에서 발생하는 이벤트입니다. 프로퍼티를 갖고 있습니다. 이벤트가 발생하는 공간 정보를 제공합니다.

# [Services](../services/p296--services.md)
월드에서 시스템 제작과 관련된 핵심 기능을 제공합니다. 프로퍼티, 함수를 갖고 있습니다.

# [Logics](../logics/p291--logics.md)
월드를 제작할 때 필요한 게임 로직입니다. 프로퍼티, 함수를 갖고 있습니다.

# [Misc](../misc/p319--misc.md)
월드에서만 사용하는 고유한 타입을 의미합니다. 프로퍼티, 생성자, 함수를 갖고 있습니다.

# [Enums](../enums/p826--enums.md)
서로 연결된 값의 집합입니다. 프로퍼티, 생성자, 함수를 갖고 있습니다.

# [Lua](../lua/p765--lua.md)
메이플스토리 월드는 루아 [5.3](https://www.lua.org/manual/5.3/)을 기본으로 사용합니다. 일부는 루아 5.3과 상이할 수 있습니다. 자세한 정보가 필요할 경우 루아 공식 홈페이지를 참고하길 바랍니다.

# [LogMessages](../log-messages/p827--logmessages.md)
Log Messages는 메시지 종류에 따라 세 가지로 구분됩니다. Error Messages의 설명은 메이커와 동일하지 않으며, 해당 메시지가 발생하는 상황에 관해 설명합니다.
* **Info Level**: 정보성 메시지입니다. **LIA** 접두사로 구분합니다.
* **Warning Level**: 스크립트가 동작은 하지만 문제가 있는 경우 나타나는 메시지입니다. 권장하는 형태로 구현하지 않았을 수 있습니다. 혹은 의도대로 동작하지 않고 다른 동작을 할 수 있습니다. **LWA** 접두사로 구분합니다.
* **Error Level**: 정상 동작이 불가능한 경우이거나, 의도대로 동작하지 않아 결과를 얻을 수 없는 경우 나타나는 메시지입니다. **LEA** 접두사로 구분합니다.

# API 형식 소개
API 레퍼런스는 가장 위에 API 관련 설명을 제공합니다. 아래에는 프로퍼티, 함수, 예제를 제공합니다. 
![Example](../../assets/media/32dc0cb2841596b1-168508510418542bad84ac7f247c2b6980d0cbc4af62e.png "Example")

1. **API 이름**: API의 이름입니다.
2. **API 설명**: 해당 API를 아우르는 전체적인 특성을 설명합니다.
3. **Properties**: API의 프로퍼티에 대해 자세히 확인할 수 있습니다. 상속받은 프로퍼티가 있는 경우 **inherited from 000**아래에서 확인할 수 있습니다.
4. **Functions**: API의 함수를 각각 설명합니다. 상속받은 API가 있는 경우 **inherited from 000** 아래에서 확인할 수 있습니다.
5. **Examples**: API를 활용할 수 있는 다양한 예제 코드를 제공합니다.

#### API별 구성
API별로 상세 설명은 아래와 같은 형식으로 설명합니다.
![1](../../assets/media/1ef4ab8c2d2e276e-16728151575216bd83694db81410585178263086d0cce.png "1")
<br>
<span style="color: #4669f1">**타입**</span> **이름(<span style="color: #4669f1">인자 타입</span> 인자 이름)**
<br>

* **타입**: 프로퍼티, 함수, 이벤트에 따라 필요한 리턴 타입입니다. 리턴 타입의 관련 문서가 있다면 해당 문서로 연결되어 있습니다.
* **이름**: API의 프로퍼티, 함수, 이벤트 이름입니다. 
* **인자 타입**: 인자가 사용하는 특정 타입입니다. 타입에 맞는 형식으로 인자 이름을 작성해야 합니다.
* **인자 이름**: API를 사용하기 위해 필요한 파라미터입니다. 생략 가능한 파라미터와 가변 파라미터 정보를 제공합니다.  기본 파라미터와 <span style="color: #dc9656">**"=nil"**</span>이 병기되어 있다면 생략할 수 있는 파라미터입니다.
    * **생략 가능한 인자 이름 표기 예시**: CollisionGroup=nil
    * **가변 인자 이름 표기 예시**: any... args

#### 배지 색상
**동기화 정보 배지**
* <img src="../../assets/media/27cc271034c53922-Sync.svg" alt="Sync" data-nodeid="4">: 일반적으로 서버에서 클라이언트로 값이 동기화되는 API를 의미합니다.

**실행공간 제어 관련 배지**
* <img src="../../assets/media/81cdcec2d850f062-ReadOnly.svg" alt="ReadOnly" data-nodeid="4">: 값이 읽기 전용이라 덮어쓸 수 없는 API를 의미합니다.
* <img src="../../assets/media/d9df7d1329c6de5f-ControlOnly.svg" alt="ControlOnly" data-nodeid="4">: 조작 권한을 가진 환경 전용 함수입니다. 그 환경에서만 호출됩니다.
* <img src="../../assets/media/88e6ef3fd8bd5fa6-MakerOnly.svg" alt="MakerOnly" title="" data-nodeid="4">: 메이커에서만 사용할 수 있습니다.
* <img src="../../assets/media/1dbd9ac855349323-ReleaseOnly.svg" alt="ReleaseOnly" data-nodeid="4">: 출시된 월드에서만 사용할 수 있습니다.
* <img src="../../assets/media/516fde362668d066-ServerOnly.svg" alt="ServerOnly" data-nodeid="4"> : 서버 전용 함수입니다. 서버에서만 호출됩니다.
* <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" data-nodeid="4"> : 클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다.
* <img src="../../assets/media/f65ac96416dc8e7b-Server.svg" alt="Server" data-nodeid="4">: 서버에서 실행되는 함수입니다. 클라이언트에서 호출 시, 서버에 요청해 호출합니다.
* <img src="../../assets/media/033db83db96f1a0f-Client.svg" alt="Client" data-nodeid="4">: 클라이언트에서 실행되는 함수입니다. 서버에서 호출 시, 클라이언트들에게 전달해 호출합니다.

**프로퍼티 관련 배지**
* <img src="../../assets/media/73786650b6188690-HideFromInspector.svg" alt="HideFromInspector" data-nodeid="4">: 메이커의 프로퍼티 창에 노출되지 않는 프로퍼티를 의미합니다. 스크립트 에디터에서 접근할 수 있습니다.

**함수 관련 배지**
* <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" data-nodeid="4">: 수행하는 동안 스크립트 실행을 중단하는 API를 의미합니다.
* <img src="../../assets/media/7b72597c570a5df3-Static.svg" alt="Static" data-nodeid="4">: 전역으로 접근할 수 있는 API를 의미합니다.

**스크립트 관련 배지**
* <img src="../../assets/media/897b6f46985fbaa0-ScriptOverridable.svg" alt="ScriptOverridable" data-nodeid="4">: 재정의할 수 있는 함수를 의미합니다.

**타입 관련 배지**
* <img src="../../assets/media/641a29bf543a7135-Abstract.svg" alt="Abstract" data-nodeid="4">: 자체적으로 Component 생성이 불가능한 추상화된 API를 의미합니다.

**API 상태 관련 배지**
* <img src="../../assets/media/abcce4fb9cb3d084-Deprecated.svg" alt="Deprecated" data-nodeid="4">: 더는 사용하지 않는 API입니다.
* <img src="../../assets/media/b6ede74a05f0cdc2-Preview.svg" alt="Preview" data-nodeid="4">: 크리에이터에게 선공개된 API입니다. 추후 정식 배포될 API와 다를 수 있습니다.

**API Event 관련 배지**
* <img src="../../assets/media/f22351ca3bbffaec-Server.svg" alt="Space:Server" data-nodeid="4">: 이벤트가 발생한 공간을 의미합니다. Server에서 이벤트가 발생합니다.
* <img src="../../assets/media/b15c992f60e54717-Client.svg" alt="Space:Client" data-nodeid="4">: 이벤트가 발생한 공간을 의미합니다. Client에서 이벤트가 발생합니다.
* <img src="../../assets/media/1213e23efde7aac4-Editor.svg" alt="Space:Editor" data-nodeid="4">: 이벤트가 발생한 공간을 의미합니다. Editor에서 이벤트가 발생합니다.
* <img src="../../assets/media/53fed1b49835bc34-All.svg" alt="Space:All" data-nodeid="4">: 이벤트가 발생한 공간을 의미합니다. Server, Client에서 이벤트가 발생합니다.

<!-- OFFICIAL_CONTENT_END postId=948 -->
