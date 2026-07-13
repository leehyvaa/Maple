# DungeonExplorers M2 — Phase 16 이적시장·우편함

## 목표

성장 캐릭터를 다른 탐험대로 순환시키는 경매를 제공하면서, 방출자에게 낙찰금이 흘러가는 유저 간 자본 이동은 차단한다. 은퇴→교관 흐름은 그대로 유지하고 방출을 독립 생애주기로 추가한다.

## 확정 규칙

- 방출 즉시 육성도 기반 시스템 고정 보상을 1회 지급한다.
- 유저 방출 매물은 무입찰 기준 7일 보존한다.
- 첫 유효 입찰부터 고정 24시간 경매를 진행하고 추가 입찰로 연장하지 않는다.
- 7일 무입찰이면 캐릭터를 영구 삭제한다.
- 최고 입찰자는 마감 후 캐릭터 소유권을 얻고, 방출자는 이적 완료 우편만 받는다.
- 낙찰금은 시스템에 귀속한다. 상위 입찰에 밀린 금액은 전액 환불한다.
- UTC 날짜마다 시스템 성장 캐릭터 5명을 생성한다. 24시간 뒤 무입찰 매물은 교체한다.
- 시스템 캐릭터는 성장된 레벨/스탯/승급과 하급~상급 스킬을 가질 수 있으나 장비는 없다.

## 구현 체크리스트

- [x] 순수 전역 market state와 deadline 처리
- [x] Published CAS / Maker memory 저장 어댑터
- [x] reserve→local save→activate 방출 saga
- [x] 접속/조회 시 미완료 방출을 재활성화하는 player release outbox
- [x] 로스터·3소대·장비 바인딩·pending job 정리
- [x] 고정 방출 보상과 시작가 분리
- [x] escrow 차감, 동일 입찰자 차액 증액, outbid 환불 entitlement
- [x] 마감 acquisition과 새 로컬 characterId 발급
- [x] seller mail outbox, 읽음, 30일 만료
- [x] UTC 일일 5명 deterministic 생성
- [x] 원정대 운영실 이적시장·우편함 메뉴
- [x] 이적시장/우편함 독립 UI와 88px 터치 계약
- [x] 기존 은퇴 옆 방출 견적·확인 UI
- [x] Bridge RPC와 함수별 rate limit
- [x] UI 계약 17→19 화면

## RPC

| RPC | 역할 |
|---|---|
| `RequestGetMarketReleaseQuote` | 선택 캐릭터의 방출 가능 여부·고정 보상·시작가 조회 |
| `RequestReleaseCharacter` | expectedVersion 기반 방출 saga 실행 |
| `RequestQueryTransferMarket` | 만료 처리·entitlement 반영 후 공개 매물 조회 |
| `RequestPlaceTransferBid` | 최소가·소유자·잔액·CAS 검증 후 입찰 |
| `RequestGetMarketMailbox` | 만료 처리 후 우편 조회 |
| `RequestReadMarketMail` | 우편 읽음 상태 변경 |

## 저장·복구

- 전역 매물은 listing ID를 stable key로 사용한다.
- 오프라인 승자/방출자의 UserDataStorage를 직접 수정하지 않는다.
- refund/acquisition은 PENDING→로컬 저장→ACK 순서로 처리한다.
- 방출 중 로컬 제거/지급/저장이 실패하면 로컬 payload를 되돌리고 reserved listing을 취소한다.
- 클라이언트 공개 DTO에서 ProfileCode와 내부 bidder 식별자를 제거한다.

## Maker 검증 결과 — 2026-07-13

- `M2-MARKET CORE_OK releasePayout=13076 startPrice=21960 firstBid24h=true refund=true acquisition=1 mail=1 noBid7dDelete=true daily=5 dailyAward=true sellerBidProceeds=0 equipment=false`
- `M2-PH11 NAV_OK screens=19 states=6 ... touch=88 contracts=true`
- 원정대 운영실에서 이적시장·우편함 진입과 복귀 확인.
- 이적시장에 시스템 일일 매물 5명, 남은 시간, 상세 스탯/스킬, 장비 없음, 최소 입찰가 표시 확인.
- 빈 우편함의 `mails=[]` 응답 직렬화와 EMPTY 화면 확인.
- 시설·직업 화면에서 서버 방출 견적, 고정 보상/시작가 분리 안내, 취소 확인.
- 실제 캐릭터 방출과 실제 메소 입찰은 사용자 저장을 파괴/소비하므로 pure probe로 검증하고 Maker 계정에는 실행하지 않음.

## 남은 Release 검증

- [ ] Published/Private Release 2계정 동시 입찰 CAS
- [ ] 실제 24시간/7일 deadline과 서버 재시작 복구
- [ ] 재접속 후 outbid 환불과 낙찰 acquisition ACK
- [ ] 방출자 우편 도착·읽음·30일 만료
- [ ] 실제 모바일 기기 텍스트/터치 QA
