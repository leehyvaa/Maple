> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/GDD_Appendices/18_Technical_Design_Document.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 2026-09-07 문서 정합성 점검 및 코드 리뷰

## 범위와 판정

- 기준: 2026-09-01 20:17 `6091e11b` (`docs: 문서최신화`) → `cd92e4ae` (2026-09-07 17:57). 같은 날 23:54의 `dad279f7`도 문서최신화 커밋이므로, 누락 방지를 위해 앞선 커밋을 기준으로 삼았다. R1~R4는 `dad279f7` 이후에도 해당하며 R5는 그 전에 추가된 9월 1일 변경이다.
- Git 변경 목록과 스크립트·데이터 차이를 확인하고 리그 수동/자동 정산, 소대 편성, 혼돈 각인, 성장 결과, HUD/화면 전환, 저장 제한 및 CSV 생성기를 중심으로 호출 사슬과 현재 문서를 대조했다. 모든 UI의 시각적·런타임 동작을 검증한 것은 아니다.
- 후속 수정 완료: R1·R3·R4·R5를 수정했다. **R2는 구형 미사용 경로를 현재 등록 경로로 오인한 리뷰 오류여서 철회한다.** 아래 원인 설명은 수정 전 상태이며, 최종 구현·검증은 마지막 절을 따른다.

## R1 — P1: HUD 인자 추가 후 탐험 호출부 누락

- 도입: `063d3782` (9월 7일).
- 위치: `RootDesk/MyDesk/Shared/Presentation/ResourceHudPresentationLogic.mlua:46`, `RootDesk/MyDesk/Expedition/Presentation/ExpeditionPresentationSupportLogic.mlua:620`.
- `ApplyToText`에 다섯 번째 `hideEnergyLabel` 인자가 추가됐지만 `SupportApplyResourceHud`는 네 인자만 전달한다. 본부 호출은 다섯 인자로 갱신됐으나 탐험 HUD 경로가 남았다.
- 실제 Maker build 콘솔에서 해당 시그니처와 `SupportApplyResourceHud`를 가리키는 `LEA Default 1121` Error 1건을 확인했다. stop/refresh 후에도 남아 있다. 로그 시각은 2026-09-07 17:54:00으로 유지되어, 이번 refresh가 새로 컴파일했다는 증거로 해석하지 않는다. 현재 소스의 인자 불일치와 일치한다.
- 수정 방향: 탐험 호출에 기존 에너지 표시 동작에 맞는 다섯 번째 값을 명시하고, `ApplyToText`/`BuildText` 전체 호출부를 함께 검사한다. Maker 빌드 통과 후 본부·탐험 HUD를 각각 검증한다.

## R2 — 철회: 현재 챔피언십은 9인 등록·라운드별 3인 선발

- 앞선 리뷰는 구형 `SupportCollectChampionsFormationSnapshots`와 `CHAMPIONS_A/B` 편성 제한을 현재 대회 등록 조건으로 오인했다. 실제 호출 경로를 확인하지 않은 잘못된 판정이다.
- 현재 경로는 `EndgameApplicationLogic:RegisterSeason` → `BuildSeasonRegistration` → `EndgameApplicationSupportLogic:SupportBuildSeasonRegistration` → `ChampionsLeagueLogic:BuildRegistration`이다. 정규 소대 목록을 읽지 않고 제출한 대원 ID의 보유·자격을 검증한다.
- `ChampionsRuleData.ROSTER_SIZE=9`이며 A/B 트랙 중 하나만 선택한다. 9명의 스탯·장비·스킬을 고정하고 매 라운드 3명을 선발한다. `GameDesignDocument.md`와 부록 01·09의 기존 기획도 동일하다. 구형 helper는 현재 등록 경로에서 호출되지 않는다.
- 따라서 ‘정규 소대가 1개여서 챔피언십 등록 불가’ 주장은 철회한다. 정규 소대를 2개로 늘리거나 대회를 구형 편성 방식으로 되돌리지 않았다. 앞선 작업에서 부록 09에 추가한 레이드·챔피언스 4인 편성 및 충돌 설명도 정정했다.

