# 부록 19. Dungeon Explorers mLua 코딩 컨벤션

> **문서 역할**: Dungeon Explorers의 mLua 작성·리뷰·AI 에이전트 작업 기준
> **적용 대상**: `RootDesk/MyDesk/**/*.mlua`와 해당 스크립트가 접근하는 `.model`, `.map`, `.ui`, DataSet
> **최종 수정**: 2026-07-24
> **상위 기술 계약**: [부록 18. MapleStory Worlds / mLua 기술 설계서](18_Technical_Design_Document.md)

---

## 0. 문서 사용 원칙

이 문서는 취향을 통일하기 위한 스타일 가이드가 아니라, 동적 테이블과 실행 공간을 사용하는 mLua 코드를 사람이 읽고 AI 에이전트가 반복 수정해도 안전하게 유지하기 위한 **프로젝트 구현 계약**입니다.

규칙이 충돌할 때의 우선순위는 다음과 같습니다.

1. 최신 사용자 요구와 실제 Maker에서 검증된 제품 동작
2. 공식 MSW API·Maker 동작과 프로젝트 `AGENTS.md`
3. [부록 18](18_Technical_Design_Document.md)의 기술 설계
4. 이 문서의 코딩 컨벤션
5. 기존 코드의 관성적 작성 방식

기존 코드가 이 문서와 다르다는 이유만으로 대규모 포맷 변경이나 파일 이동을 수행하지 않습니다. 새 코드에는 즉시 적용하고, 기존 코드는 기능 수정 범위 안에서 점진적으로 개선합니다.

### 0.1 규칙의 출처와 강도

이 문서의 규칙은 모두 같은 종류가 아닙니다. 리뷰에서 다음 세 범주를 구분합니다.

| 범주 | 의미 | 예시 |
|---|---|---|
| MSW 필수 | 어기면 compile·runtime 오류 또는 silent failure가 날 수 있는 플랫폼 계약 | `ExecSpace`, Logic/Component 수명, UI ClientOnly, Builder, `.codeblock`, `SpawnByModelId` parent |
| 프로젝트 필수 | Dungeon Explorers의 권위·저장·결정성·유지보수 계약 | Bridge 검증, stable result code, snapshot, semantic asset key, 의존 방향 |
| 점진 목표 | 기존 56K 줄을 안전하게 개선하기 위한 품질 목표 | 탭, 120자, 500줄 검토, method 길이, 폴더 이전 |

탭·120자·파일 크기 기준을 MSW 문법 제약처럼 설명하지 않습니다. 반대로 `ExecSpace`, UI Entity 제약, 수명과 API signature를 단순 스타일 취향으로 완화하지 않습니다.

---

## 1. 현재 프로젝트 기준선

2026-07-24 정적 점검 기준:

| 항목 | 현재 상태 | 목표 |
|---|---:|---:|
| mLua 파일 | 234개 | 기능 증가에 따라 변동 |
| 총 코드 | 74,241줄 | 기능 증가에 따라 변동 |
| 파일명과 script명 일치 | 234/234 | 100% 유지 |
| PascalCase method | 3,428/3,428 | 100% 유지 |
| `@ExecSpace` 명시 | 3,316/3,428, 약 96.7% | 경계 method 100% |
| method 첫 줄 설명 | 3,428/3,428 | 100% 유지 |
| 120자 초과 행 | 0개 | 0개 유지 |
| 500줄 초과 파일 | 44개 | 새 책임 금지, 수정 시 분리 검토 |
| 1000줄 / 1500줄 초과 파일 | 0개 / 0개 | 0개 유지 |
| 60줄 초과 method | 168개 | 수정 시 단계별 helper 분리 검토 |
| `MyDesk` 루트의 mLua | 0개 | 0개 유지 |
| `@Logic` / `@Component` / `@Event` | 217개 / 16개 / 1개 | 새 책임은 수명 기준으로 선택 |
| Maker build Error / Warning | 0 / 0 | 항상 0 |
| Maker build Info | refresh 시점에 따라 변동 | 실제 결함과 분석 한계를 분류해 감소 |

현재 코드는 역할 접미사, 서버 권위, Catalog/Application/Presenter 분리가 비교적 잘 되어 있습니다. method 설명, 긴 행, 압축문과 혼합 들여쓰기, project property casing은 전수 정리했습니다. `ConnectEvent` 동적 callback도 캡처 값과 동작이 드러나는 여러 행 형태로 정리했습니다. 수동 탐험 묶음은 `Exploration/{Application,Domain,Presentation,UI}`로 이전했고, 저장 컴포넌트에서 안개·감각·경쟁대 공개 정책을 `ManualExplorationProjectionPolicyLogic`으로 분리했습니다. 2026-07-24 구조 정리에서 루트의 모든 mLua를 기능 폴더로 이전했고 Maker가 234개 `.codeblock`을 동일 위치에 재생성한 것을 확인했습니다. 다음 구조 개선 대상은 **독립 책임이 확인된 대형 method와 빌드 진단 노이즈**입니다.

Maker build Info 개수는 전체 refresh 여부와 Analyzer cache 상태에 따라 달라지므로 고정 품질 지표로 사용하지 않습니다. `LIA-1113`, `LIA-1114`, `LIA-1115`는 cross-script·동적 table 분석 한계가 많지만, `LIA-1116` 같은 shadowing은 실제 코드 품질 문제로 취급합니다.

---

## 2. C# 개발자를 위한 대응표

| C#에서 익숙한 개념 | mLua/MSW 대응 | 핵심 차이 |
|---|---|---|
| 클래스 | `script Name extends ...` | 파일명과 script명이 같아야 함 |
| DI singleton/service | `@Logic` | 엔진이 만든 세계 수명 singleton. 직접 생성하지 않음 |
| Entity에 붙는 behavior | `@Component` | `self.Entity`는 Component에서만 사용 |
| 직렬화 field/property | `property` | Inspector·동기화·Entity binding에 사용 |
| attribute | `@ExecSpace`, `@Sync`, `@EventSender` | 실행 위치와 네트워크 의미를 바꿈 |
| DTO/record | Lua `table` | 정적 타입 보장이 약하므로 경계 검증 필수 |
| event subscription | `ConnectEvent` | 반환 handler를 저장하고 반드시 해제 |
| Task/async workflow | Service callback·Timer·RPC | coroutine 사용 금지 |
| server endpoint | `@ExecSpace("Server")` method | `senderUserId`로 호출자 검증 |
| client callback | `@ExecSpace("Client")` method | 호출부 마지막 인수로 대상 UserId 전달 |
| analyzer warning | Maker build log/LSP | cross-script 참조는 `LIA-1113/1114/1115` Info 노이즈가 많음 |

`@Logic`를 Unity `GameObject`의 manager처럼 생각하면 안 됩니다. `@Logic`에는 `self.Entity`가 없고 `OnMapEnter`·`OnMapLeave`도 호출되지 않습니다.

---

## 3. 파일과 폴더

### 3.1 새 mLua 파일

새 `.mlua`는 반드시 기능 폴더 아래에 둡니다.

