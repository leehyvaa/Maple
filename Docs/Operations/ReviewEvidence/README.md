# 선별 검토 근거

과거 작업 보고와 누적 상태의 현재 위치는 [운영 기록 보관소](../../../Archive/Operations/20261008/README.md)다. 이 폴더의 선별 근거와 당시 경로·해시 기록은 유지한다.

최종 보고서·현재 검토 기록이 참조하는 근거와 연결 입력만 보관한다. 실행 코드는 [회귀 테스트](../../../tools/msw/tests/README.md)와 [조사 도구](../../../tools/msw/probes/README.md), 결론·미해결 항목은 [운영 문서](../README.md)에 둔다. 과거 PASS는 현재 버전의 검증 결과가 아니다.

## 보관 기준

- 새 실행의 반복 로그·수정 전후 소스 복사본·전체 해시 목록·중간 diff·일회성 스크립트는 프로젝트 밖 시스템 임시 폴더에 둔다.
- 이 폴더의 새 파일은 기본적으로 Git 제외다. 재현에 꼭 필요한 근거만 개별적으로 보관하고, 날짜·턴·작업자 폴더 전체를 강제로 Git에 추가하지 않는다.
- 실제 도구가 읽는 입력 3개는 [fixtures/review_baselines](../../../tools/msw/fixtures/review_baselines/README.md)로 분리했다. 원문 바이트·해시는 이동 전과 같다.
- 결론·미해결 판정·재개 조건·Maker 미검증 표시는 기존 문서에 유지한다. 반복 PASS마다 보고서를 추가하지 않는다.
- 원본 JSON·로그의 옛 경로·해시는 당시 기록이다. 파일 정리를 이유로 현재 값으로 덮어쓰거나 완료된 검토를 다시 시작하지 않는다.

## 2026-09-23 정리

리뷰 증거 2,346개와 회귀로 대체된 일회성 조사 도구 1개를 제거하고, 고정 입력 3개를 옮겼다. 참조 근거 135개(이 안내 포함), 기존 회귀·운영 도구·미해결 기록은 유지했다. 정리 대상은 커밋 여부와 무관하게 저장소 밖 ZIP에 보관하고 삭제 전 SHA-256을 대조했다.

`lifecycle_start_receipt_eviction_probe_20260913.py`의 기존 5개 입력은 [시설 비용 회귀](../../../tools/msw/tests/lifecycle/lifecycle_start_cost_binding_regression.py)에서 검사한다. 과거 문서의 해당 파일명은 역사적 조사 도구를 뜻하며 현재 실행 명령이 아니다.

게임 코드·데이터·UI 변경 없음. 게임 기획문서 영향 없음. 호스트 도구 경로·보존 상태 검증과 Maker 런타임 검증은 구분한다.

정리 검증: 입력 3개 해시 일치와 과거 baseline 읽기, 용량 도구 회귀 21개 통과를 확인했다. 시설 비용 회귀의 `Count` 누락, 전체 흐름 회귀의 로그인 assertion 실패, `shared_boss_incremental_regression.py`의 카탈로그 미등록은 정리 전 파일을 사용한 별도 검사에서도 재현됐다. 전체 회귀 통과로 보고하지 않으며, 이 정리에서 해당 게임·테스트 구현을 변경하지 않았다. Maker는 실행하지 않았다.

## 과거 원문 복구

커밋된 원문은 정리 직전 커밋 `14a6978f5a1b0b3f6cddf068bacc7ae85f839d1d`에 있다. PowerShell 리다이렉션의 인코딩 변환을 피하려면 조회는 `git show`, 바이트 단위 반출은 `git archive`를 사용한다.

```powershell
git show 14a6978f5a1b0b3f6cddf068bacc7ae85f839d1d:Docs/Operations/ReviewEvidence/<이전-상대경로>
git archive --format=zip --output="$env:TEMP/review-evidence-history.zip" 14a6978f5a1b0b3f6cddf068bacc7ae85f839d1d Docs/Operations/ReviewEvidence
```

미커밋 자료까지 포함한 이 PC의 복구본: `C:/DE/review-cleanup-backups/20260923-162232/originals.zip`. ZIP 경로는 정리 전 저장소 상대경로다. 같은 폴더의 `snapshot.json`에는 시작 해시, `cleanup-plan.json`에는 제거·이동·유지 목록, `working-tree.patch`와 `index.patch`에는 정리 전 Git 변경이 있다. 필요한 파일만 임시 폴더로 풀어 확인하고 작업 트리 전체를 덮어쓰지 않는다.

2026-09-13의 옛 경로 대응표도 위 커밋의 이 README에서 조회한다. `Archive/`와 `.ai-bridge/`는 수정하지 않았다.

## 2026-10-07 프로젝트 정리

미추적 ReviewEvidence 197개를 포함한 과거 연구 산출물 8,551개는 프로젝트 밖 ZIP으로 옮겼다. 캐시를 포함해 총 10,410개 파일(1,409,632,027바이트)을 프로젝트에서 제거했다. 기존 선별 근거 135개와 fixtures/review_baselines는 유지했다.

복구본: C:/DE/project-cleanup-backups/20261007-1791384387094/originals.zip (150,551,105바이트). 같은 폴더의 originals-manifest.json과 cleanup-plan.json은 원래 경로·해시·제거 범위를 담는다. ZIP은 저장소 상대경로이므로 필요한 파일만 별도 임시 폴더로 추출한다. 재생성 캐시는 ZIP에 넣지 않았다. 정리 전 Git 커밋은 04b6a1bfd89c367e689776ab7db5256ed0b43e8a이다.

공식 문서 첨부는 삭제하지 않고 별도 공용 reference-cache로 이동했다. 재사용 전투력 입력은 tools/msw/fixtures/public_power_reference.json, 최종 반영 기록은 Balance_Publication_History.md에 남겼다. 사용자 요청에 따라 이번 세션에서는 테스트·감사·Maker·시뮬레이션을 실행하지 않았다.

2026-10-08 사용자 요청으로 위 복구본들과 공식 문서 캐시를 C:/DE/ 아래로 이동했다. 과거 AppData 경로에는 기존 도구·기록의 참조가 끊기지 않도록 연결만 남겼으며, 실제 파일과 관리 위치는 C:/DE/다. 공식 문서 캐시는 C:/DE/reference-cache/msw-official-docs/, 새 연구 스냅샷의 Windows 기본 위치는 C:/DE/simulation-runs/다.
