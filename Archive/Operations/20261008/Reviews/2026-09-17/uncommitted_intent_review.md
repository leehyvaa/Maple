# 미커밋 변경 의도·구현 검토 — 2026-09-17

> **후속 사용자 확정으로 현재 판정 대체:** 같은 날 사용자가 승급 popup 종료·강제종료는 이전 성격 유지로 종결, 첫 정상 탈출 보상은 임무 업적으로 이전, 외형은 순수 코스메틱, 수동·자동은 같은 획득 가방·약탈 로직이라고 명시했다. 아래 닫기 롤백/선택 보류와 첫 탈출 기능 삭제·외형 분리의 보류 판단은 당시 검토 이력이며 현재 지침이 아니다. 현행 구현·검증은 [네 가지 게임 계약 통일](gameplay_contract_unification.md)과 최신 GDD를 따른다.

## 기준과 범위

- 시작 HEAD: `df611da6660e0135847a915916de15da0ebb17e6`, branch `feature/ui4`.
- 시작 기준 추적 변경 89개, 신규 파일 49개, 합계 138개 경로를 분류했다. 실행 소스·데이터·스키마·빌더·테스트의 변경 전 계약과 현재 호출 경로를 대조했다. 컨셉 이미지의 미적 평가 및 실제 엔진 렌더링은 이 코드 검토의 검증 범위가 아니다.
- 원본은 `C:/Users/k05n1/AppData/Local/Temp/de-uncommitted-intent-review-_uxddfbs/`의 `baseline.zip`, `baseline.json`, `baseline.patch`, `status.txt`에 보존했다.
- 커밋·스테이징·reset·clean·stash·브랜치 변경은 하지 않았다. Maker 실행, proxy, raw `.ui` 읽기·편집, UI 최적화도 하지 않았다.
- 테스트가 통과한다는 이유만으로 의도가 적합하다고 판정하지 않았다. 변경된 문서뿐 아니라 HEAD의 기존 계약과 승인 기록도 확인했다.

## 이번에 수정한 문제: 성격 비교 닫기의 비명시적 확정

**판정: 위험한 동작 변경을 좁게 롤백했다.**

검토 시작 시 `PromotionPersonalityUILogic.Dismiss`는 선택하지 않고 닫아도 `Resolve(false)`를 호출했다. 이는 이전의 “나중에 선택/ESC는 후보를 소비하지 않는다”는 계약과 다르며, 단순 닫기 동작으로 기존 성격 유지가 영구 확정될 수 있다. 근거는 `Docs/Operations/Reviews/2026-09-15/promotion_personality_popup.md:3-10`과 HEAD의 부록 16 승급 성격 비교 규정이다. 현재 테스트도 자동 KEEP을 정답으로 바뀌어 있어 기존 호스트 검사만으로는 이 계약 변경을 검출하지 못했다.

추가로 화면 이탈 구현은 바뀐 자동 KEEP 의도조차 일관되게 구현하지 않았다. `UIScreenStateLogic.OpenExclusive`는 modal root를 먼저 숨기고(`:229`), `CurrentScreen`을 바꾼 뒤(`:246`) 화면 변경을 발행한다(`:286`). 그런데 변경된 personality handler와 `Resolve`/`Retry`는 보이는 popup을 요구했다. 따라서 닫기에서는 자동 저장하고 일반적인 화면 이탈에서는 저장하지 않는 불일치가 있었다.

`RootDesk/MyDesk/Character/UI/PromotionPersonalityUILogic.mlua`의 `Dismiss`와 `SCREEN_STATE/CHANGED` 처리 두 hunk만 기존의 후보 비소모 동작으로 복원했다. 이 파일은 최종적으로 HEAD와 같은 소스이므로 해당 파일의 기존 미커밋 diff가 사라지는 것이 의도한 결과다. 명시적인 KEEP/APPLY, 저장 실패 시 같은 요청 ID 재시도, 처리 중 닫기 잠금은 변경하지 않았다. 화면 이탈이 이미 보낸 명시적 선택 요청을 취소한다는 보장은 추가하지 않았다.

