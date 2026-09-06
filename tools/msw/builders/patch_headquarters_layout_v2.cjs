// Reapply the 07 HOME layout after legacy headquarters builders; preserves entity IDs.
const {UIBuilder}=require(process.cwd()+'/.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b=UIBuilder.read('ui/HeadquartersUI.ui');
const W='ScreenRoot/Window', H=W+'/ContentRoot/HOME';
const T='MOD.Core.TextGUIRendererComponent', S='MOD.Core.SpriteGUIRendererComponent';
function rect(p,x,y,w,h){b.patch(p,{anchor:'middle-center',pivot:[0.5,0.5],pos:[x+w/2-960,540-y-h/2],rect_size:[w,h]});}
function font(p,n){b.patchComponent(p,T,{FontSize:n,MinSize:n,MaxSize:n,BestFit:false});}
b.patch('ScreenRoot',{anchor:'stretch',pos:[0,0],rect_size:[1920,1080]});
b.patch('ScreenRoot/Dim',{anchor:'stretch',pos:[0,0],rect_size:[1920,1080]});
b.patch(W,{pos:[0,0],rect_size:[1920,1080]});
b.patch(W+'/ContentRoot',{pos:[0,0]});
b.patch(H,{anchor:'middle-center',pos:[0,0],rect_size:[1920,1080]});
rect(W+'/HeaderText',280,24,620,80);font(W+'/HeaderText',40);
b.patchComponent(W+'/HeaderText',T,{HorizontalAlignment:1,VerticalAlignment:512});
b.patch(W+'/SettingsButton',{anchor:'top-right',pivot:[0.5,0.5],pos:[-320,-64],rect_size:[160,88]});
b.patch(W+'/CloseButton',{anchor:'top-right',pivot:[0.5,0.5],pos:[-320,-64],rect_size:[160,88],enable:false});
b.patch(W+'/StateText',{anchor:'top-right',pivot:[1,1],pos:[-440,-40],rect_size:[340,48]});
rect(H+'/LeaguePanel',264,176,1000,664);
b.patch(H+'/LeaguePanel/HeaderText',{anchor:'top-left',pivot:[0,1],pos:[26,-64],rect_size:[948,32]});font(H+'/LeaguePanel/HeaderText',24);
b.patchComponent(H+'/LeaguePanel/HeaderText',T,{Text:'ui.league.060',IsLocalizationKey:true});
for(let i=1;i<=12;i++){
 const p=H+'/LeaguePanel/Row'+i, y=-104-(i-1)*46;
 b.patch(p,{anchor:'top-left',pivot:[0,1],pos:[26,y],rect_size:[948,42]});font(p,26);
 b.patchComponent(p,T,{VerticalAlignment:512});
 b.patch(p+'Emblem',{anchor:'top-left',pivot:[0,1],pos:[84,y-5],rect_size:[32,32]});
 b.patchComponent(p,S,{ImageRUID:b.getComponent(H+'/LeagueStartButton',S).ImageRUID,Type:1,Color:{r:1,g:1,b:1,a:0}});
}
rect(H+'/FacilityPanel',1288,176,392,768);
b.patch(H+'/FacilityPanel/Title',{anchor:'top-center',pivot:[0.5,0.5],pos:[0,-40],rect_size:[360,48]});
b.patch(H+'/FacilityPanel/Hint',{enable:false});
const facility=['AllianceButton','ChampionsButton','HistoryButton','OperationsButton','ConvenienceButton','LeagueProfileButton'];
for(let i=0;i<facility.length;i++){rect(H+'/'+facility[i],1304+(i%2)*184,264+Math.floor(i/2)*104,176,88);b.patchComponent(H+'/'+facility[i],T,{FontSize:26,MinSize:22,MaxSize:26,BestFit:true,FontColor:b.getComponent(H+'/AllianceButton',T).FontColor});}
const aux=['LiveOpsButton','ObjectivesButton','GuideButton','AdminButton'];
for(let i=0;i<aux.length;i++){const p=W+'/'+aux[i];rect(p,1304+(i%2)*184,576+Math.floor(i/2)*104,176,88);b.patchComponent(p,S,{ImageRUID:b.getComponent(H+'/AllianceButton',S).ImageRUID,Type:1,Color:{r:1,g:1,b:1,a:1}});b.patchComponent(p,T,{FontSize:26,MinSize:24,MaxSize:26,BestFit:true,FontColor:b.getComponent(H+'/AllianceButton',T).FontColor});}
rect(H+'/HomeCosmeticBadge',1304,792,360,136);rect(H+'/HomeCosmeticText',1320,808,328,104);font(H+'/HomeCosmeticText',24);b.patchComponent(H+'/HomeCosmeticText',T,{VerticalAlignment:512,HorizontalAlignment:2,BestFit:true,MinSize:22,MaxSize:24});
rect(H+'/LeagueRechargeButton',264,856,300,88);rect(H+'/LeagueStartButton',784,856,480,88);
rect(H+'/Dock',240,960,1440,120);
const footer=['ManagementButton','ManualButton','TransferMarketButton','ShopButton','ScoutButton','MailboxButton'];
for(let i=0;i<footer.length;i++){rect(H+'/'+footer[i],264+i*232,972,216,96);b.patchComponent(H+'/'+footer[i],T,{FontSize:28,MinSize:24,MaxSize:28,BestFit:true});}
b.write('ui/HeadquartersUI.ui');console.log('HQ_LAYOUT entities='+b.listEntities().length);
