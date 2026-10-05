const fs=require('fs');
const api=require('../../.agents/skills/msw-search/scripts/msw_resource_api.cjs');
const queries=[['용암 시련의 동굴 검은 바위 바닥 moltenRock tile ground',['background','foothold']],['페리온 dryRock 갈색 돌 블록 바닥 tile ground',['background','foothold']],['snowyLightrock 눈 덮인 자연 바위 절벽 foothold',['object','foothold']],['유적 발굴지 dryRock castle 중앙 폐성',['object']],['glacierexplorer 붉은 돛 큰 탐사선 ship',['object']],['moltenRock 동굴 용암 흐르는 배경',['background']]];
(async()=>{
 const results=await Promise.allSettled(queries.map(async([q,c])=>({q,data:await api.searchResources(q,{resourceTypeFilter:['sprite'],categoryFilter:c,topK:12})})));
 fs.writeFileSync('output/background-ruid/recompose-search.json',JSON.stringify(results,null,2));
 for(const r of results){if(r.status==='rejected'){console.error(r.reason);continue;}console.log(r.value.q);console.log(r.value.data.results.map(x=>[x.id,x.payload?.width,x.payload?.height,x.dname, x.names?.ko]).slice(0,12));}
 const all=[...new Map(results.filter(r=>r.status==='fulfilled').flatMap(r=>r.value.data.results).map(x=>[x.id,x])).values()];
 await Promise.allSettled(all.map(async x=>{const u=x.payload?.thumbnail;if(u){const r=await fetch(u);if(r.ok)fs.writeFileSync('output/background-ruid/recompose-'+x.id+'.png',Buffer.from(await r.arrayBuffer()));}}));
 fs.writeFileSync('output/background-ruid/recompose-candidates.json',JSON.stringify(all,null,2));
})();
