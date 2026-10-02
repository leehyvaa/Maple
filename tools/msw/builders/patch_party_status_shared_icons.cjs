// Narrow, repeatable status-strip update; preserves portrait and boss-card authoring.
const fs=require('node:fs');
const {UIBuilder}=require('./lib/project_ui_builder.cjs');
const rules=Object.fromEntries(fs.readFileSync('RootDesk/MyDesk/Data/Catalogs/PartyStatusHudPresentationRuleData.csv','utf8').trim().split(/\r?\n/).slice(1).map(l=>{const c=l.split(',');return [c[0],Number(c[1])]}));
const manifest=JSON.parse(fs.readFileSync('Assets/UI/StatusIcons/manifest.json','utf8'));
const fallback=manifest.items.find(i=>i.id==='DEFAULT').ruid;
const b=UIBuilder.read('ui/PartyStatusHudUI.ui');
const size=rules.STATUS_SLOT_SIZE,gap=rules.STATUS_SLOT_GAP,columns=Math.min(4,rules.STATUS_SLOT_COUNT);
for(const side of ['PlayerPartyRoot','RivalPartyRoot'])for(let member=1;member<=3;member++){
 const strip=`ScreenRoot/${side}/Member${member}/StatusStrip`;
 b.patch(strip,{rect_size:[128,Math.ceil(rules.STATUS_SLOT_COUNT/columns)*(size+gap)]});
 for(let n=1;n<=rules.STATUS_SLOT_COUNT;n++){
  const slot=strip+'/Slot'+n;
  const pos=[((n-1)%columns-(columns-1)/2)*(size+gap),-size/2-Math.floor((n-1)/columns)*(size+gap)];
  if(b.find(slot))b.patch(slot,{anchor:'top-center',pivot:[.5,.5],pos,rect_size:[size,size]});
  else b.sprite(slot,{anchor:'top-center',pivot:[.5,.5],pos,rect_size:[size,size],alpha:0,raycast:true,enable:false}).addComponent(slot,'MOD.Core.UITouchReceiveComponent');
  if(!b.find(slot+'/Icon'))b.sprite(slot+'/Icon',{anchor:'stretch',image_ruid:fallback,sprite_type:0,color:'#FFFFFF',alpha:1,raycast:false,enable:false});
  else b.patchComponent(slot+'/Icon','MOD.Core.SpriteGUIRendererComponent',{Type:0,Color:{r:1,g:1,b:1,a:1}});
 }
}
b.write('ui/PartyStatusHudUI.ui');
console.log('Updated six portrait status strips: 4 columns, 2 rows');
