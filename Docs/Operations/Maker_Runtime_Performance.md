# Maker Play mLua 실행 성능 조사

> 조사일: 2026-08-27 / **재확인: 2026-08-28 (§12)**  
> 대상: Maker Play, `maker_execute_script`, 컴파일된 `.mlua` 서버 실행 경로  
> 상태: 원인 **계층** 특정 완료. Maker 내부의 정확한 구현 원인은 확인하지 못함.
>
> ⛔ **성능 수치를 만들거나 인용하기 전에 §9.3과 §12를 읽어라.** 2026-08-28에 같은 함정을 다시
> 밟아 존재하지 않는 제품 결함(챔피언스 라운드 43분)을 보고하고 CSV까지 바꿨다. 실제는 355 ms다.

## 0. 결론

이번 조사 범위에서는 **H1이 성립한다.** 비정상적인 고정 비용은 Maker Play 전체나 mLua 런타임 전체가 아니라, `maker_execute_script`가 만든 **동기 호출 스택**에 결합되어 있다.

- `server_main`의 MakerScript 순수 루프: 10,000회에 **3,491 ms**
- 그 스택에서 호출한 컴파일된 Logic 메서드의 같은 루프: 10,000회에 **3,482 ms**
- 컴파일된 Logic을 서버 타이머로 지연 실행: 1,000,000회에 **12 ms**
- 클라이언트에서 서버 RPC를 유발해 실행: 1,000,000회에 **13 ms**
- 실제 UI `Navigate` → Bridge RPC → 서버 자동탐험 경로:
  - `STEP_TIMING` 27건: 평균 **2.852 ms**, 최대 **8 ms**
  - `BT_TIMING` 13건: 평균 **1.385 ms**, 최대 **3 ms**

따라서 `maker_execute_script` 아래에서 관측한 자동탐험 1스텝 5.217초, BT 1틱 2.36초, 전투 1판 약 35초는 실제 게임의 연산 성능을 대표하지 않는다. 동기 MakerScript 호출 스택의 계측·평가 계층에서 발생한 비용으로 해석해야 한다.

정확히 어떤 Maker 내부 장치가 이 비용을 만드는지—예를 들어 명령어별 디버그 훅, 인터프리터 계측, 브리지 평가기—는 공개된 정보와 이번 실험만으로 **확인하지 못했다**. 확정한 것은 그 구현 방식이 아니라 비용이 붙는 **호출 경계**다.

## 1. 가설 판정

| 가설 | 판정 | 근거 |
|---|---|---|
| H1. `maker_execute_script` 호스트/동기 호출 스택만 느리다 | **성립** | 같은 컴파일 메서드가 MakerScript에서 동기 호출될 때 10,000회 3,482 ms였지만, 타이머 경계 뒤에서는 1,000,000회 12 ms, RPC 경계 뒤에서는 13 ms였다. |
| H2. Maker Play 전체가 느리다 | **이번 서버 경로에서 반증** | Maker Play를 유지한 채 서버 타이머와 클라이언트→서버 RPC 경로가 정상 속도로 실행됐다. 실제 UI/Bridge 자동탐험 계측도 ms 단위였다. |
| H3. mLua 런타임이 원래 초당 약 3천 연산이다 | **반증** | 같은 Maker Play의 컴파일된 서버 코드가 별도 호출 스택에서는 초당 약 7,700만~8,300만 루프 반복을 수행했다. 출시 게임의 정상 체감과도 일치한다. |

H2의 판정 범위는 이번에 시험한 Maker Play의 서버 타이머, 서버 RPC, UI/Bridge 자동탐험 경로다. 모든 엔진 서브시스템과 모든 클라이언트 경로가 동일하다고 일반화하지 않는다.

## 2. 원인 계층

관측된 경계는 다음과 같다.

```text
느린 경로
maker_execute_script(context=server_main)
  └─ MakerScript 동기 평가 스택
      └─ 컴파일된 Logic 메서드
          └─ 순수 mLua 루프                 ← 고정 비용 전파

정상 경로 A
maker_execute_script(context=server_main)
  └─ 서버 타이머만 등록하고 반환
      └─ 다음 타이머 콜백
          └─ 컴파일된 Logic 메서드          ← 정상 속도

정상 경로 B
maker_execute_script(context=client)
  └─ 클라이언트 요청만 발행하고 반환
      └─ @ExecSpace("Server") RPC 경계
          └─ 컴파일된 서버 Logic 메서드      ← 정상 속도
```

컴파일된 `.mlua`라는 사실만으로 느린 것은 아니다. **MakerScript가 시작한 동기 스택 아래에 있느냐**가 이번 실험의 구분자였다. 이는 컴파일된 메서드 내부까지 비용이 전파된다는 기존 관측과도 맞는다.

## 3. 측정 조건과 방법

### 3.1 공통 조건

- 동일한 Maker Play 세션에서 비교했다.
- 서버 순수 루프는 `acc = acc + i`만 수행했다.
- 루프 내부에는 프로젝트 로직과 `log()`가 없었다.
- 시간은 `DateTime.UtcNow.Elapsed`의 유닉스 ms 차이와 `_UtilLogic.ElapsedSeconds()`를 함께 기록했다.
- `maker_execute_script` 호출 후에는 항상 `maker_logs(kind="normal")`에서 실제 실행 결과와 오류를 확인했다.
- 각 좁은 프로브 전에 로그를 비워 완료 마커와 오류를 분리했다.
- 장시간 고정 대기 대신 완료 마커를 폴링했다.

`DateTime.UtcNow.Elapsed`는 ms 정밀도이므로 0 ms는 비용이 없다는 뜻이 아니라 **1 ms 미만이라 분해하지 못했다**는 뜻이다.

### 3.2 프로브 배치

임시 벤치마크 Logic은 전투 소스 핀 밖인 `RootDesk/MyDesk/Testing/`에 만들었다. 다음 범위는 수정하지 않았다.

- `RootDesk/MyDesk/Combat/**`
- `CombatSkillCatalogLogic`
- `ManualExplorationEncounterDomainLogic`
- `ManualExplorationRivalPlunderPolicyLogic`
- 전투 관련 CSV 7종

조사 후 임시 Logic과 임시 메서드는 모두 제거했다. 전투 회귀 소스 핀을 갱신하거나 6시나리오 픽스처를 다시 실행하지 않았다.

### 3.3 순수 루프

MakerScript와 컴파일된 메서드 모두 실질적으로 다음 본문을 사용했다.

```lua
local started = DateTime.UtcNow.Elapsed
local acc = 0
for i = 1, iterations do
    acc = acc + i
end
local elapsedMs = DateTime.UtcNow.Elapsed - started
```

컴파일된 메서드는 세 경로로 불렀다.

1. `server_main` MakerScript에서 직접 동기 호출
2. `server_main` MakerScript가 `_TimerService:SetTimerOnce(...)`만 등록하고 반환한 뒤 콜백에서 실행
3. 클라이언트 MakerScript가 `@ExecSpace("Server")` 메서드를 요청하고, 서버 RPC 수신 스택에서 실행

## 4. 원시 측정값

### 4.1 이번 세션의 순수 루프

| 실행 경로 | 반복 | UTC 경과 | `_UtilLogic` 경과 | 환산 처리량 |
|---|---:|---:|---:|---:|
| `server_main` MakerScript 본문 | 1,000 | 348 ms | 349 ms | 약 2,874회/초 |
| `server_main` MakerScript 본문 | 10,000 | 3,491 ms | 3,491 ms | 약 2,864회/초 |
| MakerScript가 컴파일된 Logic을 동기 호출 | 10,000 | 3,482 ms | 3,481 ms | 약 2,872회/초 |
| 타이머 콜백의 컴파일된 Logic | 10,000 | 0 ms | 0 ms | 측정 해상도 미만 |
| 타이머 콜백의 컴파일된 Logic | 1,000,000 | 12 ms | 12 ms | 약 83,333,333회/초 |
| 클라이언트→서버 RPC의 컴파일된 Logic | 10,000 | 0 ms | 0 ms | 측정 해상도 미만 |
| 클라이언트→서버 RPC의 컴파일된 Logic | 1,000,000 | 13 ms | 약 14 ms | 약 76,923,077회/초 |

누산 결과도 각각 예상값과 일치했다. 1,000,000회 결과는 `500000500000`이었다.

직접 동기 경로와 타이머 경로의 처리량 차이는 약 **29,000배**, RPC 경로와는 약 **26,800배**다. 이 배수는 범용 mLua 벤치마크가 아니라 이 Maker 버전·프로브·루프에서 얻은 비교값이다.

### 4.2 이전 세션의 재현값

사용자가 다른 세션에서 측정한 값은 이번 측정과 같은 기울기를 보였다.

| 경로 | 반복 | 시간 |
|---|---:|---:|
| `server_main` MakerScript 순수 루프 | 10,000 | 3,599 ms |
| `server_main` MakerScript 순수 루프 | 100,000 | 34,899 ms |

10배 반복에서 시간이 약 10배가 되는 선형성, 그리고 이번 세션의 10,000회 3,491 ms 재현은 GC 정지나 특정 프로젝트 알고리즘보다 **반복 명령당 고정 비용**과 일치한다.

## 5. 결정 실험: UI → Bridge → 서버

### 5.1 경로 확인

자동탐험 진입은 뷰 Logic의 `Open()`을 직접 호출하지 않고 다음 경로를 사용했다.

```lua
_UIScreenStateLogic:Navigate("OPEN_AUTO", payloadJson)
```

normal 로그에서 다음 완료 증거를 확인한 뒤에만 다음 단계로 진행했다.

```text
DE-UI OWNER layer=MODAL screen=AUTO_EXPLORATION modalCount=1
DE-UI TRANSITION_DONE action=OPEN_AUTO layer=MODAL screen=AUTO_EXPLORATION
```

화면 내부 동작은 `AutoExplorationUILogic`의 버튼 와이어링을 먼저 읽었다. 버튼 핸들러가 `self:SubmitAutoDispatch()`를 그대로 호출하고, 이 메서드가 `_GameRequestBridgeExplorationLogic:RequestStartAutoExploration(...)`을 호출함을 확인했다. Bridge 메서드는 `@ExecSpace("Server")`이므로 서버 자동탐험 연산은 클라이언트의 MakerScript 호출 스택이 아니라 RPC 수신 스택에서 시작된다.

첫 시도인 `squad-01`은 `CHARACTER_HEAVY_INJURY`로 정상 거부되어 성능 표본에서 제외했다. 유효한 `squad-02`로 다시 진입해 실행했다. 이 실험은 Maker의 로컬 테스트 저장 상태에서 자동탐험을 실제로 시작했으므로 해당 테스트 상태에는 작업·보상 관련 변화가 있을 수 있다.

### 5.2 실제 경로 측정값

서버는 다음 완료 결과를 냈다.

