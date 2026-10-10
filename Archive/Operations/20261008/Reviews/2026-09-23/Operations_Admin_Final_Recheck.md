# 운영관리 마지막 재검증 — 2026-09-23

장비 카탈로그 오류를 해소하고 계정 로드·운영관리 진입·우편 검토·문의함 복귀를 실제 Maker에서 재검증했다. 증거는 [Maker 로그와 소스 해시](../../../../../Docs/Operations/ReviewEvidence/2026-09-23/operations_admin_final_recheck.json)에 보관한다.

## 수정

EquipmentOptionContractLogic의 STATUS_DURATION_REDUCTION_RATE가 소비 코드에서 사용하지 않는 status를 필수로 요구하던 오류를 수정했다. 이 옵션은 value를 전체 상태이상 지속시간 감소에 적용한다. ENVIRONMENT_DAMAGE_RATE는 theme 생략 시 모든 환경에 적용하므로 선택값으로 검사한다. 잘못된 수치와 지정한 미등록 테마의 거절은 유지한다. 기존 장비 옵션 데이터·수치는 변경하지 않았다. Architecture_Guide.md도 실제 계약에 맞게 갱신했다.

## 확인

- 활성 장비 72종, 옵션 79개 전체 계약 검사와 잘못된 입력 검사: 회귀 4개 통과.
- 앞선 운영 화면 36개, 양식 18개, 빌더 4개, 문의 복귀 4개와 합계 66개. 각 검사 실행의 합계이며 단일 전체 프로젝트 스위트 결과는 아니다.
- Maker build 오류 0. 16:25:19~16:27:00 normal 로그 Error 0.
- EQUIPMENT_DATA_OK templates=72, LOAD_OK, OPEN_OPERATIONS_ADMIN 전환 완료.
- 새 우편 작성 → 템플릿 선택 → 복귀 후 QA_PREVIEW_ONLY 유지. 서버 attachmentJson의 gold=1000 확인.
- 템플릿 요약과 확인 팝업 모두 '첨부 보상: 메소 × 1000' 표시. 확인을 취소했으며 추가 발송하지 않았다.
- 문의함 닫기 후 OPERATIONS_ADMIN/CASE_LIST 복귀, admin=true, inboxClose=false.
- Maker는 편집 모드로 종료했다.

## 검증 범위

화면 진입은 Navigate, 화면 안 조작은 활성 컨트롤의 실제 ButtonClickEvent와 입력 컴포넌트, 결과는 서버 응답 및 로그로 확인했다. 실제 마우스 hit-test·키보드 타이핑·모바일 가독성 검증으로 표시하지 않는다. 비제작자 여러 계정의 전체 권한 조합은 이번 재검증 범위에 포함하지 않았다.

9월 22일에는 테스트 계정으로 우편 등록/도착/취소, 개인·일괄 보상, 메소 1 회수/복원, 이벤트 일정과 예약 공지 저장/삭제, 경제 제한 적용/해제, 운영 사건 생성/수정/종결, 역할 저장/해제, Maker 테스트 도구를 실행했다. 임시 설정은 복원했고 미수령 보상 우편과 감사 기록은 남겼다. 이 기록을 최신 모든 자산 종류·모든 권한 조합의 실기 통과로 확대하지 않는다.
