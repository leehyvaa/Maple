# 부상·치료소 변경 검증

## 적용 규칙

- 신규 중상 치료 등록은 무료, 재료 소비 없음. 기본 2시간에 기존 치료소 레벨의 시간 단축 적용.
- 메소 즉시완료: 0승급 Lv1 1,000 → 0승급 Lv10 10,000 → 1승급 Lv1 11,000 → 4승급 Lv10 50,000. 등록 시 견적 고정. 만료·완료 재요청은 무료.
- 정상 대원 전투 패배: 저항 전 경상 50%, 중상 30%, 정상 20%. 경상 상태 패배는 확정 중상. 패배 직전 중상일 때만 강제 리타이어.
- 수동·자동 공통 정산에서 경상 제거, 중상 보존. 기존 v1/v2 세션은 저장된 규칙으로 종료하고 신규 세션은 v3 사용.
- 은퇴 예약·실제 은퇴와 방출 시 최소 3명 유지. 4명→3명 허용, 3명→2명 거부.
- 기존 유료 치료 작업의 종료 시각·비용·환불 스냅샷은 보존.

## 검증 결과

- `injury_v3_regression.py`: 5개 통과. 10,000개 추첨값 전체 분포, 저항, 모든 전투 원인, 플레이어/NPC 전이, 중복 패배, 구형 정책, 수동/자동 정산 검사.
- 치료 등록·즉시완료: 무료 등록, 성장별 가격, 잔액 부족, 자연 완료 시각, 중복 요청, 취소 작업, 구형 경상 작업, 저장/사실 기록 실패 후 원복·재시도 통과.
- 최소 인원: 은퇴 예약·수령 거부 및 실제 방출 4→3 허용·3→2 거부 통과.
- 주변 회귀: lifecycle 묶음, 시장 outbox, 저장 호환, frozen session, 화물 약탈, 수동/자동 보상 검사 실행. 변경된 규칙·새 메서드 의존성에 맞춰 테스트 수정 후 실패 항목 재검증 통과. 승급 재접속 테스트의 recovery 저장 포트 누락도 보완했으며 실제 복구 저장소 통합 검증으로 해석하지 않는다.
- Maker 최종 build: Error 0 (Info 834 / Warning 17). 최종 play normal: Error 0.
- Maker 실제 카탈로그 로그: `policy=player-combat-injury-v3 valid=true risk=8000 duration=7200000 base=1000 max=50000`.
- Maker 메모리 fixture의 실제 치료 도메인: `start=true instant=true cost=1000 claimed=true severity=NONE`.
- 실제 `Navigate("OPEN_LIFECYCLE", "")` 완료 뒤 별도 관찰: `layer=MODAL screen=LIFECYCLE loaded=true`. 치료 안내의 무료 등록·기본 2시간 확인.

호스트 테스트는 native 서비스에 명시적 포트를 사용한다. Maker 도메인 fixture와 화면 조회 검증은 실제 계정 메소를 소비하는 전체 RPC 결제 실증이나 게시 월드 검증을 의미하지 않는다. 검증 과정에서 기존 탐험 재개 화면의 environment 누락 오류가 한 번 관측됐으나 최종 새 play에서는 재현되지 않았다.

기획문서 동기화: GameDesignDocument, 부록 02·03·05·07·08·09·10·12·16, Architecture_Guide, StateMachine_Matrix, DATA_EDIT_HERE.