```text
RootDesk/MyDesk/
├─ Exploration/
│  ├─ Domain/
│  ├─ Application/
│  ├─ Presentation/
│  └─ UI/
├─ Combat/
├─ Character/
├─ Facility/
├─ Settlement/
├─ Persistence/
├─ Storage/
├─ Alliance/
├─ Champions/
├─ Season/
├─ Market/
├─ Skill/
├─ Squad/
├─ Catalog/
├─ UI/
├─ Presentation/
├─ Replay/
├─ Networking/
├─ Player/
├─ Inventory/
├─ Endgame/
├─ Common/
└─ Effects/
```

규칙:

- 최상위 폴더는 기술 종류가 아니라 기능 영역으로 정합니다.
- 필요할 때만 `Domain`, `Application`, `Presentation`, `UI` 하위 폴더를 만듭니다.
- `Scripts`, `Misc`, `New`, `Temp` 같은 catch-all 폴더는 금지합니다.
- `Common`은 `DeterministicRandom`, `FixedPointMath`처럼 기능 하나에 귀속되지 않는 순수 기반 유틸리티만 허용하며, 분류가 어려운 script를 임시로 넣는 폴더로 사용하지 않습니다.
- `*CatalogLogic`은 해당 도메인 폴더(또는 `Catalog/`)에 둡니다. 화면 전용 script는 `UI/` 또는 도메인 폴더의 `UI/` 하위에 둡니다.
- **공식 화면 배치 (2026-07-25 확정)**: `Facility/FacilityManagementUILogic.mlua`, `Exploration/Auto/AutoExplorationUILogic.mlua`처럼 도메인 폴더의 `UI/` 또는 도메인 루트에 두는 현재 배치를 유지합니다. 신규 전체 화면은 `UI/` 우선, 도메인 전용 화면은 해당 도메인 `UI/` 하위를 사용합니다.
- **Storage 역할 파일**: `Market/TransferMarketStorageLogic.mlua`처럼 도메인 전용 저장 포트는 해당 도메인 폴더에 둡니다. `Storage/`는 cross-domain 공유 포트(`SharedEndgameStorageLogic`, `DurableOutboxPortLogic`)만 소유합니다.
- 같은 목적의 script가 있는지 먼저 검색하고, 가능하면 기존 script를 확장합니다.
- 파일명과 `script` 이름은 정확히 같아야 합니다.
- 폴더가 달라도 runtime typename은 `script.<FileBaseName>`입니다.

### 3.2 기존 루트 파일

기존 `RootDesk/MyDesk/*.mlua`는 다음 정책을 적용합니다.

- 스타일 개선만을 위한 일괄 이동은 금지합니다.
- 기능 분할이나 책임 재설계가 필요한 작업에서만 관련 파일을 함께 이동합니다.
- 이동 시 `.mlua`만 옮기고 `.codeblock`은 직접 수정·이동하지 않습니다.
- 이동 후 Maker `refresh`로 `.codeblock`과 `.directory`를 재생성합니다.
- `.model`, `.map`, `.ui`의 script typename과 Entity binding을 다시 확인합니다.

2026-07-24에 수동 탐험 묶음으로 이동 절차를 먼저 검증한 뒤, 당시 루트에 있던 mLua 233개와
`Mislocated Entries`의 mLua 1개를 기능별 폴더로 이동했습니다. Alliance 9개가 `Reimport All` 뒤 루트로
되돌아온 사례에서는 해당 `.mlua`만 다시 `Alliance/`로 이동하고 Maker `refresh`가 양쪽
`.codeblock`을 정리·재생성하도록 했습니다. 이후 Character·Dungeon 등 일부 script가 다시 루트에
보이는 제보를 재점검했으나, 실제 LocalWorkspace에는 루트 `.mlua`와 `.codeblock`이 모두 0개였고
234쌍이 이미 기능 폴더에 있었습니다. 이 경우에는 파일을 중복 이동하지 않고 Maker `refresh`로
Workspace tree cache만 동기화했습니다. 최종 결과는 다음과 같습니다.

- `RootDesk/MyDesk/*.mlua`: 233개 → 0개
- 전체 `.mlua` / `.codeblock`: 234 / 234
- 누락·고아 metadata: 0건
- 중복 파일명·파일명/script명 불일치: 0건
- `Alliance/`: `.mlua` 9개 / `.codeblock` 9개, 루트 Alliance script 0개
- 이동 후 architecture audit: mutual dependency, SCC, application peer, layer violation, facade back-reference 모두 0건

앞으로도 새 mLua는 처음부터 기능 폴더에 두고, 이미 배치된 파일의 책임이 달라질 때만 같은 검증 절차로 이동합니다.

### 3.3 파일 크기

| 기준 | 처리 |
|---|---|
| 500줄 이하 | 권장 |
| 501~1000줄 | 허용. 책임이 하나인지 검토 |
| 1001~1500줄 | 경고. 다음 기능 추가 전에 분리 계획 작성 |
| 1500줄 초과 | 새 파일 금지. 수정 시 Facade/Policy/Presenter 등으로 분리 |

기존 대형 파일을 작은 파일로 나누는 것 자체가 목표는 아닙니다. **독립적으로 설명할 수 있는 책임**이 있을 때만 분리합니다.

현재 `GameRequestBridgeComponent`처럼 많은 RPC를 한 Player Entity 경계에서 제공하는 thin facade나, UUID binding과 화면 조립이 큰 비중을 차지하는 `...UILogic`는 줄 수만으로 분해하지 않습니다. 다음 중 하나가 생길 때 분리합니다.

- Bridge가 인증·rate limit·result routing을 넘어 도메인 판정을 수행함
- UI facade가 서버 권위 계산이나 영구 상태를 소유함
- 서로 독립적으로 배포·검증할 수 있는 기능 책임이 두 개 이상 섞임
- 한 기능 수정이 무관한 기능의 회귀 위험을 반복해서 만듦

분리 뒤에도 기존 공개 method가 필요하면 기존 파일은 얇은 호환 facade로 남기고 새 구현에 위임합니다.

---

## 4. 이름 규칙

### 4.1 기본 casing

| 대상 | 규칙 | 예시 |
|---|---|---|
| script·type | PascalCase | `ManualExplorationLogic` |
| method·handler | PascalCase | `BuildVisibleNodeDTOs` |
| project property | PascalCase | `CurrentRun`, `PollTimerId` |
| parameter·local | camelCase | `runId`, `visibleNodes` |
| boolean | `Is`, `Has`, `Can`, `Should` | `IsReady`, `HasReward` |
| stable data key | UPPER_SNAKE_CASE | `MANUAL_RUN_NODE_COUNT_LOW` |
| semantic asset key | `DOMAIN.NAME` | `SKILL.GUARDIAN`, `RESULT.REWARD` |

UIBuilder 예제나 외부 package의 camelCase property는 원본 계약을 유지할 수 있습니다. 프로젝트 자체 script에서는 PascalCase property를 기본으로 합니다.

### 4.2 역할 접미사

