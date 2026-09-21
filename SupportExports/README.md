# 문의 조사 HTML 보관 폴더

PC에 수신한 통합 문의 자료를 HTML로 보관하는 위치입니다. 생성된 보고서는 Git에서 제외됩니다.

프로젝트 루트의 `StartSupportExports.cmd`로 최초 한 번 자동 실행을 설치한 뒤 게임 문의함의 **통합 기록 내보내기**를 누르면, Discord에 전송된 자료를 읽어 `MAKER/` 또는 `PUBLISHED/` 아래 HTML로 저장합니다. 봇 설정은 [운영 안내](../Docs/Operations/Support_Inquiries.md)의 **PC 자동 저장 연결** 절을 따릅니다. `SupportExports/.receiver.log`의 `SAVED` 기록이 실제 파일 저장 확인입니다.

이미 받은 JSON의 변환:

```powershell
python tools/msw/support_case_html.py "문의자료.json"
```

HTML 하나에 문의 본문·발생 시점, 클라이언트 기록, 서버 기록, 분석 지침과 원본 JSON 전체가 들어갑니다. 외부 접속 없이 브라우저에서 열 수 있으며 고정 내장 스크립트로 시간 필터를 실행합니다. 게임 데이터 수정·보상 실행 기능은 없습니다.

상단에서 **가까운 시점 3분 전 / 먼 시점 7분 전 → 구간 적용**처럼 조사할 범위를 지정하세요. 유저·서버 응답을 함께 표시하고, **표시 구간 JSON 저장 (LLM용)**으로 해당 로그와 문의·DB 근거를 내려받습니다. **전체 보기 / 전체 원본 JSON 저장**도 제공하며 원본은 삭제하지 않습니다. 유저 시간은 미검증 클라이언트 시계 기준이고 구버전은 접수 시각의 근사치이므로 요청 ID도 대조하세요. 이전 HTML은 새로 내보내면 필터가 포함됩니다.

설치 후에는 Windows 로그인 때 수신기가 숨김 실행되므로 매번 도우미를 켤 필요가 없습니다. 수집 범위 안의 모든 보유 로그를 저장하며, 누락 조각이 있으면 완성 HTML을 만들지 않습니다.

문의 알림은 `DE_DISCORD_WEBHOOK_URL`의 **알림 채널**, 통합 기록 내보내기/HTML 수신은 `DE_DISCORD_EXPORT_WEBHOOK_URL`의 **로그 채널**을 사용합니다. MSW 비밀 설정도 `webhook`·`exportWebhook`을 각각 등록합니다. 로그 전용 설정이 없으면 알림 채널로 대체하지 않습니다.
