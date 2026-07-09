---
id: 807
category: "Services"
source: "https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ScreenshotService"
content_sha256: da2002325b096bf1dfe27fe3f43dec5e4f3b3e86e62cc7b80077112c81546701
info_sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
member_rows: 15
html_tables: 15
type_badges: []
full_official_content: true
---

# ScreenshotService

> 이 파일은 빠른 탐색용 사실과 사이트 원문 전체를 함께 보존합니다. 구현 시 아래 로컬 원문을 우선 사용하세요.

## 빠른 심볼 사실

- 심볼: `ScreenshotService`
- 분류: `Services / ScreenshotService`
- 페이지 ID: `807`
- 멤버 행: `15`
- 원문 HTML 표: `15`
- 상속 출처: `Service`
- 섹션별 멤버: `Methods` 15
- 배지: `ClientOnly` 10, `Yield` 6

## 소스

[원본 API JSON](../../_source/api/p807.json) · [원본 content](../../_source/pages/p807.md) · [원본 info](../../_source/info/p807.html) · [공식 페이지](https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/ScreenshotService)

## 멤버 빠른 찾기

<a id="member-screenshoterror-string-capturefullscreenasfileandwait-string-filename-boolean-in-0001-294c46fd"></a>
### `ScreenshotError, string CaptureFullScreenAsFileAndWait(string fileName, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 화면 전체를 캡처해 PNG 파일로 저장합니다. MobileShareService와 연동해 캡처 이미지를 공유할 때 사용합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다.저장 경로* Windows: 내 PC > 사진 > MapleStory Worlds > 월드 ID > fileName.png* Mac: 홈 > 사진 > MapleStory Worlds > 월드 ID > fileName.png* Android: 내장 메모리 > Android > data > com.nexon.mod > files > MapleStory Worlds > Screenshots > 월드 ID > fileName_*.png* iOS: 내 파일 > 나의 iPhone > MapleStory Worlds > Screenshots > 월드 ID > fileName_*.png

<a id="member-void-capturefullscreenasfileasync-string-filename-func-screenshoterror-string-ca-0002-dc58202a"></a>
### `void CaptureFullScreenAsFileAsync(string fileName, func<ScreenshotError, string> callbackFunction, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 화면 전체를 캡처해 PNG 파일로 저장합니다. MobileShareService와 연동해 캡처 이미지를 공유할 때 사용합니다. 비동기로 수행되며, 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 저장 경로입니다. Windows PC, Mac 환경에서 지원합니다.

<a id="member-screenshoterror-rawimage-capturefullscreenaspixeldataandwait-boolean-includeui-t-0003-908fa5d7"></a>
### `ScreenshotError, RawImage CaptureFullScreenAsPixelDataAndWait(boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 화면 전체를 캡처한 결과를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다.

<a id="member-void-capturefullscreenaspixeldataasync-func-screenshoterror-rawimage-callbackfun-0004-ae1f98da"></a>
### `void CaptureFullScreenAsPixelDataAsync(func<ScreenshotError, RawImage> callbackFunction, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 화면 전체를 캡처한 결과를 반환합니다. 비동기로 수행되며, 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 캡처 이미지입니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS 환경에서 지원합니다.

<a id="member-screenshoterror-string-capturefullscreentophotolibraryandwait-string-filename-bo-0005-de973a06"></a>
### `ScreenshotError, string CaptureFullScreenToPhotoLibraryAndWait(string fileName, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 화면 전체를 캡처해 사진 갤러리에 PNG 파일로 저장합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, Mac, Android, iOS 환경에서 지원합니다.저장 경로* Windows: 내 PC > 사진 > MapleStory Worlds > 월드 ID > fileName.png* macOS: 홈 > 그림 > MapleStory Worlds > 월드 ID > fileName.png* Android : 갤러리 > Maplestory Worlds 앨범* iOS : 사진

<a id="member-screenshoterror-string-capturescreenregionasfileandwait-string-filename-vector2--0006-5e726c63"></a>
### `ScreenshotError, string CaptureScreenRegionAsFileAndWait(string fileName, Vector2 from, Vector2 to, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 화면 일부를 캡처해 PNG 파일로 저장합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다.

<a id="member-void-capturescreenregionasfileasync-string-filename-vector2-from-vector2-to-func-0007-9a87f8e1"></a>
### `void CaptureScreenRegionAsFileAsync(string fileName, Vector2 from, Vector2 to, func<ScreenshotError, string> callbackFunction, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 화면 일부를 캡처해 PNG 파일로 저장합니다. 비동기로 수행되며, 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 저장 경로입니다. Windows PC, macOS 환경에서 지원합니다.

<a id="member-screenshoterror-rawimage-capturescreenregionaspixeldataandwait-vector2-from-vect-0008-6fe8c5a2"></a>
### `ScreenshotError, RawImage CaptureScreenRegionAsPixelDataAndWait(Vector2 from, Vector2 to, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 화면 일부를 캡처한 결과를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다.

