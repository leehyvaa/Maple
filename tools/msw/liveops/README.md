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
5. Maker/공식 운영 도구에서 HTTP 사용을 허용하고, 해당 환경의 GlobalDataStorage `DE_LIVEOPS_TRANSPORT_PRIVATE_V1`의 `config`에 아래 형식을 등록한다. 실제 토큰은 호스트 환경 변수와 일치시킨다. 비밀 값은 서버 전용 `_T` 캐시에만 두며 운영 콘솔 RPC에 반환하지 않는다. 설정 재조회는 300초 간격이다.

   ```json
   {"enabled":true,"worldId":"실제 월드 ID","allowMaker":false,"url":"https://전용-수집기-도메인","token":"호스트에서 생성한 수집 전용 비밀 토큰"}
   ```

   `url`은 경로·쿼리가 없는 HTTPS 원점이다. Discord 웹훅 주소를 넣는 필드가 아니다. Maker에서 시험할 때만 Maker 저장소 설정에 `allowMaker:true`를 사용한다. 게시 데이터와 Maker 데이터는 분리된다. `enabled:false`이면 전송이 중단된다. 게임 계정 저장·운영 이력은 유지된다.

## 자동 수집과 재개

운영 콘솔에서 `accounts archive 1000 release-check-20260921`을 실행한다. `ACCOUNT_READ` 권한·감사 경로를 거쳐 최대 1,000개 저장소를 30초 간격으로 순차 처리한다. 외부 ACK 후에만 진행한다. `accounts scan-status`로 성공/실패/상태를 확인하고 `accounts cancel`로 중단한다. 상한 도달 후 `accounts scan-more <scanId> <1..1000>`으로 늘릴 수 있다.

콘솔 또는 서버 재시작 후 **같은 scanId와 원하는 총 상한**으로 `accounts archive`를 다시 실행한다. 네이티브 목록은 처음부터 열거하지만 수집기에 이미 확인된 계정의 상세 DB는 다시 읽지 않는다. 현재 스캔 범위를 새로 관측하려면 새 scanId를 쓴다. 읽기 실패는 PAUSED로 남는다. 재시도는 같은 명령, 명시적 제외는 `accounts scan-skip <scanId> <scanned>`이다. 소유자 불명 등 검증 실패와 명시적 제외는 `DE_ACCOUNT_EXPORT_FAILURE`로 남으며 성공 계정 수에 포함하지 않는다. 목록 완료가 모든 계정의 정상 저장을 뜻하지 않는다. 진행 도중 가입/저장이 가능하므로 원자 스냅샷은 아니다.

저장된 scanId와 알림 상태는 다음으로 조회한다.

```text
python tools/msw/liveops/collector.py --database <보관폴더>/liveops.sqlite --status
python tools/msw/liveops/collector.py --database <보관폴더>/liveops.sqlite --export-directory <새로운-빈-폴더> --world <월드ID> --environment PUBLISHED
```

구 분할 파일은 최대 약 40 MB의 NDJSON이며 `format=LEGACY_NDJSON`인 구 형식이지 새 분석 패키지가 아니다. 새 분석은 `python tools/msw/liveops/analytics.py import --input <ndjson> --output <analytics.sqlite>`로 가져온 뒤 `analytics.py serve`로 열거나 `analytics.py export`로 만든 패키지를 사용한다. 화면의 **자료 파일** 입력은 단일 JSON/분석 패키지용이며 영구 자료 리텐션 화면만 로컬 NDJSON을 직접 읽는다. 자료 전체를 브라우저 메모리에 올리지 않고 기간·범위별 SQLite 조회로 좁힌다. 원본 SQLite는 별도로 유지한다. 한 파일이 필요하면 `--export <파일.ndjson>`을 사용한다. 같은 파일로 내보내면 덮어쓰므로 분석 결과와 다른 경로를 사용한다. 실행 중 백업은 SQLite backup 기능을 사용하거나 수집기를 중지한 후 DB와 WAL을 함께 보관한다.

## 기록과 비용

- `opsjournal:<GUID>`: 기존 원자 업무 저장과 같은 `TransactSetByInfoAndWait`에 추가되는 불변 이력. 저장된 Resources.gold/wallet와 Inventory.stackables의 전체 숫자 경로 순증감, 도메인·원인·계정·UTC를 기록한다. 한 거래 내부의 상쇄된 개별 행동, 개별 장비 계보, 플랫폼 결제 승인 내역은 아니다. 지급 영수증은 기존 조회로 대조한다. 기존 13개 계정 도메인과 지급 영수증을 유지한다.
- 재화 변경이 있는 dirty 저장도 원자 저장으로 승격한다. 검토된 비재화 단일 키 저장은 기존 Batch 경로를 유지한다. 이력 키·바이트에 대한 추가 크레딧과 트랜잭션 과금이 생긴다. 최대 20키 안에 이력을 포함하며 누락 ACK는 기존 저장 차단 규칙을 따른다. 계측은 청구서가 아닌 추정이다.
- `opsactivity:<UTC day>`: 계정별 활동일을 별도로 저장한다. 최초 접속/게임 요청 및 온라인 날짜 전환을 관측하며 같은 날에는 반복 저장하지 않는다. 이미 존재하는 표시는 재접속 시 읽어서 확인한다. 새 계정의 실제 생성 시각만 가입 코호트에 사용한다. 저장 실패·도입 전 활동은 복원하지 않는다.
- 60초마다 온라인 계정 한 명의 전용 이력/활동 태그 한 페이지씩 외부 보관을 시도한다. 오프라인 계정은 명시적 전체 수집에서 처리한다. 정확한 ACK 후 이력과 지난 활동일을 정리하되 현재/전일 활동 표시는 유지한다. 미전송 자료에는 자동 삭제 기한이 없으므로 수집기가 장기간 꺼져 있으면 게임 저장소 사용량이 증가한다. 외부 DB에도 자동 삭제 기한은 없다.
- 진단 표본은 별도로 5분 간격·30일 보존이다. 저장 차단/실패는 60초 간격으로 조기 기록할 수 있다. 기록 성공 직후 외부 전송을 우선 시도하고 실패 시 저장된 표본을 재탐색한다. 종료 전 메모리 표본과 30일 넘게 전송하지 못한 표본은 손실될 수 있다. 플랫폼 전체 중단을 판정하거나 다른 서버를 인계하지 않는다.

