# 스카우트·뽑기 영입 성공 사운드 후보

2026-10-06 · **03 오케스트라 팡파르 선택·적용**

2026-10-06 영입 성공 사운드 확정: 후보 03 오케스트라 팡파르(`612db5a626d04ae194a4de97b6846c52`, 약 3.187초)를 `RECRUIT_BURST`에 적용했다. 두근거림과 편지 찢기 A/B·완료 소리는 유지한다. `StartBurst`에서 박동과 남은 영입 소리를 정지하고, `ApplyRevealContract`에서 카드가 처음 보이는 프레임(t>0)에 모든 등급이 같은 팡파르를 한 번 재생한다. 카드 등장 뒤 펼침·별·서명·도장·반짝임·추가 보상 팡파르를 재생하지 않는다. 건너뛰기·감소 모션도 카드 표시 때 한 번이며, 카드 진행 중 정착 건너뛰기는 재생 중인 팡파르를 중단하거나 다시 재생하지 않는다. 화면 닫기·세션 종료는 영입 소리를 정리한다. 후보 10개는 Maker 시연에 비교용으로 계속 남긴다.

## 듣는 방법

1. Maker에서 Play를 시작한다.
2. 홈 → **사운드 시연** → **효과음** → **영입**을 누른다.
3. 01~10번 목록에서 선택한 뒤 **재생**을 누른다. 이전·다음 버튼으로 비교하고, 필요하면 반복·시연 음량을 조절한다.
4. 현재 적용된 음원은 03번이다. 실제 영입 카드 등장에서도 같은 소리를 들을 수 있다.

시연 중에는 배경음악과 다른 효과음을 중지한다. 출력 음량은 현재 전체·효과음 설정 × 후보 기본 음량 0.55 × 시연 음량이다. 전체 또는 효과음 음량이 0이면 설정에서 올린 뒤 비교한다. 홈으로 돌아오면 배경음악을 복원한다. 공개 플레이에는 시연 메뉴를 노출하지 않는다.

## 후보 목록

★는 선택 전 비교 추천 표시다. 현재는 사용자가 고른 **03 오케스트라 팡파르**를 적용했다. 02는 기존 보상 팡파르와 같은 음원으로 비교용으로 포함했다.

