import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import crypto from 'node:crypto';

const dir=path.dirname(fileURLToPath(import.meta.url));
const root=path.resolve(dir,'../..');
const cat=path.join(root,'RootDesk/MyDesk/Data/Catalogs');
const read=p=>fs.readFileSync(p,'utf8').replace(/^\uFEFF/,'');
function csv(s){const rows=[];let row=[],v='',q=false;for(let i=0;i<s.length;i++){const c=s[i];if(c==='"'){if(q&&s[i+1]==='"'){v+='"';i++;}else q=!q;}else if(c===','&&!q){row.push(v);v='';}else if(c==='\n'&&!q){row.push(v.replace(/\r$/,''));rows.push(row);row=[];v='';}else v+=c;}if(q)throw Error('Unclosed CSV quote');if(v||row.length){row.push(v.replace(/\r$/,''));rows.push(row);}const headers=rows.shift();return rows.filter(r=>r.some(Boolean)).map(r=>{if(r.length!==headers.length)throw Error('CSV column mismatch');return Object.fromEntries(headers.map((h,i)=>[h,r[i]]));});}
const load=name=>csv(read(path.join(cat,name)));
const loc={},locFiles={};
for(const file of fs.readdirSync(cat).filter(f=>/^Locale.*Data\.csv$/.test(f))){for(const row of load(file)){if(row.ko){loc[row.Key]=row.ko;locFiles[row.Key]=file;}}}
const t=k=>{if(!loc[k])throw Error('Missing Korean locale: '+k);return loc[k];};
const eventRows=load('EventData.csv'),choiceRows=load('EventChoiceData.csv');
const art=JSON.parse(read(path.join(dir,'prompts.json'))),artMap=new Map(art.map(a=>[a.id,a]));
const themes={COMMON:'공통',FOREST:'숲',LAVA:'화산',SNOW:'설원',RUINS:'유적',CANYON:'협곡'};
const tiers={low:'하급',mid:'중급',up:'상급',top:'최상급'};
const stats={sense:'감각',str:'힘',int:'지능',vit:'체력',agi:'민첩',luck:'행운'};
const difficulties={EASY:'쉬움',NORMAL:'보통',HARD:'어려움',SPECIAL:'특수',NONE:'없음'};
const aggregation={HIGHEST:'소대 최고값',AVERAGE:'소대 평균값',SUM:'소대 합계',TOTAL:'소대 합계',NONE:'판정 없음'};
const nature={GOOD:'이득',RISK:'위험',TRADE:'거래',NEUTRAL:'중립'};
const grades={COMMON:'일반',RARE:'희귀',EPIC:'영웅',LEGENDARY:'전설',ULTIMATE:'궁극'};
const resources={expedition_token:t('shop.currency.expedition_token'),low_ore:'하급 광석',high_ore:'상급 광석',rare_resource:'희귀 자원'};
const pct=x=>`${Math.round(Number(x)*10000)/100}%`;
const signed=x=>(Number(x)>=0?'+':'')+x;
const resource=id=>resources[id]||loc[`ui.growthitem.${id}.name`]||id;
const numeric=Object.fromEntries(load('ExplorationNumericRuleData.csv').map(r=>[Object.values(r)[0],Number(Object.values(r)[1])]));
function describe(op,cost=false){const v=op.value,r=resource(op.resource_id||op.resourceId);switch(op.op){
case 'SUPPLY_FLAT':return `보급품 ${cost?'-'+Math.abs(v):signed(v)}`;
case 'RESOURCE_FLAT':return `${r} ${cost?'-'+Math.abs(v):signed(v)}`;
case 'RESOURCE_RANGE':return `${r} +${v[0]}~${v[1]}`;
case 'RESOURCE_FLAT_CHANCE':return `${pct(op.rate)} 확률로 ${r} +${v}`;
case 'RESOURCE_RATE_LOSS':return `탐험 중 회수한 ${r}의 ${pct(op.rate)} 손실 (계산량 최소 ${op.min} / 최대 ${op.max}, 보유량 하한 적용)`;
case 'PARTY_HEAL_MAX_HP_RATE':return `소대 HP 회복 · 최대 HP의 ${pct(v)}`;
case 'PARTY_MAX_HP_DAMAGE_RATE':case 'TARGET_MAX_HP_DAMAGE_RATE':return `소대 HP 피해 · 최대 HP의 ${pct(v)}`;
case 'DROP_SKILL_STONE':return `${pct(op.rate)} 확률로 스킬석 보상 1개 예약 (데이터 등급: ${grades[op.grade]||op.grade})`;
case 'ROLL_EQUIPMENT_DROP':return `장비 드롭 ${op.count}회 판정 예약`;
case 'ROLL_EQUIPMENT_DROP_KEEP_HIGHEST':return `장비 ${op.rolls}회 판정 후 최상위 ${op.keep}개 유지`;
case 'ROLL_INJURY':return '부상 판정 예약';
case 'CONSUME_ACTION':return `행동 게이지 -${op.value*numeric.MANUAL_EVENT_ACTION_GAUGE_UNIT} (${op.value}행동 단위)`;
case 'RUN_MODIFIER':return `이번 탐험 피해·회복량 +${pct(Math.max(op.damage_done_rate||0,op.healing_done_rate||0))}`;
case 'MOBILITY_FLAT':return `이동력 ${signed(v)} · ${op.count>0?op.count+'던전 틱':'이번 탐험 동안'}`;
case 'NEXT_COMBAT_START_STATUS':return `다음 전투에 ${op.status==='MANA_SEAL'?'마나 봉인':op.status==='WEAKEN'?'약화':op.status} 적용${op.duration_mode==='ONE_COMBAT'?' (데이터: 전투 1회)':''}`;
case 'NEXT_ELITE_DROP_RATE':return `다음 정예 드롭 보너스 +${pct(v)}`;
case 'REVEAL_NODES':return `주변 ${op.radius}칸 노드 정보 공개`;
case 'REVEAL_MAP_FIELDS':return '전체 맵 노드 종류·연결 통로 공개';
case 'REVEAL_NEXT_NODE_TYPE':return '정예 노드 공개';
case 'REMOVE_ALL_TRACES':return '현재 소대의 흔적 모두 제거';
case 'START_MONSTER_ENCOUNTER':return `일반 몬스터 전투 발생${op.ambush_side?' (데이터: 몬스터 기습)':''}`;
case 'START_ELITE_ENCOUNTER':return `정예 전투 발생${op.ambush_side?' (데이터: 몬스터 기습)':''}`;
case 'ENVIRONMENT_DAMAGE_IMMUNITY':return `화산 환경 피해 면역 ${op.action_count}행동`;
case 'IGNORE_THEME_MOBILITY_PENALTY':return `설원 이동 페널티 면제 ${op.move_count}회`;
case 'MOVE_ALONG_SELECTED_PATH':return `무료 이동 크레딧 +${op.edge_count} (선택 경로 이동용)`;
case 'IGNORE_POST_COMBAT_SUPPLY_COST':return `협곡 전투 후 보급품 소모 ${op.count}회 면제`;
case 'GRANT_FARM_PROFILE_RATE':return `탐험 파밍 배율 ×${op.value} (데이터 기준 단계 ${op.stage})`;
case 'TRIGGER_EARTHQUAKE':return `폐쇄 가능한 통로 최대 ${numeric.MANUAL_EARTHQUAKE_CLOSE_COUNT}개 임시 폐쇄 · 기본 ${numeric.MANUAL_EARTHQUAKE_DURATION_TICKS}던전 틱 후 복구 (던전 설정으로 기간 변경 가능)`;
case 'GRANT_TREASURE_KEY':return '보물상자 열쇠 1개 (런 1회 지급, 상자 개방 시 소모)';
case 'EMPOWER_BOSS':return `${resource(op.item_id||op.resourceId)} +${op.quantity||v||1}\n던전의 지배자가 분노하여 강해짐\n알림: ${t(op.notification_locale_key||'event.empowered_boss.roar')}`;
case 'WEIGHTED_REWARD':return '가중 보상 중 하나 추첨:\n'+op.entries.map(e=>`  가중치 ${e.weight} → ${e.effects.map(o=>describe(o)).join(' / ')}`).join('\n');
default:throw Error('Untranslated effect '+op.op);
}}
const presenterPath='RootDesk/MyDesk/Exploration/Presentation/ManualExplorationActivityPresenterLogic.mlua';
const domainPath='RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua';
const presenter=read(path.join(root,presenterPath));
const promptSection=presenter.slice(presenter.indexOf('method string GetEventPromptStory'),presenter.indexOf('method string GetEventResultStory'));
const promptKeys=new Map([...promptSection.matchAll(/(?:if|elseif) eventId == "([^"]+)" then\s*return _PresentationCopyCatalogLogic:Text\("([^"]+)"\)/g)].map(m=>[m[1],m[2]]));
const resultKeys={evt_abandoned_cart:[207,231],evt_collapsed_mine:[208,233,232],evt_sealed_chest:[209,234],evt_wounded_scout:[210],evt_echo_merchant:[212],evt_forgotten_camp:[213,235],evt_ancient_shrine:[214,236],evt_lucky_fountain:[215],evt_treasure_key_cache:[216,237],evt_fairy_ring:[217],evt_predator_tracks:[218,238],evt_cooling_vent:[219],evt_magma_vein:[220,240,239],evt_rune_console:[221,241],evt_clockwork_vault:[222,242],evt_frozen_survivor:[223,243],evt_cracking_ice:[224,244],evt_air_pocket:[225],evt_sunken_altar:[226,245],evt_dungeon_earthquake:[227]};
function resultStory(row){let keys=resultKeys[row.eventId]||[];if(row.eventId.startsWith('evt_hidden_seal_'))keys=[229];if(row.eventId.startsWith('evt_luminous_bloom_'))keys=[228];if(row.eventId==='evt_abandoned_cart'&&row.actionId==='search')keys=[206,231];if(row.eventId==='evt_echo_merchant'&&row.actionId==='medical_supply')keys=[211];if(row.actionId==='detour')keys=[200];if(row.actionId==='pass')keys=[202];return {successStory:keys[0]?t('ui.manual.'+keys[0]):'',failureStory:keys[1]?t('ui.manual.'+keys[1]):'',majorStory:keys[2]?t('ui.manual.'+keys[2]):''};}

