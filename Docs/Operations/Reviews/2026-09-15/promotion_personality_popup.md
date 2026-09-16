# 승급 성격 비교 팝업 적용

사용자 승인: 승급 완료 직후 기존 성격과 후보 성격을 비교하는 팝업을 표시하며, 마법각인 효과 변경의 비교 UI를 재사용한다.

## 변경

- 기존 ChaosChoicePopup의 카드·배경·버튼 스킨을 UIBuilder로 정비 UI에 재사용했다. 원본 마법각인 UI는 변경하지 않았다.
- 승급 수령 요청 전에 대원 ID·요청 ID·화면 방문을 고정하고 일치하는 성공 응답 뒤에만 표시한다. 정비 화면이 요청 포트와 갱신 콜백을 제공하므로 팝업에서 정비 화면으로 역참조하지 않는다.
- 성격 이름·설명·효과를 기존 성격 표시 포맷터로 표시한다. 기존 유지/새 성격 적용은 기존 서버 저장 경로를 사용한다.
- 저장 성공 이후 닫고 정비 데이터를 갱신한다. 처리 중 중복 선택을 막고, 실패·30초 응답 지연 시 같은 선택과 operation ID로 재시도한다. 나중에 선택/ESC는 후보를 소비하지 않는다.
- GDD 부록 09와 16의 현재 동작 설명을 최신화했다. 신규 UI 역할 및 번역·바인딩·테스트 목록도 등록했다.

## 검증

- 신규 팝업 회귀 10개, 기존 승급 성격 저장 재시도 회귀 4개, 번역 카탈로그 회귀 8개 통과.
- UIBuilder로 HEAD와 비교: 기존 정비 요소 338개 변경 없음, 팝업 18개 추가.
- 최종 Maker refresh build 로그 Error 0. Navigate(OPEN_MANAGEMENT) 전환 완료 뒤 테스트 응답을 발행하여 팝업 가시성, 한글 성격/선택 문구, ESC 후 MANAGEMENT 유지 확인. 각 실행 뒤 normal 로그 Error 0.
- 실제 승급 가능한 테스트 대원이 없어 엔진의 실제 승급→선택 저장 전체 경로는 수행하지 않았다. 저장·재시도 검증은 실제 mLua 메서드를 사용하는 로컬 회귀이며 엔진 동작은 대체했다.
- 기존 ui_request_ownership_regression.py는 6개 통과, 1개 오류. 변경하지 않은 ResetSession이 사용하는 _WarehouseItemDialogLogic을 해당 테스트가 제공하지 않아 실패했다.
- 전체 audit_release.cjs는 956개 진단으로 실패한다. 이번 작업에서 발견한 신규 역할 누락·번역 행 정렬·UI 역참조는 수정했으며 최종 실패 목록에서 PromotionPersonality/promotion_choice 직접 관련 진단은 없다. 나머지 전체 진단을 모두 기존 문제라고 판정하거나 전체 릴리스 검증 통과로 간주하지 않는다.
- git diff --check 통과. commit/staging 없음. Maker 검증 후 Play 중지.

증거: ../../ReviewEvidence/2026-09-15/promotion_personality_popup.json