`promotion_personality_popup_regression.py`는 기존 비소모 닫기 검증을 복원하고 두 검증을 추가했다. 실제 authored `OnPresentation` handler를 그대로 실행하며, 엔진의 가시성·이벤트 전달과 네트워크만 명시적인 port로 대체한다. 가시성 변경의 두 순서, 숨김 후 늦은 응답, KEEP/APPLY 요청이 전송된 상태에서의 이탈을 확인한다. 실제 엔진을 실행한 테스트는 아니다.

관련 설명은 `Docs/GameDesignDocument.md`, `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`, `Docs/StateMachine_Matrix.md`에서 이 동작으로 맞췄다. 자동 보상·외형 변경·창고 폭 등 다른 hunk는 보존했다.

## 별도 의사결정이 필요한 변경

### 1. 첫 정상 탈출 보상 선택 기능 삭제 — 배포 전 우선 판단

**현재 조치: 임의 복원하지 않고 보존. 삭제 승인 및 기존 미수령 보상 처리 확인이 필요하다.**

`FIRST_NORMAL_ESCAPE`/`RewardChoiceData` 관련 변경은 단순 정리가 아니라 기능 폐지다. 보상 생성, 편의 스냅샷, 보상 수령, RPC·rate 등록, UI route·표시, 데이터·카탈로그, 스키마까지 함께 제거되어 기술적인 삭제 정합성은 갖췄다. 실제 live 참조의 삭제 누락은 발견하지 않았고 OpenAPI hash도 manifest와 일치했다.

하지만 기존 저장에 `Resources.pendingRewards.firstNormalEscape.state == PENDING`이 있는 경우, migration은 그 필드를 보존하더라도 현재 코드에는 보상을 받을 경로가 없다. 즉 이미 생성된 미수령 보상이 수령 불가능해질 수 있다. 이미 받은 인벤토리 아이템을 삭제하는 변경은 아니다. 신규 계정도 해당 offer를 받지 않게 된다. 실제 운영 계정에 이런 저장이 존재하는지는 조사하지 않았다.

검토에서 확보한 사용자 요구·승인 근거만으로는 이 기능 폐지 자체가 승인된 것인지 확정할 수 없다. 기록을 찾지 못했다는 것을 “승인된 적이 없다”는 증거로 취급하지 않는다. 삭제가 의도된 기획 변경이라도 기존 PENDING 보상을 어떻게 처리할지 결정해야 한다. 임의로 후보 하나를 골라 지급하거나 저장을 지우지 않았다.

삭제가 의도가 아니었다면 아래 묶음을 함께 복원해야 한다. UI 하나나 RPC 하나만 복원하면 동작하지 않는다.

| 복원 경계 | 관련 파일·묶음 |
|---|---|
| 생성·정산 | `Settlement/SettlementRewardSupportLogic.mlua`의 최초 정상 탈출 offer 생성 경로 |
| 계정 필드·호환 | `PlayerResourceComponent.mlua`, `PlayerResourceMigrationSupportLogic.mlua`, `PlayerResourceSupportLogic.mlua`, `tools/msw/migrations/migrate_player_resource.cjs` |
| 수령 도메인·Application | `CommerceApplicationLogic.mlua`, `CommerceEntitlementLogic.mlua`, `CommerceEntitlementDomainLogic.mlua` |
| 카탈로그·데이터 | `ResourceEconomyCatalogLogic.mlua`, `ResourceEconomyCatalogSupportLogic.mlua`, 삭제된 `RewardChoiceData.csv`/`.userdataset`, `DataSetManifestData.csv`, `dataset_param_allowlist.csv` |
| 요청·공개 계약 | `GameRequestBridgeSeasonLogic.mlua`, `RequestRateLimitData.csv`, `schemas/openapi.yaml`, `master/manifest.json` |
| 표시·이동 | `HeadquartersUILogic.mlua`, `SkillChoiceUILogic.mlua`, `UIScreenCoordinatorLogic.mlua`, `UIScreenDismissCatalogLogic.mlua`, `UITransitionLogic.mlua`, `UITransitionRouteData.csv`, `patch_ui_dismiss_policy.cjs` |
| 문구·문서 | `ReportProjectorLogic.mlua`, 관련 locale/SystemText/ContentLocale 행과 GDD·화면 흐름 문서 |

### 2. 외형 저장에서 성격 선택 분리 — 기획 변경으로 분류

