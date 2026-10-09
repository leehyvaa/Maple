# 시설 업그레이드 효과 아이콘

스카우트본부·치료소 업그레이드 팝업(`FacilityManagementUI` `FacilityDialog/Panel/Upgrade`)의 효과 행 아이콘 5종.
하늘색 원형 배지 + 흰 글리프 한 개로 통일해, 행 왼쪽 40×40에서도 읽히게 했다.

- `raw/`: Codex CLI 내장 image_gen 생성 원본 (`codex exec --enable image_generation`, 2026-10-09).
- `process_assets.py`: 원본의 원형 배지를 잘라 128×128 PNG로 만든다(바깥 알파 잔상 제거).
- `manifest.json`: 등록 RUID(그룹 `D3vBO`, sprite/etc)와 `PresentationAssetData` 키의 정본.
- 적용: `tools/msw/builders/lib/facility_upgrade_dialog_ui.cjs`(UI 저작), `FacilityClinicUILogic.RenderUpgrade`(행별 아이콘).

| id | 용도 | 글리프 |
|---|---|---|
| time | 스카우트 시간 · 중상 치료 시간 | 모래시계 |
| discount | 즉시완료 할인 | % 가격표 |
| potential | 잠재력 N 이상 확률 | 반짝이 별 + 위 화살표 |
| slots | 스카우트 슬롯 | 2×2 격자 |
| preference | 성장 선호 보너스 | 새싹 + 위 화살표 |

생성 프롬프트 요지: 정사각 1:1, 투명 배경, 글자 없음. 캔버스의 약 88%를 채우는 원형 배지(하늘색 #5B8FD6→#3E6DB5, 남색 외곽선 #1F3355, 부드러운 베벨) 안에 굵은 흰 글리프 하나. 다섯 장은 글리프만 다르다.
