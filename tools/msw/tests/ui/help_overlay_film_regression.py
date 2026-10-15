"""Help film (2026-10-05): every visible feature of a screen is cut out of one dark film at once, with its
title/body written beside it; the first-entry card is the same film, marked seen only by a tap.
2026-10-09: a popup over the screen holds that screen's film (COVER rows) while the popup's own film goes first,
an action film keeps its feature pressable, a film whose features leave closes unread, and copy stays inside the
device safe area.
2026-10-13: an open film follows a resolution change, copy keeps clear of the platform system buttons, and the
dungeon films point at the escape button that now carries the port clock."""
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
                                               'BuildShade', 'FrameHole', 'FillLabel', 'PlaceLabel', 'PlaceNoteColumn', 'PlaceArrow', 'SetRect',
                                               'OverlapArea', 'Inflate', 'FilmState', 'IsPathVisible', 'HookAction',
                                               'CloseHintKey', 'SafeBounds', 'PlaceCatchers', 'OnUpdate',
                                               'RaiseFilmToFront', 'HolePaddings', 'IsPopupWindowHole',
                                               'FollowLayout', 'CoverFilm'})
        self.lua = self.h.lua
        self.lua.execute('''
            o=_HelpOverlayLogic
            o._T={}
            Vector2=function(x,y) return {x=x,y=y} end
            TextHorizontalAlignmentOption={Left=1,Center=2,Right=4}
            TextVerticalAlignmentOption={Top=256,Middle=512}
            ButtonClickEvent='ButtonClickEvent'
            function ent(name, rect, visible)
                local e={name=name,Enable=true,EnabledInHierarchy=visible~=false,VisibleInHierarchy=true,
                    rect=rect,children={},UITransformComponent={RectSize={x=10,y=10},anchoredPosition={x=0,y=0},ZRotation=0}}
                function e:GetChildByName(n) return self.children[n] end
                function e:ConnectEvent(_, fn) self.clicked=fn return 'connection:'..self.name end
                return e
            end
            function child(parent, name)
                local c=ent(name)
                c.TextGUIRendererComponent={Text='',HorizontalAlignment=2,VerticalAlignment=512,Entity=c,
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
            -- 2026-10-11: the film's UI group moves to the last sibling so a raised overlay cannot cover it.
            uiRoot={Children={ToTable=function() return {1,2,3,4,5} end}}
            filmGroup={name='HelpOverlayUI',UIGroupComponent={},UITransformComponent={},Parent=uiRoot,
                rect={minX=-960,maxX=960,minY=-540,maxY=540}}
            root.Parent=filmGroup
            siblingMoves={};orderChecks=0;published={}
            _UILogic={SetSiblingIndex=function(_,t,i) table.insert(siblingMoves,i) end}
            _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function() orderChecks=orderChecks+1 return true end}
            _UIPresentationEventBusLogic={Publish=function(_,ch,kind,payload) table.insert(published,ch..'/'..kind..'/'..payload) end}
            o.CloseHint={Text=''}
            o.HelpButton=nil;o.DimButton=nil
            o.OpenScreen='';o.OpenKey='';o.IntroCardKey='';o.Shown={};o.MaxCallouts=8;o.ShadeTiles=48
            targets={
                ['/a']=ent('a',{minX=-500,maxX=-300,minY=100,maxY=200}),
                ['/b']=ent('b',{minX=-500,maxX=-300,minY=-200,maxY=-100}),
                ['/c']=ent('c',{minX=200,maxX=400,minY=0,maxY=50}),
                ['/hidden']=ent('hidden',{minX=0,maxX=10,minY=0,maxY=10},false)}
            o.Screens={DUNGEON_EXPEDITION={anchors={},nativeButtonPath='',covers={},callouts={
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
            _NoticePopupLogic={}
            finished={};skipped={};withdrawn={};opened={};pending='';queue=nil;queued=false
            helpKeys={DUNGEON_SELECT='DUNGEON_EXPEDITION'}
            _FeatureIntroCardLogic={
                PendingCardKeys=function() if queue~=nil then return queue end if pending=='' then return {} end return {pending} end,
                HelpKeyOf=function(_,k) return helpKeys[k] or 'NOPE' end,
                MarkOpened=function(_,k) table.insert(opened,k) end,
                FinishCard=function(_,k,read) table.insert(finished,k..':'..tostring(read)) end,
                WithdrawCard=function(_,k) table.insert(withdrawn,k) return queued end,
                SkipForSession=function(_,k) table.insert(skipped,k) end,
                HasNextPage=function(_,k) return (nextPages or {})[k]==true end,
                PageHelpKeys=function(_,k) return (pageKeys or {})[k] or {} end,
                DynamicTarget=function(_,path) return (dynamicTargets or {})[path] end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            _UIViewportLayoutLogic={CoverScreen=function() end}
            _UIPresentationMotionLogic={Play=function() end,PreparePreset=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            function box(e)
                local t=e.UITransformComponent
                return {minX=t.anchoredPosition.x-t.RectSize.x/2,maxX=t.anchoredPosition.x+t.RectSize.x/2,
                    minY=t.anchoredPosition.y-t.RectSize.y/2,maxY=t.anchoredPosition.y+t.RectSize.y/2}
            end
        ''')

    def test_a_dungeon_popup_window_is_lit_exactly_at_its_edge(self):
        # 2026-10-12: the 10px hole margin left a strip of the screen lit around the event/choice window.
        self.lua.execute("""
            local measured={
                {kind='LIGHT',callout={targetPath='/ui/M/ScreenRoot/NodeFunctionChoiceRoot/Window'},raw={minX=-520,maxX=520,minY=-280,maxY=280}},
                {kind='FRAME',callout={targetPath='/ui/M/ScreenRoot/EventRoot/Window'},raw={minX=-730,maxX=730,minY=-460,maxY=340}},
                {kind='ACTION',callout={targetPath='/ui/M/ScreenRoot/NodeFunctionChoiceRoot/Window/YesButton'},raw={minX=10,maxX=230,minY=-216,maxY=-128}},
                {kind='CALLOUT',callout={targetPath='/ui/M/ScreenRoot/Window'},raw={minX=-900,maxX=-800,minY=400,maxY=500}}}
            local pads=o:HolePaddings(measured,10)
            for i=1,2 do
                local p=pads[i]
                assert(p.l==0 and p.r==0 and p.t==0 and p.b==0, 'popup window keeps a margin: '..i)
            end
            assert(pads[3].l==10 and pads[3].t==10, 'a button inside the window lost its margin')
            assert(pads[4].l==10, 'a screen window is not a popup window')
        """)

    def test_action_hook_follows_replaced_dynamic_target(self):
        self.lua.execute("""
            local first=ent('first');first.ButtonComponent={}
            local second=ent('second');second.ButtonComponent={}
            local disconnected=0
            function first:DisconnectEvent(event,connection) disconnected=disconnected+1 self.clicked=nil end
            dynamicTargets={['/action']=first}
            o:HookAction('/action')
            dynamicTargets['/action']=second
            o:HookAction('/action')
            assert(disconnected==1, 'stale dynamic target retained its handler')
            assert(type(second.clicked)=='function', 'replacement target is not wired')
            o.OpenScreen='DUNGEON_EXPEDITION';o.OpenKey='DYNAMIC';o._T.actionPath='/action'
            second.clicked()
            assert(o.LastCloseReason=='ACTION')
        """)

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

    def test_film_stays_transparent_while_laid_out_and_reuses_an_unchanged_layout(self):
        self.lua.execute('''
            -- Layout can span frames: every label is placed while the film is invisible (2026-10-09).
            root.CanvasGroupComponent={GroupAlpha=1}
            local fills,seen,played=0,{},nil
            local fill=o.FillLabel
            o.FillLabel=function(self,...) fills=fills+1 table.insert(seen,root.CanvasGroupComponent.GroupAlpha) return fill(self,...) end
            _UIPresentationMotionLogic={PreparePreset=function(_,t,key) assert(key=='FADE_IN') t.CanvasGroupComponent.GroupAlpha=0 end,
                Play=function(_,t,key) played=key..':'..tostring(t.CanvasGroupComponent.GroupAlpha) end}
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            assert(fills>0 and played=='FADE_IN:0','the fade starts from its staged transparent frame')
            for _,alpha in ipairs(seen) do assert(alpha==0,'a label moved while the film was visible') end
            -- Reduced motion stages nothing: the film is hidden by hand and shown once laid out.
            o:Close('TAP');o._T.layoutSignature=nil;seen={};root.CanvasGroupComponent.GroupAlpha=1
            _UIPresentationMotionLogic.PreparePreset=function() end
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            for _,alpha in ipairs(seen) do assert(alpha==0,'reduced motion showed the layout') end
            assert(played=='FADE_IN:1' and root.CanvasGroupComponent.GroupAlpha==1)
            -- Reopening over an unchanged screen measures nothing; a moved feature lays out again.
            local first=box(root.children.Callout2.children.Label)
            o:Close('TAP');fills=0
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false) and fills==0,'unchanged film is laid out again')
            local again=box(root.children.Callout2.children.Label)
            assert(again.minX==first.minX and again.minY==first.minY)
            o:Close('TAP')
            targets['/c'].rect={minX=200,maxX=400,minY=-300,maxY=-250}
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false) and fills>0,'a moved feature keeps its old label spot')
        ''')

    def test_paged_card_writes_every_page_in_the_same_spot(self):
        # 2026-10-14 playtest: league welcome's 4 pages framed the same panel but each page's copy moved around.
        self.lua.execute('''
            targets['/panel']=ent('panel',{minX=-200,maxX=200,minY=-150,maxY=150})
            local bodies={'short.body','a.much.longer.page.two.body.that.wraps.over.several.lines.of.the.label.box.x','mid.length.page.three.body'}
            local keys={}
            for i,body in ipairs(bodies) do
                local key='LW_'..i
                table.insert(keys,key)
                o.Screens[key]={anchors={},nativeButtonPath='',covers={},callouts={
                    {targetPath='/panel',kind='FRAME'},
                    {targetPath='/panel',kind='NOTE',titleKey='page'..i..'.title',bodyKey=body}}}
            end
            local function openPage(i, paged)
                nextPages={LW=i<#keys}
                o._T.introCandidate=paged and 'LW' or nil
                assert(o:OpenHelp('LW_'..i, paged))
                o._T.introCandidate=nil
                local label=root.children.Callout2.children.Label
                local result={box=box(label),align=label.children.Body.TextGUIRendererComponent.HorizontalAlignment,
                    valign=label.children.Body.TextGUIRendererComponent.VerticalAlignment,
                    title=label.children.Title.TextGUIRendererComponent.Text}
                o:Close('TAP')
                return result
            end
            -- Unpaged, the copy is sized to each page and so moves (the reported behavior).
            local plainA,plainB=openPage(1,false),openPage(2,false)
            assert(plainA.box.minY~=plainB.box.minY or plainA.box.maxY~=plainB.box.maxY,'fixture does not reproduce the jump')
            pageKeys={LW=keys}
            local first=openPage(1,true)
            assert(first.valign==TextVerticalAlignmentOption.Top,'a shorter page starts under its title')
            for i=2,#keys do
                local page=openPage(i,true)
                assert(page.title=='page'..i..'.title','page copy is written')
                for _,edge in ipairs({'minX','maxX','minY','maxY'}) do
                    assert(page.box[edge]==first.box[edge],'page '..i..' moved its copy: '..edge)
                end
                assert(page.align==first.align)
            end
            -- The shared box fits the longest page.
            assert(first.box.maxY-first.box.minY>=plainB.box.maxY-plainB.box.minY)
            -- A single-page help afterwards keeps its fitted size and authored alignment.
            local plain=openPage(1,false)
            assert(plain.valign==TextVerticalAlignmentOption.Middle and plain.box.maxY-plain.box.minY==plainA.box.maxY-plainA.box.minY)
        ''')

    def test_topic_notes_on_one_feature_read_as_a_column_beside_it(self):
        # 2026-10-15: the league welcome's four pages over the same standings became four topics written at once.
        # They must read top to bottom in order in the empty space beside the panel, not scattered around it.
        self.lua.execute('''
            targets['/standings']=ent('standings',{minX=-930,maxX=340,minY=-390,maxY=390})
            local callouts={{targetPath='/standings',kind='FRAME'}}
            local bodies={'welcome to the league and what it is about',
                'thirty matches then rewards by rank and the top teams are promoted to the next tier of the league',
                'compete with other expeditions',
                'items become score but every match and season ends with refining stones scrolls and tokens to collect'}
            for i,body in ipairs(bodies) do
                table.insert(callouts,{targetPath='/standings',kind='NOTE',titleKey='topic'..i,bodyKey=body})
            end
            o.Screens.LW={anchors={},nativeButtonPath='',covers={},callouts=callouts}
            assert(o:OpenHelp('LW', true))
            local boxes={}
            for i=2,5 do
                local slot=root.children['Callout'..i]
                local label=slot.children.Label
                assert(slot.Enable and label.Enable,'topic '..(i-1)..' is shown')
                assert(label.children.Title.TextGUIRendererComponent.Text=='topic'..(i-1))
                assert(label.children.Body.TextGUIRendererComponent.HorizontalAlignment==TextHorizontalAlignmentOption.Left)
                assert(slot.children.Arrow.Enable,'each topic points at the standings')
                table.insert(boxes,box(label))
            end
            for i,b in ipairs(boxes) do
                assert(b.minX>=340+10+40,'topic '..i..' sits right of the standings: '..b.minX)
                assert(b.maxX<=960-16 and b.minY>=-540+16 and b.maxY<=540-16,'topic '..i..' leaves the screen')
                assert(b.minX==boxes[1].minX,'topics share one left edge')
                if i>1 then assert(boxes[i-1].minY-b.maxY>=40,'topic '..i..' is not below topic '..(i-1)..' with room') end
            end
            -- Spread over the panel's height rather than packed at its middle.
            assert(boxes[1].maxY-boxes[4].minY>600,'topics bunch up: '..(boxes[1].maxY-boxes[4].minY))
            -- With no room on either side, the notes fall back to being placed one by one (all still shown).
            o:Close('TAP')
            targets['/standings'].rect={minX=-940,maxX=940,minY=-390,maxY=390}
            assert(o:OpenHelp('LW', true))
            for i=2,5 do assert(root.children['Callout'..i].children.Label.Enable,'fallback topic '..(i-1)) end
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
            assert(siblingMoves[1]==5 and orderChecks==1,'the film group is raised above every sibling, notices kept on top')
            o:Close('TAP')
            assert(o.OpenScreen=='' and not root.Enable and o.LastCloseReason=='TAP')
            assert(#finished==0,'a plain replay never touches first-entry state')
            assert(published[1]=='TUTORIAL/SIGNAL/HELP_READ:DUNGEON_EXPEDITION' and #published==1,'a read film tells the tutorial')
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

    def test_a_raised_card_with_nothing_to_point_at_leaves_the_queue_unseen(self):
        self.lua.execute('''
            -- A popup's card whose popup never showed returns to its owner instead of being skipped for the session.
            pending='CHOICE_FARMING';queued=true
            for _=1,30 do o:OpenPendingIntro(0.1) end
            assert(withdrawn[1]=='CHOICE_FARMING' and #skipped==0,'withdrawn, not skipped')
        ''')

    def test_a_popup_over_the_screen_holds_its_film_and_its_own_film_goes_first(self):
        self.lua.execute('''
            -- Node arrival (2026-10-09): the arrival popup covers the map; the map film waits behind it while
            -- the popup's own film (pointing at its Yes button) opens.
            targets['/popup']=ent('popup',{minX=-460,maxX=460,minY=-250,maxY=250})
            targets['/yes']=ent('yes',{minX=-100,maxX=100,minY=-150,maxY=-60})
            targets['/yes'].ButtonComponent={}
            o.Screens['DUNGEON_EXPEDITION:NODE']={anchors={},nativeButtonPath='',covers={'/popup'},callouts={
                {targetPath='/c',titleKey='node.t',bodyKey='node.b'}}}
            o.Screens['DUNGEON_EXPEDITION:CHOICE']={anchors={},nativeButtonPath='',covers={},callouts={
                {targetPath='/yes',titleKey='yes.t',bodyKey='yes.b',action=true}}}
            helpKeys.NODE_CARD='DUNGEON_EXPEDITION:NODE';helpKeys.CHOICE_CARD='DUNGEON_EXPEDITION:CHOICE'
            assert(o:FilmState('DUNGEON_EXPEDITION:NODE')=='COVERED')
            assert(not o:OpenHelp('DUNGEON_EXPEDITION:NODE', true),'never explains the screen under a popup')
            queue={'NODE_CARD','CHOICE_CARD'}
            o:OpenPendingIntro(0.1)
            assert(o.IntroCardKey=='CHOICE_CARD' and o.OpenKey=='DUNGEON_EXPEDITION:CHOICE','the popup film opens first')
            o:Close('TAP')
            -- Still covered: the node film keeps waiting without spending its 3s give-up budget.
            queue={'NODE_CARD'}
            for _=1,50 do o:OpenPendingIntro(0.1) end
            assert(o.OpenScreen=='' and #skipped==0 and #withdrawn==0,'a covered film waits for the popup')
            targets['/popup'].EnabledInHierarchy=false
            targets['/yes'].EnabledInHierarchy=false
            o:OpenPendingIntro(0.1)
            assert(o.IntroCardKey=='NODE_CARD','the screen film opens once the popup closed')
            -- A notice popup covers every film the same way.
            o:Close('TAP')
            _NoticePopupLogic.PopupRoot={Enable=true}
            assert(o:FilmState('DUNGEON_EXPEDITION:NODE')=='COVERED')
        ''')

    def test_an_action_film_keeps_its_feature_pressable(self):
        self.lua.execute('''
            targets['/yes']=ent('yes',{minX=-100,maxX=100,minY=-150,maxY=-60})
            targets['/yes'].ButtonComponent={}
            for _,side in ipairs({'CatchTop','CatchBottom','CatchLeft','CatchRight'}) do child(root,side).Enable=false end
            o.DimButton={Entity=ent('dim')}
            o.Screens['DUNGEON_EXPEDITION:CHOICE']={anchors={},nativeButtonPath='',covers={},callouts={
                {targetPath='/yes',titleKey='yes.t',bodyKey='yes.b',action=true}}}
            helpKeys.CHOICE_CARD='DUNGEON_EXPEDITION:CHOICE'
            pending='CHOICE_CARD'
            o:OpenPendingIntro(0.1)
            assert(o.IntroCardKey=='CHOICE_CARD')
            assert(not o.DimButton.Entity.Enable,'the full-screen tap catcher gives way')
            assert(o.CloseHint.Text=='ui.p2.common.help.action_hint','asks for the press')
            local hole={minX=-110,maxX=110,minY=-160,maxY=-50}
            local boxes={}
            for _,side in ipairs({'CatchTop','CatchBottom','CatchLeft','CatchRight'}) do
                local c=root.children[side]
                assert(c.Enable,side..' frames the hole')
                assert(o:OverlapArea(box(c),hole)==0,side..' must not cover the pressable feature')
                table.insert(boxes,box(c))
            end
            -- Every point of the screen outside the hole lands on a catcher.
            for x=-955,955,35 do for y=-535,535,35 do
                local inHole=x>hole.minX and x<hole.maxX and y>hole.minY and y<hole.maxY
                if not inHole then
                    local caught=false
                    for _,b in ipairs(boxes) do
                        if x>=b.minX and x<=b.maxX and y>=b.minY and y<=b.maxY then caught=true end
                    end
                    assert(caught,'a tap at '..x..','..y..' must still close the film')
                end
            end end
            -- Pressing the feature closes the film as read; the press itself reaches the button.
            targets['/yes'].clicked()
            assert(o.OpenScreen=='' and o.LastCloseReason=='ACTION' and finished[1]=='CHOICE_CARD:true')
            assert(o.DimButton.Entity.Enable,'the plain tap catcher returns for the next film')
            -- The hook stays wired but acts only for its own open film.
            targets['/yes'].clicked()
            assert(#finished==1)
            o:OpenHelp('DUNGEON_EXPEDITION', false)
            for _,side in ipairs({'CatchTop','CatchBottom','CatchLeft','CatchRight'}) do
                assert(not root.children[side].Enable,'a plain film hides the catchers')
            end
            assert(o.CloseHint.Text=='ui.p2.common.help.close_hint')
        ''')

    def test_a_film_whose_features_leave_closes_unread(self):
        self.lua.execute('''
            targets['/yes']=ent('yes',{minX=-100,maxX=100,minY=-150,maxY=-60})
            targets['/yes'].ButtonComponent={}
            o.Screens['DUNGEON_EXPEDITION:CHOICE']={anchors={},nativeButtonPath='',covers={},callouts={
                {targetPath='/yes',titleKey='yes.t',bodyKey='yes.b',action=true}}}
            helpKeys.CHOICE_CARD='DUNGEON_EXPEDITION:CHOICE'
            pending='CHOICE_CARD'
            o.PollElapsed=0
            o:OnUpdate(0.2)
            assert(o.IntroCardKey=='CHOICE_CARD')
            -- The arrival popup closed some other way (a server update): the film drops, the card stays unseen.
            targets['/yes'].EnabledInHierarchy=false
            pending=''
            o:OnUpdate(0.2)
            assert(o.OpenScreen=='' and o.LastCloseReason=='GONE' and finished[1]=='CHOICE_CARD:false')
            assert(#published==0,'an unread film never counts as read')
        ''')

    def test_a_film_shown_long_enough_counts_as_seen_when_taken_down(self):
        # 2026-10-12: a film that stayed up for seconds and was then taken down by a popup or transition returned on
        # the next node of the same kind; past SeenAfterSeconds it is finished as read (no HELP_READ signal).
        self.lua.execute('''
            targets['/yes']=ent('yes',{minX=-100,maxX=100,minY=-150,maxY=-60})
            targets['/yes'].ButtonComponent={}
            o.Screens['DUNGEON_EXPEDITION:CHOICE']={anchors={},nativeButtonPath='',covers={},callouts={
                {targetPath='/yes',titleKey='yes.t',bodyKey='yes.b',action=true}}}
            helpKeys.CHOICE_CARD='DUNGEON_EXPEDITION:CHOICE'
            pending='CHOICE_CARD'
            o.PollElapsed=0
            o:OnUpdate(0.2)
            assert(o.IntroCardKey=='CHOICE_CARD' and o.OpenSeconds==0)
            for _=1,30 do o:OnUpdate(0.1) end
            assert(o.OpenSeconds>=o.SeenAfterSeconds)
            targets['/yes'].EnabledInHierarchy=false
            pending=''
            o:OnUpdate(0.2)
            assert(o.LastCloseReason=='GONE' and finished[1]=='CHOICE_CARD:true', tostring(finished[1]))
            assert(#published==0,'only a tap or the action publishes HELP_READ')
        ''')

    def test_copy_and_close_hint_stay_inside_the_safe_area(self):
        self.lua.execute('''
            -- A notched phone: the help group's root is the safe area, the film still covers the whole screen.
            local group=ent('group',{minX=-860,maxX=860,minY=-480,maxY=500})
            group.UIGroupComponent={}
            root.Parent=group
            o.CloseHint={Text='tap anywhere to close',GetPreferredWidth=function(t, s) return 12*#s end,Entity=ent('hint')}
            targets['/edge']=ent('edge',{minX=-950,maxX=-880,minY=-530,maxY=-470})
            o.Screens.DUNGEON_EXPEDITION.callouts={
                {targetPath='/edge',titleKey='edge',bodyKey='a feature in the unsafe corner'},
                {targetPath='/c',titleKey='c',bodyKey='a feature in the middle'}}
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            for i=1,2 do
                local b=box(root.children['Callout'..i].children.Label)
                assert(b.minX>=-860 and b.maxX<=860 and b.minY>=-480 and b.maxY<=500,'label '..i..' leaves the safe area')
            end
            local hint=o.CloseHint.Entity.UITransformComponent.anchoredPosition
            assert(hint.x==0 and hint.y==34+(-480)+540,'close hint sits above the safe bottom')
        ''')

    def test_an_open_film_follows_a_resolution_change(self):
        self.lua.execute('''
            covers=0
            _UIViewportLayoutLogic={CoverScreen=function() covers=covers+1 end}
            _UILogic.ScreenWidth=1920;_UILogic.ScreenHeight=1080
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            local opened=covers
            assert(opened>=1,'opening covers the screen')
            local function top() return root.children.Callout2.children.Top.UITransformComponent.anchoredPosition.y end
            local before=top()
            o:FollowLayout()
            assert(covers==opened,'an unchanged screen is not re-covered')
            -- The window grows and the screen under the film re-lays out: the hole moves with its feature.
            _UILogic.ScreenWidth=2560
            targets['/c'].rect={minX=200,maxX=400,minY=-300,maxY=-250}
            o:FollowLayout()
            assert(covers>opened,'a new screen size re-covers the film and its tap catcher')
            assert(top()~=before,'the highlight frame follows its feature')
        ''')

    def test_polling_never_starts_a_pass_over_one_still_running(self):
        # 2026-10-14: one pass spans several frames (measuring copy yields) with the signature empty meanwhile; the
        # 0.1s poll started up to 19 overlapping passes per open, so the labels kept jumping after the fade-in.
        self.lua.execute('''
            _UILogic.ScreenWidth=1920;_UILogic.ScreenHeight=1080
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            assert(o._T.layoutBusy==false,'a finished pass releases the film')
            local function top() return root.children.Callout2.children.Top.UITransformComponent.anchoredPosition.y end
            local before=top()
            targets['/c'].rect={minX=200,maxX=400,minY=-300,maxY=-250}
            o._T.layoutBusy=true
            o:FollowLayout()
            assert(top()==before,'a poll during a running pass leaves its placement alone')
            o._T.layoutBusy=false
            o:FollowLayout()
            assert(top()~=before,'the next poll after the pass re-measures the moved feature')
        ''')

    def test_copy_keeps_clear_of_the_platform_system_buttons(self):
        self.lua.execute('''
            -- The platform buttons are placed exactly where this feature's copy lands by default.
            local chrome={minX=800,maxX=950,minY=100,maxY=210}
            targets['/corner']=ent('corner',{minX=600,maxX=900,minY=250,maxY=400})
            o.Screens.DUNGEON_EXPEDITION.callouts={{targetPath='/corner',titleKey='bag',bodyKey='everything found in the dungeon'}}
            local function overlaps()
                local b=box(root.children.Callout1.children.Label)
                return b.maxX>chrome.minX and b.minX<chrome.maxX and b.maxY>chrome.minY and b.minY<chrome.maxY
            end
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            assert(overlaps(),'fixture: without the buttons the copy would sit in that corner')
            o:Close('TEST');o._T.layoutSignature=nil
            targets['/ui/MakerSystemOverlayUI/SystemIcons']=ent('chrome',chrome)
            assert(o:OpenHelp('DUNGEON_EXPEDITION', false))
            assert(not overlaps(),'copy moves out from under the system buttons')
        ''')

    def test_dungeon_films_point_at_the_escape_button_port_clock(self):
        import csv
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/HelpOverlayData.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = [r for r in csv.DictReader(f) if r['enabled'] == 'true']
        self.assertFalse([r for r in rows if 'PortStatusBadge' in r['targetPath']],
                         'the header port badge is always hidden; no live film row may point at it')
        escape = '/ui/ManualExplorationUI/ScreenRoot/Window/CommandPanel/EscapeButton'
        for key in ('MANUAL_DUNGEON', 'MANUAL_DUNGEON:DUNGEON_TIME', 'MANUAL_DUNGEON:NODE_REST'):
            self.assertTrue([r for r in rows if r['screenKey'] == key and escape in r['targetPath'].split('|')], key)
        clock = [r for r in rows if r['screenKey'] == 'MANUAL_DUNGEON' and r['targetPath'].endswith('HeaderStatus/ClosureChip')]
        self.assertEqual(1, len(clock), 'the "?" film explains the closure clock at the top of the map')

if __name__ == '__main__':
    unittest.main(verbosity=2)