## R3 — P2: 리그 ACK 타임아웃 후 확인 버튼이 복구되지 않음

- 도입: `d4e41372` (9월 2일).
- 위치: `RootDesk/MyDesk/League/UI/LeagueSettlementFlowLogic.mlua:106` 및 `LeagueStandingsTransitionUILogic.mlua:182`.
- 2단계 확인 버튼은 클릭 즉시 비활성화된다. ACK가 5초를 넘으면 타이머는 `PendingAckActionId`만 지우고 버튼을 다시 활성화하거나 화면을 복구하지 않는다. 뒤늦게 도착한 응답도 128행의 빈 ID 조건으로 무시된다. 명시적인 실패 응답 때 실행되는 재진입 처리(140~147행)는 타임아웃에 적용되지 않는다.
- 결과: 네트워크 지연·응답 유실 시 확인 화면에서 재시도할 수 없고, 성공 ACK가 늦게 와도 후속 자동 탐험 ACK/성장 큐 콜백을 진행하지 못한다.
- 수정 방향: 타임아웃을 명시적 복구 상태로 만들고 확인 버튼 재시도 또는 서버 결산 재조회 경로를 제공한다. 늦은 응답·중복 ACK를 함께 다룬다. 5초 초과 지연/유실 시나리오는 런타임 검증이 남아 있다.

## R4 — P2: 레벨업 요약이 서버 처리 전 offer를 사용

- 도입: `6e137578` (9월 2일).
- 위치: `RootDesk/MyDesk/Expedition/Presentation/PostSettlementGrowthQueueLogic.mlua:351`.
- `ContinueQueue`의 210~214행은 요청 전 offer를 `LastResolvedOffer`에 저장한다. 응답 처리에서는 새 snapshot을 받은 뒤에도 `local offer = self.LastResolvedOffer`를 사용한다. 이전 코드의 새 캐릭터 `pendingLevelUps.offersById[CurrentOfferId]` 우선 조회가 사라졌다.
- 서버 `GrowthLogic`은 처리 과정에서 `offer.result`를 채우므로, 요청 전 객체에는 이번 `gainedStats`/최종 선택 상태가 없다. `ShowLevelUpSummary`의 254~261행은 그 오래된 객체에서 스탯 증가와 `SKILL_CHOICE` 여부를 읽어 증가량 대신 기본 문구를 표시하고 선택 여부를 잘못 표시한다. 서버가 지급한 스탯 자체가 소실된다는 뜻은 아니다.
- 수정 방향: 응답 snapshot의 동일 offer를 우선 사용하고, 보존 정책 때문에 없을 때만 요청 전 객체를 제한적으로 사용한다. 일반 레벨업과 스킬 선택이 동반된 레벨업의 요약 payload를 검증한다.

## R5 — P2: 혼돈 선택 대기 장비 분해 후 대기 상태가 영구 잔류

- 도입: `b5fd0a0e` (9월 1일 23:05; 마지막 당일 문서최신화 이전).
- 위치: `RootDesk/MyDesk/Inventory/PlayerInventorySupportLogic.mlua:540`, 같은 파일 631~641행 및 `PlayerInventoryComponent.mlua:294`.
- Prepare는 계정에 `pendingEngravingChoice`를 저장하지만 대상 장비를 잠그지 않는다. 대기 상태에서 화면을 떠나거나 재접속한 뒤 미장착·분해 가능한 대상 장비를 분해하는 서버 경로에는 pending 검사도 없다.
- 이후 Resolve는 장비가 없어 `ITEM_NOT_FOUND`를 반환하고, pending을 지우는 641행까지 도달하지 않는다. 다른 장비의 Prepare도 540행에서 기존 pending을 그대로 반환하므로 새 혼돈 선택을 만들 수 없다. `KEEP_PREVIOUS`도 같은 장비 존재 검사에 막힌다.
- 수정 방향: 대기 장비를 소비·삭제·교체하는 명령에 일관된 보호를 두고, 이미 고아가 된 pending은 안전하게 종료하는 복구 정책을 추가한다. Prepare → 재접속/화면 이탈 → 대상 분해 → 새 Prepare의 서버 시나리오를 검증한다.