function parseChoice(row){const raw={...row,cost:JSON.parse(row.costJson),success:JSON.parse(row.successJson),failure:JSON.parse(row.failureJson),majorFailure:JSON.parse(row.majorFailureJson)};const check=!!row.stat&&row.difficulty!=='NONE';return {...resultStory(row),id:row.choiceId,name:t(row.localeKey),natureLabel:nature[row.nature]||row.nature,stat:check?row.stat:'',aggregation:row.aggregation,difficulty:row.difficulty,majorFailEnabled:row.majorFailEnabled==='true',checkText:check?`${stats[row.stat]||row.stat} · ${aggregation[row.aggregation]||row.aggregation} · ${difficulties[row.difficulty]} 판정`:'스탯 판정 없음',oddsText:check?`기준 스탯 충족 시 ${numeric.EVENT_CHECK_RECOMMENDED_BP/100}% · 최소 ${numeric.EVENT_CHECK_BASE_BP/100}% / ${numeric.EVENT_CHECK_CEILING_BP/100}% 미만`:'',costText:raw.cost.length?raw.cost.map(o=>describe(o,true)).join('\n'):'없음',successText:raw.success.length?raw.success.map(o=>describe(o)).join('\n'):'별도 선택지 효과 없음',failureText:raw.failure.map(o=>describe(o)).join('\n'),majorText:raw.majorFailure.map(o=>describe(o)).join('\n'),raw};}
const events=eventRows.map((row,i)=>{const isSeal=!!row.hiddenBossTriggerId,isFlower=!!row.promptLocaleKey,kind=isSeal?'seal':isFlower?'flower':'regular';const artId=row.eventId;const a=artMap.get(artId);if(!a)throw Error('Missing art assignment '+row.eventId);const key=row.promptLocaleKey||promptKeys.get(row.eventId)||(isSeal?'ui.manual.196':null);if(!key)throw Error('Missing story mapping '+row.eventId);const choices=choiceRows.filter(c=>c.eventId===row.eventId).sort((a,b)=>Number(a.sortOrder)-Number(b.sortOrder)).map(parseChoice);if(!choices.length)throw Error('No choices '+row.eventId);const notes=[];if(isSeal)notes.push('이 테마의 A·B 사건은 하급부터 최상급까지 같은 내용과 삽화를 사용합니다.');if(row.eventId==='evt_wounded_scout'||row.eventId==='evt_frozen_survivor')notes.push('인물 대신 남겨진 장비로 표현했습니다. 그림만 보고 구조 사건을 떠올릴 수 있는지 확인하세요.');if(row.eventId==='evt_echo_merchant')notes.push('상인 대신 거래 물품과 저울로 표현했습니다. 상인 이벤트로 읽히는지 확인하세요.');if(choices.some(c=>JSON.stringify(c.raw.success).includes('DROP_SKILL_STONE')))notes.push('스킬석 등급은 원본 데이터 값입니다. 현재 이벤트 처리 코드는 개수만 예약하므로 실제 지급 등급은 별도 확인이 필요합니다.');if(choices.some(c=>JSON.stringify(c.raw.failure).includes('ambush_side')))notes.push('기습 표시는 데이터에 명시된 값입니다. 이벤트 처리의 전투 예약에는 ambush_side가 전달되지 않아 실제 기습 여부는 별도 확인이 필요합니다.');if(!isSeal&&row.eventId!=='evt_dungeon_earthquake'&&(isFlower||choices.length===1)){choices.push({successStory:t(isFlower?'ui.manual.204':row.eventId==='evt_sealed_chest'?'ui.manual.201':row.eventId==='evt_echo_merchant'?'ui.manual.203':'ui.manual.205'),id:isFlower?'NO':'PASS',name:t(isFlower?'ui.manual.event.no':'ui.manual.event.pass'),natureLabel:'기본 선택',stat:'',checkText:'스탯 판정 없음 · 게임이 자동 추가',oddsText:'',costText:'없음',successText:'이벤트를 진행하지 않고 지나감',failureText:'',majorText:'',majorFailEnabled:false,raw:{generatedBy:'DungeonEventLogic.BuildActivity',action:isFlower?'NO':'PASS'}});}
const tierMatch=row.eventId.match(/dun_(low|mid|up|top)_/);const e={id:row.eventId,number:i+1,title:t(row.localeKey),theme:row.themeId,themeLabel:themes[row.themeId]||row.themeId,kind,kindLabel:isSeal?'봉인의 전조 '+row.hiddenBossTriggerId:isFlower?'지배자의 분노':'탐험 이벤트',tierLabel:isSeal?'하급~최상급 공통':'',weight:Number(row.weight),story:t(key),storyKey:key,notification:row.notificationLocaleKey?t(row.notificationLocaleKey):'',systemText:isSeal?`이벤트 진입 시 봉인 조건 ${row.hiddenBossTriggerId} 등록. 같은 탐험에서 A+B를 모두 충족하면 봉인된 고대의 몬스터가 깨어납니다. ‘징조를 살핀다’의 별도 보상은 없습니다.`:'',image:a.image,artId,motif:a.motif,sharedImage:isSeal,legacyIds:isSeal?['low','mid','up','top'].map(tier=>'evt_hidden_seal_dun_'+tier+'_'+(row.themeId==='CANYON'?'underwater':row.themeId.toLowerCase())+'_'+row.hiddenBossTriggerId.toLowerCase()):[],notes,choices,source:`EventData.csv / EventChoiceData.csv / ${locFiles[key]} (${key}) / ManualExplorationActivityPresenterLogic.GetEventPromptStory / DungeonEventLogic`,raw:{event:row,choices:choices.map(c=>c.raw)}};e.searchText=[e.title,e.id,e.themeLabel,e.kindLabel,e.tierLabel,e.story,e.notification,e.motif,...notes,...choices.map(c=>[c.name,c.checkText,c.costText,c.successText,c.failureText,c.majorText,c.successStory,c.failureStory,c.majorStory].join(' '))].join(' ');return e;});
if(new Set(events.map(e=>e.id)).size!==eventRows.length)throw Error('Duplicate event IDs');
if(events.flatMap(e=>e.choices).filter(c=>c.id.startsWith('evt_')).length!==choiceRows.length)throw Error('Choice coverage mismatch');
const sourceFiles=['EventData.csv','EventChoiceData.csv','EventEffectData.csv','ExplorationNumericRuleData.csv','LocaleAdventureData.csv','LocaleCharacterData.csv','LocaleEconomyData.csv'].map(f=>'RootDesk/MyDesk/Data/Catalogs/'+f).concat([presenterPath,domainPath]);
const source=sourceFiles.map(p=>({path:p,sha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(root,p))).digest('hex')}));
const altarSource='RootDesk/MyDesk/Exploration/Domain/HiddenBossAltarDomainLogic.mlua';
source.push({path:altarSource,sha256:crypto.createHash('sha256').update(fs.readFileSync(path.join(root,altarSource))).digest('hex')});
for(const theme of ['FOREST','LAVA','SNOW','RUINS','CANYON']){
  const flowerId='luminous_bloom_'+(theme==='CANYON'?'underwater':theme.toLowerCase());
  const flower=resource(flowerId);
  const choice=(id,name,cost,success)=>({id,name,costText:cost,successText:success,successStory:id==='CHOICE_3'?'':t('event.altar.summoning'),failureText:'',majorText:'',stat:'',checkText:'스탯 판정 없음',natureLabel:'제단 선택',oddsText:'',majorFailEnabled:false,raw:{command:'EVENT_CHOICE',argument:id}});
  const e={id:'evt_altar_'+theme.toLowerCase(),number:events.length+1,title:t('event.altar.title'),theme,themeLabel:themes[theme],kind:'altar',kindLabel:'제단 · 제물 소환',tierLabel:'하급~최상급 공통',weight:null,story:t('event.altar.body'),storyKey:'event.altar.body',notification:t('event.altar.summoning'),image:'images/evt_altar.png',artId:'evt_altar',motif:'석제 제단 · 꽃 한 송이 · 원한 서린 결정 · 바닥 균열의 빛',sharedImage:true,legacyIds:[],flower,
    systemText:'기존 이벤트 노드 1개를 제단으로 교체합니다. 제물을 바친 뒤 던전 경과 15틱에 같은 제단에서 섬광과 함께 고대의 몬스터가 나타납니다. 대기 중 이동할 수 있으며, 소환은 던전당 한 번입니다. 소환을 예약한 뒤에는 다른 소대가 다시 올라가도 제단 선택창이나 알림이 뜨지 않고, 사용 버튼도 사라집니다. 처치 후에도 재소환할 수 없습니다.',
    notes:['다른 탐험대와 싸워 승리하면 원한 서린 결정 1개를 탐험 인벤토리에 획득합니다.','꽃 채집 시 던전의 지배자가 강화되는 기존 효과는 유지됩니다. 꽃을 가진 AI도 제단으로 이동해 제물을 바칩니다.','필요 아이템이 없거나 다른 소대가 소환을 시작한 경우 제물 버튼은 어두워지고 클릭할 수 없습니다.'],
    choices:[choice('CHOICE_1',t('event.altar.flower').replace('{0}',flower),flower+' 1개 소모','15던전 틱 후 제단에서 고대의 몬스터 출현'),choice('CHOICE_2',t('event.altar.crystal'),'원한 서린 결정 5개 소모','꽃 대신 결정으로 동일한 소환 진행'),choice('CHOICE_3',t('event.altar.pass'),'없음','제물을 바치지 않고 떠남 · 나중에 다시 이용 가능')],source:altarSource+' / LocaleAdventureData.csv',raw:{nodeType:'ALTAR',flowerId,crystalId:'resentment_crystal',flowerCost:1,crystalCost:5,summonDelayTicks:15}};
  e.searchText=[e.title,e.id,e.themeLabel,e.story,e.systemText,e.notification,...e.notes,...e.choices.map(c=>c.name+' '+c.costText+' '+c.successText)].join(' ');
  events.push(e);
}
const data={sourceDate:'2026-09-26',generatedAt:new Date().toISOString(),eventCount:events.length,uniqueImageCount:new Set(events.map(e=>e.image)).size,authoredChoiceCount:choiceRows.length+15,events,source};
fs.writeFileSync(path.join(dir,'events.json'),JSON.stringify(data,null,2));
const template=read(path.join(dir,'review.template.html'));
if(!template.includes('__EVENT_DATA__'))throw Error('No data placeholder');
fs.writeFileSync(path.join(dir,'index.html'),template.replace('__EVENT_DATA__',JSON.stringify(data).replaceAll('<','\\u003c')));
const missing=art.filter(a=>!fs.existsSync(path.join(dir,a.image)));
if(missing.length)throw Error('Missing images: '+missing.map(a=>a.id).join(', '));
console.log(JSON.stringify({events:events.length,authoredChoices:choiceRows.length,displayedChoices:events.reduce((n,e)=>n+e.choices.length,0),images:art.length,missingImages:missing.length,html:path.join(dir,'index.html')},null,2));