**현재 조치: 보존. 자동 KEEP 롤백과 묶어 되돌리지 않았다.**

`MaintenanceAppearanceLayoutLogic.mlua:48-66`은 외형 저장 확인에서 후보 적용 버튼을 숨기고, 외형 저장 성공 후 보류 성격을 해결하던 후속 요청을 제거한다. 부록 16과 정비 HTML 계획도 “외형만 변경”으로 바뀌었다. 기존에는 외형 저장 성공 후 보류 성격의 유지/적용 선택을 해결하는 흐름이었다.

외형과 성격을 분리하려는 의도 자체는 성립 가능하다. 다만 이는 버그 수정만이 아니라 사용자 흐름 변경이다. 그 분리가 의도된 경우 유지하고, 기존 외형 확인 화면에서도 성격을 결정할 수 있어야 한다면 `MaintenanceAppearanceLayoutLogic`의 해당 hunk와 관련 부록 16·두 HTML 계획을 함께 복원할 대상이다. 승급 비교의 닫기 비소모 계약과는 별도로 판단해야 한다.

특히 보류 후보의 재선택 진입도 함께 확인해야 한다. `CharacterDetailUILogic:270-278,446-459,615-624`에는 기존 선택 버튼·요청 코드가 남아 있지만, 현재 M 상세는 그 legacy 화면 root를 숨긴다(`MaintenanceDetailLayoutLogic:360-361`). inline 기록 화면의 `RenderRecord:526-539`는 이름·설명·효과 등을 옮겨 표시한다. 따라서 옛 버튼 코드가 남았다는 이유만으로 현행 사용자 화면에서 재선택할 수 있다고 보장하지 않았다. 이번 popup 회귀는 후보 보존·요청 수명을 검증하며, 이 후속 UI 진입의 실제 표시까지 검증한 것은 아니다. 외형·성격 분리를 유지하려면 별도 재선택 진입을 함께 확인해야 하며, 해당 기획·UI 연결은 미해결 판단 항목으로 남긴다.

### 3. 구버전 자동 탐험의 과거 약탈 비소급 — 호환 정책 한계

**현재 조치: 코드 보존. 새 작업의 수동·자동 동일성과 과거 결과 재구성은 구분한다.**

`LiveAutoExplorationApplicationLogic.MaterializeDeferredCargo`는 과거 체크포인트에 저장된 획득 근거·drop 영수증으로 미뤄진 아이템을 보충하고 버전을 남긴다. 과거 이미 확정된 라이벌 약탈 계획을 다시 계산하지는 않는다. 이는 현행 `StateMachine_Matrix.md`에도 명시된 선택이다.

따라서 아이템이 가방에 생성되기 전에 과거 약탈이 이미 끝난 구버전 작업까지, 새 즉시 적립 방식으로 처음부터 실행한 결과와 소급해 완전히 동일하다고 보장할 수는 없다. 이것은 현재 소스를 새로 실행했을 때의 중복 지급 결함으로 판정하지 않았다. 과거 전투 재실행·약탈 재작성은 이미 확정된 보상을 바꿀 수 있어 임의 구현하지 않았다. 실제 운영 저장 존재 여부는 미검증이다.

## 유지한 주요 변경과 근거

