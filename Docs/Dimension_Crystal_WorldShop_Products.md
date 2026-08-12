# 차원 결정 월드샵 상품 등록표

MSW 월드 `ce68c2b7c6484eaa9b7651ffbf40fccb`에 2026-08-13 등록된 실제 월드 아이템과 게임 카탈로그의 연결표다. `productId`는 임의로 바꾸면 안 되며, 월드샵의 **ID 복사** 값과 항상 같아야 한다.

| 차원 결정 | 월드 코인 | 개당 월드 코인 | 기준가 대비 할인 | 첫 구매 지급 | MSW productId |
|---:|---:|---:|---:|---:|---|
| 2 | 100 | 50.0 | 0% | 4 | `1BFMEVQ54` |
| 8 | 400 | 50.0 | 0% | 16 | `DCW2GCWB3` |
| 35 | 1,600 | 45.71 | 8.57% (목표 8%) | 70 | `RNVS9ZA2E` |
| 82 | 3,600 | 43.90 | 12.20% (목표 12%) | 164 | `BGA2UUQ8N` |
| 125 | 5,200 | 41.6 | 16.8% | 250 | `3CXXH0I1H` |
| 250 | 10,000 | 40.0 | 20% | 500 | `GX06MGNN4` |

## 동작 계약

- 원화 환산 기준은 `10,000 월드코인 ≈ 75,000원`(`1코인 ≈ 7.5원`)이다.

- 결제 가능한 상품은 `ShopProductData.csv`에서 `category=CHARGE`, `currencyKey=world_coin`, `grantKind=WALLET`, `walletKey=dimension_crystal`인 위 6개뿐이다.
- 첫 구매 혜택은 계정 전체 공통 1회가 아니라 `worldshop-first:<productId>`로 각 가격대마다 한 번씩 적용된다.
- 결제 영수증은 `worldshop-crystal:<purchaseId>`로 기록한다. 같은 영수증 재전달은 성공으로 응답하지만 재지급하지 않는다.
- 기존 캐시샵 상품은 모두 내부 화폐 `dimension_crystal`만 차감한다. 해당 상품을 직접 `WorldShopService:PromptPurchase`로 보내지 않는다.
- 첫 구매 지급과 영수증 기록은 동일한 리소스 저장 단위에서 커밋되며, 저장 실패 시 월드샵 콜백은 `false`를 반환한다.

## 월드샵 표시 자산

공통 썸네일은 `Docs/Assets/dimension-crystal-worldshop.png`이며, 각 상품은 현재 판매 상태 `ING`으로 등록되었다.
