"use strict";

// Deliberately scoped: shared dungeon overlays and approved reference screens
// must never acquire a theme through a global RUID replacement.
const fs = require('node:fs');
const path = require('node:path');
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const { R } = require('./lib/dungeon_explorers_theme.cjs');
const { applyWindowBackgroundInput } = require('./lib/window_background_input.cjs');
const root = path.resolve(__dirname, '../../..');
const assets = require('../../../Docs/Assets/HomeBlueSoftVolumeAssets.json');
const r = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const S = 'MOD.Core.SpriteGUIRendererComponent', T = 'MOD.Core.TextGUIRendererComponent';
const B = 'MOD.Core.ButtonComponent', U = 'MOD.Core.UITransformComponent';
const white = {r:1,g:1,b:1,a:1}, ink = {r:.12,g:.20,b:.35,a:1};
const targets = ['MailboxUI','LiveOpsEventBoardUI','LeagueEntryUI','ExpeditionProfileUI',
  'MagicEngravingUI','SkillLoadoutUI','SkillMasteryUI','SkillShowcaseUI',
  'MutationDifficultyEditUI','SupportInquiryUI','MiniGameTestUI','OperatorCommandConsoleUI',
  'LeagueMatchSettlementUI','LeagueStandingsTransitionUI'];
const roles = new Map(Object.entries({panel:'panel-window',modal:'panel-window',inner:'panel-content',
  paper:'panel-content',menu:'panel-dark',tooltip:'panel-dark',button:'button-secondary',
  primary:'button-primary',secondary:'button-secondary',danger:'button-danger',disabled:'button-secondary',
  tab:'button-secondary',tabSelected:'button-primary',characterSlot:'slot-dark',characterSelected:'slot-selected',
  close:'icon-close',back:'icon-back',arrowLeft:'icon-back',arrowRight:'icon-back',lock:'icon-lock',
  progressBack:'bar-track',progressEXP:'bar-mint',progressSeason:'bar-mint'}).map(([k,v])=>[R[k],v]));
for(const [id,role] of Object.entries({'25e9e89579644202805f535d038a9edb':'panel-window',
 'c24adedc9faa457daf4e4aae7cd663bb':'panel-content','9bb8e4d004fb46bb9c1b528b3c1ebf9f':'button-secondary',
 'e22dca176e7c48b39d5b40554b546e22':'button-primary','de1380bc4dda462a81801d6c31f252ba':'divider'}))roles.set(id,role);
const dark = new Set(['panel-dark','slot-dark','chip-navy','header-window-soft-blue','home-ref-header',
  'button-primary','button-secondary','button-danger','button-square'].map(k=>r[k]));
function skin(b,p,id){b.patchComponent(p,S,{ImageRUID:{DataId:r[id]},Color:white,
  Type:/^panel-(window|content|dark|inset)$/.test(id)?1:0,PreserveSprite:0,Outline:false,DropShadow:false});}
