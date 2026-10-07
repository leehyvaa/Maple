# 계정·탐험 기록 압축 적용 결과

2026-09-24. 승인받은 두 최적화를 적용했다. 아래 수치는 동일 입력을 사용한 호스트 비용 모델이며 게시 월드의 실청구량이 아니다. 분당 10 Set크레딧 목표에는 아직 도달하지 않았다.

## 구현

- `PersistencePayloadCodecLogic.EnableAccountPacked8191Writes=true`: Inventory·Characters·AchievementProgress의 기존 저장 문자열을 공용 Packed8191 압축기로 저장한다. 도메인별 형식 ID, 내부 코덱, 논리 스키마를 검사한다.
- `EnableRecordShapeWrites=true`: `PersistenceRecordShapeCodecLogic`이 확정된 탐험 기록의 반복 객체 구조와 문자열을 본문 내부 사전으로 묶는다. 모든 필드, 배열 순서, 숫자·문자열 원문 토큰, null, 빈 배열과 객체를 보존한다. 결과를 기존 형식과 비교해 4,000B 올림 크레딧이 감소할 때만 선택한다.
- 기존 `PersistenceTextKeyCodecLogic`의 Packed8191 엔진을 공용 메서드로 노출했다. 기존 ActiveRun 메서드는 동일 엔진을 호출하는 호환 진입점으로 유지했다.
- `LiveAutoExplorationApplicationLogic.ReplaySegmentThresholdBytes`를 16,000→12,000B로 조정했다. 압축 후 작아진 기록이 재사용 기준에 늦게 도달해 이전 구간까지 반복 저장하는 현상을 막는다. 최대 7구간·리플레이 전체 8청크, 한도 초과 시 합치기, 참조 확정·삭제 순서는 유지한다.

저장 키·논리 스키마·30초 체크포인트·게임 진행·트랜잭션·영수증·로드 실패 후 저장 차단·UserLeaveEvent 퇴장 저장은 바꾸지 않았다. 클라이언트에 저장 권한을 추가하지 않았고 서버 세션 소유권을 재구현하지 않았다.

압축 형식은 크기·깊이·노드 수·참조·키 중복·체크섬을 검증한다. 허용 범위를 넘는 Writer는 기존 형식을 사용하며, 손상된 저장 값을 정상 데이터로 간주하지 않는다. 과거 스키마는 기존 마이그레이션 경로에 전달한다. 두 Writer를 각각 끌 수 있지만 새 Reader는 유지해야 한다. Reader가 없는 과거 코드로 되돌리는 것은 이 플래그 롤백과 다르다.

## 비용 비교

기존 동작은 두 Writer off·16,000B, 적용 동작은 두 Writer on·12,000B다. BOSS와 FAST를 각각 같은 계정·GUID·RNG·행동·시각으로 비교했다. 두 표본의 아래 수치는 같았다.

| 항목 | 적용 전 | 적용 후 |
|---|---:|---:|
| 탐험 진행 Set크레딧/분 | 21.1538 | 18.2692 |
| 진행 구간 Set 합계 | 44 | 38 |
| 진행 구간 60초 이동창 최대 Set | 22 | 20 |
| 실제 정산·후속 사실 처리 Set | 46 | 38 |
| 첫 계정 생성 제외 반복 경로 Set | 128 | 114 |
| 같은 반복 경로 Get | 107 | 99 |
| 첫 계정 생성 포함 전체 측정 Set | 165 | 146 |
| 같은 전체 측정 Get | 154 | 146 |
| 전체 Delete | 9 | 9 |
| 전체 ListSorted | 3 | 3 |

반복 경로의 Set 절감은 14크레딧(10.94%)이다. 정산 ACK Set 4, 실제 퇴장 시 추가 Set 0은 전후 동일하다. 퇴장 0은 이 표본에서 이미 확정 저장을 마쳤기 때문이며 퇴장 저장 기능을 생략한 결과가 아니다.

분당 수치의 분모는 AUTO_STEP 96개와 ACK 5개의 **진행 구간 124.8초**다. 코드의 1.25초 응답 대기와 0.1초 폴링 양자화를 적용했으며 ACK 재생·렌더·네트워크·DB·계산 지연은 0으로 모델링했다. X4 입력이나 실제 네이티브 처리량을 측정한 결과가 아니다. 전체 반복 경로의 경과 시간은 측정하지 않았으므로 128/114를 이 124.8초로 나눠 전체 분당 비용이라고 하지 않는다. 진행 구간 Get 0에도 진입 읽기 7, 정산·재접속·보관 기록 읽기는 별도로 존재한다. Delete는 요청 키 수 기준의 보수적 모델이다.

