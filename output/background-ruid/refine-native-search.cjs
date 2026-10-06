const fs=require('fs');const api=require('../../.agents/skills/msw-search/scripts/msw_resource_api.cjs');
(async()=>{
 const queries=['map/back/syarenoutside.img','map/obj/guild.img syarenian rock','map/obj/acc1.img dryRock artificiality ground','페리온 황갈색 수직 기둥 연결 지면'];
 const hits=await Promise.allSettled(queries.map(async query=>({query,result:await api.searchResources(query,{resourceTypeFilter:['sprite'],categoryFilter:['background','object','foothold'],topK:10})})));
 fs.writeFileSync('output/background-ruid/refine-search.json',JSON.stringify(hits,null,2));
 const ids=[...new Set(hits.filter(h=>h.status==='fulfilled').flatMap(h=>h.value.result.results.map(r=>r.id)))];
 const details=await Promise.allSettled(ids.map(async id=>{const [detail,tags]=await Promise.all([api.getResource(id),api.getResourceTags(id)]);const r=await fetch(detail.payload.thumbnail);if(!r.ok)throw Error(id);fs.writeFileSync('output/background-ruid/refine-'+id+'.png',Buffer.from(await r.arrayBuffer()));return{id,detail,tags};}));
 fs.writeFileSync('output/background-ruid/refine-details.json',JSON.stringify(details,null,2));console.log('verified',details.filter(d=>d.status==='fulfilled').length,'of',ids.length);
})().catch(e=>{console.error(e);process.exitCode=1});
