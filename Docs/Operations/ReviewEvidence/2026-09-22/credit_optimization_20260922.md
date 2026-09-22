# 탐험 저장 크레딧 최적화 — 2026-09-22

저장 시점·진행 속도·서버 권한·보상 확정 순서를 유지하면서 저장 크기와 불필요한 복수 키 트랜잭션 비용을 줄였다. 전체 자동 탐험 비교의 Set 추정치는 3,788 → 1,471(61.2% 감소), Maker 수동 체크포인트 표본의 환산치는 82 → 15(81.7% 감소)다. **사용자당 분당 증가 예산 내 운영을 보장하는 결과는 아니다.**

## 적용 내용

- `ActiveRun`의 기존 v4 JSON에 무손실 packed writer를 활성화했다. 실제 4000바이트 크레딧 구간이 낮아질 때만 선택한다. 이득 없음·작업량/크기 초과 시 기존 값을 사용한다. v5 writer는 비활성 상태다.
- `PersistenceTextKeyCodecLogic.EncodePayload`에서 검증된 JSON의 중복 재직렬화를 제거했다. Unicode escape에 숨은 별칭 접두사는 별도 검사하며 원문 문자열·알 수 없는 필드를 보존한다.
- 압축 검색은 8바이트를 한 번에 읽고 기존 순서대로 비교한다. 첫 불일치, 비교 횟수, 1,000,000 작업량 제한과 출력 스트림을 유지한다. 사전 peak 집계의 반복 `math.max` 호출도 제거했다.
- 최종 저장 키가 `ActiveRun` 하나인 `MANUAL_COMMAND`를 한 키 `BatchSetAndWait`로 저장한다. 진행·RNG·화물·버전·중복 방지 기록이 같은 값에 확정된다. 결제/운영 영수증 없음과 경제 이력 `changeCount=0`도 필수다. 다른 참여자·취소·환불·정산은 기존 트랜잭션을 유지한다.
- 자동 진행의 `InlineSessionWritesEnabled=true`를 활성화했다. 최종 PendingJobs의 다른 작업·영수증·JSON escape를 포함한 크기와 비용 검사를 통과한 경우만 본문을 같은 값에 저장한다. 초과하면 기존 외부 체크포인트를 사용한다.

서버의 소유자/버전 검증, 업무 직렬화, 로드 완료 게이트, 전체 저장 ACK, 저장 세대 확인, 불확실한 저장 후 차단, 보상·결제 중복 방지, replay 선저장/owner 확정 후 정리, UserLeave 저장은 유지했다. 자체 계정 세션·잠금·서버 장애 인계 기능은 추가하지 않았다. packed 체크섬은 손상 검출용이며 권한 검증을 대신하지 않는다.

## 비용 비교

4000 UTF-8 바이트 단위 올림, 키별 합산, Transact 2배를 적용한 추정치다. Get·Set·Delete는 서로 다른 예산이며 Batch를 한 번 호출한다고 모든 키가 1크레딧이 되지 않는다. Delete는 요청 키 개수로 보수적으로 계산했다. 공식 규정: [DataStorage 크레딧](https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1045).

### 동일한 자동 탐험 전체 경로

현재 소스의 신규 13도메인 계정 → 파견 → 96회 진행/5회 전투 확인 → 정산/보상 → 퇴장 → 전체 재로그인 → 보존된 전투 기록 읽기를 실행했다. 명령은 양쪽 모두 101개이며 입력 계정·업무 ID·RNG·명령이 같다. 대조군은 packed/inline writer를 모두 끈 현재 저장 경로다. 전후 모두 현재 JSON 검증과 코덱을 사용하므로 중복 재직렬화 제거의 CPU 절감은 이 비용 표에 별도로 계상하지 않았다.

| 그룹 | 기존 형식 | 최적화 | 변화 |
|---|---:|---:|---:|
| Set | 3,788 | 1,471 | -61.2% |
| Get | 211 | 211 | 동일 |
| Delete | 107 | 89 | -16.8% |
| ListSorted | 3 | 3 | 동일 |

모든 공개 응답, 최종 13도메인의 논리 값, 진행 세션/RNG, 보존된 전체 아카이브가 일치했다. 실제 데이터베이스 대신 native 형태의 호스트 저장소를 사용한 코드 실행 비교이며 플랫폼 과금 실측은 아니다. 테스트용 시간 진행을 실제 플레이 분당 소비로 환산하지 않았다. 최종 증거: [credit_optimization_complete.json](credit_optimization_complete.json). 실행 중 입력 변경은 없었다. 앞선 비교에서도 약 61~62% 절감을 관측했으며 최종 표는 위 파일만 기준으로 삼는다.

공유 캠페인·시장·리그·LiveOps·다른 이용자의 활동과 실제 네트워크/렌더링은 이 비교에 포함되지 않는다. 실패/재시도와 장기 보관 기록의 만료도 별도 시나리오다. 이에 따라 JSON의 `fullFlowComplete`와 `operationalPassClaimed`는 `false`로 유지한다. 위의 전체 경로는 명시한 한 계정의 탐험 수명주기를 뜻하며 월드 전체 운영 검증 완료를 뜻하지 않는다.

계정 fixture가 codec class를 재로드하면서 대조군의 writer 설정을 덮어쓰는 측정 오류를 수정했다. 선택값을 재로드 이후 적용하고 실제 실행값도 검사한다. 최신 `TransactSetByInfoAndWait`·운영 이력 키를 비용에 포함했다. 잘못된 초기 비교는 채택하지 않았다.

