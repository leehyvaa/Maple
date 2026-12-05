# 선택형 운영 자료 수집기와 Discord 연결

문의·신고 알림은 이제 MSW에서 Discord로 직접 전송한다. 아래 수집기 설치는 문의 알림에 필요하지 않으며 외부 자료 자동 보관·장애 집계 알림을 선택할 때만 사용한다. 직접 전송 설정은 [문의 안내](../../../Docs/Operations/Support_Inquiries.md)의 직접 전송 절을 따른다.

`index.html`은 로컬 분석 프로그램(`analytics.py serve`)이 제공하는 분석 결과 화면이다. 계산은 Python·SQLite(`analytics.py`·`analytics_metrics.py`)가 담당하고 브라우저는 결과만 표시한다. `collector.py`는 게임이 전송한 문서(계정·거래·활동과 새 `DE_ANALYTICS_BATCH` 등)를 SQLite에 보관하고 장애 알림을 Discord 웹훅으로 보낸다. 수집기에는 MSW 계정·DB 접근 자격 증명이나 게임 데이터 변경 API가 없다. Python 표준 라이브러리만 사용한다.

## 연결 설정

1. 상시 실행할 호스트에 Python과 이 폴더를 준비한다. 서비스 계정만 읽을 수 있는 디렉터리를 DB 위치로 선택한다.
2. 호스트의 비밀 환경 변수에 `DE_LIVEOPS_INGEST_TOKEN`(무작위 32자 이상), `DE_DISCORD_WEBHOOK_URL`(Discord에서 만든 웹훅 주소)을 설정한다. 웹훅은 코드·문서·게임 저장소·채팅에 넣지 않는다. 웹훅 변수가 없으면 알림은 보관되지만 발송하지 않는다.
3. 실행한다. DB 파일은 실행을 중단해도 유지한다.

   ```text
   python tools/msw/liveops/collector.py --database <보관폴더>/liveops.sqlite --port 8765
   ```

4. 기존 TLS 역방향 프록시의 전용 HTTPS 도메인을 `127.0.0.1:8765`로 연결한다. 본문 상한은 2,100,000바이트 이상이어야 한다. Authorization 헤더·요청 본문을 접근 로그에 기록하지 않는다. 프로세스 재시작은 호스트의 서비스 관리 기능에 맡긴다. 이 작업에서 공개 서버나 Discord 채널을 생성하지 않았다.
5. 게임의 **운영 관리 → 설정·도구 → 서버 연결 설정**에서 SECURITY_ADMIN이 수집용 인증 토큰을 입력하고 **연결 확인 후 저장**을 누른다. `OperatorConnectionLogic`이 기존 Oracle HTTPS 원점의 인증된 `/checkpoint` 읽기에 성공한 뒤 현재 환경의 GlobalDataStorage `DE_LIVEOPS_TRANSPORT_PRIVATE_V1/config`에 아래 형식을 저장한다. 주소와 월드 ID·환경은 서버가 정하며 클라이언트가 지정할 수 없다. HTTP 실패는 기존 설정을 변경하지 않는다. 입력은 마스킹하고 전송 직후·페이지 이탈 시 비우며, 저장된 토큰은 RPC로 반환하지 않는다. 저장한 인스턴스는 설정 캐시를 즉시 비우고 다른 인스턴스는 기존 300초 재조회 주기에 반영한다.

   이 PC에서 `CopyConnectionToken.cmd`를 실행하면 기존 SSH 키와 등록된 호스트 키로 Oracle의 수집용 토큰만 클립보드에 복사한다. 채팅·화면·파일에 토큰을 출력하지 않는다. 게임 입력란에 붙여넣은 뒤 클립보드를 비운다. SSH 키 위치가 다르면 `copy-connection-token.ps1 -IdentityFile <경로>`를 사용한다. 분석 반출 토큰이나 문의 다운로드 토큰은 수집용 토큰을 대신할 수 없다.

   ```json
   {"enabled":true,"worldId":"실제 월드 ID","allowMaker":false,"url":"https://전용-수집기-도메인","token":"호스트에서 생성한 수집 전용 비밀 토큰"}
   ```

   `url`은 경로·쿼리가 없는 HTTPS 원점이다. Discord 웹훅 주소를 넣는 필드가 아니다. Maker에서 시험할 때만 Maker 저장소 설정에 `allowMaker:true`를 사용한다. 게시 데이터와 Maker 데이터는 분리된다. `enabled:false`이면 전송이 중단된다. 게임 계정 저장·운영 이력은 유지된다.

## 자동 수집과 재개

현재 운영 PC의 `analytics-remote.json`·`support-remote.json`과 Oracle의 `DE_LIVEOPS_EXPORT_ENVIRONMENT`는 `PUBLISHED`를 조회하도록 설정했다. 기존 PC Maker 설정은 같은 폴더의 `analytics-remote-maker.json`·`support-remote-maker.json`으로 보존한다. 서버 분석 반출은 한 환경으로 제한되므로 Maker 분석을 다시 받을 때는 PC 파일 선택뿐 아니라 서버 허용 환경도 함께 전환해야 한다. 개발용 DB 행은 유지되며 수집은 계속 `worldId + environment`로 구분한다. 라이브 연결 등록 전에는 정상 다운로드 결과도 빈 자료일 수 있다.

운영 콘솔에서 `accounts archive 1000 release-check-20260921`을 실행한다. `ACCOUNT_READ` 권한·감사 경로를 거쳐 최대 1,000개 저장소를 30초 간격으로 순차 처리한다. 외부 ACK 후에만 진행한다. `accounts scan-status`로 성공/실패/상태를 확인하고 `accounts cancel`로 중단한다. 상한 도달 후 `accounts scan-more <scanId> <1..1000>`으로 늘릴 수 있다.

콘솔 또는 서버 재시작 후 **같은 scanId와 원하는 총 상한**으로 `accounts archive`를 다시 실행한다. 네이티브 목록은 처음부터 열거하지만 수집기에 이미 확인된 계정의 상세 DB는 다시 읽지 않는다. 현재 스캔 범위를 새로 관측하려면 새 scanId를 쓴다. 읽기 실패는 PAUSED로 남는다. 재시도는 같은 명령, 명시적 제외는 `accounts scan-skip <scanId> <scanned>`이다. 소유자 불명 등 검증 실패와 명시적 제외는 `DE_ACCOUNT_EXPORT_FAILURE`로 남으며 성공 계정 수에 포함하지 않는다. 목록 완료가 모든 계정의 정상 저장을 뜻하지 않는다. 진행 도중 가입/저장이 가능하므로 원자 스냅샷은 아니다.

운영자 계정 초기화는 적용 직전 `DE_ACCOUNT_RESET_BACKUP`(식별자 `backupId`, 대상 `profileCode`, 13개 도메인 원본 `domains`, 삭제될 시장·우편 큐 행 `shared`)을 보낸다. 같은 문서의 재전송은 같은 ACK를 받고 본문이 다르면 거절된다. 게시 환경에서는 이 ACK가 없으면 초기화를 적용하지 않으므로 초기화 전에 수집기 연결을 켜 둔다. 복원 도구는 없으며 `documents` 테이블에서 조사용으로 꺼낸다.

