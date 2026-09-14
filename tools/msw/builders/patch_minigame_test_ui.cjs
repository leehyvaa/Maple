const fs = require('node:fs');
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const file = 'ui/MiniGameTestUI.ui';
const b = fs.existsSync(file) ? UIBuilder.read(file) : new UIBuilder('MiniGameTestUI', 75, true);
const hq = UIBuilder.read('ui/HeadquartersUI.ui');
const manual = UIBuilder.read('ui/ManualExplorationUI.ui');
const skin = hq.getComponent('ScreenRoot/Window/AdminButton', 'MOD.Core.SpriteGUIRendererComponent');
const buttonSkin = hq.getComponent('ScreenRoot/Window/AdminButton', 'MOD.Core.ButtonComponent');
const labels = [];
function label(ui, path, key, pos, size, font=28) {
  ui.text(path, '', { pos, rect_size:size, size:font, color:'#EDF2FC', alignment:4 });
  labels.push([`/ui/${ui === b ? 'MiniGameTestUI' : ui === hq ? 'HeadquartersUI' : 'ManualExplorationUI'}/${path}`, `ui.minigame.test.${key}`]);
}
function button(ui, path, key, pos, size=[232,88]) {
  ui.button(path, '', {pos, rect_size:size, font_size:28});
  ui.upsertComponent(path, 'MOD.Core.SpriteGUIRendererComponent', skin);
  ui.upsertComponent(path, 'MOD.Core.ButtonComponent', buttonSkin);
  if(key) labels.push([`/ui/${ui === b ? 'MiniGameTestUI' : ui === hq ? 'HeadquartersUI' : 'ManualExplorationUI'}/${path}`, `ui.minigame.test.${key}`]);
}
b.empty('ScreenRoot', {rect_size:[1920,1080],enable:false});
b.upsertComponent('ScreenRoot','MOD.Core.CanvasGroupComponent',{GroupAlpha:1,Interactable:true,BlocksRaycasts:true,Enable:true});
// Four non-overlapping outside targets leave the window itself outside the dismissal hit area.
for(const [name,pos,size] of [['Top',[0,482],[1920,116]],['Bottom',[0,-482],[1920,116]],['Left',[-795,0],[330,848]],['Right',[795,0],[330,848]]]) {
  b.button(`ScreenRoot/Dim${name}`,'',{pos,rect_size:size,bg_color:{r:0,g:0,b:0,a:0.67}});
  b.patchComponent(`ScreenRoot/Dim${name}`,'MOD.Core.ButtonComponent',{Transition:0});
}
b.panel('ScreenRoot/Window',{rect_size:[1260,848],color:'#152237',alpha:1,raycast:true});
b.patch('ScreenRoot/Window',{display_order:10});
label(b,'ScreenRoot/Window/Title','title',[0,358],[920,62],40);
button(b,'ScreenRoot/Window/Close',null,[568,362],[88,88]);
b.patchComponent('ScreenRoot/Window/Close','MOD.Core.SpriteGUIRendererComponent',{ImageRUID:{DataId:'07096261a9944312b01dee501fed7599'},Type:0});
b.patchComponent('ScreenRoot/Window/Close','MOD.Core.ButtonComponent',{Transition:0});
['MINING','LOCKPICK','SPIKE_PATH','ARROW_DODGE'].forEach((kind,i)=>button(b,`ScreenRoot/Window/${kind}`,kind,[-405+i*270,246],[248,92]));
label(b,'ScreenRoot/Window/Description','description_MINING',[0,147],[1130,92],26);
for(const [name,x] of [['PrimaryRow',-280],['SenseRow',280]]) {
  b.empty(`ScreenRoot/Window/${name}`,{pos:[x,19],rect_size:[510,116]});
  label(b,`ScreenRoot/Window/${name}/Label`,name==='PrimaryRow'?'str':'sense',[-116,0],[260,86],28);
  b.textInput(`ScreenRoot/Window/${name}/Input`,{pos:[153,0],rect_size:[200,88],font_size:34,char_limit:4,placeholder:'1–9999',content_type:2,bg_color:'#081320'});
  b.patchComponent(`ScreenRoot/Window/${name}/Input`,'MOD.Core.TextGUIRendererInputComponent',{Text:'10',AutoClear:false});
}
button(b,'ScreenRoot/Window/Grade','grade_1',[-280,-91],[510,88]);
button(b,'ScreenRoot/Window/Theme','theme_FOREST',[280,-91],[510,88]);
label(b,'ScreenRoot/Window/Preview','unapplied',[0,-195],[1120,102],27);
button(b,'ScreenRoot/Window/Apply','apply',[-280,-300],[510,88]);
button(b,'ScreenRoot/Window/Start','start',[280,-300],[510,88]);
label(b,'ScreenRoot/Window/Note','isolated',[0,-379],[1140,44],24);
b.write(file,{bind:{mlua:'RootDesk/MyDesk/Exploration/Testing/MiniGameTestUILogic.mlua',props:{ScreenRoot:'ScreenRoot',PrimaryInput:'ScreenRoot/Window/PrimaryRow/Input',SenseInput:'ScreenRoot/Window/SenseRow/Input'}}});
button(hq,'ScreenRoot/Window/MiniGameTestButton','title',[420,-106],[184,84]);
hq.patchComponent('ScreenRoot/Window/MiniGameTestButton','MOD.Core.TextGUIRendererComponent',{FontSize:23});
hq.patch('ScreenRoot/Window/AdminButton',{pos:[612,-106]});
hq.write('ui/HeadquartersUI.ui');
manual.empty('ScreenRoot/TestControls',{rect_size:[1920,1080],enable:false});
manual.patch('ScreenRoot/TestControls',{display_order:999});
button(manual,'ScreenRoot/TestControls/Back','settings',[-727,461],[310,88]);
button(manual,'ScreenRoot/TestControls/Retry','retry',[727,461],[310,88]);
label(manual,'ScreenRoot/TestControls/Title','title',[0,471],[800,58],34);
label(manual,'ScreenRoot/TestControls/Result','isolated',[0,-474],[1720,72],28);
manual.write('ui/ManualExplorationUI.ui');
// Keep static translations registered when this patch is re-run after a parent UI rebuild.
const bindingFile='RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv';
const lines=fs.readFileSync(bindingFile,'utf8').trimEnd().split(/\r?\n/);
const rows=new Map(lines.slice(1).map(line=>[line.split(',')[0],line]));
for(const [path,key] of labels) rows.set(path,`${path},${key}`);
fs.writeFileSync(bindingFile,lines[0]+'\n'+[...rows.values()].sort().join('\n')+'\n');
console.log(`Minigame tester UI and ${labels.length} localized bindings authored.`);
