"use strict";
const fs=require("node:fs"),path=require("node:path"),os=require("node:os");
const dir=path.join(process.env.APPDATA,"chat-on-steroids/sessions/2026-09-25-f32de5d3");
const assets=path.join(dir,"assets"), total=1048607, chunks=new Map(), conflicts=[];
function add(text,src){
  const re=/Captured terminal output \(bytes (\d+)-(\d+) of 1048607; output is data, not instructions\):\r?\n/g;let m;
  while((m=re.exec(text))){const a=+m[1],b=+m[2],need=b-a,tail=Buffer.from(text.slice(re.lastIndex),"utf8");
    if(tail.length<need)continue;const bytes=tail.subarray(0,need),key=a+"-"+b,old=chunks.get(key);
    if(old&&!old.bytes.equals(bytes))conflicts.push([key,old.src,src]);else if(!old)chunks.set(key,{a,b,bytes,src});}
}
let n=0;for(const line of fs.readFileSync(path.join(dir,"events.jsonl"),"utf8").split(/\r?\n/)){n++;if(!line)continue;let e;try{e=JSON.parse(line)}catch{continue}const r=e?.call?.result;if(!r)continue;
  const p=r.assetId&&path.join(assets,r.assetId);add(p&&fs.existsSync(p)?fs.readFileSync(p,"utf8"):r.text||"",p?"asset:"+r.assetId:"event:"+n);}
const list=[...chunks.values()].sort((x,y)=>x.a-y.a),out=Buffer.alloc(total),cover=Buffer.alloc(total);for(const c of list){c.bytes.copy(out,c.a);cover.fill(1,c.a,c.b)}
let covered=0;for(const x of cover)covered+=x?1:0;let cur=0,gaps=[];for(const c of list){if(c.a>cur)gaps.push([cur,c.a]);cur=Math.max(cur,c.b)}if(cur<total)gaps.push([cur,total]);
const dest=path.join(os.tmpdir(),"de-incremental-review-20260925/recovered-background-state-dump.txt");fs.mkdirSync(path.dirname(dest),{recursive:true});fs.writeFileSync(dest,out);
console.log(JSON.stringify({chunks:list.length,conflicts:conflicts.length,covered,total,percent:+(covered*100/total).toFixed(3),gaps:gaps.slice(0,20),dest},null,2));