```text
DE-APP JOB_START_IMMEDIATE squad=squad-02 dungeon=DUN_LOW_FOREST directive=BOSS claimCode=OK
DE-PH1 CLIENT_RESULT operation=StartAuto ok=true code=OK version=3
```

해당 실행의 타이밍 로그를 집계했다.

| 항목 | 건수 | 최소 | 평균 | 최대 | 합계 |
|---|---:|---:|---:|---:|---:|
| `DE-AUTO STEP_TIMING` | 27 | 0 ms | 2.852 ms | 8 ms | 77 ms |
| `DE-AUTO BT_TIMING` | 13 | 약 1 ms | 1.385 ms | 약 3 ms | 18 ms |

전투 완료 마커는 2건이었다.

| 전투 | `endTick` | `decisions` | `cues` | 승자 |
|---|---:|---:|---:|---|
| 1 | 199 | 68 | 239 | MONSTER |
| 2 | 128 | 54 | 210 | MONSTER |

관련 시작·완료 로그는 모두 콘솔의 동일한 표시 시각 `2026-08-27T17:20:13`에 기록됐다. 이 콘솔 타임스탬프는 1초 단위이므로, 두 전투 각각의 정확한 ms 시간과 전체 실행의 정확한 sub-second 시간은 **확인하지 못했다**. 다만 기존 동기 MakerScript 경로에서 전투 한 판이 약 35초였던 현상은 재현되지 않았고, 더 큰 전투 두 건을 포함한 서버 흐름이 같은 표시 초 안에 완료됐다.

### 5.3 기존 계측과의 비교

| 계측 | `maker_execute_script` 동기 스택 | UI/Bridge RPC 실제 경로 |
|---|---:|---:|
| 탐험 1스텝 | 5.217 s (`choose=2.448`, `apply=2.684`) | 최대 0.008 s, 평균 0.002852 s |
| BT 1틱 | 2.36 s | 최대 약 0.003 s, 평균 0.001385 s |
| 전투 | 이전 픽스처 기준 약 35 s/판 | 개별 ms 미확인; 두 전투와 전체 흐름이 같은 1초 표시 구간에서 완료 |

`STEP_TIMING`과 `BT_TIMING`은 `if not Environment:IsPublishedPlay()` 조건으로 Maker에서만 출력되지만, 이번 실제 경로에서도 계측값 자체는 ms 단위였다. 따라서 이 로그 조건이 초 단위 지연의 원인은 아니다.

## 6. `log()` 비용 분리

정상 서버 RPC 스택에서 같은 컴파일 메서드로 짧은 로그 묶음을 실행했다.

| 경로 | 로그 수 | UTC 경과 | `_UtilLogic` 경과 |
|---|---:|---:|---:|
| 클라이언트→서버 RPC | 1 | 0 ms | 0 ms |
| 클라이언트→서버 RPC | 5 | 1 ms | 0 ms |
| 클라이언트→서버 RPC | 20 | 3 ms | 3 ms |
| `server_main` MakerScript가 같은 메서드를 동기 호출 | 20 | 34 ms | 35 ms |

0 ms 표본은 측정 해상도 미만이다. 또한 동기 20로그의 34 ms에는 루프, 문자열 생성, 호출 자체에 붙은 MakerScript 스택 비용이 섞여 있으므로 이를 순수 로그 백엔드 비용이라고 부를 수 없다.

정상 RPC 경로의 20로그가 약 3 ms였으므로, 스텝당 5줄 이상인 자동탐험 로그는 약간의 비용을 더할 수 있어도 1스텝 5.217초나 로그 1줄인 전투 35초를 설명하지 못한다.

## 7. 전투 결정성 픽스처 해석

기존 `_CombatDeterminismFixtureLogic:RunDiagnostics`는 6시나리오 × 2회, 총 12전투에 약 7분 30초가 걸렸다. 전투 하나는 대표적으로 `endTick=68`, `decisions=29`, `cues=98`, 완료 로그 1줄이었다.

이번 조사 결과에 따라 이 실행 시간은 다음처럼 취급한다.

- 픽스처가 낸 결정성 결과·해시·판정의 의미까지 자동으로 무효가 되는 것은 아니다.
- 그러나 `maker_execute_script`에서 픽스처를 동기 호출해 얻은 **경과 시간은 전투 런타임 성능 자료로 사용하면 안 된다.**
- 장시간 실행은 전투 알고리즘 자체보다 MakerScript 동기 호출 스택의 반복 비용이 지배한 것으로 설명된다.
- 동일 픽스처를 성능 측정에 쓰려면 타이머, RPC, 실제 게임 이벤트처럼 MakerScript 동기 스택을 끊는 진입점을 별도로 사용해야 한다.

## 8. 새 메서드가 `nil`이던 현상

이전 세션에서는 `TestingFixtureRunnerLogic`에 임시 메서드를 추가한 뒤 `stop → refresh → play`를 했을 때 기존 메서드는 보이지만 새 메서드만 `nil`인 현상이 있었다.

이번에는 같은 절차로 다음 세 곳을 시험했다.

- 기존 대형 `TestingFixtureRunnerLogic`: 추가 전 메서드 38개, 새 메서드까지 접근 성공
- 기존 소형 `ManualRewardSummaryFixtureLogic`: 추가 전 메서드 14개, 새 메서드 접근 성공
- 새 `MakerRuntimePerformanceProbeLogic`: 새 메서드 접근 성공

관측 로그:

```text
DE-PERF HOTADD largeMethod=true smallMethod=true newLogicMethod=true
largeValue=39001
smallValue=15001
```

따라서 이번 세션에서는 현상을 **재현하지 못했다**. Maker 완전 재시작은 필요하지 않았고, 적어도 39개 메서드가 있는 클래스에서 메서드 수 한계의 증거도 나오지 않았다.

이전 실패의 정확한 원인은 확인하지 못했다. refresh 완료 전 접근, 런타임 등록 레이스, 오래된 인스턴스/캐시 등은 가능한 추론일 뿐이며 실측으로 확정하지 않았다. 재발하면 다음을 같은 로그 구간에 남겨야 한다.

1. stop 완료 시각
2. refresh 응답과 build 오류
3. play 후 클래스 준비 마커
4. 기존/신규 메서드의 `nil` 여부
5. 같은 절차를 완전 재시작 전후에 각각 한 번 비교한 결과

## 9. 향후 에이전트 실행 지침

### 9.1 정적 도구로 우선 검증할 것

다음 항목은 긴 MakerScript 픽스처를 돌리기 전에 로컬 정적 도구로 검증한다.

- `.d.mlua` 기반 API 이름, 시그니처, ExecSpace, 타입 적합성
- mLua 정적 감사, 호출 관계, 금지 패턴, 데이터 스키마
- CSV/데이터 참조 무결성, ID 중복·누락, 정렬과 정규화
- 프로젝트의 Node/CJS 회귀 검사, 소스 핀과 해시
- 순수 결정성 로직에 대응하는 호스트 측 픽스처가 있으면 그 결과
- UI 액션 등록과 `SupportWire*` 버튼 와이어링의 정적 확인

정적 검사가 통과했다고 Maker 빌드나 런타임까지 성공했다고 보고하면 안 된다. 정적 도구와 Play 검증의 책임 범위를 분리한다.

### 9.2 Play에서만 검증할 것

Play는 엔진과 실제 실행 경계가 필요한 다음 항목에 한정한다.

- 새 `.mlua`/`.codeblock` 등록과 refresh 후 빌드
- `@ExecSpace` RPC, 동기화, 이벤트 전달, 생명주기
- UI `Navigate` 전환, 화면 소유권, 실제 버튼 핸들러 경로
- 엔진 네이티브 서비스와 컴포넌트의 실제 동작
- 서버/클라이언트 상호작용, 저장소·Room·맵 상태
- 짧은 통합 스모크와 완료 마커

### 9.3 성능·장시간 검증 규칙

1. `maker_execute_script`는 **얇은 트리거**로만 사용한다.
2. 반복 연산, 전체 전투 픽스처, 대량 데이터 순회는 동기 MakerScript 스택에서 실행하지 않는다.
3. 성능을 볼 때는 타이머, RPC, 이벤트, 실제 UI/Bridge 경계 중 하나를 넘어간 뒤 컴파일 코드가 실행되게 한다.
4. `maker_execute_script status=ok`는 전달 성공일 뿐이다. 매 호출 뒤 normal 로그에서 내부 오류와 완료 마커를 확인한다.
5. 좁은 프로브 직전에 로그를 비우고, 고정 sleep 대신 완료 마커를 폴링한다.
6. 타이밍 결과에는 최소한 `Maker/Published`, `client/server`, `MakerScript 동기/Timer/RPC/UI` 진입 경로를 함께 기록한다.
7. 동기 MakerScript에서 얻은 경과 시간을 출시 성능 추정이나 회귀 임계값으로 쓰지 않는다.
8. 전투 소스 핀 밖에 임시 프로브를 두고, 종료 후 제거한다. 핀 대상에 벤치마크 메서드를 넣지 않는다.
9. UI 화면 진입은 반드시 `_UIScreenStateLogic:Navigate(...)`를 사용하고 `DE-UI TRANSITION_DONE` 뒤에만 후속 동작을 수행한다.
10. 실제 경로가 데이터 상태를 바꿀 수 있으면 시험 대상과 발생한 로컬 상태 변화를 기록한다.

권장 성능 프로브 형태는 다음과 같다.

```text
MakerScript: 요청 ID와 입력만 전달하고 즉시 반환
    ↓ Timer / RPC / Event / UI Bridge
Compiled mLua: 시작 시각 기록 → 실제 연산 → 종료 시각/완료 마커 1회 기록
    ↓
maker_logs: 완료 마커와 오류 확인
```

## 10. 확인하지 못한 것

- Maker 내부에서 명령어당 고정 비용을 만드는 정확한 구현 장치
- 다른 Maker 버전, 다른 운영체제, 다른 클라이언트 실행 컨텍스트에서도 동일한 배수인지
- 출시 환경의 정확한 루프 처리량과 개별 전투 ms 시간. 출시 게임은 체감상 정상이라는 사용자 관측만 있으며 이번 세션에서 별도 출시 프로파일링은 하지 않았다.
- 이전 세션의 hot-add 메서드 `nil` 현상의 정확한 재현 조건
- 모든 Maker 엔진 서브시스템이 서버 타이머/RPC와 같은 성능 특성을 갖는지

이 미확정 항목들은 H1/H2 판정에 필요한 경계 실험과 구분된다. 이번 결론은 동일 Maker Play 안에서 같은 컴파일 메서드가 동기 MakerScript 스택에서는 느리고, 타이머·RPC 경계 뒤에서는 정상 속도였다는 직접 비교에 기반한다.

## 11. 조사 종료 상태

