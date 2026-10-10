# 운영관리 보상·오프라인·동시 요청 결함 수정 — 2026-09-23

앞선 코드 감사에서 재현한 세 결함을 수정했다. 검증은 사용자의 후속 지시에 따라 호스트 코드 실행으로 한정했다. Maker 중지 후 다른 작업이 Play를 시작해 Refresh가 거부됐고, 사용자가 다른 Maker 시험 중임을 확인하며 코드 검증만 지시했다. 이후 Maker를 조작하지 않았다. 새 코드의 Maker 반영·빌드·실제 다중 인스턴스 실행은 미검증이다.

## 수정 내용

1. OperatorOperationRecoveryLogic: 로그인 훅과 인스턴스 간 회수 힌트가 PlayerDBManagerComponent.RequestReady를 사용한다. 저장 조정자의 Closing/OperationInProgress/WriteInProgress와 계정 업무 직렬화는 유지한다. 기존 시험 객체도 실제 속성 소유자에 맞춰 수정했다.
2. OperatorAccountFieldCatalogLogic: 원장의 동적 접두사에서 추출한 스킬 ID를 SkillDefinitionCatalogLogic.GetSkill로 확인한 뒤 스킬석 회수를 허용한다. 임의 점 구분 ID·미등록 스킬은 거부하고, 기존 일반 적재형 ID 호환과 지갑 회수 금지 목록·권한·상한은 유지한다.
3. MailCatalogLogic/GeneralMailLogic: 장비 첨부의 연속 배열, 각 행과 templateId 타입, 등록 장비/호환 별칭 참조를 공통 검사한다. 잘못된 템플릿은 로드에서 거부하고 이미 저장된 우편도 지급 전에 MAIL_ATTACHMENT_EQUIPMENT_INVALID로 거부한다. 단건·일괄 수령의 기존 UoW가 자산과 수령 상태를 보존한다.

오프라인 자산 복원 기능은 이번 세 결함 수정에 포함되지 않으며, 같은 인스턴스에 대상이 접속해야 하는 기존 제한을 유지한다.

## 검증 결과

- 기존 unittest 115개 통과: 회수 복구 12, 우편 작업 복사본 7, 전체 우편 취소 13, 계정 관리 18, 복원 권한 6, 보상 배송 계약 9, 개인 우편 ACK 42, 우편 초기화 복구 8.
- 운영 인박스 독립 시나리오 PASS. 준비 완료 후 로그인 복구를 다시 실행하지 않는 검사도 추가했다.
- 새 operator_reward_boundary_regression.py 14개 시나리오 PASS: 등록 자원 107종과 스킬석의 세 첨부 경로, 장비 72종 ID 혼합, 창고 부족/저장 실패 원복, 스킬석 회수, 온라인 힌트의 준비/퇴장 분기, 잘못된 장비 첨부 11종의 단건·일괄 거부, 희소 배열 거부, 정상 템플릿, 오프라인 동결 배송, 서로 다른 actionId의 동시 수령 중복 방지.
- 호스트 대체 범위: 네이티브 저장·조회·JSON·스케줄링, 장비 생성 및 CSV 기반 카탈로그 조회. 실제 장비 능력치 생성이나 네이티브 연결 보장을 검증했다는 뜻은 아니다.
- 변경 파일 git diff --check 통과.
- 전체 architecture_contract_regression.cjs는 미통과: 이번 수정 밖의 클래스 9개가 class_roles.csv에 미등록되어 ROLE_UNREGISTERED 및 생성기 검사 실패. 해당 등록 파일이나 검사 기준은 수정하지 않았다. 상세 목록은 증거 JSON에 있다.

## 갱신 문서와 증거

- [아키텍처 가이드](../../../../../Docs/Architecture_Guide.md): 회수 준비 상태의 소유자, 스킬석 정책, 우편 지급 검증 경계.
- [데이터 작성 안내](../../../../../RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md): 장비 첨부 형식·카탈로그 참조·오류 처리.
- [실행 결과와 소스 SHA-256](../../../../../Docs/Operations/ReviewEvidence/2026-09-23/operator_reward_defect_fix.json).
- [회귀 테스트](../../../../../tools/msw/tests/storage/operator_reward_boundary_regression.py).

기존 감사 보고서와 결함 재현 결과는 수정 전 관측 기록으로 보존했다.
