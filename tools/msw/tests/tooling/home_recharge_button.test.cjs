'use strict';
const assert=require('node:assert/strict');
const {UIBuilder}=require('../../builders/lib/project_ui_builder.cjs');
const {applyHomeEnergyButton,applyLeagueRechargeButton}=require('../../builders/lib/home_energy_button.cjs');
const b=UIBuilder.read('ui/HeadquartersUI.ui');
const energy='ScreenRoot/Window/EnergyPurchaseButton', plus='ScreenRoot/Window/ContentRoot/HOME/LeagueRechargeButton';
const S='MOD.Core.SpriteGUIRendererComponent', B='MOD.Core.ButtonComponent', U='MOD.Core.UITransformComponent';
const geometry=JSON.stringify([energy,plus].map(p=>[b.getId(p),b.getComponent(p,U)]));
assert.deepEqual(b.getComponent(plus,U).RectSize,b.getComponent(energy,U).RectSize);
for(const p of [energy,plus]) {
  const c=b.getComponent(p,B).Colors;
  // Reproduce the partial legacy Colors object, which serializes missing fields as zero.
  b.patchComponent(p,B,{Colors:{...c,ColorMultiplier:0,SelectedColor:{r:0,g:0,b:0,a:0},FadeDuration:0}});
}
b.patchComponent(plus,U,{UIScale:{x:0.8,y:1,z:1},Scale:{x:0.8,y:1,z:1}});
applyHomeEnergyButton(b); applyLeagueRechargeButton(b);
assert.equal(JSON.stringify([energy,plus].map(p=>[b.getId(p),b.getComponent(p,U)])),geometry);
for(const p of [energy,plus]) {
  const c=b.getComponent(p,B).Colors;
  assert.equal(c.ColorMultiplier,1);
  for(const state of ['NormalColor','HighlightedColor','SelectedColor','DisabledColor'])
    assert.deepEqual(c[state],{r:1,g:1,b:1,a:1},state);
  for(const state of ['NormalColor','HighlightedColor','PressedColor','SelectedColor','DisabledColor']) assert(c[state].a*c.ColorMultiplier>0,state);
  assert.equal(b.getComponent(p,S).ImageRUID.DataId,'1195d81029a34acda40032da9f4feab1');
}
const first=JSON.stringify(b.build());applyHomeEnergyButton(b);applyLeagueRechargeButton(b);assert.equal(JSON.stringify(b.build()),first);
assert.deepEqual(b.getComponent(energy,B).Colors,b.getComponent(plus,B).Colors);
console.log('PASS recharge icons share white states/size, preserve geometry and repair legacy transparency idempotently');
