"""Common UI lifetimes execute authored mLua with explicit native ports."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, method_bodies


class SharedOverlayLifetime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.lua.execute('Vector2=function(x,y) return {x=x,y=y} end')
        cls.h.load_class('UIMotionOverlayPresenterLogic')
        cls.h.load_class('UIPresentationWidgetMotionLogic')
        cls.h.load_class('UISlider')
        cls.h.load_class('UIPaginationItem')
        cls.h.load_class('UIPagination')
        cls.h.load_class('UICenteredPagination', {
            'GetOuterPagesToShow', 'CalculatePagesToShow', 'UpdateEllipsis',
            'SetTotalPagesToShow', 'SetOuterPagesToShow', 'SetUseEllipsis'})
        cls.h.load_class('UIFilledProgressBar')
        cls.h.load_class('UIMotionSequenceSupportLogic')
        cls.h.load_class('UIMotionRunnerSupportLogic', {
            'Ease', 'EnsureLedger', 'ResolveCanvas', 'Capture', 'Restore',
            'ReleasePending', 'ClearKey', 'Cancel', 'Prepare', 'ApplyFrame'})
        cls.h.load_class('UIProgressiveFillLogic')
        cls.h.load_class('UIPopupDimLayoutLogic')
        cls.h.load_class('NoticePopupLogic')
        cls.h.load_class('NoticeQueuePolicyLogic')
        cls.h.load_class('ToastPresenterLogic')
        cls.h.load_class('UIAudioFeedbackLogic')
        # Extract the authored handler body; only its declaration is adapted for the host method extractor.
        audio_source = (Path(__file__).resolve().parents[4] /
                        'RootDesk/MyDesk/Shared/Presentation/UIAudioFeedbackLogic.mlua').read_text(encoding='utf-8-sig')
        audio_source = audio_source.replace('handler OnMouseScroll(MouseScrollEvent event)',
                                            'method void OnMouseScroll(MouseScrollEvent event)')
        scroll_body = next(body for name, _, body in method_bodies(audio_source) if name == 'OnMouseScroll')
        cls.h.classes['UIAudioFeedbackLogic']['OnMouseScroll'] = cls.h.lua.eval(
            'function(self,event)\n' + scroll_body + '\nend')
        cls.h.load_class('UIMotionLogic', {'CountUp', 'CancelCountUp'})
        cls.h.load_class('UIRollingNumberTickerLogic')
        cls.h.load_class('UIInteractionFeedbackLogic')
        cls.h.load_class('UICompoundButton')
        cls.h.load_class('UICompoundButtonGroup')
        cls.h.load_class('DimensionCrystalTooltipPresenterLogic')
        cls.h.load_class('UIStyleToggle')
        cls.h.load_class('UIStyleCheckBox')
        cls.h.load_class('UIStyleRadioButton')
        cls.h.load_class('UIStyleSwitch')
        cls.h.load_class('RewardAcquireOverlayLogic')
        cls.h.load_class('BossVictoryOverlayLogic')
        cls.h.load_class('RecruitRevealUILogic')
        toast_source = (Path(__file__).resolve().parents[4] /
                        'RootDesk/MyDesk/Shared/UIShell/Screen/MaplestoryToast.mlua').read_text(encoding='utf-8-sig')
        refresh_body = next(body for name, _, body in method_bodies(toast_source) if name == 'ChangeArgs')
        cls.h.lua.globals().authoredToastChangeArgs = cls.h.lua.eval(
            'function(self,informArgs)\n' + refresh_body + '\nend')
        cls.h.lua.globals().authoredMotionFacade = cls.h.classes['UIMotionLogic']
        cls.h.lua.globals().authoredProgressRunner = cls.h.classes['UIMotionRunnerSupportLogic']

    def setUp(self):
        self.h.lua.globals()._UIInteractionFeedbackLogic = self.h.classes['UIInteractionFeedbackLogic']
        self.h.lua.execute('''
            v=_UIMotionOverlayPresenterLogic
            v.NoticeTimerId=0; v.SkillCardTimerId=0; v.BurstTimerId=0; v.RewardDeferTimerId=0
            _TimerService={next=0,callbacks={},cleared={},fail=false,
                SetTimerOnce=function(self,fn)
                    if self.fail then return 0 end
                    self.next=self.next+1; self.callbacks[self.next]=fn; return self.next end,
                ClearTimer=function(self,id) self.cleared[id]=true end}
            _TimerService.SetTimerRepeat=_TimerService.SetTimerOnce
            v.BannerRoot={Enable=false}; v.BannerLabel={}
            v.SkillCardRoot={Enable=false}; v.SkillCardName={}
            v.SkillCardPortrait={Entity={}}
            v.RewardBurstRoot={Enable=false}
            stops=0; plays=0; hides=0
            v.SparkleParticle={SpriteRUID='configured',Play=function() plays=plays+1 end,
                Stop=function() stops=stops+1 end}
            _UIMotionLogic={Play=function() end,Hide=function() hides=hides+1 end,
                CountUp=authoredMotionFacade.CountUp,CancelCountUp=authoredMotionFacade.CancelCountUp}
            _UIPresentationRuleCatalogLogic={GetNumber=function() return .2 end}
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            _UtilLogic.ElapsedSeconds=0
            reduced=false
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced end}
            w=_UIPresentationWidgetMotionLogic
            w:OnBeginPlay()
            target={Id='portrait',Enable=true,EnabledInHierarchy=true,
                UITransformComponent={UIScale=Vector3(1,1,1),anchoredPosition=Vector2(10,20)},
                SpriteGUIRendererComponent={Color=Color(1,1,1,1)}}
            SliderValueChangedEvent={}; ButtonClickEvent={}; ButtonStateChangeEvent={}
            ButtonPressedEvent={}
            _UICompoundButtonStyleLogic={GetPressMotionOwnerTypeName=function() return 'script.UICompoundButton' end}
            _UIMotionLogic.IsPlaying=function() return false end
            cues=0; _AudioCueLogic={Play=function() cues=cues+1 end}
            f=_UIInteractionFeedbackLogic
            f.Wired={}; f.WiredCount=0
            _UICompoundButton.ButtonGroup=nil
            UITouchEnterEvent={}; UITouchExitEvent={}
            function eventEntity(component)
                local e={bindings={}}
                function e:ConnectEvent(event,fn)
                    local h={event=event,fn=fn,component=component}
                    self.bindings[h]=true; return h
                end
                function e:DisconnectEvent(event,h)
                    assert(h.event==event); self.bindings[h]=nil
                end
                function e:Fire(event)
                    for h in pairs(self.bindings) do if h.event==event then h.fn(h.component,{}) end end
                end
                function e:Count() local n=0; for _ in pairs(self.bindings) do n=n+1 end; return n end
                function e:GetComponent() return nil end
                return e
            end
        ''')

    def check(self, body):
        self.h.lua.execute(body)

    def prepare_toast_queue(self):
        # Both presenter and MaplestoryToast.ChangeArgs bodies execute; rendering/tweens remain native ports.
        self.check('''
            table.clear=function(value) for key in pairs(value) do value[key]=nil end end
            toast=setmetatable({_T={},Queue={},AdvanceTimer=0,IsShowing=false,ActiveDedupeKey=''},
                {__index=_ToastPresenterLogic})
            shownToasts={}; toastHides=0; toastUpdates=0
            _MaplestoryToast={FadeInDuration=.1,FadeOutDuration=.2,
                UseFading=true,InformText={},Toast={Enable=false,Parent={},CanvasGroupComponent={}},
                FadeOutTweener={Restart=function() toastUpdates=toastUpdates+1 end},
                ResizeUI=function() end,MergeSentenceWithArgs=function(_,args) return tostring(args[1] or '') end,
                Show=function(self,message,args,color,duration)
                    self.Duration=duration; self.FadeOutTweener.Delay=self.FadeInDuration+duration
                    table.insert(shownToasts,{message=message,args=args,duration=duration}) end,
                ChangeArgs=authoredToastChangeArgs,
                Hide=function() toastHides=toastHides+1 end}
            _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function() end}
            toast:OnBeginPlay(); toastHides=0
            toast:ShowText('first',{},'INFO','first',2.4)
        ''')

    def test_toast_dedup_refresh_renews_queue_deadline_without_new_display(self):
        self.prepare_toast_queue()
        self.check('''
            local id=toast.AdvanceTimer; local old=_TimerService.callbacks[id]
            toast:ShowText('next',{},'INFO','next',2.4)
            toast:ShowText('ignored-template',{7},'ERROR','first',20)
            local renewed=toast.AdvanceTimer
            assert(renewed~=id and _TimerService.cleared[id] and #shownToasts==1 and toastUpdates==1)
            assert(_MaplestoryToast.InformText.Text=='7' and _MaplestoryToast.Duration==2.4)
            old(); assert(toast.IsShowing and toast.ActiveDedupeKey=='first' and toast.AdvanceTimer==renewed)
            _TimerService.callbacks[renewed]()
            assert(toast.ActiveDedupeKey=='next' and shownToasts[2].message=='next')
        ''')

    def test_toast_old_advance_cannot_consume_replacement_after_clear(self):
        self.prepare_toast_queue()
        self.check('''
            local old=_TimerService.callbacks[toast.AdvanceTimer]
            toast:Clear(); toast:ShowText('new',{},'SUCCESS','new',2.4)
            local current=toast.AdvanceTimer
            old()
            assert(toast.IsShowing and toast.ActiveDedupeKey=='new' and toast.AdvanceTimer==current)
        ''')

    def test_toast_begin_releases_old_timer_before_reinitializing(self):
        self.prepare_toast_queue()
        self.check('''
            local id=toast.AdvanceTimer; local old=_TimerService.callbacks[id]
            toast:OnBeginPlay()
            assert(_TimerService.cleared[id] and toastHides==1 and not toast.IsShowing)
            toast:ShowText('new',{},'INFO','new',2.4); local current=toast.AdvanceTimer
            old(); assert(toast.IsShowing and toast.AdvanceTimer==current and toast.ActiveDedupeKey=='new')
        ''')

    def test_toast_end_releases_presentation_and_fences_advance(self):
        self.prepare_toast_queue()
        self.check('''
            toast:ShowText('queued',{},'INFO','queued',2.4)
            local id=toast.AdvanceTimer; local old=_TimerService.callbacks[id]
            toast:OnEndPlay(); old()
            assert(_TimerService.cleared[id] and toastHides==1 and not toast.IsShowing)
            assert(toast.AdvanceTimer==0 and #toast.Queue==0 and #shownToasts==1)
        ''')

    def test_toast_failed_timer_reservation_does_not_leave_showing_queue_stuck(self):
        self.prepare_toast_queue()
        self.check('''
            toast:Clear(); _TimerService.fail=true; toastHides=0
            toast:ShowText('failed',{},'ERROR','failed',2.4)
            assert(not toast.IsShowing and toast.AdvanceTimer==0 and toast.ActiveDedupeKey=='')
            assert(toastHides==1)
        ''')

    def test_toast_backlog_cap_fifo_duration_floor_and_active_dedup_are_preserved(self):
        self.prepare_toast_queue()
        self.check('''
            for i=1,10 do toast:ShowText(tostring(i),{},'INFO',tostring(i),.1) end
            assert(#toast.Queue==8 and toast.Queue[1].message=='3' and toast.Queue[8].message=='10')
            _TimerService.callbacks[toast.AdvanceTimer]()
            assert(shownToasts[2].message=='3' and shownToasts[2].duration==.8)
            assert(toast.ActiveDedupeKey=='3' and #toast.Queue==7)
        ''')

    def prepare_centered_pages(self):
        # Component inheritance and rendered cell entities are host ports; range/ellipsis/selection bodies are authored.
        self.check('''
            pages=setmetatable({CurrentPage=1,TotalPages=10,TotalPagesToShow=7,OuterPagesToShow=1,
                UseEllipsis=true,PaginationItems={},UpdatePagination=function() end},
                {__index=function(_,key) return _UICenteredPagination[key] or _UIPagination[key] end})
            function buildPageCells()
                pages.PaginationItems={}
                for _,number in ipairs(pages:CalculatePagesToShow()) do
                    local cell={PageNumber=number,Ellipsis=false}
                    table.insert(pages.PaginationItems,{Enable=true,UIPaginationItem=cell})
                end
                pages:UpdateEllipsis()
            end
        ''')

    def test_centered_pages_public_configuration_keeps_a_bounded_unique_current_window(self):
        self.prepare_centered_pages()
        self.check('''
            for total=1,24 do
                pages.TotalPages=total
                for visible=1,9 do
                    pages:SetTotalPagesToShow(visible)
                    for outer=0,8 do
                        pages:SetOuterPagesToShow(outer)
                        for _,ellipsis in ipairs({true,false}) do
                            pages:SetUseEllipsis(ellipsis)
                            for current=1,total do
                                pages.CurrentPage=current
                                local list=pages:CalculatePagesToShow(); local found=false; local previous=0
                                assert(#list==math.min(total,visible),'visible window count')
                                for _,number in ipairs(list) do
                                    assert(number>previous and number<=total,'unique ascending valid pages')
                                    previous=number; found=found or number==current
                                end
                                assert(found,'current page must be represented')
                                assert(pages.OuterPagesToShow==outer and pages.TotalPagesToShow==visible)
                            end
                        end
                    end
                end
            end
        ''')

    def test_centered_pages_ellipsis_never_hides_the_only_current_middle_cell(self):
        self.prepare_centered_pages()
        self.check('''
            pages.TotalPages=20
            for _,visible in ipairs({1,2,3,5,7}) do
                pages:SetTotalPagesToShow(visible)
                pages:SetOuterPagesToShow(math.floor(visible/2))
                for current=1,pages.TotalPages do
                    pages.CurrentPage=current; buildPageCells()
                    local selected=pages:GetSelectedItem()
                    assert(selected~=nil and selected.UIPaginationItem.PageNumber==current)
                    assert(not selected.UIPaginationItem.Ellipsis)
                end
            end
        ''')

    def test_centered_pages_default_window_and_gap_markers_remain_unchanged(self):
        self.prepare_centered_pages()
        self.check('''
            pages.TotalPages=20; pages.CurrentPage=10
            local list=pages:CalculatePagesToShow()
            assert(table.concat(list,',')=='1,8,9,10,11,12,20')
            buildPageCells()
            for index,item in ipairs(pages.PaginationItems) do
                assert(item.UIPaginationItem.Ellipsis==(index==2 or index==6))
            end
            assert(pages:GetSelectedItem().UIPaginationItem.PageNumber==10)
            pages.TotalPages=3; pages.CurrentPage=2; buildPageCells()
            assert(#pages.PaginationItems==3)
            for _,item in ipairs(pages.PaginationItems) do assert(not item.UIPaginationItem.Ellipsis) end
        ''')

    def prepare_notice(self):
        # Render/layout and native events are ports; FIFO policy and completion/lifecycle bodies are authored.
        self.check('''
            notice=setmetatable({_T={},SessionGeneration=0,TransitionTimerId=0,NoticeQueue={},
                IsShowing=false,IsTransitioning=false,PopupRoot={Enable=false,CanvasGroupComponent={GroupAlpha=1}},
                MessageEntity={},OkEntity={},CancelEntity={},
                Initialize=function() end,ApplyLayout=function() end,RenderReceipt=function() end},
                {__index=_NoticePopupLogic})
            _UIMotionLogic.Cancel=function() end
            _UIMotionLogic.PlayTuned=function() end
            _UIMotionLogic.Show=function(_,root) root.Enable=true end
            _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function() end}
            notice:OnBeginPlay()
            confirmed=0
            assert(notice:ShowNotice({message='first',reason='FIRST',onConfirm=function() confirmed=confirmed+1 end}))
        ''')

    def test_informational_auto_close_starts_when_presented_and_never_accepts_choices(self):
        self.prepare_notice()
        self.check('''
            assert(_NoticeQueuePolicyLogic:Normalize({message='choice',autoCloseSeconds=3,
                onConfirm=function()end}).autoCloseSeconds==0)
            notice:ShowNotice({message='food',reason='FOOD',autoCloseSeconds=3})
            notice:OnUpdate(100)
            assert(notice.CurrentNotice.reason=='FIRST' and confirmed==0)
            notice:HandleConfirm();_TimerService.callbacks[notice.TransitionTimerId]()
            assert(notice.CurrentNotice.reason=='FOOD' and notice.AutoCloseRemaining==3)
            notice:OnUpdate(2.9);assert(not notice.IsTransitioning)
            notice:OnUpdate(.2);assert(notice.IsTransitioning)
            _TimerService.callbacks[notice.TransitionTimerId]()
            assert(notice.CurrentNotice==nil and not notice.PopupRoot.Enable and confirmed==1)
            notice:ShowNotice({message='later',reason='LATER'})
            notice:OnUpdate(100);assert(notice.IsShowing and not notice.IsTransitioning)
        ''')

    def test_notice_failed_timer_reservation_completes_and_advances_fifo(self):
        self.prepare_notice()
        self.check('''
            notice:ShowNotice({message='next',reason='NEXT'})
            _TimerService.fail=true
            notice:HandleConfirm()
            assert(confirmed==1 and notice.CurrentNotice.reason=='NEXT')
            assert(not notice.IsTransitioning and notice.TransitionTimerId==0)
        ''')

    def test_notice_completed_timer_cannot_repeat_callback_or_skip_next_notice(self):
        self.prepare_notice()
        self.check('''
            notice:ShowNotice({message='next',reason='NEXT'})
            notice:HandleConfirm()
            local complete=_TimerService.callbacks[notice.TransitionTimerId]
            complete(); complete()
            assert(confirmed==1 and notice.CurrentNotice.reason=='NEXT' and notice.IsShowing)
        ''')

    def test_notice_reset_old_timer_cannot_clear_new_completion_timer(self):
        self.prepare_notice()
        self.check('''
            notice:HandleConfirm(); local old=_TimerService.callbacks[notice.TransitionTimerId]
            notice:ResetSession('SHOW_BASE')
            notice:ShowNotice({message='new',reason='NEW'})
            notice:HandleConfirm(); local current=notice.TransitionTimerId
            old()
            assert(notice.TransitionTimerId==current and notice.IsTransitioning and confirmed==0)
            _TimerService.callbacks[current]()
            assert(not notice.IsShowing and notice.TransitionTimerId==0)
        ''')

    def test_notice_end_and_restart_do_not_reuse_old_completion_generation(self):
        self.prepare_notice()
        self.check('''
            notice:HandleConfirm(); local old=_TimerService.callbacks[notice.TransitionTimerId]
            notice:OnEndPlay(); notice:OnBeginPlay()
            notice:ShowNotice({message='new',reason='NEW'})
            notice:HandleConfirm(); local current=notice.TransitionTimerId
            old()
            assert(confirmed==0 and notice.CurrentNotice.reason=='NEW' and notice.TransitionTimerId==current)
        ''')

    def test_notice_begin_releases_pending_timer_and_end_parks_popup(self):
        self.prepare_notice()
        self.check('''
            notice:HandleConfirm(); local id=notice.TransitionTimerId
            notice:OnBeginPlay()
            assert(_TimerService.cleared[id] and not notice.PopupRoot.Enable)
            notice:ShowNotice({message='new',reason='NEW'})
            notice:OnEndPlay()
            assert(not notice.PopupRoot.Enable and not notice.IsShowing and notice.CurrentNotice==nil)
            _TimerService.callbacks[id](); assert(confirmed==0)
        ''')

    def test_notice_callback_reentry_queues_deduplicated_followup_after_timer_release(self):
        self.prepare_notice()
        self.check('''
            notice.CurrentNotice.onConfirm=function()
                assert(notice.TransitionTimerId==0)
                confirmed=confirmed+1
                notice:ShowNotice({message='followup',reason='FOLLOWUP',dedupKey='followup'})
                notice:ShowNotice({message='followup',reason='FOLLOWUP',dedupKey='followup'})
            end
            notice:HandleConfirm(); _TimerService.callbacks[notice.TransitionTimerId]()
            assert(confirmed==1 and notice.CurrentNotice.reason=='FOLLOWUP' and #notice.NoticeQueue==0)
            assert(not notice.IsTransitioning and notice.PopupRoot.Enable)
        ''')

    def test_confirmed_keep_once_notice_is_retired_before_return_navigation(self):
        self.prepare_notice()
        self.check('''
            notice.CurrentNotice.resetPolicy='KEEP_ONCE'
            rewardOverlays=0
            notice.CurrentNotice.onConfirm=function()
                rewardOverlays=rewardOverlays+1
                assert(notice.CurrentNotice==nil and not notice.IsShowing)
                notice:ResetSession('OPEN_PRODUCT_HOME')
            end
            notice:HandleConfirm()
            local complete=_TimerService.callbacks[notice.TransitionTimerId]
            complete();complete();notice:HandleConfirm()
            assert(rewardOverlays==1 and notice.CurrentNotice==nil)
            assert(not notice.PopupRoot.Enable and #notice.NoticeQueue==0)
        ''')

    def test_notice_route_reset_inside_callback_retains_keep_once_without_old_advance(self):
        self.prepare_notice()
        self.check('''
            notice:ShowNotice({message='keep',reason='KEEP',resetPolicy='KEEP_ONCE'})
            notice:ShowNotice({message='drop',reason='DROP'})
            notice.CurrentNotice.onConfirm=function() notice:ResetSession('SHOW_BASE') end
            notice:HandleConfirm(); _TimerService.callbacks[notice.TransitionTimerId]()
            assert(notice.CurrentNotice.reason=='KEEP' and notice.CurrentNotice.resetPolicy=='DROP')
            assert(#notice.NoticeQueue==0 and notice.IsShowing and not notice.IsTransitioning)
            notice:ResetSession('SHOW_BASE'); assert(not notice.IsShowing and not notice.PopupRoot.Enable)
        ''')

    def test_notice_confirm_without_callback_never_runs_cancel_action(self):
        self.prepare_notice()
        self.check('''
            cancelled=0
            notice.CurrentNotice.onConfirm=nil
            notice.CurrentNotice.onCancel=function() cancelled=cancelled+1 end
            notice:HandleConfirm(); _TimerService.callbacks[notice.TransitionTimerId]()
            assert(cancelled==0 and not notice.IsShowing)
            notice:ShowNotice({message='cancel',reason='CANCEL',onConfirm=function() confirmed=confirmed+1 end,
                onCancel=function() cancelled=cancelled+1 end})
            notice:HandleCancel(); _TimerService.callbacks[notice.TransitionTimerId]()
            assert(cancelled==1 and confirmed==0 and not notice.IsShowing)
        ''')

    def prepare_audio_observer(self):
        self.check('''
            audio=_UIAudioFeedbackLogic
            audio.Bound={}; audio.Pending={}; audio.Started=false
            wires=0; unwires=0
            _UIInteractionFeedbackLogic={Wire=function() wires=wires+1 end,
                Unwire=function() unwires=unwires+1 end}
            EntityAddChildrenEvent={}; EntityEndPlayEvent={}
            UITouchDownEvent={}; UITouchBeginDragEvent={}; UITouchUpEvent={}
            TextInputSubmitEvent={}; TextInputEndEditEvent={}
            function audioEntity(id)
                local e=eventEntity()
                e.Id=id; e.Name=id; e.EnabledInHierarchy=true; e.UITouchReceiveComponent={}
                e.Children={ToTable=function() return {} end}
                return e
            end
            function audioCallback(e,event)
                for subscription in pairs(e.bindings) do
                    if subscription.event==event then return subscription.fn end
                end
            end
            audioTarget=audioEntity('target')
            cues=0
        ''')

    def test_audio_observer_old_input_callbacks_cannot_emit_after_unbind(self):
        self.prepare_audio_observer()
        self.check('''
            local e=audioTarget; audio:BindTree(e)
            local hover=audioCallback(e,UITouchEnterEvent)
            local up=audioCallback(e,UITouchUpEvent)
            local added=audioCallback(e,EntityAddChildrenEvent)
            hover({}); assert(cues==1)
            audio:Unbind(e.Id)
            hover({}); up({}); added({AddedChildren=audioEntity('stale-child')})
            assert(cues==1 and #audio.Pending==0 and e:Count()==0)
        ''')

    def test_audio_observer_end_event_uses_captured_identity_after_native_deletion(self):
        self.prepare_audio_observer()
        self.check('''
            local e=audioTarget; audio:BindTree(e)
            local ending=audioCallback(e,EntityEndPlayEvent)
            e.destroyed=true; e.Id=nil
            setmetatable(e,{__index=function() error('deleted native entity read') end})
            ending({})
            assert(audio.Bound.target==nil and unwires==1)
        ''')

    def test_audio_observer_old_end_callback_cannot_unbind_new_record(self):
        self.prepare_audio_observer()
        self.check('''
            local e=audioTarget; audio:BindTree(e)
            local ending=audioCallback(e,EntityEndPlayEvent)
            audio:Unbind(e.Id); audio:BindTree(e)
            local current=audio.Bound[e.Id]
            ending({})
            assert(audio.Bound[e.Id]==current and e:Count()>0)
        ''')

    def test_audio_observer_detaches_before_native_disconnect_callbacks(self):
        self.prepare_audio_observer()
        self.check('''
            local e=audioTarget; audio:BindTree(e)
            local hover=audioCallback(e,UITouchEnterEvent)
            local disconnect=e.DisconnectEvent
            e.DisconnectEvent=function(self,event,subscription)
                hover({}); disconnect(self,event,subscription)
            end
            audio:Unbind(e.Id)
            assert(cues==0 and audio.Bound[e.Id]==nil and e:Count()==0)
        ''')

    def test_audio_observer_current_gui_input_uses_shared_submit_and_edit_contract(self):
        self.prepare_audio_observer()
        self.check('''
            local e=audioTarget; e.TextGUIRendererInputComponent={Text='before'}
            audio:BindTree(e)
            local submit=audioCallback(e,TextInputSubmitEvent)
            local edit=audioCallback(e,TextInputEndEditEvent)
            assert(type(submit)=='function' and type(edit)=='function')
            edit({text='before'}); assert(cues==0)
            edit({text='after'}); edit({text='after'}); submit({})
            assert(cues==2)
        ''')

    def test_audio_observer_scroll_uses_native_user_component_lookup(self):
        self.prepare_audio_observer()
        self.check('''
            local e=audioTarget
            local recycler={}
            e.GetComponent=function(_,typeName)
                assert(typeName=='script.RecycleScrollView'); return recycler
            end
            audio:BindTree(e); audio.Bound[e.Id].hover=true
            audio:OnMouseScroll({ScrollDelta=1})
            assert(cues==1)
        ''')

    def prepare_dim_layout(self):
        self.check('''
            dimLayout=_UIPopupDimLayoutLogic
            AlignmentType={Center=0}
            lookups=0; nodes={}
            _EntityService={GetEntityByPath=function(_,path) lookups=lookups+1; return nodes[path] end}
            dimLayout:OnBeginPlay()
            function dimNode(active)
                return {EnabledInHierarchy=active,Enable=active,UITransformComponent={
                    AlignmentOption=0,AnchorsMin=Vector2(.5,.5),AnchorsMax=Vector2(.5,.5),
                    Pivot=Vector2(.5,.5),anchoredPosition=Vector2(0,0),RectSize=Vector2(7680,4320)}}
            end
            for _,path in ipairs(dimLayout.Paths) do nodes[path]=dimNode(false) end
        ''')

    def test_dim_layout_reuses_stable_targets_instead_of_resolving_every_poll(self):
        self.prepare_dim_layout()
        self.check('''
            for _=1,10 do dimLayout:OnUpdate(.1) end
            assert(#dimLayout.Paths==40 and lookups==40)
            for _,node in pairs(nodes) do assert(not node.Enable) end
        ''')

    def test_dim_layout_replaces_deleted_targets_before_native_field_access(self):
        self.prepare_dim_layout()
        self.check('''
            dimLayout:OnUpdate(.1)
            local path=dimLayout.Paths[1]; local old=nodes[path]
            old.destroyed=true; old.EnabledInHierarchy=nil; old.UITransformComponent=nil
            setmetatable(old,{__index=function() error('deleted native entity read') end})
            local replacement=dimNode(true); replacement.UITransformComponent.RectSize=Vector2(100,100)
            nodes[path]=replacement
            dimLayout:OnUpdate(.1)
            assert(lookups==41 and replacement.UITransformComponent.RectSize.x==7680)
            assert(replacement.Enable)
        ''')

    def test_dim_layout_missing_target_retries_and_hidden_target_fits_after_enable(self):
        self.prepare_dim_layout()
        self.check('''
            local path=dimLayout.Paths[1]; nodes[path]=nil
            dimLayout:OnUpdate(.1)
            dimLayout:OnUpdate(.1)
            local node=dimNode(false); node.UITransformComponent.RectSize=Vector2(100,100)
            nodes[path]=node
            dimLayout:OnUpdate(.1)
            assert(lookups==42 and node.UITransformComponent.RectSize.x==100)
            node.EnabledInHierarchy=true; node.Enable=true
            dimLayout:OnUpdate(.1)
            assert(lookups==42 and node.UITransformComponent.RectSize.x==7680 and node.Enable)
        ''')

    def test_dim_layout_teardown_releases_cache_and_restarts_poll_elapsed(self):
        self.prepare_dim_layout()
        self.check('''
            dimLayout:OnUpdate(.1); dimLayout:OnUpdate(.09)
            dimLayout:OnEndPlay()
            local previous=lookups
            dimLayout:OnUpdate(.2)
            assert(lookups==previous and dimLayout.Paths==nil and dimLayout.Targets==nil)
            dimLayout:OnBeginPlay()
            dimLayout:OnUpdate(.01)
            assert(lookups==previous)
            dimLayout:OnUpdate(.091)
            assert(lookups==previous+40)
        ''')

    def prepare_progressive_fill(self):
        self.check('''
            p=_UIProgressiveFillLogic; p.Owners={}
            _UIMotionRunnerSupportLogic=authoredProgressRunner
            local r=_UIMotionRunnerSupportLogic
            r.Tokens=nil; r.Timers=nil; r.Captured=nil; r.Pending=nil; r.Prepared=nil; r.Warned=nil
            _UIMotionLogic.Cancel=function(_,entity) r:Cancel(entity) end
            shown=0; _UIMotionLogic.Play=function() shown=shown+1 end
            normalized=0
            _SlicedButtonPresentationLogic={RestoreRoot=function() end,
                NormalizeRoot=function() normalized=normalized+1 end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                local rules={UI_PROGRESSIVE_FILL_CARDS_PER_FRAME=4,
                    UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS=.05,UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS=5,
                    UI_PROGRESSIVE_FILL_GRACE_SECONDS=.05,UI_PROGRESSIVE_REVEAL_WAIT_SECONDS=.3}
                return rules[key]
            end}
            _UIMotionPresetCatalogLogic={Resolve=function() return {
                presetId='CARD_FILL_IN',channels={ALPHA=true},easeKind='LINEAR',
                fromScale=1,toScale=1,fromAlpha=0,toAlpha=1,blockInput=true} end}
            function progressCard(id)
                return {Id=id,EnabledInHierarchy=true,UITransformComponent={
                    UIScale=Vector3(1,1,1),anchoredPosition=Vector2(0,0)},
                    CanvasGroupComponent={GroupAlpha=1,Interactable=true}}
            end
        ''')

    def test_progressive_fill_cancel_during_fill_does_not_hide_unowned_card(self):
        self.prepare_progressive_fill()
        self.check('''
            local e=progressCard('cancelled')
            p:Open('GALLERY',nil)
            p:Stage('GALLERY',e,function() p:Cancel('GALLERY') end)
            p:OnUpdate(.05)
            assert(not p:IsOpen('GALLERY') and e.CanvasGroupComponent.GroupAlpha==1)
            assert(e.CanvasGroupComponent.Interactable and shown==0 and normalized==0)
            assert(_UIMotionRunnerSupportLogic.Captured[e.Id]==nil)
        ''')

    def test_progressive_fill_replacement_owns_same_card_pose(self):
        self.prepare_progressive_fill()
        self.check('''
            local e=progressCard('recycled')
            p:Open('GALLERY',nil)
            p:Stage('GALLERY',e,function()
                p:Open('GALLERY',nil)
                p:Stage('GALLERY',e,function() end)
            end)
            p:OnUpdate(.05)
            assert(p:IsPending('GALLERY',e) and normalized==0 and shown==0)
            assert(e.CanvasGroupComponent.GroupAlpha==0)
            p:Cancel('GALLERY')
            assert(e.CanvasGroupComponent.GroupAlpha==1 and e.CanvasGroupComponent.Interactable)
        ''')

    def test_progressive_ready_callback_cannot_expire_replacement_window(self):
        self.prepare_progressive_fill()
        self.check('''
            p:Open('GALLERY',function() p:Open('GALLERY',nil); return true end)
            p:OnUpdate(.05)
            assert(p:IsOpen('GALLERY') and p.Owners.GALLERY.idleElapsed==0)
        ''')

    def test_progressive_session_cleanup_restores_prepared_cards(self):
        for action in ('OnBeginPlay', 'OnEndPlay'):
            with self.subTest(action=action):
                self.prepare_progressive_fill()
                self.h.lua.globals().progressCleanupAction = action
                self.check('''
                    local e=progressCard('prepared')
                    p:Open('GALLERY',nil); p:Stage('GALLERY',e,function() end)
                    assert(e.CanvasGroupComponent.GroupAlpha==0)
                    p[progressCleanupAction](p)
                    assert(not p:IsOpen('GALLERY') and e.CanvasGroupComponent.GroupAlpha==1)
                    assert(e.CanvasGroupComponent.Interactable)
                    assert(_UIMotionRunnerSupportLogic.Captured[e.Id]==nil)
                ''')

    def test_progressive_flush_replacement_keeps_new_window_and_stops_old_batch(self):
        self.prepare_progressive_fill()
        self.check('''
            local e=progressCard('first'); local later=progressCard('later')
            local lateFills=0
            p:Open('GALLERY',nil)
            p:Stage('GALLERY',e,function()
                assert(not p:IsOpen('GALLERY'), 'Flush detaches its window before calling renderers')
                p:Open('GALLERY',nil); p:Stage('GALLERY',e,function() end)
            end)
            p:Stage('GALLERY',later,function() lateFills=lateFills+1 end)
            p:Flush('GALLERY')
            assert(p:IsPending('GALLERY',e) and e.CanvasGroupComponent.GroupAlpha==0)
            assert(normalized==0 and lateFills==0)
            p:Cancel('GALLERY')
            assert(e.CanvasGroupComponent.GroupAlpha==1)
        ''')

    def test_progressive_flush_session_end_stops_the_detached_batch(self):
        self.prepare_progressive_fill()
        self.check('''
            local e=progressCard('first'); local later=progressCard('later')
            local lateFills=0
            p:Open('GALLERY',nil)
            p:Stage('GALLERY',e,function() p:OnEndPlay() end)
            p:Stage('GALLERY',later,function() lateFills=lateFills+1 end)
            p:Flush('GALLERY')
            assert(not p:IsOpen('GALLERY') and normalized==0 and lateFills==0)
            assert(later.CanvasGroupComponent.GroupAlpha==1 and later.CanvasGroupComponent.Interactable)
        ''')

    def test_progressive_flush_normally_fills_once_and_keeps_rendered_alpha(self):
        self.prepare_progressive_fill()
        self.check('''
            local e=progressCard('first'); local side=progressCard('side')
            local filled=0
            p:Open('GALLERY',nil)
            p:Stage('GALLERY',e,function()
                filled=filled+1; e.CanvasGroupComponent.GroupAlpha=.35
            end)
            p:Stage('GALLERY',side,function() filled=filled+1 end)
            p:RevealWithFirst('GALLERY',side)
            p:Flush('GALLERY')
            assert(not p:IsOpen('GALLERY') and filled==2 and normalized==2 and shown==0)
            assert(e.CanvasGroupComponent.GroupAlpha==.35 and side.CanvasGroupComponent.GroupAlpha==1)
            assert(e.CanvasGroupComponent.Interactable and side.CanvasGroupComponent.Interactable)
        ''')

    def prepare_acquisition_overlay(self, class_name):
        self.check('''
            Environment={IsPublishedPlay=function() return true end}
            clearCalls=0; inactiveBeforeClear=false
            function clearPresentation()
                clearCalls=clearCalls+1
                inactiveBeforeClear=overlay.Active==nil
            end
            _RewardAcquireCardPresenterLogic={ClearCards=clearPresentation,InteractiveAt=1}
            _BossVictoryPresenterLogic={ClearClones=clearPresentation}
        ''')
        self.h.lua.globals().overlay = self.h.classes[class_name]
        self.h.lua.globals().acquisitionHasQueue = class_name == 'RewardAcquireOverlayLogic'
        self.check('''
            overlay.ScreenRoot={Enable=false}; overlay.Dim=eventEntity()
            overlay.Template={}; overlay.Items={}; overlay.RowTemplate={}; overlay.RewardTemplate={}
            overlay.HintText={Entity={Parent={}}}
            overlay.Particle={UIBasicParticleComponent={Stop=function() stops=stops+1 end}}
            overlay.View=nil; overlay.Connections=nil; overlay.Active=nil
            if acquisitionHasQueue then overlay.Queue=nil
            else overlay.Pending=nil; overlay.Staged=nil end
            overlay:OnBeginPlay()
            clearCalls=0; stops=0
        ''')

    def test_acquisition_overlay_rebind_releases_old_dim_and_stale_click(self):
        for name in ('RewardAcquireOverlayLogic', 'BossVictoryOverlayLogic'):
            with self.subTest(overlay=name):
                self.prepare_acquisition_overlay(name)
                self.check('''
                    local oldDim=overlay.Dim
                    local oldClick=next(oldDim.bindings).fn
                    overlay.Dim=eventEntity()
                    overlay:OnBeginPlay()
                    assert(oldDim:Count()==0 and overlay.Dim:Count()==1)
                    overlay.Active={t=2,interactiveAt=1,closing=false,serial=1}
                    oldClick()
                    assert(not overlay.Active.closing)
                    overlay.Dim:Fire(ButtonClickEvent)
                    assert(overlay.Active.closing)
                ''')

    def test_acquisition_overlay_teardown_detaches_before_clear_and_hides_owner(self):
        for name in ('RewardAcquireOverlayLogic', 'BossVictoryOverlayLogic'):
            with self.subTest(overlay=name):
                self.prepare_acquisition_overlay(name)
                self.check('''
                    local shown=overlay.ScreenRoot
                    local dim=overlay.Dim
                    overlay.Active={serial=2}; shown.Enable=true
                    overlay.ScreenRoot={Enable=true}
                    if acquisitionHasQueue then overlay.Queue={{cards={}}}
                    else overlay.Pending={}; overlay.Staged={} end
                    overlay:OnEndPlay()
                    assert(not shown.Enable and overlay.ScreenRoot.Enable)
                    assert(inactiveBeforeClear and clearCalls==1 and stops==1)
                    assert(overlay.Active==nil and dim:Count()==0)
                    if acquisitionHasQueue then assert(#overlay.Queue==0)
                    else assert(overlay.Pending==nil and overlay.Staged==nil) end
                ''')

    def test_acquisition_overlay_finish_preserves_waiting_presentation(self):
        for name in ('RewardAcquireOverlayLogic', 'BossVictoryOverlayLogic'):
            with self.subTest(overlay=name):
                self.prepare_acquisition_overlay(name)
                self.check('''
                    local queued={{cards={}}}; local pending={}; local staged={}
                    if acquisitionHasQueue then overlay.Queue=queued
                    else overlay.Pending=pending; overlay.Staged=staged end
                    overlay.Active={serial=3}; overlay.ScreenRoot.Enable=true
                    overlay:Finish()
                    assert(inactiveBeforeClear and overlay.Active==nil and not overlay.ScreenRoot.Enable)
                    assert(clearCalls==1 and stops==1)
                    if acquisitionHasQueue then assert(overlay.Queue==queued)
                    else assert(overlay.Pending==pending and overlay.Staged==staged) end
                ''')

    def test_boss_overlay_display_rebind_preserves_staged_and_pending_recap(self):
        self.prepare_acquisition_overlay('BossVictoryOverlayLogic')
        self.check('''
            local pending={bossInstanceId='committed'}
            local staged={victory={rows={},dropRows={}},at=0}
            overlay.Pending=pending; overlay.Staged=staged
            overlay:OnBeginPlay()
            assert(overlay.Pending==pending and overlay.Staged==staged)
        ''')

    def test_boss_recap_in_a_watched_auto_run_closes_by_itself(self):
        # 2026-10-16: the auto boss recap waited for a tap forever; the manual recap still waits for one.
        self.prepare_acquisition_overlay('BossVictoryOverlayLogic')
        self.check('''
            local frames=0
            _BossVictoryPresenterLogic.ApplyFrame=function() frames=frames+1 end
            overlay.Active={t=0,interactiveAt=2,closing=false,closeT=0,serial=7,autoCloseAt=5}
            for _=1,40 do overlay:OnUpdate(0.1) end
            assert(overlay.Active.t>=2 and not overlay.Active.closing, 'still settled before interactiveAt+3s')
            local steps=0
            while not overlay.Active.closing and steps<15 do overlay:OnUpdate(0.1); steps=steps+1 end
            assert(overlay.Active.closing and steps<=11, 'auto run recap starts closing after its hold')
            overlay.Active={t=0,interactiveAt=2,closing=false,closeT=0,serial=8}
            for _=1,200 do overlay:OnUpdate(0.1) end
            assert(not overlay.Active.closing, 'a manual recap waits for the tap')
        ''')

    def prepare_recruit_overlay(self):
        self.check('''
            recruit=_RecruitRevealUILogic
            Environment={IsPublishedPlay=function() return true end}
            stops=0; closed=0
            _AudioCueLogic.StopLoop=function() end; _AudioCueLogic.StopGroups=function() end
            _RecruitArrivalPresentationLogic={ResetSession=function() end}
            _RecruitRevealContentPresenterLogic={ResetSession=function() end}
            _MonsterInfoTooltipPresenterLogic={Hide=function() end}
            UITouchDownEvent={}; UITouchDragEvent={}; UITouchUpEvent={}; UITouchEndDragEvent={}
            recruit.ScreenRoot={Enable=true}; recruit.Dim=eventEntity()
            recruit.Confirm=eventEntity(); recruit.Skip=eventEntity(); recruit.TearTouch=eventEntity()
            recruit.Avatar={Enable=true}; recruit.Reveal={UITransformComponent={}}
            -- No general-skill slots in this lifetime fixture (their hover wiring is covered by recruit_reveal_regression).
            recruit.Info={GetChildByName=function() return nil end}
            recruit.Particle={UIBasicParticleComponent={Stop=function() stops=stops+1 end}}
            recruit.Connections=nil; recruit.IntroView=nil
            recruit:OnBeginPlay(); stops=0
        ''')

    def test_recruit_overlay_reinitialization_releases_old_input_lifetime(self):
        self.prepare_recruit_overlay()
        self.check('''
            local dim=recruit.Dim
            local oldClick=next(dim.bindings).fn
            recruit:OnBeginPlay()
            assert(dim:Count()==1 and recruit.TearTouch:Count()==4)
            recruit.Active={phase='SETTLED',t=5,serial=1}
            oldClick()
            assert(recruit.Active.phase=='SETTLED')
            dim:Fire(ButtonClickEvent)
            assert(recruit.Active.phase=='CLOSING')
        ''')

    def test_recruit_overlay_reset_and_teardown_release_display_without_closed_callback(self):
        for action in ('ResetSession', 'OnEndPlay'):
            with self.subTest(action=action):
                self.prepare_recruit_overlay()
                self.h.lua.globals().recruitReleaseAction = action
                self.check('''
                    recruit.Active={item={onClosed=function() closed=closed+1 end}}
                    recruit.ScreenRoot.Enable=true; recruit.Avatar.Enable=true
                    recruit[recruitReleaseAction](recruit)
                    assert(recruit.Active==nil and #recruit.Queue==0 and closed==0)
                    assert(not recruit.ScreenRoot.Enable and not recruit.Avatar.Enable and stops==1)
                    if recruitReleaseAction=='OnEndPlay' then
                        assert(recruit.Dim:Count()==0 and recruit.TearTouch:Count()==0)
                    else assert(recruit.Dim:Count()==1) end
                ''')

    def test_recruit_overlay_finish_releases_before_callback_and_preserves_queue(self):
        self.prepare_recruit_overlay()
        self.check('''
            local waiting={reveal={characterId='next'}}
            recruit.Queue={waiting}; recruit.ScreenRoot.Enable=true; recruit.Avatar.Enable=true
            recruit.Active={serial=3,item={onClosed=function()
                assert(recruit.Active==nil and not recruit.ScreenRoot.Enable and stops==1)
                closed=closed+1
                recruit:Enqueue({characterId='callback-arrival'}, {})
            end}}
            recruit:Finish()
            assert(closed==1 and #recruit.Queue==2 and recruit.Queue[1]==waiting)
        ''')

    def test_replaced_notice_hold_cannot_hide_new_notice(self):
        self.check('''
            v:ShowNoticeFor('old',.2); local old=v.NoticeTimerId
            v:ShowNoticeFor('new',.2); local new=v.NoticeTimerId
            _TimerService.callbacks[old]()
            assert(v.NoticeTimerId==new and v.BannerLabel.Text=='new' and hides==0)
            _TimerService.callbacks[new]()
            assert(v.NoticeTimerId==0 and hides==1)
            _TimerService.callbacks[new](); assert(hides==1)
        ''')

    def test_replaced_skill_card_hold_cannot_hide_new_cast(self):
        self.check('''
            v:ShowSkillCastFor('old','',.2); local old=v.SkillCardTimerId
            v:ShowSkillCastFor('new','',.2); local new=v.SkillCardTimerId
            _TimerService.callbacks[old]()
            assert(v.SkillCardTimerId==new and v.SkillCardName.Text=='new' and hides==0)
            _TimerService.callbacks[new]()
            assert(v.SkillCardTimerId==0 and hides==1)
        ''')

    def test_replaced_burst_hold_cannot_stop_new_particle(self):
        self.check('''
            v:PlayBurst(); local old=v.BurstTimerId
            v:PlayBurst(); local new=v.BurstTimerId; local before=stops
            _TimerService.callbacks[old]()
            assert(v.BurstTimerId==new and v.RewardBurstRoot.Enable and stops==before and plays==2)
            _TimerService.callbacks[new]()
            assert(v.BurstTimerId==0 and not v.RewardBurstRoot.Enable and stops==before+1)
        ''')

    def test_end_play_parks_native_particle_and_ignores_late_hold(self):
        self.check('''
            v:PlayBurst(); local old=v.BurstTimerId; local before=stops
            v:OnEndPlay()
            assert(v.BurstTimerId==0 and _TimerService.cleared[old])
            assert(not v.RewardBurstRoot.Enable and stops==before+1)
            _TimerService.callbacks[old]()
            assert(stops==before+1)
        ''')

    def test_hidden_portrait_cancels_and_restores_without_another_frame(self):
        self.check('''
            w:PlayPortraitRole(target,'LEFT','SPEAKER')
            local id=w.MotionTimers.portrait
            target.EnabledInHierarchy=false; _UtilLogic.ElapsedSeconds=.1
            _TimerService.callbacks[id]()
            assert(w.MotionTimers.portrait==nil and w.OriginalStates.portrait==nil)
            assert(_TimerService.cleared[id] and target.UITransformComponent.anchoredPosition.x==10)
        ''')

    def test_live_reduced_motion_settles_portrait_and_restores_shake(self):
        self.check('''
            w:PlayPortraitRole(target,'LEFT','SPEAKER')
            local id=w.MotionTimers.portrait
            reduced=true; _TimerService.callbacks[id]()
            assert(w.MotionTimers.portrait==nil and target.UITransformComponent.anchoredPosition.x==34)
            reduced=false
            w:PlayLocalShake(target,1,.2)
            local shake=w.MotionTimers.portrait
            reduced=true; _TimerService.callbacks[shake]()
            assert(w.MotionTimers.portrait==nil and w.OriginalStates.portrait==nil)
            assert(target.UITransformComponent.anchoredPosition.x==34)
        ''')

    def test_portrait_reservation_failure_settles_destination(self):
        self.check('''
            _TimerService.fail=true
            w:PlayPortraitRole(target,'LEFT','SPEAKER')
            assert(w.MotionTimers.portrait==nil and w.OriginalStates.portrait==nil)
            assert(target.UITransformComponent.anchoredPosition.x==34)
        ''')

    def test_old_widget_tick_cannot_mutate_new_session(self):
        self.check('''
            w:PlayLocalShake(target,1,.2)
            local old=w.MotionTimers.portrait
            w:OnEndPlay(); w:OnBeginPlay()
            w:PlayLocalShake(target,1,.2)
            local new=w.MotionTimers.portrait
            _UtilLogic.ElapsedSeconds=1; _TimerService.callbacks[old]()
            assert(w.MotionTimers.portrait==new and not _TimerService.cleared[new])
            assert(target.UITransformComponent.anchoredPosition.x==10)
        ''')

    def test_slider_rebind_and_end_play_release_event(self):
        self.check('''
            local s=_UISlider
            s.Entity={}; local e=eventEntity(s)
            s.Slider={Entity=e,Value=.5}; s.Text={}; updates=0
            s.UpdateText=function() updates=updates+1 end
            s:OnBeginPlay(); s:OnBeginPlay()
            assert(e:Count()==1)
            updates=0; e:Fire(SliderValueChangedEvent); assert(updates==1)
            s:OnEndPlay(); assert(e:Count()==0)
            s:OnBeginPlay(); updates=0; e:Fire(SliderValueChangedEvent); assert(updates==1)
            s:OnEndPlay()
        ''')

    def test_slider_new_binding_releases_previous_sender(self):
        self.check('''
            local s=_UISlider; s.Entity={}; s.Text={}; s.UpdateText=function() end
            local old=eventEntity(s); s.Slider={Entity=old}; s:OnBeginPlay()
            local new=eventEntity(s); s.Slider={Entity=new}; s:OnBeginPlay()
            assert(old:Count()==0 and new:Count()==1)
            s:OnEndPlay(); assert(new:Count()==0)
        ''')

    def test_pagination_init_is_idempotent_and_end_play_releases_clicks(self):
        self.check('''
            local p=_UIPaginationItem; local owner={children={}}
            function owner:GetChildByName(name) return self.children[name] end
            p.Entity=owner
            local default=eventEntity(p); default.Parent=owner
            local selected=eventEntity(p); selected.Parent=owner
            owner.children.Default=default; owner.children.Selected=selected
            p.DefaultEntity=default; p.SelectedEntity=selected; p.PageNumber=3
            clicks=0; p:SetClickHandler(1,function(page) assert(page==3); clicks=clicks+1 end)
            p:Init(); p:Init()
            assert(default:Count()==1 and selected:Count()==1)
            default:Fire(ButtonClickEvent); assert(clicks==1)
            p:OnEndPlay(); assert(default:Count()==0 and selected:Count()==0)
            assert(p.ClickHandler==nil)
        ''')

    def test_spawned_page_rebind_does_not_disconnect_template(self):
        self.check('''
            local p=_UIPaginationItem
            local template={}; local old=eventEntity({})
            old.Parent=template
            local oldHandler=old:ConnectEvent(ButtonClickEvent,function() end)
            local clone={children={}}
            function clone:GetChildByName(name) return self.children[name] end
            local own=eventEntity(p); own.Parent=clone; clone.children.Default=own
            p.Entity=clone; p.DefaultEntity=old; p.SelectedEntity=nil
            p.ClickBindings={{owner=template,entity=old,eventHandler=oldHandler}}
            p:Init()
            assert(p.DefaultEntity==own and old:Count()==1 and own:Count()==1)
            p:OnEndPlay()
            assert(old:Count()==1 and own:Count()==0)
        ''')

    def test_pagination_navigation_buttons_rebind_and_teardown_once(self):
        self.check('''
            local p=_UIPagination; local owner={children={}}
            function owner:GetChildByName(name) return self.children[name] end
            p.Entity=owner; local buttons={}
            for _,name in ipairs({'First','Last','Prev','Next'}) do
                local e=eventEntity(p); e.Parent=owner
                owner.children[name]=e; p[name]=nil; buttons[name]=e
            end
            p:InitBasicButtons(); p:InitBasicButtons()
            for _,e in pairs(buttons) do assert(e:Count()==1) end
            p:OnEndPlay()
            for _,e in pairs(buttons) do assert(e:Count()==0) end
            assert(not p.IsInitialized)
        ''')

    def test_progress_tween_replacement_cannot_clear_new_ownership(self):
        self.check('''
            local p=_UIFilledProgressBar; p.Entity={}; p.UseWidthResize=false
            p.Img_Value={FillAmount=.5,Entity={}}; p.Img_BackValue={FillAmount=.5,Entity={}}
            p.AnimationDuration=.2; p.GetPercentValue=function() return .25 end
            p.Tweener=nil; EaseType={Linear='linear'}
            _TweenLogic={MakeTween=function(_,fromValue,toValue,duration,ease,update)
                local t={IsPlaying=false}
                function t:Frame(value)
                    if update==p.TweenBackValueFunc or update==p.TweenValueFunc then update(p,value)
                    else update(value) end
                end
                function t:SetOnEndCallback(cb) self.onEnd=cb end
                function t:Play() self.IsPlaying=true end
                function t:Stop() self.IsPlaying=false end
                function t:Destroy() self.destroyed=true end
                return t
            end}
            p:PlayTweener(); local old=p.Tweener
            p:PlayTweener(); local new=p.Tweener
            assert(old.destroyed and new~=old)
            local currentBack=p.Img_BackValue.FillAmount
            old:Frame(.4); assert(p.Img_BackValue.FillAmount==currentBack)
            new:Frame(.3); assert(p.Img_BackValue.FillAmount==.3)
            old.onEnd(p)
            assert(p.Tweener==new)
            new.onEnd(p); assert(p.Tweener==nil)
        ''')

    def test_progress_release_detaches_before_native_stop(self):
        self.check('''
            local p=_UIFilledProgressBar
            local t={Stop=function(self) assert(p.Tweener~=self) end,
                Destroy=function(self) self.destroyed=true end}
            p.Tweener=t
            p:StopAnimation()
            assert(p.Tweener==nil and t.destroyed)
        ''')

    def test_progress_owns_tween_before_a_synchronous_completion(self):
        self.check('''
            local p=_UIFilledProgressBar; p.Entity={}; p.UseWidthResize=false; p.Tweener=nil
            p.Img_Value={FillAmount=.5,Entity={}}; p.Img_BackValue={FillAmount=.5,Entity={}}
            p.AnimationDuration=0; p.GetPercentValue=function() return .25 end
            EaseType={Linear='linear'}
            _TweenLogic={MakeTween=function()
                local t={}
                function t:SetOnEndCallback(cb) self.onEnd=cb end
                function t:Play() self.onEnd() end
                return t
            end}
            assert(p:PlayTweener() and p.Tweener==nil)
        ''')

    def test_count_timer_failure_settles_confirmed_value_once(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local label={Entity={Id='count',EnabledInHierarchy=true}}
            _TimerService.fail=true; completed=0
            p:CountUp(label,0,100,.2,{onCompleted=function() completed=completed+1 end})
            assert(label.Text=='100' and p.CountTimers.count==nil and completed==1)
        ''')

    def test_count_reduced_motion_finishes_and_late_tick_cannot_repeat_completion(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local label={Entity={Id='count',EnabledInHierarchy=true}}
            completed=0
            p:CountUp(label,0,100,1,{onCompleted=function() completed=completed+1 end})
            local id=p.CountTimers.count; reduced=true
            _TimerService.callbacks[id]()
            assert(label.Text=='100' and p.CountTimers.count==nil and completed==1)
            _TimerService.callbacks[id](); assert(completed==1)
        ''')

    def test_count_hidden_owner_cancels_without_completion(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local label={Text='previous',Entity={Id='count',EnabledInHierarchy=true}}
            completed=0
            p:CountUp(label,0,100,1,{onCompleted=function() completed=completed+1 end})
            local id=p.CountTimers.count; label.Entity.EnabledInHierarchy=false
            _TimerService.callbacks[id]()
            assert(label.Text=='previous' and p.CountTimers.count==nil and completed==0)
            assert(_TimerService.cleared[id])
        ''')

    def test_counter_facade_reentrant_step_owns_its_replacement(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local owner={Id='facade',EnabledInHierarchy=true}
            local label={Entity=owner}; completed=0
            _UIRollingNumberTickerLogic:Play(owner,label,0,100,.2,{onCompleted=function()
                completed=completed+1
                _UIRollingNumberTickerLogic:Play(owner,label,100,150,.2,{onCompleted=function()
                    completed=completed+1
                end})
            end})
            local first=p.CountTimers.facade
            _UtilLogic.ElapsedSeconds=.3; _TimerService.callbacks[first]()
            local second=p.CountTimers.facade
            assert(second~=nil and second~=first and completed==1 and label.Text=='100')
            _TimerService.callbacks[first]()
            assert(p.CountTimers.facade==second and label.Text=='100' and completed==1)
            _UtilLogic.ElapsedSeconds=.6; _TimerService.callbacks[second]()
            assert(p.CountTimers.facade==nil and label.Text=='150' and completed==2)
        ''')

    def test_counter_old_session_tick_cannot_clear_new_counter(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local label={Text='previous',Entity={Id='count',EnabledInHierarchy=true}}
            p:CountUp(label,0,100,1,{})
            local old=p.CountTimers.count
            p:OnEndPlay(); p:OnBeginPlay(); p:CountUp(label,0,200,1,{})
            local new=p.CountTimers.count
            _UtilLogic.ElapsedSeconds=2; _TimerService.callbacks[old]()
            assert(p.CountTimers.count==new and label.Text=='previous')
        ''')

    def test_replaced_chain_step_cannot_run_or_clear_next_step(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local owner={Id='chain',EnabledInHierarchy=true}; ran={}
            p.RunStep=function(_,step) table.insert(ran,step.name) end
            p:ScheduleStep(owner,.2,{name='old'})
            local old=_TimerService.next
            p:ScheduleStep(owner,.2,{name='new'})
            local new=_TimerService.next; local current=p.ChainTimers.chain
            _TimerService.callbacks[old]()
            assert(#ran==0 and p.ChainTimers.chain==current)
            _TimerService.callbacks[new](); _TimerService.callbacks[new]()
            assert(#ran==1 and ran[1]=='new' and p.ChainTimers.chain==nil)
        ''')

    def test_chain_reservation_failure_runs_followup_once(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local owner={Id='chain',EnabledInHierarchy=true}; ran=0
            p.RunStep=function() ran=ran+1 end
            _TimerService.fail=true
            p:ScheduleStep(owner,.2,{kind='PLAY'})
            assert(ran==1 and p.ChainTimers.chain==nil)
        ''')

    def test_chain_end_play_invalidates_pending_followup(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local owner={Id='chain',EnabledInHierarchy=true}; ran=0
            p.RunStep=function() ran=ran+1 end
            p:ScheduleStep(owner,.2,{kind='PLAY'})
            local id=_TimerService.next
            p:OnEndPlay(); p:OnBeginPlay(); _TimerService.callbacks[id]()
            assert(ran==0 and p.ChainTimers.chain==nil and _TimerService.cleared[id])
        ''')

    def test_feedback_release_does_not_read_destroyed_entity_fields(self):
        self.check('''
            local e=eventEntity({}); e.Id='button'; e.Name='Accept'; e.Path='/ui/test/Accept'
            assert(f:Wire(e)); assert(e:Count()==2)
            e.destroyed=true; e.Id=nil
            setmetatable(e,{__index=function(_,key) error('deleted entity read: '..key) end})
            f:Unwire(e)
            assert(next(f.Wired)==nil and f.WiredCount==0)
        ''')

    def test_feedback_rebind_and_teardown_share_one_owned_record(self):
        self.check('''
            local e=eventEntity({}); e.Id='button'; e.Name='Accept'; e.Path='/ui/test/Accept'
            assert(f:Wire(e)); assert(not f:Wire(e)); assert(e:Count()==2)
            e:Fire(ButtonClickEvent); assert(cues==1)
            local stale
            for h in pairs(e.bindings) do if h.event==ButtonClickEvent then stale=h.fn end end
            f:Unwire(e); assert(e:Count()==0 and f.WiredCount==0)
            assert(f:Wire(e)); stale(); assert(cues==1 and e:Count()==2)
            f:OnEndPlay(); assert(e:Count()==0 and f.WiredCount==0)
        ''')

    def test_feedback_begin_play_replaces_prior_bindings_and_rescan_state(self):
        self.check('''
            local e=eventEntity({}); e.Id='button'; e.Name='Accept'; e.Path='/ui/test/Accept'
            local root={GetChildComponentsByTypeName=function() return {{Entity=e}} end}
            _EntityService={GetEntityByPath=function(_,path) assert(path=='/ui'); return root end}
            f:OnBeginPlay(); f.ObservedScreen='previous'; f.RescanCountdown=.8; f.SecondPass=true
            f:OnBeginPlay()
            assert(e:Count()==2 and f.WiredCount==1)
            assert(f.ObservedScreen=='' and f.RescanCountdown==0 and not f.SecondPass)
            e:Fire(ButtonClickEvent); assert(cues==1)
            f:OnEndPlay(); assert(e:Count()==0)
        ''')

    def test_feedback_excluded_button_has_no_subscription_or_count(self):
        self.check('''
            local e=eventEntity({}); e.Id='backdrop'; e.Name='Backdrop'; e.Path='/ui/test/Backdrop'
            assert(not f:Wire(e) and not f:Wire(e))
            assert(e:Count()==0 and f.WiredCount==0)
            f:Unwire(e); assert(next(f.Wired)==nil and f.WiredCount==0)
        ''')

    def test_compound_button_setup_replaces_its_own_handlers(self):
        self.check('''
            local p=_UICompoundButton; p.Entity=eventEntity(p)
            p.EventHandlers={}; p.UseButtonStateChangedEvent=true
            p:SetupEvents(); local stale=p.EventHandlers.click.fn; p:SetupEvents()
            assert(p.Entity:Count()==2)
            clicks=0; p.OnClick=function() clicks=clicks+1 end
            stale(); assert(clicks==0)
            p.EventHandlers.click.fn(); assert(clicks==1)
            ButtonState={Hover='hover',Normal='normal'}; hovered=0
            p.OnHover=function() hovered=hovered+1 end
            local oldState=p.EventHandlers.state.fn
            oldState({state=ButtonState.Hover}); assert(hovered==1)
            p.UseButtonStateChangedEvent=false; p:SetupEvents()
            assert(p.Entity:Count()==1)
            oldState({state=ButtonState.Hover}); assert(hovered==1)
            p:OnEndPlay(); assert(p.Entity:Count()==0)
        ''')

    def test_compound_button_end_play_releases_group_membership_and_preserves_binding(self):
        self.check('''
            local p=_UICompoundButton; local g=_UICompoundButtonGroup
            g.Buttons={}; g.ActiveButtons={}
            p.Entity=eventEntity(p); p.EventHandlers={}; p.IsOn=true
            p.ButtonGroup=g; g:RegisterButton(p)
            assert(g:GetButtonCount()==1 and g:GetActiveButtonCount()==1)
            p:OnEndPlay()
            assert(g:GetButtonCount()==0 and g:GetActiveButtonCount()==0 and p.ButtonGroup==g)
            g:RegisterButton(p)
            assert(g:GetButtonCount()==1 and g:GetActiveButtonCount()==1)
        ''')

    def test_compound_group_old_unregister_cannot_detach_transferred_button(self):
        self.check('''
            local base=_UICompoundButtonGroup
            local old=setmetatable({Buttons={},ActiveButtons={}}, {__index=base})
            local current=setmetatable({Buttons={},ActiveButtons={}}, {__index=base})
            local button={IsOn=true}
            old:RegisterButton(button); current:RegisterButton(button)
            assert(old:GetButtonCount()==0 and current:GetActiveButtonCount()==1)
            old:UnregisterButton(button)
            assert(button.ButtonGroup==current and current:GetButtonCount()==1)
            assert(not old:OnButtonChanged(button,true,false,false,false))
            assert(current:GetActiveButtonCount()==1)
        ''')

    def test_compound_group_rejects_callbacks_after_button_teardown(self):
        self.check('''
            local button=_UICompoundButton; local group=_UICompoundButtonGroup
            group.Buttons={}; group.ActiveButtons={}
            button.IsOn=false; button.Entity=eventEntity(button); button.EventHandlers={}
            button.ButtonGroup=group; group:RegisterButton(button)
            button:OnEndPlay()
            assert(button.ButtonGroup==group and group:GetButtonCount()==0)
            button:SetIsOn(true,false)
            assert(not button.IsOn and group:GetActiveButtonCount()==0)
        ''')

    def test_compound_group_deleted_button_unregister_cleans_lists_without_native_write(self):
        self.check('''
            local group=_UICompoundButtonGroup
            local button={IsOn=true}
            group.Buttons={}; group.ActiveButtons={}; group:RegisterButton(button)
            button.destroyed=true; button.ButtonGroup=nil
            setmetatable(button,{__newindex=function() error('deleted native component write') end})
            group:UnregisterButton(button)
            assert(group:GetButtonCount()==0 and group:GetActiveButtonCount()==0)
        ''')

    def test_compound_group_registered_selection_keeps_exclusivity_and_last_on_rule(self):
        self.check('''
            local group=setmetatable({Buttons={},ActiveButtons={},AllowAllOff=false,
                AllowMultipleSelection=false}, {__index=_UICompoundButtonGroup})
            local function button()
                return setmetatable({IsOn=false,UpdateVisualState=function() end}, {__index=_UICompoundButton})
            end
            local first=button(); local second=button()
            group:RegisterButton(first); group:RegisterButton(second)
            first:SetIsOn(true,false); second:SetIsOn(true,false)
            assert(not first.IsOn and second.IsOn and group:GetActiveButton()==second)
            second:SetIsOn(false,false)
            assert(second.IsOn and group:GetActiveButtonCount()==1)
            group.AllowAllOff=true
            second:SetIsOn(false,false)
            assert(not second.IsOn and group:GetActiveButtonCount()==0)
        ''')

    def prepare_crystal_tooltip(self):
        self.check('''
            c=_DimensionCrystalTooltipPresenterLogic
            c.Anchors=nil; c.Handlers={}; c.TotalAmount=10; c.PaidAmount=3
            hoverPath='/ui/HeadquartersUI/ScreenRoot/Window/CrystalHoverArea'
            tooltipPath='/ui/HeadquartersUI/ScreenRoot/Window/CrystalTooltip'
            hover=eventEntity({}); tooltip={Enable=false}
            function tooltip:GetChildByName() return nil end
            nodes={[hoverPath]=hover,[tooltipPath]=tooltip}
            _EntityService={GetEntityByPath=function(_,path) return nodes[path] end}
            c:OnBeginPlay()
        ''')

    def test_tooltip_reinitialization_replaces_subscriptions_once(self):
        self.prepare_crystal_tooltip()
        self.check('''
            assert(hover:Count()==3)
            c:OnBeginPlay(); assert(hover:Count()==3)
            assert(c.TotalAmount==10 and c.PaidAmount==3)
            c:OnEndPlay(); assert(hover:Count()==0)
        ''')

    def test_tooltip_invalid_sender_rebinds_without_old_callbacks(self):
        self.prepare_crystal_tooltip()
        self.check('''
            local old=c.Handlers.HQ.enter.fn
            hover.destroyed=true
            hover=eventEntity({}); nodes[hoverPath]=hover
            c:EnsureBound()
            assert(hover:Count()==3)
            old(); assert(not tooltip.Enable)
            c.Handlers.HQ.enter.fn(); assert(tooltip.Enable)
            c:OnEndPlay()
        ''')

    def test_tooltip_replacement_releases_existing_sender_bindings(self):
        self.prepare_crystal_tooltip()
        self.check('''
            local old=c.Handlers.HQ.enter.fn
            tooltip.destroyed=true
            tooltip={Enable=false,GetChildByName=function() return nil end}
            nodes[tooltipPath]=tooltip
            c:EnsureBound()
            assert(hover:Count()==3)
            old(); assert(not tooltip.Enable)
            c.Handlers.HQ.enter.fn(); assert(tooltip.Enable)
            c:OnEndPlay()
        ''')

    def test_tooltip_teardown_hides_and_late_enter_cannot_reopen(self):
        self.prepare_crystal_tooltip()
        self.check('''
            local old=c.Handlers.HQ.enter.fn
            old(); assert(tooltip.Enable)
            c:OnEndPlay()
            assert(hover:Count()==0 and not tooltip.Enable)
            old(); assert(not tooltip.Enable)
        ''')

    def prepare_style_tween(self, class_name='UIStyleToggle', frame_method='ToggleTweenFunc'):
        self.h.lua.globals().styleUnderTest = self.h.classes[class_name]
        self.h.lua.globals().styleFrameMethod = frame_method
        self.check('''
            t=styleUnderTest; t.Entity={}; t.Tweener=nil; t.AnimationDuration=.2
            t[styleFrameMethod]=function(_,value) frame=value end
            EaseType={Linear='linear'}; frame=-1
            _TweenLogic={MakeTween=function(_,fromValue,toValue,duration,ease,update)
                local curve={IsPlaying=false}
                function curve:Frame(value)
                    if update==t[styleFrameMethod] or update==t.SwitchTrackTweenFunc then update(t,value)
                    else update(value) end
                end
                function curve:SetOnEndCallback(cb) self.onEnd=cb end
                function curve:Play() self.IsPlaying=true end
                function curve:Stop() self.IsPlaying=false end
                function curve:Destroy() self.destroyed=true end
                function curve:Complete() self:Frame(toValue); self.onEnd(t) end
                return curve
            end}
        ''')

    def prepare_toggle_tween(self):
        self.prepare_style_tween()

    def test_toggle_replacement_ignores_old_frame_and_completion(self):
        self.prepare_toggle_tween()
        self.check('''
            t:AnimateToggle(true); local old=t.Tweener
            t:AnimateToggle(false); local new=t.Tweener
            assert(old.destroyed and new~=old)
            local before=frame; old:Frame(.75); old.onEnd(t)
            assert(frame==before and t.Tweener==new)
            new:Frame(.4); assert(frame==.4)
            new.onEnd(t); assert(t.Tweener==nil)
        ''')

    def test_toggle_static_state_detaches_old_curve_before_final_frame(self):
        self.prepare_toggle_tween()
        self.check('''
            t:AnimateToggle(true); local old=t.Tweener
            t:SetToggle(false)
            assert(old.destroyed and t.Tweener==nil and frame==0)
            old:Frame(.8); old.onEnd(t); assert(frame==0 and t.Tweener==nil)
        ''')

    def test_toggle_owns_curve_before_synchronous_completion(self):
        self.prepare_toggle_tween()
        self.check('''
            _TweenLogic={MakeTween=function()
                local curve={}
                function curve:SetOnEndCallback(cb) self.onEnd=cb end
                function curve:Play() self.onEnd(t) end
                return curve
            end}
            t:AnimateToggle(true); assert(t.Tweener==nil)
        ''')

    def test_toggle_teardown_releases_curve_before_inherited_bindings(self):
        self.prepare_toggle_tween()
        self.check('''
            setmetatable(t,{__index=_UICompoundButton})
            t.EventHandlers={}; t.ButtonGroup=nil
            t:AnimateToggle(true); local old=t.Tweener; parentEnded=false
            __base={OnEndPlay=function()
                assert(old.destroyed and t.Tweener==nil)
                _UICompoundButton.OnEndPlay(t); parentEnded=true
            end}
            t:OnEndPlay()
            assert(parentEnded and not t.IsInitialized)
            local before=frame; old:Frame(.5); old.onEnd(t)
            assert(frame==before and t.Tweener==nil)
        ''')

    def test_check_and_radio_replace_frames_and_static_state_with_one_owner(self):
        for kind in ('CheckBox', 'RadioButton'):
            with self.subTest(kind=kind):
                self.prepare_style_tween('UIStyle'+kind, kind+'TweenFunc')
                self.h.lua.globals().styleKind = kind
                self.check('''
                    t['Animate'..styleKind](t,true); local old=t.Tweener
                    t['Animate'..styleKind](t,false); local new=t.Tweener
                    assert(old.destroyed and old~=new)
                    local before=frame; old:Frame(.7); old.onEnd(t)
                    assert(frame==before and t.Tweener==new)
                    new:Frame(.3); assert(frame==.3)
                    t['Set'..styleKind](t,true)
                    assert(new.destroyed and t.Tweener==nil and frame==1)
                    new:Frame(.4); new.onEnd(t); assert(frame==1 and t.Tweener==nil)
                ''')

    def test_check_and_radio_register_before_play_and_release_on_teardown(self):
        for kind in ('CheckBox', 'RadioButton'):
            with self.subTest(kind=kind):
                self.prepare_style_tween('UIStyle'+kind, kind+'TweenFunc')
                self.h.lua.globals().styleKind = kind
                self.check('''
                    setmetatable(t,{__index=_UICompoundButton})
                    t.EventHandlers={}; t.ButtonGroup=nil
                    t['Animate'..styleKind](t,true); local old=t.Tweener
                    __base={OnEndPlay=function() _UICompoundButton.OnEndPlay(t) end}
                    t:OnEndPlay(); assert(old.destroyed and t.Tweener==nil)
                    _TweenLogic={MakeTween=function()
                        local curve={SetOnEndCallback=function(self,cb) self.onEnd=cb end}
                        function curve:Play() self.onEnd(t) end
                        return curve
                    end}
                    t['Animate'..styleKind](t,true); assert(t.Tweener==nil)
                ''')

    def prepare_switch_tweens(self):
        self.prepare_style_tween('UIStyleSwitch', 'SwitchHandleTweenFunc')
        self.check('''
            t.HandleTweener=nil; t.TrackTweener=nil; trackFrame=-1
            t.SwitchTrackTweenFunc=function(_,value) trackFrame=value end
        ''')

    def test_switch_handle_and_track_have_independent_curve_ownership(self):
        self.prepare_switch_tweens()
        self.check('''
            t:AnimateSwitchHandle(true); local old=t.HandleTweener
            t:AnimateSwitchTrack(true); local track=t.TrackTweener
            t:AnimateSwitchHandle(false); local new=t.HandleTweener
            assert(old.destroyed and not track.destroyed and t.TrackTweener==track)
            local before=frame; old:Frame(.8); old.onEnd(t)
            assert(frame==before and t.HandleTweener==new and t.TrackTweener==track)
            new:Frame(.4); track:Frame(.6); assert(frame==.4 and trackFrame==.6)
            new.onEnd(t); assert(t.HandleTweener==nil and t.TrackTweener==track)
            track.onEnd(t); assert(t.TrackTweener==nil)
        ''')

    def test_switch_static_channels_cancel_only_their_own_curves(self):
        self.prepare_switch_tweens()
        self.check('''
            t:AnimateSwitchHandle(true); local handle=t.HandleTweener
            t:AnimateSwitchTrack(true); local track=t.TrackTweener
            t:SetSwitchHandle(false)
            assert(handle.destroyed and t.HandleTweener==nil and frame==0 and t.TrackTweener==track)
            handle:Frame(.8); handle.onEnd(t); assert(frame==0)
            t:SetSwitchTrack(false)
            assert(track.destroyed and t.TrackTweener==nil and trackFrame==0)
            track:Frame(.8); track.onEnd(t); assert(trackFrame==0)
        ''')

    def test_switch_teardown_and_synchronous_completion_release_both_channels(self):
        self.prepare_switch_tweens()
        self.check('''
            setmetatable(t,{__index=_UICompoundButton}); t.EventHandlers={}; t.ButtonGroup=nil
            t:AnimateSwitchHandle(true); local handle=t.HandleTweener
            t:AnimateSwitchTrack(true); local track=t.TrackTweener
            __base={OnEndPlay=function() _UICompoundButton.OnEndPlay(t) end}
            t:OnEndPlay()
            assert(handle.destroyed and track.destroyed and t.HandleTweener==nil and t.TrackTweener==nil)
            _TweenLogic={MakeTween=function()
                local curve={SetOnEndCallback=function(self,cb) self.onEnd=cb end}
                function curve:Play() self.onEnd(t) end
                return curve
            end}
            t:AnimateSwitchHandle(true); t:AnimateSwitchTrack(true)
            assert(t.HandleTweener==nil and t.TrackTweener==nil)
        ''')

    def test_old_pagination_arrow_callback_cannot_advance_rebound_pagination(self):
        self.check('''
            local p=_UIPagination; local owner={children={}}
            function owner:GetChildByName(name) return self.children[name] end
            p.Entity=owner; p.CurrentPage=5; p.TotalPages=10
            for _,name in ipairs({'First','Last','Prev','Next'}) do
                local e=eventEntity(p); e.Parent=owner; owner.children[name]=e; p[name]=e
            end
            p.UpdatePagination=function() end; notices=0
            p.SendItemClickedEvent=function() notices=notices+1 end
            p:InitBasicButtons(); local old=p.NavigationBindings[1].eventHandler.fn
            p:InitBasicButtons(); old(p)
            assert(p.CurrentPage==5 and notices==0)
            p.First:Fire(ButtonClickEvent); assert(p.CurrentPage==1 and notices==1)
            local current=p.NavigationBindings[1].eventHandler.fn
            p:OnEndPlay(); p.CurrentPage=7; current(p)
            assert(p.CurrentPage==7 and notices==1)
        ''')

    def test_old_page_item_callback_cannot_report_reused_page(self):
        self.check('''
            local p=_UIPaginationItem; local owner={children={}}
            function owner:GetChildByName(name) return self.children[name] end
            p.Entity=owner; local e=eventEntity(p); e.Parent=owner; owner.children.Default=e
            p.DefaultEntity=e; p.SelectedEntity=nil; p.PageNumber=3; notices=0
            p:SetClickHandler(1,function(page) assert(page==7); notices=notices+1 end)
            p:Init(); local old=p.ClickBindings[1].eventHandler.fn
            p.PageNumber=7; p:Init(); old(p)
            assert(notices==0)
            e:Fire(ButtonClickEvent); assert(notices==1)
            p:OnEndPlay()
        ''')

    def test_page_item_rebind_resolves_children_after_old_sender_is_destroyed(self):
        self.check('''
            local p=_UIPaginationItem; local owner={children={}}
            function owner:GetChildByName(name) return self.children[name] end
            p.Entity=owner; local old=eventEntity(p); old.Parent=owner
            owner.children.Default=old; p.DefaultEntity=old; p.SelectedEntity=nil
            p:Init(); old.destroyed=true; old.Parent=nil
            setmetatable(old,{__index=function(_,key) error('deleted sender read: '..key) end})
            local new=eventEntity(p); new.Parent=owner; owner.children.Default=new
            p:Init()
            assert(p.DefaultEntity==new and new:Count()==1)
            p:OnEndPlay()
        ''')

    def test_counter_formatter_reentry_cannot_write_or_cancel_replacement(self):
        for duration in (0, .2):
            with self.subTest(duration=duration):
                self.h.lua.globals().counterDuration = duration
                self.check('''
                    local p=_UIMotionSequenceSupportLogic
                    p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
                    local label={Text='previous',Entity={Id='format',EnabledInHierarchy=true}}
                    completed=0; replaced=false
                    p:CountUp(label,0,100,counterDuration,{formatter=function(value)
                        if not replaced then
                            replaced=true
                            p:CountUp(label,100,150,.2,{onCompleted=function() completed=completed+1 end})
                        end
                        return tostring(value)
                    end,onCompleted=function() completed=completed+10 end})
                    if counterDuration>0 then
                        local first=p.CountTimers.format
                        _UtilLogic.ElapsedSeconds=.3; _TimerService.callbacks[first]()
                    end
                    local next=p.CountTimers.format
                    assert(next~=nil and label.Text=='previous' and completed==0)
                    _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+.3
                    _TimerService.callbacks[next]()
                    assert(label.Text=='150' and completed==1 and p.CountTimers.format==nil)
                ''')

    def test_counter_final_tick_formats_final_value_once(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local label={Entity={Id='format',EnabledInHierarchy=true}}; formats=0
            p:CountUp(label,0,100,.2,{formatter=function(value) formats=formats+1; return tostring(value) end})
            local id=p.CountTimers.format; _UtilLogic.ElapsedSeconds=.3; _TimerService.callbacks[id]()
            assert(label.Text=='100' and formats==1)
        ''')

    def test_counter_deleted_label_is_rejected_before_reading_native_entity(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local label={destroyed=true}
            setmetatable(label,{__index=function(_,key) error('deleted label read: '..key) end})
            p:CountUp(label,0,100,.2,{})
            assert(next(p.CountTimers)==nil and _TimerService.next==0)
        ''')

    def test_counter_formatter_deleted_label_releases_without_completion(self):
        self.check('''
            local p=_UIMotionSequenceSupportLogic
            p.CountTimers={}; p.CountTokens={}; p.ChainTimers={}
            local label={Entity={Id='format',EnabledInHierarchy=true}}; completed=0
            p:CountUp(label,0,100,0,{formatter=function(value)
                label.destroyed=true; label.Entity=nil
                setmetatable(label,{__index=function(_,key) error('deleted label read: '..key) end,
                    __newindex=function(_,key) error('deleted label write: '..key) end})
                return tostring(value)
            end,onCompleted=function() completed=completed+1 end})
            assert(p.CountTimers.format==nil and completed==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