- 성능 개선 코드는 만들지 않았다.
- 임시 성능 프로브와 hot-add 메서드를 제거했다.
- cleanup 후 Maker build 로그: **Error 0**, Warning 9, Info 582
- cleanup 후 Play에서 `TESTING_FIXTURE_RUNNER_READY`, `COORDINATOR_READY routes=39`, `LOCALE_OK`를 확인했다.
- cleanup 후 runtime Error: **0**
- Maker는 조사 종료 시 `map01`의 **Edit 모드**로 복구했다.


## 12. 재발 사례 (2026-08-28) — §9.3 규칙 7을 그대로 다시 밟았다

이 문서가 이미 존재하고 §9.3 규칙 7이 "동기 MakerScript에서 얻은 경과 시간을 출시 성능 추정이나
회귀 임계값으로 쓰지 않는다"를 명시한 상태에서, 다음 세션이 같은 함정을 밟아 **존재하지 않는 제품
결함을 계획서에 기록했다.**

### 12.1 무엇이 잘못 보고됐는가

| 주장 | 실제 |
|---|---|
| 챔피언스 공유 라운드 1회 ≈ **43분** → 출하 불가 | **355 ms** |
| 자동탐험 1스텝 벽시계 ≈ **4.5~6.8초** | **0.002 ~ 0.019초** |
| 스텝 수 **576** | **66** (`576`은 `AUTO_MAX_STEPS × 파티수` **상한**이지 실행 수가 아니다) |
| `BuildRivalPlunderPlan` 추첨당 **51 ms 상수** | 동기 스택 고정 비용. 제품 경로에서 재현되지 않음 |
| `PLUNDER_LARGE` 행이 **306초** 정지를 유발 | 정지 없음. 전체 스위트 **166건 / 6.1초** 완주 |
| 내부 계측과 벽시계가 **570배** 어긋남 | 어긋나지 않았다. 단위는 초이고 두 값은 일치했다 |

`itemUnits` 상한을 3,000 → 30으로 낮춘 데이터 변경이 이 잘못된 근거로 커밋됐고(`4e11dc32`),
되돌렸다.

### 12.2 이번 세션의 경계 대조 (§1 H1의 3차 확인)

같은 Play 세션에서 같은 컴파일 메서드를 두 경로로 실행했다.

```text
동기 execute_script  : STEP_TIMING total = 4.905 / 5.318 / 6.768 s
타이머 경계 뒤        : STEP_TIMING total = 0.002 ~ 0.019 s
```

부수 측정값(전부 **동기 스택 기준이므로 제품 성능이 아니다**):

| 항목 | 값 |
|---|---:|
| `log()` 1회 (3회 결합 + `tostring`) | 2.075 ms (200회 415 ms) |
| 순수 루프 1반복 (`acc = acc + i`) | 0.351 ms (1,000/5,000/20,000회에서 선형) |

**로그는 범인이 아니다.** 스텝당 5~6줄이면 ~12 ms이고 5,300 ms의 0.2%다. 로그 밀도 가설로
초 단위 지연을 설명하려는 시도는 이 수치에서 기각된다.

### 12.3 `_UtilLogic.ElapsedSeconds` 단위 — 초

네이티브 선언(`Environment/NativeScripts/Logic/UtilLogic.d.mlua:6`)이 "elapsed time in seconds"다.
실측으로도 확인했다 — 벽시계 17초 간격에서 Δ = 356.622 − 338.714 = **17.908**.

같은 코드베이스에 `DateTime.UtcNow.Elapsed`(ms)가 함께 쓰이므로 **두 시간원의 단위를 섞지 마라.**
계측 로그를 읽을 때 단위를 확인하지 않으면 1,000배 오독이 생긴다.

### 12.4 판정 규칙 (추가)

- ⛔ **`execute_script`에서 나온 초 단위 경과 시간은 제품 신호가 아니다.** 그것은 **측정 경로를
  잘못 잡았다는 신호**다. 제품 판정 전에 반드시 타이머·RPC·UI 경계 뒤에서 재측정한다.
- 성능 수치를 문서에 적을 때는 **진입 경로를 함께 적는다**(§9.3 규칙 6). 경로가 적혀 있지 않은
  과거 수치는 재측정 없이 인용하지 않는다.
- 픽스처 상한·예산 같은 **데이터 값을 성능 근거로 바꾸기 전에** 그 근거가 어느 경로에서 나왔는지
  확인한다. 이번 사고는 함정 수치가 곧바로 CSV 변경으로 이어졌다.

## 13. MCP 도구 함정

### 13.1 `maker_logs`는 `lines` 인자를 무시한다

`lines=3`으로 호출해도 버퍼 전체가 반환된다(실측: `count=203`, `count=493`). 도메인 픽스처 스위트
1회는 **약 8,700~10,300줄**을 남기므로, 그대로 조회하면 응답이 잘리거나 컨텍스트를 삼킨다.

**명시 QA 관용구** — 2026-09-08부터 readiness 확인을 포함한 `RunReadinessDiagnostics`로 진입한다. 요약 echo는 탐색 편의이며 원시 fixture 로그를 대체하지 않는다.

```lua
local summary = "PENDING"
_TimerService:SetTimerOnce(function()
    local r = _TestingFixtureRunnerLogic:RunReadinessDiagnostics()
    summary = "ok=" .. tostring(r.ok) .. " cases=" .. tostring(r.cases)
end, 1)
_TimerService:SetTimerOnce(function() log("ECHO " .. summary) end, 70)
```

두 클로저가 같은 지역 변수를 공유한다. 모든 execute 뒤 normal 로그를 확인하고, BEGIN·하위 결과·완료 및 오류를 원시 파일로 보존한다. 보존 전에 로그를 지우지 않는다. 완료 시각은 고정 70초 타이머로 판정하지 않으며, `ECHO PENDING`이면 완료 로그를 더 기다린다. 긴 진단 중 다른 execute를 끼워 넣지 않고 로그 조회로 진행을 관찰한다.

### 13.2 `.csv` 반영 사이클

2026-08-28 기록은 `stop → refresh → play`를 **2회** 돌린 뒤 새 값이 들어왔다고 했으나,
같은 날 `DomainFixtureData.csv` 되돌리기에서는 **1회로 반영됐다.**

따라서 "항상 2회"가 아니라 **"반영을 횟수로 가정하지 말고 값으로 확인한다"** 가 규칙이다.

```lua
local data = _GameDataRepositoryLogic:GetTable("DomainFixtureData")
for row = 1, data:GetRowCount() do
    if (data:GetCell(row, "fixtureId") or "") == "PLUNDER_LARGE" then
        log("CSV_LIVE " .. tostring(data:GetCell(row, "expectedJson")))
    end
end
```

`GetTable`은 **userdata(DataSet)** 를 반환한다. `#rows`를 쓰면 `[LEA-2002] AttemptToGetLength`가
나므로 `GetRowCount()` / `GetCell(row, column)`을 쓴다.

## 14. 던전 내부 최적화 검토 (2026-10-13, 호스트 비교)

아래 표는 현재 연출을 유지하는 최적화 가능성과 유지보수성에 대한 **적용 전 검토 기록**이다. 이 검토 단계에서는 게임 소스·CSV·저장 스키마를 수정하지 않고 기존 mLua를 실행하는 호스트에서 작업량을 셌으며, 1·2번의 비교안만 임시 메모리에 설치했다. 표의 수치는 Maker/Published의 프레임 시간·FPS나 개선 완료 판정이 아니다. 이후 사용자 승인으로 네 항목을 적용한 결과는 §14.1에 구분한다.

| 우선순위 | 관찰·위치 | 제안과 유지할 경계 | 근거 |
|---|---|---|---|
| 1 | MasterDataValueLogic.CaptureTableState/RestoreTableState; SharedBossClockSupportLogic.AdvanceAuthority | 원복 대상 전체와 참조 정체성을 유지하고, 항목마다 만드는 {key,value} 테이블을 테이블별 얕은 항목 맵으로 바꾼다. 같은 두 메서드가 표현과 복원을 함께 소유하게 한다. 스냅샷 범위 축소·실패 보호 제거는 하지 않는다. | 일반·히든 보스 전투 각 200단계/던전 10틱의 호스트 입력에서 스냅샷 220회, 누적 항목 1,693,909개를 보관했다. 종료 시 스냅샷은 대상 테이블 1,728개·항목 10,832개였다. 함수 본문의 임시 테이블 생성 수는 기존 14,291개 → 비교안 3,459개(약 76% 감소). 참조 공유·순환·false·콜백·기존 영수증 복원 검사와 기존 전이 실패 회귀 21건을 비교안에서 통과했다. |
| 2 | CombatReplayDirectorLogic.AppendReplayCues | 매 chunk마다 전체 cue 목록에서 seen/maxSeq를 재생성하는 대신, 현재 ReplayData가 소유한 순서 인덱스를 시작/교체/종료 시 초기화하고 새 항목만 등록한다. 단일 상태 객체로 수명을 묶고 기존 combat/boss ID 검사·중복/누락 감지·ACK·종료 처리를 유지한다. | 20개 cue씩 500회 수신하는 합성 입력에서 기존 과거 기록 순회 2,495,500회, 비교안 초기 과거 기록 순회 1회였다. 양쪽 최종 cue는 10,001개로 같고 새 cue 10,000개 검사는 그대로 수행한다. 중복·같은 묶음 내 중복·순서 역전·누락·sequence 없는 cue·다른 전투·종료 재전송·속도 ACK/진행 신호를 포함한 10개 입력 결과가 일치했다. |
| 3 | CombatInspectionPresenterLogic.Apply/Refresh/Update/HudSkills | cue의 상태 반영과 연출 실행은 즉시 유지하고, 같은 프레임의 중복 UI 쓰기만 한 번 처리한다. 스킬 목록/아이콘/고정 배치와 틱별 쿨타임/남은 시간을 분리한다. 선택·페이지 변경은 즉시, END/Stop 전에 미처리 화면 상태는 정리한다. 새 범용 UI 프레임워크보다 기존 프레젠터 내부의 명확한 메서드 분리가 적합하다. | 실제 Apply/Refresh 경로에 같은 틱의 MOVE cue 20개를 전달하면 전체 Refresh·HUD·선택 패널·툴팁 호출이 각각 20회 발생한다. 출력 포트는 대역이며 렌더 비용 측정은 아니다. 프레임 병합 비교안의 화면 동등성은 아직 검증하지 않았으므로 적용 시 Maker의 쿨타임·효과 만료·일시정지·종료 검사가 필요하다. |
| 4 | PlayerRunStateClientProjectionSupportLogic.ProjectClientManual/BuildClientGraphProjection/BuildClientVisibleNodeSet/ProjectClientNodeStates | 응답 생성 한 번 안에서 방문·발견 노드 집합을 만들고 필요한 하위 투영에 명시적으로 넘긴다. 같은 의미를 별도 루프로 재작성하는 부분을 정리한다. 방문한 노드와 인접해서 보이는 노드의 공개 범위는 구분하며 Run 전체의 장기 캐시는 추가하지 않는다. | 실제 ProjectClientManual 호출에서 BuildClientVisitedNodeSet 3회와 별도 같은 목적 루프 1회, 총 visited 순회 4회를 확인했다. 성능 이득은 앞의 후보보다 작을 수 있으나 공개 규칙의 중복 제거 효과가 있다. 변경안은 아직 적용·동등성 검증하지 않았다. |