| 번호 | 시연 이름 | 길이 | 공식 리소스 설명 | RUID·출처 |
|---|---|---:|---|---|
| 01 | 짧은 축하 팡파르 ★ | 2.98초 | 퀘스트 완료나 레벨 업 시 들릴 법한 밝고 경쾌한 팡파르 효과음 | [5d41290792d347cba393232249f27b21](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/5d41290792d347cba393232249f27b21) |
| 02 | 경쾌한 보상 팡파르 | 3.89초 | 레벨 업이나 퀘스트 완료 시 재생되는 밝고 경쾌한 팡파르 효과음 | [655fec4efe3643d88eac1c686e5af922](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/655fec4efe3643d88eac1c686e5af922) |
| 03 | 오케스트라 팡파르 | 3.19초 | 퀘스트 완료나 레벨 업 시 들리는 밝고 경쾌한 오케스트라 팡파르 효과음 | [612db5a626d04ae194a4de97b6846c52](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/612db5a626d04ae194a4de97b6846c52) |
| 04 | 짧은 성공 알림 | 0.50초 | 무언가를 달성하거나 아이템을 획득했을 때 들리는 밝고 경쾌한 효과음 | [df5affb8b0274d209a1bd666dd49c0e1](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/df5affb8b0274d209a1bd666dd49c0e1) |
| 05 | 폭죽 발사와 폭발 ★ | 3.47초 | 폭죽이 발사되어 공중에서 터지는 화려한 폭발음 | [5bc1399c148f4ddb8dc604a769ff2c47](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/5bc1399c148f4ddb8dc604a769ff2c47) |
| 06 | 공중에 퍼지는 폭죽 | 4.23초 | 폭죽이 공중에서 터지며 화려하게 불꽃이 퍼지는 소리 | [76c4ede4d4a34e21829ef48846cff23d](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/76c4ede4d4a34e21829ef48846cff23d) |
| 07 | 연속 축하 폭죽 | 5.22초 | 폭죽이 터지는 듯한 연속적인 폭발음과 불꽃이 타오르는 소리 | [5060ccf47f5d4da8be815f0b70fd689a](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/5060ccf47f5d4da8be815f0b70fd689a) |
| 08 | 반짝이는 마법 팡 | 1.23초 | 밝고 짧게 터지는 듯한 마법 효과음 | [0332662965024e29bdc7e7722b128813](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/0332662965024e29bdc7e7722b128813) |
| 09 | 밝은 성공 차임 ★ | 1.15초 | UI에서 긍정적인 알림이나 성공을 나타내는 밝고 경쾌한 차임벨 소리 | [38c1a47d4fff4c39afffc81eea4122bd](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/38c1a47d4fff4c39afffc81eea4122bd) |
| 10 | 환호와 박수 | 4.03초 | 많은 사람들이 열광적으로 환호하고 박수치는 소리 | [e4b670681d3a46d59edf9669079fbd73](https://maplestoryworlds-resourcesearch-new.nexon.com/api/v3/resources/e4b670681d3a46d59edf9669079fbd73) |

**초기 비교 추천 기록:** 01(축하 팡파르), 05(폭죽), 09(짧고 밝은 차임). 현재 적용 선택은 03번이다. 07은 약 5초라 영입 후 여운을 길게 줄 때 비교한다.

## 적용·관리

- 후보 데이터: AudioCueData.csv의 RECRUIT_PREVIEW_01~10. soundCategory=RECRUIT_PREVIEW.
- 번호·표시 이름: LocaleGeneratedUIData.csv의 ui.sound.recruit_candidate.01~10. 한국어·영어 이름을 제공한다.
- SoundShowcaseCatalogLogic의 효과음 7번째 필터가 영입 후보만 보여준다. 검색·이전·다음·재생·정지·반복·음량은 기존 시연 동작을 사용한다.
- 공식 상세 응답: Recruit_Sound_Candidates_20261006.json. 공통 출처 인덱스: AudioCueSources.json.
- 실제 영입 카드 cue RECRUIT_BURST는 03번과 같은 RUID다. RECRUIT_HEARTBEAT·RECRUIT_PAPER_TICK_A/B·RECRUIT_TEAR_DONE의 음원은 유지한다.

## 검증 기록

2026-10-06: 사운드 시연 회귀 테스트 8개 통과. Maker Refresh 후 빌드 오류 0개(기존 경고 81개). `Navigate("OPEN_SOUND_SHOWCASE", "")`로 진입한 뒤 실제 `영입` 버튼의 이벤트로 필터를 선택했고, 01~10번 모두 SoundComponent의 로드 완료·재생 중 상태·클립 길이를 확인했다. 자동 확인은 시연 음량 0에서 수행한 뒤 이전 음량을 복원했으며 이 기록은 선택 전 시연 검증이며, 이후 사용자가 03번을 확정했다.

확인 로그: `DE-FIX RECRUIT_AUDITION_SUMMARY passed=10 total=10 production=unchanged`. 검증 종료 후 Maker를 편집 모드로 돌렸다.

03번 적용 후 검증: 영입 흐름·도착 및 콘텐츠 회귀 테스트 16개 통과. Maker Refresh 후와 재생 검증 후 빌드 오류 0개(기존 경고 81개). 테스트용 표시 DTO를 스카우트의 `ShowScoutReveal`로 전달했으며 실제 영입 요청이나 재화 소비는 하지 않았다. 스카우트 첫 진입 안내가 연출을 대기시켜, `Navigate("OPEN_PRODUCT_HOME", "")`로 안내 화면을 벗어난 뒤 공유 영입 대기열의 정상 실행을 검증했다.

카드 첫 표시에서 선택 RUID가 영입 효과음 그룹의 유일한 음원이고, 박동·찢기 그룹이 정리되며 추가 펼침·별·서명·도장·반짝임·보상음 호출이 없는 것을 확인했다. 진행 중 정착 건너뛰기는 팡파르를 반복하거나 중단하지 않으며, 최종 닫기는 남은 영입 소리를 정리한다. 확인 로그: `DE-FIX RECRUIT_SELECTED_PASS normalTear=true firstCardOnly=true skipOnce=true closeCleanup=true`. 검증 종료 후 Maker를 편집 모드로 돌렸다. 모든 등급·도입 건너뛰기·감소 모션의 1회 재생은 회귀 테스트에서 확인했다.

참고: 같은 테스트 파일의 전체 18개 실행에서는 영입과 무관한 기존 아이템 획득 오버레이 테스트 1개가 실패했다. 기대값이 최대 8장인데 현재 보상 화면은 최대 30장을 표시한다. 해당 보상 코드와 테스트는 이번 변경 대상에서 제외했다.
