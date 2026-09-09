# 탐험 로딩 이미지

2026-09-10 내장 `image_gen.imagegen`으로 생성. `forest/lava/snow/ruins/underwater.png`는 1672×941, `bar.png`는 2172×724 투명 PNG 원본이다. MSW 그룹 `D3vBO` 리소스를 사용하며 RUID는 `manifest.json`에 기록한다.

## 생성 프롬프트

공통: 16:9 MapleStory chibi Korean RPG loading illustration, crisp outlines, rich cinematic environment, blond blue-cloaked warrior, auburn green-hood archer, white-haired purple-hat mage, black-haired red-scarf thief; bottom 16 percent quiet dark foreground for tip/progress overlay; no text, UI, logo or watermark. 숲 그림을 이후 네 장의 캐릭터·화풍 참조로 사용했다.

- Forest: party exploring moss-covered roots toward an immense hollow tree dungeon; emerald foliage, sunlight, magical motes and tiny orange mushroom creatures.
- Lava: party comically surprised by an erupting volcano, safely on basalt ledge; orange sparks, lava rivers, purple sky; mage clutches hat and thief points back.
- Snow: party crossing snow toward an ancient ice palace; blue glaciers, golden sunrise and aurora, winter clothing and tiny snowman creatures.
- Ruins: party walking toward ancient temple across cracked causeway; broken guardians, fallen columns, violet runes and sunset dust rays.
- Underwater: party swimming weightlessly toward sunken temple, magical breathing bubbles, floating scarves, fish, coral, turquoise light shafts and sapphire depths.
- Bar: one wide thin fully filled cyan crystal strip, pale gold bevel, restrained glow, transparent alpha background, no text or frame; left-edge anchored width animation in game.

테마 RUID/이름 키는 `LoadingScreenData.csv`, 팁 목록은 `LoadingTipData.csv`, 번역 문구는 `LocaleAdventureData.csv`의 `ui.loading.*`를 편집한다. 배치·로딩바 리소스는 `tools/msw/builders/build_illustrated_loading_ui.cjs`를 통해 수정한다. 데이터 생성기는 초기 콘텐츠 재생성용이므로 수동으로 수정한 팁을 보존하려면 다시 실행하지 않는다.