초기 16,000B 기준에서는 새 압축 기록 12,054B를 다음 체크포인트에 재사용하지 못해 Delete가 1 늘었다. 최종 12,000B 기준에서는 같은 prefix를 유지하고 새 tail만 쓰며, 전체 Get/Set/Delete/ListSorted 중 증가한 그룹이 없다. 중간 결과 `boss_final.json`은 최종 수치로 사용하지 않는다.

## 동등성·Maker 검증

BOSS·FAST 모두 13개 최종 도메인, 전체 공개 응답, 명령 수, 실제 job ID, live RNG·세션, 보관 기록 전체, 코드 기준 경과 시간, 명령 종류·시각의 **8개 비교가 전부 일치**했다.

Maker 서버 타이머 경로의 계정 원문 복원 표본:

| 도메인 | 기존 저장 B | 압축 저장 B | 복원 |
|---|---:|---:|---|
| Inventory | 11,447 | 3,288 | 일치 |
| Characters | 5,232 | 3,261 | 일치 |
| AchievementProgress | 7,023 | 1,083 | 일치 |

같은 실제 전투 기록 원문 25,095B의 기존 저장은 9,534B, 새 저장은 7,114B였다. 실제 `ExplorationCheckpointStorageLogic`으로 검증용 참조를 저장→로드→값 비교→삭제했고 `saved=true loaded=true exact=true deleted=true`를 확인했다. 계정 소유 참조로 게시하지 않은 별도 검증 데이터다.

최종 로그는 `DE-CODEC-FINAL recordOk=true exact=true duplicateRejected=true threshold=12000 storedBytes=7114`다. 최종 Maker 빌드는 Error 0 / Warning 43 / Info 977로 작업 전과 같았으며, 해당 최종 실행의 런타임 Error는 없었다. Play 종료 후 편집 모드로 돌려두었다. 전체 게임 수명주기를 네이티브 저장소에서 재현했다는 뜻은 아니다.

새 기록 인코딩은 Maker 표본에서 154~189ms였고 측정 변동이 있었다. 복원 시간은 줄어든 표본이 있지만 압축에 CPU가 들지 않는다는 뜻은 아니다. 실사용자 체감·다중 사용자 부하는 이번 검증으로 보장하지 않는다.

## 호스트 회귀 검증

이번 변경과 직접 관련된 회귀 **58개 항목**이 통과했다: 계정 압축 4, 기록 사전 4, 기존 ActiveRun 압축 10, 손상 체크포인트 4, 운영 계정 조회 13, 탐험 기록 저장·복구 15, 자동 탐험 영수증 수명 8.

영수증 수명 검사의 부분 메서드 로더가 새 `PackAccountPayload`를 누락한 문제는 이번 변경의 검증 연결 문제로 수정했다. `auto_meta_receipt_lifetime_regression.py`가 실제 코덱 전체를 읽게 했으며 기존 용량·중복 ACK·실패 후 재시도 판정문은 유지했다. 수정 후 8개 모두 통과했다.

실행 중 외부 테스트 변경이 감지된 원본 작업 폴더의 실행은 무효로 남겼다. 사용자가 다른 작업도 진행 중임을 확인해, 시스템 임시 폴더의 `frozen_host_dual_codecs`에서 검증했다. 최초 복사본은 13,827개 파일, 1,741,477,041B이며 복사 시점의 바이트·Git 상태·producer namespace 일치 검사를 통과했다. 7개 그룹 모두 종료 결과를 수집했으며, 동일한 9,836개 입력의 실행 중 변경은 없었다.

최초 호스트 카탈로그는 **170/209개 파일 통과**였다. 복사 대상에서 빠진 MSW 빌더 106개 파일과 원본 로딩 이미지 3개를 원본 바이트 그대로 보충하고 해당 검사만 재실행했다. 시간 초과 검사는 같은 180초 제한으로 재시도했다. 마지막으로 위 영수증 테스트의 로더 수정 1개를 명시적으로 반영하고 해당 파일을 재검증했다. 이 보완 결과를 합치면 **176/209개 파일 통과, 미통과 33개(시간 초과 4개 포함)**다. 처음부터 같은 환경의 전체 실행이 통과했다는 뜻은 아니다.