1번의 보조 호스트 측정은 같은 완료 Run에서 스냅샷 20회씩 5묶음 실행한 호출당 중앙값으로 기존 7.700ms, 비교안 3.863ms였다. 전체 던전 처리 시간이나 실제 Maker 수치가 아니며, 호스트에 포함된 주변 포트 비용과 분리해 해석한다. 테이블 생성 수 또한 메모리 바이트·GC 시간 측정이 아니다. 220개 스냅샷은 권위 호출 200회와 틱 경계의 중첩 원복 20회를 포함하며, 이를 중복이라는 이유로 제거하면 서로 다른 실패 복원 범위가 바뀐다.

이미 적용된 보호/최적화도 확인했다. 지도 노드·간선/상세 렌더 서명, 탐험 기록 sequence 검사, 가방 cargo 서명, 보스 정적 규칙 캐시, 현재 payload의 JSON 해석 캐시, 서버의 새 cue 구간 추출은 재사용한다. 이를 새 캐시로 중복 포장하거나 지도 전체/전투 전체 DTO를 오래 보관하는 방향은 권하지 않는다. 엔진 모션·피해 표시·효과 개수·업데이트 간격·전투 50ms 단계·난수/동시 처리 순서·던전 배속·저장/영수증 경계는 최적화 대상의 보존 조건이다.

검토 원본과 재현 입력은 프로젝트 밖 C:/Users/k05n1/AppData/Local/Temp/de-dungeon-optimization-g0wcdsv0/의 review_probe.py, review.json, candidate_boundary_tests.txt, visibility_probe.py, visibility.json에 있다. 초기에 공통 호스트에 없는 verify 메서드를 호출한 probe 오류는 조사 스크립트에서 제거하고 전체 비교를 재실행했다. 현재 구현의 결함이나 Maker 오류로 집계하지 않는다. 권장 적용 순서는 1 → 2 → 3 → 4이며, 각 변경의 출력·실패 복구 비교 후 같은 Maker 검증 회차에서 연출을 확인한다.

### 14.1 네 항목 적용·검증 (2026-10-13)

- **RAM 스냅샷**: 최종 구현은 얕은 맵 대신 키·값을 번갈아 보관하는 배열을 쓴다. 필드마다 만드는 테이블을 제거하면서 캡처 순서까지 유지한다. 전체 그래프·공유 참조·순환·빈 테이블·false·콜백·중첩 원복 경계는 유지한다. Maker의 분리된 일반/히든 보스 런에서 대상 1,721개·항목 10,805개를 확인했다. 함수 본문 기준 임시 테이블 생성은 기존 표현 14,250개 → 새 표현 3,445개, 약 75.8% 감소다. 실제 메모리 바이트·GC 지연·FPS 측정은 아니다.
- **리플레이 수신**: 현재 cue 목록의 sequence 인덱스를 시작 시 한 번 만들고 수용한 새 cue만 반영한다. 목록 교체·외부 길이 변경은 다시 구축하고 Stop에서 해제한다. 전투 ID·ACK·진행 신호·중복·누락·순서·종료 계약은 유지한다.
- **전투 상태창**: cue 묶음 끝의 Flush와 구조/시간 갱신을 분리했다. 같은 틱 MOVE 20개의 호스트 검사에서 전체 Refresh 20회 대신 값 갱신 1회이며 아이콘 재할당은 없다. 효과 만료·선택·페이지·hover·언어·END·Stop을 별도로 처리한다. 지연 충돌 결과는 보드의 ApplyCue 포트에서 즉시 Flush하여 HP/MP·상태 표시가 다음 프레임으로 밀리지 않는다. Flush 도중 재생 교체/종료도 세대 검사로 보호한다.
- **지도 투영**: 방문·이벤트 공개·현재 노드를 응답당 한 번 계산한다(기존 4회). 공개된 인접 노드와 실제 발견 노드의 정보 범위, 다음 응답의 새 계산, 자동 탐험의 독립 파티 투영 호출을 유지한다.

호스트 관련 회귀 **166개**와 구조 계약 검사 **836 scripts / failures=0**을 통과했다. 새 회귀는 dungeon_internal_optimization_regression(10), combat_inspection_render_regression(7)이며 기존 재생 수명 회귀에도 Flush 중 종료/교체 검사를 추가했다. 기존 공유 보스 전이 실패 21개, 두 보스 시계·지도 시간·배속·난입·LIVE·인트로·상태창·충돌·투영 검사를 포함한다. 저장 버전·키·ID·영수증·DB 읽기/저장 경로 변경은 없다.

Maker 한 Play 회차(map01, 17:49~17:58 KST)에서 빌드 Error/Warning=0(Info 1,363), 분리 서버 검사 3/3 통과를 확인했다. 배치 중 양쪽 보스 정지, 던전 10틱→각 200단계, 참조를 유지하는 양쪽 시간 원복, 지도 투영을 검증했다. START_MANUAL_REPLAY의 BASE/NODE 전환 완료 후 native UI에서 20개 INSPECTION의 최종 공격력 56·미처리 갱신 해소·sequence 인덱스 재사용·중복 추가 0·충돌 직후 MP 반영·툴팁을 확인했다. 정지 1초 동안 tick=591/쿨타임 비율 0.975가 유지됐고, 2배속 재개 뒤 tick=606/0.625와 효과·툴팁 만료를 확인했다. 종료 시 인덱스·미처리 갱신 해제, 원래 클라이언트 상태 복원, 분리 서버 fixture 해제 및 편집 모드 복귀까지 확인했다.

검증 중 최초 UI fixture는 첫 비-SPAWN을 100,000틱에 두어 기존 인트로가 99,999틱으로 이동하고 다음 틱에 재생을 종료했다. 따라서 probe의 시작 준비 assert 1건이 실패했고, 입력에 1틱 cue를 추가한 뒤 같은 Play에서 성공했다. 제품 코드 오류로 집계하지 않으며 수정된 probe 이후 runtime Error는 0건이다. 정상 실행된 시작 smoke의 시간 경고 1건(worstRunMs=6,716)과 구형 appearance=1을 넣은 분리 서버 fixture의 스키마 경고 6건은 별도로 기록한다. 출시 환경 성능 향상률은 측정하지 않았다.

원본 로그·직전 소스·검증 입력·회귀 결과는 시스템 임시 폴더 C:/Users/k05n1/AppData/Local/Temp/de-dungeon-optimization-apply-1_qlda_q/에 보관한다. 지속 회귀는 tools/msw/tests와 tools/msw/fixtures/combat_inspection_client_ui.lua에만 추가했다.

## 15. 비표시 전투 개선 이후의 추가 성능 검토 (2026-10-13)

검토 조건은 **기존 연출 데이터의 내용·순서·틱, 피해·효과 표시 시점, 배속·일시정지, 실패 복구·저장 호환성을 유지하면서 구조를 단순하게 유지하는 것**이다. 이번 검토에서는 제품 코드·CSV·UI를 추가 변경하지 않았다. 후보는 시스템 임시 사본의 호스트 메모리에만 설치했다.

### 15.1 이미 적용된 변경 확인

AutoExplorationCombatLogic은 기존 ShouldCaptureAutoBattleReplay 판정으로 skipInspection을 설정한다. 플레이어 파티와 저장 대상으로 지정된 경쟁 소대는 상세 cue를 유지하고, 기록되지 않는 일회성 자동 전투만 EvaluateWinner의 Publish를 생략한다. 일반·수동·공유 보스의 재생 경로는 이 플래그를 설정하지 않는다. Signature의 문자열 키 정렬과 9개 이하의 연속 정수 키 최적화는 기존 tostring 순서·문자열 형식을 보존한다. 신규 unpresented_battle_inspection_regression.py 3개를 현재 코드에서 재실행하여 통과했다.

기존 Maker normal 로그를 읽어 21:41:38 SAFE(seed=1) 1,724ms, 21:41:41 BOSS(seed=7) 3,329ms와 두 결과 ok=true를 확인했다. 이것은 GameRequestBridgeMakerTestingSupportLogic.RunStartupSmokeStep이 호출하는 **AutoExplorationLogic.Simulate 전체 탐험 1회 시간**이다. 전투 한 프레임이나 한 번의 공격 지연 측정이 아니다. 이번 검토에서 Maker Play·Refresh를 새로 실행하지 않았고, 아래 추가 후보의 Maker 성능으로 이 숫자를 사용하지 않는다.

### 15.2 현재 병목과 후보 비교

다른 세션의 외형 생성 코드가 비교 중 변경된 것을 PowerHost.verify가 탐지하여 최초 비교를 확정 근거에서 제외했다. 이후 mLua·CSV·fixture 1,051개를 시스템 임시 폴더에 고정하고 원본 해시가 복사 중 변하지 않았음을 확인했다. PowerHost(gates={})에서 실제 작성된 전투/탐험 코드를 실행했다. 자동 BOSS(seed=7)와 일반·히든 보스 동시 10틱(각 200단계)을 분리해 측정했다.

메서드별 호출 계측을 넣은 호스트 표본에서 자동 BOSS의 CombatInspectionProjectionLogic 전체 자체 시간 비중은 약 5.9%였고 CombatStatusLogic.State는 247,047회 호출됐다. 두 공유 보스 입력은 CaptureTableState가 222회(초기 참가와 중첩 원복 포함), 자체 시간 약 59.5%였다. 함수 호출 계측 비용·호스트/native 차이가 있으므로 이 비중을 실제 Maker 프레임 점유율이나 보장된 개선율로 해석하지 않는다.

| 후보 | 같은 입력의 결과 | 판단 |
|---|---|---|
| CombatStatusLogic.State의 이미 일치하는 상태 테이블 참조 대입 생략 | 7개 초기/누락/구형/참조 교체 입력을 반복 검사하고, SAFE/BOSS 4개 시드의 전체 결과와 cue 배열 해시가 일치했다. 20만 호출×5묶음 중앙값 130→108ms(함수 약 17% 감소). 예열 후 BOSS 전체를 순서 교대 5회씩 비교한 중앙값은 1,339→1,318ms(약 1.5%); 표본 변동도 있어 전체 개선 확정으로 보지 않는다. | 작은 추가 후보. 기존 State 내부만 수정 가능하고 새 캐시·갱신 표식·저장 필드는 필요 없다. 효과가 작아 최우선 대규모 성능 개선으로 제시하지 않는다. 적용 시 상태 회귀·공유 체크포인트 복원 및 Maker 검증 필요. |
| Signature를 지역 재귀 함수로 변경 | 실제 snapshot 13,811개의 문자열과 4개 탐험 결과가 같지만, 400개 snapshot×10회×5묶음 중앙값 122→136ms | 이득이 없어 제외 |
| Signature를 단일 문자열 버퍼로 평탄화 | 위 snapshot·결과 동일성 통과, 같은 측정 122→135ms | 더 복잡하고 느려 제외 |
| CaptureTableState에서 큐 삽입 시 중복 참조 제거 | 487개 테이블·2,628개 항목의 대상 참조·캡처 순서·값 일치. 큐는 494→487개, 30회×5묶음 중앙값 26→28ms | 이득이 없어 제외 |

