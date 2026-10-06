// Section 12 of Docs/plan/UIUX_Layout_Draft_v2_example.html.
// Builder-only, repeatable layout patch. Existing bindings and purchase/bid routes survive.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { R } = require('./lib/dungeon_explorers_theme.cjs');
const T = 'MOD.Core.TextGUIRendererComponent';
const S = 'MOD.Core.SpriteGUIRendererComponent';
const U = 'MOD.Core.UITransformComponent';
const B = 'MOD.Core.ButtonComponent';
const W = 'ScreenRoot/Window';
const MARKET_ROW_COUNT = 6;
function removeRetiredMarketRows(b) {
  // GetRowButtons and pagination use six slots. These two old bindings have no caller.
  for (const index of [7, 8]) {
    const p = W + '/ListPanel/ListingRow' + index;
    if (b.find(p)) b.remove(p);
  }
  return b;
}
const C = { paper:'#FBF3DC', paper2:'#F3E9CF', card:'#FFF8E6', border:'#E6D8B6', navy:'#3A4868', deep:'#2B3650', gold:'#F5C531', ink:'#2B2F3A', muted:'#5B6274' };
function patchHeaderDismissOrder(b) {
  // Mirror the existing runtime chrome order without regenerating the layout.
  const parent = b.find(W).path;
  const targets = ['CloseButton', 'DismissHomeButton'].map(name => parent + '/' + name)
    .filter(p => b.find(p));
  const siblings = b.listEntities().filter(e => e.path.slice(0, e.path.lastIndexOf('/')) === parent
    && !targets.includes(e.path));
  const last = Math.max(0, ...siblings.map(e => b.find(e.path).jsonString.displayOrder ?? 0));
  targets.forEach((p, index) => b.patch(p, { display_order: last + index + 1 }));
  return b;
}
function patchTransactionTouchTargets(b, name) {
  // Preserve transaction fields and callbacks while reserving space for 88px controls.
  if (name === 'ShopUI') {
    const p = 'ScreenRoot/ConfirmPopup/Panel';
    b.patch(p, { pos: [-480, -224], rect_size: [960, 632] });
    b.patch(p + '/QuantityRow', { pos: [612, -208], rect_size: [316, 88] });
    for (const [child, width] of [['Minus',88],['Count',116],['Plus',88]]) {
      b.patch(p + '/QuantityRow/' + child, { rect_size: [width, 88] });
    }
    for (const [child, x, y] of [['CostRows',32,312],['Price',56,316],['PayBalance',56,366],
      ['Prompt',32,432],['NoButton',200,520],['YesButton',496,520]]) b.patch(p + '/' + child, { pos: [x, -y] });
  } else if (name === 'TransferMarketUI') {
    b.patch(W + '/RefreshButton', { rect_size: [464, 88] });
    const p = W + '/DetailPanel';
    // The rating strip ends at y=281; keep its gap and the 16px gap before BidText.
    b.patch(p + '/InfoScroll', { pos: [24, -300], rect_size: [432, 140] });
    b.patch(p + '/BidText', { pos: [24, -456] });
    b.patch(p + '/BidButton', { pos: [252, -512], rect_size: [204, 88] });
    b.patch(p + '/BidAmountInput', { pos: [24, -512], rect_size: [204, 88] });
    b.patch(p + '/PolicyText', { pos: [24, -616] });
  } else throw Error('Unsupported transaction UI: ' + name);
  return b;
}
function rgba(hex) { return { r:parseInt(hex.slice(1,3),16)/255, g:parseInt(hex.slice(3,5),16)/255, b:parseInt(hex.slice(5,7),16)/255, a:1 }; }
function helpers(b) {
  function box(p,x,y,w,h,screen=false) {
    b.patch(p,{anchor:screen?'top-center':'top-left',pivot:[0,1],pos:[screen?x-960:x,-y],rect_size:[w,h]});
    b.patchComponent(p,U,{UIScale:{x:1,y:1,z:1},Scale:{x:1,y:1,z:1}});
  }
  function skin(p,color,raycast=false) {
    b.patchComponent(p,S,{ImageRUID:{DataId:R.dim},Color:rgba(color),LocalScale:{x:1,y:1},LocalPosition:{x:0,y:0},Type:1,PreserveSprite:0,RaycastTarget:raycast,Outline:false,DropShadow:false});
  }
  function font(p,size,color=C.ink,align=1) {
    b.patchComponent(p,T,{Font:'Maple',FontSize:size,MinSize:24,MaxSize:size,BestFit:true,FontColor:rgba(color),HorizontalAlignment:align,VerticalAlignment:512,Overflow:1,OutlineWidth:0,Underlay:false,Padding:{left:0,right:0,top:0,bottom:0}});
  }
  function panel(p,x,y,w,h,color,screen=false,order=0) {
    if(!b.find(p)) b.panel(p,{image_ruid:R.dim,raycast:false});
    box(p,x,y,w,h,screen); skin(p,color); b.patch(p,{display_order:order});
  }
  function label(p,text,x,y,w,h,size=26,color=C.ink,align=1,screen=false) {
    if(!b.find(p)) b.text(p,text,{size,color,raycast:false});
    box(p,x,y,w,h,screen); font(p,size,color,align);
  }
  function button(p,x,y,w,h,color=C.navy,screen=false) {
    box(p,x,y,w,h,screen); skin(p,color,true); font(p,28,color===C.navy?C.card:C.ink,2);
    b.patchComponent(p,B,{Transition:1});
  }
  function icon(p,x,y,w,h,ruid,screen=false) {
    if(!b.find(p)) b.sprite(p,{image_ruid:ruid,raycast:false});
    box(p,x,y,w,h,screen);
    // Keep the image in its authored UI rect; asset pivots must not shift slot icons.
    b.patch(p,{pivot:[.5,.5],pos:[(screen?x-960:x)+w/2,-y-h/2]});
    b.patchComponent(p,S,{ImageRUID:{DataId:ruid},Color:rgba('#FFFFFF'),LocalPosition:{x:0,y:0},LocalScale:{x:1,y:1},Type:0,PreserveSprite:0,RaycastTarget:false});
  }
  function frame() {
    for(const p of ['ScreenRoot','ScreenRoot/Dim',W]) {
      b.patch(p,{anchor:'stretch',pos:[0,0],rect_size:[1920,1080],pivot:[.5,.5]});
      b.patchComponent(p,U,{UIScale:{x:1,y:1,z:1},Scale:{x:1,y:1,z:1},OffsetMin:{x:0,y:0},OffsetMax:{x:0,y:0}});
    }
    skin(W,C.paper,true); skin('ScreenRoot/Dim',C.paper,true);
    panel(W+'/HeaderBar',0,0,1920,128,C.navy,true,800);
    b.patchComponent(W+'/HeaderBar',U,{AnchorsMin:{x:0,y:1},AnchorsMax:{x:1,y:1},OffsetMin:{x:0,y:-128},OffsetMax:{x:0,y:0},Pivot:{x:.5,y:1},anchoredPosition:{x:0,y:0}});
    panel(W+'/FooterBackground',0,960,1920,120,C.paper2,true,0);
    b.patchComponent(W+'/FooterBackground',U,{AnchorsMin:{x:0,y:0},AnchorsMax:{x:1,y:0},OffsetMin:{x:0,y:0},OffsetMax:{x:0,y:120},Pivot:{x:.5,y:0},anchoredPosition:{x:0,y:0}});
    box(W+'/CloseButton',1584,20,88,88,true); skin(W+'/CloseButton',C.deep,true);
    b.patch(W+'/CloseButton',{display_order:990});
    b.patchComponent(W+'/CloseButton',T,{Enable:false});
    // The close asset includes transparent padding; use the full 88px hit area.
    icon(W+'/CloseButton/Icon',0,0,88,88,R.close);
    b.patch(W+'/CloseButton/Icon',{display_order:1});
  }
  return {box,skin,font,panel,label,button,icon,frame};
}

