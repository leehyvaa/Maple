"""Instructor ordering and assignment reads preserve display results without repeated sorts."""
import unittest
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments, lower_continue


def make_harness():
    h=create_harness()
    h.load_class('MaintenanceInstructorLayoutLogic', {'BuildEntries'})
    h.load_class('ExpeditionMaintenanceRosterPolicyLogic', {'BuildInstructorSelections','FindInstructor','HasInstructorAssignedTo'})
    # Render's native/UI boundary is replaced below. Compile its actual body directly;
    # EnsureWired contains compact mLua compound assignments outside this host fixture's scope.
    path=ROOT / 'RootDesk/MyDesk/Expedition/UI/MaintenanceInstructorLayoutLogic.mlua'
    for method,params,body in method_bodies(path.read_text(encoding='utf-8')):
        if method=='Render':
            h.classes['MaintenanceInstructorLayoutLogic'][method]=h.lua.eval(
                'function(self)\n'+lower_continue(lower_compound_assignments(body))+'\nend')
    h.lua.execute(r'''
        v=_MaintenanceInstructorLayoutLogic;p=_ExpeditionMaintenanceRosterPolicyLogic
        snapshot={characters={},lifecycle={instructors={schemaVersion=1}}}
        selectedInstructor='';selectedCharacter='c1'
        counters={find=0,selections=0,sorts=0}
        local find,selectIds,sort=p.FindInstructor,p.BuildInstructorSelections,table.sort
        p.FindInstructor=function(self,...)counters.find=counters.find+1;return find(self,...)end
        p.BuildInstructorSelections=function(self,...)counters.selections=counters.selections+1;return selectIds(self,...)end
        table.sort=function(...)counters.sorts=counters.sorts+1;return sort(...)end
        local ctx={GetSnapshot=function()return snapshot end,
            GetTemp=function()return {} end,
            GetSelectedInstructorId=function()return selectedInstructor end,
            SetSelectedInstructorId=function(value)selectedInstructor=value end,
            GetInstructorIndex=function()return 1 end,
            GetSelectedCharacterId=function()return selectedCharacter end}
        controls={};trace={}
        function control(path)
            if controls[path]==nil then
                local e={Path=path,Enable=true,TextGUIRendererComponent={},ButtonComponent={},SpriteGUIRendererComponent={},
                    GridViewComponent={Refresh=function()trace[#trace+1]='refresh'end}}
                e.GetChildByName=function(_,name)return control(path..'/'..name)end
                controls[path]=e
            end
            return controls[path]
        end
        local detail={Control=control,ArmGalleryReveal=function()trace[#trace+1]='arm'end,
            SetGalleryButton=function(e,on)e.ButtonComponent.selected=on end}
        v.GetContext=function(_,key)return key=='maintenance' and ctx or detail end
        v.Control=function(_,path)return control(path)end
        v.EnsureWired=function()return true end
        -- Independent request/tendency presentation is covered by the instructor-flow fixture.
        -- Keep these ports idle here so this regression isolates ordering and live assignment reads.
        v.RenderTendency=function()end
        v.ApplyRequestButton=function()end
        v.ApplyPortrait=function(_,avatar,item)
            trace[#trace+1]='portrait:'..avatar.Path
            if mutateBetweenChips and item.characterId=='c1' then
                snapshot.lifecycle.instructors.i001.assignedCharacterId='c2'
            end
        end
        function isvalid(e)return e~=nil end
        Color={FromHexCode=function(value)return value end}
        _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
        _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id)return id end}
        _CharacterDetailUILogic={Snapshot=nil}
        p.InstructorGradeName=function(_,grade)return grade end
        p.InstructorTendencyName=function(_,tendency)return tendency or '-' end
        p.CharacterNameById=function(_,snap,id)return id end
        p.BuildInstructorView=function(_,snap,id)
            local item=snap.lifecycle.instructors[id]
            return{name='name',summary='summary',legacy='legacy',assignment='assignment',
                canAssign=item~=nil and (item.assignedCharacterId or '')=='',
                canUnassign=item~=nil and (item.assignedCharacterId or '')~=''}
        end
        function fixture(count)
            snapshot={characters={},lifecycle={instructors={schemaVersion=1,invalid='ignored'}}}
            local grades={'NORMAL','SKILLED','MASTER','LEGEND','UNKNOWN'}
            for i=1,count do
                snapshot.lifecycle.instructors[string.format('i%03d',i)]={grade=grades[i%5+1],assignedCharacterId=i%4==0 and 'other' or ''}
            end
            for i=1,8 do snapshot.characters[i]={characterId='c'..i}end
            selectedInstructor=count>0 and 'i001' or '';selectedCharacter='c1'
        end
        function resetCounts()counters={find=0,selections=0,sorts=0}end
        function rendered()
            local out={selectedInstructor,table.concat(v.Entries,','),tostring(v.Page),tostring(v.MemberPage),table.concat(trace,',')}
            local names={};for path in pairs(controls)do names[#names+1]=path end
            table.sort(names)
            for _,path in ipairs(names)do
                local e=controls[path]
                out[#out+1]=path..':'..tostring(e.Enable)..':'..tostring(e.ButtonComponent.Enable)
                    ..':'..tostring(e.ButtonComponent.selected)..':'..tostring(e.SpriteGUIRendererComponent.Color)
                    ..':'..tostring(e.TextGUIRendererComponent.Text)..':'..tostring(e.GridViewComponent.TotalCount)
            end
            return table.concat(out,'\n')
        end
    ''')
    return h


