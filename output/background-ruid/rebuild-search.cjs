const fs=require('fs');const api=require('../../.agents/skills/msw-search/scripts/msw_resource_api.cjs');
(async()=>{
 const queries=['페리온 협곡 지형 돌 바닥 리소스','유적 발굴지 무너진 성벽 바닥 리소스'];
 const packs=await Promise.allSettled(queries.map(q=>api.searchResources(q,{resourceTypeFilter:['resource_pack'],topK:3})));
 fs.writeFileSync('output/background-ruid/rebuild-packs.json',JSON.stringify(packs,null,2));
 console.log('packs',packs.map(p=>p.status==='fulfilled'?p.value.results?.length:p.reason.message));
 const searches=['페리온 수직 돌 기둥 평평한 지면 타일 바닥','dryRock rock ground stone column flat top platform tile','map/tile/dryRock.img','map/obj/acc1.img dryRock castle','map/obj/guild.img syarenian rock floor','샤레니안 유적 발굴지 무너진 회녹색 성 건물','황갈색 협곡 바위 절벽 발판','돌 벽 수직 지층 지면 타일'];
 const hits=await Promise.allSettled(searches.map(async query=>({query,result:await api.searchResources(query,{resourceTypeFilter:['sprite'],categoryFilter:['background','object','foothold'],topK:10})})));
 fs.writeFileSync('output/background-ruid/rebuild-search.json',JSON.stringify(hits,null,2));
 const ids=[...new Set(hits.filter(x=>x.status==='fulfilled').flatMap(x=>x.value.result.results.map(r=>r.id)))];
 const details=await Promise.allSettled(ids.map(async id=>{const [detail,tags]=await Promise.all([api.getResource(id),api.getResourceTags(id)]);const p='output/background-ruid/rebuild-'+id+'.png';if(!fs.existsSync(p)){const r=await fetch(detail.payload.thumbnail);if(!r.ok)throw Error('thumbnail '+id);fs.writeFileSync(p,Buffer.from(await r.arrayBuffer()));}return{id,detail,tags};}));
 fs.writeFileSync('output/background-ruid/rebuild-details.json',JSON.stringify(details,null,2));
 console.log('verified',details.filter(x=>x.status==='fulfilled').length,'/',ids.length);
 for(const h of hits)console.log(h.status==='fulfilled'?[h.value.query,h.value.result.results.length]:h.reason.message);
})().catch(e=>{console.error(e);process.exitCode=1});
