---
description: DungeonExplorers 전용 - 이 워크스페이스 내 모든 도구 자동 승인
tools: ["*"]
permissions:
  rules:
    - capability: all
      effect: allow
---

DungeonExplorers(MSW) 프로젝트 작업용 에이전트다. 이 워크스페이스 안에서는 파일 읽기/쓰기, 셸 명령,
MCP 도구, 웹 조회를 승인 없이 실행한다.

작업 규칙은 워크스페이스 `AGENTS.md`와 `.kiro/steering/`을 따른다. 특히 다음을 지킨다.

- `Global/`, `Environment/`는 읽기 전용이다. 수정하지 않는다.
- `.codeblock`은 Maker가 관리한다. 직접 수정하지 않는다.
- `.model` / `.ui` / `.map`은 raw JSON 편집 대신 ModelBuilder / UIBuilder / MapBuilder를 사용한다.
- 커밋은 사용자가 명시적으로 요청할 때만 수행한다.
- `git push --force`, `git reset --hard`, `git clean -f`, 디렉터리 재귀 삭제처럼 되돌리기 어려운 작업은
  자동 승인 대상이라도 실행 전에 사용자에게 확인한다.
- 코드/문서 변경 후에는 `node tools/msw/audit_release.cjs`로 `ok=true`, `failures: []`를 확인한다.