## 문서 최신화 내용

- 부록 01·02·04·07·09·10·16·18: 현재 정규 소대 1개, 3인 편성, 리그 별도 편성에 맞게 수정. 09의 정규 소대 기준 예비 인원 계산은 12/27명으로 정정했다. 보유 한도 15/30명은 유지했다. 챔피언스 충돌 설명은 잘못된 리뷰였으므로 철회하고 9인 등록·3인 선발로 정정했다.
- 부록 08: 존재하지 않는 보호 비용 키를 실제 `ENGRAVING_PROTECTED_REFINE_GOLD_COST`로 수정.
- 부록 12: 마나석 100/1,000/10,000 메소 자동 환전, 고정 영수증과 중복 지급 방지, 환전 후 경험치 보존, 4% 상위 등급 추가 드롭 조건을 반영.
- 부록 16: 결산 화면의 구형 노드명, 존재하지 않는 `Open(settlement, onNext)` 계약을 현재 Navigate JSON 및 flow 메서드 계약으로 수정.
- 부록 18 및 `Data/Catalogs/DATA_EDIT_HERE.md`: 현재 저장 경고/상한(ActiveRun 160/192KiB, Inventory 64/128KiB, PendingJobs 48/64KiB)과 실제 데이터 키 반영.
- `Architecture_Guide.md`: 리그 기본 투영과 결산 투영의 책임 분리 반영. `StateMachine_Matrix.md`: 미확인 결산의 다음 경기·시즌 교체 차단 및 ACK·시즌 롤오버 실패 복구 상태 반영.
- `GameDesignDocument.md`는 정규 소대 정책이 이미 갱신돼 해당 서술을 유지했다. `ASSET_EDIT_HERE.md`에서 이번 범위의 기존 설명과 충돌하는 변경은 확인하지 못했다. `Archive/`와 `.ai-bridge/`는 수정하지 않았다.

## 최초 리뷰 시점 검증 기록과 제한 (수정 전)

| 검사 | 결과 | 해석 |
|---|---|---|
| `node tools/msw/audit_magic_engraving.cjs` | PASS | 요청 5개, rate-limit/manifest 121, 전환 route/manifest 45, 바인딩/manifest 696; 정적 통합 검사 |
| `node tools/msw/audit_self_call_resolution.cjs` | PASS | 510개 스크립트, 미해결 자기 호출 없음. 인자 개수나 런타임은 별도 |
| `node tools/msw/dataset_generation_regression.cjs` | PASS | 7개 테스트, CSV 189개/32,231행; 기존 파서 호환 및 왕복 직렬화 |
| `node tools/msw/audit_release.cjs` | FAIL (exit 1) | 역할 미등록·의존성·문구/로케일·크기 예산 및 하위 감사 실패 등. 기존 부채도 포함하며 전부 9월 이후 회귀라는 판정은 하지 않음 |
| Maker MCP stop → refresh → build logs | Error 1건 남음 | R1과 일치. refresh의 ok만으로 새 빌드 통과를 주장하지 않음 |
| Maker normal logs 조회 | 수행 | 기존 로그 조회이며 이번 시나리오 실행 증거는 아님 |
| Maker play/사용자 경로 재현 | BLOCKED | build Error가 남아 play 단계로 진행하지 않음 |
| `git diff --check` | PASS | 문서 변경의 공백 검사 |

릴리스 감사에는 `ROLE_UNREGISTERED:MagicEngravingUILogic`, `ROLE_UNREGISTERED:ManaStoneSettlementPolicyLogic`, `UI_SESSION_RESET_MISSING:MagicEngravingUILogic`, `MASTER_GENERATOR_FAILED`, `COMBAT_REGRESSION_FAILED`, `UI_QA_AUDIT_FAILED`, `LOCALIZATION_AUDIT_FAILED` 등이 포함된다. 이 항목들은 감사 실패 신호이며, 개별 런타임 결함으로 재현됐다는 의미는 아니다. 전체 릴리스 게이트의 기준 커밋 대비 실패 델타는 별도로 측정하지 않았다.

