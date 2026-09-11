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