| 접미사 | 책임 |
|---|---|
| `...Logic` | 세계 수명 singleton 또는 순수 공유 기능 |
| `...Component` | Entity 수명 상태·행동 |
| `...Event` | typed event payload |
| `...CatalogLogic` | 안정 key 기반 정적 정의와 조회 |
| `...RepositoryLogic` | DataSet·저장소 읽기와 변환 경계 |
| `...ApplicationLogic` | use case 조정과 권위 workflow |
| `...DomainLogic` | 순수 규칙·불변식·상태 전이 |
| `...PolicyLogic` | 선택·우선순위·표시 정책 |
| `...PresenterLogic` | 권위 결과를 Client 표현 DTO·cue로 변환 |
| `...UILogic` | UI binding, 입력과 화면 상태 |
| `...BridgeComponent` | Client↔Server RPC 경계 |

접미사만으로 책임이 생기지는 않습니다. `UILogic`가 보상 판정을 하거나 `CatalogLogic`가 저장을 변경하면 이름과 무관하게 잘못된 구조입니다.

### 4.3 의존 방향

새 의존은 아래 방향을 따릅니다.

```text
UI → Player Bridge → Application → Domain/Policy/Formula
                            ├────→ Persistence Adapter
                            └────→ Repository/Catalog

Server Result → Projector/Presenter → Client-safe DTO/Cue → UI/VFX/SFX
```

- UI는 Player Entity의 Bridge와 Client-safe presentation catalog만 호출합니다.
- Bridge는 sender·소유권·상태·version·action ID·rate limit을 검증하고 Application 결과를 전달합니다. 보상·전투·탐험 판정을 직접 구현하지 않습니다.
- Application은 use case와 저장 단위를 조정하되 UI Entity를 참조하지 않습니다.
- Domain·Policy·Formula는 가능하면 Entity, UI, DataStorage와 분리된 pure mLua 입력·출력을 사용합니다.
- Repository는 외부 데이터를 읽고 변환하며, Catalog는 검증 완료 cache와 defensive copy를 제공합니다.
- Presenter·Projector는 권위 결과를 축소·가공할 수 있지만 결과 자체를 다시 판정하지 않습니다.
- 하위 계층에서 UI·Bridge로 역참조하거나 순환 의존을 만들지 않습니다.
- 기존 호환 facade는 위임만 수행하며 새 도메인 규칙의 원본이 되지 않습니다.

---

## 5. 서식

### 5.1 들여쓰기와 행

- 들여쓰기는 탭을 사용합니다.
- 탭 뒤에 정렬용 공백을 추가하지 않습니다.
- 한 행에 한 statement만 작성합니다.
- 권장 최대 길이는 120자입니다.
- 120자를 넘으면 인수, 조건식, 문자열 조립 또는 table field를 여러 행으로 나눕니다.
- trailing whitespace를 남기지 않습니다.
- 파일 끝에는 개행 하나를 둡니다.

허용되는 한 줄 조건은 부작용이 없는 단순 guard뿐입니다.

```lua
if run == nil then return nil end
if self.IsReady then return true end
```

다음 형태는 금지합니다.

```lua
if not result.ok then self:Rollback() log_error(result.code) return end
for _, item in ipairs(items) do if item.id == id then found = item break end end
self.Timeout = 3 self.MaxAttempts = 2
```

권장 형태:

```lua
if not result.ok then
	self:Rollback()
	log_error(result.code)
	return
end

for _, item in ipairs(items) do
	if item.id == id then
		found = item
		break
	end
end
```

### 5.2 table

- 반환 DTO와 설정 행은 한 field당 한 줄을 기본으로 합니다.
- 3개 이하의 짧은 scalar field이고 전체가 120자 이하일 때만 한 줄 table을 허용합니다.
- array 순서가 계약이면 `ipairs`를 사용합니다.
- `pairs` 순서에 게임 결과나 replay 순서를 의존하지 않습니다.
- 외부로 반환하는 Catalog 정의는 defensive copy를 사용합니다.

```lua
return {
	runId = run.runId,
	state = run.state,
	version = run.version,
	visibleNodes = self:CopyValue(visibleNodes)
}
```

---

## 6. method

### 6.1 본문 첫 줄 설명

모든 `method`는 본문 첫 줄에 영어 설명 주석을 둡니다. 주석을 method 선언 위에 두지 않습니다. 본문 첫 줄 위치는 MSW authoring 계약이며, 영어 사용은 프로젝트의 검색·AI 유지보수 일관성을 위한 선택입니다.

```lua
@ExecSpace("ServerOnly")
method table BuildRunSnapshot(table request)
	-- Builds an immutable run snapshot from validated dispatch input.
	...
end
```

주석은 구현을 번역하지 않고 다음 중 하나를 설명합니다.

- method가 보장하는 결과
- 권위 또는 보안 경계
- 부작용과 소유권
- 비직관적인 이유

`-- Gets value.`처럼 이름을 반복하는 주석은 피합니다.

주석은 코드를 동결하는 계약이 아닙니다. 새 요구나 더 나은 구조 때문에 구현을 바꿔야 한다면 다음 순서를 지킵니다.

1. 현재 제품 요구와 권위·수명·오류 계약에 맞게 코드를 변경합니다.
2. 변경된 코드의 실제 책임과 보장 사항을 기준으로 인접 주석을 갱신하거나 삭제합니다.
3. 예전 구현을 설명하는 낡은 주석을 보존하기 위해 새 코드를 왜곡하지 않습니다.

기존 주석의 문장 스타일만 통일하려는 대규모 변경은 하지 않습니다. 동적 event callback은 캡처 값, 지연 실행 또는 여러 부작용이 있을 때 짧은 설명을 두고, 단순 위임은 이름이 분명한 method callback을 우선합니다.

### 6.2 크기와 인수

- method는 40줄 이하를 권장합니다.
- 60줄을 넘으면 단계별 private method 분리를 검토합니다.
- 인수는 6개 이하를 권장합니다.
- RPC와 저장 adapter처럼 명시적 필드가 보안 검증에 유리한 경계는 예외로 할 수 있습니다.
- 긴 인수 목록을 table로 바꿀 때는 method 진입 즉시 필수 key와 type을 검증합니다.
- 같은 method 안에서 local 이름을 shadowing하지 않습니다.

고정 tick의 hot loop처럼 cross-Logic 호출 비용이 측정된 경로는 줄 수만을 줄이려고 helper를 다른 Logic으로 분리하지 않습니다. 같은 script 안의 local function 또는 단일 method가 더 빠르고 결정적인 경우, 상단 주석에 측정 근거와 유지 이유를 남기고 책임 혼합 여부만 별도로 검토합니다.

### 6.3 반환 계약

Application과 Bridge 경계는 성공 여부와 stable code를 명시합니다.

```lua
return {
	ok = false,
	code = "RUN_VERSION_CONFLICT",
	version = currentVersion
}
```

- UI가 임의의 오류 문자열을 판정에 사용하지 않습니다.
- `nil`, 빈 문자열, 0이 서로 다른 의미라면 문서화하고 혼용하지 않습니다.
- mutation은 실패 시 부분 변경을 남기지 않거나 명시적 recovery 상태를 남깁니다.

---

## 7. script 유형과 수명

| 수명 | 유형 | 예시 |
|---|---|---|
| 세계 세션 전체 | `@Logic` | Catalog, global event bus, presentation service |
| 특정 map | map Entity의 `@Component` | map quest, wave, puzzle controller |
| 특정 actor | actor의 `@Component` | monster AI, player state, pickup |
| typed message | `@Event` | request result, state change payload |