저장된 scanId와 알림 상태는 다음으로 조회한다.

```text
python tools/msw/liveops/collector.py --database <보관폴더>/liveops.sqlite --status
python tools/msw/liveops/collector.py --database <보관폴더>/liveops.sqlite --export-directory <새로운-빈-폴더> --world <월드ID> --environment PUBLISHED
```

구 분할 파일은 최대 약 40 MB의 NDJSON이며 `format=LEGACY_NDJSON`인 구 형식이지 새 분석 패키지가 아니다. 새 분석은 `python tools/msw/liveops/analytics.py import --input <ndjson> --output <analytics.sqlite>`로 가져온 뒤 `analytics.py serve`로 열거나 `analytics.py export`로 만든 패키지를 사용한다. 화면의 **자료 파일** 입력은 기존 8 MiB 요청 한도 안의 단일 JSON·JSON 배열·NDJSON/JSONL을 받는다. 여러 줄의 NDJSON은 기존 가져오기 경로의 행당 2,100,000바이트 제한과 문서 검증을 적용하며, 중간 행이 잘못되면 이전에 열었던 분석 자료를 유지한다. 더 큰 NDJSON은 위 CLI 가져오기를 사용하고, ZIP 패키지는 압축을 풀어 포함된 `StartAnalytics.cmd`로 연다. 별도의 영구 자료 리텐션 화면도 로컬 NDJSON을 직접 읽는다. 집계 조회는 자료 전체를 브라우저로 전달하지 않고 기간·범위별 SQLite 조회로 좁힌다. 원본 SQLite는 별도로 유지한다. 한 파일이 필요하면 `--export <파일.ndjson>`을 사용한다. 같은 파일로 내보내면 덮어쓰므로 분석 결과와 다른 경로를 사용한다. 실행 중 백업은 SQLite backup 기능을 사용하거나 수집기를 중지한 후 DB와 WAL을 함께 보관한다.

CLI 가져오기의 `--world`와 `--environment`는 각각 독립적인 선택 필터다. `--environment MAKER`만 지정하면 모든 월드의 MAKER 자료만, `--world <월드ID>`만 지정하면 해당 월드의 두 환경 자료를 가져온다. 둘 다 지정하면 교집합만, 둘 다 생략하면 전체 범위를 가져오며 JSON·NDJSON 및 묶음 내부 문서에도 같은 규칙을 적용한다.

화면의 자료 파일·데모·패키지 열기 요청은 동일 뷰어에서 임시 DB 생성부터 최종 교체까지 한 번에 하나씩 처리한다. 겹친 요청이 다른 요청의 임시 자료를 대신 게시하지 않으며, 뒤 요청의 검증 실패는 앞서 정상적으로 연 자료를 보존한다.

## 기록과 비용

입력 형식 수집(B1)은 기존 health 봉투의 `resilienceShapes`를 사용한다. `storage_shapes.py`와 정본 `../fixtures/resilience/storage_shape_contract.json`이 추가 의존 파일이다. 저장소 전체가 아닌 단독 수집 폴더에 배포할 때는 JSON을 `storage_shapes.py` 옆 `storage_shape_contract.json`으로 함께 둔다. 구 reader의 새 봉투 거절을 막기 위해 collector부터 갱신한 뒤 게임의 `RESILIENCE_SHAPE_CAPTURE_ENABLED`를 켠다. 이 작업에서는 원격 collector를 배포하거나 운영 설정을 변경하지 않았다.

