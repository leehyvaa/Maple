// Maker-only audition screen, with bounded native GridView rows and an isolated SFX speaker.
const path = require('node:path');
const fs = require('node:fs');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/SoundShowcaseUI.ui');
const b = fs.existsSync(file) ? UIBuilder.read(file) : new UIBuilder('SoundShowcaseUI', 34, true);
const assets = require(path.join(root, 'Docs/Assets/HomeBlueSoftVolumeAssets.json'));
const panel = assets.assets.find(a=>a.id==='panel-window').ruid;
b.empty('ScreenRoot',{anchor:'stretch',enable:false});
b.addComponent('ScreenRoot','MOD.Core.CanvasGroupComponent',{GroupAlpha:1,Interactable:true,BlocksRaycasts:true});
b.panel('ScreenRoot/Backdrop',{anchor:'stretch',color:'#0B1729',raycast:true});
b.empty('ScreenRoot/Speaker');
b.addComponent('ScreenRoot/Speaker','MOD.Core.SoundComponent',{
  AudioClipRUID:'',Bgm:false,Loop:false,PlayOnEnable:false,SetCameraAsListener:false,Volume:1,Pitch:1,Mute:false,
});
const detailNames = new Set(['Name','Details','Playback','VolumeLabel','Volume','Play','Stop']);
for (const name of detailNames) if (b.find('ScreenRoot/'+name)) b.remove('ScreenRoot/'+name);
b.sprite('ScreenRoot/DetailPanel',{pos:[405,-38],rect_size:[700,620],image_ruid:panel,sprite_type:1,color:'#283F59',raycast:false});
function text(name,value,x,y,w,h,size=26) {
  if (detailNames.has(name)) {name='DetailPanel/'+name;x-=405;y+=38;}
  b.text('ScreenRoot/'+name,value,{pos:[x,y],rect_size:[w,h],size,color:'#EAF5FF',alignment:3,raycast:false});
  b.patchComponent('ScreenRoot/'+name,'MOD.Core.TextGUIRendererComponent',{
    Font:'Maple',BestFit:true,MinSize:20,MaxSize:size,Overflow:1,
  });
}
function button(name,value,x,y,w=170,h=88) {
  if (detailNames.has(name)) {name='DetailPanel/'+name;x-=405;y+=38;}
  b.button('ScreenRoot/'+name,value,{pos:[x,y],rect_size:[w,h],font_size:28,color:'#FFFFFF'});
  b.patchComponent('ScreenRoot/'+name,'MOD.Core.SpriteGUIRendererComponent',{Color:{r:.2,g:.27,b:.38,a:1}});
}
text('Title','사운드 시연',-380,382,640,64,46);
text('Subtitle','원하는 소리를 고르고 재생해 보세요.',-230,320,940,46,28);
button('Close','홈으로',670,356,180);
for(const [index,[key,label]] of [['COMMON','효과음'],['SKILL','스킬'],['MONSTER','몬스터'],['BGM','배경음악']].entries())
  button('Tab'+key,label,-611+index*173,238,157);
for (let index=1;index<=7;index++) {
  button('Sub'+index,'전체',-653+(index-1)*100,140,92);
  b.patchComponent('ScreenRoot/Sub'+index,'MOD.Core.TextGUIRendererComponent',{Font:'Maple',FontSize:22,BestFit:true,MinSize:20,MaxSize:22});
}
b.textInput('ScreenRoot/Search',{pos:[-350,42],rect_size:[700,76],placeholder:'이름 또는 사운드 키 검색',font_size:28});
b.patchComponent('ScreenRoot/Search','MOD.Core.SpriteGUIRendererComponent',{Color:{r:.15,g:.22,b:.32,a:1}});
b.patchComponent('ScreenRoot/Search','MOD.Core.TextGUIRendererComponent',{FontColor:{r:.93,g:.96,b:1,a:1}});
b.patchComponent('ScreenRoot/Search','MOD.Core.TextGUIRendererInputComponent',{PlaceHolderColor:{r:.69,g:.78,b:.88,a:1}});
b.gridView('ScreenRoot/List',{pos:[-350,-184],rect_size:[700,360],cell_size:[664,88],spacing:[0,16],fixed_count:1,padding:[8,20,8,8]});
b.addComponent('ScreenRoot/List','MOD.Core.MaskComponent',{Shape:0});
b.button('ScreenRoot/List/Template','',{rect_size:[664,88],font_size:26,enable:false,color:'#EAF5FF'});
b.patchComponent('ScreenRoot/List/Template','MOD.Core.TextGUIRendererComponent',{
  Font:'Maple',HorizontalAlignment:1,Padding:{left:18,right:18,top:8,bottom:8},BestFit:true,MinSize:22,MaxSize:26,Overflow:1,
});
text('Count','',-350,-403,700,42,24);
text('Name','사운드를 선택하세요.',401,213,590,92,36);
text('Details','',401,59,590,198,25);
text('Playback','정지 · 재생을 눌러 들어보세요.',401,-94,590,74,26);
text('VolumeLabel','시연 음량 100%',245,-186,286,44,26);
b.slider('ScreenRoot/DetailPanel/Volume',{pos:[152,-148],rect_size:[268,52],min_val:0,max_val:1,value:1,handle_size:[52,64]});
button('Play','재생',249,-284,266);
button('Stop','정지',553,-284,266);
button('Previous','이전',173,-400,170);
button('Repeat','반복 꺼짐',402,-400,250);
button('Next','다음',631,-400,170);
text('Footnote','시연 중 다른 배경음과 버튼 소리는 쉬어갑니다. 홈으로 돌아가면 배경음악이 다시 재생됩니다.',0,-485,1490,42,24);
if(fs.existsSync(file)) UIBuilder.snapshot(file);
require('./patch_sound_volume_editor.cjs').applySoundVolumeEditor(b);
b.write(file,{lint:true,strict:true});

const homeFile=path.join(root,'ui/HeadquartersUI.ui');
const home=UIBuilder.read(homeFile);
const reference=home.getComponent('ScreenRoot/Window/SkillShowcaseButton','MOD.Core.SpriteGUIRendererComponent');
home.button('ScreenRoot/Window/SoundShowcaseButton','사운드 시연',{
  pos:[469,-39.280575539568346],rect_size:[116,94],font_size:24,image_ruid:reference.ImageRUID.DataId,sprite_type:0,enable:false,color:'#FFFFFF',
});
home.patchComponent('ScreenRoot/Window/SoundShowcaseButton','MOD.Core.SpriteGUIRendererComponent',{Color:{r:1,g:1,b:1,a:1}});
home.patchComponent('ScreenRoot/Window/SoundShowcaseButton','MOD.Core.TextGUIRendererComponent',{Font:'Maple',Text:'사운드\n시연',Padding:{left:4,right:4,top:4,bottom:4}});
// Share the existing showcase slot; keep the league action and service rows clear.
home.patch('ScreenRoot/Window/SkillShowcaseButton',{pos:[341,-39.280575539568346],rect_size:[116,94]});
home.patch('ScreenRoot/Window/SkillShowcaseButton/ThemeIcon',{enable:false});
home.patchComponent('ScreenRoot/Window/SkillShowcaseButton','MOD.Core.TextGUIRendererComponent',{
  Text:'스킬\n시연',FontSize:24,Padding:{left:4,right:4,top:4,bottom:4},HorizontalAlignment:2,
});
UIBuilder.snapshot(homeFile);
home.write(homeFile,{lint:true,strict:true});
console.log('Sound showcase and home entry authored.');