금지:

- `@Logic`에서 `self.Entity` 사용
- `@Logic`에 `OnMapEnter`·`OnMapLeave` 선언
- map 전용 mutable state를 세계 수명 `@Logic`에 보관
- 직접 singleton을 만들어 `@Logic`을 이중 singleton으로 감싸기

`@Logic` 호출은 파일명과 동일한 전체 이름을 사용합니다.

```lua
_PresentationEffectCatalogLogic:Get("RESULT.REWARD")
```

### 7.1 초기화 순서

MSW는 `OnBeginPlay` 시점에 다른 Entity와 Component의 존재를 보장하지만, 서로 다른 Component·Logic의 `OnBeginPlay` 호출 순서는 보장하지 않습니다.

- 다른 script가 자신의 `OnBeginPlay`에서 채울 property를 같은 시점에 바로 읽지 않습니다.
- 자기 script의 단순 기본값은 선언부 또는 안전한 `OnInitialize`에서 준비합니다. `OnInitialize`에서는 다른 Entity·Component가 아직 nil일 수 있습니다.
- Catalog·Repository는 여러 번 호출해도 같은 결과를 내는 `EnsureLoaded()`를 제공하고, 소비자는 필요 시 이를 먼저 호출합니다.
- 시작 검증은 모든 의존 singleton이 등록된 뒤 실행되도록 bounded deferred callback을 사용할 수 있습니다.
- 임의 지연 시간만으로 correctness를 보장하지 않습니다. deferred callback 안에서도 `EnsureLoaded()` 결과와 실패 code를 확인합니다.
- 초기화 순환이 생기면 Timer를 늘리지 말고 의존 방향을 끊습니다.

---

## 8. ExecSpace와 권위

### 8.1 기본 선택

| 목적 | ExecSpace |
|---|---|
| 판정, 저장, 보상, spawn, 권위 상태 변경 | `ServerOnly` |
| Client가 서버에 보내는 요청 | `Server` |
| 서버가 특정 Client에 보내는 결과 | `Client` |
| UI, 입력, 사운드, 이펙트, replay | `ClientOnly` |
| 모든 Client에 전달할 연출 이벤트 | `Multicast` |
| 양쪽에서 같은 순수 계산을 호출 | 생략 가능하나 첫 줄 주석에 의도 명시 |

경계 method에는 `@ExecSpace`를 반드시 명시합니다. annotation을 생략한 helper는 호출자의 실행 공간에서 동작하므로, 양쪽에서 호출할 수 있는 pure 계산을 기본으로 합니다. 같은 side에서만 쓰는 helper가 Service나 mutable 상태에 접근한다면 이름·첫 줄 주석·call site로 side를 분명히 하고, ClientOnly/ServerOnly Service가 반대 side에서 실행될 경로를 만들지 않습니다.

`@ExecSpace`는 각 method·handler에 붙입니다. script 선언 위에 붙인 annotation이 `OnBeginPlay`·`OnUpdate`·`OnEndPlay`나 다른 method로 전파된다고 가정하지 않습니다.

### 8.2 Server 요청

모든 `@ExecSpace("Server")` mutation은 다음 순서로 검증합니다.

1. `senderUserId`와 소유 Player의 UserId
2. 대상 Entity·ProfileCode 소유권
3. 현재 상태와 허용 command
4. `expectedVersion`
5. `clientActionId` 중복
6. rate limit
7. payload type·범위

Client가 보낸 ProfileCode, 보상, seed, 계산 결과를 신뢰하지 않습니다.

### 8.3 RPC 타입

- RPC parameter에 `any`를 사용하지 않습니다.
- engine enum을 RPC로 넘기지 않고 stable string key로 변환합니다.
- `self`, `senderUserId`, `targetUserId`, `messageOwnerEntity`를 사용자 parameter 이름으로 사용하지 않습니다.
- `@ExecSpace("Client")` 대상 UserId는 선언에 추가하지 않고 호출부 마지막 인수로 전달합니다.
- `self:IsServer()`와 `self:IsClient()`는 반드시 method로 호출합니다.

### 8.4 override

부모 method를 override할 때 annotation 유무까지 `.d.mlua`와 일치시킵니다. 부모에 `@ExecSpace`가 없으면 자식에도 추가하지 않습니다.

2026-07-24 의미 감사에서 annotation이 없는 112개 method는 양쪽에서 사용하는 순수 Catalog·Policy·수학 helper 또는 부모 계약상 annotation이 없는 공격·피격 override로 확인했습니다. 이 수치는 자체적으로 결함 개수가 아니며, 새 side-specific Service·UI·저장 접근이 추가될 때만 실제 누락으로 다시 분류합니다.

---

## 9. property, Sync와 임시 상태

- `integer`와 `number`를 구분합니다.
- Inspector·binding·sync가 필요 없는 값은 local 또는 `self._T`를 사용합니다.
- `@Sync`는 Server→Client 단방향입니다.
- `table`과 `any`에는 `@Sync`를 사용하지 않습니다.
- 동기화 collection은 `SyncTable`을 사용하고 default literal을 쓰지 않습니다.
- 개인 정보는 Player Entity에 붙은 Component의 `@TargetUserSync` 또는 대상 Client RPC를 사용합니다.
- `@TargetUserSync`는 Player Entity Component에서만 사용합니다. `@Logic`, `@Struct`, `@Event`나 일반 월드 Entity에서는 개인 동기화 수단으로 취급하지 않습니다.
- `OnSyncProperty`는 `ClientOnly`입니다.
- map 전환 뒤에도 필요한 참조만 `EntityRef`·`ComponentRef`로 둡니다.
- 삭제 가능한 Entity·Component 접근 전에는 `isvalid()`를 사용합니다.

`self._T`는 편리하지만 이름과 구조가 숨겨지므로 다음 경우에만 사용합니다.

- 선언할 필요가 없는 Client animation cache
- callback 내부 임시 상태
- sync·Inspector·저장이 필요 없는 derived cache

도메인 권위 상태와 영구 저장 대상에는 사용하지 않습니다.

---

## 10. Event, Timer와 lifecycle

`OnBeginPlay`에서 연결하거나 시작한 것은 `OnEndPlay`에서 정리합니다.

```lua
@ExecSpace("ClientOnly")
method void OnBeginPlay()
	-- Connects the screen input handlers and starts the bounded poll timer.
	self.OpenHandler = self.OpenButton.Entity:ConnectEvent(
		ButtonClickEvent,
		self.Open
	)
	self.PollTimerId = _TimerService:SetTimerRepeat(self.Poll, 0.25)
end

@ExecSpace("ClientOnly")
method void OnEndPlay()
	-- Disconnects every owned handler and timer before the screen is released.
	if self.OpenHandler ~= nil then
		self.OpenButton.Entity:DisconnectEvent(
			ButtonClickEvent,
			self.OpenHandler
		)
		self.OpenHandler = nil
	end
	if self.PollTimerId > 0 then
		_TimerService:ClearTimer(self.PollTimerId)
		self.PollTimerId = 0
	end
end
```

규칙:

- `ConnectEvent`는 Entity, Logic 또는 Service에서 호출합니다.
- 공식 API 반환형은 `EventHandlerBase`입니다. 프로젝트에서는 이를 `property any` 또는 소유 table에 저장하되, 해제할 때 같은 event type·sender·handler 조합을 사용합니다.
- 정적 `handler` 선언에는 `@EventSender`가 필수입니다. runtime 조건에 따라 연결해야 할 때만 `ConnectEvent`와 method/function callback을 사용합니다.
- closure에서 loop 변수를 직접 캡처하지 않고 별도 local로 복사합니다.
- 반복 Timer는 id를 저장하고 해제합니다.
- Timer 생성 결과가 0이면 예약 실패로 처리하고 필요한 log·fallback을 남깁니다.
- one-shot Timer도 소유 객체가 먼저 사라질 수 있으면 callback에서 validity를 확인합니다.
- replay·요청처럼 이전 작업의 callback이 다음 작업에 섞일 수 있으면 generation 또는 request ID를 캡처해 최신 작업인지 확인합니다.
- `ClearTimer`만으로 이미 실행 대기 중인 callback의 무효화를 보장한다고 가정하지 않습니다.
- session timer를 raw `ElapsedSeconds` deadline에 고정하지 않습니다.
- **`OnEndPlay`를 생애 종료가 아닌 경로에서 재사용하지 않습니다.** 화면 라우팅·세션 초기화처럼
  엔티티가 살아 있는 상태에서 호출되는 메서드(`ResetSession` 등)가 `OnEndPlay`를 부르면 구독이
  해제된 채 엔티티만 남아 이후 입력이 조용히 무반응이 됩니다. 정리 코드를 공유해야 하면
  "일시 상태 초기화"와 "구독·타이머 해제"를 별 메서드로 나누고 후자는 `OnEndPlay`만 호출합니다.
  이 유형은 빌드 에러·정적 감사·런타임 에러 어디에도 나타나지 않으므로 Play에서 라우팅을 왕복한 뒤
  핸들러 생존 수를 프로브해 확인합니다. 배경은 [아키텍처 가이드](../Architecture_Guide.md) §9.3.

---

## 11. API와 Entity 접근

- API 이름, 인수와 반환형은 `Environment/NativeScripts/*.d.mlua`에서 먼저 확인합니다.
- 선언만으로 의미가 부족할 때 공식 MSW 검색 문서를 사용합니다.
- user Component는 `entity:GetComponent("script.Name")`로 가져옵니다.
- 정적 분석이 필요하면 `---@type Name`으로 구체 type을 복원합니다.
- `@Logic`은 Entity를 property injection 또는 `_EntityService`로 찾습니다.
- `SpawnByModelId`의 parent에는 `self.Entity.CurrentMap` 등 유효한 map Entity를 전달합니다.
- `SpawnByModelId` 반환값은 nil 검사합니다.
- Body가 있는 Entity의 위치는 Transform 직접 대입보다 matching Body 또는 `MovementComponent` API를 사용합니다.

현재 `map01`은 `TileMapMode = 0` MapleTile입니다.

- 동적 월드 Entity의 Body는 `RigidbodyComponent`입니다.
- 좌표는 world unit이며 1 unit은 100px입니다.
- foothold 기반 이동과 gravity를 전제로 합니다.

---

## 12. UI와 Presentation

- `.ui`는 UIBuilder로만 읽고 수정합니다.
- UI access는 `ClientOnly`입니다.
- UI를 만지는 lifecycle·handler·helper 각각에 method-level `@ExecSpace("ClientOnly")`를 붙입니다.
- UI Entity에 `Server`, `ServerOnly`, `Multicast`, `@Sync`를 두지 않습니다.
- UI는 권위 상태를 소유하지 않고 server DTO를 표시합니다.
- UI mutation 요청은 Local Player의 `...BridgeComponent`를 통해 보냅니다. Bridge는 UI Entity가 아니라 Player Entity에 붙습니다.
- 화면 root는 `UIGroup → ScreenRoot → Window/Dim → Content` 구조를 기본으로 합니다.
- 숨김은 `Visible`보다 `Enable`을 사용합니다.
- `DefaultShow=false`인 UI 내부 controller의 lifecycle이 자동으로 다시 실행될 것이라 가정하지 않습니다.
- button event handler는 화면 종료 시 해제합니다.
- UUID binding은 UIBuilder가 `.mlua` property default에 주입합니다.
- 월드 좌표와 UI 좌표를 혼용하지 않습니다.

Presentation 계층은 권위 결과를 바꾸지 않습니다.

- Presenter는 server cue·DTO를 Client 표현으로 변환합니다.
- replay 속도 변경은 결과에 영향을 주지 않습니다.
- RUID와 renderer tuning은 Catalog에 둡니다.
- feature code는 raw RUID 대신 semantic effect key를 사용합니다.
- 이펙트 교체는 `PresentationEffectCatalogLogic`의 정의 변경으로 끝나야 합니다.
- 수동 탐험 Projector는 방문·인접 공개·감각 판정으로 허용된 정보만 DTO에 넣습니다. 미발견 node type·전체 graph·seed·trace·상대 원본 snapshot을 Client에 보내고 UI에서 숨기는 방식은 금지합니다.
- 응답 DTO의 `clientActionId`와 화면의 pending request가 다르면 stale 응답으로 무시하거나 최신 snapshot을 다시 요청합니다.

---

## 13. Data, RUID와 문구

### 13.1 배치 위치

| 값 | 위치 |
|---|---|
| 운영 중 바뀌는 밸런스 | UserDataSet CSV |
| 화면 문구 | LocaleDataSet |
| 안정적인 algorithm | mLua Domain/Policy |
| RUID와 renderer tuning | Presentation Catalog/DataSet |
| 영구 플레이어 상태 | DataStorage stable key |
| 화면 표시용 derived state | Client DTO/cache |

- 동일한 balance 숫자를 여러 Logic에 복제하지 않습니다.
- DataSet row는 중앙 Repository가 읽고 type·중복·참조를 검증합니다.
- server에서 번역 완료 문장을 만들지 않고 locale key를 Client에 전달합니다.
- raw RUID를 feature code와 UI code에 분산하지 않습니다.
- stable key는 배포 후 이름을 바꾸지 않습니다.
- Catalog 반환 table은 호출자가 원본을 변경하지 못하게 복사합니다.
- 여러 DataSet을 읽는 Catalog는 각 책임별 parser가 임시 결과를 반환하게 하고, 모든 검증이 성공한 뒤에만 공개 cache를 한 번에 교체합니다.
- parser 분리는 기존 stable 오류 code와 정렬·중복·참조 검증을 보존해야 하며, 줄 수를 줄이기 위해 오류를 하나의 일반 code로 합치지 않습니다.

### 13.2 저장

- DataStorage를 `OnUpdate`, 전투 step, 짧은 Timer에서 호출하지 않습니다.
- load → cache → dirty → debounce/batch save 순서를 지킵니다.
- load 실패 뒤 default 값으로 덮어쓰지 않습니다.
- callback success key와 save generation을 함께 확인합니다.
- `SetAndWait`, `DeleteAndWait` 같은 동기 API도 반환 code를 확인합니다.
- 삭제의 `NotFound`처럼 계약상 멱등 성공으로 취급할 code만 명시적으로 허용하고, 나머지 실패에서는 보존 상태를 먼저 지우지 않습니다.
- `clientActionId`와 stable operation ID로 mutation을 멱등 처리합니다.
- 저장 payload 전체나 ProfileCode를 로그에 출력하지 않습니다.

