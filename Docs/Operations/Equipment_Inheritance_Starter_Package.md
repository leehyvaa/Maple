# 장비 계승·원정대 개척 패키지

2026-09-29 구현 기준. 스타터 가격은 확정 대기이며 현재 판매 중지다.

## 확정 설정

| 항목 | 설정 |
|---|---|
| 혼돈 주문서 | 차원 결정 2 / 1장 |
| 정제석 | 차원 결정 1 / 1개 |
| 각인 계승 | 10,000 메소, 원본 장비 소모 |
| 개척 패키지 | 유료 차원결정 60개(임시·확정 대기), 일반 Lv.7 무기 1개 선택, 차원결정 지급 없음 |
| 제한 | 계정당 평생 구매 1회·무기 수령 1회 |

계승은 같은 부위·동급 이상 장비 사이에서 각인 3칸 전체(빈 칸 포함)를 이동한다. 대상의 기본 스탯과 레벨은 유지하고 기존 각인은 덮어쓴다. 양쪽 장비는 미장착·미잠금·혼돈 선택 대기 없음이어야 한다. 원본의 계정 귀속은 대상으로 전파한다. 시작·영입 기본 장비(`starter-`/`recruit-`)의 귀속 표시는 2026-10-09부터 무시하므로 전파하지 않는다.

## 판매 설정

현재 `ShopProductData.csv`의 `CASH_STARTER_WEAPON`은 `enabled=false`로 상점 목록에서 숨긴다. 결제 통화는 `paid_dimension_crystal`이며 `worldProductId`는 비워 둔다. 월드샵 직접 판매 상품으로 등록하지 않는다.

1. 판매를 재개할 때 임시 가격 60개를 확정하고 `enabled=true`로 바꾼다. 현재 작업에서는 판매를 재개하지 않는다.
2. `quantity=1`, `grantKind=STARTER`, `maxOrderQuantity=1`을 유지한다. 계정당 평생 구매 1회는 서버의 영구 구매 기록으로 제한한다.
3. 판매 재개 시 상점 구매 요청→유료 차감·권한 저장→무기 선택 지급 경로를 확인한다. 이번 검증은 실제 계정 결제 없이 복사 데이터로 진행했다.

월드코인 직접 구매는 CHARGE 탭의 기존 차원결정 충전 6개뿐이다. 월정액·스타터와 앞으로 추가할 프리미엄 상품은 유료 차원결정으로 구매한다. 숨긴 구버전 월정액(`CASH_MONTHLY_PASS_WORLD`, `H7TIPAQXX`)은 과거 결제 이행용으로만 유지한다. 스타터는 과거 월드코인 판매 기록이 없어 구버전 행이 필요 없다.

## 저장 경계

- `EngravingInheritanceLogic.Transfer`: Inventory 원본 소모·대상 소켓 + Resources 메소 차감을 기존 UoW에서 한 번에 저장한다. 완료 operation을 최대 64개 기록하며, 원본 소모로 기록 정리 후에도 추가 계승은 불가능하다.
- `CommerceApplicationLogic.PurchaseShopProduct` → `StarterPackageDomainLogic.ApplyPurchase`: Resources 유료 차감 + PlayerCore의 영구 `starterPackage` 구매/미수령 권한을 같은 UoW로 저장한다. `SpendPaid`로 결제하며 `SHOP_PURCHASE` 영수증과 지불 가격(`paidPrice`)을 기록한다. 같은 구매 ID는 추가 차감 없이 성공하고 다른 ID의 재구매는 거부한다. 일반 상품 지급 경로와 월드샵 스타터 지급 분기는 사용하지 않는다.
- `StarterPackageLogic.Claim`: Inventory의 일반 Lv.7 무기 + PlayerCore 수령 완료를 원자 저장한다. 창고 부족과 저장 실패에서는 미수령 권한을 유지한다. 고정 아이템 ID와 수령 플래그가 중복 수령을 막는다.
- 영구 구매 플래그를 시즌 갱신이나 충전 보너스 갱신에서 초기화하지 않는다. 판매 중지인 스타터 행은 `enabled=false`로 유지한다.

## 현재 결제 규칙 검증 (2026-09-29)

- Maker 새로고침 후 및 실행 후 빌드 Error 0건. `EnsureLoaded=true`, 판매 목록에서 스타터 제외, 월드코인 상품은 충전 6개, 구버전 월정액 조회 유지 확인(`DE-STARTER-VERIFY CATALOG_PASS checks=42 coins=6 starterHidden=true legacy=true`).
- 임시 상품 인덱스로 8가지 등록 규칙을 확인했다. STARTER/꾸미기/판매 중인 월정액의 월드코인 가격과 CHARGE의 유료 차원결정 가격은 거절한다. STARTER/꾸미기의 유료 가격, 숨긴 구버전 월정액의 월드코인 가격, CHARGE의 월드코인 가격은 허용한다. 거절 시험의 오류 로그 4건은 예상 결과다.
- 복사 데이터에서 유료 59개 부족 거절·잔액 보존, 총량 100/유료 70에서 60 결제 후 총량 40/유료 10, 다른 구매 ID 재구매 거절, 같은 ID 중복 성공·추가 변경 없음 확인(`DE-STARTER-VERIFY PURCHASE_PASS`). 실제 계정 결제·저장과 화면 구매 동선은 이번에 검증하지 않았다.
- 실행 시작 시 변이 데이터의 클라이언트 접근 오류 4건이 별도로 관찰됐다. 다른 검증 실행에서 정산 스킬 풀 오류도 관찰되어 전체 실행 무오류로 판정하지 않는다. 해당 영역은 수정하지 않았다. 통합 계승·스타터 검사 전체의 완료 로그는 이번 실행에서 확인하지 못했다.

## 이전 검증 (2026-09-14, 당시 구현 기준)

- Maker 순수 상태 fixture `tools/msw/fixtures/engraving_starter_server_checks.lua`: 34개 assert 통과, 실제 카탈로그 Lv.7 무기 4종 확인. 장비·지갑 등 실제 계정 데이터에 지급하지 않는다.
- `python tools/msw/tests/economy/engraving_inheritance_regression.py`: 3개 회귀검증 통과. 실제 application/UoW/지갑 코드와 실패 가능한 저장 포트로 계승 저장 실패·메소 부족·장착 인덱스·재시도·재로드·무기 수령 저장 실패를 확인한다. 네이티브 저장소 장애나 결제 플랫폼 통신을 재현한 검증은 아니다.
- Maker `Navigate(OPEN_SHOP)`·`Navigate(OPEN_MAGIC_ENGRAVING)` 전환 완료와 화면 소유권 로그 확인. 서버 상점 응답의 가격 6,800/2/1, 무기 선택 4종, 각 하위 UI 버튼 구독 5개, 선택·첫 확인·취소 흐름을 확인했다. UI용 미수령/장비 미리보기는 클라이언트 임시 값으로만 검증 후 복원했다.
- 위 가격·월드샵 관련 관찰은 당시 구현의 기록이며 현재 판매 설정의 검증 근거가 아니다. 현재 스타터의 월드샵 등록 절차는 폐지했다.
