# 중간 포기 정산 저장 크기 초과 수정

2026-09-21

원인: RunHistory가 개수(20건)만 제한하고 실제 저장 크기를 제한하지 않아 30,884바이트로 증가했다. 도메인 상한 30,720바이트에서 WriteAtomicKeysAndWait가 정산 7개 항목 전체를 거부하여 SAVE_FAILED가 발생했다.

수정: RunHistoryComponent.ReplaceData의 직렬화 경계에 BuildBoundedPayload를 추가했다. 현재 코덱의 저장 바이트와 maxEntries를 함께 검사하며 오래된 sequence부터 필요한 만큼 정리한다. 최신 기록과 모든 보상 필드, 기존 삭제 예약은 유지한다. 삭제 대상 리플레이는 pendingReplayDeletes로 기록하고 기존 커밋 후 정리 경로를 사용한다. RestorePayload는 손실 없이 그대로 복원하므로 저장 실패·재시도 원자성은 유지된다. 저장 한도·보상·포기 경험치 규칙은 변경하지 않았다.

## 검증

- Maker Refresh/build: 오류 0, 기존 경고 17.
- 실제 실패한 탐험을 기존 클라이언트 RequestClaimResult RPC로 재시도했다. RunHistory 29,919바이트, ATOMIC_SAVE_OK reason=SETTLEMENT_ACK keys=7, ClaimResult code=OK version=662를 확인했다.
- 서버 최종 상태 CLAIMED, 해당 정산 기록 존재, 런타임 오류 0.
- 로컬 회귀: 동일 30,884바이트, UTF-8 다중 정리, 개수 제한, 실패 원복·중복 재시도, 단일 초대형 기록 보존을 검사한다. 단일 기록만으로 제한을 넘는 경우는 기존 저장 거부를 유지한다.

- Maker 재시작·재로드 후 loaded=true, state=CLAIMED, version=662, latest=true, bytes=29919 확인.
- run_history_size_regression.py 5개, abandon_run_experience_regression.py 5개, persistence_architecture_regression.py 10개: 총 20개 통과. git diff --check 통과.


## 후속

- 보관 정리 바이트 기준을 maxBytes(30,720)에서 경고선 warnBytes(24,576)로 낮췄다. 평상시 정산에서 PAYLOAD_SIZE_WARNING이 나지 않고 실측 계정 기준 약 15건을 보관한다. maxBytes는 저장 조정자의 최종 거부선으로 유지한다. 현재 계약은 `Docs/GDD_Appendices/02_DB_Table_Spec.md` §5.5를 따른다.
