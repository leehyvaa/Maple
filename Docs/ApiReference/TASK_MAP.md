# Task Map

API 자료 전체를 한꺼번에 읽지 마세요. 작업 질문에서 가장 좁은 진입점을 고릅니다.

| 필요한 정보 | 첫 진입점 | 다음 동선 |
|---|---|---|
| 정확한 심볼 이름을 앎 | [SYMBOL_INDEX.md](SYMBOL_INDEX.md) | 해당 `api/.../p<ID>--slug.md`의 빠른 사실과 필요한 멤버 앵커 |
| 메서드·프로퍼티·이벤트·로그 ID | [MEMBER_INDEX.md](MEMBER_INDEX.md) | 일치하는 앵커 → 같은 파일의 전체 원문 |
| Component/Event/Service 등 범주 탐색 | [CATEGORY_INDEX.md](CATEGORY_INDEX.md) | 범주 안의 심볼 하나 |
| 상속 API의 출처 확인 | [INHERITANCE_INDEX.md](INHERITANCE_INDEX.md) | base type → 파생 심볼 원문 |
| 기계적 검색·도구 처리 | `_meta/members.jsonl`, `_meta/symbols.jsonl` | page/anchor 필드로 파일 하나만 열기 |

공식 사이트는 로컬 캡처 이후 변경 여부를 확인하거나, 로컬 원문으로 해결되지 않는 경우에만 엽니다.

## 주제별 시작 심볼

- 유저: [`UserService`](api/services/p311--userservice.md)
- 저장: [`DataStorageService`](api/services/p309--datastorageservice.md)
- 입력: [`InputService`](api/services/p306--inputservice.md)
- UI: [`UILogic`](api/logics/p294--uilogic.md)
- 물리: [`PhysicsSimulatorComponent`](api/components/p777--physicssimulatorcomponent.md)
- 카메라: [`CameraService`](api/services/p314--cameraservice.md)
- 사운드: [`SoundService`](api/services/p316--soundservice.md)
- 룸: [`RoomService`](api/services/p1032--roomservice.md)
- HTTP: [`HttpService`](api/services/p805--httpservice.md)
- 엔티티: [`Entity`](api/misc/p320--entity.md)
- 맵: [`MapComponent`](api/components/p358--mapcomponent.md)
- 로컬라이징: [`LocalizationService`](api/services/p307--localizationservice.md)
- 타이머: [`TimerService`](api/services/p303--timerservice.md)
