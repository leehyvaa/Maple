---
id: 1033
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ScreenRecordService"
content_sha256: 61f4e8655554404379bb8a0144ee6b5da0bb1c926abb59765891c7e467ee15d4
info_sha256: 9e43efa15161f91956c47f368971b70e976116f226487753d047273ed53a68ab
member_rows: 13
html_tables: 13
type_badges: ["Preview"]
full_official_content: true
---

# ScreenRecordService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ScreenRecordService`
- 분류: `Services / ScreenRecordService`
- 페이지 ID: `1033`
- 멤버 행: `13`
- 원문 HTML 표: `13`
- 타입 배지: `Preview`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 13
- 배지: `ClientOnly` 8, `Yield` 4

## 소스

[원본 API JSON](../../_source/api/p1033.json) · [원본 content](../../_source/pages/p1033.md) · [원본 info](../../_source/info/p1033.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ScreenRecordService)

## 멤버 빠른 찾기

<a id="member-string-finishrecordandwait-0001-85e1ad44"></a>
### `string FinishRecordAndWait()`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 녹화를 종료합니다. 녹화 파일 생성을 완료하면 저장 경로를 반환합니다.StartRecordToFileAndWait()을 사용한 경우의 저장 경로Windows: 내 PC > 동영상 > MapleStory Worlds > 월드 ID > MapleStory Worlds_*.mp4Mac: 홈 > 동영상 > MapleStory Worlds > 월드 ID > MapleStory Worlds_*.mp4Android: 내장 메모리 > Android > data > com.nexon.mod > files > MapleStory Worlds > 월드 ID > MapleStoryWorlds_*.mp4iOS: 파일 > 나의 iPhone > MaplestoryWorlds > 월드 ID > MapleStory Worlds_*.mp4StartRecordToPhotoLibraryAndWait()을 사용한 경우의 저장 경로Windows: 내 PC > 동영상 > MapleStory Worlds> 월드 ID > MapleStory Worlds_*.mp4Mac: 홈 > 동영상> MapleStory Worlds > 월드 ID > MaplestoryWorlds_*.mp4Android: 사진 갤러리iOS: 사진

<a id="member-table-microphonedevice-getmicrophonedevicesandwait-0002-f91457bd"></a>
### `table<MicrophoneDevice> GetMicrophoneDevicesAndWait()`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 사용 가능한 마이크 기기 정보를 반환합니다.

<a id="member-int32-getmicrophoneindexforrecording-0003-a6b56647"></a>
### `int32 GetMicrophoneIndexForRecording()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 녹화에 사용 중인 마이크 기기의 인덱스를 반환합니다.

<a id="member-boolean-isrecording-0004-138cac9d"></a>
### `boolean IsRecording()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 현재 녹화 중인지를 반환합니다.

<a id="member-int32-remainrecordtime-0005-dd08eafd"></a>
### `int32 RemainRecordTime()`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 남은 녹화 시간을 반환합니다.

<a id="member-void-setmicrophoneindexforrecording-int32-newindex-0006-4b1132b0"></a>
### `void SetMicrophoneIndexForRecording(int32 newIndex)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 녹화에 사용할 마이크 기기를 설정합니다. newIndex는 설정할 마이크의 인덱스입니다.

<a id="member-screenrecordstartresult-startrecordtofileandwait-screenrecordmode-recordmode-boo-0007-293e5d95"></a>
### `ScreenRecordStartResult StartRecordToFileAndWait(ScreenRecordMode recordMode, boolean excludeSystemUI = false, func<string> finishRecordCallback = nil)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 녹화를 시작합니다. MobileShareService와 연동해 녹화 영상을 공유할 때 사용합니다. 최대 녹화 가능 시간은 2분입니다. 녹화가 종료되면 영상이 파일 보관함에 저장되고, finishRecordCallback으로 전달된 함수가 호출됩니다. finishRecordCallback의 매개 변수는 저장 경로입니다.Windows, Mac 환경에서 이 함수를 호출하면 StartRecordToPhotoLibraryAndWait(ScreenRecordMode, boolean)가 대신 호출됩니다.

<a id="member-screenrecordstartresult-startrecordtophotolibraryandwait-screenrecordmode-record-0008-70945d46"></a>
### `ScreenRecordStartResult StartRecordToPhotoLibraryAndWait(ScreenRecordMode recordMode, boolean excludeSystemUI = false)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: _원문 설명 없음_

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0009-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0010-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0011-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0012-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0013-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=1033 -->

<!-- OFFICIAL_INFO_START -->
<img src="../../assets/media/716c739197f39c25-Preview.svg" alt="Preview" title="크리에이터에게 선공개된 Preview API입니다. 추후 정식 배포될 API와 다를 수 있습니다." data-nodeid="4">
<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

