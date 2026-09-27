const fs=require('node:fs');
const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const {R,applyCloseChrome}=require('./lib/dungeon_explorers_theme.cjs');
const b=UIBuilder.read('ui/FacilityManagementUI.ui');
const W='ScreenRoot/Window';
function text(p,t,pos,size,font=26){b.text(p,t,{pos,rect_size:size,size:font,color:'#55351B',alignment:4,best_fit:true,min_size:20});}
function button(p,t,pos,size=[220,88]){b.button(p,t,{pos,rect_size:size,font_size:26,image_ruid:R.button,color:'#FFF1C8'});}
for(const p of ['FacilityPanel','JobPanel'])b.patch(W+'/'+p,{enable:false});
b.panel(W+'/Clinic',{pos:[0,-30],rect_size:[1480,660],color:'#FFF3D6',alpha:1,raycast:true});
text(W+'/Clinic/Title','치료소',[0,280],[900,62],36);
text(W+'/Clinic/Info','빈 슬롯의 + 버튼을 눌러 치료할 대원을 선택하세요.',[0,220],[1320,64]);
for(let i=1;i<=5;i++){let p=W+'/Clinic/Slot'+i;b.panel(p,{pos:[(i-3)*280,-15],rect_size:[260,370],color:'#F1DFB6',alpha:1});text(p+'/Title','치료 슬롯 '+i,[0,145],[230,50]);text(p+'/Info','빈 슬롯',[0,42],[230,130]);button(p+'/Action','+',[-64,-127],[112,88]);button(p+'/Cancel','치료 취소',[64,-127],[112,88]);}
button(W+'/Clinic/Upgrade','업그레이드',[600,-280],[240,88]);
const S=W+'/ScoutFocusPanel';
text(S+'/Info','스카우트 정보를 불러오는 중',[0,191],[1260,102],23);
button(S+'/Preference','성장 선호',[ -400,-312],[460,76]);
button(S+'/Upgrade','업그레이드',[505,-312],[250,76]);
for(let i=1;i<=3;i++){b.patch(S+'/Slot'+i,{pos:[(i-2)*430,-53],rect_size:[386,354]});b.patch(S+'/Slot'+i+'/Title',{pos:[0,135]});b.patch(S+'/Slot'+i+'/StatusText',{pos:[0,62],rect_size:[324,90]});b.patch(S+'/Slot'+i+'/ActionButton',{pos:[0,-35]});b.patch(S+'/Slot'+i+'/InstantButton',{pos:[0,-126]});}
// Shared medium dialog: opaque window blocks backdrop clicks inside the panel.
b.empty(W+'/FacilityDialog',{rect_size:[1920,1080],enable:false});b.patch(W+'/FacilityDialog',{display_order:980});
button(W+'/FacilityDialog/Dim','',[0,0],[1920,1080]);b.patchComponent(W+'/FacilityDialog/Dim','MOD.Core.SpriteGUIRendererComponent',{ImageRUID:{DataId:R.dim},Color:{r:0,g:0,b:0,a:0.72}});
b.panel(W+'/FacilityDialog/Panel',{rect_size:[1100,740],color:'#FFF3D6',alpha:1,raycast:true});b.patch(W+'/FacilityDialog/Panel',{display_order:10});
const D=W+'/FacilityDialog/Panel';text(D+'/Title','치료할 대원 선택',[0,315],[900,58],34);applyCloseChrome(b,D+'/Close');b.patch(D+'/Close',{pos:[492,315],anchor:'center',rect_size:[72,72]});
text(D+'/Details','',[0,65],[930,460],26);
for(let i=1;i<=6;i++)button(D+'/Row'+i,'', [0,220-(i-1)*66],[920,60]);
button(D+'/Prev','<',[-455,-225],[80,60]);text(D+'/Page','1 / 1',[0,-225],[300,50]);button(D+'/Next','>',[455,-225],[80,60]);
text(D+'/Summary','',[0,-270],[920,45],22);button(D+'/Confirm','확인',[270,-330],[370,70]);button(D+'/Cancel','취소',[-270,-330],[370,70]);
require('./patch_facility_action_touch.cjs').applyFacilityActionTouch(b);
b.write('ui/FacilityManagementUI.ui');
const locale='RootDesk/MyDesk/Data/Catalogs/LocaleGeneratedUIData.csv';let source=fs.readFileSync(locale,'utf8');source=source.replace('시설 관리,Facility Management','치료소,Clinic').replace('원정대 성장 · 시설 관리,Expedition growth and facility management','치료소,Clinic');fs.writeFileSync(locale,source);

const bindings=new Map();
for(const [path,key] of [['Clinic/Title','title'],['Clinic/Info','info'],['Clinic/Upgrade','upgrade'],['ScoutFocusPanel/Upgrade','upgrade'],['FacilityDialog/Panel/Title','select'],['FacilityDialog/Panel/Confirm','confirm'],['FacilityDialog/Panel/Cancel','cancel']])bindings.set('/ui/FacilityManagementUI/'+W+'/'+path,'ui.facility.clinic.'+key);
for(let i=1;i<=5;i++){bindings.set('/ui/FacilityManagementUI/'+W+'/Clinic/Slot'+i+'/Title','ui.facility.clinic.slot');bindings.set('/ui/FacilityManagementUI/'+W+'/Clinic/Slot'+i+'/Info','ui.facility.clinic.empty');bindings.set('/ui/FacilityManagementUI/'+W+'/Clinic/Slot'+i+'/Cancel','ui.facility.clinic.cancel_heal');}
const bindingPath='RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv';const rows=fs.readFileSync(bindingPath,'utf8').trimEnd().split(/\r?\n/);const head=rows.shift();const records=new Map(rows.map(x=>[x.split(',')[0],x]));for(const [path,key] of bindings)records.set(path,path+','+key);fs.writeFileSync(bindingPath,head+'\n'+[...records.values()].sort().join('\n')+'\n');
const manifestPath='RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv';let manifest=fs.readFileSync(manifestPath,'utf8');manifest=manifest.replace(/(LocalizedUIBindingData,[^,]+,[^,]+,)\d+(,EXACT)/,'$1'+records.size+'$2');fs.writeFileSync(manifestPath,manifest);
