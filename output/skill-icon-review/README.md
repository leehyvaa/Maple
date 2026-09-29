# 스킬 아이콘 검토

`index.html`을 브라우저로 엽니다. `images` 폴더도 함께 유지하세요. 인터넷 없이 156개 아이콘을 비교할 수 있습니다.

- 고유 50단계 + 일반 106종. RUID와 PNG 파일 해시 중복 없음.
- 검색, 고유/일반 필터, 적합/교체 필요 표시, 메모, JSON 내보내기.
- 게임 화면별 아이콘 슬롯 추가는 별도 작업입니다.
- 출처: `master/skill_icons.json`. 재생성: `node tools/msw/builders/build_skill_icon_review.cjs`.

검증: Maker 클라이언트에서 `DE-ICON VERIFIED total=156 loaded=156 duplicates=0 mismatches=0` 확인. 공식 PNG 디코딩 후 픽셀 해시 156개 모두 고유. 브라우저 156개 이미지 로드, 검색·필터·메모 저장·JSON 내보내기·모바일 가로 넘침 없음 확인.
