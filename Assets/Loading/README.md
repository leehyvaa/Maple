# 탐험 로딩 이미지

2026-09-11 사용자가 선택한 3장의 원본 PNG를 MSW 그룹 `D3vBO`에 sprite/background로 등록했다. 모두 1672×941이며 리사이즈나 재생성 없이 등록했다. RUID와 원본 경로는 `manifest.json`이 정본이다.

| 던전 테마 | 원본 | 배포 이미지 |
|---|---|---|
| FOREST | SourceAssets/party_10_forest.png | forest.png |
| SNOW | SourceAssets/party_08_snow.png | snow.png |
| RUINS | SourceAssets/party_10_ruins.png | ruins.png |
| LAVA / CANYON | 루인10 임시 공유 | ruins.png |

기존 5개 배경 RUID는 로딩 카탈로그와 UI 기본값에서 제외했다. 원격 저장소의 이전 리소스는 삭제하지 않았다. 현재 5개 테마가 고유 이미지 3장을 사용하며, 최초 실행의 기존 테마 무작위 선택 방식은 유지한다. 따라서 최초 실행에서 유적 이미지가 선택될 확률은 3/5이다.

배경의 글자·팁·진행바는 이미지에 합성하지 않고 기존 IllustratedLoadingUI에서 별도로 표시한다. 기존 bar.png와 bar RUID는 유지한다.

이미지는 내장 image_gen.imagegen으로 생성한 리뷰 결과다. 세부 생성 기록은 SourceAssets의 review_20260911_party_v8 및 review_20260911_party_v10/prompts.json을 참조한다. 모델 버전은 내장 도구에서 노출하지 않는다.

교체 시 LoadingScreenData.csv, manifest.json, 이 폴더 PNG, write_loading_catalogs.cjs 기본값, build_illustrated_loading_ui.cjs 및 IllustratedLoadingUI의 기본 숲 RUID를 함께 갱신한다. 기존 팁 보존을 위해 전체 카탈로그 생성기는 이번 교체에 실행하지 않았다.

## 화면 크기별 자동 선택

로딩 배경은 `phoneRuid`(960×540)·`tabletRuid`(1280×720)·원본 `ruid`(1672×941)를 화면 크기에 따라 3단계로 선택한다. 유효 가로폭은 min(ScreenWidth, ScreenHeight×16/9)이며 첫 선택은 1440px 이하 PHONE, 1440px 초과·1840px 미만 TABLET, 1840px 이상 ORIGINAL이다. 표시 중 0.2초마다 크기를 확인하고 약 0.3초 이상 안정된 뒤 PHONE→TABLET는 1560px 초과, TABLET→PHONE은 1320px 미만에서 교체한다. ORIGINAL 승급은 1880px 이상, ORIGINAL에서 축소본으로 전환은 1760px 미만이다(1320px 미만이면 PHONE으로 직접 전환). 새 이미지를 preload한 뒤 교체하며 실패하면 기존 이미지를 유지하고 2초 후 재시도한다. 세션·크기 변경으로 오래된 응답을 무효화하고 팁·진행률·최소 표시시간은 초기화하지 않는다.

축소본 6장의 등록 정보는 manifest.json의 registeredVariants 및 themes[].variants에 기록한다. 기본 UI 이미지도 PHONE 숲 버전이며, 원본 RUID는 큰 화면의 ORIGINAL 단계 및 축소본 열이 비어 있을 때 호환용으로 사용한다.