### 13.3 version, snapshot과 결정성

- 영구 key 이름은 유지하고 payload 내부 `schemaVersion`을 순차 pure migration합니다.
- migration은 같은 payload에 반복 적용해도 두 번 생성·지급하지 않아야 합니다.
- 권위 mutation은 도메인 `version` 또는 `dataVersion`을 올리고 응답에 현재 version을 포함합니다.
- Run·자동 탐험 시작 시 rule version과 필요한 최소 snapshot을 고정합니다. 진행 중 DataSet hot reload가 기존 결과를 바꾸지 않게 합니다.
- 결정적 core는 integer tick·명시적 PRNG state·안정 comparator를 사용합니다.
- 권위 결과가 `pairs()`의 비보장 순서, `math.randomseed`, Client FPS, native physics 또는 VFX 성공 여부에 의존하지 않게 합니다.
- Maker와 Published 구현이 다른 저장 adapter를 쓰더라도 Domain·Application result 계약은 같게 유지합니다.

---

## 14. 오류, 로그와 진단

### 14.1 로그 형식

```text
DE-<DOMAIN> <EVENT> key=value key=value
```

예시:

```lua
log("DE-MANUAL NODE_REVEALED run=" .. runId .. " node=" .. nodeId)
log_warning("DE-PERSIST SAVE_RETRY domain=ActiveRun attempt=" .. tostring(attempt))
log_error("DE-EFFECT KEY_MISSING key=" .. tostring(effectKey))
```

규칙:

- domain과 event는 대문자 stable token을 사용합니다.
- 정상 경로의 핵심 checkpoint에는 positive log를 둡니다.
- 매 frame·tick 로그는 금지합니다.
- password, ProfileCode, raw 저장 payload, 다른 사용자의 비공개 snapshot, seed를 출력하지 않습니다.
- 오류 코드는 UI 문구가 아니라 stable machine code입니다.

### 14.2 Maker Info

`LIA-1113`, `LIA-1114`, `LIA-1115`는 user Logic·Component의 cross-script type을 분석하지 못해 발생하는 경우가 많습니다.

- Error와 Warning은 반드시 0으로 만듭니다.
- Info를 무조건 무시하지 않습니다.
- `---@type`으로 해소 가능한 user Component 진단은 해소합니다.
- shadowing, unused value, 잘못된 이름처럼 실제 개선 가능한 Info는 수정합니다.
- false positive를 우회하기 위해 runtime 구조를 왜곡하지 않습니다.
- positive runtime log로 실제 호출과 값을 검증합니다.

---

## 15. 성능

- `OnUpdate`에는 frame마다 필요한 최소 작업만 둡니다.
- DataSet lookup, JSON encode/decode, 정렬, 큰 table 복사는 simulation loop 밖에서 수행합니다.
- static master는 시작 시 읽고 cache합니다.
- `pairs` 결과를 매번 정렬해야 한다면 한 번 정렬한 stable array를 cache합니다.
- 반복 RPC, DataStorage, resource load를 frame/tick마다 수행하지 않습니다.
- animation clip과 반복 사용하는 resource는 preload/cache합니다.
- headless 전투는 20Hz fixed step과 bounded replay 계약을 유지합니다.
- 대형 table을 RPC·DataStorage로 무제한 전달하지 않습니다.

성능 최적화는 profiler와 측정값을 근거로 합니다. 읽기 어려운 micro-optimization을 기본 스타일로 사용하지 않습니다.

---

## 16. AI 에이전트 작업 규칙

AI 에이전트는 구현 전에 다음을 수행합니다.

1. `AGENTS.md`와 해당 MSW Foundation/domain skill을 읽습니다.
2. 기존 script와 같은 목적의 구현이 있는지 찾습니다.
3. 실제 `.d.mlua`에서 API signature를 확인합니다.
4. 선언만으로 동작 의미가 부족하면 공식 MSW Guide/API 검색을 추가로 수행합니다.
5. 수정할 책임, 의존 방향, 실행 공간, 수명과 저장 소유자를 먼저 정합니다.
6. 다른 script의 `OnBeginPlay` 완료 순서에 의존하는지 확인합니다.
7. 새 script는 기능 폴더에 둡니다.
8. `.model`, `.map`, `.ui`는 해당 Builder만 사용합니다.
9. `.codeblock`, `.directory`, `Global`, `Environment`를 직접 수정하지 않습니다.

변경 중에는 다음을 지킵니다.

- 사용자 요청과 직접 관련 없는 대규모 refactor를 하지 않습니다.
- 기존 변경과 dirty worktree를 보존합니다.
- 수정한 method는 이 문서의 형식으로 정리합니다.
- 인접한 명백한 포맷 문제는 작은 범위에서만 함께 정리합니다.
- 기능 변경과 전역 포맷 변경을 같은 diff에 섞지 않습니다.
- raw RUID·balance 숫자·문구를 새로 분산시키지 않습니다.
- 위험한 fallback이나 silent no-op을 추가하지 않습니다.
- 확신할 수 없는 API를 추측하지 않습니다.

예외가 필요하면 가까운 위치에 이유를 남깁니다.

```lua
-- CONVENTION-EXCEPTION: The RPC keeps explicit scalar fields for tamper validation.
```

---

## 17. 점진 적용 정책

### 17.1 새 코드

이 문서를 전부 적용합니다. 특히 다음은 예외가 없습니다.

- 기능 폴더
- 파일명/script명 일치
- method 첫 줄 설명
- 경계 `@ExecSpace`
- 한 행 한 statement
- lifecycle cleanup
- Builder 사용
- runtime 검증

### 17.2 기존 코드 수정

수정하는 method와 직접 연관된 helper에 적용합니다.

- method 설명 추가
- 혼합 들여쓰기 제거
- 여러 statement를 여러 행으로 분리
- 120자 초과 표현 분리
- local shadowing 제거
- 명백한 Event/Timer cleanup 보강

단순 버그 수정 중 파일 전체를 포맷하지 않습니다.

### 17.3 구조 개선 작업

별도 작업으로 승인받아 수행합니다.

- 루트 파일의 기능 폴더 이동
- 1000줄 초과 파일의 책임 분리
- Bridge/Application/Domain/Presenter 재배치
- raw RUID·balance·문구의 중앙화
- LIA Info 노이즈 감소

---

## 18. 리뷰 심각도

| 등급 | 의미 | 예시 |
|---|---|---|
| P0 | 보안·데이터 손상·권위 위반 | Client 보상 판정, sender 미검증, load 실패 후 저장 |
| P1 | runtime 오류·silent failure | 잘못된 ExecSpace, `@Logic.self.Entity`, nil spawn parent |
| P2 | 유지보수 위험 | Event 해제 누락, raw RUID 분산, 대형 파일에 새 책임 추가 |
| P3 | 가독성·형식 | 긴 행, 혼합 들여쓰기, 설명 주석 누락 |

