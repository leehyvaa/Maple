# Review Mission: Character Personality Implementation and Persistence Codec Load Error

## 1. Goal
Review and diagnose the runtime load failure PAYLOAD_DECODE_Characters_PERSIST_CODEC_ALIAS_CATALOG and conduct a thorough review of the newly implemented character personality naming, localization, and UI tooltip features in MapleStory Worlds (MSW). Provide an exact, concrete resolution plan and code fixes.

## 2. Original User Request & Error Log
- Error: [SERVER] DE-PH3 LOAD_FAILED reason=PAYLOAD_DECODE_Characters_PERSIST_CODEC_ALIAS_CATALOG attempt=1 saveCalls=0
- User Request: gpt 검토모드로 이 에러 문제 해결방안과 성격특성 수정에 대해 검토 맡기고 수정방안 오면 그대로 수정해

## 3. Mode & Cognitive Profile
- Mode: review (adversarial review and root cause fix proposal)
- Authority: Read-only review with exact, prescriptive patch instructions.

## 4. Evidence & Context Map
1. Persistence & Codec Engine:
   - RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua (EncodePayload, DecodePayload, aliasFingerprint check at line 91)
   - RootDesk/MyDesk/Shared/Persistence/PersistenceCodecAliasCatalogLogic.mlua (Fingerprint calculation, EnsureLoaded, row count check)
   - RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua (LoadAndBootstrap, RunBootstrapMigrationStages, FailLoad)
   - RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv (Added row: CHARACTERS_TEXT_KEYS_2,104,baseName,true)
   - RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv (minRows updated to 514)
2. Personality Data & Catalogs:
   - RootDesk/MyDesk/Data/Catalogs/PersonalityData.csv (Added columns: traitNameSource, namePrefixSource, traitNameLocaleKey, namePrefixLocaleKey, descriptionLocaleKey)
   - RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv (Added personality names, prefixes, descriptions, effect formats)
   - RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv (Sorted union of locale keys)
   - RootDesk/MyDesk/Character/Catalog/PersonalityCatalogLogic.mlua
   - RootDesk/MyDesk/Character/Policy/PersonalityPolicyLogic.mlua
3. Character Generation & Domain:
   - RootDesk/MyDesk/Character/Catalog/CharacterGenerationCatalogLogic.mlua (ComposeDisplayName, GetUniqueBaseName)
   - RootDesk/MyDesk/Facility/Policy/FacilityScoutPolicyLogic.mlua (BuildScoutCharacter)
   - RootDesk/MyDesk/Character/Domain/CharacterDataSupportLogic.mlua (CreateStarterCharacters)
   - RootDesk/MyDesk/Character/Domain/CharacterMetaDomainSupportLogic.mlua (NormalizeCharacterIdentity)
   - RootDesk/MyDesk/Character/Domain/CharacterMetaDomainLogic.mlua (ValidateBaseName)
   - RootDesk/MyDesk/Character/Application/CharacterMetaApplicationLogic.mlua (BuildSnapshot, HandleRename)
4. UI & Presentation:
   - RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua (PersonalityBadge, PersonalityTooltip, ShowPersonalityTooltip, FormatPersonalityModifiers)
   - tools/msw/builders/build_character_detail_ui.cjs (UI builder for CharacterDetailUI)
   - ui/CharacterDetailUI.ui

## 5. Root Cause Analysis Summary
- In PersistenceTextKeyCodecLogic.mlua line 91:
  wrapper.aliasFingerprint ~= aliasFingerprint triggers PERSIST_CODEC_ALIAS_CATALOG when decoding previously saved character data because CHARACTERS_TEXT_KEYS_2 had baseName added (changing its calculated fingerprint).
- Questions:
  1. What is the canonical MSW persistence policy in this project?
  2. How should PersistenceTextKeyCodecLogic and PersistenceCodecAliasCatalogLogic handle historical fingerprints or backwards compatibility when fields are added to an existing codec, or should CHARACTERS_TEXT_KEYS_2 support previous fingerprint fallback?
  3. Audit the personality feature and provide exact patches.