function patchShop() {
  const path='ui/ShopUI.ui', b=UIBuilder.read(path);
  const {box,skin,font,panel,label,button,icon,frame}=helpers(b);
  frame();
  label(W+'/HeaderBar/Title','상점',280,0,650,128,44,C.card,1,true);
  panel(W+'/HeaderBar/TokenChip',1032,28,248,72,C.deep,true,0);
  panel(W+'/HeaderBar/CrystalChip',1304,28,248,72,C.deep,true,0);
  icon(W+'/HeaderBar/TokenIcon',1052,44,40,40,'cdb33c8958134b088627c56ba0731bbd',true);
  icon(W+'/HeaderBar/DimensionCrystalIcon',1324,44,40,40,'993f0fd20a95418aae6b9bf894307dc2',true);
  label(W+'/HeaderBar/BalanceText','0',1104,40,156,48,30,C.card,4,true);
  label(W+'/HeaderBar/DimensionCrystalHudText','0',1376,40,156,48,30,C.card,4,true);
  for(const n of ['Title','TokenIcon','DimensionCrystalIcon','BalanceText','DimensionCrystalHudText']) b.patch(W+'/HeaderBar/'+n,{display_order:10});
  box(W+'/TopBar',240,136,1440,88,true); skin(W+'/TopBar',C.paper);
  if(!b.find(W+'/TopBar/PackageTabButton')) b.button(W+'/TopBar/PackageTabButton','패키지',{});
  ['PackageTabButton','CashTabButton','SupplyTabButton','ChargeTabButton'].forEach((n,i)=>button(W+'/TopBar/'+n,i*366,0,342,88,i===0?C.gold:C.navy));
  b.patch(W+'/TopBar/InventoryText',{enable:false});
  panel(W+'/InnerFill',264,248,1416,688,C.paper2,true,0);
  for(let i=1;i<=6;i++) {
    const p=W+'/ProductCard'+i;
    button(p,288+((i-1)%2)*700,272+Math.floor((i-1)/2)*216,680,200,C.card,true);
    b.patch(p,{display_order:20});
    panel(p+'/IconFrame',24,36,128,128,C.paper2,false,0);
    icon(p+'/IconFrame/Icon',12,12,104,104,R.star);
    b.patch(p+'/IconFrame/Icon',{enable:false});
    label(p+'/ProductName'+i,'',176,32,480,48,32);
    label(p+'/ProductDesc'+i,'',176,86,480,56,26,C.muted);
    b.patchComponent(p+'/ProductDesc'+i,T,{VerticalAlignment:256});
    panel(p+'/PriceBox'+i,400,144,256,44,C.paper2,false,1);
    label(p+'/PriceBox'+i+'/ProductPrice'+i,'',12,0,232,44,26,C.ink,4);
    box(p+'/DoubleBadge'+i,176,92,84,48); skin(p+'/DoubleBadge'+i,C.gold); font(p+'/DoubleBadge'+i,28,C.ink,2);
    box(p+'/LimitBadge'+i,272,92,164,48); skin(p+'/LimitBadge'+i,C.paper2); font(p+'/LimitBadge'+i,24,C.ink,2);
    label(p+'/BonusAmount'+i,'',448,92,208,48,28,C.ink,4);
  }
  box(W+'/BottomBar',240,960,1440,120,true); skin(W+'/BottomBar',C.paper2);
  b.patch(W+'/BottomBar/SelectionText',{enable:false});
  box(W+'/BottomBar/SelectionText',0,0,1,1);
  label(W+'/BottomBar/StatusText','',40,28,840,64,28,C.muted);
  const pg=W+'/BottomBar/Pagination';
  box(pg,960,16,440,88);
  box(pg+'/Prev',28,0,88,88); box(pg+'/Next',324,0,88,88);
  b.patch(pg+'/ScrollLayout',{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[88,88]});
  for(const n of ['Prev','Next']) {
    skin(pg+'/'+n,C.navy,true);
    icon(pg+'/'+n+'/Arrow',23,23,42,42,n==='Prev'?R.arrowLeft:R.arrowRight);
  }
  for(const n of ['Default','Selected']) {
    const p=pg+'/Item/'+n;
    skin(p,n==='Selected'?C.gold:C.card,true); font(p,28,C.ink,2);
  }
  // Compact purchase details; every existing transaction field remains bound.
  const p='ScreenRoot/ConfirmPopup/Panel';
  box(p,480,240,960,600,true); skin(p,C.card,true);
  panel(p+'/HeaderBackground',0,0,960,88,C.navy,false,0);
  label(p+'/Name','',32,12,896,64,36,C.card); b.patch(p+'/Name',{display_order:10});
  panel(p+'/IconFrame',32,112,160,160,C.paper2);
  icon(p+'/Icon',48,128,128,128,R.star);
  label(p+'/Desc','',224,112,704,80,26,C.muted);
  b.patchComponent(p+'/Desc',T,{VerticalAlignment:256});
  label(p+'/Owned','',224,204,704,44,26);
  panel(p+'/CostRows',32,284,896,104,C.paper2);
  label(p+'/Price','',56,288,516,44,28);
  label(p+'/PayBalance','',56,338,840,44,26);
  box(p+'/QuantityRow',612,200,316,72);
  button(p+'/QuantityRow/Minus',0,0,88,72,C.navy);
  label(p+'/QuantityRow/Count','1',100,0,116,72,28,C.ink,2);
  button(p+'/QuantityRow/Plus',228,0,88,72,C.navy);
  // Owned text stops before the quantity control.
  box(p+'/Owned',224,204,364,64);
  label(p+'/Prompt','',32,400,896,64,28,C.ink,2);
  button(p+'/NoButton',200,488,264,88,C.navy);
  button(p+'/YesButton',496,488,264,88,C.gold);
  for(const n of ['Desc','Owned','Price','PayBalance','Icon','QuantityRow','Prompt','NoButton','YesButton']) b.patch(p+'/'+n,{display_order:10});
  patchHeaderDismissOrder(b);
  patchTransactionTouchTargets(b, 'ShopUI');
  b.write(path,{lint:true,strict:true});
}

