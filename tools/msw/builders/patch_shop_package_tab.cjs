const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { buildTarget, TARGETS } = require('../generate_priority1_view_bindings.cjs');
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
  b.patch(base+name,{anchor:'top-left',pivot:[0,1],pos:[i*366,0],rect_size:[342,88]});
});
b.write('ui/ShopUI.ui',{bind:{mlua:'RootDesk/MyDesk/Season/UI/ShopUILogic.mlua',props:{PackageTabButton:target}}});
buildTarget(...TARGETS.find(row => row[1] === 'ShopUI'));
console.log('Package tab bound: '+b.getId(target));
