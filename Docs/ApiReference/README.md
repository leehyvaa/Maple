# MapleStory Worlds API Reference — Local Agent Mirror

공식 한국어 API Reference의 578개 탭을 로컬에 보존한 에이전트용 미러입니다. 각 심볼 파일에는 빠른 사실, 안정적인 멤버 앵커, 그리고 링크/자산만 로컬화한 원문 전체가 있습니다. 원본 문자열은 `_source/`의 API JSON·content·info 3종에서 확인할 수 있습니다.

캡처 시각: `2026-07-09T20:44:47.823Z`. 정확한 심볼·개념 검색은 `_meta/symbols.jsonl`, 메서드·프로퍼티·로그 ID 검색은 `_meta/members.jsonl`에서 시작한 뒤 `page`/`anchor` 대상 하나만 엽니다.

## 에이전트 탐색 순서

1. [TASK_MAP.md](TASK_MAP.md)에서 질문 유형에 맞는 인덱스를 고릅니다.
2. 한 개의 심볼 또는 멤버 앵커만 엽니다.
3. 구현 세부사항은 같은 파일의 `OFFICIAL_CONTENT_START` 구간을 확인합니다.
4. 공식 사이트는 캡처 이후 변경 확인이 필요할 때만 사용합니다.

## 범위와 검증

- 문서: 578/578
- 원본 3종: API JSON 578, content 578, info 578
- HTML 표: 5257/5257
- 추출 멤버 행: 6087
- 로컬 자산 매니페스트: 25

세부 수치는 [`_meta/coverage.json`](_meta/coverage.json), 전체 페이지 목록은 [`_meta/manifest.jsonl`](_meta/manifest.jsonl)에 있습니다. 이 폴더에는 별도의 `AGENTS.md`를 두지 않습니다.