최초 전체 실행의 카탈로그/스크립트 로딩 시간을 개선 효과로 계산하지 않았다. 다른 프로파일 실행과 겹친 중간 성능 표본도 제외하고, 최종 전체 BOSS 중앙값은 해당 측정 프로세스만 실행한 회차를 사용했다. CPU·GC와 다른 세션 작업의 일반적인 변동은 여전히 남는다.

### 15.3 보존 경계와 후속 판단

- 상세 snapshot의 Publish는 상태 시간 갱신 후와 행동 처리 후에 각각 실행될 수 있다. 사이에 스킬·버프·사망·스택이 달라지므로 같은 tick이라는 이유로 두 번째 호출을 생략하거나 갱신 간격을 늘리지 않는다.
- 공유 보스에는 중도 참가·관찰자가 있으므로 현재 플레이어가 전투에 없다는 이유로 상세 cue를 생략하지 않는다. 비표시 일회성 자동 전투의 생략 플래그를 확대 적용하지 않는다.
- 가장 큰 공유 보스 비용은 RAM 원복 캡처지만, 범위 축소·중첩 경계 제거·과거 cue를 무조건 불변으로 취급하는 캐시는 이번 검토에서 안전성이 입증되지 않았다. 캡처/복원을 유지하며 이후 별도 설계·실패 주입 비교 대상으로 남긴다.
- 넓은 변경 표식/캐시 무효화 체계를 추가해 snapshot을 생략하는 방식은 모든 스킬·상태 변경 경로와 시간 만료·난입·복원 연결을 요구한다. 현재 유지보수 기준에서는 우선 권하지 않는다.

결론: 기존 비표시 자동 전투 개선을 유지하고, 추가로는 상태 참조의 불필요한 재대입을 줄이는 작은 변경만 후보로 남긴다. 큰 추가 성능 개선을 검증한 상태는 아니다. 이번 검토는 구현/저장 형식 변경이 없어 게임 기획문서 영향 없음. 사용자 제공 기존 실패 2건(storage_credit_integration, combat_party_skill_hud)은 이번에 수정하거나 재검증하지 않았으며 전체 회귀 통과로 보고하지 않는다.

근거: C:/Users/k05n1/AppData/Local/Temp/de-combat-performance-review-lf624sqv/의 profile_current.json, candidate_comparison.json, status_comparison.json, maker-existing-performance.json, frozen-inputs.json 및 같은 폴더의 재현 스크립트. 고정 소스와 일회성 조사 자료는 프로젝트 밖에만 보관한다.

## 16. 던전·전투 재검토 — 실제 프레임 소유자의 중복 복사 (2026-10-13)

§15 이후 범위를 실제 `PlayerRunStateComponent.OnUpdate`와 던전 경로 탐색까지 넓힌 **적용 전 연구**다. 게임 소스·CSV·저장 형식은 수정하지 않았다. 현재 소스/CSV/fixture 1,180개를 시스템 임시 폴더에 고정하고 실제 mLua 메서드를 호스트에서 실행했다. 후보는 호스트 메모리에서만 교체했다. 아래 시간은 예열 후 순서 교대 측정의 중앙값이며, Maker/게시 환경의 프레임 시간·FPS 또는 제품 적용 완료 수치가 아니다.

### 16.1 우선 제안: 공유 보스 OnUpdate의 권위 RAM 재복사 제거

`OnUpdate`는 `GetEphemeralRuntimeData`로 `record.data` 자체를 빌려 전투·던전 시간·전송 커서를 갱신한다. 마지막 진행 결과 처리에서 같은 데이터를 `ReplaceEphemeralRuntimeData`로 다시 깊은 복사한다. §15의 직접 `AdvanceAuthority` 측정에는 이 컴포넌트의 후속 복사 비용이 포함되지 않았다.

제안 범위는 **OnUpdate 마지막 진행 결과 분기의 EPHEMERAL 재복사 호출 한 곳**이다. 이미 소유한 RAM을 갱신한다는 주석을 남기고, 기존 저장형의 `ReplaceData` 처리는 유지한다. 외부 명령이 사용하는 `CreateEphemeralRuntimeWorkingCopy`와 `ReplaceEphemeralRuntimeData`의 분리·검증·정규화 계약, 준비/복구 분기의 처리, 전체 원복 캡처·전송·대기·배속 로직은 유지한다. 새 캐시·유효성 표식·저장 필드는 필요 없다.

| 일반·히든 보스 동시 전투 10초분량 처리 | 현재 | 후보 |
|---|---:|---:|
| 각 보스 전투 단계 / 던전 틱 | 200 / 10 | 200 / 10 |
| 해당 RAM 전체 재복사 | 200회 | 0회 |
| 전체 원복 캡처 | 220회 | 220회 |
| 연출/진행 전송 메시지 | 124개 | 124개 |
| 호스트 총 처리 시간, 순서 교대 6회씩 중앙값 | 2,162.5ms | 1,286.2ms |

이 입력에서 CPU 처리 시간은 약 **40.5% 감소**했다. 두 보스의 10초분량을 처리하는 누적 비용이며, 전투 재생 시간을 줄이거나 전체 게임이 40.5% 빨라졌다는 뜻이 아니다. 두 보스가 충분히 오래 생존하도록 HP를 높인 fixture이고 JSON/RPC는 호스트 포트를 사용한다.

동일성·경계 검증:

- 7개 시드의 EPHEMERAL 입력(0.5/1/2배속 포함)과 기존 저장형 1개 입력에서, 각각 종료를 포함한 8개 진행 지점의 전체 상태·전송 메시지·보관 다시보기 해시가 일치했다. cue의 종류·순서·tick·내용을 제외하지 않았다.
- 기존 map clock / dual clock / playback speed / preparation pause 회귀 50개가 현재 코드와 후보 각각에서 통과했다. 입력 대기·배치 정지·동시 보스·구형 저장 재로드·부분 시간·보상/영수증·실패 복구 검사를 포함한다.
- 별도 8개 비교에서 작은 프레임 누적/저장 작업 대기, 두 번째 보스 예외 후 재시도, 던전 경계 실패 후 재시도, 플레이어 전멸 뒤 정지, 명령 작업 사본과 공개 후 사본 분리, 두 보스 동시 처치의 단일 보상, 일반/히든 보스의 실제 공격에 의한 처치를 확인했다. 전체 상태와 전송/보관 cue가 일치했다. 실패 주입은 양쪽 같은 오류를 발생시키고 원복·재시도 결과를 비교했다.
- `PrepareEphemeralRuntime`가 RAM의 storageModel/currentMode/originMode를 설정하고, 분리 명령의 재공개가 같은 규칙을 유지하는 경계를 확인했다. 공개 교체 함수 전체를 빠른 경로로 바꾸는 제안이 아니다. 제품 적용 시 이 소유권 계약을 주석과 회귀로 남겨야 한다.

판단: **호스트에서 유의미한 개선과 결과 동일성이 확인된 우선 후보**다. 적용 후 Maker 네이티브 실행·연출/전송 경로 확인은 별도로 필요하다. 이번 연구에서 실사용 계정·DB를 조작하거나 Maker 후보 구현을 실행하지 않았다.

### 16.2 보조 후보와 제외안

| 후보 | 검증·작업량 | 전체 처리 시간과 판단 |
|---|---|---|
| `FindNearestEscapeRoute`에서 탈출구가 2개 이상일 때 호출 안에서 경로표를 한 번 만들고 기존 `BuildPartyRouteTable`/`ReadRouteFromTable` 재사용 | SAFE/BOSS 6개 시드의 전체 탐험 결과·cue 해시 일치. BOSS 시드 7의 호출 334회 중 복수 탈출구 98회; 해당 경로 검색 180→99회. 출발점·지식·폐쇄 간선·위험도·동률 규칙 유지. 호출 밖 캐시는 추가하지 않는다. | 순서 교대 5회씩 중앙값 SAFE 1,386.1→1,371.4ms, BOSS 1,396.3→1,340.6ms. 전체 차이는 약 1.1%/4.0%이고 표본 변동과 겹친다. 반복 탐색 감소는 확인됐으나 체감 개선은 미확정인 낮은 우선순위 후보. |
| `ClampPracticalStats`에서 상한 조회를 1회로 합치고 단일/묶음 계산이 같은 순수 clamp 메서드 사용 | 경계 입력 15개와 전체 탐험 4개 입력 동일 | 순서 교대 7회씩 BOSS 중앙값 1,389.9→1,406.6ms. 개선이 없어 제외. |

기존 프레젠터의 구조/시간 갱신 분리, replay 순서 인덱스, 지도 투영의 조회 집합, 비표시 자동 전투의 inspection 생략은 이미 적용된 범위이므로 신규 성과로 세지 않았다. 상세 연출 갱신 간격 축소, 공유 보스 inspection 생략, 원복 범위 축소, 장기 상태 캐시는 제안하지 않는다. 이번 연구는 구현 변경이 없어 게임 기획문서 영향 없음.

재현 근거는 `C:/Users/k05n1/AppData/Local/Temp/de-dungeon-battle-research-9h7cbyjk/`의 고정 입력과 `frame-results.json`, `frame-regressions.json`, `frame-boundaries.json`, `work-counts.json`, `route-results.json`, `stat-batch-results.json` 및 동명 재현 스크립트다. 조사 대상 핵심 6개 mLua는 연구 종료 시 고정 사본과 해시가 같았다. 일회성 자료는 프로젝트 밖에 보관한다.

### 16.3 사용자 승인 후 두 개선안 적용·검증

- `PlayerRunStateComponent.OnUpdate`의 마지막 진행 결과 분기에서 EPHEMERAL 권위 RAM의 재복사만 제거했다. 외부 명령의 사본/게시, 준비/복구 분기, 구형 저장형, 전송·원복·시간 처리는 유지했다.
- `FindNearestEscapeRoute`는 같은 클래스의 기존 검색과 경로 지표 조회를 재사용한다. 복수 후보를 한 번 전개하고 선택된 후보의 전체 경로만 조립한다. `AutoExplorationRouteTableSupportLogic`를 다시 호출하는 의존을 추가하지 않았고 새 캐시·전역 상태·저장 필드도 만들지 않았다. 단일/빈 후보와 반환 형식은 유지했다.
- 구조 설명은 `Architecture_Guide.md`와 `GDD_Appendices/17_Runtime_Implementation_Contract.md`에 반영했다. 기획 의도·밸런스·CSV·저장 키/버전/스키마 변경은 없다.

