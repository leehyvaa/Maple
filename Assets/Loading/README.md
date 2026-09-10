# 탐험 로딩 이미지

2026-09-11 내장 `image_gen.imagegen`으로 배경 5장을 새로 생성하고 MSW 그룹 `D3vBO`에 업로드했다. `forest/lava/snow/ruins/canyon.png`는 각각 1672×941 원본이다. 모델 버전은 내장 도구에서 노출하지 않아 특정 버전으로 기록하지 않는다. 새 RUID는 `manifest.json`에 기록한다. 기존 4개 배경 PNG는 교체했고, 이전 수중 PNG는 제거했다. 기존 협곡 공식 리소스 대신 새 협곡 일러스트를 연결했다. 이전 원격 에셋 자체를 삭제하지는 않았다.

배경에 글자나 로딩바를 합성하지 않는다. 하단 약 18%를 낮은 디테일 영역으로 남기고, 기존 `IllustratedLoadingUI`가 팁·진행바·퍼센트를 별도로 표시한다. `bar.png`는 기존 2172×724 투명 PNG를 유지한다. 생성 요청 해상도와 관계없이 반환된 실제 배경 해상도는 위 수치이며 업스케일하지 않았다.

## 생성 프롬프트

공통 프롬프트 방향: 16:9 MapleStory promotional splash illustration, crisp dark colored outlines, clean cel shading, large expressive eyes, squat 2-to-3-head chibi characters, blond blue-cloaked warrior, auburn green-cape archer, lavender-haired purple pointed-hat mage. Large foreground characters and readable expressions; bottom 18 percent quiet low-detail ground for separate tooltip above live progress bar. No text, UI, logo, watermark, photorealism, 3D or realistic microtextures. 사용자 첨부 메이플스토리 이미지를 화풍 기준으로 요청했다.

- Forest: large archer parting leaves, mage delighted by a floating forest spirit, warrior looking toward a hollow-tree doorway; mint and yellow greens, cartoon foliage and mushroom creatures.
- Lava: three explorers comically startled by a distant eruption on a safe basalt ridge; warrior raises shield, mage grips hat, archer looks back; orange lava and purple smoke.
- Snow: warrior leading across a snowbank, archer startled by a round snow creature, mage laughing with glowing staff; turquoise ice arch and distant palace, soft aurora.
- Ruins: archer beckons viewer along broken causeway, mage studies crystal compass, warrior points toward distant temple; broken guardian head, floating stones and turquoise/sandstone colors.
- Canyon: three explorers cross a narrow windy ledge with safety rope; warrior reaches back, mage holds hat, archer holds rope; red sandstone gorge and distant rope bridge.
- Bar: one wide thin fully filled cyan crystal strip, pale gold bevel, restrained glow, transparent alpha background, no text or frame; left-edge anchored width animation in game.

테마 RUID/이름 키는 `LoadingScreenData.csv`, 팁 목록은 `LoadingTipData.csv`, 번역 문구는 `LocaleAdventureData.csv`의 `ui.loading.*`를 편집한다. 배치·로딩바 리소스는 `tools/msw/builders/build_illustrated_loading_ui.cjs`를 통해 수정한다. 데이터 생성기는 초기 콘텐츠 재생성용이므로 수동으로 수정한 팁을 보존하려면 다시 실행하지 않는다.
