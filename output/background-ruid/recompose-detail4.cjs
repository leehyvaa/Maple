const fs=require('fs');
const api=require('../../.agents/skills/msw-search/scripts/msw_resource_api.cjs');
(async()=>{const all=require('./recompose-candidates4.json');let out=[];
 for(let i=0;i<all.length;i+=12){const results=await Promise.allSettled(all.slice(i,i+12).map(async a=>{
  const [detail,tags]=await Promise.all([api.getResource(a.id),api.getResourceTags(a.id)]);
  const r=await fetch(detail.payload.thumbnail);if(!r.ok)throw Error('image '+r.status);
  fs.writeFileSync('output/background-ruid/recompose-'+a.id+'.png',Buffer.from(await r.arrayBuffer()));
  return {id:a.id,detail,tags};
 }));out.push(...results);for(const r of results)if(r.status==='rejected')console.error(r.reason);}
 fs.writeFileSync('output/background-ruid/recompose-details4.json',JSON.stringify(out,null,2));console.log('details',out.length,'success',out.filter(r=>r.status==='fulfilled').length);
})();