호스트 검증은 관련 10개 파일 **112개 회귀 통과**다. `dungeon_internal_optimization_regression.py`에 6개 검사를 추가하여 소유한 RAM 참조 유지/전체 복사 방지, 두 번째 보스 예외의 전체 원복, 외부 작업 사본 분리, 복수 출구의 단일 검색/동률/전체 경로, 다음 조회의 지식·폐쇄·포트 상태 재평가, 도달 불가/빈 후보를 확인했다. 구조 계약 검사도 839개 스크립트에서 통과했다.

최종 제품 코드와 적용 전 고정 사본을 따로 실행한 비교에서 SAFE/BOSS 6개 시드의 전체 탐험 결과 및 cue가 일치했다. 일반·히든 동시 전투는 0.5/1/2배속 각각 8개 진행 지점의 전체 상태·전송 데이터·보관 다시보기 해시가 일치했다. 기존 저장형·진행 중 보스·영수증·보관 데이터의 재로드 회귀는 포함했으며, 실제 운영 DB를 변경하거나 마이그레이션하지 않았다.

Maker `map01`의 실제 메서드 검증도 완료했다. 스크립트 입력기의 직접 실행 비용은 성능 근거에서 제외하고 **네이티브 타이머 콜백**에서 호출했다. 비교용 탐험은 비어 있는 Maker 계정의 RAM에 짧게 설치하고 매 묶음 뒤 원래 PayloadJson·캐시·예약 참조·Enable을 복원했다. 저장 세대도 같음을 확인했다. 게시 월드나 실제 운영 계정에서 실행하지 않았다. 검증 메서드/후보 분기를 제품 코드에 추가하지 않았다.

| Maker 확인 | 결과 |
|---|---|
| 일반·히든 동시 전투 10초분량 | 각 200단계 / 던전 10틱 |
| 매 단계 후 기존 공개 교체 함수를 추가 호출한 대조군 | 추가 전체 복사 200회 / 처리 누적 4,299ms |
| 적용본 | 추가 전체 복사 0회 / 처리 누적 2,593ms |
| 두 실행의 전체 상태·보관 replay 서명 | 동일 |
| 배치 입력 대기 | 두 보스 0단계, 프레임 부채 미누적 |
| 2배속에서 0.5초 delta | 두 보스 각 20단계 / 던전 1틱 |
| 소수 프레임·작업 사본 분리 | 통과 |
| 탈출 경로 8개 입력의 지표·경로·동률·재조회 | 통과 |
| 빌드/해당 검증 로그 오류 | 0 / 0 |

Maker 시간은 **한 쌍의 참고 측정**이며 과거 빌드를 다시 배포한 A/B나 전체 FPS 개선율이 아니다. 대조군은 동일한 적용본 실행 뒤 제거했던 깊은 복사를 명시적으로 다시 수행했다. 연출 변경 여부는 전체 cue/상태 동일성과 기존 클라이언트 경로 보존을 근거로 하며, 이번 작업에서 화면을 새로 열어 픽셀 단위 비교를 했다고 주장하지 않는다.

주요 로그: `[VRF] DUNGEON_OPT_DONE stateAndCuesEqual=true routes=true restored=true`, `[VRF] DUNGEON_OPT_OWNERSHIP frameIdentity=true fraction=true commandCopies=true`, `[VRF] DUNGEON_OPT_SPEED rate=2 main=20 hidden=20 dungeon=1`. 검증 후 원래 계정 상태 복원을 확인하고 Maker stop을 호출했다. 이후 공유 Maker에서 별도 UI 검사가 진행 중인 Play 상태를 관찰하여 재종료하지 않았다. 근거는 `C:/Users/k05n1/AppData/Local/Temp/de-dungeon-battle-apply-zdm8v10e/`의 `regressions.json`, `applied-comparison.json`, `maker-native-verification.json`, `maker-build-summary.json`, `applied-file-hashes.json` 및 재현 스크립트다.


## 17. Headless 동기 계산과 서버 타이머 지연 점검 (2026-10-15)

**판단: 프레임 분할 구현이 필요하다. 우선순위는 챔피언스 공유 라운드/일괄 탐험 → 개별 Headless 전투와 실시간 자동 탐험 요청이다.** 이번 작업은 진단이며 게임 구현·밸런스·저장 형식은 변경하지 않았다.

### 측정 경계

- Maker map01 / server_main에서 네이티브 TimerService 콜백으로 실제 컴파일된 메서드를 호출했다. maker_execute_script는 타이머를 등록한 뒤 반환하며, 그 동기 평가 스택에서 전투를 실행하지 않았다. 1,000회 루프 보정값은 2ms였다.
- DateTime.UtcNow.Elapsed의 ms 차이와 UtilLogic.ElapsedSeconds의 초 차이를 함께 기록했다. 별도 20ms 주기 타이머의 호출 수·최대 호출 간격을 측정해 CPU 계산 중 다른 서버 콜백이 실행됐는지 확인했다. 초기 3초 기준 구간은 88회, 최대 간격 122ms여서 예약 간격을 실제 20ms 프레임 간격으로 간주하지 않는다.
- CombatDeterminismFixtureLogic의 카탈로그 기반 일반/대원전/보스 입력, ChampionsFixtureLogic.BuildBenchmarkSquads의 6파티, 기존 자동 탐험 기준 입력을 재사용했다. 실제 지도 검사는 DUN_LOW_FOREST / seed=7 / BOSS 지시의 분리된 CreateInitialLiveSession으로 시작해 AdvanceRuntimeStep을 28회 호출했다. 표시된 전투의 확인 처리는 테스트 세션에서만 진행했다.
- 계정이나 PendingJob 저장소에 테스트 런을 붙이지 않았고, 보상·리그 점수·리플레이 보관 DB를 기록하는 애플리케이션 명령은 호출하지 않았다. 자동 탐험 요청 간 실제 1.25초 대기와 네트워크 시간은 측정에 포함하지 않는다. 테스트 타이머는 완료 시 해제됐다.

| 경로 | 표본 | 계산 시간 | 별도 서버 타이머의 최대 간격 |
|---|---:|---:|---:|
| 챔피언스 6파티 W1 공유 라운드, 1차 빌드 | 3회 | 2,794~3,023ms | 3,024ms |
| 챔피언스 W2/W3 공유 라운드, 재측정 빌드 | 2회 | 1,850ms / 2,828ms | 2,830ms |
| 일반 전투, 상세 리플레이 생성, 재측정 | 2회 | 96~98ms | 120ms |
| 같은 일반 전투의 기존 비표시 경로(skipInspection=true) | 2회 | 35~36ms | 54ms |
| 실제 지도 실시간 자동 탐험 요청 | 28회 | 최소 22ms / 중앙값 57.5ms / 최대 329ms | 347ms |
| 위 요청 중 전투가 포함된 요청 | 5회 | 201~329ms | 347ms |
| 전체 탐험을 끝까지 계산하는 배치 SAFE/BOSS, 1차 빌드 | 4회 | 2,206~3,058ms | 3,063ms |

각 계산 구간에서 별도 서버 타이머의 실행 횟수는 0이었다. 공유 라운드의 초 단위 계산과 거의 같은 길이의 타이머 지연이 함께 확인됐으므로, 이번 Maker 서버 경로에서는 실제로 다른 콜백을 지연시키는 동기 구간이 존재한다. 전체 탐험 배치 시간은 실시간 AUTO_STEP 한 요청의 시간과 구분한다. 승패/점수/리플레이 생성은 정상 반환했고, W1 반복 표본의 팀별 점수와 결과도 같았다.

### 구현 권고와 한계

1. 챔피언스 공유 라운드와 여러 준비 완료 경기의 실행을 중간 상태를 보관하는 작업으로 나누고, 서버 전체의 프레임별 합산 연산 예산을 둔다. 경기 사이 저장 대기는 라운드 내부 CPU 점유를 제한하지 않는다.
2. 기존 HeadlessCombatLogic.AdvanceBattleTo 기반 상태 보존 경로를 검토하되, 전투/자동 탐험의 반복문에서도 예산이 끝나면 반환하도록 한다. 타이머 한 번 안에서 RunBattle 전체를 호출하는 것만으로는 분할되지 않는다.
3. 고정 시뮬레이션 틱, 난수 순서, 승패·보상·cue 순서, 실패 원복과 리플레이 보관 후 결과 반영 순서를 유지해야 한다. 단순 wait 삽입으로 전역 임시 전투 문맥을 다른 작업과 공유하지 않는다. 상세 리플레이를 끄는 것은 대체 해결책으로 제안하지 않는다.

게시 서버의 지연·클라이언트 FPS·다중 사용자 부하 시험은 아니다. Maker 계측/로그 비용을 포함하므로 위 ms를 출시 환경 수치로 보장하지 않는다. 그래도 한 라운드가 다른 서버 콜백을 초 단위로 밀어내는 구조는 분할 처리의 우선순위를 높일 충분한 근거다. 예산 값은 구현 후 실제 환경 계측으로 정한다.

추가로 최대 틱을 강제로 소진하도록 HP를 높인 합성 스트레스 입력 2건은 각각 1,749/1,740ms였으나 기존 CUE_BUDGET_EXHAUSTED 로그를 발생시켰다. 이는 정상 플레이 표본이나 완전한 리플레이 검증 통과로 계산하지 않는다. 재측정 35개 콜백에는 호출 실패가 없었으며, 진단을 전체 기능 회귀 통과로 보고하지 않는다.

측정 기준은 03:28:24와 03:34:50 KST에 빌드된 코드다(각 빌드 Error/Warning=0). 다른 작업에서 전투 스킬 코드가 수정 중이어서 두 빌드의 수치를 개선 전후 A/B로 비교하지 않는다. 2차 측정은 03:35:58에 끝났고, 이후 03:36:20의 MonsterSkillV2CombatLogic/EffectLogic/PassiveLogic 수정은 재측정에 포함되지 않았다. Headless/챔피언스의 실행 분할 구현을 추가한 것은 아니다.

근거: C:/Users/k05n1/AppData/Local/Temp/de-headless-hitch-review-UuQBRN의 native_timer_probe.lua, native_timer_recheck.lua, maker-pass1-evidence.json, maker-pass2-evidence.json, summary-pass1.json, summary-pass2.json, build-summaries.json 및 소스 고정 사본/해시. 공유 Maker의 별도 검증이 진행되는 것이 확인되어 완료 후 다른 검증의 Play를 종료하지 않았다. 구현 변경이 없으므로 게임 기획문서 영향 없음.


## 18. 서버 시뮬레이션 분할 구현과 검증 (2026-10-15)

