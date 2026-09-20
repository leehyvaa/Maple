"""Detailed offline charts; no interpolated player outcomes or inferred power."""
from __future__ import annotations

from .catalog_snapshot import canonical
from .metrics import numeric_paths


def append_detail_views(document: str, report: dict) -> str:
    accounts = []
    for account in report.get("accounts", []):
        elapsed_online = 0
        points = []
        for day in account.get("daily", []):
            elapsed_online += day.get("online_window_ms", 0)
            if day.get("observation_status") == "PARTIAL_DAY":
                continue
            points.append({"day": day["day"] + 1, "online_hours": elapsed_online / 3600000,
                           "values": dict(numeric_paths(day))})
        accounts.append({"label": str(account["profile_id"]) + " / seed " + str(account["seed"]),
                         "status": account.get("status"), "points": points})
    payload = canonical({"profiles": report["summary"]["profiles"], "accounts": accounts}).replace("<", "\\u003c")
    panels = '''
<section class="panel"><h2>분위수 밴드와 접속시간별 상세 성장</h2>
<p class="note">승급 단계·승급 내 레벨·ability·potential·스탯은 별도 지표입니다. 전투력을 합산하지 않습니다.
경과일 축은 관측된 P10–P90 밴드와 P50이며, 접속시간 축은 계정별 실제 관측점입니다.
접속시간 자체는 시나리오 가정입니다. 표본 1개에서는 밴드가 선과 겹치며 모집단의 불확실성을 없애지 않습니다.</p>
<select id="detailMetric"></select><select id="detailAxis"><option value="days">계정 경과일 / P10–P90</option>
<option value="online">누적 접속시간(시간) / 계정별</option></select><div id="detailChart"></div><div id="detailLegend" class="legend"></div>
</section><section class="panel"><h2>던전별 정산과 정상 탈출 관측</h2><div id="detailDungeons"></div>
<p class="note">정산 건수는 정상 탈출이나 보스 처치 건수가 아닙니다. 미관측 결과는 실패로 치환하지 않습니다.
다른 시점의 소대 상태가 섞인 관측률은 고정 전력의 승률 예측식이 아닙니다.</p></section>
<p class="links"><a href="skill_slots.csv">슬롯별 스킬·숙련도</a><a href="engraving_sockets.csv">장비·각인 소켓</a>
<a href="resource_reconciliation.csv">재화 보존 대조</a><a href="run_outcomes.csv">탐험·리그 결과</a></p>
'''
    script = r'''
<script id="detailData" type="application/json">__DETAIL_DATA__</script><script>
(()=>{'use strict';
const source=JSON.parse(document.getElementById('detailData').textContent);
const escapeText=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const number=value=>Number.isFinite(value)?Number(value.toFixed(3)).toLocaleString():'—';
const palette=['#126d9e','#b44b32','#68811f','#785aa6','#bf790d','#288574'];
const selector=document.getElementById('detailMetric'),axis=document.getElementById('detailAxis');
const metrics=[...new Set(source.profiles.flatMap(p=>p.daily_series.map(r=>r.metric)))].sort();
metrics.forEach(metric=>selector.add(new Option(metric,metric)));
selector.value=metrics.find(metric=>metric.includes('end_snapshot.characters')&&metric.endsWith('.ability'))||metrics[0]||'';
function redraw(){
 const online=axis.value==='online';
 const series=online?source.accounts.map(a=>({name:a.label+(a.status==='COMPLETE'?'':' (불완전 관측)'),points:a.points
   .filter(p=>Number.isFinite(p.values[selector.value])).map(p=>({x:p.online_hours,y:p.values[selector.value]}))})):
 source.profiles.map(p=>({name:p.profile_id+' / 전체 '+p.account_count+'계정',points:p.daily_series
   .filter(r=>r.metric===selector.value).map(r=>({x:r.day+1,y:r.p50,low:r.p10,high:r.p90,n:r.n,missing:r.missing_accounts}))}));
 const all=series.flatMap(s=>s.points).filter(p=>Number.isFinite(p.x)&&Number.isFinite(p.y));
 const target=document.getElementById('detailChart');
 if(!all.length){target.textContent='해당 조건의 관측값이 없습니다.';document.getElementById('detailLegend').textContent='';return;}
 const W=1050,H=290,L=75,R=25,T=15,B=48,xmax=Math.max(1,...all.map(p=>p.x));
 const ymin=Math.min(0,...all.map(p=>Number.isFinite(p.low)?p.low:p.y)),ymax=Math.max(1,...all.map(p=>Number.isFinite(p.high)?p.high:p.y));
 const x=v=>L+v/xmax*(W-L-R),y=v=>H-B-(v-ymin)/(ymax-ymin)*(H-T-B);
 let svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="관측 성장 분위수와 접속시간">';
 for(let i=0;i<5;i++){const v=ymin+(ymax-ymin)*i/4;svg+='<path d="M'+L+' '+y(v)+'H'+(W-R)+'" stroke="#e3eaf3"/><text x="'+(L-9)+'" y="'+(y(v)+4)+'" text-anchor="end" font-size="11">'+number(v)+'</text>';}
 for(let i=0;i<6;i++){const v=xmax*i/5;svg+='<text x="'+x(v)+'" y="'+(H-20)+'" text-anchor="middle" font-size="11">'+number(v)+'</text>';}
 series.forEach((series,index)=>{const points=series.points.filter(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)),color=palette[index%palette.length];
  if(!online&&points.length>1){const polygon=points.map(p=>x(p.x)+','+y(p.high)).concat([...points].reverse().map(p=>x(p.x)+','+y(p.low))).join(' ');svg+='<polygon fill="'+color+'" opacity="0.12" points="'+polygon+'"/>';}
  svg+='<polyline fill="none" stroke="'+color+'" stroke-width="2" points="'+points.map(p=>x(p.x)+','+y(p.y)).join(' ')+'"/>';
  points.forEach(p=>{svg+='<circle cx="'+x(p.x)+'" cy="'+y(p.y)+'" r="3" fill="'+color+'"><title>'+escapeText(series.name)+' '+number(p.x)+' / '+number(p.y)+(online?'':' / n='+p.n+' / 누락='+p.missing)+'</title></circle>';});
 });
 svg+='<text x="'+(W-R)+'" y="'+(H-2)+'" text-anchor="end" font-size="11">'+(online?'시나리오 누적 접속시간(시간)':'계정 경과일')+'</text></svg>';
 target.innerHTML=svg;document.getElementById('detailLegend').innerHTML=series.map((s,i)=>'<span style="color:'+palette[i%palette.length]+'">━ '+escapeText(s.name)+'</span>').join('');
}
selector.onchange=redraw;axis.onchange=redraw;redraw();
const rows=source.profiles.flatMap(p=>(p.dungeon_statistics||[]).map(r=>[p.profile_id,r.dungeon_id,r.completed_settlements,r.confirmed_clears,r.confirmed_failures,r.unknown_outcomes,r.conditional_clear_rate===null?'UNKNOWN':number(100*r.conditional_clear_rate)+'%']));
document.getElementById('detailDungeons').innerHTML=rows.length?'<table><thead><tr>'+['프로필','던전','정산','정상 탈출','확인된 실패','미관측','관측 탈출률'].map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(value=>'<td>'+escapeText(value)+'</td>').join('')+'</tr>').join('')+'</tbody></table>':'관측된 던전 결과가 없습니다.';
})();</script>'''
    return document.replace("</main>", panels + "</main>").replace("</html>", script.replace("__DETAIL_DATA__", payload) + "</html>")
