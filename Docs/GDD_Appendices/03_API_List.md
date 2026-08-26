# 부록 03. 네트워크와 Player Bridge 계약

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 Client↔Server 요청 경계를 정의한다. API 이름의 존재만으로 기능 완료를 주장하지 않는다.

## 1. 통신 구조

```text
ClientOnly UI
→ Local Player의 GameRequestBridgeComponent
→ @ExecSpace("Server") Request method
→ sender·load·rate limit·소유권·version·멱등성 검증
→ ServerOnly domain mutation 또는 simulation
→ 대상 사용자 @ExecSpace("Client") result
→ Client cache와 UI 갱신
```

- UI Entity에 Server·ServerOnly·Sync mutation을 두지 않는다.
- 서버는 UI Entity를 참조하지 않는다.
- Client는 피해량, 보상, 가격, 완료 시각, seed, ProfileCode를 확정해 보내지 않는다.
- 가변 payload는 크기와 field allow-list를 검증한 JSON string으로 전달한다.
- 결과는 호출부 마지막 UserId로 소유 Client 한 명에게만 보낸다.

## 2. 공통 요청 규칙

| 값 | 용도 |
|---|---|
| requestId | 조회 응답 correlation |
| clientActionId | mutation 재시도 멱등 key |
| expectedVersion | Run·소대·인벤토리 등의 낡은 요청 차단 |
| characterId / squadId / runId / jobId | 서버 cache의 소유권과 allow-list 검증 |

같은 `clientActionId`와 같은 fingerprint의 요청은 기존 결과 의미를 반환한다. 같은 ID를 다른 operation에 재사용하면 거절한다.

## 3. 서버 검증 순서

1. `senderUserId == PlayerComponent.UserId`
2. Player data load gate
3. Request별 rate limit
4. action ID 형식과 중복 fingerprint
5. payload 크기, 타입, ID allow-list
6. 캐릭터·소대·Run·Job의 ProfileCode 소유권
7. expectedVersion
8. 현재 상태에서 operation 허용 여부
9. 재화, 편성 인원, 탐험·작업 lock
10. ServerOnly 처리
11. dirty generation과 결과 기록
12. 대상 Client 응답

실패한 단계가 있으면 뒤 단계의 mutation을 실행하지 않는다.

## 4. 공통 결과

모든 기능 결과는 다음 의미를 제공한다.

| 필드 | 설명 |
|---|---|
| operation | 처리한 기능 이름 |
| ok | 성공 여부 |
| code | 기계 판독 결과 |
| messageKey | Client 번역용 key |
| payloadJson | 개인정보와 미발견 정보를 제거한 snapshot 또는 delta |
| currentVersion | 관련 도메인의 최신 version |

Server는 localized 문장을 저장하거나 조립하지 않는다. Client는 실패 시 code와 최신 snapshot을 기준으로 화면을 복구한다.

## 5. 현재 operation 그룹

### 5.1 로드·편성

- 플레이어 cache 조회
- 일반 3인 편성 프리셋 저장
- 레이드는 출전 시 3인을 즉석 편성하고, 챔피언십은 운영실에서 A 또는 B 트랙 9인 명단을 제출
- 장비 장착·해제와 성장방침 변경

소대 저장은 보유 대원, 중복, 작업·탐험 lock, 소대 version을 다시 검사한다.

### 5.2 수동 탐험

- 선택한 소대와 dungeonId로 Run 시작
- 노드 이동·정찰·대기·조우 선택
- 전투·미니게임 결과 제출과 다음 정지점 진행
- 비상 탈출과 정산 결과 수령

ProfileCode당 진행 중 수동 Run은 하나다. 다른 소대가 수동 탐험 중이면 새 수동 시작은 거절하지만 조건을 만족하는 자동 탐험 선택은 유지한다.

### 5.3 자동 탐험

- 소대별 파견 시작
- 소대별 상태 조회
- 완료 결과 계산·수령
- 시작 전 상태로 취소
- 보유 가속권 사용

자동 탐험의 완료 UTC와 결과는 서버가 계산한다. Client가 남은 시간이나 완료 여부를 확정하지 않는다.

### 5.4 대원·시설·성장

- 스카우트, 치료, 승급, 은퇴 작업
- 방출 견적과 방출 확정
- 이름·외형·성격·교관 성향 변경
- 스킬 선택, 성장 소모품, 각인과 부상 치료