<a id="member-void-capturescreenregionaspixeldataasync-vector2-from-vector2-to-func-screenshot-0009-8779d86e"></a>
### `void CaptureScreenRegionAsPixelDataAsync(Vector2 from, Vector2 to, func<ScreenshotError, RawImage> callbackFunction, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`
- 설명: 화면 일부를 캡처한 결과를 반환합니다. 비동기로 수행되며 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 캡처 이미지입니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS 환경에서 지원합니다.

<a id="member-screenshoterror-string-capturescreenregiontophotolibraryandwait-string-filename--0010-fad2506c"></a>
### `ScreenshotError, string CaptureScreenRegionToPhotoLibraryAndWait(string fileName, Vector2 from, Vector2 to, boolean includeUI = true)`
- 종류: `Methods`
- 배지: `ClientOnly`, `Yield`
- 설명: 화면 일부를 캡처해 사진 갤러리에 PNG 파일로 저장합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다.

<a id="member-eventhandlerbase-connectevent-string-key-iscriptfunction-eventhandler-0011-296e59cf"></a>
### `EventHandlerBase ConnectEvent(string key, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-eventhandlerbase-connectevent-type-eventtype-iscriptfunction-eventhandler-0012-ac25a2d8"></a>
### `EventHandlerBase ConnectEvent(Type eventType, IScriptFunction eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다.

<a id="member-boolean-disconnectevent-string-key-eventhandlerbase-eventhandler-0013-cfe55f87"></a>
### `boolean DisconnectEvent(string key, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다.

<a id="member-boolean-disconnectevent-type-eventtype-eventhandlerbase-eventhandler-0014-288624ca"></a>
### `boolean DisconnectEvent(Type eventType, EventHandlerBase eventHandler)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다.

<a id="member-void-sendevent-eventtype-sendevent-0015-6c400833"></a>
### `void SendEvent(EventType sendEvent)`
- 종류: `Methods` · 상속: `Service`
- 배지: 없음
- 설명: 이벤트를 발생시킵니다.

<!-- OFFICIAL_CONTENT_START postId=807 -->

<!-- OFFICIAL_INFO_START -->

<!-- OFFICIAL_INFO_END -->

[comment]: # ($API_Metadata_Start)

화면의 전체 또는 일부를 캡처하는 기능을 제공합니다.
# Methods
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p890--screenshoterror.md>ScreenshotError</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">CaptureFullScreenAsFileAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">fileName</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 전체를 캡처해 PNG 파일로 저장합니다. MobileShareService와 연동해 캡처 이미지를 공유할 때 사용합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다.<br/><br/>저장 경로<br/>* Windows: 내 PC > 사진 > MapleStory Worlds > 월드 ID > fileName.png<br/>* Mac: 홈 > 사진 > MapleStory Worlds > 월드 ID > fileName.png<br/>* Android: 내장 메모리 > Android > data > com.nexon.mod > files > MapleStory Worlds > Screenshots > 월드 ID > fileName_*.png<br/>* iOS: 내 파일 > 나의 iPhone > MapleStory Worlds > Screenshots > 월드 ID > fileName_*.png </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">CaptureFullScreenAsFileAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">fileName</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;ScreenshotError, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 전체를 캡처해 PNG 파일로 저장합니다. MobileShareService와 연동해 캡처 이미지를 공유할 때 사용합니다. 비동기로 수행되며, 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 저장 경로입니다. Windows PC, Mac 환경에서 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p890--screenshoterror.md>ScreenshotError</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1023--rawimage.md>RawImage</a></span></span> <span style="font-weight:bold">CaptureFullScreenAsPixelDataAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 전체를 캡처한 결과를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">CaptureFullScreenAsPixelDataAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad">func&lt;ScreenshotError, RawImage&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 전체를 캡처한 결과를 반환합니다. 비동기로 수행되며, 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 캡처 이미지입니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS 환경에서 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p890--screenshoterror.md>ScreenshotError</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">CaptureFullScreenToPhotoLibraryAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">fileName</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 전체를 캡처해 사진 갤러리에 PNG 파일로 저장합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, Mac, Android, iOS 환경에서 지원합니다.<br/><br/>저장 경로<br/>* Windows: 내 PC > 사진 > MapleStory Worlds > 월드 ID > fileName.png<br/>* macOS: 홈 > 그림 > MapleStory Worlds > 월드 ID > fileName.png<br/>* Android : 갤러리 > Maplestory Worlds 앨범<br/>* iOS : 사진 </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p890--screenshoterror.md>ScreenshotError</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">CaptureScreenRegionAsFileAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">fileName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">to</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 일부를 캡처해 PNG 파일로 저장합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">CaptureScreenRegionAsFileAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">fileName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">to</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;ScreenshotError, string&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 일부를 캡처해 PNG 파일로 저장합니다. 비동기로 수행되며, 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 저장 경로입니다. Windows PC, macOS 환경에서 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p890--screenshoterror.md>ScreenshotError</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1023--rawimage.md>RawImage</a></span></span> <span style="font-weight:bold">CaptureScreenRegionAsPixelDataAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">to</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 일부를 캡처한 결과를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">CaptureScreenRegionAsPixelDataAsync</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">to</span>, <span style="color:#3167ad"><span style="color:#3167ad">func&lt;ScreenshotError, RawImage&gt;</span></span> <span style="font-weight:normal">callbackFunction</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 일부를 캡처한 결과를 반환합니다. 비동기로 수행되며 저장을 완료하면 callbackFunction으로 전달된 함수가 호출됩니다. callbackFunction의 첫 번째 매개 변수는 에러 코드, 두 번째는 캡처 이미지입니다. 이미지의 픽셀 총 개수가 800x600 미만으로 자동 조정됩니다. 만약 캡처 영역이 너무 크면 축소된 이미지를 얻습니다. Windows PC, macOS 환경에서 지원합니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad"><a href=../enums/p890--screenshoterror.md>ScreenshotError</a></span></span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:bold">CaptureScreenRegionToPhotoLibraryAndWait</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">fileName</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">from</span>, <span style="color:#3167ad"><span style="color:#3167ad"><a href=../misc/p1019--vector2.md>Vector2</a></span></span> <span style="font-weight:normal">to</span>, <span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:normal">includeUI</span> = <span style="font-weight:normal">true</span>) <img src="../../assets/media/03bf46b433d3b79b-ClientOnly.svg" alt="ClientOnly" title="클라이언트 전용 함수입니다. 클라이언트에서만 호출됩니다." data-nodeid="4"> <img src="../../assets/media/a453c3790245b12e-Yield.svg" alt="Yield" title="수행하는 동안 스크립트 실행을 중단합니다." data-nodeid="4"> </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">화면 일부를 캡처해 사진 갤러리에 PNG 파일로 저장합니다. 저장을 완료하면 에러 코드와 저장 경로를 반환합니다. 수행하는 동안 스크립트 실행을 중단합니다. Windows PC, macOS, Android, iOS 환경에서 지원합니다. </td> </tr> </tbody> </table>

