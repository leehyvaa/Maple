// Reapply after the headquarters and expedition dispatch builders.
const fs = require('node:fs');
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const hq = UIBuilder.read('ui/HeadquartersUI.ui');
const dispatch = UIBuilder.read('ui/ExpeditionDispatchUI.ui');
const old = 'ScreenRoot/Window/ContentRoot/HOME/HistoryButton';
const target = 'ScreenRoot/Window/HistoryButton';
const source = hq.find(old) ? hq : dispatch;
const sourcePath = hq.find(old) ? old : target;
const sprite = source.getComponent(sourcePath, 'MOD.Core.SpriteGUIRendererComponent');
const button = source.getComponent(sourcePath, 'MOD.Core.ButtonComponent');
dispatch.button(target, 'ui.asset.258', {anchor:'bottom-left', pivot:[.5,.5], pos:[140,86],
  rect_size:[240,88], font_size:26, color:'#FFF1C8', is_localization_key:true});
dispatch.upsertComponent(target, 'MOD.Core.SpriteGUIRendererComponent', sprite);
dispatch.upsertComponent(target, 'MOD.Core.ButtonComponent', button);
dispatch.patchComponent(target, 'MOD.Core.TextGUIRendererComponent', {Font:'Maple',BestFit:true,MinSize:23,MaxSize:26});
dispatch.patch(target,{display_order:1100});
dispatch.write('ui/ExpeditionDispatchUI.ui', {bind:{mlua:'RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua',
  props:{HistoryButton:target}}});
if(hq.find(old))hq.remove(old);
hq.write('ui/HeadquartersUI.ui');
const file='RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv';
const rows=fs.readFileSync(file,'utf8').trimEnd().split(/\r?\n/);
const header=rows.shift();
const mapping=new Map(rows.map(row=>[row.split(',')[0],row]));
mapping.delete('/ui/HeadquartersUI/'+old);
mapping.set('/ui/ExpeditionDispatchUI/'+target,'/ui/ExpeditionDispatchUI/'+target+',ui.asset.258');
fs.writeFileSync(file,header+'\n'+[...mapping.values()].sort().join('\n')+'\n');
