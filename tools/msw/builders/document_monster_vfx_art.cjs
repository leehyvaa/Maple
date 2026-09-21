'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
const write=(p,s)=>fs.writeFileSync(path.join(root,p),s);
const manifestPath='Assets/MonsterSkillVFX/manifest.json';
const m=JSON.parse(read(manifestPath));
if(m.runtimeApplied || m.supersededBy) throw new Error('Artwork research is applied or superseded. Maintain Monster_Skill_Active_RUID_Mapping.json and the current mapping document; do not regenerate pre-application research.');
assert.equal(m.rows.length,54);
for(const r of m.rows)for(const f of r.frames)assert.match(f.ruid||'',/^[0-9a-f]{32}$/);
const ids=new Set(m.rows.flatMap(r=>r.frames.map(f=>f.ruid)));
let hashOwner=new Map(),idOwner=new Map();
for(const r of m.rows)for(const f of r.frames){
 for(const [map,key] of [[hashOwner,f.sha256],[idOwner,f.ruid]]){assert.ok(!map.has(key)||map.get(key)===r.key,'Cross-skill duplicate');map.set(key,r.key);}
}
const epath='Docs/plan/Monster_Skill_RUID_Evidence.json',e=JSON.parse(read(epath));
const oldCounts=e.customArtwork?.previousCounts??{...e.counts};
for(const r of m.rows){
 const old=e.rows.find(x=>x.key===r.key);assert.equal(old.skillId,r.skillId);
 if(!old.previousSearchCandidate)old.previousSearchCandidate=Object.fromEntries(['status','role','ruid','gap','packId','relativePath','resourceType','width','height','frameCount','previewUrl','sourcePaths','aiTags'].map(k=>[k,old[k]]));
 Object.assign(old,{status:'CUSTOM_SPRITE_REGISTERED',role:'전용 원화 프레임 (클립 조립 전)',ruid:r.frames[1].ruid,resourceType:'sprite',width:128,height:128,frameCount:1,packId:null,relativePath:r.frames[1].png,previewUrl:null,sourcePaths:r.frames.map(f=>f.source),aiTags:[],gap:'전용 원화 등록. 문서의 시전·타격·유지·종료 전체 클립, 실제 결과 cue 연결 및 Maker 시연 검증은 남음.',sourceArtReviewed:true,visualVerified:false,applied:false,customFrames:r.frames,animationClipRegistered:false});
}
e.date='2026-09-21';e.scope='공식 후보 검색 + 미매칭 48종/출처 보류 6종의 전용 원화 제작·그룹 등록';
e.counts=e.rows.reduce((a,r)=>(a[r.status]=(a[r.status]||0)+1,a),{});
e.customArtwork={manifest:manifestPath,skills:54,frameSlots:162,uniqueSpriteRuids:ids.size,sourceArtReviewedCount:54,animationClipRegisteredCount:0,runtimeAppliedCount:0,previousCounts:oldCounts};
e.uniqueCandidateRuids=new Set(e.rows.filter(r=>r.status==='PARTIAL_CANDIDATE').map(r=>r.ruid)).size;
e.currentMainRuidCount=new Set(e.rows.map(r=>r.ruid).filter(Boolean)).size;
e.customRuidCollisions=[];
for(const p of e.collisionCheckedFiles){const content=read(p);for(const id of ids)if(content.includes(id))e.customRuidCollisions.push({path:p,ruid:id});}
assert.equal(e.customRuidCollisions.length,0);
// Keep the extra search audit in the repository; do not promote rejected clips.
e.followupResearch={date:'2026-09-21',rejectedVisualCandidates:[
 {key:'VFX-M009',ruid:'84f51053f4fe4b8cadb2ec85dcbcada3',reason:'미리보기의 x3 숫자가 단타 기획과 맞지 않음'},
 {key:'VFX-M016',ruid:'1f5737a9a48646259d957a7cebb73916',reason:'방어 약화 방향의 아이콘이 방어 강화와 충돌'},
 {key:'VFX-M019',ruid:'dc71d7dbcbea4ac28876425c9069eb81',reason:'스캔 파형이 아닌 원숭이/북 그림'},
 {key:'VFX-M039',ruid:'3ff3db28061b4857b13240748dace993',reason:'푸른 전기 원통 형태가 주철 불씨 수류탄과 맞지 않음'},
 {key:'VFX-M041',ruid:'a26f61059e994342bd737c924b2a2a48',reason:'검은 점 형태로 망원경 경계선을 표현하지 못함'},
 {key:'VFX-M046',ruid:'6e91ebba23d04c6c8d23b493f5a595b3',reason:'마름모에 숫자 2가 포함됨'},
 {key:'VFX-M079',ruid:'0711b1b1d8514ffe8c0ac34e440a1e8a',reason:'가느다란 참격으로 얼음 성채를 표현하지 못함'}
]};
e.followupResearch.queryEvidence='Docs/plan/Monster_Skill_RUID_Research_20260921.json';
write(epath,JSON.stringify(e,null,2)+'\n');
const mp='Docs/plan/Monster_Skill_RUID_Mapping.md';let text=read(mp);
text=text.replace('작성일: 2026-09-18 · **문서 조사 / 게임 데이터 미적용 / 실제 재생 검수 전**','작성일: 2026-09-18 · 갱신: 2026-09-21 · **54종 전용 원화 등록 / 게임 데이터 미적용 / 완성 클립 검증 전**');
const a=text.indexOf('106종 전체를 검색했다.')>=0?text.indexOf('106종 전체를 검색했다.'):text.indexOf('현재 **기존 부분 후보'),b=text.indexOf('AI_KO 태그는');
assert.ok(a>=0&&b>a,'Mapping section anchors missing');
text=text.slice(0,a)+`현재 **기존 부분 후보 52종, 전용 원화 프레임 등록 54종**이다. 기존 미매칭 48종과 출처 보류 6종을 신규 제작으로 보완했다. 54종에 3개 프레임 슬롯(162장)을 마련하고 같은 스킬 안의 동일 이미지를 공유해 **고유 PNG 리소스 ${ids.size}개**를 현재 월드 소유 그룹의 sprite/skill에 등록했다.\n\n**완성 애니메이션 패키지 0종, 게임 적용 0종**이다. 신규 RUID는 sprite이며 animationclip이 아니다. 원화 실루엣은 검토했으나, 문서의 전체 시전·타격·유지·종료 연출과 실제 결과 cue 연결은 남아 있다. 미매칭 원화 보완을 전체 전용 이펙트 완성으로 해석하지 않는다.\n\n- **부분 후보 (52)**: 기존 공식 리소스 재료 후보. 전체 패키지 검수 필요.\n- **전용 원화 등록 (54)**: 실제 발급된 sprite RUID와 PNG·SVG·해시 확보. 클립 조립 전.\n- 종전 출처 보류 후보는 근거 JSON의 previousSearchCandidate에 보존했다. 새 원화의 출처는 프로젝트 자체 제작 소스다.\n- [프레임별 RUID·제작 결과](../../Assets/MonsterSkillVFX/README.md), [전체 미리보기](../../Assets/MonsterSkillVFX/index.html), [등록 원장](../../Assets/MonsterSkillVFX/manifest.json).\n\n`+text.slice(b);
for(const r of m.rows){const old=e.rows.find(x=>x.key===r.key);text=text.split('\n').map(l=>l.startsWith('| '+r.key+' ·')?`| ${r.key} · **${r.name}**<br>\`${r.skillId}\` | 전용 원화 등록 · 클립 조립 전 | \`${old.ruid}\` (sprite, 대표 프레임) | ${old.gap} |`:l).join('\n');}
text=text.split('## 2026-09-21 신규 제작·등록 검증')[0];
text=text.replace('## 5. 주요 보류 판단','## 5. 기존 후보의 보류 사유와 유지할 검수 기준');
text=text.replace('시계 후보는 출처 보류다. 출처 확보 이후에도 시간 정지·흡인처럼 보이지 않도록 감속 표현을 검수한다.','기존 시계 후보는 출처 보류로 남기고, 바늘 없는 시계 분지 원화를 새로 등록했다. 클립 조립 시 시간 정지·흡인처럼 보이지 않도록 감속 표현을 검수한다.');
text=text.replace('1. 출처 보류 6종을 추가 조회하고, 미매칭 48종 및 부분 후보의 빠진 요소를 재검색·제작한다.','1. 신규 등록한 54종의 원화를 바탕으로 중간 프레임과 역할별 클립을 조립한다. 기존 부분 후보 52종의 빠진 요소를 제작·검수한다.');
text=text.replace('- Maker에서 실제 재생하거나 화면을 판독한 결과는 없다. 메타데이터 검증과 시각 검증을 구분한다.','- 공식 후보 GIF 일부와 신규 원화 검토판을 확인했다. Maker 실제 재생 검증은 하지 않았다. 원화 검토와 게임 시연 검증을 구분한다.\n- [재검색 151개 질의 근거](Monster_Skill_RUID_Research_20260921.json)를 보존했다.');
text+='\n## 2026-09-21 신규 제작·등록 검증\n\n54종의 전용 형태를 SVG 픽셀 원화로 작성하고 128×128 투명 PNG로 렌더링했다. 세 검토판에서 전체 프레임을 확인하고 선분 위치 오류를 수정한 최종본을 등록했다. PNG 해시·RUID의 스킬 간 중복은 0건이다. 동일 스킬 내부의 중복 프레임은 허용한다.\n\n등록 도구는 sprite/audioclip/avataritem만 생성하며 animationclip 생성 도구는 노출되지 않았다. 공식 「애니메이션 만들기」는 Maker AnimationClip Editor에서 등록된 스프라이트를 타임라인에 추가하고 업로드하도록 안내한다. Maker 입력 도구는 Play 입력만 지원하므로 이 에디터 업로드를 자동 실행하지 못했다. 따라서 PNG를 완성 클립으로 허위 배정하거나 현재 게임 CSV에 넣지 않았다.\n\n이전 출처 표·검색 수치는 최초 공식 후보 조사 기록이다. 현재 상태와 신규 원화 출처는 위 106종 표 및 원장을 따른다.\n';
write(mp,text);
const pp='Docs/plan/Monster_Skill_Unique_VFX_Plan.md';let p=read(pp);
p=p.replace('문서 초안 / RUID 후보 조사 진행 / 제작·코드 적용 미착수','전용 원화 54종 제작·등록 / 전체 클립·코드 적용 미완료');
p=p.replace('이번 작업은 문서만 작성한다.','2026-09-21 사용자 승인에 따라 미매칭·출처 보류 54종의 원화 제작과 리소스 등록까지 진행했다.');
p=p.replace('아래 콘셉트는 제작 지시안이며 실제 확보된 리소스나 등록된 RUID가 아니다.','아래 콘셉트는 최종 패키지 제작 기준이다. 54종은 원화 sprite RUID를 확보했으며, 완성 animationclip과 실행 연결은 별도 검증 대상이다.');
p=p.replace('아래 행의 제작·적용·시연 검증은 **⬜ 미착수**다.','아래 행 중 54종은 **원화 제작·등록**, 전체 클립 조립·게임 적용·시연 검증은 **미완료**다.');
p=p.replaceAll('부분 후보 52종·출처 보류 6종·미매칭 48종','부분 후보 52종·전용 원화 등록 54종');
p=p.replace('실제 재생·형태 검수는 아직 남아 있다.','새 원화의 형태 검토를 수행했으며 완성 클립 재생·실제 결과 cue 검수는 남아 있다.');
p=p.replace('최종 완성도를 위해 필요한 경우 직접 제작하되, 이번 문서 작성으로 이미지 생성·업로드까지 승인받았다고 간주하지 않는다. 구현 요청 시 해당 범위에 맞게 진행한다.','2026-09-21 사용자가 신규 제작·등록을 승인했다. [전용 원화 원장](../../Assets/MonsterSkillVFX/README.md)에 54종의 실제 발급 RUID를 기록했다. 원화 등록을 전체 패키지 완성이나 게임 적용으로 승격하지 않는다.');
p=p.replace('실제 확보할 수 있는 리소스 수와 제작량은 아직 확인하지 않았으므로 106종 전용 연출 확보를 보장한 상태로 기록하지 않는다.','54종의 원화 프레임을 확보했지만 106종 전용 패키지의 전체 확보·구현은 아직 완료되지 않았다.');
p=p.replace('최종 리소스 확정, Maker Refresh/Play, 시각·성능 검증은 수행하지 않았다. 조사 근거 JSON은 Docs/plan에만 저장하며 게임 정본 JSON·코드·CSV·UI·리소스 파일은 수정하지 않는다.','54종 원화 SVG·PNG와 그룹 저장소 sprite 등록을 수행했다. 완성 클립 확정, Maker Play 시연·성능 검증은 수행하지 않았다. 원화와 등록 원장은 Assets/MonsterSkillVFX에 저장했다. 게임 정본 JSON·코드·CSV·UI는 이 제작 작업에서 변경하지 않았다.');
p=p.replace('| 2. 대표 12종 선행 제작 | ⬜ |','| 2. 대표 12종 선행 제작 | 6종 원화 등록 / 패키지 미완료 |');
p=p.replace('| 3. 나머지 94종 제작·선정 | ⬜ |','| 3. 나머지 94종 제작·선정 | 48종 원화 등록 / 패키지 미완료 |');
p=p.replace('이름만 비슷한 리소스는 완성품으로 채택하지 않으며 새 원화의 형태 검토를 수행했으며','이름만 비슷한 리소스는 완성품으로 채택하지 않는다. 새 원화의 형태 검토를 수행했으며');
write(pp,p);
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
let html=`<!doctype html><html lang="ko"><meta charset="utf-8"><title>몬스터 스킬 전용 원화 54종</title><style>body{font:16px system-ui;background:#171c29;color:#e4eaf4;margin:30px}button,input{font:inherit;padding:9px;margin:8px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}article{padding:18px;background:#242d40;border-radius:12px}img{width:192px;height:192px;image-rendering:pixelated;background:repeating-conic-gradient(#33394b 0% 25%,#293042 0% 50%) 50%/16px 16px}small{display:block;color:#b5c3d5}code{word-break:break-all;font-size:11px}h2{font-size:18px}</style><h1>몬스터 스킬 전용 원화 54종</h1><p>원화 프레임 제작·등록 결과. 완성 애니메이션과 게임 시연 연결은 진행 전입니다.</p><button id="play">프레임 순환 재생</button><input id="filter" placeholder="이름 / 제작 키 검색"><div class="grid">`;
for(const r of m.rows)html+=`<article data-search="${esc(r.key+' '+r.name)}"><small>${r.key}</small><h2>${esc(r.name)}</h2><img alt="${esc(r.shape)}" src="${r.key}/frame-1.png" data-key="${r.key}"><p>${esc(r.shape)}</p><small>sprite · 128×128 · 원화 초안</small><code>${r.frames[1].ruid}</code></article>`;
html+=`</div><script>let timer=null,phase=1;document.querySelector('#play').onclick=function(){if(timer){clearInterval(timer);timer=null;this.textContent='프레임 순환 재생';return}this.textContent='정지';timer=setInterval(()=>{phase=(phase+1)%3;for(const el of document.querySelectorAll('img[data-key]'))el.src=el.dataset.key+'/frame-'+phase+'.png'},300)};document.querySelector('#filter').oninput=function(){for(const el of document.querySelectorAll('article'))el.hidden=!el.dataset.search.toLowerCase().includes(this.value.toLowerCase())};</script></html>`;
write('Assets/MonsterSkillVFX/index.html',html);
let md=`# 몬스터 스킬 전용 원화 제작·등록\n\n2026-09-21 · **54종 / 162 프레임 슬롯 / 고유 sprite ${ids.size}개 등록**\n\n기획의 미매칭 48종과 출처 보류 6종을 대상으로 제작했다. 각 원화는 128×128 투명 PNG이며 64×64 논리 픽셀 격자를 사용한다. 같은 스킬 내부에서 동일한 프레임은 같은 RUID를 사용한다. 서로 다른 스킬의 PNG 해시·RUID 중복은 없다.\n\n[전체 원화 보기](index.html) · [등록 원장](manifest.json) · [기획](../../Docs/plan/Monster_Skill_Unique_VFX_Plan.md)\n\n## 등록 상태와 남은 작업\n\n- 실제 월드 소유 그룹의 sprite/skill에 등록. Point / Clamp / 중심 피벗(0.5, 0.5).\n- 아래 RUID는 단일 PNG의 sprite RUID다. 완성 animationclip RUID로 사용하지 않는다.\n- 세 프레임은 실루엣·변형 검토용 원화 초안이다. 부드러운 동작의 중간 프레임, 스킬별 시전·타격·상태·종료 클립은 추가 제작·조립 대상이다. 프레임 차이가 없는 항목은 정적 레이어로 사용한다.\n- 실제 결과 cue, 3타 순서, 빗나감·면역, 지속시간과 종료 정리는 게임 연결 단계에서 검증한다. 원화의 장식 수로 타수를 판정하지 않는다.\n- 공식 가이드와 현재 MCP를 확인했으나 animationclip 생성 API는 제공되지 않는다. Maker AnimationClip Editor의 타임라인 조립·업로드가 남아 있다. 현재 Maker MCP 입력은 Play 입력이므로 해당 에디터를 조작할 수 없다.\n- 이번 작업은 게임 코드·CSV를 변경하지 않았다. 완성 패키지 및 Maker 시연 검증 완료 수는 0종이다.\n\n## 프레임 RUID\n\n| 제작 키 / 스킬 | 프레임 0 | 프레임 1 (대표) | 프레임 2 |\n|---|---|---|---|\n`;
for(const r of m.rows)md+=`| ${r.key} ${r.name} | \`${r.frames[0].ruid}\` | \`${r.frames[1].ruid}\` | \`${r.frames[2].ruid}\` |\n`;
md+='\n## 재현과 검수\n\n원본은 각 폴더의 SVG와 PNG다. 생성기는 tools/msw/builders/generate_monster_vfx_art.cjs이며 msw-painter의 render.cjs로 렌더링했다. 등록된 원장이 있으면 생성기는 덮어쓰기를 거부한다. 기존 원장을 보존하고 별도 출력 경로에서 수정본을 검수해야 한다.\n\n검토판: [1](review-1.png), [2](review-2.png), [3](review-3.png). 검토판은 원화의 형태 확인용이며 게임 런타임 검증 증거가 아니다.\n';
write('Assets/MonsterSkillVFX/README.md',md);
console.log(JSON.stringify({skills:54,slots:162,uniqueSpriteRuids:ids.size,crossSkillDuplicate:0,existingCatalogCollision:0}));
