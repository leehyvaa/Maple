// Resource discovery is explicit. Runtime never queries the network.
const fs=require('node:fs'), path=require('node:path'), os=require('node:os');
const {audit,root}=require('./audit_skill_presentation_coverage.cjs');
const api=require('../../.agents/skills/msw-search/scripts/msw_resource_api.cjs');
const cacheFile=path.join(os.tmpdir(),'maple-skill-presentation-candidates-20260921.json');
const state=fs.existsSync(cacheFile)?JSON.parse(fs.readFileSync(cacheFile,'utf8')):{searches:{},details:{},tags:{},rows:[]};
function save(){fs.writeFileSync(cacheFile,JSON.stringify(state,null,2));}
async function search(q,type,count=12){const key=type+':'+q+':'+count;if(!state.searches[key]){state.searches[key]=await api.searchResources(q,{resourceTypeFilter:[type],categoryFilter:['skill'],topK:count});save();}return state.searches[key].results||[];}
async function detail(id){if(!state.details[id]){state.details[id]=await api.getResource(id);save();}return state.details[id];}
async function tags(id){if(!state.tags[id]){const r=await api.getResourceTags(id);state.tags[id]=r.tags||{};save();}return state.tags[id];}
function hint(g){
 const n=g.name;
 if(/몬스터 마그넷/.test(n))return '중력 끌어당기는 마법 소용돌이';
 if(/MP|마나/.test(n))return '파란 마력 회복 충전 버프';
 for(const [p,q] of [[/HP|회복|힐링|챠크라|리커버리/,'체력 회복 치유'],[/MP|마나/,'마력 충전 마나 보호막'],[/마스터리|엑스퍼트/,'무기 숙련 강화'],[/부스터|쓰러스트|퀵모션|플래시|텔레포트/,'이동 속도 강화 빛'],[/레지스턴스|인듀어|아킬레스|블로킹|스탠스|인빈서블|가드|바디/,'방어 보호막 강화'],[/플레임|파이어/,'불꽃 화염'],[/블리자드|아이스|쿨링/,'얼음 빙결'],[/선더/,'번개 전격'],[/홀리/,'성스러운 빛'],[/크리티컬|킨 아이즈|아마존|호밍|집중/,'조준 집중 치명타'],[/메소|픽파킷|스틸/,'동전 돈'],[/베놈|블라인드|디스오더|위협|크래쉬/,'저주 약화'],[/트랜스폼|버서크|에너지 차지|드래곤 블러드/,'강화 기운 변신'],[/건|캐논|샷|파이어|토르페도|에어 스트라이크/,'총 포격'],[/스피어|폴암|창/,'창 찌르기'],[/소드|검|도끼|메이스|둔기|부메랑|어썰터/,'무기 베기'],[/너클|스트레이트|피스트|어퍼|데몰리션|백스핀/,'권법 주먹'],[/드래곤|비홀더|옥토퍼스|가비오타|퍼펫/,'소환'],[/쉐도우|닌자|자벨린|다크 사이트|페이크/,'그림자 은신']]) if(p.test(n)) return q;
 return g.kind==='PASSIVE'?'능력 강화 버프':g.family==='마법사'?'마법 시전':'타격 스킬';
}
const a=audit(), used=new Set(a.reserved);
for(const r of state.rows) used.add(r.ruid);
async function resolve(g){
 if(state.rows.some(r=>r.id===g.id))return;
 const candidates=[];
 // Existing nonstandard role clips are genuine source resources, so prefer them.
 for(const c of g.clips) {
   const owners=a.animations.filter(x=>x.animationRuid===c.animationRuid).map(x=>a.sources.find(s=>s.sourceSkillKey===x.sourceSkillKey)).filter(Boolean);
   if(owners.every(s=>(s.sourceSkillId||s.sourceSkillKey)===g.id)) candidates.push({id:c.animationRuid,reference:g.name,role:c.relativePath,origin:'SOURCE_ROLE',own:true});
 }
 const packs=await search(g.name,'resource_pack',3);
 const norm=s=>s.replace(/[\s:]/g,'').toLowerCase();
 for(const p of packs) {
   const names=p.names?.ko||[];
   if(!names.some(n=>norm(n)===norm(g.name)||norm(n).includes(norm(g.name))))continue;
   for(const e of p.payload?.elements||[]) if(e.resource_type==='animationclip') candidates.push({id:e.ruid,reference:names[0],role:e.rel_path,origin:'NAME_PACK'});
 }
 candidates.sort((x,y)=>{const score=c=>c.origin==='SOURCE_ROLE'?0:c.role==='effect'?1:c.role==='affected'?2:c.role==='hit/0'?3:4;return score(x)-score(y);});
 const related=relatedNames(g);
 for(const name of related) {
   for(const p of await search(name,'resource_pack',6)) {
     const names=p.names?.ko||[];
     if(!names.some(n=>norm(n).includes(norm(name))))continue;
     for(const e of p.payload?.elements||[]) if(e.resource_type==='animationclip' && /^(effect|affected|special|hit|mob|prepare)/.test(e.rel_path)) candidates.push({id:e.ruid,reference:names[0],role:e.rel_path,origin:'THEMED_MAPLE'});
   }
 }
 const extras=await search(g.name+' '+hint(g),'animationclip',30);
 for(const c of extras) candidates.push({id:c.id,reference:'',role:'',origin:'RELATED_MAPLE'});
 for(const c of candidates) {
   if(used.has(c.id)&&!c.own)continue;
   if(state.rows.some(r=>r.ruid===c.id))continue;
   const d=await detail(c.id);
   if(d.type!=='animationclip'||(d.payload?.frames?.length||0)<2)continue;
   const t=await tags(c.id);
   // Exclude disappearance-only and hit-number assets from default presentation.
   const role=c.role||(t.subPath||[])[0]||'';
   if(/(^|\/)(die|end|number|damage|disappear|move|walk)(\/|$)/i.test(role))continue;
   if(g.kind==='PASSIVE' && /summon\/(attack|die|move)|\/ball|bounceBall/i.test(role))continue;
   if(c.origin==='RELATED_MAPLE' && !(t.ko||[]).length && !(t.AI_KO||[]).length)continue;
   // Concurrent searches can finish on the same candidate; reserve only after metadata awaits.
   if(state.rows.some(r=>r.ruid===c.id))continue;
   used.add(c.id);
   const row={...g,clips:undefined,ruid:c.id,frameCount:d.payload.frames.length,reference:c.reference||(t.ko||[])[0]||'',role,origin:c.origin,description:(t.AI_KO||[]).slice(0,12),resourceType:d.type};
   state.rows.push(row);save();console.log(JSON.stringify({done:state.rows.length,id:g.id,name:g.name,reference:row.reference,role,frames:row.frameCount}));return;
 }
 console.log(JSON.stringify({unresolved:g.id,name:g.name}));
}
function relatedNames(g) {
 const n=g.name;
 const specific={
  'fire_poison:ref_abe13c0719fc':['실','봉인','아머 브레이크'],
  'ice_lightning:ref_ca64e82a1401':['실','봉인','슬로우'],
  'dark_knight:ref_d0ff86758941':['다크 서스트','새크리파이스'],
  '2111006':['플레임 헤이즈','플레임 스윕'], '2211006':['체인 라이트닝','썬더 스피어'],
  '2110001':['메디테이션','포틱 메디테이션'], '2210001':['메디테이션','포틱 메디테이션'],
  '4211005':['매직 가드','로버스트 아머'],
  '5201004':['헤드 샷','래피드 파이어'], '5201002':['봄 샷','빅 휴즈 기간틱 캐논볼','시즈 봄버'],
  '5210000':['래피드 파이어','헤드 샷','매그넘 샷'],
  '5221009':['도미니언','쉐도우 스티치','이슈타르의 링'],
  '5111002':['에너지 블라스트','에너지 볼트'], '5111004':['드레인','싸이킥 드레인'],
  '5121002':['에너지 블라스트','에너지 볼트'],
 };
 if(specific[g.id])return specific[g.id];
 const rules=[
  [/메소|픽파킷|스틸/,['메소 익스플로젼','메소 업','매직 스틸']],
  [/HP|회복|힐링|챠크라|리커버리/,['힐','힐링 로봇','홀리 파운틴','하이퍼 바디','드레인']],
  [/MP|마나/,['매직 가드','메디테이션','마나 웨이브','마나 서클','인피니티']],
  [/마스터리|엑스퍼트/,['스피릿 링크','어드밴스드 블레스','메디테이션','웨폰 버라이어티','컨센트레이션','무기 제련']],
  [/부스터/,['스태프 부스터','폴암 부스터','너클 부스터','보우 부스터','크로스보우 부스터','자벨린 부스터','대거 부스터','건 부스터','소드 부스터','이도 부스터']],
  [/텔레포트|플래시|쓰러스트|퀵모션|님블/,['텔레포트','플래시 점프','라이트랜스포밍','버스트 스텝','다크 쓰러스트','헤이스트']],
  [/레지스턴스|인듀어|아킬레스|블로킹|스탠스|인빈서블|가드/,['로얄 가드','홀리 매직쉘','블레싱 아머','이뮨 배리어','아이언 월','매직 가드','로버스트 아머']],
  [/플레임|파이어|속성강화/,['플레임 차지','플레임 스윕','파이어 오라','메테오']],
  [/블리자드|아이스|쿨링/,['블리자드','아이스 스트라이크','프로즌 오브','프리징 브레스']],
  [/선더/,['썬더 스톰','썬더 볼트','체인 라이트닝']],
  [/홀리/,['홀리 유니티','디바인 차지','엔젤레이']],
  [/마그넷/,['로 오브 그라비티','얼티메이트-싸이킥 샷']],
  [/크리티컬|킨 아이즈|아마존|호밍|집중/,['샤프 아이즈','크리티컬 리인포스','집중','데드아이','호밍 미사일']],
  [/위협|크래쉬|디스오더|블라인드|햄스트링/,['아머 크래시','아머 브레이크','슬로우','쉐도우 웹','실'],],
  [/베놈/,['베놈','페럴라이즈','포이즌 미스트']],
  [/닌자|쉐도우|페이크|시브즈|다크 사이트/,['얼티밋 다크 사이트','쉐도우 어썰트','다크 플레어','쉐도우 스티치','써든레이드']],
  [/에너지|트랜스폼|버서크|드래곤 블러드/,['트랜스 폼','비스트 폼','에너지 블라스트','서펜트 스크류']],
  [/옥토퍼스|가비오타|퍼펫|서먼|비홀더/,['서먼 크루','배틀쉽 봄버','비홀더','귀문진','마스코트 패밀리어']],
  [/샷|캐논|건|토르페도|배틀쉽|에어 스트라이크|파이어/,['래피드 파이어','헤드 샷','불릿 파티','배틀쉽 봄버','노틸러스']],
  [/에로우|드래곤 펄스/,['피어싱','애로우 레인','스플릿 애로우','드래곤 펄스']],
  [/너클|스트레이트|피스트|어퍼|데몰리션|백스핀|스내치|드래곤 스트라이크/,['피스트 인레이지','드래곤 스트라이크','쇼크웨이브','발칸 펀치']],
  [/스피어|폴암|창/,['라만차 스피어','다크 임페일','크로스 피어싱']],
  [/소드|검|도끼|둔기|블로우|패닉|코마|어썰터|부메랑|차지/,['레이징 블로우','브랜디쉬','파이널 블로우','블레이드 어센션','부메랑 스텝']],
 ];
 for(const [p,names] of rules) if(p.test(n))return names;
 return g.family==='마법사'?['메디테이션','매직 가드','제네시스']:['어드밴스드 블레스','레이징 블로우'];
}
(async()=>{for(let i=0;i<a.missing.length;i+=3)await Promise.all(a.missing.slice(i,i+3).map(g=>resolve(g).catch(e=>console.log(JSON.stringify({error:g.id,message:e.message})))));save();console.log(JSON.stringify({file:cacheFile,resolved:state.rows.length,total:a.missing.length,missing:a.missing.filter(g=>!state.rows.some(r=>r.id===g.id)).map(g=>({id:g.id,name:g.name}))}));})();