### Maker의 실제 저장소

동일 논리 ActiveRun 표본 176,397바이트에서 기존 v4 표현은 159,301바이트였다. 최종 native 저장 값은 58,962바이트였다. 기존 저장은 본문 40크레딧 × 2와 작은 운영 저널 1크레딧 × 2, 새 저장은 한 값 15크레딧으로 환산된다. 게임 진행·재화를 변경하지 않고 현재 값을 그대로 coordinator로 저장했다.

```text
ATOMIC_SAVE_ATTEMPT reason=MANUAL_COMMAND bytes=58962 byKey=ActiveRun:58962 method=BatchSetAndWait
CREDIT_OPT_COMPLETE_SAVE saved=true code=0 stored=58962 exact=true memoryUnchanged=true
CREDIT_OPT_COMPLETE_COLD ready=true code=0 stored=58962 exact=true memoryUnchanged=true
```

저장 후 GetAndWait와 새 Play 세션의 로드를 각각 확인했다. `dirtyAfter=true`는 다른 dirty 도메인이 있다는 뜻이며 전체 계정이 clean이라는 판정은 하지 않는다. 자세한 로그와 재현 스크립트: [native 검증](credit_optimization_native.json).

## 보호 및 호환성 검증

관련 회귀 테스트 **81개 통과**:

| 검사 | 수 | 확인한 핵심 경로 |
|---|---:|---|
| manual_command_response_regression | 12 | 소유자 위조·버전·중복 명령/ACK·저장 전 결과 공개 금지 |
| storage_credit_integration_regression의 coordinator/관측 검사 | 25 | timeout·부분/누락 ACK·저장 후 예외·후속 저장 차단·세대·복수 참여자/영수증 |
| live_inline_checkpoint_credit_regression | 32 | 재접속·이중 보상 방지·replay·크기 초과 외부화·혼합 형식·인계·cleanup |
| active_run_codec_credit_regression | 4 | 기존 사전·지문·v2/v3/v4/v5 읽기 호환 |
| active_run_packed_credit_regression | 8 | 손상·길이·중첩 형식 거부·writer 롤백·Unicode·원문 복원·압축 경계 |

추가로 기존 바이트별 압축기와 179개 입력을 비교하여 압축 스트림과 작업량 판정이 모두 같고 원문이 정확히 복원됨을 확인했다. 24개 경계 표본은 이전 압축기의 고정 해시와 비교하는 회귀 검사로 남겼다. Maker 빌드는 변경 전/후 오류 0개, 기존 경고 42개로 같다.

전체 저장소 검사 파일의 기존 support fixture 4개와 별도 전체 native I/O 계측 coverage 검사는 위 통과 수에 포함하지 않는다. 이번 작업과 무관한 지원 도구 의존성/계측 누락까지 해결했다는 뜻은 아니다. Maker에는 변경 전부터 운영자 UI의 `RESULT_PAYLOAD_INVALID` 오류가 관찰되므로 전체 런타임 오류 0개를 주장하지 않는다.

## 지연과 남은 범위

MakerScript 직접 실행은 일반 서버 콜백과 다른 지연을 보여 성능 근거에서 제외했다. 일반 TimerService 콜백에서 이전 인코더 본문과 최종 인코더를 같은 176,397바이트 입력으로 비교했다. 각 표본의 전체 복원 값은 동일했다.

| 표본 | 기존 인코딩 ms | 최종 인코딩 ms |
|---|---:|---:|
| 1 | 644 | 1,791 |
| 2 | 991 | 520 |
| 3 | 1,111 | 536 |

반복 구간의 연산은 줄었지만 첫 표본의 지연과 편차가 남았다. **쾌적함이나 동시 접속 환경의 p95/p99를 보장하는 측정은 아니다.** 초기 여러 표본을 한 콜백에 넣은 벤치는 10초 실행 제한에 걸렸고, 위 최종 측정은 콜백을 나눠 실행했다. 실제 게임의 저장 간격을 늘리거나 서버 확정 전에 보상을 공개하지 않았다.

기본 제공량을 제외한 월드 공용 풀의 인원 증가분은 Get/Set 각각 유저당 10/분이다. 이것은 개인별 전용 저장소 예산이 아니다. 현재 큰 수동 체크포인트 표본만으로도 Set 15가 필요하며, 자동 탐험의 누적 저장과 전투 기록/아카이브 읽기 비용도 남아 있다. 따라서 이번 변경을 분당 예산 달성 또는 출시 부하 합격으로 해석하지 않는다. 추가 구조 변경은 자주 바뀌는 진행 정보와 변경 없는 큰 스냅샷을 분리하는 방식을 검토해야 하며, 소유 참조·확정 순서·복구·중복 방지 계약을 함께 설계해야 한다.

writer를 되돌릴 때는 packed/inline 쓰기 플래그만 끄고 이미 저장된 값을 읽는 reader를 유지한다. 퇴장 저장과 플랫폼 책임 경계는 [MSW 책임 경계](../../MSW_Responsibility_Boundary.md)를 따른다.

## 문서 반영

`Docs/Architecture_Guide.md`, GDD 부록 02·10·17·18의 현재 구현 설명을 갱신했다. `GameDesignDocument.md`, `StateMachine_Matrix.md`, `DATA_EDIT_HERE.md`, `ASSET_EDIT_HERE.md`에는 충돌하는 서술이 없어 변경하지 않았다. 게임 기획 의도·데이터 표·Archive·동시에 진행 중인 balance 작업은 변경하지 않았다.