탐험 중인 대원은 충돌하는 변경을 거절한다.

### 5.5 이적시장·우편함

- 시장 명단 조회
- 캐릭터 방출 등록
- 입찰과 escrow 처리
- 마감 정산과 소유권 이전
- 우편 조회와 읽음 처리

방출자는 고정 방출 보상만 받고 낙찰금은 받지 않는다. 입찰·환불·낙찰은 서버 저장이 확인된 뒤 Client에 표시한다.

### 5.6 연맹·시즌

- 공개 snapshot 조회
- 연맹 가입·기여·공동 목표·대항전
- 시즌 등록·조회·보상

### 5.7 차원 결정 충전·차원 결정 상점·원정 보급

- `RequestGetShop(requestId)`: 서버 카탈로그와 현재 `dimension_crystal`·`expedition_token`, 보유 편의 아이템을 조회합니다.
- `RequestPurchaseShopProduct(productId, clientActionId)`: 가격·통화·지급량을 받지 않고 서버 카탈로그의 `productId`만 구매합니다.
- 구매는 sender/rate limit/action fingerprint/잔액/보유 상한을 검증하고 Resources·Characters 저장 성공 뒤에만 성공 응답을 보냅니다.
- 실제 출시 캐시 결제 영수증은 Client 구매 요청과 분리된 ServerOnly entitlement 경계에서 검증·지급합니다. Maker 테스트에서는 게시 월드 경제와 분리된 테스트 캐시만 사용합니다.

다른 사용자의 원본 저장이나 개인 식별자는 응답 payload에 포함하지 않는다.

### 5.8 계정 오디오·표시 설정

- `RequestSetAudioSettings(bridge, masterVolume, bgmVolume, sfxVolume, requestId)`: 세 음량을 `Resources.audioSettings`에 원자 저장한다. Client가 최종 믹스 결과를 보내지 않는다.
- `RequestSetDisplaySettings(bridge, reducedMotion, requestId)`: 감소 모션만 `Resources.displaySettings`에 저장한다. 접근성 값을 `audioSettings`에 섞지 않는다.
- 두 요청 모두 sender/rate limit/tracked `requestId`를 거치며 실패 시 서버 snapshot으로 화면을 복구한다.

## 6. 오류와 복구

| code 계열 | Client 처리 |
|---|---|
| AUTH / NOT_OWNER | mutation 중단, 소유 snapshot 재조회 |
| LOAD_NOT_READY | loading 유지 후 bounded 재조회 |
| RATE_LIMITED | 입력 잠금 해제 후 안내 |
| INVALID_PAYLOAD / INVALID_ACTION | 현재 화면 유지, 서버 상태 재조회 |
| VERSION_STALE | 최신 version과 가능한 행동으로 다시 렌더링 |
| ACTION_DUPLICATE | 기존 결과 사용, 재적용 금지 |
| RUN_BUSY / JOB_BUSY | 중복 입력 차단 |
| STORAGE_UNAVAILABLE | 성공 표시 금지, 저장 상태 확인 후 재시도 |

timeout 뒤 mutation을 새 action ID로 자동 반복하지 않는다. 먼저 서버 snapshot을 조회해 기존 요청의 적용 여부를 확인한다.

## 7. 탐험 권위

- 수동 명령 한 번은 다음 사용자 선택, replay, 미니게임, 조우, 정산 중 하나의 정지점까지 진행한다.
- 자동 탐험은 출전 시 고정한 소대·던전·경쟁 소대 snapshot으로 전체 진행을 계산한다.
- 다른 소대는 공개 사용자 snapshot과 생성 snapshot을 섞어 구성한다.
- 전투와 이동 판정은 Client frame, 애니메이션 완료, UI 버튼 상태에 의존하지 않는다.

## 8. 검증 기준

- 다른 사용자가 Player Bridge를 호출했을 때 상태가 변하지 않는지 확인한다.
- 같은 action 재전송과 stale version이 이중 진행·이중 지급을 만들지 않는지 확인한다.
- 수동 1개 제한과 소대별 자동 탐험이 동시에 올바르게 적용되는지 확인한다.
- 자동 취소 후 보상·완료 기록·대원 lock이 남지 않는지 확인한다.
- result payload와 로그에 ProfileCode, seed, 전체 저장 JSON이 없는지 확인한다.
