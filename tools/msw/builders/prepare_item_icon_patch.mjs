// Emits a reviewable patch; apply with apply_patch after every asset has been uploaded.
import fs from 'node:fs';
import {parseCsv} from '../../../GameCatalog/lib/common.mjs';
const dir='RootDesk/MyDesk/Data/Catalogs/';
const manifest=JSON.parse(fs.readFileSync('Assets/UI/ItemIcons/manifest.json','utf8'));
if(manifest.items.some(x=>!['uploaded','official'].includes(x.status))) throw Error('All icons must be uploaded or official');
const replacements=new Map(manifest.items.map(x=>[x.id,x.ruid]));
const quote=x=>/[",\n\r]/.test(String(x))?'"'+String(x).replaceAll('"','""')+'"':String(x);
let patch='*** Begin Patch\n';
function change(file,fn){
 const old=fs.readFileSync(file,'utf8').replaceAll('\r\n','\n');
 const headers=old.split('\n')[0].split(',');
 const rows=parseCsv(old,file);const originalCount=rows.length;fn(rows,headers);
 const next=headers.join(',')+'\n'+rows.map(r=>headers.map(h=>quote(r[h]??'')).join(',')).join('\n')+'\n';
 if(next===old)return;
 const oldLines=old.trimEnd().split('\n'),newLines=next.trimEnd().split('\n');
 if(oldLines.length!==originalCount+1)throw Error('Multiline CSV requires dedicated patch '+file);
 let chunks='';
 for(let i=1;i<oldLines.length;i++){
  const additions=i===oldLines.length-1&&newLines.length>oldLines.length;
  if(oldLines[i]!==newLines[i])chunks+='@@\n-'+oldLines[i]+'\n+'+newLines[i]+'\n';
  else if(additions)chunks+='@@\n '+oldLines[i]+'\n';
  if(additions)chunks+='+'+newLines.slice(oldLines.length).join('\n+')+'\n';
 }
 if(chunks)patch+='*** Update File: '+file+'\n'+chunks;
}
const extra={scout_ticket:'cash_scout_ticket',scout_instant_ticket:'cash_scout_instant',promotion_speed_ticket:'cash_promotion_speed',inheritance_booster:'cash_inheritance_booster',appearance_token:'cash_appearance_token',rename_token:'cash_rename_token'};
change(dir+'GrowthItemCatalogData.csv',rows=>{
 for(const r of rows)if(replacements.has(r.itemId)){r.iconImageRuid=replacements.get(r.itemId);const entry=manifest.items.find(m=>m.id===r.itemId);if(entry.visualGrade)r.visualGrade=entry.visualGrade;}
 const ledger=parseCsv(fs.readFileSync(dir+'ResourceLedgerData.csv','utf8'),'ledger');
 for(const [id,grade] of [['low_mana_stone','COMMON'],['mid_mana_stone','RARE'],['high_mana_stone','EPIC']]){
  if(rows.some(r=>r.itemId===id))continue;
  rows.push({sortOrder:1000+rows.length,itemId:id,matchMode:'EXACT',kind:'GATHERING_MATERIAL',storageCategory:'MATERIAL',quantitySource:'WALLET',titleKey:'ui.reward_summary.resource.'+id,descriptionKey:'ui.manual.inventory.description.'+id,iconImageRuid:replacements.get(id),enabled:'true',maintainerNote:'Generated mana stone icon shared by cargo and inventory',visualGrade:grade,visualGradeReason:'Mana stone tier'});
 }
 for(const [id,product] of Object.entries(extra)){
  if(rows.some(r=>r.itemId===id))continue;
  const entry=ledger.find(r=>r.itemId===id);if(!entry)throw Error('Missing ledger '+id);
  rows.push({sortOrder:1000+rows.length,itemId:id,matchMode:'EXACT',kind:'TICKET',storageCategory:'CONSUMABLE',quantitySource:entry.store,titleKey:`shop.product.${product}.name`,descriptionKey:`shop.product.${product}.description`,iconImageRuid:replacements.get(id),enabled:'true',maintainerNote:'Dedicated generated icon shared by inventory and shop',visualGrade:'RARE',visualGradeReason:'Utility consumable'});
 }
});
const keys=new Map(['low_mana_stone','mid_mana_stone','high_mana_stone','low_ore','high_ore','rare_resource'].map(id=>['UI.REWARD_ITEM.'+id.toUpperCase(),id]));
keys.set('UI.REWARD_ITEM.TREASURE_KEY','treasure_key');
for(const [id,key] of [['shop_monthly','UI.SHOP.MONTHLY_SUPPORT_CONTRACT'],['shop_roster','UI.SHOP.ROSTER_SLOT'],['shop_wing','UI.SHOP.WING_AURORA_ANGEL']])if(replacements.has(id))keys.set(key,id);
change(dir+'PresentationAssetData.csv',rows=>{
 for(const r of rows)if(keys.has(r.assetKey))r.ruid=replacements.get(keys.get(r.assetKey));
 for(const [key,id] of keys)if(!rows.some(r=>r.assetKey===key)){
  const base={...rows.find(r=>r.assetKey==='UI.REWARD_ITEM.RARE_RESOURCE')};
  Object.assign(base,{assetKey:key,ownerId:id,ruid:replacements.get(id),displayName:manifest.items.find(x=>x.id===id).name});rows.push(base);
 }
});
change(dir+'PresentationAssetVariantData.csv',rows=>{
 for(const r of rows)if(keys.has(r.logicalAssetKey)){const ruid=replacements.get(keys.get(r.logicalAssetKey));r.pcRuid=ruid;r.mobileRuid=ruid;}
 for(const [key,id] of keys)if(!rows.some(r=>r.logicalAssetKey===key)){
  const base={...rows.find(r=>r.logicalAssetKey==='UI.REWARD_ITEM.RARE_RESOURCE')};
  Object.assign(base,{logicalAssetKey:key,pcRuid:replacements.get(id),mobileRuid:replacements.get(id)});rows.push(base);
 }
});
console.log(patch+'*** End Patch');
