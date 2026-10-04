"use strict";
// Same hover target and tooltip skin as the dimension-crystal counter; preserve existing chip UUIDs.
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const root=path.resolve(__dirname,'../../..');
const file=path.join(root,'ui/FacilityManagementUI.ui');
// The project builder also applies this policy after fullscreen regeneration.
UIBuilder.read(file).write(file);
const check=UIBuilder.read(file);
for(const name of ['ScoutTicketChip','ScoutInstantChip']){
 const chip='ScreenRoot/Window/'+name;
 if(!check.hasComponent(chip+'/HoverArea','MOD.Core.UITouchReceiveComponent'))throw Error('missing hover receiver');
 if(check.find(chip+'/BalanceTooltip').jsonString.enable)throw Error('tooltip must start hidden');
}
console.log('Scout ticket tooltip builder checks passed');