class InstructorLookupWork(unittest.TestCase):
    def setUp(self):
        self.h=make_harness()

    def test_filter_picker_and_grade_order_with_stable_id_ties(self):
        self.h.lua.execute('fixture(50)')
        records=[(f'i{i:03d}',{0:1,1:2,2:3,3:4,4:1}[i%5], 'other' if i%4==0 else '') for i in range(1,51)]
        cases=0
        for filter_key in ('ALL','FREE','ASSIGNED','UNKNOWN'):
            for ascending in (False,True):
                for picker in (False,True):
                    for selected in ('c1','other',''):
                        v=self.h.lua.globals().v
                        v.Filter=filter_key;v.Ascending=ascending
                        self.h.lua.globals().selectedCharacter=selected
                        def included(row):
                            assigned=row[2]
                            if picker:return assigned=='' or assigned==selected
                            return filter_key=='ALL' or (filter_key=='FREE' and assigned=='') or (filter_key=='ASSIGNED' and assigned!='')
                        expected=sorted(filter(included,records),key=lambda row:(row[1] if ascending else -row[1],row[0]))
                        actual=v.BuildEntries(v,picker)
                        self.assertEqual([actual[i] for i in range(1,len(actual)+1)],[row[0] for row in expected])
                        cases+=1
        self.assertEqual(cases,48)

    def test_sort_reads_each_instructor_once(self):
        self.h.lua.execute('fixture(250);resetCounts();v:BuildEntries(false);assert(counters.find==250)')

    def test_assignment_matches_selection_contract_and_rechecks_changed_records(self):
        self.h.lua.execute("""
            local function old(snap,id)
                for _,key in ipairs(p:BuildInstructorSelections(snap,'').instructorIds)do
                    if p:FindInstructor(snap,key).assignedCharacterId==id then return true end
                end
                return false
            end
            local variants={{},{lifecycle={}},{lifecycle={instructors={schemaVersion={assignedCharacterId='c1'},
                invalid=4,legacy={},free={assignedCharacterId=''},one={assignedCharacterId='c1'},two={assignedCharacterId='c1'}}}}}
            for _,snap in ipairs(variants)do
                for _,id in ipairs({'','c1','c2','unknown'})do assert(p:HasInstructorAssignedTo(snap,id)==old(snap,id))end
                assert(p:HasInstructorAssignedTo(snap,nil)==old(snap,nil))
            end
            assert(not p:HasInstructorAssignedTo(nil,'c1'))
            local snap=variants[3]
            snap.lifecycle.instructors.one.assignedCharacterId='c2'
            assert(p:HasInstructorAssignedTo(snap,'c1') and p:HasInstructorAssignedTo(snap,'c2'))
            snap.lifecycle.instructors.two=nil
            assert(not p:HasInstructorAssignedTo(snap,'c1'))
            assert(snap.lifecycle.instructors.one.assignedCharacterId=='c2' and snap.lifecycle.instructors.invalid==4)
        """)

    def test_render_preserves_assignment_observation_between_chips(self):
        self.h.lua.execute("""
            fixture(250);mutateBetweenChips=true;resetCounts();v:Render()
            assert(counters.selections==1 and counters.sorts==2)
            assert(selectedInstructor=='i001' and #v.Entries==250 and #v.Candidates==8)
            assert(control('Detail/Member1').ButtonComponent.Enable)
            assert(not control('Detail/Member2').ButtonComponent.Enable,'assignment changed during first portrait')
            for i=3,6 do assert(control('Detail/Member'..i).ButtonComponent.Enable)end
            assert(control('Detail/Assign').ButtonComponent.Enable)
            assert(not control('Detail/Unassign').ButtonComponent.Enable)
            assert(control('Detail/Member1').SpriteGUIRendererComponent.Color=='#F5C531')
            assert(control('Detail/Member2').SpriteGUIRendererComponent.Color=='#7C879E')
            assert(trace[1]=='arm' and trace[2]=='refresh' and trace[3]=='portrait:Detail/Avatar')
            for i=1,6 do assert(trace[i+3]=='portrait:Detail/Member'..i..'/Avatar')end
            assert(#trace==9)
        """)

    def test_empty_and_same_snapshot_grade_assignment_changes_are_fresh(self):
        self.h.lua.execute("""
            fixture(0);assert(#v:BuildEntries(false)==0)
            fixture(5);v.Ascending=false
            assert(table.concat(v:BuildEntries(false),',')=='i003,i002,i001,i004,i005')
            snapshot.lifecycle.instructors.i001.grade='LEGEND'
            snapshot.lifecycle.instructors.i001.assignedCharacterId='c1'
            v.Filter='ASSIGNED'
            assert(table.concat(v:BuildEntries(false),',')=='i001,i004')
            snapshot.lifecycle.instructors.i001.grade=nil
            snapshot.lifecycle.instructors.i001.assignedCharacterId=''
            v.Filter='FREE'
            assert(table.concat(v:BuildEntries(false),',')=='i003,i002,i001,i005')
        """)


if __name__=='__main__':
    unittest.main()
