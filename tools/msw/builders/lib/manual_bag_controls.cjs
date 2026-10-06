// Additive patch: retain the authored exploration shell and its existing UUIDs.
function addManualBagControls(b) {
  const bag = 'ScreenRoot/Window/InventoryRoot';
  const tile = `${bag}/ItemTemplate`;
  if (!b.hasComponent(tile, 'MOD.Core.UITouchReceiveComponent')) b.addComponent(tile, 'MOD.Core.UITouchReceiveComponent');
  b.patchComponent(tile, 'MOD.Core.SpriteGUIRendererComponent', { RaycastTarget: true });
  b.text(`${tile}/EscapeRank`, '', {anchor:'top-left',pos:[4,-3],rect_size:[102,24],size:17,bold:true,color:'#285D40',alignment:3});
  b.text(`${bag}/EscapeHint`, '비상 탈출: 위쪽 10종류 · 경험치 100%', {anchor:'top-center',pos:[0,-67],rect_size:[394,28],size:20,color:'#285D40'});
  b.patch(`${bag}/DetailText`, {anchor:'top-left',pos:[22,-618],rect_size:[388,64]});
  b.text(`${bag}/DragHint`, '끌어서 순서 변경\n쓰레기통에 놓으면 버리기', {anchor:'bottom-left',pos:[22,25],rect_size:[270,66],size:19,color:'#705642',alignment:3});
  b.sprite(`${bag}/Trash`, {sprite_type:0,anchor:'bottom-right',pos:[-16,12],rect_size:[88,88],color:'#664E42',alpha:1,raycast:true});
  // Native vector shapes keep the trash symbol crisp without font-dependent emoji.
  b.polygon(`${bag}/Trash/Bin`, {pos:[0,7],rect_size:[40,38],points:[[-15,16],[-12,-16],[12,-16],[15,16]],color:'#F5E6C8'});
  b.polygon(`${bag}/Trash/Lid`, {pos:[0,28],rect_size:[40,8],points:[[-19,-3],[19,-3],[19,3],[-19,3]],color:'#F5E6C8'});
  b.polygon(`${bag}/Trash/Handle`, {pos:[0,35],rect_size:[16,6],points:[[-7,-3],[7,-3],[7,3],[-7,3]],color:'#F5E6C8'});
  b.text(`${bag}/Trash/Label`, 'ui.manual.inventory.discard_button', {anchor:'bottom-center',pos:[0,3],rect_size:[82,24],size:18,color:'#FFF4DE'});
  b.patchComponent(`${bag}/Trash/Label`, 'MOD.Core.TextGUIRendererComponent', {IsLocalizationKey:true,AllowAutomaticTranslation:true});
  b.patchComponent('ScreenRoot/Window/RuleCodexButton', 'MOD.Core.SpriteGUIRendererComponent', {Type:0});
  b.sprite('ScreenRoot/BagDragGhost', {rect_size:[96,96],color:'#F0D9A4',alpha:0.9,raycast:false,enable:false});
  b.sprite('ScreenRoot/BagDragGhost/Icon', {rect_size:[80,80],color:'#FFFFFF',alpha:0.9,raycast:false});
  b.patchComponent('ScreenRoot/AbandonConfirmRoot/Window/YesButton','MOD.Core.ButtonComponent',{KeyCode:121});
  b.patchComponent('ScreenRoot/AbandonConfirmRoot/Window/NoButton','MOD.Core.ButtonComponent',{KeyCode:110});
  return b;
}
module.exports = { addManualBagControls };