##### inherited from Service:

<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입의 이름이 key인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:bold">ConnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">IScriptFunction</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 연결합니다. 이 서비스에서 타입이 eventType인 이벤트가 발생하면, 핸들러로 통지받습니다. 핸들러는 event 매개 변수를 전달받습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../lua/p921--string.md>string</a></span></span> <span style="font-weight:normal">key</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입의 이름이 key인 이벤트와 핸들러와의 이벤트 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">boolean</span></span> <span style="font-weight:bold">DisconnectEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad">Type</span></span> <span style="font-weight:normal">eventType</span>, <span style="color:#3167ad"><span style="color:#3167ad">EventHandlerBase</span></span> <span style="font-weight:normal">eventHandler</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">타입이 eventType인 이벤트와 핸들러와의 연결을 끊습니다. </td> </tr> </tbody> </table>
<table style="width:100%;border-collapse:collapse; border-color:#ccc;border-spacing:0;border-style:solid;border-width:1px\"> <thead> <tr> <th style="background-color:#f0f0f0;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal"><span style="color:#3167ad"><span style="color:#3167ad">void</span></span> <span style="font-weight:bold">SendEvent</span>(<span style="color:#3167ad"><span style="color:#3167ad"><a href=../events/p1006--eventtype.md>EventType</a></span></span> <span style="font-weight:normal">sendEvent</span>)  </th> </tr> </thead> <tbody><tr> <td style="background-color:#fff;border-color:#ccc;border-style:solid;border-width:0px;color:#333;overflow:hidden;padding:10px 5px;text-align:left;vertical-align:top;word-break:normal">이벤트를 발생시킵니다. </td> </tr> </tbody> </table>

# Examples
#### CaptureFullScreenAsFileAndWait

```lua
-- 전체 화면을 캡쳐해 "Screenshot.png" 이름으로 이미지 파일을 저장합니다.
-- 리턴 값으로 캡쳐 결과를 나타내는 에러 코드와 파일이 저장된 전체 경로를 받을 수 있습니다.
local error, fullPath = _ScreenshotService:CaptureFullScreenAsFileAndWait("Screenshot")
  
if error == ScreenshotError.Success then
	log ("저장되었습니다. " .. fullPath)
end
```

#### CaptureScreenRegionAsFileAndWait
```lua
-- 특정 영역을 캡쳐해 "Screenshot.png" 이름으로 이미지 파일로 저장합니다.
-- 리턴 값으로 캡쳐 결과를 나타내는 에러 코드와 파일이 저장된 전체 경로를 받을 수 있습니다.
local startPixel = Vector2(100, 100)
local endPixel = Vector2(900, 900)
local error, fullPath = _ScreenshotService:CaptureScreenRegionAsFileAndWait("Screenshot", startPixel, endPixel)
  
if error == ScreenshotError.Success then
	log ("저장되었습니다. " .. fullPath)
end
```

# SeeAlso
* <span style="color:#3167ad"><a href=p1031--mobileshareservice.md>MobileShareService</a></span>
* [스크린샷 촬영 및 공유하기](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p756.md)
* [스크린샷과 동적 스프라이트](../../../MapleStoryWorldsOfficialDocs/docs/01-basic/p829.md)

[comment]: # ($API_Metadata_End)


<!-- OFFICIAL_CONTENT_END postId=807 -->
