# 계정 저장 묶음 구현

사용자 승인: 2026-09-24, `Credit_Account_Storage_Design.md`의 권장안 적용.

| 단계 | 상태 | 검증 기준 |
|---|---|---|
| 저장·복구·운영 조회 경계 확인 | ✅ Tested | 저장 호출자와 운영 조회 진입점 확인, 기존 비교 증거 보존 |
| PendingJobs 압축·물리 묶음 어댑터 | ✅ Tested | 무손실·도메인 격리·최대 크기 등 10개 호스트 검사 통과 |
| bootstrap·저장 ACK·복구·운영 조회 연결 | ✅ Tested | 실제 bootstrap/coordinator 경로의 변환·타임아웃·부분 ACK·원본 보관 등 8개 호스트 검사 통과 |
| 호스트 회귀·성장 계정·비용 재측정 | ✅ Tested | 새 회귀 18개·상한 검사 및 동일 흐름 34→26/73→65 Set 비교 완료. 관련 검사 137개 중 2개 기존 실패를 변경 전 복사본에서도 재현. 전체 감사는 기존 실패와 길이/tuning 지표 변화가 남아 별도 기록 |
| Maker 검증 | ✅ Tested | 빌드 Error 0, 원본 보관·2키 원자 변환·실제 압축 저장/복원/정리·13도메인 cold load 및 변환 재저장 0 확인 |
| 문서 반영·결과 정리 | ✅ Tested | 부록 02·17·18과 아키텍처 갱신, 결과 보고서에 비용·검증 범위·기존 실패 기록 |

## 유지할 계약

- PlayerCore+Resources, QuestProgress+AchievementProgress+GameplayFactOutbox만 묶는다.
- PendingJobs는 독립 키에서 기존 Packed8191 코덱을 재사용한다.
- 선택하지 않은 묶음 멤버는 마지막 저장 성공본으로 채운다. 현재 메모리의 미확정 변경을 가져오지 않는다.
- 30초 탐험 저장, UserLeaveEvent 동기 저장, 영수증·opsjournal 원자 저장, 게임 업무 직렬화는 유지한다.
- 새 묶음이 있으면 구형 잔존 키로 되돌아가지 않는다. 접속 소유권·lease·TTL은 추가하지 않는다.
- 다른 작업의 수정은 보존한다. Archive와 .ai-bridge는 수정하지 않는다.

## 진행 기록

- 물리 키는 기존 PlayerCore와 QuestProgress를 각 묶음의 기준 키로 사용한다. 별도 조회용 포맷 키를 추가하지 않는다.
- 운영 조회는 논리 도메인 값을 반환하고, 원본 보관은 실제 저장된 물리 바이트를 보존한다.
- 전체 흐름 호스트 측정에서 계정 26, 전체 주기 65 Set를 확인했다. 설계 기준 34/73과 비교한 절감이며 탐험 중 18 Set/78초는 유지한다. 네이티브 과금 측정값이나 10/분 달성으로 해석하지 않는다.
- 최종 결과와 증거: [Credit_Account_Storage_Implementation.md](../Operations/Reviews/2026-09-24/Credit_Account_Storage_Implementation.md).