| 변경 묶음 | 유지 판단 근거 |
|---|---|
| 자동 탐험 즉시 가방 적립 | `MaterializeAutomaticRewards`가 수동 화물 로직을 재사용하고, 전투 결과·이벤트 처리 뒤 후행 라이벌 조우 전에 반영한다. 화면은 저장 성공 뒤 공개한다. |
| 자동 인계·최종 정산 | version 1 가방을 그대로 이어받고 최종 보존율을 적용한다. 이미 잃거나 이전한 진행 아이템을 kill 이력으로 새로 만드는 정산 분기를 사용하지 않는다. |
| 구 체크포인트 복구·저장 실패 | 분리 사본, 복구 저장과 세션 캐시의 사본 경계를 확인했다. 실패한 후속 작업의 상태가 저장 완료 캐시에 붙지 않도록 되어 있다. |
| 수동·자동 회수 자원 정산 | schema 2 회수 자원이 수동 저장 봉투 여부에 따라 다른 마나석 환전·메소·경험치 경로로 빠지지 않도록 수정되어 있다. |
| 전투 사망·회복 | 같은 틱 HP 0 유닛의 예약 행동 및 회복에 의한 부활을 막고, 행동 직후 최종 승패를 확정한다. 정상 생존자 회복·초과 회복 보호막은 별도 회귀가 보호한다. |
| 이름·외형 변경 멱등성 | 캐릭터 메타 이력보다 오래 남은 지갑 영수증의 `mutated=false`를 무시하고 메타 변경을 다시 적용하던 경로를 막는다. 정상 신규 차감과 원자 저장은 유지한다. |
| 자동 작업 ACK | COMPLETE 정산만 종료 확인하도록 하여 불완전한 작업·영수증의 조기 정리를 막는다. 복구와 실패한 ACK 재시도는 보존한다. |
| 개인·캠페인 우편 | 비활성 템플릿으로 신규 발송하는 것은 막되 이미 수락된 ID의 재시도와 ACK를 보존한다. 철회 스캔은 실제 mailId 기준의 선형 조회다. |
| 저장 예외 로그 | 오류 원문이나 오류 객체의 `__tostring`을 실행하지 않고 타입을 남긴다. 저장 차단·실패 반환·점유 해제는 보존한다. |
| 검사 도구·창고 폭 | 역할 생성기가 extends 없는 authored script도 포함하도록 보완했다. 창고 8열·112px·간격·여백·scrollbar를 유지하며 필요한 폭 994/998px를 계산해 맞춘 변경이다. 8열을 4열로 낮추거나 bounds 검사를 없애서 통과시킨 변경이 아니다. |
| 공용 continue 하네스 | 실제 루프 본문·지역변수 범위·break/return을 보존하고 문자열·주석을 제외한다. 지원하지 않는 repeat/callback continue는 명시적으로 거절하며, 전체 엔진 컴파일러라고 취급하지 않는다. |

## 검증 결과

- 수정 전 전체 등록 호스트 실행: **75/75 파일 PASS**. 검토 중 source 비교용 일시 복원과 겹친 구간이 있어 이 결과만 최종 고정 트리 증거로 사용하지 않고 수정 후 전체 실행을 별도로 수행한다.
- 새 비소모 계약 회귀를 기존 잘못된 소스에 실행: **12개 중 2개 오류**. 닫기의 비명시적 선택과 가시 root에서의 이탈 처리에서 실패를 재현했다. 원시 결과는 `promotion-before.log`와 도구 출력에 기록했다.
- 두 source hunk 복원 후 같은 회귀: **12/12 PASS**. 기존 10개와 추가 2개 검증이며, KEEP/APPLY 및 가시성 순서의 하위 케이스도 포함한다.
- 저장·경제 집중 재검증: `character_meta_wallet_receipt` 4/4, `auto_meta_receipt_lifetime` 8/8, `campaign_revoke` 13/13, `personal_mail_ack` 10/10, `review2_request_lifecycle` 6/6, 합계 **41/41 PASS**.
- 수정 후 전체 등록 호스트 실행: **75/75 파일 PASS, 종료 코드 0**. 소스·회귀 수정이 완료된 뒤 `node tools/msw/tests/run_architecture_review.cjs`를 다시 실행했다. 로그 경로는 기준선 폴더의 `host-after.log`다. 등록된 Maker 전용 5개는 실행하지 않았다.
- 최종 소스 검사의 `git diff --check` PASS, index 비어 있음, HEAD 불변. 추적 변경은 88개, 신규 파일은 본 보고서를 포함해 50개다. personality source가 HEAD와 같아진 것과 신규 보고서 추가 때문에 시작 시의 89/49와 구성이 다르다.

호스트 검사는 등록된 실제 소스 메서드와 명시적인 네이티브·저장·카탈로그 port를 이용한 범위의 검증이다. 실제 Maker compile/render, 실제 서버 저장소·결제·운영 계정 전환, 미등록 전체 릴리스 gate까지 통과했다고 주장하지 않는다. 기존 `.pyc`와 신규 `__pycache__`, 컨셉 이미지, 과거 증거 파일은 사용자 변경으로 보존했으며 이번 수정의 기능 파일과 분리하여 커밋 대상을 판단하는 편이 적절하다.