P0·P1은 merge 전에 반드시 해결합니다. P2는 같은 기능 범위에서 해결하거나 추적 항목을 남깁니다. P3는 수정한 영역부터 점진적으로 해결합니다.

---

## 19. 구현 완료 체크리스트

### 구조

- [x] 같은 목적의 기존 script를 먼저 확인했다. — 기존 facade, application, domain, repository와 호출자를 전수 분석한 뒤 분리했다.
- [x] 새 `.mlua`가 기능 폴더 아래 있다. — 루트 0개를 유지하며 `Alliance`, `Catalog`, `Champions`, `Character`, `Combat`, `Common`, `Effects`, `Endgame`, `Exploration`, `Facility`, `Inventory`, `Market`, `Networking`, `Persistence`, `Player`, `Presentation`, `Replay`, `Season`, `Settlement`, `Skill`, `Squad`, `Storage`, `UI`로 배치했다.
- [x] 파일명과 script명이 같다. — 234개 `.mlua` 전수 검사 결과 불일치 0건이다.
- [x] 수명에 맞는 `@Logic` 또는 `@Component`를 선택했다. — 무상태 지원·카탈로그·저장 경계는 `@Logic`, 플레이어 RPC 경계는 기존 `@Component`를 유지했다.
- [x] 다른 script의 `OnBeginPlay` 실행 순서를 가정하지 않는다. — 로더는 `EnsureLoaded` 또는 호출 시점 초기화를 사용하고, 준비 로그는 순서 의존 없이 진단에만 사용한다.
- [x] UI → Bridge → Application → Domain/Repository 의존 방향을 지킨다. — release audit의 layer violation, application peer, facade back-reference, SCC가 모두 0건이다.
- [x] 500줄 초과 파일에 새 책임을 추가하지 않았다. — 대형 클래스의 기존 책임을 역할별 support logic으로 분리했고 oversized class가 0건이다.

### 코드

- [x] method 본문 첫 줄에 목적 설명이 있다. — 3,428개 method 전수 검사 결과 누락 0건이다.
- [x] 경계 method의 `@ExecSpace`가 명시되어 있다. — 79개 Server RPC, UI 경계, 새 support 경계의 실행 공간을 확인했다.
- [x] 한 행에 statement가 하나다. — 실행문 세미콜론 결합 0건이다. 문자열 내부의 세미콜론은 제외했다.
- [x] 120자 초과 행을 검토했다. — 234개 `.mlua` 전수 검사 결과 0건이다.
- [x] local shadowing이 없다. — 변경 범위에서 같은 lexical scope의 재선언을 제거·검토했다. 독립 branch의 block-local 이름 재사용은 shadowing으로 보지 않는다.
- [x] table 반환과 입력을 경계에서 검증한다. — RPC caller 검증, DataSet 계약 검증, JSON-safe codec과 client projection 경계를 통과시킨다.
- [x] `pairs` 순서에 결과를 의존하지 않는다. — map 순회는 집계·lookup에만 사용하고, 순서가 필요한 후보·표시·직렬화 경로는 정렬 키나 index 배열을 사용한다.
- [x] **재사용 스크래치 테이블**은 매 borrow마다 (a) 이전 키 전수 제거 (b) 다운스트림이 읽는 필드 전수 대입 (c) 반환 table을 호출자가 보관·재진입하지 않음 — 전투 `HeadlessCombatEffectLogic` P0 결함 회귀는 `node tools/msw/combat_regression.cjs`로 게이트한다.

### MSW

- [x] `@Logic`에서 `self.Entity`를 사용하지 않는다. — 전수 검사 결과 0건이다.
- [x] `OnMapEnter`·`OnMapLeave`는 Component에만 있다. — `@Logic` 위반 0건이다.
- [x] Event·Timer·Tween을 소유자가 해제한다. — release audit의 timer cleanup 실패 0건이며, 분리한 lifecycle method도 원 소유자의 `OnEndPlay` 경계를 유지한다.
- [x] RPC mutation이 sender·ownership·state·version·action ID를 검증한다. — 79개 Server RPC가 원 Component에서 `senderUserId`와 `ValidateCaller`를 실행한 뒤 application 경계로 전달한다.
- [x] Client 응답의 `clientActionId`가 요청 화면 소유권과 일치한다. — bridge가 원 action ID를 보존하고, 수동 탐험 화면은 `PendingRequestId`와 일치하는 응답만 적용한다.
- [x] UI·사운드·이펙트는 Client에서 처리한다. — UI execution-space 위반 0건이며 effect 재생 경계는 ClientOnly다.
- [x] Client DTO에 공개 범위 밖 node·미공개 node type·seed·상대 원본 정보가 없다. — projection policy가 방문 node type만 공개하고, frontier는 `UNKNOWN`, 비가시 node는 제외하며, rival은 감각·인접 조건을 만족할 때만 최소 marker DTO로 공개한다.
- [x] `SpawnByModelId` parent가 유효한 map Entity다. — nil parent 호출 0건이다.
- [x] map의 TileMapMode와 동적 Entity Body가 일치한다. — `map01`은 MapleTile(0)이며 기존 동적 Entity의 Rigidbody 구성을 유지했다.
- [x] RUID, 문구와 balance가 중앙 source를 사용한다. — raw RUID, code text literal, presentation copy 누락·고아, system text 누락·고아가 모두 0건이다.
- [x] `.model`, `.map`, `.ui`를 Builder로 변경했다. — UI QA 수정은 16개 `.ui`를 UIBuilder로 읽고 UUID를 보존해 기록했다. `.model`과 `.map`은 변경하지 않았다.
- [x] `.codeblock`, `.directory`, `Global`, `Environment`를 직접 수정하지 않았다. — 새 metadata와 feature directory는 Maker refresh가 생성했으며 수동 편집하지 않았다.

### 검증

- [x] **`node tools/msw/audit_release.cjs` must pass** before marking any implementation task complete (regression gate; includes `combat_regression.cjs`).
- [ ] mLua 변경이면 LSP error가 0이다. — Maker refresh의 mLua language/build diagnostics에서 Error 0건을 확인했다.
- [x] runtime 파일 변경이면 Maker refresh 뒤 build Error·Warning이 0이다. — 폴더 cache 재동기화 후 최종 Build Console은 Info 3,100, Warning 0, Error 0이다.
- [x] 동작 변경이면 실제 변경 경로를 Play mode에서 실행했다. — 본부 로드 → 탐험하기 → 1소대 → 하급 던전 선택 경로를 실행했다.
- [x] 의도한 branch의 positive log가 있다. — `DE-DATA ALLIANCE_CATALOG_OK`, `DE-DATA CHARACTER_TEMPLATE_CATALOG_OK`, `DE-DATA DUNGEON_CONTENT_READY`를 포함한 준비 로그를 확인했다.
- [x] runtime error가 0이다. — 최종 Play Console은 Error 0, Warning 0이다.
- [x] 시각 변경은 실제 화면에서 확인했다. — 본부, 원정대 관리, 소대 선택, 하급 던전 39-node 선택 화면을 Maker screenshot으로 확인했다.
- [x] Play 검증을 했다면 Maker를 Edit mode로 종료했다. — 최종 검증 뒤 `maker_stop`으로 Edit mode 복귀를 확인한다.

