# MapleStoryWorldsOfficialDocs

## 첨부 캐시

본문·색인·원본 URL/해시 manifest는 Git에 유지한다. media/attachments는 %LOCALAPPDATA%/DungeonExplorers/reference-cache/msw-official-docs/에 두고 기존 assets 경로를 junction으로 연결한다. 새 PC에서는 PowerShell로 tools/msw/setup_reference_cache.ps1을 실행한다. 최초 다운로드가 필요할 때만 -DownloadMissing을 추가한다. 도구는 기존 캐시와 로컬 원본을 덮어쓰지 않으며, 다운로드 원본이 manifest 해시와 다르면 중단한다. 게임 실행·배포에 필요한 리소스 폴더가 아니다.

MapleStory Worlds Creator Center의 한국어 Docs 사이드바 전체를 AI 에이전트가 공식 사이트를 다시 열지 않고도 구현에 사용할 수 있도록 보존한 로컬 지식 베이스입니다.

## 에이전트 사용 순서

1. TASK_MAP.md, KEYWORD_INDEX.md, INDEX.md 또는 rg로 관련 p<ID>.md를 찾습니다.
2. 페이지 위쪽 빠른 요약으로 범위를 잡습니다.
3. 같은 파일의 공식 문서 전체 내용 (로컬 보존본)에서 정확한 설명·순서·코드·표·주의사항을 확인합니다.
4. 화면 설정은 로컬 이미지/GIF를, 샘플 파일은 로컬 PSD/ZIP 첨부를 사용합니다.
5. 공식 URL은 문서 갱신 여부 확인에만 사용합니다.

## 로컬 보존 범위

- Docs 노드: 329개
- 공식 본문: 1,633,940자
- 공식 학습 메타데이터: 45,063자
- fenced 레퍼런스 코드: 1161개
- 본문 이미지/GIF: 2,761회, 고유 CDN 파일 2,217개
- 공식 첨부: 20회, 고유 파일 19개
- YouTube 예제: 18회, 영상 ID와 직접 링크 보존
- 로컬 자산: 2,253개, 1449.6 MiB

## 구조

- docs/<section>/p<ID>.md: 빠른 요약 + 로컬화한 공식 전체 내용
- assets/media: PNG/JPG/GIF 및 학습 배지
- assets/attachments: PSD/ZIP 원본 첨부
- _source/pages: content.content 원문 Markdown
- _source/info: content.info 원문
- _source/api: 페이지별 원시 API JSON
- _meta/manifest.jsonl: 페이지 해시·경로·보존 수치
- assets/manifest.jsonl: 자산 URL·로컬 경로·SHA-256·MIME·용량

전체 검색 예: rg -n "DataStorage|TargetUserSync|LocalPlayer|ApplyForce" docs _source/pages

수집 범위는 /ko/docs입니다. 상단 API Reference와 Resources 컬렉션은 포함하지 않습니다.
