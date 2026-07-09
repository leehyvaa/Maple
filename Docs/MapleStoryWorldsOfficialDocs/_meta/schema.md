# 요약 스키마

각 문서는 frontmatter와 고정 섹션으로 구성됩니다. 안정 키는 `docs:p{postId}`이며 제목 대신 postId로 변경을 추적합니다.

- `summary_method: automated-technical-digest`: 긴 설명은 압축하고 fenced 코드·Markdown 표·blockquote 안내·첨부 링크는 전부 보존
- `visual_review_required`: 원문 이미지 확인 필요 여부
- `source_fingerprint`: 수집 당시 원문 Markdown SHA-256
- 공식 시각은 API epoch를 UTC ISO 문자열로 변환해 저장