## 후속 수정 및 최종 검증 (2026-09-07)

| 항목 | 최종 변경 | 검증 |
|---|---|---|
| R1 | 탐험 HUD에 다섯 번째 인자 `false`를 명시하여 기존 에너지 라벨 유지 | 실제 등록 view의 HUD를 갱신하여 `메소 123 / 에너지 7/100 / 차원 결정 9` 텍스트 확인 후 원문 복구 |
| R3 | 5초 타임아웃 후 버튼 복구·기존 ID 유지, 재시도 새 ID 발급, 실패 응답 시 입력 복구, 성공·새 flow·세션 종료 시 타이머 정리 | Navigate로 1·2단계 진입, 실제 5초 타이머, 늦은 성공/중복 응답, 버튼 핸들러의 실제 재시도 RPC와 서버 거절 후 복구 확인 |
| R4 | 응답 snapshot의 최신 offer 우선 조회; fallback만 요청 전 offer 사용 | REQUEST_RESULT 주입 후 최신 gainedStats와 SKILL_CHOICE 상태 확인, Navigate 완료 후 실제 요약 텍스트 `힘 +2 · 체력 +1` 확인 |
| R5 | pending 장비 분해·타 각인·정제 차단. 대상 없는 pending은 KEEP_PREVIOUS로 종료하며 후보 적용은 거절 | 서버에서 정상 유지·고아 종료·중복 종료·정제 차단 검증. 실제 Inventory 컴포넌트에 격리 입력을 잠시 주입해 분해 차단 후 payload/cache 원상 복구; 저장 API 호출 없음 |

리그 테스트 중 새 결산 DTO를 JSON으로 전송할 때 `LuaTableToJsonType.UnknownType` 오류가 발생했다. 세 Navigate payload 구성 지점에 기존 프로젝트의 `CopyJsonSafe` 정규화를 적용한 뒤 같은 입력으로 1단계·2단계 진입 성공과 오류 해소를 확인했다.

최종 Maker 빌드 콘솔은 **583건 중 Error 0건**이다. 마지막 Play 세션(18:37 이후)에서 위 테스트를 완료하고 normal 로그를 검사했으며 새 Error는 없었다. 의도적으로 유발한 ACK 타임아웃 및 존재하지 않는 테스트 settlement에 대한 `LEAGUE_SETTLEMENT_NOT_PENDING` 경고는 복구 검증의 일부다. 종료 시 HOME 복귀 완료 로그를 확인하고 Maker를 Stop했다.

긍정 로그:

- `DE-REVIEW FIX_R1_HUD_PASS`
- `DE-REVIEW FIX_R3_TIMEOUT_PASS button=true correlation=retained`
- `DE-REVIEW FIX_R3_LATE_ACK_PASS completed=true duplicate=ignored`
- `DE-REVIEW FIX_R3_RETRY_SENT newId=true`
- `DE-REVIEW FIX_R3_RETRY_FAILURE_PASS button=true timer=cleared`
- `DE-REVIEW FIX_R4_OFFER_PASS fresh=true skillChoice=true`
- `DE-REVIEW FIX_R4_SUMMARY_PASS`
- `DE-REVIEW FIX_R5_PASS lock=true keep=true orphan=true duplicate=true scrolls=0`
- `DE-REVIEW FIX_R5_DISMANTLE_PASS blocked=true itemRetained=true`
- `DE-REVIEW INVENTORY_TEST_RESTORED noStorageWrite=true`

수정 후 `audit_self_call_resolution.cjs`(510개 스크립트), `audit_magic_engraving.cjs`, `git diff --check`를 다시 실행해 통과했다. 최초 리뷰에서 실패한 전체 릴리스 감사는 별개의 기존 부채를 포함하므로 이번 결과를 전체 릴리스 게이트 통과로 확대하지 않는다. 지연 ACK 성공은 클라이언트 이벤트 주입으로 검증했으며 실제 네트워크 지연을 발생시킨 테스트는 아니다. 성장도 서버 응답 형태의 테스트 snapshot을 사용했으며 계정에 경험치를 지급하지 않았다.
