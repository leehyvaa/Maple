"""Read-only review probes: execute authored mLua with explicit in-memory ports.

No Maker, Discord, live account, production storage, or product edits. Assertions
capture the current defects; this is evidence, not a post-fix acceptance suite.
The mail templates/identities below are synthetic test fixtures, not game rewards.
"""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / "tools/msw/mlua_test_harness.py").is_file())
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

SOURCES = [
    "RootDesk/MyDesk/Operator/Application/OperatorCompensationMailLogic.mlua",
    "RootDesk/MyDesk/Mail/Storage/PersonalMailQueueStorageLogic.mlua",
    "RootDesk/MyDesk/Operator/Storage/OperatorOperationStorageLogic.mlua",
    "RootDesk/MyDesk/Operator/Storage/OperatorOperationReceiptLogic.mlua",
    "RootDesk/MyDesk/Operator/Catalog/OperatorAccountFieldCatalogLogic.mlua",
    "RootDesk/MyDesk/Skill/UI/SkillLoadoutUILogic.mlua",
    "RootDesk/MyDesk/Skill/Catalog/UniqueSkillEvolutionCatalogLogic.mlua",
    "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv",
    "tools/msw/mlua_test_harness.py",
]


def hashes() -> dict[str, str]:
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES}


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT,
                                   text=True, encoding="utf-8").strip()


