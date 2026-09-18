# 03-blue-soft-volume 리디자인 시안

`03-blue-soft-volume.png`를 공통 테마 레퍼런스로 사용해 6개 화면을 각각 2가지 방향으로 만들었습니다.

- `layout`: 기존 화면의 정보와 주요 배치를 최대한 유지한 리스킨 방향
- `improved`: 같은 기능과 문구를 유지하면서 모바일 터치 흐름과 정보 계층을 다시 정리한 방향

## 시안 목록

| 화면 | 기존 배치 유지 | 개선 레이아웃 |
|---|---|---|
| 던전 선택 | `01-dungeon-select-layout.png` | `01-dungeon-select-improved.png` |
| 던전 상세 선택 | `02-dungeon-detail-layout.png` | `02-dungeon-detail-improved.png` |
| 출전 대원 선택 | `03-squad-select-layout.png` | `03-squad-select-improved.png` |
| 탐험 내부 | `04-exploration-layout.png` | `04-exploration-improved.png` |
| 창고 | `05-inventory-layout.png` | `05-inventory-improved.png` |
| 즉시 보상 | `06-reward-layout.png` | `06-reward-improved.png` |

탐험 화면은 원본 좌표를 고정한 재시안도 추가했습니다.

- `04-exploration-fixed-layout-01.png`
- `04-exploration-fixed-layout-02.png`
- `04-exploration-fixed-layout-03.png`

세 파일은 원본의 좌측 파티 오버레이, 중앙 숲 화면, 우측 3×4 가방, 하단 탐험 로그 위치를 유지하고, 기존 `04-exploration-improved`에서 선택한 가방·로그 패널 스타일만 반영한 버전입니다.

## 추가 10개 화면

| 화면 | 기존 배치 유지 | 개선 레이아웃 |
|---|---|---|
| 캐릭터 개요 | `07-character-detail-layout.png` | `07-character-detail-improved.png` |
| 성장방침 편집 | `08-growth-policy-layout.png` | `08-growth-policy-improved.png` |
| 캐릭터 기록 | `09-character-record-layout.png` | `09-character-record-improved.png` |
| 스카우트본부 | `10-scout-headquarters-layout.png` | `10-scout-headquarters-improved.png` |
| 임무와 업적 | `11-missions-achievements-layout.png` | `11-missions-achievements-improved.png` |
| 이적시장 | `12-transfer-market-layout.png` | `12-transfer-market-improved.png` |
| 치료소 | `13-clinic-layout.png` | `13-clinic-improved.png` |
| 설정 | `14-settings-layout.png` | `14-settings-improved.png` |
| 원정대 상점 | `15-squad-shop-layout.png` | `15-squad-shop-improved.png` |
| 외모 변경 | `16-appearance-change-layout.png` | `16-appearance-change-improved.png` |

## 공통 스타일

깊은 데님 네이비 헤더, 차가운 아이보리 패널, 먼지 낀 블루그레이 볼륨 버튼, 얇은 실버 블루 테두리, 빈 공간의 절제된 삼각 패싯, 앰버 선택 상태와 빨간 위험 액션을 사용했습니다. 픽셀 아트 캐릭터와 몬스터의 색은 유지했습니다.

이 파일들은 UI 구현 파일이 아니라 화면 구성과 시각 방향을 확인하기 위한 래스터 목업입니다. 실제 `.ui`에 적용할 때는 문구와 아이콘의 위치를 최종 해상도에 맞춰 다시 배치해야 합니다.