collector는 허용 경로·타입·schema·배열 구간·codec/bundle만 검증하고 world/environment/build/domain/hash로 중복 제거한다. 값·문자열 내용·동적 map key/ID·계정 식별자는 받지 않는다. 동일 sample 재전송은 관측 수를 늘리지 않으며 관측 수를 고유 계정 수로 해석하지 않는다. `--storage-shapes --world <월드> --environment MAKER|PUBLISHED --shape-build <build>`는 로컬 SQLite의 최대4,096형식을 값 없는 `[{shapeHash,shape}]`로 출력하고 종료하며 HTTP/Discord를 실행하지 않는다. 정상 저장 형식과13영역 전체 부재 입력은 다른 합성 recipe이고 partial/혼합 ABSENT는 자동 합성하지 않는다. 배포 순서·명령·현재 검증 한계는 [기존 Release_Runbook B1/B2](../../../Docs/Operations/Release_Runbook.md#b1b2-형식-반출과-합성-코퍼스)를 따른다.

- `opsjournal:<GUID>`: 기존 원자 업무 저장과 같은 `TransactSetByInfoAndWait`에 추가되는 불변 이력. 저장된 Resources.gold/wallet와 Inventory.stackables의 전체 숫자 경로 순증감, 도메인·원인·계정·UTC를 기록한다. 한 거래 내부의 상쇄된 개별 행동, 개별 장비 계보, 플랫폼 결제 승인 내역은 아니다. 지급 영수증은 기존 조회로 대조한다. 기존 13개 계정 도메인과 지급 영수증을 유지한다.
- 재화 변경이 있는 dirty 저장도 원자 저장으로 승격한다. 검토된 비재화 단일 키 저장은 기존 Batch 경로를 유지한다. 이력 키·바이트에 대한 추가 크레딧과 트랜잭션 과금이 생긴다. 최대 20키 안에 이력을 포함하며 누락 ACK는 기존 저장 차단 규칙을 따른다. 계측은 청구서가 아닌 추정이다.
- `opsactivity:<UTC day>`: 계정별 활동일을 별도로 저장한다. 최초 접속/게임 요청 및 온라인 날짜 전환을 관측하며 같은 날에는 반복 저장하지 않는다. 이미 존재하는 표시는 재접속 시 읽어서 확인한다. 새 계정의 실제 생성 시각만 가입 코호트에 사용한다. 저장 실패·도입 전 활동은 복원하지 않는다.
- 300초마다 온라인 계정 한 명의 전용 이력/활동 태그를 이어서 외부 보관한다. 네이티브 페이지·오프셋으로 후속 원본에 도달하고 최대 4회 연속 진행 후 다른 온라인 계정으로 순환한다. 조회 문맥은 최대 32개·유휴 86,400초·대기 원문 추정 8MiB, 불변 배치는 최대 25건/1.8MB로 제한한다. 같은 조회는 네이티브 대기 전에 예약·합류하며 정리 중 이전 커서·삭제를 게시하지 않는다. 모호한 부분 삭제는 정확한 키를 재확인해 남은 키만 재시도한다. 오프라인 계정은 명시적 전체 수집에서 처리한다. 정확한 ACK 후 이력과 지난 활동일을 정리하되 현재/전일 활동 표시는 유지한다. 미전송 자료에는 자동 삭제 기한이 없으므로 수집기가 장기간 꺼져 있으면 게임 저장소 사용량이 증가한다. 외부 DB에도 자동 삭제 기한은 없다.
- 진단 표본은 별도로 15분 간격·30일 보존이다. 저장 차단/실패는 60초 간격으로 조기 기록할 수 있다. 기록 성공 직후 외부 전송을 우선 시도하고 실패 시 저장된 표본을 재탐색한다. 종료 전 메모리 표본과 30일 넘게 전송하지 못한 표본은 손실될 수 있다. 플랫폼 전체 중단을 판정하거나 다른 서버를 인계하지 않는다.

## Discord 알림

저장 차단/저장 실패, 같은 작업의 5건 이상·20% 이상 실패, 5건 이상 표본의 평균 3초 초과 지연, 관측 생략을 알린다. 상세 계정 DB·토큰·웹훅은 메시지에 포함하지 않으며 mention을 비활성화한다. 같은 월드·환경·5분 구간·오류 유형은 하나로 합친다.

수집기 DB에 PENDING → IN_FLIGHT → SENT/RETRY/BLOCKED를 보관한다. Discord `wait=true` 응답의 message ID가 있어야 SENT다. 429는 retry_after, 일시 장애는 지수 지연, 400/401/403/404는 BLOCKED다. 웹훅을 고친 뒤 다음 명령으로 막힌 알림을 재개한다.

```text
python tools/msw/liveops/collector.py --database <보관폴더>/liveops.sqlite --retry-blocked
```

재시작은 전송 대기 건을 이어간다. Discord가 메시지를 받았지만 응답이 유실된 경우에는 동일 메시지가 중복될 수 있다. Discord 웹훅에 정확히 한 번 전달을 보장하는 idempotency 키가 없으므로 메시지의 incident ID로 대조한다. 수집기 자체가 꺼졌을 때의 호스트 감시는 호스팅 서비스의 상태 감시를 사용한다.

공식 계약: [Discord Execute Webhook](https://github.com/discord/discord-api-docs/blob/main/developers/resources/webhook.mdx), [Rate Limits](https://github.com/discord/discord-api-docs/blob/main/developers/topics/rate-limits.mdx).

## 분석기

계정 반출의 `RunHistory`와 분석 사건은 같은 월드·환경의 `runId`로 연결한다. 별도 보상 영수증인 `settlementId` 때문에 한 탐험을 두 번 세지 않으며, `runId`가 없는 옛 자료만 영수증 ID를 대체 식별자로 유지한다. 이력은 아직 비어 있는 던전·버전·사용자와 미종결 탐험의 결과를 보완하지만, 이미 분류가 확정된 종결 결과·관측된 시각은 덮어쓰지 않는다. 이력의 부상·탈출 원인 코드나 미상 결과는 뒤늦게 도착한 정산 사건의 확정 분류로 보완하며, 알려진 분류를 미상으로 낮추지 않는다. 스냅샷 시각으로 탐험 시작을 추정하지 않는다. 이전 분석 SQLite의 중복은 원본 자료를 다시 가져오거나 패키지를 재생성해야 복구되며 원본·기존 분석 파일은 자동 변경하지 않는다.

콘텐츠 결과에서 보관 이력도 던전과 **밸런스 버전별**로 나누어 집계한다. 같은 던전의 서로 다른 버전이나 버전 미상 이력을 먼저 읽은 버전의 결과로 합치지 않는다. 같은 버전의 합산, 실제 출발이 관측된 탐험과 보관 이력의 구분, 출발 시각 미상 자료의 기간 조회 제외는 유지한다. 이미 `runs`에 버전이 저장된 분석 SQLite는 갱신된 분석기로 다시 조회하면 되며, 이번 집계 수정 때문에 원본 자료를 다시 가져올 필요는 없다. 이미 저장한 CSV·HTML 보고서 자체는 변경하지 않는다.

수동 보상 수령의 `settlement_committed.outcome`은 저장 성공 여부가 아니라 이미 확정된 탐험 결과다. 정상 귀환은 `SUCCESS`, 패배·시간 만료·보급 소진은 `DEFEAT`, 비상 탈출은 `ESCAPE`, 포기는 `CANCEL`로 기록한다. 결과 근거가 없는 옛 상태는 `UNKNOWN`으로 남긴다. 저장 실패·중복 수령은 정산 확정 사건을 추가하지 않으며 보상·경험치·원래 저장 경계는 변경하지 않는다. 수정 이전에 원본 사건 자체가 잘못된 `SUCCESS`로 수집된 경우는 재가져오기만으로 실제 결과를 복원할 수 없고, 이 수정이 과거 원본을 자동 정정하지 않는다.

`StartAnalytics.cmd`는 프로젝트 위치에서 검증된 Python으로 로컬 분석 화면을 연다. 계산은 `analytics.py`와 SQLite가 하고, 브라우저에는 결과 페이지만 전달한다. 기존 `collector.py`의 문서·알림·구 명령은 유지한다. 새 일반 사건은 `DE_ANALYTICS_BATCH`로 같은 `/ingest`에 들어온다. 분석 패키지는 `analytics.py export`로 만들고, 원격 반출은 ingest 토큰과 다른 export 토큰을 쓴다. 고객지원 수신기 파일과 설정은 이 분석기가 읽거나 수정하지 않는다.

`analytics.py export`의 출력 ZIP·임시 ZIP·작업 폴더가 원본 수집 DB 또는 SQLite 보조 파일(`-wal`, `-shm`, `-journal`)과 겹치면 `EXPORT_SOURCE_COLLISION`으로 거절한다. 경로 정규화 후 파일 정리나 반출을 시작하기 전에 검사하며, 원본과 다른 정상 출력 경로의 기존 ZIP을 교체하는 동작은 유지한다. 이 원본 보존 회귀는 `test_analytics_export_source_protection_regression.py`로 핵심 검사에 포함한다.

패키지에서 SQLite를 추출할 때도 최종 출력 경로나 `.partial` 임시 경로가 입력 ZIP과 같으면 쓰기 전에 `EXPORT_SOURCE_COLLISION`으로 거절한다. 입력 패키지는 그대로 보존하며 별도 출력으로 추출하는 동작은 유지한다.

기존 `collector.py --export`의 단일 NDJSON 출력에도 원본 DB와 보조 파일 경로 충돌 검사를 적용한다. 같은 경로와 `..` 등으로 표현한 같은 위치는 DB 연결·출력 파일 열기 전에 `EXPORT_SOURCE_COLLISION`으로 거절하며, 별도 NDJSON 파일을 덮어쓰는 기존 동작은 유지한다. `test_collector.py`에서 실제 임시 SQLite의 원본 보존과 정상 반출을 검증하고, 보조 파일은 경로 보호용 표본으로 입출력 이전 거절을 확인한다.

최초 진입의 로컬 인증값은 URL 기록에서 제거하고 같은 탭의 `sessionStorage`에 보관하여 새로고침 뒤에도 조회·보고서 생성을 이어간다. 새 실행 URL의 인증값이 이전 값보다 우선하며, 만료된 값이나 인증값 없는 접근은 서버가 계속 거절한다. 브라우저가 세션 저장소 접근을 막으면 최초 진입 페이지의 메모리 인증은 유지하지만 새로고침 후 인증 유지는 보장하지 않는다. 인증값을 영구 `localStorage`·쿠키·쿼리 문자열에 저장하지 않는다.

화면 조회는 100행씩 **이전 페이지·다음 페이지**로 이동한다. 페이지 이동은 조회를 시작한 필터를 유지하며, 조건 적용·화면 전환·새 파일 열기는 첫 페이지부터 시작한다. 다음 페이지 조회가 실패하면 현재 페이지를 유지해 다시 시도할 수 있고, 이전 조회의 늦은 성공·오류가 새 조회 결과를 덮어쓰지 않는다. CSV·HTML 보고서는 같은 필터로 계산한 **전체 결과**를 반출하며 표시 페이지나 커서 때문에 잘리지 않는다. 현재 반출은 결과를 메모리에서 만드는 방식이며, 대용량 스트리밍 반출 성능을 검증했다는 뜻은 아니다.

사용자·계정 결과의 `summary.directory`는 사건·재화 일지·활동일·스냅샷 중 하나라도 기간 안에 있는 계정을 최근 활동 순으로 최대 200개 담고, `summary.observed_accounts`와 개요의 같은 값은 전체 수다. 한국 시간 플레이일(`gameplay_days`)과 예전 UTC 접속일(`legacy_days`)은 달력 기준이 달라 합치지 않는다. 스냅샷은 게임 서버가 접속 중인 계정마다 UTC 하루 한 번 자동으로 보낸다(`trigger=AUTO_DAILY`).

개요의 신규 수·성장/에너지·경제·기술 품질의 요청 집계는 사건/거래 시각, 계정 목록은 스냅샷 관측 시각에 `[from_utc_ms, to_utc_ms)` 조건을 적용한다. 시작만 또는 종료만 지정할 수 있으며, 기간이 지정된 경우 시각 미상 자료는 그 기간에 포함하지 않는다. 경제의 합계·거래 검산·이전 내역은 같은 기간과 재화로 선택한 거래를 사용하고, 선택된 거래의 입출금 항목은 일부만 잘라내지 않는다. 기간을 지원하지 않는 컬렉션·데이터 관리 탭은 화면에 날짜가 남아 있어도 날짜 조건을 전송하지 않는다. 다른 탭으로 돌아가면 입력한 날짜를 다시 적용하며 서버의 미지원 필터 거절은 유지한다.

성장 목표의 도달·미도달·고레벨 첫 관측 미상은 선택 기간의 **고유 사용자** 기준이다. 같은 사용자의 여러 대원이 목표를 넘거나 이후 XP 기록이 반복되어도 도달 인원을 늘리지 않는다. 기간 안에 확인된 목표 통과가 있으면 이후 고레벨 관측을 별도 미상 사용자로 다시 빼지 않는다. 기간 밖의 통과 기록으로 기간 안의 도달을 만들어내지는 않는다. XP 원천량·반영량·상한 손실은 계속 모든 개별 변경량을 합산하며, 사용자 식별자가 없는 XP도 수치 근거는 유지하되 인원에는 포함하지 않는다. 행동 경로의 `users`도 같은 전이를 반복한 횟수가 아니라 해당 전이가 관측된 고유 사용자 수다.

신규 여정에서 `window_ms`를 지정하면 첫 단계에 진입했지만 아직 완료하지 못한 사용자 중, 저장된 `as_of`가 첫 단계 시각 + 관측창보다 이른 사용자를 `immature_users`로 센다. 이미 완료했거나 관측창이 끝난 사용자는 여기에 넣지 않고, 첫 단계 미관측이나 관측창 미지정에 임의의 마감 시각을 만들지 않는다. 단계 도달 인원과 전환율은 관측값 그대로이며 보고서를 여는 날짜로 미성숙 여부를 바꾸지 않는다.

활동창의 `union_ms`는 **같은 월드·환경·사용자** 안에서 겹친 접속 구간을 합친 뒤 사용자별 시간을 더한다. 두 사용자가 동시에 각각 60초 활동하면 합계는 120초이며, 같은 사용자의 중복·겹친 접속은 한 번만 센다. `raw_sum_ms`는 원시 관측 합계를 유지한다. 사용자 식별자가 없는 창은 `unattributed_raw_ms`와 미상 관측 수로 분리하고, 그런 창만 있으면 사용자 시간은 0이 아닌 미상이다. 이 구간 합계를 실제 집중 시간이라고 해석하지 않는다.

기술 품질의 `storage_delta`는 **동일 월드·환경·서버 인스턴스·세대**에서 비교 가능한 누적 표본 차분만 합산한다. 네이티브 저장 요청 버킷 전체를 합치되 I/O가 없는 `Activity` 관측은 제외한다. 기간 시작 전 기준 표본은 같은 서버의 직전 표본만 사용한다. 버킷 생략·페이지 관측 유실이 있는 표본은 완전한 누계로 쓰지 않고 비교를 끊으며, 생산자 미상·기준 부재·세대 변경·누계 역전은 품질 사유와 `storage_unresolved_intervals`에 남긴다. 비교 가능한 구간이 하나도 없으면 0이 아닌 미상이고, 같은 누계인 정상 두 표본의 차분은 0이다. `storage_compared_intervals`는 실제 비교한 구간 수이며, 이 값은 플랫폼 청구 크레딧이나 전체 서버 비용이 아니다.

저장 표본은 기존 SQLite 스키마의 `producer`에 `storage:<instanceToken>`을 기록해 분리한다. 이전 분석 SQLite의 `producer=storage`는 서버 식별과 전체 버킷 합계가 이미 누락되어 있으므로 새 계산에서 생산자 미상으로 제외한다. 원본 수집 DB·반출 자료를 다시 가져오거나 새 패키지를 생성해야 복구할 수 있으며, 원본과 기존 분석 파일을 자동 변경하지 않는다.

장비 컬렉션은 실제 저장 필드 `itemInstanceId`와 `powerScore`를 읽는다. 전투력 값이 없는 자료는 기록된 `equipmentLevel`을 사용하며, 구 형식의 `itemId`/`id`와 `power`/`level`도 지원한다. ANALYTICS에서는 장비 인스턴스 ID에도 기존 참조 HMAC을 적용한다. 이 값은 정렬·수치 범위 검색·전체 CSV에 동일하게 사용되며, 값이 없으면 미상으로 남긴다. 이미 생성된 분석 SQLite에는 누락된 필드가 자동 복구되지 않으므로 원본 계정 반출 자료를 다시 가져오거나 새 패키지를 생성해야 한다.

경제 잔액 검산은 **같은 scope·거래·재화**의 `opening + inflow - outflow = closing`을 검사한다. 자원별 `identity_ok`는 이 거래별 결과를 요약하며, 확인된 불일치가 하나라도 있으면 false, 선택 거래 전체의 gross·양끝 잔액을 검증할 수 있으면 true, 나머지는 미상이다. 여러 거래나 계정의 입출금 합계를 마지막 거래의 잔액과 비교하지 않는다. 자원 행의 `opening`/`closing`은 선택 거래가 하나일 때만 그 거래의 값을 표시하고, 여러 거래이면 미상으로 두어 전체 보유량으로 오인하지 않게 한다. gross/net 합계·NET_ONLY 구분·기간 필터와 거래별 검산 상세는 유지한다.

같은 거래의 gross 항목이 다른 순서나 배치로 들어와도, 뒤늦게 관측된 `opening`/`closing`은 아직 비어 있는 잔액만 보완한다. 이미 확인한 값과 0은 유지하며 관측되지 않은 잔액을 추측하지 않는다. 이전 분석 SQLite에서 이 잔액이 누락된 경우에는 원본 반출 자료를 다시 가져오거나 패키지를 재생성해야 복구된다. 기존 분석 파일과 수집 원본은 자동 변경하지 않는다.

동일 `scope + transaction_id + resource_id`로 명시적으로 연결된 원장과 gross 상세는 하나의 거래다. 원장이 먼저·중간·나중에 도착해도 원장의 확정 `net`과 알려진 잔액을 우선하며, 상세 legs의 순변화를 원장에 다시 더하지 않는다. 상세가 일부만 관측되어도 원장 net은 유지하고 기존 잔액 검산으로 불일치를 드러낸다. ID가 다른 기록을 시각·금액만으로 연결하지 않는다. 이 수정 전에 중복 집계된 분석 SQLite도 원본 자료를 다시 가져오거나 패키지를 재생성해야 복구된다.

시장 이전의 양쪽 관측은 `scope + transfer_id + resource_id`로 연결하고 이전 결과에도 `resource_id`를 표시한다. 서로 다른 월드·환경·재화에 있는 같은 ID의 BUY/SELL을 한 거래로 합치거나 다른 재화의 수수료를 더하지 않는다. BUY는 OUT, SELL은 IN, FEE는 OUT인 비음수 상세만 검산하며, 한쪽이 없거나 방향·금액을 해석할 수 없으면 UNKNOWN으로 남긴다. 양쪽이 있어도 실제 `inflow - outflow = -fee`를 만족해야 CHECKED이며, 다르면 MISMATCH와 `CONSERVATION_MISMATCH`를 표시하고 mint/burn은 미상으로 둔다. FEE가 별도 OUT 항목이면 실제 유출에 이미 포함되므로, BUY OUT 100·SELL IN 95·FEE OUT 5는 순유출 10이며 수수료 5만 소각된 정상 이전으로 표시하지 않는다. 거래별 잔액 검산과 기록된 gross/net 수치는 바꾸지 않는다.

분석 ZIP에는 HTML이 참조하는 `analysis.js`와 데모 버튼의 `analytics_demo.py`도 포함한다. 패키지 파일 허용 목록은 실제 배포 파일 목록과 일치시키며 임의 파일 허용으로 넓히지 않는다. 데모는 계속 `SYNTHETIC_TEST_ONLY`로 표시한다.

새로 생성하는 분석 자료의 `package_id`는 **최종 논리 데이터 지문 + schema/adapter/metric 버전 + 반출 profile/식별 정책 + 고정된 분석 기준시각**으로 구분한다. 파일명이나 수용 건수만 같은 서로 다른 자료에 같은 ID를 부여하지 않는다. 모든 가져오기 품질 집계를 기록한 다음 지문을 저장하므로 `logical_fingerprint`는 완성된 DB와 일치한다. 같은 자료와 분석 조건을 다른 파일명으로 재생성해도 ID는 유지되며, 실제 반출 작업의 `export_id`와는 별개다. 기존 분석 파일의 ID·지문은 자동 변경하지 않으므로 이 수정 전 자료의 정확한 식별 정보가 필요하면 원본에서 재생성한다.

전체 반출은 일관된 수집 DB 복사본의 문서를 하나씩 읽어 기존 importer로 전달한다. 변환 전에 모든 원천 문서를 Python 목록으로 한꺼번에 적재하지 않으며, 범위를 잘라 메모리를 줄이지도 않는다. 패키지 파일 해시는 파일을 나누어 읽어 계산하고, ZIP 본문 검증과 SQLite 추출도 한 번에 최대 1MiB씩 읽는다. 파일 전체 크기만큼 Python 바이트 배열을 만들지 않으며, 기존 파일 목록·길이·SHA-256·압축 해제 총량 2GiB 제한과 검증 후 파일 교체는 유지한다. 이는 파일 본문 처리의 전체 적재를 제거한 것으로, 모든 가져오기·조회·메타데이터의 메모리 상한이나 2GiB 전체 반출 성능을 검증했다는 뜻은 아니다.

기본 `ANALYTICS` 가져오기·반출은 SQLite에 쓰기 **전에** 사건 카탈로그와 문서 종류별 허용 필드로 원천 기록을 재구성한다. `raw_records`에도 원문 ProfileCode·닉네임·계정 `domains` 전체를 복사하지 않는다. 사용자 키는 기존 scope별 HMAC을 유지하고, 사건·실행·거래·대원·스냅샷 참조는 같은 키와 별도 `reference-v1` namespace로 변환하여 기록 간 연결을 유지한다. metadata의 `identity_policy_version=HMAC_SCOPE_V1`으로 구분한다. 원본 수집 DB와 명시적 `OWNER_INSPECTION` 계정 상세 조회는 그대로 유지하므로 제한된 운영 자료로 취급한다.

계정 반출 `DE_ACCOUNT_EXPORT`는 원문 대신 기존 가명화 키와 별도 `document-content-v1` namespace로 계산한 `source_content_hmac`만 추가 보존한다. 같은 scope·반출 ID라도 대원·장비·탐험 기록 등 본문이 달라지면 정상 재전송으로 생략하지 않고 `DOCUMENT_CONFLICT`로 가져오기를 중단하며 기존 READY 분석 파일을 유지한다. 완전히 같은 본문의 재전송은 계속 중복 제거하고, 새 반출 ID의 변경 자료는 정상 수용한다. 원본·기존 분석 파일을 자동 변경하지 않으며 이 검사에는 원본 자료 재가져오기 또는 패키지 재생성이 필요하다.

**이 수정 전에 생성한 ANALYTICS 파일은 자동 정화되지 않는다.** 기존 파일에도 원문 식별자나 전체 계정 저장 자료가 포함될 수 있으므로 일반 공유 자료로 취급하지 말고, 보관 중인 원본에서 수정된 도구로 다시 생성한다. 기배포 파일의 삭제·회수나 기존 파일 덮어쓰기는 이 코드 수정이 수행하지 않는다.

탐험 입장·종료·정산 기록은 도착 순서가 달라도 같은 실행으로 연결한다. 늦은 입장 기록은 누락된 시작 시각·던전·버전·모드만 보완하며, 이미 확인된 종료 결과나 정산 시각을 초기화하지 않는다. 입장 기록 자체가 없으면 그 정보는 미상으로 유지한다.

사건 공통 필드의 실행·접속·작업 ID와 발생기 순번·빌드·당시 레벨·플레이 모드도 분석 테이블로 전달한다. 성장 기록의 실행 ID와 활동창의 접속 ID는 같은 profile별 변환값으로 연결하며, 수집되지 않은 값은 만들지 않는다. 사건별 발생기 ID가 없을 때만 배치의 발생기 ID를 사용한다.

```text
python tools/msw/liveops/analytics.py doctor
python tools/msw/liveops/analytics.py serve --data <analytics.sqlite>
python tools/msw/liveops/verify_analytics.py --suite core
```

구 NDJSON 반출은 `format=LEGACY_NDJSON`이며 새 분석 패키지가 아니다.

### 원격 분석 패키지 다운로드

기존 수집기의 `/exports/request`, `/exports/status`, `/exports/file/<opaque-id>` 경로를 사용한다. **설정하지 않으면 반출 API는 비활성**이며 기존 ingest·checkpoint·Discord 동작은 유지된다. 별도 서버나 공개 관리자 사이트를 추가하지 않는다.

수집 호스트에 아래 비밀 환경 변수를 설정한 뒤 같은 `collector.py`를 실행한다. 토큰과 가명화 키 파일은 저장소·패키지·공유 폴더 밖에서 관리한다.

| 환경 변수 | 값 |
|---|---|
| `DE_LIVEOPS_EXPORT_TOKEN` | 무작위 32자 이상. **ingest 토큰과 같으면 시작을 거절한다.** |
| `DE_LIVEOPS_EXPORT_WORLD_ID` | 반출을 허용할 월드 ID 하나 |
| `DE_LIVEOPS_EXPORT_ENVIRONMENT` | `MAKER` 또는 `PUBLISHED` 하나 |
| `DE_LIVEOPS_SUBJECT_KEY_FILE` | 기존 가명화 키 파일 경로. 내용은 32자 이상이어야 한다. |
| `DE_LIVEOPS_EXPORT_DIRECTORY` | 반출 사본 전용 폴더. 생략하면 수집 DB 옆 `analytics_exports` |
| `DE_LIVEOPS_EXPORT_PROFILES` | 기본 `ANALYTICS`. 계정 상세 반출을 명시적으로 허용할 때만 `ANALYTICS,OWNER_INSPECTION` |

요청에서 다른 월드·환경·미허용 profile·파일 경로를 지정할 수 없다. 수집 DB당 수집기 프로세스 하나를 운영하며, 반출 작업은 한 번에 하나를 만들고 대기 슬롯 하나만 더 허용한다. 재시작 때 중단된 생성은 실패 처리하고 이미 완성된 파일은 유지한다. 완성 후 한 시간이 지난 **반출 사본과 임시 작업 폴더만** 정리하며 원본 문서·게임 저장소를 삭제하지 않는다. 원본 저장 폴더와 마찬가지로 반출 폴더도 서비스 계정·승인된 운영자만 읽게 한다.

고정 월드·환경·허용 profile을 바꾸고 재시작하면 새 설정으로 처리할 수 없는 과거 대기는 실패 처리한다. 대기 작업도 기한이 지나면 슬롯을 해제한다. 실패 상태를 저장하는 도중 DB가 잠시 끊겨도 해당 작업의 상태 기록을 다음 작업 전에 재시도하며, 성공한 READY 저장의 응답만 유실된 경우에는 검증된 파일을 삭제하지 않는다.

운영자 PC의 비공개 설정 JSON에는 `origin`(경로 없는 HTTPS 원점), `export_token`, `worldId`, `environment`, `profile`을 넣고 `StartAnalytics.cmd --config <설정파일> --output <저장폴더>`를 실행한다. 외부 HTTPS 연결과 인증서는 기존 역방향 프록시에서 제공해야 한다. 이 코드가 HTTPS 호스트를 생성하거나 운영 설정을 자동 변경하지 않는다.

다운로드 중단 후 같은 명령은 저장한 작업 ID로 재개한다. `analytics.fetch.json`과 `.part.identity.json`에는 범위·파일 ID·hash만 보존하고 토큰은 기록하지 않는다. 파일 ID/hash가 다른 임시 파일은 이어 붙이지 않으며, Range 요청을 무시한 전체 응답은 처음부터 쓴다. 자동 redirect는 자격 증명 전송 전에 거절한다. ZIP의 실제 파일 목록과 manifest를 양방향 대조하고 hash·패키지 검증 및 요청한 world_id/environment/export_profile의 정확한 일치까지 확인한 뒤에만 `analytics.zip`을 교체한다. 선택 불일치는 FETCH_SELECTION_MISMATCH로 실패하고 불일치 임시 part/identity/fetch 상태만 지워 다음 수동 실행에서 새 작업을 요청한다. 기존 정상 ZIP·SQLite는 보존한다. 실패한 새 다운로드가 기존 정상 ZIP을 덮어쓰지 않는다.

## 검증

`python tools/msw/tests/resilience/report_transport_contract_regression.py`는 작성된 게임 reporter/캐시 전송을 loopback HTTP `/ingest`와 실제 임시 SQLite collector에 연결한다. collector 503/429, event·window 큐 상한, 휘발 producer 재시작, 영속 collector 재시작과 중복 ACK, DiscordWorker의 가짜429→SENT, event 형식 전체·fingerprint·counter를 확인한다. HTTP 목적지는 해당 테스트의127.0.0.1 포트로만 제한하고 Discord에는 가짜 transport만 주입한다. 게임 native 저장 접근은 횟수까지0을 검사해 내부 pcall이 DB fallback 시도를 숨겨도 실패한다. 보고3개 flag의 OFF/ON은 해당 채널만 중지하며 COUNTERS OFF 때 미전송 heartbeat와 오래된 counter/gauge도 폐기한다. 전체 기능의 C_FLAG_CROSS·Maker·원격 수신 리허설을 이 검사로 대체하지 않는다.

`python tools/msw/liveops/test_collector.py`, `python tools/msw/tests/storage/liveops_durable_regression.py`, `node --test tools/msw/liveops/analysis.test.cjs`. 수집기 테스트는 임시 SQLite·로컬 HTTP·가짜 Discord 응답만 사용하며 실제 메시지를 보내지 않는다. 게시 HTTPS → 실제 Discord 경로는 설정 후 따로 확인해야 한다.

`verify_analytics.py --suite core`에는 `test_analytics_export_regression.py`와 `test_analytics_remote_regression.py`도 포함한다. 누락 ZIP·기존 파일 보존·이어받기·redirect·반출 권한/범위·대기 상한·실패/재시작·만료 사본 정리와 실제 collector→fetch 연결을 임시 SQLite·loopback HTTP로 검증한다. 이 결과는 운영 HTTPS·실제 비밀키 설정·대용량 처리 성능 검증을 대신하지 않는다.

`test_analytics_viewer_regression.py`도 같은 핵심 검사에 포함한다. 실제 파일 업로드·가져오기·조회 HTTP와 `app.js` 이벤트 처리를 연결해 NDJSON·pretty JSON/배열, 불량 입력의 기존 자료 보존, 135행 전체 페이지 탐색, 필터·파일 전환과 늦은 응답을 검사한다. DOM은 Node 시험 포트이며 실제 브라우저 렌더링 검증은 아니다.

`test_analytics_viewer_session_regression.py`는 새 `app.js` 실행 컨텍스트와 실제 로컬 HTTP를 연결해 최초 인증·URL 정리·새로고침 후 조회/보고서·새 실행 인증값 우선·인증 없는 별도 탭/만료값 거절·저장소 비활성 시 최초 진입을 검사한다. 같은 핵심 검사에 포함하며 DOM·탭 저장소는 명시적인 Node 시험 포트다.

`test_analytics_population_regression.py`와 `test_analytics_storage_metrics_regression.py`는 실제 가져오기·SQLite·지표 계산으로 반복 대원 성장/행동의 인원 중복, 기간·XP 합계 보존, 여러 서버/월드의 누적 요청 분리, 세대 변경·역전·불완전 표본을 검사한다. 합성 사건·진단 표본과 임시 DB만 사용하며 운영 계정·실제 플랫폼 과금 검증은 아니다.

`test_analytics_journey_windows_regression.py`는 같은 가져오기 경계에서 사용자별 활동창 합집합·여러 사용자 합산·식별자 없는 관측 분리, 접속 중복·사용자 필터, 신규 여정의 미완료 관측창·정확한 만료·기간 조건을 검사한다. 신규 여정은 식별자가 없는 사건을 하나의 사용자로 합치지 않으며, 원본 사건을 보존한 채 선택 기간의 미식별 사건 수를 `unattributed_events`와 `unknown_count`, `FUNNEL_SUBJECT_UNKNOWN` 경고로 표시한다. 개요의 신규 사용자 수는 첫 단계의 확인된 고유 사용자 수와 같고, 같은 사용자의 생성 사건이 반복돼도 인원을 늘리지 않는다. 미식별 건수는 사용자 수 추정치가 아니라 사건 수다. 기존 핵심 검사에 포함하며 합성 사건과 임시 DB만 사용한다.

`test_analytics_economy_order_regression.py`는 실제 가져오기·SQLite·경제 조회를 연결해 gross 항목의 순서/배치가 달라도 잔액과 불일치 검산이 보존되는지 확인한다. 정상 순서·미상 잔액·재전송 중복 방지와 두 반출 profile을 포함하며 같은 핵심 검사에 등록한다.

`test_analytics_economy_journal_regression.py`는 같은 거래의 원장·상세 도착 순열, 확정 net/잔액 우선순위, 상세 일부 누락, 0·음수 순변화, 재전송과 다른 ID·재화·scope 분리를 검사한다. 두 반출 profile 및 JSON/NDJSON 가져오기를 실제 SQLite 경제 조회까지 연결하며 같은 핵심 검사에 등록한다.

`test_analytics_dataset_identity_regression.py`는 같은 파일명·건수의 다른 자료, 관측 기준시각·profile 차이, 재생성 안정성, 최종 품질 집계를 포함한 지문과 manifest·재개봉 DB·조회·HTML 보고서의 ID 일치를 검사한다. `test_analytics_export_streaming_regression.py`는 원천 문서가 importer 준비 후 순회되는지, 전체 행과 수집 원본이 보존되는지, 순회 중 실패가 이전 정상 ZIP을 덮어쓰지 않는지 검사한다. 파일 해시와 ZIP 읽기의 분할 처리, 길이·해시·마지막 조각 변조 거절, 추출 중단 시 기존 파일 보존과 정상 재시도도 검사한다. 두 파일은 같은 핵심 검사에 포함하며 합성 문서·임시 SQLite·ZIP만 사용한다.

문의 알림은 `DE_SUPPORT_DISCORD_PRIVATE_V1/config`의 `webhook`으로 Discord **알림 채널**에 계속 전송합니다. 전체 진단 기록은 Discord로 보내지 않습니다. 첨부에 동의한 noticeVersion=7 저장 문의의 통합 기록은 `SupportInquiryArchiveStorageLogic`이 접수 당시 자료만 고정한 format1 본문으로 LiveOps HTTPS 수집기에 자동 보관한다. 기존 v7 inline/blob 저장본도 같은 조건으로 재발견하며 v5/v6는 자동 보관 동의로 추정하지 않고 원본 읽기·수동 내보내기를 유지한다. 운영자의 명시적 수동 내보내기도 계속 제공한다. 운영 문의함의 수동 **이 문의 로그 다운로드**도 기존 `DE_LIVEOPS_TRANSPORT_PRIVATE_V1/config`의 HTTPS 원점과 ingest token으로 `/ingest`에 `DE_SUPPORT_CASE_EXPORT`를 보내며, 수집기는 분석 문서와 분리된 `support.sqlite`에 원자 저장합니다.

수집 호스트에는 ingest·분석 다운로드 토큰과 다른 `DE_SUPPORT_DOWNLOAD_TOKEN`(무작위 32자 이상)을 설정합니다. 운영자 PC의 `%LOCALAPPDATA%\DungeonExplorers\LiveOps\support-remote.json`에는 `origin`, `support_download_token`, `worldId`, `environment`만 넣습니다. `tools/msw/liveops/StartSupportExports.cmd`를 실행하면 아직 받지 않은 문의를 `SupportExports/MAKER|PUBLISHED/`의 원본 JSON과 오프라인 HTML로 저장합니다. 커서는 `SupportExports/.oracle-fetch.json`에 남지만 토큰은 기록하지 않습니다. 서버의 정확한 길이·SHA-256과 JSON 스키마를 확인한 뒤에만 커서를 전진합니다.

커서는 원점·월드·환경뿐 아니라 `support.sqlite`에 영속 저장된 저장소 식별자(`storeId`)에도 연결됩니다. 같은 DB를 다시 열 때는 이어서 받지만, 같은 주소의 새 DB로 교체되었거나 기존 커서에 저장소 식별자가 없으면 처음부터 목록을 다시 확인합니다. 기존 원본 JSON·HTML은 삭제하지 않습니다. 다운로드 도구 갱신 시 수집기도 함께 갱신해야 하며, 서버의 저장소 식별자가 없거나 잘못되었거나 다운로드 도중 저장소가 바뀌면 성공으로 처리하지 않고 중단합니다. 이 보호는 새 DB 교체를 대상으로 하며, 동일한 `storeId`를 유지한 과거 DB 백업으로의 롤백 감지를 보장하지 않습니다.

지원 자료 다운로드 회귀는 프로젝트 루트에서 `python -B -m unittest discover -s tools/msw/liveops/tests -p test_support_remote_regression.py -v`로 실행합니다. 임시 SQLite와 로컬 HTTP 서버를 사용하며, 실제 운영 호스트나 사용자 자료를 변경하지 않습니다.

기존 `support_case_receiver.py`와 Discord 로그 채널 수신기는 과거 `DE_SUPPORT_EXPORT_V1` 메시지 복구용으로만 남습니다. 신규 내보내기에는 Discord 봇, Message Content Intent, `exportWebhook`, `DE_DISCORD_EXPORT_WEBHOOK_URL`이 필요하지 않습니다.

## 폴더와 실행 진입점

| 위치 | 역할 |
|---|---|
| 루트 StartAnalytics.cmd | 최신 분석 자료 다운로드·검증 후 분석 화면 실행 |
| tools/msw/liveops/StartSupportExports.cmd | 개발자용 문의 자료 일괄 다운로드 실행 |
| tools/msw/liveops/ | 분석·수집·문의 도구 코드, HTML·JS·CSS, 설치 스크립트 |
| tools/msw/liveops/data/ | 분석 화면에서 연 로컬 DB |
| tools/msw/liveops/tests/ | 분석·수집·원격 다운로드 검사 |
| tools/msw/tests/storage/ · tooling/ | 프로젝트 공통 문의 HTML·조립·타임라인 회귀 검사 |
| SupportExports/ | 내려받은 문의 JSON·HTML과 수신 상태 |
| %LOCALAPPDATA%/DungeonExplorers/LiveOps/ | PC별 연결 설정 |

문의 전용 파일 support_case_html.py, support_case_review.py, support_case_receiver.py, support_case_download.html/js, support_case_timeline.js도 이 폴더에 모여 있습니다. 수동 변환은 프로젝트 루트에서 python tools/msw/liveops/support_case_html.py <파일>로 실행합니다. 구형 Discord 수신기는 복구 용도이며 현재 문의 다운로드는 support_remote.py를 사용합니다.

## 더블클릭 실행

루트에는 GameCatalog.cmd, StartAnalytics.cmd, CopyConnectionToken.cmd를 둡니다. 개발자용 일괄 문의 실행기는 tools/msw/liveops/StartSupportExports.cmd입니다. 분석·일괄 문의 도구는 launch.py를 사용합니다. 최초 실행은 수집 서버 주소·월드 ID·환경·다운로드 전용 토큰을 입력받아 사용자 LocalAppData/DungeonExplorers/LiveOps의 analytics-remote.json 또는 support-remote.json에 저장합니다. 기존 문의 설정은 그대로 사용합니다. 토큰 입력은 숨김이며 게임 저장소에 저장하지 않습니다.

StartAnalytics.cmd는 최신 패키지를 내려받아 검증·DB 추출 후 해당 자료로 화면을 엽니다. 기본 저장 위치는 tools/msw/liveops/data/downloads/의 서버·월드·환경·프로필별 하위 폴더입니다. 실패하면 기존 DB를 유지하고 기존 자료를 열지 선택받습니다. 화면 위에 다운로드 시각과 기존 자료 여부를 표시합니다. tools/msw/liveops/StartSupportExports.cmd는 문의를 증분 다운로드하고 SupportExports 폴더를 엽니다. 실패하면 성공으로 표시하지 않으며 기존 폴더 열기를 선택할 수 있습니다.

공통 옵션: --config <설정파일>, --output <저장폴더>, --offline(기존 자료만 열기), --no-open(자동 창 열기 생략). 분석 추가 옵션은 --port입니다. 예: StartAnalytics.cmd --offline. 기존 단독 자료 열기는 python tools/msw/liveops/analytics.py serve --data <DB>를 사용합니다. ZIP 안에 포함된 StartAnalytics.cmd는 그 패키지 전용 오프라인 실행기로 유지합니다.

통합 실행 회귀: python -X utf8 -B -m unittest discover -s tools/msw/liveops/tests -p test_launcher_regression.py. 다운로드→검증→열기 순서, 실패 시 기존 자료 보존, 환경별 캐시 분리, 최초 설정 재사용, 화면의 이전 자료 안내를 검사합니다.

### 선택 문의의 브라우저 다운로드

문의 선택 → **이 문의 로그 다운로드** → 주소 복사 → 일반 브라우저에 붙여넣기 → HTML 보고서 또는 원본 JSON 다운로드. 다른 PC에도 프로젝트·Python·CMD·장기 토큰이 필요하지 않습니다. 링크는 발급 후 5분간 해당 문의 한 건만 허용합니다. 만료되면 게임에서 다시 요청합니다. 링크를 가진 사람은 자료를 받을 수 있으므로 공유하지 않습니다. 브라우저 자동 열기는 지원하지 않습니다.

서버는 /ingest ACK 이후 ingest 인증을 사용한 /support/exports/link에서 export ID·ticket ID·world·environment를 대조합니다. support_download.py는 export ID·SHA-256·만료 시각에 HMAC을 서명합니다. 게임은 HTTP 대기 후 운영 권한을 재확인한 뒤 링크만 전달합니다. 브라우저는 /support/download#<단기토큰>을 열고 fragment를 주소에서 제거한 뒤 /support/download/file에 토큰을 헤더로 보냅니다. 장기 토큰은 클라이언트에 전달하지 않습니다. 링크는 5분간 재사용 가능하며 개별 폐기는 없고 ingest 키 교체 시 기존 링크가 무효화됩니다.

배포 파일: collector.py, support_download.py, support_case_html.py, support_case_review.py, support_case_timeline.js를 같은 폴더에 둡니다. 기존 수집기 의존 파일도 유지합니다. 역방향 프록시는 /support/download GET과 /support/download/file·/support/exports/link POST를 수집기로 전달해야 합니다. 기존 DB 스키마와 비밀 설정을 유지하며 수집기를 배포한 뒤 게임 변경을 반영합니다.

tools/msw/liveops/StartSupportExports.cmd는 Oracle에 자동 또는 수동으로 보관된 자료를 일괄 다운로드하는 선택 도구입니다. PC 도구가 MSW 문의 접수 목록 전체를 직접 반출하는 것은 아닙니다.


### 다운로드 무결성과 일일 SQLite 백업

분석·문의 원격 설정은 UTF-8 BOM을 포함한 JSON도 읽는다. 현재 게임의 복사 입력칸은 다운로드 주소이며 일반 브라우저 주소창에 붙여넣는다. `support_case_download.html`의 JSON 조각 조립은 구형/오프라인 복구용이다. 자동 export ID는 support-auto-v1- 전용 이름공간으로 최대 256자이며 수동 ID는 기존 80자 제한을 유지한다. collector는 파일 반환 시 실제 보관 바이트의 길이·SHA-256을 다시 확인하고 불일치는 성공 파일로 제공하거나 행을 변경하지 않는다. 인증·범위·충돌·커서 원자성 보호는 유지한다.

`backup.py`는 운영 SQLite를 mode=ro로 열어 online backup을 비공개 임시 사본으로 만들고 사본만 checkpoint·journal 정리·quick_check한다. gzip을 닫은 뒤 전체 압축 해제의 CRC·길이·SHA-256을 확인하고 기존 이름을 덮어쓰지 않는 원자 게시를 수행한다. 실패 시 운영 원본과 기존 백업을 보존하며 자동 pruning은 하지 않는다. 배포된 최소 systemd drop-in은 SQLite WAL sidecar 접근에 필요한 디렉터리만 쓰기 허용하고 두 운영 DB 경로는 읽기 전용으로 유지한다. 기존 사용자·그룹·실행 명령·타이머·하드닝을 유지한다.

부모의 실제 호스트 배포 검증에서 두 새 gzip 복원 quick_check와 기존 원본 표본·모든 이전 백업 보존, collector.py 단독 배포 후 서비스 활성 및 DB·스키마·비밀 유지가 확인됐다. 실제 Maker 자동 문의 한 건(5,258바이트, clientTimeline 4행, serverResponses 16행, 본문 SHA-256 일치)은 support_remote.py의 HTTPS 검증 다운로드 후 HTML로 저장됐다. 게시 분석 HTTPS 다운로드·추출 SQLite도 통과했다. 부모 Maker 빌드는 Error 0·기존 Warning 102이며 기존 문의의 MSW STORED·고정 본문·retry=false 및 Navigate 작성 화면의 네이티브 가시성도 확인됐다. 12,411ms 읽기/본문 재구성 probe는 새 제출·전송 지연 측정이 아니다. 실제 동시 게임 진행은 외부 콘텐츠 검증 오류·동시 Maker 세션으로 BLOCKED_EXTERNAL이며 [문의 운영 문서](../../../Docs/Operations/Support_Inquiries.md)의 현재 확인 범위와 한계를 따른다. 월드는 게시하지 않았다.
