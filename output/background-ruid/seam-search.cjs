const fs=require('fs');const api=require('../../.agents/skills/msw-search/scripts/msw_resource_api.cjs');
const qs=['map/tile/dryRock.img','페리온 연속 돌벽 바닥 타일','유적의 무덤 연결 지면 돌 타일','시련의 동굴 검은 용암 균열 지면 타일','map/tile/moltenrock.img','엘나스 눈 덮인 바위 연결 바닥 타일','설원 자연 바위 윗면 평평한 발판','리에나 눈 얼음 경사 발판 이어진 지면'];
(async()=>{
 const results=await Promise.allSettled(qs.map(async q=>({q,data:await api.searchResources(q,{resourceTypeFilter:['sprite'],categoryFilter:['background','foothold','object'],topK:10})})));
 fs.writeFileSync('output/background-ruid/seam-search.json',JSON.stringify(results));
 const ids=[...new Set(results.filter(r=>r.status==='fulfilled').flatMap(r=>r.value.data.results.map(x=>x.id)))];
 const details=await Promise.allSettled(ids.map(async id=>{
 const [detail,tags]=await Promise.all([api.getResource(id),api.getResourceTags(id)]);
 if(detail.payload.thumbnail){const response=await fetch(detail.payload.thumbnail);if(!response.ok)throw Error(response.status);fs.writeFileSync('output/background-ruid/seam-'+id+'.png',Buffer.from(await response.arrayBuffer()));}
 return {id,detail,tags};}));
 fs.writeFileSync('output/background-ruid/seam-details.json',JSON.stringify(details));
 console.log(results.map(r=>r.status==='fulfilled'?[r.value.q,r.value.data.results.length]:r.reason.message));console.log('details',details.filter(r=>r.status==='fulfilled').length);
})();
