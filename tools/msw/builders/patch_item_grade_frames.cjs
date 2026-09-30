"use strict";
const fs=require("node:fs");
const path=require("node:path");
const {UIBuilder}=require("./lib/project_ui_builder.cjs");
const {applyItemGradeFrames}=require("./lib/item_grade_frame_policy.cjs");
function apply(b){applyItemGradeFrames(b);return b;}
if(require.main===module){
  const root=path.resolve(__dirname,"../../..");
  const quiet=console.log;console.log=()=>{};
  const changed=[];
  try{
    for(const file of fs.readdirSync(path.join(root,"ui")).filter(f=>f.endsWith(".ui"))){
      const target=path.join(root,"ui",file), b=UIBuilder.read(target);
      if(applyItemGradeFrames(b)>0){b.write(target);changed.push(file);}
    }
  }finally{console.log=quiet;}
  console.log(JSON.stringify({changed}));
}
module.exports={apply};