§17 진단 후 사용자 승인으로 실제 분할 처리를 적용했다. HeadlessCombatLogic이 서버 프레임별 공유 예산 8ms와 최소 대기 1ms를 관리한다. 요청의 완결된 전투 틱·자동 탐험 행동·공유 보스 단계 사이에서 네이티브 wait로 양보하고, 실제 OnUpdate 프레임이 바뀐 뒤 재개한다. coroutine API는 사용하지 않는다. cue 예산·전투 임시 상수는 매 대기 전에 해제하고 재개 때 해당 전투 값으로 복원한다.

네이티브 PlayerRunStateComponent.OnUpdate는 대기하지 않는다. 기존 공유 보스 시계를 원자적 범위에서 진행하되 완결된 단계 뒤 예산이 소진되면 미처리 시간을 기존 combatDebtMs에 보존한다. 다음 프레임은 새 delta가 50ms 미만이어도 이미 수락한 부채를 처리한다. 입력 준비·플레이어 이탈·최종 종료에서 시간을 버리는 기존 규칙은 유지한다. 완결된 원자적 단계·초기화·결과 조립은 8ms를 초과할 수 있으므로 이 값은 하드 프레임 상한이 아니다.

### Maker의 같은 빌드 비교

map01 / server_main / native TimerService 콜백에서 분리된 테스트 입력만 사용했다. 비교 대조군은 같은 빌드의 실행 양보를 원자적 범위로 비활성화한 경로이고, 실험군은 기본 분할 설정이다. MakerScript는 타이머를 등록한 뒤 반환했다. 계정·점수·보상·리플레이 DB는 기록하지 않았다. 빌드 Error 0 / Warning 0과 각 실행의 성공 로그를 확인했다.

| 경로 | 대조군 완료 시간 / 최대 서버 타이머 간격 | 분할 완료 시간 / 최대 서버 타이머 간격 | 분할 중 타이머 실행 | 전체 결과 비교 |
|---|---:|---:|---:|---|
| 챔피언십 6팀 W1 공유 라운드 | 3,226 / 3,227ms | 6,794 / 146ms | 188회 | 동일 |
| 전체 자동 탐험 BOSS, seed 7 | 2,813 / 2,814ms | 6,167 / 245ms | 173회 | 동일 |
| 일반 전투 | 102 / 120ms | 1,892 / 59ms | 55회 | 동일 |
| 보스 전투 | 139 / 158ms | 334 / 36ms | 10회 | 동일 |
| 대원전 | 100 / 119ms | 211 / 37ms | 6회 | 동일 |

20ms 예약 타이머를 사용했지만 엔진의 실제 호출 주기를 20ms로 보장하지 않는다. 초기 기준 구간은 시작 시 실행 중인 fixture의 영향을 받아 최대 간격 1,478ms였고 일반 전투의 첫 분할 표본도 다른 작업과 예산을 공유했다. 전체 완료 시간은 단독 CPU 시간이나 게시 서버 응답 시간으로 해석하지 않는다. 초 단위 연속 점유가 줄고 계산 중 다른 콜백이 진행됐다는 관측이다.

추가로 DUN_LOW_FOREST / seed 7의 실제 지도에서 AdvanceRuntimeStep 28회가 모두 성공했다. 요청별 서버 타이머 최대 간격은 98ms, 요청 처리 중 타이머 실행 합계는 135회였으며 가장 긴 요청의 완료 시간은 1,005ms였다. 요청 간 네트워크·화면 지연은 포함하지 않는다. 두 독립 전투를 같은 시점에 타이머로 실행한 검사도 전체 결과가 각각 단독 실행과 일치했고, 두 작업 동안 타이머 19회·최대 간격 41ms·원자 범위 복원값 0을 확인했다.

네이티브 공유 보스 시계 검사에서는 1,250ms를 수락한 첫 프레임이 1단계만 처리하고 1,200ms를 보존했다. 이후 14번의 타이머 호출에 걸쳐 부채를 0으로 만들었으며, 매 호출은 wait 없이 반환했다. 전체 Run이 한 번에 계산한 참조 결과와 일치했고 원자 범위도 0으로 복구됐다. 이 검사는 분리된 Run의 실제 시계 메서드를 호출한 것이며 운영 유저의 OnUpdate를 조작하지 않았다.

### 회귀와 데이터 호환성

- 실제 mLua를 실행한 새 분할 회귀 8개: 전투 6종 전체 결과·RNG·cue, 다른 전투의 교차 실행, 전체 자동 탐험 보상/trace/replay, 6팀 챔피언십 점수/replay, 틱 예외 후 문맥 복구, 네이티브 프레임 비대기 범위, 월드 종료, 대기 중 기존 계정 업무 직렬화.
- 수정 전 소스 사본과 현재 소스의 전투 6종·자동 BOSS·6팀 챔피언십을 별도로 대조하여 전체 결과가 동일했다. 분할 켜짐/꺼짐 비교와 이전 소스 대조를 구분했다.
- 공유 보스 시계 21개(프레임 예산 소진 뒤 부채를 손실·중복 없이 소진하는 경우 포함), 증분 보스 33개, 저장된 보스 런타임 12개, 자동 진행 6개, 비표시 전투 3개, 요청 수명 17개, 챔피언십 인스턴스 경합 29개·스키마 보존 17개를 확인했다. 초기 fixture의 누락된 스케줄러 의존은 실제 메서드를 로드하도록 보완한 뒤 실패 사례를 재실행했다.
- 저장 키·버전·ID·영수증을 변경하지 않았다. 스케줄러 상태는 Logic의 RAM에만 있다. 호스트의 기존 v5/v6 시즌 읽기→보충→저장→재로드, 미수령 보상/진행 중 경기/영수증 보존, 공유 보스 런타임 재로드·예외 복구가 통과했다. 실제 운영 DB와 운영 유저 사본을 변경하거나 게시 서버 접속 부하를 시험한 것은 아니다.

근거는 시스템 임시 폴더 C:/Users/k05n1/AppData/Local/Temp/de-simulation-slicing-3vLExZ의 before 소스 사본, before-hashes.json, after-hashes.json, compare_before.py, native_probe.lua/native_results.json, live_probe.lua/live_results.json, concurrent_probe.lua 및 interleaving_and_frame_results.json에 보관했다. 지속 회귀는 tools/msw/tests/combat/simulation_time_slicing_regression.py와 기존 기능별 회귀에 두며 일회성 측정 소스는 저장소에 추가하지 않았다.

공유 Maker의 로그가 검증 중 다른 작업에서 초기화되어 각 완료 로그를 즉시 임시 폴더에 보관했다. 프레임 검사 완료(04:18:32) 뒤 Play 종료 시점(04:19:15)에 MakerScript 3행의 미정리 타이머 1개에 대한 LEA-3051이 기록됐다. 해당 타이머의 소유 작업은 확인하지 못했으며 이 세션 전체를 런타임 오류 0으로 보고하지 않는다. 본 작업의 반복 측정 타이머는 완료 분기에서 해제했고, 각 비교 결과는 위에 기록한 양성 완료 로그를 근거로 한다.


## 19. 분할 처리 결함·구조 후속 리뷰 (2026-10-15)

§18 구현을 다시 검토하여 다음 실행 경계의 결함을 수정했다. 스케줄러는 기존 HeadlessCombatLogic에, Run 시계의 재진입 검사는 SharedBossClockSupportLogic에 두었다. 전투 판정 루프를 별도의 작업 프레임워크로 복제하지 않고 기존 계정 업무 직렬화·원복·저장 경계를 유지한다.

| 발견한 문제 | 재현과 수정 |
|---|---|
| 먼저 재개되는 긴 작업이 짧은 요청을 계속 미룸 | 실제 스케줄러 메서드에 같은 콜백 순서를 반복한 호스트 재현에서 긴 작업은 38프레임, 짧은 작업은 39프레임에 끝났다. FIFO 실행 기회 배정 후 짧은 작업은 5프레임, 긴 작업은 40프레임에 끝난다. |
| 프레임 안의 자동 보스 완료 루프가 계속 시간을 추가함 | 재현을 25회에서 제한했는데 25단계를 처리하는 동안 23,750ms가 추가로 밀렸다. 원자적 프레임 또는 이미 진행 중인 동일 Run의 보스 합류는 참가만 확정하고 바깥 시계에 진행을 맡긴다. 수정 후 같은 재현에서 중첩 AdvanceAuthority 호출·새 부채·단계 증가가 모두 0이다. |
| 전체 배치 실패가 새 프레임 시간을 잃음 | AdvanceAuthority가 호출 전 상태로 원복하면 새 delta도 수락되지 않았는데 pendingMs는 이미 차감됐다. batchRolledBack/재진입 deferred 또는 바깥 예외일 때 새 delta를 pendingMs에 한 번 복구한다. 부분 성공 뒤 기존 combatDebtMs에 남은 시간에는 다시 더하지 않는다. |
| 종료한 월드에서 새 호출이 분할만 끈 채 진행함 | 종료 상태의 Yield/예산 조회/원자 범위 진입을 거부하고 대기열과 Run 실행 표시를 정리한다. |

FIFO를 검증하는 과정에서 한 프레임만 유효한 실행 기회는 늦은 네이티브 재개 콜백이 매번 놓칠 수 있음을 추가 재현했다. 두 OnUpdate마다 재개되는 호스트 입력이 완료되지 않았으며, 재개 여유를 둔 뒤 완료됐다. SIMULATION_OFFER_GRACE_MS=250(16~1000ms)은 실행 기회를 전달할 여유이며 CPU 예산이 아니다. 정상 재개 시 바로 소비하고, 취소되어 재개하지 않은 기회는 만료 후 뒤 작업에 넘긴다. 요청/계정/접속 소유권이나 세션 TTL을 만들지 않는다. 카탈로그 필수 행·EXACT 선언은 151행이다.

### 검증

- 호스트 회귀 115개: 분할 처리 13, 공유 보스 시계 27, 이중 시계 10, 지도 시계 14, 자동 진행 6, 증분 보스 33, 저장된 공유 보스 런타임 12. 실제 mLua/카탈로그를 실행했으며 늦은 콜백·취소 작업·독립 Run·중첩 참가·전체/부분 원복·계정 업무 경계와 전투/난수/보상/리플레이 동등성을 검사했다. 최종 유휴 프레임 경량화 뒤 영향받는 스케줄러 3개도 재실행했다.
- Maker map01 / server_main, 네이티브 TimerService 뒤에서 분리된 입력만 사용했다. 긴 6팀 챔피언십을 먼저 시작하고 짧은 전투를 같이 실행했을 때 짧은 전투 665ms, 긴 작업 10,877ms에 각각 완료됐으며 단독 실행의 전체 결과와 모두 일치했다. 처리 중 별도 서버 타이머는 309회 실행됐고 최대 간격은 69ms였다. 원자 범위 복원값은 0이다. 공유 Maker의 다른 작업과 같은 예산을 사용하므로 단독 처리량/게시 서버 응답 시간으로 확대하지 않는다.
- 실제 네이티브 원자 범위에서 자동 보스에 참가한 검사는 joined=true, BOSS_SESSION_WAITING, 단계 0, 새 부채 0, wait 없음으로 끝났다.
- 최종 빌드 Error 0 / Warning 0. 최종 실행(04:49:19 이후)의 해당 검증은 실패 0이며 04:49:50의 완료 로그를 보관했다. 앞선 일회성 조사 스크립트의 최종 evidence JSON 출력에서 UnknownType 오류가 발생해 스칼라 로그로 바꿨다. 이는 도메인 계산 실패가 아니었으며 정상 완료·전체 결과 일치 값을 별도 로그로 회수하고 수정한 조사 스크립트로 재검증했다.
- 저장 키·스키마·버전·ID·영수증은 변경하지 않았다. 새 대기열·Run 실행 표시는 Logic RAM에만 존재하며, batchRolledBack/deferred는 호출 결과 전용이다. 기존 진행 중 보스 데이터의 저장·재로드·실패 복구 회귀는 통과했다. 운영 계정/DB를 조작하지 않았고 게시 서버의 다중 사용자 부하 시험은 수행하지 않았다.

