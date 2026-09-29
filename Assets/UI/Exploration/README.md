# 탐험 흔적 이미지

- `footprints.png`: 투명 배경의 발자국 한 쌍. 내장 ImageGen으로 생성.
- 등록 RUID: `dfed2717bb6944e880a4c982925f3c8b` (sprite / etc, 그룹 리소스 저장소). 이전 개인 계정 RUID `d6472fa5…`는 그룹 월드에서 Unauthorized라 교체했다.
- 소비: `tools/msw/builders/patch_exploration_journal_ui.cjs`의 FootprintLayer/Template.
- 알려진 노드에 배지를 표시하고, 방향까지 파악한 경우 알려진 간선에만 회전·반복 배치한다.

생성 프롬프트:

> Generate a game UI sprite asset: a single pair of small boot sole footprints, viewed exactly from above, toes pointing straight UP, left footprint slightly ahead of right. Warm pale ivory / muted sand silhouettes with a few simple sole tread cutouts. Clean hand-painted cartoon fantasy dungeon map icon, readable at 24 pixels, no outlines around the canvas. Centered in square canvas with modest transparent margin, both soles occupy central 75 percent, perfectly transparent background, no floor, no shadows, no glow, no text, no border, no other symbols. PNG with alpha. Intended to tint and rotate along paths on a dark exploration map.
