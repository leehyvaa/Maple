# MapleStory Worlds Official Resource Reference

`크리에이터 운영 가이드`와 `May-I 아티클`의 공식 한국어 페이지 54개를 로컬에 보존한 에이전트용 참조 자료입니다. 각 article은 빠른 사실과 변환된 로컬 링크 뒤에 공식 본문 전체를 포함하며, `_source`에는 API JSON과 content 원문을 그대로 보존합니다.

> [!WARNING]
> 공식 CDN 원본 2건이 HTTP 403으로 회수 불가합니다. 로컬 SVG는 경고용 placeholder이며 원본 이미지가 아닙니다.
> 1. `https://mod-file.dn.nexoncdn.co.kr/bbs/17343461169744b6c4ef5917e45c69e9b50f0c8946928.png` — May-I p1246–p1279의 공통 thumbnail 34회.
> 2. `https://mod-stgmverse-file.nexon.com/bbs/17673344208244b097c3e824f4bec99cea51ca314315b.png` — p1193 본문 이미지 1회.
> 원 URL·페이지·문맥은 raw source와 asset manifest에 보존됩니다.

## 탐색 순서

1. [TASK_MAP.md](TASK_MAP.md)에서 질문 유형을 고릅니다.
2. [CATEGORY_INDEX.md](CATEGORY_INDEX.md), [TAG_INDEX.md](TAG_INDEX.md), [TITLE_INDEX.md](TITLE_INDEX.md), [CODE_INDEX.md](CODE_INDEX.md) 중 하나만 엽니다.
3. 관련 article 한 파일의 빠른 사실과 `OFFICIAL_CONTENT_START` 구간을 확인합니다.
4. 기계 검색은 `_meta/pages.jsonl` 또는 `_meta/code_blocks.jsonl`을 사용합니다.

## 캡처 범위

- 캡처: `2026-07-09T22:40:32.951Z`
- pages: 54 (roots 2 + leaves 52)
- logical code blocks: 45
- Markdown tables: 25
- semantic body images: 45
- assets: 66 unique / 99 occurrences
- asset payloads: original PNG 64 + explicit NOT ORIGINAL placeholders 2 (warnings 2)
- links: Resource 18, Docs 28(직접 27 + title 복구 1), API Reference 35, external 60

이 폴더에는 별도 `AGENTS.md`를 두지 않습니다.