근거: C:/Users/k05n1/AppData/Local/Temp/de-slicing-review-pYgosW의 수정 전 사본, reproduce.py, fairness.py, late_resume.py, native_review.lua, native_review_final_results.json, final-build-hashes.json. 지속 회귀는 기존 simulation_time_slicing_regression.py와 shared_boss_clock_integration_regression.py에 통합했다. Architecture_Guide, StateMachine_Matrix, GDD 부록 17·18, 카탈로그 DATA_EDIT_HERE도 현재 계약으로 갱신했다.

마지막 공유 Maker 조회에서는 별도 미니게임 변경의 DrawZone → DrawDial 시그니처 진단 1건(04:49:02, codeblock 9b996b81-710d-444a-aad8-0fdcdbd54926)이 조회됐다. 현행 ManualExplorationMiniGameTimingLogic:166 호출과 ManualExplorationLockPresenterLogic:79 선언은 모두 인자 2개여서 이전 시그니처 캐시로 추정되지만, 새 빌드로 해소됐다고 확인하지는 못했다. 본 리뷰 대상 소스는 검증 빌드 이후 해시 변경 0건이고 최종 실행 구간 오류는 0건이다. 위 빌드 Error 0은 본 수정의 refresh 직후 측정값이며, 공유 작업 전체의 마지막 빌드가 깨끗하다는 뜻으로 확대하지 않는다. 이미 다른 작업이 Play를 시작한 상태여서 해당 미니게임 파일이나 검증 세션은 추가 변경하지 않았다.


## 20. 프레임 내부 NPC 전투와 LIVE 재생 지연 후속 리뷰 (2026-10-15)

§19 이후 사용자 요청으로 연출의 응답성까지 검토했다. 최초 구현의 원자적 프레임 안에서 `ResolveExternalRoutes` → NPC 일반 전투 → `RunBattle`이 끝까지 실행될 수 있었다. `PlayerRunStateComponent.OnUpdate`는 이제 시간 누적과 단일 타이머 예약만 수행한다. `ScheduleSharedBossFrame`의 작업은 기존 계정 업무 직렬화 아래 `UpdateSharedBossFrame`에서 Run을 다시 검증하고, 일반 NPC 전투까지 기존 8ms 분할 예산을 사용한다. 작업 중 프레임은 부분 Run을 읽지 않고 누적 시간만 보존한다. 실패 원복·새 시간 반환·종료·배치 정지는 유지하며 요청 ingress의 대기 중 사용자 명령이 다음 백그라운드 프레임보다 우선한다. 계정/접속 소유권 시스템을 추가하지 않았다.

LIVE 재생은 청크가 비면 시계를 멈추므로, 다음 cue가 도착한 뒤 이미 기다린 빈 시간을 다시 재생하는 문제가 있었다. `CombatReplayDirectorLogic.LiveWaitingTicks`는 실제 기다린 시간을 배속·일시정지에 맞춰 보관하고, 다음 cue 직전의 빈 간격에만 사용한다. cue·공격 간격·승패·보상은 생략하지 않고 progressOnly 신호는 여전히 cursor를 바꾸지 않는다. 중복·빈 청크가 타이머를 재시작하거나 무응답 감시를 초기화하는 경로도 차단했다.

검증: 수정 전 두 소스를 다시 실행해 프레임의 직접 NPC 계산과 빈 시간 중복 재생 실패를 재현했다. 호스트 회귀 150개(분할 13, 공유 시계 31, 복구 23, 재생 수명 14, 저장 런타임 12, 내부 최적화 16, 배속 17, 이중 시계 10, 지도 시계 14)와 운영 초기화 전 저장 경계 검사를 통과했다. 기존 프레임 fixture에는 네이티브 콜백 뒤 타이머를 배달하는 포트를 추가했다. 복원 테스트의 옛 기대값은 이미 수정된 시간 보존 계약에 맞춰 새 delta 없이 재시도하는 검사와 이후 새 delta 검사로 분리했다.

Maker map01에서 임시 맵 컴포넌트의 실제 OnUpdate/예약 타이머/공유 시계와 실제 일반 전투를 실행했다. 계정 admission·NPC 선택은 테스트 포트를 사용했고 운영 계정 데이터나 DB를 쓰지 않았다. 05:17:53 `SMOOTH_SERVER_PASS npc=1 waits=14 beats=10 maxGapMs=40 elapsedMs=316 nativeUpdateDeferred=true resultEqual=true cleanup=true storageWrites=0`을 확인했다. 임시 컴포넌트·포트·반복 타이머를 원복했다. 실제 계정 업무 소유권·중복 실행·퇴장/교체·실패는 호스트 회귀 범위와 구분한다.

클라이언트는 `Navigate(START_MANUAL_REPLAY)` 완료와 BASE/NODE 소유권 후 분리된 로스터를 표시했다. 기존 CHUNK 이벤트로 MP cue 두 개를 공급해 첫 표시 지연 36ms, 다음 표시 간격 521ms, 표시 모델 MP=1→2를 검사했다. 완료 후 공유 Maker 로그가 지워져 05:21:10 별도 실행의 `SMOOTH_CLIENT_RECHECK phase=DONE firstMs=36 gapMs=521`으로 완료 값을 회수했다. 이 시점 화면은 다른 검증의 MINIGAME_TEST_RUN으로 전환된 상태였으며 이 소유권을 최초 전투 진입 증거로 사용하지 않았다. 이미지 판독이나 픽셀 FPS 측정이 아니다.

첫 서버 probe는 검증용 로스터의 빈 테이블 JSON 출력에서 UnknownType 오류가 발생했고 게임 데이터 변경 전 중단됐다. JSON-safe 복사로 probe를 고친 뒤 재검증했다. 05:17:51 이후 대상 서버·클라이언트 검사는 양성 완료 값을 확인했다. 빌드에서 과거 DrawDial 시그니처 진단은 호출부 주석 변경 후 재컴파일하여 Error/Warning 0으로 해소됐다. 마지막 요청 우선순위 포트의 최종 빌드·Maker 확인은 아래 완료 기록으로 구분한다.

저장 스키마·키·ID·영수증·시뮬레이션 규칙 버전은 변경하지 않았다. 새 상태는 컴포넌트/Director RAM 전용이다. 구형 저장 Run과 RAM Run의 읽기·진행·원복·재로드 회귀를 수행했으며 실제 운영 DB 재접속·게시 서버 다중 접속·모바일 체감 성능은 이번 범위가 아니다. 8ms는 완결된 계산 단계 사이의 목표 예산이고 하드 프레임 상한이 아니다.

근거: C:/Users/k05n1/AppData/Local/Temp/de-slice-smooth-AIwiSu/의 before 사본, compare_before.py, native_server.lua, native_client.lua, native_evidence.json, source_hashes.json. 지속 회귀는 기존 기능별 테스트에 통합했다. Architecture_Guide, StateMachine_Matrix, GDD 부록 17·18, DATA_EDIT_HERE를 함께 갱신했다.

최종 확인: 요청 우선순위 보강 후 다시 Refresh·빌드·Play하여 05:24:28 새 기동을 확인했다. 최종 build Info 1,374 / Error 0 / Warning 0, 해당 Play normal Error 0이다. 05:24:48 기존 실제 계정 ingress 표시를 일시적으로 설정·원복한 무변경 검사는 SMOOTH_PRIORITY_PASS blocked=true released=true invoked=1 dataGenerationUnchanged=true로 통과했다. 대기 표시가 있을 때 작업을 시작하지 않고, 표시 해제 뒤 기존 계정 경계 안에서 무변경 콜백을 한 번 실행·해제한 범위다. 계정 데이터·저장 세대는 바꾸지 않았다. final_build_runtime.json과 native_priority.lua에 보관했다. 검증 대상 네 소스의 마지막 지문 비교는 변경 0건이다.

### 예약된 프레임 작업의 배속 변경 재검토

같은 범위의 추가 리뷰에서, 타이머 예약 후 승인된 배속 변경이 작업의 이전 배율을 남기는 경계를 재현했다. 1배속으로 100ms를 누적한 뒤 2배속을 승인하고 실제 50ms를 받으면 200ms가 되어야 하지만 수정 전에는 150ms였다. `SetSharedBossPlaybackSpeed`는 이미 예약된 같은 Run·같은 시계의 작업 배율도 갱신한다. 기존 pendingMs는 재환산하지 않으며 유효하지 않거나 오래된 요청은 갱신 전에 거절한다. 제품 변경은 해당 메서드의 5줄이며 저장 형식·DB·계정 직렬화 경계를 변경하지 않았다.

배속 18개·공유 시계 31개·재생 수명 14개, 총 63개 관련 회귀가 통과했다. 새 회귀는 기존 저장형과 RAM형 각각에서 1→2, 2→0.5, 0.5→2 전환 후 실제 양쪽 보스의 진행량, 누적 시간 보존, 오래된 요청 거절을 검사한다. Maker 최종 빌드는 Info 1,377 / Error 0 / Warning 0이다. 05:38:46 분리 맵 컴포넌트의 실제 메서드로 `QUEUED_RATE_PASS fastMs=200.0 slowMs=250.0 staleMs=300.0 cleanup=true storageWrites=0`을 확인했다. 예약 타이머는 계산 시작 전 해제했으며 전투 전체·실제 UI 입력 검증은 §20의 기존 범위와 구분한다. 첫 검증 입력의 replay 식별자 누락으로 FAST_REJECTED가 발생해 입력을 보완한 뒤 통과했다. 실제 계정·운영 DB 변경은 없다.

구조 가이드와 상태 전이 문서를 갱신했다. 임시 입력·수정 전 사본·최종 지문·Maker 근거는 `C:/Users/k05n1/AppData/Local/Temp/de-slice-review-YaW2Fy/`에 보관한다. 이 외 이번 검토 범위에서 추가 결함은 확인하지 못했다.