// Widths total 864; all columns stay within the 880px row (8px side padding).
const columns=[['Source',88],['Name',144],['Level',56],['Stats',240],['Power',92],['Price',140],['Remaining',104]];
function patchMarket() {
  const path='ui/TransferMarketUI.ui',b=UIBuilder.read(path);
  const {box,skin,font,panel,label,button,icon,frame}=helpers(b);
  frame();
  label(W+'/Title','이적시장',280,0,700,128,44,C.card,1,true);
  panel(W+'/HeaderBar/MesoChip',1216,28,336,72,C.deep,true,0);
  icon(W+'/HeaderBar/MesoIcon',1236,44,40,40,'b52e57c7de6948e89ba291abb678aca6',true);
  label(W+'/BalanceText','0',1288,40,244,48,30,C.card,4,true);
  b.patch(W+'/HeaderBar/MesoIcon',{display_order:10});
  for(const n of ['Title','BalanceText']) b.patch(W+'/'+n,{display_order:900});
  // The current service exposes a combined roster and refresh, not speculative filter tabs.
  panel(W+'/RosterBar',240,136,952,80,C.navy,true);
  label(W+'/ListPanel/Header','유저 방출 · 일일 생성 명단',0,0,864,80,30,C.card);
  button(W+'/RefreshButton',1216,136,464,80,C.navy,true);
  panel(W+'/ListPanel',264,248,912,688,C.paper2,true,20);
  // Preserve the existing localized header path while placing it in the bar above.
  box(W+'/ListPanel/Header',24,-112,864,80);
  b.patch(W+'/ListPanel/ColumnHeader',{enable:false});
  box(W+'/ListPanel/ColumnHeader',0,0,1,1);
  panel(W+'/ListPanel/ColumnBackground',16,16,880,48,C.navy);
  let x=24;
  for(const [name,width] of columns) {
    label(W+'/ListPanel/Column'+name,'',x,16,width,48,24,C.card,2);
    if(name==='Stats') box(W+'/ListPanel/Column'+name,x,12,width,56);
    x+=width;
  }
  removeRetiredMarketRows(b);
  for(let i=1;i<=MARKET_ROW_COUNT;i++) {
    const p=W+'/ListPanel/ListingRow'+i;
    button(p,16,80+(i-1)*100,880,88,C.card);
    b.patch(p,{enable:true,display_order:10});
    b.patchComponent(p,T,{Text:''});
    let x=8;
    for(const [name,width] of columns) {
      label(p+'/'+name,'',x+4,8,width-8,72,name==='Stats'?24:26,C.ink,name==='Name'?1:2);
      x+=width;
    }
  }
  // Keep existing navigation UUIDs. Negative parent offsets place these on the footer.
  button(W+'/ListPanel/PreviousButton',228,728,88,88,C.navy);
  label(W+'/ListPanel/PageText','1 / 1',332,728,216,88,28,C.ink,2);
  button(W+'/ListPanel/NextButton',564,728,88,88,C.navy);
  panel(W+'/DetailPanel',1200,248,480,688,C.card,true,20);
  const d=W+'/DetailPanel';
  label(d+'/Header','캐릭터 상세 · 입찰 정보',24,16,432,48,28);
  panel(d+'/PortraitFrame',24,80,160,176,C.paper2);
  b.avatar(d+'/PortraitFrame/Avatar',{anchor:'top-left',pivot:[0,1],pos:[0,0],rect_size:[160,176],preserve_avatar:1,raycast:false,enable:false});
  b.upsertComponent(d+'/PortraitFrame/Avatar','MOD.Core.CostumeManagerComponent',{Enable:true,UseCustomEquipOnly:true,DefaultEquipUserId:''});
  label(d+'/CharacterName','',200,80,256,56,30);
  label(d+'/PowerSummary','',200,140,256,40,26);
  label(d+'/PriceSummary','',200,180,256,40,26);
  label(d+'/TimeSummary','',200,220,256,40,24,C.muted);
  b.patch(d+'/DetailText',{enable:false});
  box(d+'/DetailText',0,0,1,1);
  b.scrollLayout(d+'/InfoScroll',{anchor:'top-left',pivot:[0,1],pos:[24,-300],rect_size:[432,140],layout_type:1,spacing:0,use_scroll:true,padding:[0,0,0,0]});
  b.patchComponent(d+'/InfoScroll','MOD.Core.ScrollLayoutGroupComponent',{Thickness:8,Visible:1,VerticalDirection:3,MovementType:2});
  label(d+'/InfoScroll/DetailContent','',0,0,416,432,24);
  b.patchComponent(d+'/InfoScroll/DetailContent',T,{BestFit:false,VerticalAlignment:256,Overflow:0});
  label(d+'/BidText','',24,504,432,40,26,C.muted);
  button(d+'/BidButton',252,552,204,72,C.gold);
  box(d+'/BidAmountInput',24,552,204,72); skin(d+'/BidAmountInput','#FFFFFF',true); font(d+'/BidAmountInput',28,C.ink,2);
  // Policy remains readable beneath the actions, in two compact lines.
  label(d+'/PolicyText','',24,628,432,56,24,C.muted);
  label(W+'/StatusText','',944,984,712,64,28,C.muted,1,true);
  patchHeaderDismissOrder(b);
  patchTransactionTouchTargets(b, 'TransferMarketUI');
  b.write(path,{lint:true,strict:true,bind:{mlua:'RootDesk/MyDesk/Market/UI/TransferMarketUILogic.mlua',props:{DetailText:d+'/InfoScroll/DetailContent'}}});
}

module.exports={patchShop,patchMarket,patchHeaderDismissOrder,patchTransactionTouchTargets,removeRetiredMarketRows,MARKET_ROW_COUNT};
if(require.main===module) {
  const target=process.argv[2]||'all';
  if(target==='retired-market-only') {
    const file='ui/TransferMarketUI.ui';
    removeRetiredMarketRows(UIBuilder.read(file)).write(file);
  }
  if(target==='chrome-only') {
    for(const name of ['ShopUI','TransferMarketUI']) {
      const file='ui/'+name+'.ui';
      patchHeaderDismissOrder(UIBuilder.read(file)).write(file);
    }
  }
  if(target==='touch-only') {
    for(const name of ['ShopUI','TransferMarketUI']) {
      const file='ui/'+name+'.ui';
      patchTransactionTouchTargets(UIBuilder.read(file), name).write(file);
    }
  }
  if(target==='all'||target==='shop') patchShop();
  if(target==='all'||target==='market') patchMarket();
}
