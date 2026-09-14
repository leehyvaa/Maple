const fs = require('node:fs');
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b = UIBuilder.read('ui/ShopUI.ui');
const base = 'ScreenRoot/Window/TopBar/';
const source = base + 'CashTabButton';
const target = base + 'PackageTabButton';
if (!b.find(target)) {
  b.button(target, '패키지', {});
  for (const c of b.find(source).jsonString['@components']) {
    b.upsertComponent(target, c['@type'], structuredClone(c));
  }
}
b.patchComponent(target, 'MOD.Core.TextGUIRendererComponent', {Text:'ui.shop.package',IsLocalizationKey:true});
['PackageTabButton','CashTabButton','SupplyTabButton','ChargeTabButton'].forEach((name,i)=>{
  b.patch(base+name,{anchor:'top-left',pivot:[0,1],pos:[i*366,0],rect_size:[342,80]});
});
b.write('ui/ShopUI.ui',{bind:{mlua:'RootDesk/MyDesk/Season/UI/ShopUILogic.mlua',props:{PackageTabButton:target}}});
const file='RootDesk/MyDesk/Shared/UIShell/Bindings/ShopUIViewBindingLogic.mlua';
let script=fs.readFileSync(file,'utf8');
if(!script.includes('view.PackageTabButton')) {
  script=script.replace('local ok = true','local ok = true\n\t\te = _EntityService:GetEntity("'+b.getId(target)+'")\n\t\tif isvalid(e) and e.ButtonComponent ~= nil then view.PackageTabButton = e.ButtonComponent else ok = false end');
  fs.writeFileSync(file,script);
}
console.log('Package tab bound: '+b.getId(target));
