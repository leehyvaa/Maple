# 주간 코드리뷰 후속 구현 보고 (2026-09-22)

계획 `Docs/plan/DungeonExplorers_Weekly_Code_Review_Followup_20260922.md`의 AR-02, AR-03을 적용했다. AR-01의 자기보상 금지 플래그는 구현하지 않았다. 운영자의 자기 계정 보상은 운영에 필요한 보상이므로 `OPERATOR_SELF_COMPENSATION_ENABLED`를 제거했고, 다른 보상우편과 같은 INTENT/RESULT 감사와 `DE-OPS COMPENSATION_QUEUED` 로그만 남긴다.

리뷰용 `probe_additional_findings.py`와 그 결과 JSON은 수정 전 증거로 그대로 두었다.

## 변경 파일

- `RootDesk/MyDesk/Operator/Application/OperatorCompensationMailLogic.mlua`
- `RootDesk/MyDesk/Mail/Storage/PersonalMailQueueStorageLogic.mlua`
- `RootDesk/MyDesk/Skill/UI/SkillLoadoutUILogic.mlua`
- `RootDesk/MyDesk/Data/Catalogs/OperationalFlagData.csv`
- `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`
- `RootDesk/MyDesk/Data/Catalogs/DATA_EDIT_HERE.md`
- `Docs/Architecture_Guide.md`
- `Docs/GDD_Appendices/07_Screens_User_Flows.md`
- `Docs/GDD_Appendices/09_Character_Growth_Details.md`
- `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`
- `tools/msw/tests/storage/operator_compensation_contract_regression.py`
- `tools/msw/tests/ui/unique_skill_edit_parent_regression.py`

## 실행

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -B -m unittest tools.msw.tests.storage.operator_compensation_contract_regression tools.msw.tests.ui.unique_skill_edit_parent_regression tools.msw.tests.economy.personal_mail_ack_regression tools.msw.tests.unique_selection_inheritance_regression
```

- 결과: 55개 통과, 실패 0
- 신규 보상 계약 9, 신규 고유스킬 부모 화면 5, 기존 개인우편 ACK 33, 기존 고유 선택 8
- 환경: 호스트 Lua 5.4 하네스. 저장·권한·감사·UI 위젯은 메모리 포트. Maker 플레이에서 대원 상세 버튼을 누르거나 실제 계정에 우편을 보내지는 않았다.
- Maker: 진행 중이던 Play Test를 중지한 뒤 refresh. 빌드 로그 Error 0, Warning 41은 기존 LWA-1111이다. 변환 오류는 보이지 않았다.

## 동작

- 자기 보상은 수신 UserId 또는 확정 ProfileCode가 운영자 본인이어도 보상우편 기능과 `GENERAL_MAIL_WRITE`가 있으면 큐에 들어간다. 별도 플래그는 없다.
- 같은 수신자·발송 ID·승인 내용의 재시도는 원래 operationId로 돌아간다. 다른 보상, 다른 운영자, TEMPLATE/FROZEN 혼합, 작업 결합을 알 수 없는 과거 영수증은 새 `QUEUE_CONFIRMED`가 되지 않는다.
- 대원 상세 `MEMBER_DETAIL`과 정비 갤러리 `MANAGEMENT`에서 해금된 고유스킬 교체 버튼이 켜진다. `NODE`, 출전 잠금, 은퇴, 시설 작업, 미해금 단계는 계속 막힌다.