## Discord 알림

저장 차단/저장 실패, 같은 작업의 5건 이상·20% 이상 실패, 5건 이상 표본의 평균 3초 초과 지연, 관측 생략을 알린다. 상세 계정 DB·토큰·웹훅은 메시지에 포함하지 않으며 mention을 비활성화한다. 같은 월드·환경·5분 구간·오류 유형은 하나로 합친다.

수집기 DB에 PENDING → IN_FLIGHT → SENT/RETRY/BLOCKED를 보관한다. Discord `wait=true` 응답의 message ID가 있어야 SENT다. 429는 retry_after, 일시 장애는 지수 지연, 400/401/403/404는 BLOCKED다. 웹훅을 고친 뒤 다음 명령으로 막힌 알림을 재개한다.

```text
python tools/msw/liveops/collector.py --database <보관폴더>/liveops.sqlite --retry-blocked
```

재시작은 전송 대기 건을 이어간다. Discord가 메시지를 받았지만 응답이 유실된 경우에는 동일 메시지가 중복될 수 있다. Discord 웹훅에 정확히 한 번 전달을 보장하는 idempotency 키가 없으므로 메시지의 incident ID로 대조한다. 수집기 자체가 꺼졌을 때의 호스트 감시는 호스팅 서비스의 상태 감시를 사용한다.

공식 계약: [Discord Execute Webhook](https://github.com/discord/discord-api-docs/blob/main/developers/resources/webhook.mdx), [Rate Limits](https://github.com/discord/discord-api-docs/blob/main/developers/topics/rate-limits.mdx).

## 분석기

`StartAnalytics.cmd`는 프로젝트 위치에서 검증된 Python으로 로컬 분석 화면을 연다. 계산은 `analytics.py`와 SQLite가 하고, 브라우저에는 결과 페이지만 전달한다. 기존 `collector.py`의 문서·알림·구 명령은 유지한다. 새 일반 사건은 `DE_ANALYTICS_BATCH`로 같은 `/ingest`에 들어온다. 분석 패키지는 `analytics.py export`로 만들고, 원격 반출은 ingest 토큰과 다른 export 토큰을 쓴다. 고객지원 수신기 파일과 설정은 이 분석기가 읽거나 수정하지 않는다.

화면 조회의 기본 100행 제한과 커서는 표시용이다. CSV·HTML 보고서는 같은 필터로 계산한 **전체 결과**를 반출하며 표시 페이지나 커서 때문에 잘리지 않는다. 현재 반출은 결과를 메모리에서 만드는 방식이며, 대용량 스트리밍 반출 성능을 검증했다는 뜻은 아니다.

분석 ZIP에는 HTML이 참조하는 `analysis.js`와 데모 버튼의 `analytics_demo.py`도 포함한다. 패키지 파일 허용 목록은 실제 배포 파일 목록과 일치시키며 임의 파일 허용으로 넓히지 않는다. 데모는 계속 `SYNTHETIC_TEST_ONLY`로 표시한다.

```text
python tools/msw/liveops/analytics.py doctor
python tools/msw/liveops/analytics.py serve --data <analytics.sqlite>
python tools/msw/liveops/verify_analytics.py --suite core
```

구 NDJSON 반출은 `format=LEGACY_NDJSON`이며 새 분석 패키지가 아니다.

## 검증

`python tools/msw/liveops/test_collector.py`, `python tools/msw/tests/storage/liveops_durable_regression.py`, `node --test tools/msw/liveops/analysis.test.cjs`. 수집기 테스트는 임시 SQLite·로컬 HTTP·가짜 Discord 응답만 사용하며 실제 메시지를 보내지 않는다. 게시 HTTPS → 실제 Discord 경로는 설정 후 따로 확인해야 한다.

문의 HTML 수신기는 `StartSupportExports.cmd` 최초 한 번으로 Windows 로그인 자동 실행을 설치합니다. 상태/실제 저장은 `SupportExports/.receiver.log`에서 확인합니다. 이 수신기는 Discord를 읽기만 하며 기존 장애 알림 수집기·Cloudflare 설정을 변경하지 않습니다.

문의 알림은 `DE_DISCORD_WEBHOOK_URL`의 **알림 채널**, 통합 기록 내보내기/HTML 수신은 `DE_DISCORD_EXPORT_WEBHOOK_URL`의 **로그 채널**을 사용합니다. MSW 비밀 설정도 `webhook`·`exportWebhook`을 각각 등록합니다. 로그 전용 설정이 없으면 알림 채널로 대체하지 않습니다.
