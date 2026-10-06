"""Help film (2026-10-05): every visible feature of a screen is cut out of one dark film at once, with its
title/body written beside it; the first-entry card is the same film, marked seen only by a tap."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class HelpOverlayFilm(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('HelpOverlayLogic', {'Open', 'OpenHelp', 'Close', 'OpenPendingIntro', 'TargetRect', 'LayoutCallouts',
                                               'BuildShade', 'FrameHole', 'FillLabel', 'PlaceLabel', 'PlaceArrow', 'SetRect',
                                               'OverlapArea', 'Inflate'})
        self.lua = self.h.lua
        self.lua.execute('''
            o=_HelpOverlayLogic
            o._T={}
            Vector2=function(x,y) return {x=x,y=y} end
            TextHorizontalAlignmentOption={Left=1,Center=2,Right=4}
            function ent(name, rect, visible)
                local e={name=name,Enable=true,EnabledInHierarchy=visible~=false,VisibleInHierarchy=true,
                    rect=rect,children={},UITransformComponent={RectSize={x=10,y=10},anchoredPosition={x=0,y=0},ZRotation=0}}
                function e:GetChildByName(n) return self.children[n] end
                return e
            end
            function child(parent, name)
                local c=ent(name)
                c.TextGUIRendererComponent={Text='',HorizontalAlignment=2,Entity=c,
                    GetPreferredWidth=function(t, text) return 12*#text end,
                    GetPreferredHeight=function(t, text, width) return 30*math.ceil(12*#text/width) end}
                parent.children[name]=c
                return c
            end
            root=ent('OverlayRoot')
            shade=child(root,'Shade')
            for i=1,48 do child(shade,'Tile'..i).Enable=false end
            for i=1,8 do
                local slot=child(root,'Callout'..i)
                slot.Enable=false
                for _,edge in ipairs({'Top','Bottom','Left','Right','GlowTop','GlowBottom','GlowLeft','GlowRight'}) do child(slot,edge) end
                local label=child(slot,'Label')
                child(label,'Title');child(label,'Body')
                local arrow=child(slot,'Arrow')
                child(arrow,'Stem');child(arrow,'Head')
            end
            o.OverlayRoot=root
            o.CloseHint={Text=''}
            o.HelpButton=nil;o.DimButton=nil
            o.OpenScreen='';o.OpenKey='';o.IntroCardKey='';o.Shown={};o.MaxCallouts=8;o.ShadeTiles=48
            targets={
                ['/a']=ent('a',{minX=-500,maxX=-300,minY=100,maxY=200}),
                ['/b']=ent('b',{minX=-500,maxX=-300,minY=-200,maxY=-100}),
                ['/c']=ent('c',{minX=200,maxX=400,minY=0,maxY=50}),
                ['/hidden']=ent('hidden',{minX=0,maxX=10,minY=0,maxY=10},false)}
            o.Screens={DUNGEON_EXPEDITION={anchors={},nativeButtonPath='',callouts={
                {targetPath='/a|/b',titleKey='grade.t',bodyKey='grade.b'},
                {targetPath='/hidden',titleKey='members.t',bodyKey='members.b'},
                {targetPath='/c',titleKey='mutation.t',bodyKey='mutation.b'}}}}
            function o:LocalRect(e, space)
                if e==root then return {minX=-960,maxX=960,minY=-540,maxY=540} end
                local r=e.rect
                return {minX=r.minX,maxX=r.maxX,minY=r.minY,maxY=r.maxY}
            end
            _EntityService={GetEntityByPath=function(_,p) return targets[p] end}
            _UIScreenStateLogic={CurrentScreen='DUNGEON_EXPEDITION'}
            settled=true;introOpen=false
            _OnboardingPresentationGateLogic={IsScreenSettled=function() return settled end,
                IsIntroOpen=function() return introOpen end}
            finished={};skipped={};opened={};pending=''
            _FeatureIntroCardLogic={PendingCardKey=function() return pending end,
                HelpKeyOf=function(_,k) return k=='DUNGEON_SELECT' and 'DUNGEON_EXPEDITION' or 'NOPE' end,
                MarkOpened=function(_,k) table.insert(opened,k) end,
                FinishCard=function(_,k,read) table.insert(finished,k..':'..tostring(read)) end,
                SkipForSession=function(_,k) table.insert(skipped,k) end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            _UIViewportLayoutLogic={CoverScreen=function() end}
            _UIPresentationMotionLogic={Play=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            function box(e)
                local t=e.UITransformComponent
                return {minX=t.anchoredPosition.x-t.RectSize.x/2,maxX=t.anchoredPosition.x+t.RectSize.x/2,
                    minY=t.anchoredPosition.y-t.RectSize.y/2,maxY=t.anchoredPosition.y+t.RectSize.y/2}
            end
        ''')

    def test_every_visible_feature_is_explained_at_once(self):
        self.lua.execute('''
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            assert(o.OpenScreen=='DUNGEON_EXPEDITION' and #o.Shown==2,'hidden targets are skipped')
            local s1,s2,s3=root.children.Callout1,root.children.Callout2,root.children.Callout3
            assert(s1.Enable and s2.Enable and not s3.Enable,'two callouts shown together')
            assert(s1.children.Label.children.Title.TextGUIRendererComponent.Text=='grade.t')
            assert(s2.children.Label.children.Title.TextGUIRendererComponent.Text=='mutation.t')
            assert(o.CloseHint.Text=='ui.p2.common.help.close_hint')
            -- Labels sit beside their holes without covering any highlighted feature or each other.
            local holes={{minX=-510,maxX=-290,minY=-210,maxY=210},{minX=190,maxX=410,minY=-10,maxY=60}}
            local b1,b2=box(s1.children.Label),box(s2.children.Label)
            for _,h in ipairs(holes) do
                assert(o:OverlapArea(b1,h)==0 and o:OverlapArea(b2,h)==0,'label covers a highlighted feature')
            end
            assert(o:OverlapArea(o:Inflate(b1,40),b2)==0,'labels keep 40px apart')
            for _,h in ipairs(holes) do
                assert(o:OverlapArea(o:Inflate(b1,18),h)==0 and o:OverlapArea(o:Inflate(b2,18),h)==0,'labels keep clear of features')
            end
            assert(s1.children.Arrow.Enable and s2.children.Arrow.Enable,'each label points at its feature')
        ''')

    def test_crowded_screen_spreads_labels_apart(self):
        self.lua.execute('''
            -- Six features in a 3x2 grid: every label still keeps its 40px spacing from the others.
            local callouts={}
            for i=1,6 do
                local col,row=(i-1)%3,math.floor((i-1)/3)
                local x,y=-700+col*560,200-row*400
                targets['/g'..i]=ent('g'..i,{minX=x,maxX=x+180,minY=y,maxY=y+80})
                table.insert(callouts,{targetPath='/g'..i,titleKey='title'..i,bodyKey='a fairly long body text for feature '..i})
            end
            o.Screens.DUNGEON_EXPEDITION.callouts=callouts
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            local boxes={}
            for i=1,6 do table.insert(boxes,box(root.children['Callout'..i].children.Label)) end
            for i=1,6 do for j=i+1,6 do
                assert(o:OverlapArea(o:Inflate(boxes[i],40),boxes[j])==0,'labels '..i..' and '..j..' crowd')
            end end
        ''')

    def test_a_huge_feature_takes_its_copy_inside_on_a_film_strip(self):
        self.lua.execute('''
            -- A roster-sized panel plus two small features squeezed into the strip above it (2026-10-06).
            targets['/roster']=ent('roster',{minX=-940,maxX=280,minY=-500,maxY=330})
            targets['/tabs']=ent('tabs',{minX=-380,maxX=350,minY=360,maxY=440})
            targets['/side']=ent('side',{minX=360,maxX=930,minY=-500,maxY=380})
            o.Screens.DUNGEON_EXPEDITION.callouts={
                {targetPath='/roster',titleKey='roster',bodyKey='cards of every member'},
                {targetPath='/tabs',titleKey='tabs',bodyKey='switch lists'},
                {targetPath='/side',titleKey='side',bodyKey='the chosen member'}}
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            local roster=box(root.children.Callout1.children.Label)
            assert(roster.minX>=-940 and roster.maxX<=280 and roster.minY>=-500 and roster.maxY<=330,'copy sits inside the roster')
            assert(not root.children.Callout1.children.Arrow.Enable,'no arrow for copy inside its own feature')
            -- A film tile sits right behind that copy.
            local backed=false
            for i=1,48 do
                local tile=shade.children['Tile'..i]
                if tile.Enable then
                    local b=box(tile)
                    if b.minX<=roster.minX and b.maxX>=roster.maxX and b.minY<=roster.minY and b.maxY>=roster.maxY then backed=true end
                end
            end
            assert(backed,'copy inside a feature has film behind it')
            local boxes={}
            for i=1,3 do table.insert(boxes,box(root.children['Callout'..i].children.Label)) end
            for i=1,3 do for j=i+1,3 do
                assert(o:OverlapArea(o:Inflate(boxes[i],40),boxes[j])==0,'labels '..i..' and '..j..' crowd')
            end end
        ''')

    def test_a_corner_button_writes_beside_the_close_hint(self):
        self.lua.execute('''
            -- Dungeon select (2026-10-06): the depart button sits under a tall info panel in the bottom-right
            -- corner; the only room is to its left, next to the close hint, which reserves only its text width.
            targets['/list']=ent('list',{minX=-635,maxX=276,minY=-360,maxY=245})
            targets['/info']=ent('info',{minX=333,maxX=910,minY=-396,maxY=324})
            targets['/depart']=ent('depart',{minX=608,maxX=913,minY=-521,maxY=-425})
            o.Screens.DUNGEON_EXPEDITION.callouts={
                {targetPath='/list',titleKey='list',bodyKey='pick a dungeon'},
                {targetPath='/info',titleKey='info',bodyKey='what waits inside'},
                {targetPath='/depart',titleKey='depart',bodyKey='next, then depart'}}
            o.CloseHint={Text='tap anywhere to close',GetPreferredWidth=function(t, s) return 12*#s end}
            local warned={}
            log_warning=function(s) table.insert(warned,s) end
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            assert(#warned==0,'no crowded label: '..table.concat(warned,';'))
            local depart=box(root.children.Callout3.children.Label)
            assert(depart.maxX<=608-10,'depart copy sits left of its button')
            assert(depart.minX>=126+12,'and clear of the close hint text')
        ''')

    def test_film_tiles_cover_the_screen_except_the_holes(self):
        self.lua.execute('''
            o:OpenHelp('DUNGEON_EXPEDITION', false)
            local holes={{minX=-510,maxX=-290,minY=-210,maxY=210},{minX=190,maxX=410,minY=-10,maxY=60}}
            local area=0
            for i=1,48 do
                local tile=shade.children['Tile'..i]
                if tile.Enable then
                    local b=box(tile)
                    area=area+(b.maxX-b.minX)*(b.maxY-b.minY)
                    for _,h in ipairs(holes) do assert(o:OverlapArea(b,h)<0.01,'film over a highlighted feature') end
                end
            end
            local holeArea=0
            for _,h in ipairs(holes) do holeArea=holeArea+(h.maxX-h.minX)*(h.maxY-h.minY) end
            assert(math.abs(area+holeArea-1920*1080)<1,'film leaves no gap: '..area)
        ''')

    def test_grouped_target_frames_the_union_of_its_visible_parts(self):
        self.lua.execute('''
            local r=o:TargetRect('/a|/b|/hidden')
            assert(r.minX==-500 and r.maxX==-300 and r.minY==-200 and r.maxY==200,'union of /a and /b only')
            assert(o:TargetRect('/hidden')==nil,'nothing visible')
        ''')

    def test_no_visible_feature_or_unsettled_screen_keeps_the_film_closed(self):
        self.lua.execute('''
            o.Screens.DUNGEON_EXPEDITION.callouts={{targetPath='/hidden',titleKey='x',bodyKey='y'}}
            assert(not o:OpenHelp('DUNGEON_EXPEDITION', false) and o.OpenScreen=='','no empty film')
            o.Screens.DUNGEON_EXPEDITION.callouts={{targetPath='/c',titleKey='x',bodyKey='y'}}
            settled=false
            assert(not o:OpenHelp('DUNGEON_EXPEDITION', false),'waits for a settled screen')
            settled=true;introOpen=true
            assert(not o:OpenHelp('DUNGEON_EXPEDITION', false),'the help button never covers a first-entry film')
            assert(o:OpenHelp('DUNGEON_EXPEDITION', true),'the first-entry film opens itself')
        ''')

    def test_help_button_replays_the_screen_film_and_a_tap_closes_it(self):
        self.lua.execute('''
            o:Open()
            assert(o.OpenKey=='DUNGEON_EXPEDITION')
            o:Close('TAP')
            assert(o.OpenScreen=='' and not root.Enable and o.LastCloseReason=='TAP')
            assert(#finished==0,'a plain replay never touches first-entry state')
        ''')

    def test_first_entry_film_is_marked_seen_only_by_a_tap(self):
        self.lua.execute('''
            pending='DUNGEON_SELECT'
            o:OpenPendingIntro(0.1)
            assert(opened[1]=='DUNGEON_SELECT' and o.IntroCardKey=='DUNGEON_SELECT' and o.OpenKey=='DUNGEON_EXPEDITION')
            o:Close('SCREEN')
            assert(finished[1]=='DUNGEON_SELECT:false','leaving the screen shows it again next visit')
            o:OpenPendingIntro(0.1)
            o:Close('TAP')
            assert(finished[2]=='DUNGEON_SELECT:true','a tap marks it seen')
            assert(o.IntroCardKey=='')
        ''')

    def test_a_film_with_nothing_to_point_at_is_skipped_for_the_session(self):
        self.lua.execute('''
            pending='NODE_EVENT'
            for _=1,29 do o:OpenPendingIntro(0.1) end
            assert(#skipped==0 and o.OpenScreen=='','retries while the features may still appear')
            o:OpenPendingIntro(0.1)
            assert(skipped[1]=='NODE_EVENT','gives up after 3s so the tutorial never waits on it')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