### 2026-07-24 적용 결과

- `node tools/msw/audit_release.cjs`: PASS
- script metadata: `.mlua` 234 / `.codeblock` 234
- root scripts: `RootDesk/MyDesk/*.mlua` 0
- Alliance scripts: `Alliance/*.mlua` 9 / `Alliance/*.codeblock` 9 / MyDesk 루트 0
- architecture: mutual dependency 0 / SCC 0 / application peer 0 / layer violation 0 / facade back-reference 0
- size budget: oversized class 0 / method budget failure 0
- source hygiene: 파일명 불일치 0 / 첫 줄 설명 누락 0 / 120자 초과 0 / `@Logic self.Entity` 0 / nil spawn parent 0 / raw RUID 0
- UI QA: 16개 UI / failure 0 / warning 0
- visual data: `AvatarVisualData` 3개 포함 phase 10 data audit failure 0
- Maker Build Console: Info 3,100 / Warning 0 / Error 0
- Maker Play Console: Info 129 / Warning 0 / Error 0
- Play 확인 화면: 본부 정상 로드, 탐험 UI 정상 전환, 하급 던전 39-node 표기

문서만 바꾼 경우에는 링크·heading·code fence·공백과 diff를 검증합니다. 문서 변경만으로 runtime PASS를 새로 주장하지 않으며, Maker refresh·play는 runtime 인식 대상 파일이 바뀐 경우에만 수행합니다.

---

## 20. 최소 권장 예제

```lua
@Component
script ExpeditionRequestBridgeComponent extends Component

	property string LastAcceptedActionId = ""

	@ExecSpace("Server")
	method void RequestStart(
		string runId,
		integer expectedVersion,
		string clientActionId
	)
		-- Validates the caller and request contract before accepting a player mutation.
		if senderUserId ~= self.Entity.PlayerComponent.UserId then
			return
		end
		local validation = self:ValidateStart(
			runId,
			expectedVersion,
			clientActionId
		)
		if not validation.ok then
			return
		end
		self.LastAcceptedActionId = clientActionId
	end

	@ExecSpace("ServerOnly")
	method table ValidateStart(
		string runId,
		integer expectedVersion,
		string clientActionId
	)
		-- Rejects empty identifiers and stale versions before the application workflow runs.
		if runId == "" or clientActionId == "" then
			return {
				ok = false,
				code = "INVALID_REQUEST"
			}
		end
		if expectedVersion < 0 then
			return {
				ok = false,
				code = "INVALID_VERSION"
			}
		end
		return {
			ok = true,
			code = "OK"
		}
	end
end
```

이 예제의 Component는 UI Entity가 아니라 Player Entity에 붙는 Bridge를 가정합니다. 전체 아키텍처가 아니라 이름, 설명 주석, ExecSpace, 줄 분리와 요청 검증의 최소 형태를 보여줍니다.

---

## 21. 관련 문서

- [부록 16. UI 구현 상세 명세](16_UI_Implementation_Spec.md)
- [부록 17. 런타임 탐험·전투·검증 계약](17_Runtime_Implementation_Contract.md)
- [부록 18. MapleStory Worlds / mLua 기술 설계서](18_Technical_Design_Document.md)
- 프로젝트 루트 `AGENTS.md`
- `Environment/NativeScripts/**/*.d.mlua`
- MSW 공식 Guide: `MSW Default Event Functions`, `ExtendedScriptFormat`, `LocalWorkspace`, `Optimizing Property Synchronization with TargetUserSync`
- MSW 공식 API: `Logic`, `Entity`, `TimerService`, `SpawnService`

이 문서는 코드가 진화할 때 함께 갱신합니다. 규칙을 바꿀 때는 단순 취향이 아니라 실제 장애, 반복되는 리뷰 비용 또는 측정된 생산성 개선 근거를 남깁니다.

## 전투 코딩 계약

현재 `placement-hex-56-weapons-v5` 전투는 서버의 56칸 배치 보드를 사용한다. 아군과 몬스터가
모두 인접한 빈 칸으로 이동한다. 기본 사거리는 1칸에 장비의 `rangeBonusCells`를 더하며
동시 점유를 허용하지 않는다. 기존 x 구간 collider 함수는 별도 계약 시험 대상으로 남아 있지만
현재 배치 이동 판정의 근거로 사용하지 않는다.

전투 회귀 핀은 Combat 소스에서 도달하는 전이적 스크립트 의존성과 그 소스에서 이름을 참조하는 Catalog CSV를
포함한다. 동적으로 조합하는 데이터셋 이름은 `combat_regression.cjs`의 `dynamicCatalogs`에 호출 근거와 함께 명시하며, 표시 전용 `LanguageOptionData`는 제외한다. 전체 Catalog CSV를 무조건 포함하지 않는다. 실제 `ResolveDamage`, scratch 복사, 공유 복사·외형·성향 로직과 픽스처도 고정한다. 코드 변경 없이 핀 값만 갱신하거나 근거 로그 없이 승인하지 않는다. scratch 재사용은
대여 전 전체 키 초기화, 읽는 defender 필드 전수 복사, 호출 중 중첩 대여 금지의 세 조건을 지킨다.

기대 지문은 `tools/msw/fixtures/combat_expected_fingerprints.json`이 소유한다. 전투 결과 변경과
같은 커밋에서만 갱신하며 `reason`에 변경 근거를 남긴다. 지문과 무관한 변경에서 핀/기대값만
갱신하면 리뷰에서 반려한다. 실제 Maker 재생 로그의 버전·핀을 확인하지 않은 갱신도 금지한다.

리플레이 cue 예산은 상한 미만이어야 하며, 드롭이 발생한 전투 결과는 릴리스 게이트 실패로
취급한다. 피해 공식 지문은 cue 합산이 아니라 `RunBattle` 권위 집계를 사용하고, cue 수는
권위 피해 이벤트 수와의 교차 검증에만 사용한다.

`DE-COMBAT-FIXTURE CONTRACT` 로그 키는 반드시 실제 계산 결과여야 한다. 상수 `true`나
중복 키(예: `RunContractFixtures`와 `RunDiagnostics`가 같은 이름을 각각 출력)를 두지 않는다.
리뷰에서 발견 시 게이트 실패와 동일하게 취급한다.

`CombatSpatialRuleData`에 표현 전용 키를 추가할 때는 `PRESENTATION:` note와 함께
`audit_release.cjs`의 `presentationSpatialKeys` 허용 목록을 같은 변경에서 갱신한다.
판정용 키는 허용 목록에 넣지 않고 실제 mLua 참조를 추가해야 한다.

전투 관련 GDD·부록은 수동 관리한다. 자동 생성 도구를 다시 도입하려면 멱등성과 최신 계약 반영을
먼저 증명해야 한다. 4차 일회성 마이그레이션 도구는 템플릿이 v4에 고정되어 재실행 시 문서를
회귀시키므로 `Archive/Tools/2026-07-26/`으로 폐기했고, `<!-- MAPLE_FLAT_COMBAT_* -->` 자동 생성
마커도 전 문서에서 제거했다. 문서에 "여기부터 자동 생성" 성격의 마커를 다시 넣지 않는다.