화면 녹화 기능을 제공합니다. \n\n플랫폼별로 지원하는 녹화 모드(ScreenRecordMode)가 다릅니다. Android 환경에서는 ScreenAndGameAudioAndMic 모드로 녹화되고, Windows 환경에서는 ScreenAndMic 모드 녹화됩니다. 환경에 맞지 않는 모드를 선택하면 지원하는 녹화 모드로 화면을 녹화합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">FinishRecordAndWait</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">녹화를 종료합니다. 녹화 파일 생성을 완료하면 저장 경로를 반환합니다.<br/><br/>StartRecordToFileAndWait()을 사용한 경우의 저장 경로<br/>Windows: 내 PC > 동영상 > MapleStory Worlds > 월드 ID > MapleStory Worlds_*.mp4<br/>Mac: 홈 > 동영상 > MapleStory Worlds > 월드 ID > MapleStory Worlds_*.mp4<br/>Android: 내장 메모리 > Android > data > com.nexon.mod > files > MapleStory Worlds > 월드 ID > MapleStoryWorlds_*.mp4<br/>iOS: 파일 > 나의 iPhone > MaplestoryWorlds > 월드 ID > MapleStory Worlds_*.mp4<br/><br/>StartRecordToPhotoLibraryAndWait()을 사용한 경우의 저장 경로<br/>Windows: 내 PC > 동영상 > MapleStory Worlds> 월드 ID > MapleStory Worlds_*.mp4<br/>Mac: 홈 > 동영상> MapleStory Worlds > 월드 ID > MaplestoryWorlds_*.mp4<br/>Android: 사진 갤러리<br/>iOS: 사진 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p922--table.md>table&lt;MicrophoneDevice&gt;</a></span></span> <span style="font-weight:bold">GetMicrophoneDevicesAndWait</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">사용 가능한 마이크 기기 정보를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">GetMicrophoneIndexForRecording</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 녹화에 사용 중인 마이크 기기의 인덱스를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">IsRecording</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">현재 녹화 중인지를 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:bold">RemainRecordTime</span>() <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">남은 녹화 시간을 반환합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SetMicrophoneIndexForRecording</span>(<span style="color:#3167ad"><span style="color:#3167ad">int32</span></span> <span style="font-weight:normal">newIndex</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">녹화에 사용할 마이크 기기를 설정합니다. newIndex는 설정할 마이크의 인덱스입니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1003--screenrecordstartresult.md>ScreenRecordStartResult</a></span></span> <span style="font-weight:bold">StartRecordToFileAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1002--screenrecordmode.md>ScreenRecordMode</a></span></span> <span style="font-weight:normal">recordMode</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">excludeSystemUI</span> = <span style="font-weight:normal">false</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;string&gt;</span></span> <span style="font-weight:normal">finishRecordCallback</span> = <span style="font-weight:normal">nil</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">녹화를 시작합니다. MobileShareService와 연동해 녹화 영상을 공유할 때 사용합니다. 최대 녹화 가능 시간은 2분입니다. 녹화가 종료되면 영상이 파일 보관함에 저장되고, finishRecordCallback으로 전달된 함수가 호출됩니다. finishRecordCallback의 매개 변수는 저장 경로입니다.<br/>Windows, Mac 환경에서 이 함수를 호출하면 StartRecordToPhotoLibraryAndWait(ScreenRecordMode, boolean)가 대신 호출됩니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1003--screenrecordstartresult.md>ScreenRecordStartResult</a></span></span> <span style="font-weight:bold">StartRecordToPhotoLibraryAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p1002--screenrecordmode.md>ScreenRecordMode</a></span></span> <span style="font-weight:normal">recordMode</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">excludeSystemUI</span> = <span style="font-weight:normal">false</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"> </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# 주의사항

녹화 시 플랫폼별로 지원되지 않는 녹화 모드가 있습니다.

Android의 경우 ScreenRecordMode.ScreenAndMic 선택 시 자동으로 ScreenAndGameAudioAndMic로 Fallback됩니다.
윈도우의 경우 ScreenRecordMode.ScreenAndGameAudioAndMic 선택 시 자동으로 ScreenAndMic로 Fallback됩니다.


| 녹화 모드 | 설명 | Windows/macOS | iOS | Android |
| :---: | :---: | :---: | :---: | :---: |
| ScreenOnly | 화면만 녹화 | O | O | O |
| ScreenAndGameAudio | 화면 + 게임 소리 녹화 | O | O | O |
| ScreenAndMic | 화면 + 마이크 녹화 | O | O | X |
| ScreenAndGameAudioAndMic | 화면 + 게임 소리 + 마이크 녹화 | X | O | O |

# SeeAlso
* <span style="color:#3167ad"><a href=p1031--mobileshareservice.md>MobileShareService</a></span>
* [플레이 화면 녹화 및 공유하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p997.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=1033 -->