function isThemeTarget(e) {
  if (/\/ManualEmergencyConfirmRoot(?:\/|$)/.test(e.path)) return false;
  // Skill icon cooldown sweeps and stack badges are tinted flat masks (lib/skill_icon_ui.cjs), not skins.
  if (/\/(?:Cooldown|CountBackground)$/.test(e.path)) return false;
  // Spotlight dim film (e.g. EquipmentTab/ConfirmPopup/Shade/Tile1..12) is black SOLID_RUID tiles placed at
  // runtime around a lit hole; like Backdrop/Dim it is a film, not a skin. SOLID_RUID is also the flat
  // divider role, so theming it would paint white tiles over the screen.
  if (/\/Shade\/Tile\d+$/.test(e.path)) return false;
  // Headquarters also contains the approved home reference. Only these separate
  // screens may be migrated; never recolor their shared home/window ancestors.
  if (/^\/ui\/HeadquartersUI(?:\/|$)/.test(e.path)) {
    return /^\/ui\/HeadquartersUI\/(?:SettingsRoot(?:\/|$)|ScreenRoot\/Window\/ContentRoot\/(?:ALLIANCE|ALLIANCE_SOCIAL|CHAMPIONS|REPORT)(?:\/|$))/.test(e.path);
  }
  return true;
}
function apply(b, scope = () => true, residual = false) {
  // Decorative windows block the dimmer without receiving button skins or feedback.
  applyWindowBackgroundInput(b);
  const entities = b.listEntities().filter(e => isThemeTarget(e) && scope(e));
  const changed = new Set();
  for (const e of entities) {
    const s=b.getComponent(e.path,S), button=b.getComponent(e.path,B);
    if(!s || s.Color?.a===0 || /^(Dim|DismissOutside|Backdrop|Highlight)/.test(e.name) || /(?:Overlay|GradeFrame|Image|Backing|ColorSwatch|SelectionMark|Icon)$/.test(e.name) && !roles.has(s.ImageRUID?.DataId)) continue;
    let role=roles.get(s.ImageRUID?.DataId);
    if(b.hasComponent(e.path,'MOD.Core.SliderComponent') && (role==='divider'||s.ImageRUID?.DataId===r.divider))role='bar-track';
    if(s.ImageRUID?.DataId===R.notification){
      if(/Header(?:Bar)?$/.test(e.name))role='header-window-soft-blue';
      else if(e.name==='Window'||e.name==='LargeScreenSurface')role='panel-window';
      else if(button)role='button-secondary';
      else if(e.size[0]>=180&&e.size[1]>=50)role='panel-content';
    }
    if(!role)continue;
    changed.add(e.path);
    skin(b,e.path,role);
    if(button)b.patchComponent(e.path,B,{Transition:1,Colors:{...button.Colors,
      NormalColor:white,SelectedColor:white,HighlightedColor:{r:.96,g:.98,b:1,a:1},
      PressedColor:{r:.78,g:.84,b:.94,a:1},DisabledColor:{r:.60,g:.65,b:.74,a:1}}});
  }
  // Text follows the nearest painted ancestor. Transparent hit targets do not
  // determine contrast, and no item artwork / grade colors are replaced.
  for(const e of entities){
    const legacy='MOD.Core.TextComponent';
    const t=b.getComponent(e.path,T)||b.getComponent(e.path,legacy);if(!t)continue;
    if(residual){let p=e.path,affected=false;while(b.find(p)){if(changed.has(p)){affected=true;break;}const s=b.getComponent(p,S);if(s?.Color?.a>0)break;p=p.substring(0,p.lastIndexOf('/'));}if(!affected)continue;}
    let p=e.path, surface=null;
    while(p.includes('/')){const s=b.getComponent(p,S);if(s?.Color?.a>0&&s.Enable!==false){surface=s;break;}p=p.substring(0,p.lastIndexOf('/'));if(!b.find(p))break;}
    const isDark=surface && dark.has(surface.ImageRUID?.DataId);
    const u=b.getComponent(e.path,U), scale=u.UIScale?.y||1;
    const minimum=b.hasComponent(e.path,B)?24:22;
    const size=Math.max(t.FontSize,Math.min(minimum/scale,e.size[1]*.7));
    if(b.hasComponent(e.path,T))b.patchComponent(e.path,T,{Font:'Maple',FontColor:isDark?white:ink,FontSize:size,
      OutlineWidth:0,Underlay:false});
    else b.patchComponent(e.path,legacy,{Font:1,FontColor:isDark?white:ink,FontSize:Math.round(size),UseOutLine:false,DropShadow:false});
    const input='MOD.Core.TextGUIRendererInputComponent';
    if(b.hasComponent(e.path,input))b.patchComponent(e.path,input,{PlaceHolderColor:{r:.30,g:.39,b:.52,a:1}});
  }
  // Fit a header to each actual window, keeping title and all button UUIDs.
  for(const e of entities.filter(e=>e.name==='Window')){
    if(residual && !changed.has(e.path) && !b.find(e.path+'/BlueSkyHeader'))continue;
    const title=['Title','TitleText','HeaderText'].map(n=>e.path+'/'+n).find(p=>b.hasComponent(p,T));if(!title)continue;
    if(b.find(e.path+'/ThemeHeader') || b.find(e.path+'/LargeScreenHeader') || b.find(e.path+'/HeaderBar')){
      if(b.find(e.path+'/BlueSkyHeader'))b.remove(e.path+'/BlueSkyHeader');
      b.patchComponent(title,T,{FontColor:white});continue;
    }
    const tr=b.getComponent(title,U), wr=b.getComponent(e.path,U);
    const titleBottom=tr.anchoredPosition.y+(tr.AnchorsMin.y-.5)*wr.RectSize.y-tr.Pivot.y*tr.RectSize.y;
    const h=Math.max(56,Math.ceil((wr.RectSize.y/2-titleBottom)/8)*8);
    const header=e.path+'/BlueSkyHeader';
    if(!b.find(header))b.sprite(header,{image_ruid:r['header-window-soft-blue'],color:'#FFFFFF',sprite_type:0,
      anchor:'top-center',pivot:[.5,1],pos:[0,0],rect_size:[wr.RectSize.x,h],raycast:false});
    b.patch(header,{rect_size:[wr.RectSize.x,h]});
    b.patch(header,{display_order:0});
    for(const child of entities.filter(x=>x.path.substring(0,x.path.lastIndexOf('/'))===e.path)){
      const order=b.find(child.path).jsonString.displayOrder;
      if(order<=0)b.patch(child.path,{display_order:1});
    }
    b.patchComponent(title,T,{FontColor:white,FontSize:Math.max(32,Math.min(44,tr.RectSize.y*.75)),FontStyle:1});
  }
}
if(require.main===module){
  for(const name of targets){const file=path.join(root,'ui',name+'.ui');const b=UIBuilder.read(file);apply(b);b.write(file);}
}
module.exports={apply,targets,roles,isThemeTarget};
