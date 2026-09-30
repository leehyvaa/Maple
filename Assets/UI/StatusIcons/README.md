# 공용 버프·디버프 아이콘

공식 MSW 스킬 아이콘의 작은 픽셀 크기·색상 외곽선·단계별 명암을 참고한 **공용 효과 아이콘 16종 + 기본 대체용 2종**입니다. 기존 스킬 ID의 전용 아이콘을 우선 사용합니다. 약화와 주는 피해량 감소는 WEAKEN 그림을, 취약과 입는 피해량 증가는 VULNERABLE 그림을 공유합니다. 효과 ID·이름·계산·중첩·해제 규칙은 각각 유지합니다.

정본은 `icon_policy.json`입니다. 미사용 공격/방어/개별 스탯 원화와 중복된 전용 그림 23종을 활성 파일·카탈로그에서 제거했습니다. 기존 그룹 업로드의 RUID만 manifest의 `retiredResources`에 기록하며, 새 빌드가 해당 그림을 사용하거나 재생성하지 않습니다. HEALING_DONE_DOWN은 이전 음수 회복 효과 표시와 호환되도록 기본 디버프 그림을 사용하며 일반 목록에 표시하지 않습니다.

- 원본: 고유스킬 공식 아이콘 50종을 참고해 내장 `imagegen`으로 개별 제작한 32×32 RGBA PNG. 얇은 둥근 사각 테두리·밝은 내부 배경·큰 중심 그림·픽셀 명암을 맞췄으며 바깥 모서리는 투명합니다. 생성 문구는 `manifest.json`에 보존합니다. 이전 수작업 SVG와 재생성 스크립트는 폐기했습니다. 수정 시 PNG를 참조해 `imagegen`으로 편집하고 다시 그룹에 등록합니다.
- 등록: 그룹 **D3vBO**, `sprite/skill`. 실제 RUID와 파일 경로는 `manifest.json`입니다.
- 연결: `apply_catalog.py` → `PresentationAssetData.csv`·`PresentationAssetVariantData.csv`(PC/모바일)·`CombatStatusPresentationData.csv`·로케일. 표시 카탈로그만 등록하며 새 스킬이나 게임 효과를 만들지 않습니다.
- 표시: `PartyStatusHudUI`의 4열×2행 상태 슬롯, 원색 `ImageType.Simple`. 탐험은 남은 던전 틱과 대상 대원을 판정하고, 전투는 SPAWN 이후 초기 상태 cue부터 표시합니다.
- HTML: `GameCatalog/index.html` 스킬 탭의 **공용 버프 · 디버프 아이콘** 16개 카드. 그림별 사용 효과를 표시하며 기본 대체용 2종은 일반 목록에서 숨깁니다. 오프라인에서도 활성 원본 PNG를 사용합니다.

그림을 수정하면 해당 그룹 RUID의 리소스를 갱신하고 manifest와 카탈로그를 함께 맞춥니다. 다른 그룹·개인 저장소에 등록하지 않습니다.

현재 18종의 Maker 실제 로드와 32×32 크기를 확인했습니다. 공용/별칭 HUD 조회 21개가 해당 그룹 RUID와 일치하며, HTML의 공개 16개는 모두 정상 로드되고 공용 사용 문구를 표시합니다.