| 그룹 | 최초 통과/파일 수 | 보완 후 통과/파일 수 |
|---|---:|---:|
| storage | 51/57 | 51/57 |
| exploration | 39/50 | 39/50 |
| economy | 16/19 | 16/19 |
| lifecycle | 18/23 | 19/23 |
| league | 5/5 | 5/5 |
| ui | 23/27 | 25/27 |
| tooling | 18/28 | 21/28 |

원인 구분을 위해 22개 파일에서 이번 변경 전 코덱 본문과 16,000B 기준을 대입해 비교했다. 이는 당시 프로젝트 전체를 재현한 기준 실행이 아니라 해당 본문 변경의 영향 비교다. 모듈 검색·복사본 환경 문제로 끝난 시도는 원인 판정에서 제외했다. 기존 ActiveRun 크기 기대값 불일치(9,286B 기대, 9,337B 관찰), 운영 조회·우편 fixture의 의존성 누락 등은 변경 전 본문으로도 발생했다. 나머지 미통과의 원인은 확인된 범위까지만 기록했다.

리플레이 구간 검사는 전후 모두 6개가 실패했다. 현재 시험 데이터가 분할·8청크 경계에 도달하지 못하며, 합치기 검사의 실패 지점은 전후 다르다. 추가로 테스트 실행 중 분할 기준만 1B로 강제한 진단에서는 기존 9개 본문 판정이 통과했지만, 이 입력에서 새 기록 형식이 선택되지 않아 추가 선택 확인이 실패했다. 이 진단을 새 형식의 경계 검증 통과나 기본 카탈로그 통과로 세지 않았다.

재시도 후에도 `manual_replay_retention_backlog_regression.py`, `manual_replay_retention_failure_regression.py`, `credit_connected_lifecycle_regression.py`, `credit_mature_account_regression.py`는 시간 초과로 남았다. **프로젝트 전체 회귀는 미통과**이며, 위의 기능별 통과 결과와 구분한다. 카탈로그 판정문·180초 제한은 낮추지 않았다. Maker용 5개 스니펫은 호스트 카탈로그에서 제외하고 위 Maker 검증과 구분했다.

최종 대조 시 제품 코드 4개는 검증 복사본과 현재 작업 폴더의 SHA-256이 모두 일치했다. 동시에 바뀐 카탈로그의 다른 작업 항목과 테스트 파일은 덮어쓰지 않았다. 개별 실패·재시도·입력 해시·비교 범위는 [검증 집계](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/dual_codec_verification_summary.json)에 보존했다.

## 근거와 문서 반영

비용·동등성·Maker 원시 결과는 프로젝트에도 보존했다.

- [BOSS 전후 결과](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/dual_codec_boss.json)
- [FAST 전후 결과](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/dual_codec_fast.json)
- [Maker 원시 로그](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/dual_codec_native.json)
- [전체 검사와 보완 재검사 집계](../../../../../Docs/Operations/ReviewEvidence/2026-09-24/dual_codec_verification_summary.json)

상세 실행 로그·복사본 근거 폴더: `C:/Users/k05n1/AppData/Local/Temp/msw-dual-codec-r3oijxks/`.

- `boss_threshold12k.json`: BOSS 전후 비용·동등성·입력 SHA.
- `fast_frozen.json`: 고정 복사본 FAST 전후 비용·동등성·입력 SHA.
- `native_final.json`: Maker 원시 결과 로그와 빌드 기준/최종 수치.
- `frozen_host_dual_codecs/.snapshot/capture_manifest.json`: 복사본의 출처와 바이트 일치.
- `frozen_host_dual_codecs/Docs/Operations/ReviewEvidence/2026-09-24/catalog_frozen_dual_*.json`: 기존 runner의 그룹별 최종 결과·로그·입력 manifest.

`Docs/GDD_Appendices/02_DB_Table_Spec.md`와 `Docs/Architecture_Guide.md`를 현재 코덱과 12,000B 재사용 기준으로 최신화했다. 기획 의도 변경은 없으며 Archive/.ai-bridge는 수정하지 않았다.