def main() -> None:
    start = datetime.now().astimezone().isoformat()
    before, head_before = hashes(), git("rev-parse", "HEAD")
    h = create_harness()
    lua = h.lua
    for name in ("OperatorCompensationMailLogic", "PersonalMailQueueStorageLogic",
                 "OperatorOperationStorageLogic", "OperatorOperationReceiptLogic",
                 "OperatorAccountFieldCatalogLogic", "UniqueSkillEvolutionCatalogLogic"):
        h.load_class(name)
    h.load_class("MasterDataValueLogic", {"CopyJsonSafe", "CopyValue"})
    h.load_class("SkillLoadoutUILogic", {"CanChange", "HasActiveJob"})

    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv").open(
            encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    dataset = lua.table_from({"GetRowCount": lambda _: len(rows),
                             "GetCell": lambda _, i, key: rows[i - 1][key]})
    lua.globals()._DataService = lua.table_from({"GetTable": lambda _, name: dataset})
    lua.execute(r'''
        assert(_UniqueSkillEvolutionCatalogLogic:EnsureLoaded())
        results = {}
        local view = _SkillLoadoutUILogic
        view.Character = {characterId='fixture-character', uniqueSkillId='unique_v2_vitality',
            uniqueSkillLevel=3, promotion=2, runLockId='', retired=false}
        view.CharacterId = view.Character.characterId
        view.SelectedSlot = 6
        view.SelectedSkillId = 'unique_v2_vitality_s1'
        view.Entries = {[6]={isUnique=true, locked=false}}
        view.Snapshot = {pendingJobs={}}
        local policyCode = _UniqueSkillEvolutionCatalogLogic:ValidateSelection(
            view.Character, view.SelectedSkillId, view:HasActiveJob())
        view.ParentScreen='MANAGEMENT'; local gallery=view:CanChange()
        view.ParentScreen='MEMBER_DETAIL'; local detail=view:CanChange()
        view.ParentScreen='NODE'; local combat=view:CanChange()
        assert(policyCode=='OK' and gallery==true and detail==false and combat==false)
        table.insert(results, {case='unique_equip_parent_screen', policy=policyCode,
            managementAllowed=gallery, memberDetailAllowed=detail, combatAllowed=combat,
            expectedMemberDetailAllowed=true, selectedSkillId=view.SelectedSkillId})

        -- Explicit native/storage/authorization/audit ports. The queue, frozen
        -- payload store, command entry, staging and receipt-building stay authored.
        memory={}; audits={}; nativeWrites=0; casWrites=0; sequence=0; selfFlagReads=0
        flags={OPERATOR_COMPENSATION_MAIL_ENABLED=true, GENERAL_MAIL_ENABLED=true,
            OPERATOR_SELF_COMPENSATION_ENABLED=false}
        _OperationalFlagLogic={IsFeatureEnabled=function(_,flag)
            if flag=='OPERATOR_SELF_COMPENSATION_ENABLED' then selfFlagReads=selfFlagReads+1 end
            return flags[flag]==true end}
        _OperatorAuthorizationLogic={HasCapability=function(_,id,cap)
            return id=='operator-user' and cap=='GENERAL_MAIL_WRITE' end}
        _OperatorAccountAuditStorageLogic={
            ResolveActor=function(_,id)
                assert(id=='operator-user')
                return {ok=true,profileCode='operator-profile',userId=id} end,
            EventKey=function(_,id,phase,suffix)return id..':'..phase..':'..suffix end,
            Append=function(_,profile,key,record)
                assert(profile=='operator-profile')
                table.insert(audits,_MasterDataValueLogic:CopyValue(record))
                return {ok=true,code='OK'} end}
        _UtcSchedulePolicyLogic={NowUtcMs=function()return 1000000 end}
        _UtilLogic={NewGuid=function()
            sequence=sequence+1;return 'review-operation-'..tostring(sequence) end}
        users={
            ['operator-user']={PlayerComponent={UserId='operator-user',ProfileCode='operator-profile'}},
            ['recipient-user']={PlayerComponent={UserId='recipient-user',ProfileCode='recipient-profile'}}}
        _UserService={GetUserEntityByUserId=function(_,id)return users[id]end}
        _MailCatalogLogic={EnsureLoaded=function()return true end,MailTemplates={
            FIXTURE_A={enabled=true,title='fixture A',message='test',sender='test',retentionDays=7,attachmentJson='{"gold":10}'},
            FIXTURE_B={enabled=true,title='fixture B',message='test',sender='test',retentionDays=7,attachmentJson='{"gold":20}'}}}
        _GeneralMailLogic={MaxMailboxEntries=100}
        _DiagnosticLogLogic={}
        DataStorageKeyInfo=function(key,version,tag)return {Key=key,Tag=tag}end
        _SharedStorageLogic={
            Get=function(_,name,key)return {ok=true,code='OK',stale=false,value=memory[name..'/'..key]or''}end,
            CompareAndSwap=function(_,name,key,old,new)
                local k=name..'/'..key
                if (memory[k]or'')~=old then return {ok=false,conflict=true,retryable=true}end
                memory[k]=new;casWrites=casWrites+1;return {ok=true,code='OK'}end}
        _DataStorageService={GetGlobalDataStorage=function(_,name)
            return {SetByInfoAndWait=function(_,key,raw)
                memory[name..'/'..key.Key]=raw;nativeWrites=nativeWrites+1;return 0 end}end}
        function resetPorts()
            memory={};audits={};nativeWrites=0;casWrites=0;sequence=0;selfFlagReads=0
        end

        -- Full authored command -> snapshot -> frozen payload -> queue -> staging.
        resetPorts()
        local compensation=_OperatorCompensationMailLogic
        local first=compensation:QueueFromCommand('operator-user',
            {'mailuser','recipient-user','FIXTURE_A','review-delivery-1'})
        local second=compensation:QueueFromCommand('operator-user',
            {'mailuser','recipient-user','FIXTURE_B','review-delivery-1'})
        local state=_PersonalMailQueueStorageLogic:LoadState('recipient-user')
        local secondPayload=_OperatorOperationStorageLogic:Read(
            _OperatorOperationStorageLogic:MailKey(second.operationId))
        local mailbox={mails={},delivered={}}
        local staged=compensation:StageFrozen(users['recipient-user'],mailbox,state.data.deliveries[1])
        local actualMail=mailbox.mails['mail:review-delivery-1']
        assert(first.ok and second.ok and first.operationId~=second.operationId)
        assert(#state.data.deliveries==1 and state.data.deliveries[1].operationId==first.operationId)
        assert(staged.ok and actualMail.operatorOperationId==first.operationId)
        assert(actualMail.attachmentJson=='{"gold":10}' and secondPayload.data.attachmentJson=='{"gold":20}')
        assert(audits[4].operationId==second.operationId and audits[4].effectState=='QUEUE_CONFIRMED')
        table.insert(results,{case='duplicate_delivery_new_operation_false_confirmation',
            firstCode=first.code,secondCode=second.code,firstOperationId=first.operationId,
            secondOperationId=second.operationId,queueCount=#state.data.deliveries,
            queuedOperationId=state.data.deliveries[1].operationId,
            stagedOperationId=actualMail.operatorOperationId,stagedAttachment=actualMail.attachmentJson,
            secondStoredAttachment=secondPayload.data.attachmentJson,
            auditCount=#audits,secondAuditEffectState=audits[4].effectState,queueCasWrites=casWrites})

        -- Exact same command is also falsely assigned another confirmed operation.
        local third=compensation:QueueFromCommand('operator-user',
            {'mailuser','recipient-user','FIXTURE_A','review-delivery-1'})
        assert(third.ok and third.operationId~=first.operationId)
        assert(#_PersonalMailQueueStorageLogic:LoadState('recipient-user').data.deliveries==1)
        table.insert(results,{case='identical_command_retry_mints_new_confirmation',
            code=third.code,originalOperationId=first.operationId,retryOperationId=third.operationId,
            queueCount=1,queueCasWrites=casWrites})

        -- Self-send control: an explicit matching profile is rejected before writes.
        resetPorts()
        local payload=compensation:SnapshotTemplate('FIXTURE_A').payload
        local control=compensation:QueueFrozen('operator-user','operator-user','operator-profile',
            payload,'review-self-control')
        assert(not control.ok and control.code=='OPERATOR_FORBIDDEN')
        assert(nativeWrites==0 and casWrites==0 and #audits==0 and selfFlagReads==1)
        table.insert(results,{case='self_compensation_explicit_profile_control',
            selfFlagEnabled=false,code=control.code,auditCount=#audits,queueCasWrites=casWrites})

        -- Normal command leaves profile empty; resolution happens after the guard.
        resetPorts()
        local selfResult=compensation:QueueFromCommand('operator-user',
            {'mailuser','operator-user','FIXTURE_A','review-self-command'})
        local selfQueue=_PersonalMailQueueStorageLogic:LoadState('operator-user')
        local selfMailbox={mails={},delivered={}}
        local selfStage=compensation:StageFrozen(users['operator-user'],selfMailbox,selfQueue.data.deliveries[1])
        assert(selfResult.ok and selfResult.code=='QUEUE_CONFIRMED')
        assert(selfQueue.data.deliveries[1].targetProfileCode=='operator-profile')
        assert(selfStage.ok and selfFlagReads==0)
        table.insert(results,{case='self_compensation_command_bypasses_disabled_flag',
            selfFlagEnabled=false,selfFlagChecks=selfFlagReads,code=selfResult.code,
            queueCount=#selfQueue.data.deliveries,targetProfileCode=selfQueue.data.deliveries[1].targetProfileCode,
            staged=selfStage.ok,auditCount=#audits,queueCasWrites=casWrites})
    ''')
    result = json.loads(lua.eval('_HttpService:JSONEncode(results)'))
    after = hashes()
    assert before == after, "Reviewed source changed during probe execution"
    report = {"kind": "ADDITIONAL_REVIEW_AUTHORED_HOST_PROBE", "startedAt": start,
              "completedAt": datetime.now().astimezone().isoformat(), "root": str(ROOT),
              "headBefore": head_before, "headAfter": git("rev-parse", "HEAD"),
              "sourceStable": before == after, "sourceSha256": after,
              "cases": result, "assertions": "CURRENT_DEFECTS_REPRODUCED",
              "scope": "Authored mLua with controlled native/storage/auth/audit/UI ports; not Maker or published validation",
              "productionWrites": False, "fixtureTemplates": "Synthetic 10/20 gold payloads; not authored balance rewards"}
    output = Path(__file__).with_name("additional_findings_probe.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
