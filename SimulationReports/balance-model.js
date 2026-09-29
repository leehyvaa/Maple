(function (root) {
  'use strict';
  const clone = x => JSON.parse(JSON.stringify(x));
  const grades = ['LOW', 'MID', 'HIGH', 'TOP'];
  const numberRule = (t, id) => Number(t.SettlementRuleData.find(r => r.ruleId === id).numberValue);
  const mean = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : 0;
  const optionalRule = (t, id) => { const r = t.SettlementRuleData.find(x => x.ruleId === id); return r ? Number(r.numberValue) : null; };
  // Mirrors ExpeditionProgressionDomainLogic.RequiredXp; catalogs without BASE keep level x STEP.
  function expeditionRequiredXp(t, level) {
    const step = Math.max(0, numberRule(t, 'EXPEDITION_LEVEL_XP_STEP')), base = optionalRule(t, 'EXPEDITION_LEVEL_XP_BASE');
    if (base === null) return Math.max(1, level * step);
    let required = base + step * level;
    const cap = optionalRule(t, 'EXPEDITION_LEVEL_SOFT_CAP') || 0;
    if (cap > 0 && level >= cap) required = Math.floor(required * (optionalRule(t, 'EXPEDITION_LEVEL_POST_CAP_MULTIPLIER_BP') || 10000)
      / (optionalRule(t, 'BASIS_POINTS') || 10000));
    return Math.max(1, Math.floor(required));
  }
  function activity(t, a, grade) {
    const g = t.SettlementProgressionGradeData.find(r => r.grade === grade);
    const monsters = kind => t.MonsterFullData.filter(r => r.monsterKind === kind);
    const miningBases = [];
    // Exact uniform base distribution plus the integer rounding used by the game.
    const lo = Number(g.miningExpMin), hi = Number(g.miningExpMax);
    const bonus = Math.floor(Math.min(2000, Number(g.miningExpMaxBonusBp)) * a.score / 100);
    // Wide designer ranges use the midpoint approximation rather than a huge loop.
    if (hi - lo <= 10000) for (let b = lo; b <= hi; b++) miningBases.push(Math.floor(b * (10000 + bonus) / 10000));
    else miningBases.push(Math.floor((lo + hi) / 2 * (10000 + bonus) / 10000));
    const mining = mean(miningBases) * a.mines;
    const monster = mean(monsters('NORMAL').map(r => Number(r['experience' + grade]))) * a.kills
      + mean(monsters('ELITE').map(r => Number(r['experience' + grade]))) * a.elites;
    const boss = Number(g['bossExp' + a.bossTier]) * a.bossRate / 100;
    const total = mining + monster + boss;
    const retention = (a.safe + a.emergency + (100 - a.safe - a.emergency) * .3) / 100;
    const bagRetention = rank => (a.safe + a.emergency * (rank <= 10 ? 1 : 0)
      + (100 - a.safe - a.emergency) * .3) / 100;
    return { mining, monster, boss, total, granted: total * retention, lost: total * (1 - retention), retention,
      manaRetention: bagRetention(a.manaRank ?? 1), materialRetention: bagRetention(a.materialRank ?? 2) };
  }
  function simulate(t, a) {
    const curve = Object.fromEntries(t.LevelGrowthData.map(r => [Number(r.level), Number(r.requiredExp)]));
    const multi = Object.fromEntries(t.PromotionProgressionData.map(r => [Number(r.promotion), Number(r.requiredExpMultiplierBp)]));
    const life = t.CharacterLifecycleRuleData.find(r => r.enabled === 'true');
    const scale = Number(life.promotionMultiplierScaleBp), unit = Number(life.promotionRequiredExpRoundUnit);
    const costs = t.LifecycleJobData.filter(r => r.jobKind === 'PROMOTE');
    const mana = JSON.parse(t.SettlementRuleData.find(r => r.ruleId === 'MANA_STONE_EXCHANGE_RATES').jsonValue);
    let level = 1, promotion = 0, xp = 0, gold = 0, expeditionLevel = 1, expeditionXp = 0;
    let waitUntil = 0, promoting = false, runs = 0, gross = 0, paid = 0;
    const materials = {}, events = [], rows = [];
    for (let day = 0; day <= a.days; day++) {
      if (day > 0) {
        if (promoting && day >= waitUntil) { promotion++; level = 1; promoting = false; events.push({day, text: `${promotion}차 승급 완료`}); }
        const grade = day >= a.topDay ? 'TOP' : day >= a.highDay ? 'HIGH' : day >= a.midDay ? 'MID' : 'LOW';
        const gain = activity(t, a, grade);
        const count = promoting ? 0 : a.runs;
        runs += count; gross += gain.total * count; paid += gain.granted * count; xp += gain.granted * count;
        gold += count * (a.baseMeso * gain.retention + a.mana * Number(mana.low_mana_stone) * gain.manaRetention);
        // Each listed material has its own explicit expected supply per expedition.
        for (const cost of costs) for (let i = 1; i <= 5; i++) {
          const key = cost['cost' + i + 'Id'];
          if (key) materials[key] = (materials[key] || 0) + count * a.material * gain.materialRetention;
        }
        expeditionXp += count * numberRule(t, 'EXPEDITION_SETTLEMENT_XP');
        for (let need = expeditionRequiredXp(t, expeditionLevel); expeditionXp >= need;
          need = expeditionRequiredXp(t, expeditionLevel)) { expeditionXp -= need; expeditionLevel++; }
        while (!promoting && level < 10) {
          const req = Math.ceil(Math.ceil(curve[level] * multi[promotion] / scale) / unit) * unit;
          if (xp < req) break;
          xp -= req; level++;
          if (level === 10) events.push({day, text: `${promotion}차 캐릭터 10레벨 도달`});
        }
        if (level === 10) {
          const nextMultiplier = multi[promotion + 1];
          const overflowCap = nextMultiplier === undefined ? 0
            : Math.ceil(Math.ceil(curve[1] * nextMultiplier / scale) / unit) * unit;
          xp = Math.min(xp, overflowCap);
        }
        const cost = costs.find(r => Number(r.promotion) === promotion);
        if (level === 10 && !promoting && cost) {
          const enough = gold >= Number(cost.goldCost) * 3 && [1,2,3,4,5].every(i => !cost['cost'+i+'Id'] ||
            (materials[cost['cost'+i+'Id']] || 0) >= Number(cost['cost'+i+'Amount']) * 3);
          if (enough) {
            gold -= Number(cost.goldCost) * 3;
            for (let i=1; i<=5; i++) if (cost['cost'+i+'Id']) materials[cost['cost'+i+'Id']] -= Number(cost['cost'+i+'Amount']) * 3;
            const duration = Number(cost.durationMs) / 86400000;
            if (duration === 0) { promotion++; level=1; events.push({day, text:`${promotion}차 승급 완료`}); }
            else { waitUntil=day+duration; promoting=true; events.push({day,text:'승급 대기 시작'}); }
          }
        }
        rows.push({day, level, promotion, growth: promotion*9+level, expeditionLevel, gold, xp:paid, lost:gross-paid,
          runs, grade, waiting:promoting, blocked:level===10 && !promoting && Boolean(cost)});
      } else rows.push({day:0,level:1,promotion:0,growth:1,expeditionLevel:1,gold:0,xp:0,lost:0,runs:0,grade:'LOW',waiting:false,blocked:false});
    }
    return { rows, events, grades: grades.map(g => activity(t,a,g)) };
  }
  function overlay(base, edited, snapshotId) {
    const keys = {MonsterFullData:'monsterId',SettlementProgressionGradeData:'grade',LevelGrowthData:'level',
      PromotionProgressionData:'promotion',LifecycleJobData:'ruleId',SettlementRuleData:'ruleId'};
    const changes=[];
    for(const [table,key] of Object.entries(keys)) for(const row of edited[table]) {
      const old=base[table].find(r=>r[key]===row[key]);
      for(const col of Object.keys(row)) {
        if(col===key || String(row[col])===String(old[col])) continue;
        if(col==='jsonValue') {
          const a=JSON.parse(old[col]), b=JSON.parse(row[col]);
          for(const k of Object.keys(b)) if(a[k]!==b[k]) changes.push({table,selector:{[key]:row[key]},column:col,
            json_pointer:'/'+k,old_value:a[k],new_value:b[k],rationale:'시뮬레이션 화면에서 경제 수치 조정'});
        } else changes.push({table,selector:{[key]:row[key]},column:col,old_value:Number(old[col]),
          new_value:Number(row[col]),rationale:'시뮬레이션 화면에서 성장 속도 조정'});
      }
    }
    return {schema_version:1,base_snapshot_id:snapshotId,intent:'활동 경험치와 성장 곡선 조정',changes};
  }
  const api={clone,simulate,activity,overlay,expeditionRequiredXp};
  if(typeof module!=='undefined') module.exports=api;
  root.BalanceModel=api;
})(typeof window!=='undefined'?window:globalThis);
