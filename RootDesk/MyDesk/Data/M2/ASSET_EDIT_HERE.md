# Asset editing entry point

자주 교체하는 실제 플레이 에셋은 `M2PresentationAssetData.csv`에서 수정합니다.

## 가장 자주 하는 작업

| 작업 | 수정 파일 |
|---|---|
| 현재 전투 스킬 효과·투사체·슬라임 애니메이션·클릭음 교체 | `M2PresentationAssetData.csv` |
| 전체 스킬 56종 외형 계약 | `M2SkillVisualData.csv` |
| 몬스터 32종 외형 | `M2MonsterVisualData.csv` |
| 캐릭터 본체·헤어·얼굴·옷·무기 | `M2AvatarVisualData.csv` |
| 장비 외형과 인벤토리 아이콘 | `M2EquipmentVisualData.csv` |
| 전투 스킬 수치·쿨다운 | `M2CombatSkillData.csv` |
| 전투 스킬 효과 트리 | `M2CombatEffectData.csv` |

RUID만 교체할 때는 기존 `assetKey`, `category`, `ownerId`, `slot`, `resourceType`, `rendererUsage`를 유지하고 `ruid`만 바꿉니다. 변경 후 Maker에서 Refresh하고 `DE-ASSET CATALOG_READY`, `DE-ASSET PRESENTATION_BOUND` 로그를 확인합니다.

전체 절차는 `Docs/Asset_Management_Guide.md`를 참고합니다.
