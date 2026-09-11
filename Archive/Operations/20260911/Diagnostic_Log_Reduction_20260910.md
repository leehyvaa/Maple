> 2026-09-11 보관: 날짜별 작업·검증 기록을 현행 지침에서 분리했다. **지시문 재실행 금지.** 아래 구현·수치·완료 여부는 작성 당시 기록이며 현재 계약은 [현행 정본](../../../Docs/Architecture_Guide.md)을 따른다. 보관 자체는 남은 문제의 해결을 뜻하지 않는다. 미결 검증은 [Private Release 매트릭스](../../../Docs/Operations/Private_Release_Verification.md), 구조·감사 미결은 [아키텍처 감사 보고서](../../../Docs/Architecture_Audit_Report.md)에서 관리한다.

# 정상 반복 로그 정리 — 2026-09-10

대상은 `feature/ui`의 `ed8a179d` 이후 미커밋 변경이다. Maker 검증은 기존 테마 변경이 있는 기본 작업 폴더에 같은 로그 변경을 반영해 실행했다. 테마 동작을 수정하지 않았다.

## 판정과 범위

개별 로직의 등록 성공, 무기 외형 검사, 변화 없는 슬롯 보류, 그래프 구성, UI 바인딩/스크롤 준비/헤더·자원 표시를 선택적 진단으로 전환했다. 로그 문자열 조합 전에 가드를 검사한다. 실제 상태 변경인 SLOT_UNLOCK_MIGRATED와 준비 완료 PROJECT_READY, 화면 전환·소유권 증거, 모든 Warning/Error는 유지한다.

카탈로그 재검증은 콘텐츠 검증과 명시적 다시 읽기에서도 사용한다. 이번에는 그 계약을 바꾸지 않고 그래프 상세 출력만 제한했다. 아직 측정하지 않은 CPU 개선이나 모든 정상 로그 제거를 주장하지 않는다. 상세 로그를 모으는 별도 순환 버퍼는 추가하지 않았다.

## 진단 사용법

Maker execute_script의 server_main 컨텍스트:

```lua
_DiagnosticLogLogic:ConfigureServer("ARCH|APPEARANCE|SKILL|GRAPH")
```

client 컨텍스트:

```lua
_DiagnosticLogLogic:ConfigureClient("UI")
```

각 분야는 재설정 전까지 최대 200회 출력한다. 빈 문자열을 넘기면 끈다. 서버와 클라이언트 설정은 독립이며 게시 플레이에서는 활성화하지 않는다. 예산은 억제 대상 상세 출력에만 적용되므로 오류·경고가 사라지지 않는다. execute_script 이후에는 normal 로그를 확인한다.

## 검증

- 같은 Maker 환경에서 입력 없이 시작하여 첫 로그부터 5초간 비교: 변경 전 336건(Info 335), 변경 후 220건(Info 219), 약 35% 감소. 매번 다른 시작 배경과 로딩 타이밍이 있으므로 정밀 성능 벤치마크가 아닌 시작 로그 표본 비교다.
- 변경 후 해당 실행 구간 Error 0. 프로젝트 준비 완료와 OPEN_PRODUCT_HOME 전환 완료는 유지됐다. 누적 콘솔을 지우지 않고 시작 전 인덱스 이후 로그로 구분했다.
- Maker 빌드 Error 0, 기존 Warning 15. 클라이언트 예산 2회 설정 시 true/true/false, 다른 비활성 분야 false 확인. 서버 APPEARANCE 활성 true, GRAPH 비활성 false 확인. 검사 후 모든 진단 설정을 끄고 stop했다.
- Lua: 보안 172개 시나리오·372개 RPC 경계, UI 리뷰 72개 검사, 최적화/진단 19개 통과. 새 진단 검사는 기본 비활성, 분야 분리, 클라이언트/서버 독립, 예산 초과, 재설정, 게시 플레이 차단을 검사한다.
- 생성된 DiagnosticLogLogic.codeblock은 Maker refresh 결과를 사용했다. 소스와 UI 바인더 생성기·로그 가드 인식·클래스 역할 등록을 함께 갱신했다.
