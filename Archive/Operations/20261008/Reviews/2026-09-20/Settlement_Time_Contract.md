# 탐험 결산 시각 계약 변경

사용자 지시: 출발·결과 확인 시각 대신 서버 결산 시각으로 탐험 날짜와 기간 실적을 계산한다.

## 변경

- `SettlementLogic.EnsureSettlement`가 `settlementAtUtcMs`를 Unix epoch 밀리초로 한 번 기록한다. 기존 cargo·작업 ID·완료 영수증은 재계산하지 않는다.
- 수동·자동 `DUNGEON_CLEAR` 사실에 저장된 결산 시각을 전달한다. outbox 지연 전달·재접속이 실적 날짜를 바꾸지 않는다.
- 자동 사용자 선택 대기 시 결산 envelope를 PendingJobs와 함께 저장하고 재개 때 재사용한다. 완료 뒤에는 result에만 유지한다.
- RunHistory 본문과 표시 요약도 같은 결산 시각을 사용한다.
- 기간 임무는 사실 발생 시각의 `[startUtcMs, endUtcMs)`로 판정한다. 기간 밖 평생 카운터를 기간 임무에 투영하지 않는다.

저장 전 완전히 롤백된 시도에는 아직 확정된 시각이 없다. 기존 미완료 결산에 시각이 없으면 첫 재개 때 기록하며, 완료된 구버전 기록의 날짜는 추정하지 않는다. 일일 초기화·미수령 임무 보상 만료·개별 수령 마감은 기존 계약을 유지한다. 기간 실적 판정과 수령 마감은 별도다.

현재 LiveOps 게시판 자체에는 탐험 이벤트 배율 지급이 없다. 현재 연결한 기간 보상 경로는 ObjectiveDefinitionData의 기간 임무다. 월정액 메소 배율·전투·드롭은 기존 출발 스냅샷 계약을 유지한다. 치료·스카우트 타이머는 변경하지 않았다.

## 검증

호스트에서 실제 mLua 메서드를 실행하는 45개 검사가 통과했다. clock·스토리지·일부 게임 입력은 명시적 fixture이며 게시 환경의 실증은 아니다.

- 신규 `economy/settlement_time_regression.py`: 5개. 일/주 경계, JSON 재로드, 구버전 완료/미완료, outbox 중복, 자동 중단/재개, 기간 실적 지연 전달.
- `economy/fact_outbox_working_copy_regression.py`: 4개.
- `economy/objective_claim_cycle_regression.py`: 5개.
- `storage/manual_claim_archive_retry_regression.py`: 12개.
- `lifecycle/auto_meta_receipt_lifetime_regression.py`: 8개.
- `storage/auto_archive_detail_binding_regression.py`: 11개.

Maker 빌드 Error 0. 서버 메모리 fixture 확인 로그:

```text
SETTLEMENT_TIME_PROBE before=false start=true end=false lifetime=false
SETTLEMENT_TIME_FINAL fixed=true at=1789889272731 restored=1789889272731 historyAt=1789889272731 history=true
```

첫 검증 스니펫은 빈 테이블을 정규화하지 않고 JSONEncode해 LEA-3001이 발생했다. 실제 저장과 같은 CopyJsonSafe를 적용해 재검증했다. 최신 기록 요약 코드가 반영되기 전 검사에서는 history=false였고, 편집 모드 refresh·재시작 후 위 history=true를 확인했다. 실제 계정에 보상을 지급하거나 게시 월드 테스트를 하지는 않았다.

기획서·DB 저장 계약·상태 전이·데이터 편집 안내를 함께 갱신했다.
