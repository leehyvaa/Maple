// Keep existing UUIDs and skins; add a plain text export transport.
const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const b=UIBuilder.read('ui/OperatorCommandConsoleUI.ui');
const p='ScreenRoot/SafeArea/Window/';
b.patch(p.slice(0,-1),{rect_size:[1580,900],pos:[0,0]});
b.patch(p+'CommandInput',{pos:[-100,285],rect_size:[1180,88]});
b.patchComponent(p+'CommandInput','MOD.Core.TextGUIRendererInputComponent',{CharacterLimit:2400});
b.patch(p+'ExecuteButton',{pos:[625,285]});
b.patch(p+'StatusText',{pos:[0,210],rect_size:[1440,54]});
b.patch(p+'CandidateList',{pos:[-485,-95],rect_size:[440,490]});
b.patch(p+'CandidateList/ItemTemplate',{rect_size:[430,100]});
b.patch(p+'ResultText',{pos:[250,120],rect_size:[930,80]});
b.textInput(p+'ReportOutput',{pos:[250,-130],rect_size:[940,400],font_size:19,color:'#332A20',bg_color:'#FFF9EF',char_limit:60000,line_type:2});
b.patchComponent(p+'ReportOutput','MOD.Core.TextGUIRendererInputComponent',{AutoClear:false,LineType:2});
b.patchComponent(p+'ReportOutput','MOD.Core.TextGUIRendererComponent',{IsRichText:false,IsLocalizationKey:false,HorizontalAlignment:1,VerticalAlignment:256});
const sprite=b.getComponent(p+'ExecuteButton','MOD.Core.SpriteGUIRendererComponent');
const button=b.getComponent(p+'ExecuteButton','MOD.Core.ButtonComponent');
for(const [name,label,x] of [['DirectoryButton','전체 계정 목록',-470],['NextReportButton','다음 페이지',500]]){
 b.button(p+name,label,{pos:[x,-390],rect_size:[400,88],font_size:28,color:'#332A20'});
 b.upsertComponent(p+name,'MOD.Core.SpriteGUIRendererComponent',sprite);
 b.upsertComponent(p+name,'MOD.Core.ButtonComponent',button);
}
b.text(p+'ExportHint','결과를 전체 선택·복사하여 로컬 분석기에 붙여넣으세요.',{pos:[250,-350],rect_size:[940,36],size:20,color:'#332A20'});
b.write('ui/OperatorCommandConsoleUI.ui',{bind:{mlua:'RootDesk/MyDesk/Operator/UI/OperatorCommandConsoleUILogic.mlua',props:{ReportOutput:p+'ReportOutput',DirectoryButton:p+'DirectoryButton',NextReportButton:p+'NextReportButton'}}});
