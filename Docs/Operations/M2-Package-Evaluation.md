# M2 공식 패키지 평가

평가일: 2026-07-12

현재 프로젝트는 Player Entity에 8개 stable key를 모아 generation 단위로 저장하고, 모든 보상에 operation ID를 사용한다. 공식 패키지는 별도 PlayerDBManager, UserDataStorage 이름, UI UUID를 추가하므로 자동 설치하지 않는다.

| 패키지 | 활용 후보 | 현재 결정 |
|---|---|---|
| ranking-advanced | Champions score board와 season reward | SortableDataStorage/SharedMemory 읽기 모델만 후보. 정확한 rank 보상이 아니라 score 보상만 사용한다. 기존 저장과 분리한다. |
| mail | 운영 보상과 개별 복구 지급 | 첨부 아이템 callback을 기존 Inventory operation ID 어댑터 뒤에 연결할 때만 도입한다. |
| game-event | 주간 변이 schedule과 긴급 비활성화 | schedule 상태 Awaiting→Preview→Active→Grace→Close 개념만 채택. 기존 Run snapshot에는 mutation version을 고정한다. |
| shop/worldshop | 외형·편의 상품 | MSW WorldShopService 처리와 서버 callback을 사용할 때만 도입. Champions snapshot에서 paidPower는 항상 0이다. |

공통 조건:

- `PlayerEntityAuthorityCheck=true` 유지
- package DataStorage 이름과 기존 8-key 이름 충돌 금지
- sample 단축키/UI/PlayerDBManager는 그대로 복사하지 않음
- 보상 callback은 기존 operation ID와 서버 검증을 통과한 뒤 적용
- 한 번에 패키지 하나만 Private Release에서 검증

