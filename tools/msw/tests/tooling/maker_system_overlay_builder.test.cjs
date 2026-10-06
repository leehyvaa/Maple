'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'../../../..');
const {UIBuilder}=require(root+'/.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');

test('Maker overlay builds from tracked metadata without the ignored source assets',()=>{
  const scratch=fs.mkdtempSync(path.join(os.tmpdir(),'de-maker-overlay-'));
  try {
    const metadata=path.join(scratch,'Docs/Assets/MakerSystemOverlayAssets.json');
    fs.mkdirSync(path.dirname(metadata),{recursive:true});
    fs.copyFileSync(root+'/Docs/Assets/MakerSystemOverlayAssets.json',metadata);
    fs.mkdirSync(path.join(scratch,'ui'),{recursive:true});
    assert(!fs.existsSync(path.join(scratch,'SourceAssets')));
    const source=fs.readFileSync(root+'/tools/msw/builders/build_maker_system_overlay_ui.cjs','utf8');
    vm.runInNewContext(source,{
      __dirname:path.join(scratch,'tools/msw/builders'),
      require:id=>id.includes('msw_ui_builder.cjs')?{UIBuilder}:require(id),
    });
    const b=UIBuilder.read(path.join(scratch,'ui/MakerSystemOverlayUI.ui'));
    const config=JSON.parse(fs.readFileSync(metadata,'utf8'));
    assert.equal(config.groupCode,'D3vBO');
    assert.equal(b.getComponent('SystemIcons','MOD.Core.SpriteGUIRendererComponent').ImageRUID.DataId,config.ruid);
    assert.equal(b.getComponent('SystemIcons','MOD.Core.SpriteGUIRendererComponent').RaycastTarget,false);
    assert.equal(b.getComponent('MakerSystemOverlayUI','MOD.Core.UIGroupComponent').DefaultShow,false);
    assert.equal(b.getComponent('MakerSystemOverlayUI','MOD.Core.CanvasGroupComponent').BlocksRaycasts,false);
  } finally { fs.rmSync(scratch,{recursive:true,force:true}); }
});
