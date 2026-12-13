import json
r = json.load(open('/tmp/work/results.json'))
m = json.load(open('/tmp/work/model.json'))
W = [w for w in r['weekly'] if w['basis'] in ('confirmed_cap', 'all_cap')]
data = dict(
    scores=[{k: s[k] for k in ('depot', 'zone', 'state', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'total', 'rag', 'rag_pre', 'override', 'C2_pct', 'C3_pct',
                               'C4_ratio', 'fill_rate', 'C5_notes', 'forecast_26_33')} for s in r['scores']],
    zone=r['zone'], network=r['network'],
    weekly=[{k: (round(w[k], 1) if isinstance(w[k], float) else w[k]) for k in ('depot', 'family', 'basis', 'week', 'opening', 'receipts', 'forecast', 'available', 'closing', 'shortage', 'cover_days')} for w in W],
    sum_conf=m['sum_conf'], sum_all=m['sum_all'], risks=m['risks'], actions=m['actions'], excluded=m['excluded'], budget=m['budget'],
    register=m['register'], req=m['req'])
payload = json.dumps(data, separators=(',', ':'), default=str).replace('</', '<\\/')

html = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Meridian Foods India - Festival Readiness Dashboard</title>
<style>
:root{--surface:#ffffff;--page:#f5f6f8;--ink:#191919;--ink2:#5b5f66;--line:#e3e5e9;--grid:#eef0f3;
--s1:#257de0;--s1l:#9dc8f7;--good:#0aac23;--warn:#fbb315;--crit:#dc3c3d;--goodt:#006c10;--warnt:#8a5a00;--critt:#b42324;--accent:#0e3d7e}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;background:var(--page);color:var(--ink)}
header{background:var(--accent);color:#fff;padding:18px 28px}header h1{margin:0;font-size:21px}header p{margin:4px 0 0;opacity:.85;font-size:13px}
nav{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line);padding:8px 28px;display:flex;gap:18px;flex-wrap:wrap}
nav a{color:var(--accent);text-decoration:none;font-weight:600;font-size:13px}
main{max-width:1320px;margin:0 auto;padding:18px 28px 60px}
section{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin:18px 0}
h2{font-size:17px;margin:0 0 4px}h3{font-size:14px;margin:18px 0 8px}.sub{color:var(--ink2);font-size:12.5px;margin:0 0 12px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.tile{border:1px solid var(--line);border-radius:8px;padding:12px 14px}.tile .v{font-size:28px;font-weight:700;font-variant-numeric:tabular-nums}.tile .l{color:var(--ink2);font-size:12px}
table{border-collapse:collapse;width:100%;font-size:12.5px}th,td{padding:6px 8px;border-bottom:1px solid var(--grid);text-align:left;vertical-align:top}
th{background:#f8f9fb;font-weight:600;color:#33373d;position:sticky;top:0;z-index:1;cursor:default}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.badge{display:inline-flex;align-items:center;gap:4px;padding:1px 8px;border-radius:10px;font-weight:600;font-size:11.5px;border:1px solid}
.Green{color:var(--goodt);border-color:var(--good);background:#e8f7ea}.Amber{color:var(--warnt);border-color:var(--warn);background:#fff6e0}.Red{color:var(--critt);border-color:var(--crit);background:#fdeaea}
.Critical{color:#fff;background:var(--crit);border-color:var(--crit)}.High{color:var(--critt);background:#fdeaea;border-color:var(--crit)}.Medium{color:var(--warnt);background:#fff6e0;border-color:var(--warn)}.Low{color:var(--goodt);background:#e8f7ea;border-color:var(--good)}
.ctrl{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin:6px 0 12px}select,button{font:inherit;padding:5px 9px;border:1px solid #c9cdd3;border-radius:6px;background:#fff}
button.on{background:var(--accent);color:#fff;border-color:var(--accent)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:900px){.grid2{grid-template-columns:1fr}}
.note{font-size:12px;color:var(--ink2)}.zero{color:var(--critt);font-weight:700}.miss{background:#fff6e0}
#tip{position:fixed;pointer-events:none;background:#191919;color:#fff;font-size:12px;padding:6px 9px;border-radius:6px;display:none;z-index:20;max-width:280px}
svg text{font-family:inherit}.scroll{max-height:520px;overflow:auto;border:1px solid var(--grid);border-radius:6px}
.legend{display:flex;gap:14px;font-size:12px;color:var(--ink2);margin:4px 0}.legend i{display:inline-block;width:12px;height:12px;border-radius:2px;vertical-align:-2px;margin-right:4px}
.callout{border-left:4px solid var(--crit);background:#fdf3f3;padding:8px 12px;border-radius:4px;font-size:13px;margin:10px 0}
.pill{font-size:11px;padding:1px 6px;border-radius:8px;background:#eef0f3}
</style></head><body>
<header><h1>Festival Readiness Dashboard - Meridian Foods India</h1>
<p>As at Monday 21 September 2026 &middot; Weeks 26-33 (21 Sep - 15 Nov 2026) &middot; Prepared by the National Head of Distribution for the Managing Director, due 25 Sep 2026 &middot; All data fictional</p></header>
<nav><a href="#s1">1 Executive overview</a><a href="#s2">2 Depot readiness</a><a href="#s3">3 Stock cover</a><a href="#s4">4 Risks and actions</a><a href="#s5">5 Data quality</a></nav>
<main>
<section id="s1"><h2>1. Executive overview</h2><p class="sub">Network and zone scores are weighted by each depot's forecast cases for weeks 26-33 (Scoring Sheet s2), not simple averages.</p>
<div class="tiles" id="tiles"></div>
<div class="grid2"><div><h3>Zone readiness (forecast-weighted)</h3><div id="zonechart"></div></div>
<div><h3>Five least-ready depots</h3><div id="worst"></div></div></div></section>

<section id="s2"><h2>2. Depot readiness - all 19 depots</h2><p class="sub">Six components scored 0-100 under the fixed method. Weights: C1 30%, C2 20%, C3 15%, C4 20%, C5 10%, C6 5%. Bands: Green 80+, Amber 60-79, Red below 60; one zero component caps at Amber, two or more make it Red.</p>
<div class="ctrl"><label>Zone <select id="zf"><option>All</option><option>East</option><option>North</option><option>South</option><option>West</option></select></label><span class="note" id="zcount"></span></div>
<div id="scorechart"></div>
<div class="scroll"><table id="scoretbl"></table></div></section>

<section id="s3"><h2>3. Stock cover - weekly forecast vs usable stock</h2><p class="sub">Opening = usable stock at 21 Sep (snapshot rolled forward, QC hold and near-expiry removed). Receipts arrive in their ship week. Pithampur week-29 lines removed (plant shut); chilled receipts capped at bay capacity. Closing stock never goes below zero; unmet demand is shown as shortage.</p>
<div class="ctrl"><label>Depot <select id="dsel"></select></label><label>Family <select id="fsel"></select></label>
<span>Supply basis</span><button id="bc" class="on">Confirmed only (verified)</button><button id="ba">Confirmed + tentative (provisional)</button></div>
<div class="legend"><span><i style="background:var(--s1l)"></i>Forecast demand</span><span><i style="background:var(--s1)"></i>Available (opening + receipts)</span><span><i style="background:var(--crit)"></i>Shortage</span></div>
<div id="stockchart"></div><div class="scroll" style="max-height:330px"><table id="stocktbl"></table></div>
<h3>Network shortage exposure, weeks 26-33</h3><div class="scroll" style="max-height:420px"><table id="shorttbl"></table></div></section>

<section id="s4"><h2>4. Risks and actions</h2>
<div class="grid2"><div><h3>Risk matrix (likelihood x impact)</h3><div id="heat"></div></div>
<div><h3>Budget utilisation (Rs lakh)</h3><div id="budget"></div><div id="budgetnote" class="note"></div></div></div>
<h3>Top eight risks</h3><div class="scroll"><table id="risktbl"></table></div>
<h3>Action register - status</h3><div class="ctrl"><label>Status <select id="asel"><option>All</option></select></label></div><div class="scroll"><table id="acttbl"></table></div>
<h3>Requests excluded or held</h3><table id="exctbl"></table></section>

<section id="s5"><h2>5. Data quality</h2><p class="sub">Every correction, exclusion and gap found in the source files. Missing figures are reported, never set to zero.</p>
<div class="tiles" id="dqtiles"></div><div class="ctrl"><label>Type <select id="dqsel"><option>All</option></select></label></div>
<div class="scroll"><table id="dqtbl"></table></div></section>
<p class="note">Source files: Festival War Room Data Pack 2026-09-21; Scoring and Risk Matrix Sheet; Policy and Constraints Sheet; Q2 FY27 Service Tracker 2026-08-30; Q1 FY27 Board Pack (corrected); Company Summary 2026-09-21; D10 Stakeholders; D14 Notes. Figures generated by the reproducible calculation scripts and matched to Festival_Action_and_Risk_Registers.xlsx.</p>
</main><div id="tip"></div>
<script>
const D=__DATA__;
const $=s=>document.querySelector(s), fmt=(x,d=0)=>x==null||isNaN(x)?'Missing':Number(x).toLocaleString('en-IN',{minimumFractionDigits:d,maximumFractionDigits:d});
const tip=$('#tip');function showTip(e,h){tip.innerHTML=h;tip.style.display='block';tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px'}function hideTip(){tip.style.display='none'}
const badge=r=>`<span class="badge ${r}">${r=='Green'?'&#9679;':r=='Amber'?'&#9650;':'&#9632;'} ${r}</span>`;
const ragOf=v=>v>=80?'Green':v>=60?'Amber':'Red';
const ns='http://www.w3.org/2000/svg';
function el(t,a,p){const e=document.createElementNS(ns,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
// ---------- Section 1
(function(){const n=D.network,b=D.budget;
const t=[[fmt(n.score,1),'Network readiness score ('+ragOf(n.score)+')'],[n.green,'Green depots'],[n.amber,'Amber depots'],[n.red,'Red depots'],
['Rs '+fmt(b.total,1)+' L','Total proposed expenditure'],['Rs '+fmt(b.remaining,1)+' L','Remaining of Rs 120 lakh budget']];
$('#tiles').innerHTML=t.map((x,i)=>`<div class="tile"><div class="v" style="color:${i==1?'var(--goodt)':i==2?'var(--warnt)':i==3?'var(--critt)':'inherit'}">${x[0]}</div><div class="l">${x[1]}</div></div>`).join('');
// zone chart horizontal bars
const zs=Object.entries(D.zone).sort((a,b)=>a[1].score-b[1].score);const W=560,H=zs.length*46+30,L=70,R=60;
const s=el('svg',{viewBox:`0 0 ${W} ${H}`,width:'100%',role:'img','aria-label':'Zone readiness bar chart'},$('#zonechart'));
const x=v=>L+(W-L-R)*v/100;[0,60,80,100].forEach(v=>{el('line',{x1:x(v),x2:x(v),y1:6,y2:H-22,stroke:v==60||v==80?'#c9cdd3':'#eef0f3','stroke-dasharray':v==60||v==80?'3 3':''},s);el('text',{x:x(v),y:H-6,'font-size':11,'text-anchor':'middle',fill:'#5b5f66'},s).textContent=v});
zs.forEach(([z,o],i)=>{const y=12+i*46;el('text',{x:L-8,y:y+17,'text-anchor':'end','font-size':13,fill:'#191919'},s).textContent=z;
const r=el('rect',{x:L,y:y+4,width:x(o.score)-L,height:22,rx:4,fill:'var(--s1)'},s);
el('text',{x:x(o.score)+6,y:y+20,'font-size':12.5,'font-weight':600,fill:'#191919'},s).textContent=fmt(o.score,1)+' '+ragOf(o.score);
r.addEventListener('mousemove',e=>showTip(e,`<b>${z}</b><br>Weighted score ${fmt(o.score,1)} (simple mean ${fmt(o.simple,1)})<br>${o.n} depots: ${o.green} Green, ${o.amber} Amber, ${o.red} Red<br>Forecast weeks 26-33: ${fmt(o.forecast)} cases`));r.addEventListener('mouseleave',hideTip)});
const w=[...D.scores].sort((a,b)=>a.total-b.total).slice(0,5);
$('#worst').innerHTML='<table><tr><th>#</th><th>Depot</th><th>Zone</th><th class="n">Score</th><th>RAG</th><th>Zero components</th></tr>'+w.map((d,i)=>`<tr><td>${i+1}</td><td>${d.depot}</td><td>${d.zone}</td><td class="n">${fmt(d.total,1)}</td><td>${badge(d.rag)}</td><td>${['C1','C2','C3','C4','C5','C6'].filter(c=>d[c]==0).join(', ')||'-'}</td></tr>`).join('')+'</table>';
})();
// ---------- Section 2
function drawScores(){const z=$('#zf').value;const rows=D.scores.filter(d=>z=='All'||d.zone==z).sort((a,b)=>a.total-b.total);
$('#zcount').textContent=rows.length+' depots shown';
const W=1000,rowH=24,H=rows.length*rowH+34,L=110;const box=$('#scorechart');box.innerHTML='';
const s=el('svg',{viewBox:`0 0 ${W} ${H}`,width:'100%',role:'img','aria-label':'Depot total scores'},box);const x=v=>L+(W-L-80)*v/100;
[0,20,40,60,80,100].forEach(v=>{el('line',{x1:x(v),x2:x(v),y1:4,y2:H-22,stroke:v==60||v==80?'#c9cdd3':'#eef0f3','stroke-dasharray':v==60||v==80?'3 3':''},s);el('text',{x:x(v),y:H-6,'font-size':11,'text-anchor':'middle',fill:'#5b5f66'},s).textContent=v});
rows.forEach((d,i)=>{const y=6+i*rowH;el('text',{x:L-8,y:y+14,'text-anchor':'end','font-size':12,fill:'#191919'},s).textContent=d.depot;
const c=d.rag=='Green'?'var(--good)':d.rag=='Amber'?'var(--warn)':'var(--crit)';
const r=el('rect',{x:L,y:y+3,width:Math.max(2,x(d.total)-L),height:rowH-8,rx:3,fill:c},s);
el('text',{x:x(d.total)+5,y:y+15,'font-size':11.5,fill:'#191919'},s).textContent=fmt(d.total,1)+' '+d.rag;
r.addEventListener('mousemove',e=>showTip(e,`<b>${d.depot}</b> (${d.zone})<br>C1 ${fmt(d.C1,1)} &middot; C2 ${d.C2} &middot; C3 ${d.C3}<br>C4 ${d.C4} &middot; C5 ${d.C5} &middot; C6 ${d.C6}<br>Total ${fmt(d.total,2)} &rarr; ${d.rag}${d.override?'<br>'+d.override:''}`));r.addEventListener('mouseleave',hideTip)});
const cell=(v,dp=0)=>`<td class="n ${v==0?'zero':''}">${fmt(v,dp)}</td>`;
$('#scoretbl').innerHTML='<tr><th>Depot</th><th>Zone</th><th class="n">C1 Stock cover</th><th class="n">C2 Inbound conf.</th><th class="n">C3 Bay headroom</th><th class="n">C4 Labour</th><th class="n">C5 Compliance & transport</th><th class="n">C6 Service</th><th class="n">Total</th><th>RAG</th><th>Override / drivers</th></tr>'+
rows.map(d=>`<tr><td><b>${d.depot}</b></td><td>${d.zone}</td>${cell(d.C1,1)}<td class="n ${d.C2==0?'zero':''}">${d.C2}<br><span class="note">${fmt(d.C2_pct,1)}% reliable</span></td><td class="n ${d.C3==0?'zero':''}">${d.C3}<br><span class="note">peak ${fmt(d.C3_pct,1)}%</span></td><td class="n ${d.C4==0?'zero':''}">${d.C4}<br><span class="note">ratio ${fmt(d.C4_ratio,3)}</span></td><td class="n">${d.C5}</td><td class="n">${d.C6}<br><span class="note">fill ${fmt(d.fill_rate,2)}%</span></td><td class="n"><b>${fmt(d.total,1)}</b></td><td>${badge(d.rag)}</td><td class="note">${d.override||''}${d.C5_notes!='No deduction'?'<br>C5: '+d.C5_notes:''}</td></tr>`).join('')}
$('#zf').onchange=drawScores;drawScores();
// ---------- Section 3
let basis='confirmed_cap';const depots=D.scores.map(d=>d.depot).sort();$('#dsel').innerHTML=depots.map(d=>`<option ${d=='Varanasi'?'selected':''}>${d}</option>`).join('');
function fams(){const d=$('#dsel').value;const f=[...new Set(D.weekly.filter(w=>w.depot==d).map(w=>w.family))];$('#fsel').innerHTML='<option>All families</option>'+f.map(x=>`<option>${x}</option>`).join('')}
function drawStock(){const d=$('#dsel').value,f=$('#fsel').value;let rows=D.weekly.filter(w=>w.depot==d&&w.basis==basis&&(f=='All families'||w.family==f));
const wk={};rows.forEach(r=>{const o=wk[r.week]||(wk[r.week]={week:r.week,opening:0,receipts:0,forecast:0,available:0,closing:0,shortage:0});['opening','receipts','forecast','available','closing','shortage'].forEach(k=>o[k]+=r[k])});
const ws=Object.values(wk).sort((a,b)=>a.week-b.week);ws.forEach((o,i)=>{const nx=ws[i+1]||o;o.cover=o.closing/(nx.forecast/7)});
const W=1000,H=300,L=70,B=40,T=14;const box=$('#stockchart');box.innerHTML='';const s=el('svg',{viewBox:`0 0 ${W} ${H}`,width:'100%',role:'img','aria-label':'Weekly forecast vs available stock'},box);
const mx=Math.max(...ws.map(o=>Math.max(o.forecast,o.available)))*1.1;const y=v=>H-B-(H-B-T)*v/mx;const bw=(W-L-20)/ws.length;
for(let g=0;g<=4;g++){const v=mx*g/4;el('line',{x1:L,x2:W-10,y1:y(v),y2:y(v),stroke:'#eef0f3'},s);el('text',{x:L-6,y:y(v)+4,'text-anchor':'end','font-size':11,fill:'#5b5f66'},s).textContent=fmt(v)}
ws.forEach((o,i)=>{const x0=L+i*bw+bw*0.15,w=bw*0.33;
const a=el('rect',{x:x0,y:y(o.forecast),width:w,height:y(0)-y(o.forecast),rx:3,fill:'var(--s1l)'},s);
const b=el('rect',{x:x0+w+2,y:y(o.available),width:w,height:y(0)-y(o.available),rx:3,fill:'var(--s1)'},s);
if(o.shortage>0.5){el('rect',{x:x0+w+2,y:y(o.available)-(y(0)-y(o.shortage)),width:w,height:y(0)-y(o.shortage),rx:3,fill:'var(--crit)'},s);
el('text',{x:x0+w,y:y(Math.max(o.forecast,o.available+o.shortage))-5,'text-anchor':'middle','font-size':11,'font-weight':600,fill:'var(--critt)'},s).textContent='-'+fmt(o.shortage)}
el('text',{x:x0+w,y:H-B+16,'text-anchor':'middle','font-size':12,fill:'#191919'},s).textContent='Wk '+o.week;
const hit=el('rect',{x:L+i*bw,y:T,width:bw,height:H-B-T,fill:'transparent'},s);
hit.addEventListener('mousemove',e=>showTip(e,`<b>Week ${o.week}</b><br>Opening ${fmt(o.opening)}<br>Receipts ${fmt(o.receipts)}<br>Forecast ${fmt(o.forecast)}<br>Available ${fmt(o.available)}<br>Closing ${fmt(o.closing)} (${fmt(o.cover,1)} days cover)<br>${o.shortage>0.5?'<b style="color:#ff8a8a">Shortage '+fmt(o.shortage)+' cases</b>':'No shortage'}`));hit.addEventListener('mouseleave',hideTip)});
el('text',{x:4,y:H-B+16,'font-size':11,fill:'#5b5f66'},s).textContent='Cases';
$('#stocktbl').innerHTML='<tr><th>Week</th><th class="n">Opening usable</th><th class="n">Receipts</th><th class="n">Forecast</th><th class="n">Closing</th><th class="n">Cover (days)</th><th class="n">Shortage</th><th>Flag</th></tr>'+
ws.map(o=>`<tr><td>${o.week}</td><td class="n">${fmt(o.opening)}</td><td class="n">${fmt(o.receipts)}</td><td class="n">${fmt(o.forecast)}</td><td class="n">${fmt(o.closing)}</td><td class="n">${fmt(o.cover,1)}</td><td class="n ${o.shortage>0.5?'zero':''}">${fmt(o.shortage)}</td><td>${o.shortage>0.5?'<span class="badge Red">&#9632; Short</span>':o.cover<7?'<span class="badge Amber">&#9650; Under 7 days</span>':o.cover>28?'<span class="pill">Excess (&gt;28 days)</span>':''}</td></tr>`).join('')}
$('#dsel').onchange=()=>{fams();drawStock()};$('#fsel').onchange=drawStock;
$('#bc').onclick=()=>{basis='confirmed_cap';$('#bc').className='on';$('#ba').className='';drawStock()};$('#ba').onclick=()=>{basis='all_cap';$('#ba').className='on';$('#bc').className='';drawStock()};
fams();drawStock();
(function(){const a={};D.sum_all.forEach(x=>a[x.depot]=x);const rows=[...D.sum_conf].sort((p,q)=>a[q.depot].pct-a[p.depot].pct);
$('#shorttbl').innerHTML='<tr><th>Depot</th><th class="n">Forecast wk 26-33</th><th class="n">Short: confirmed only</th><th class="n">%</th><th class="n">Short: confirmed + tentative</th><th class="n">%</th><th class="n">First short week</th><th>Families short (full plan)</th><th class="n">Sales at risk Rs lakh (full plan)</th></tr>'+
rows.map(c=>{const p=a[c.depot];return `<tr><td>${c.depot}</td><td class="n">${fmt(c.forecast)}</td><td class="n">${fmt(c.shortage)}</td><td class="n">${fmt(c.pct,1)}</td><td class="n ${p.pct>10?'zero':''}">${fmt(p.shortage)}</td><td class="n">${fmt(p.pct,1)}</td><td class="n">${p.first_week&&p.first_week!='nan'?fmt(p.first_week):'-'}</td><td class="note">${p.families&&p.families!='nan'?p.families:'-'}</td><td class="n">${fmt(p.sales_lakh,1)}</td></tr>`}).join('')})();
// ---------- Section 4
(function(){const box=$('#heat');const W=440,H=330,L=90,T=10,c=(W-L-10)/5,r=(H-T-50)/5;const s=el('svg',{viewBox:`0 0 ${W} ${H}`,width:'100%',role:'img','aria-label':'Risk heat matrix'},box);
const band=v=>v<=5?'#e8f7ea':v<=11?'#fff6e0':v<=19?'#fde0d6':'#f6c9c9';
for(let li=1;li<=5;li++)for(let ii=1;ii<=5;ii++){el('rect',{x:L+(ii-1)*c,y:T+(5-li)*r,width:c-2,height:r-2,rx:3,fill:band(li*ii)},s)}
['Rare','Unlikely','Possible','Likely','Almost cert.'].forEach((t,i)=>el('text',{x:L-6,y:T+(4-i)*r+r/2+4,'text-anchor':'end','font-size':11,fill:'#5b5f66'},s).textContent=t);
['Minor','Moderate','Serious','Major','Severe'].forEach((t,i)=>el('text',{x:L+i*c+c/2,y:H-30,'text-anchor':'middle','font-size':11,fill:'#5b5f66'},s).textContent=t);
el('text',{x:L+2.5*c,y:H-10,'text-anchor':'middle','font-size':11,fill:'#191919'},s).textContent='Impact';
const g={};D.risks.forEach(k=>{(g[k.L+'-'+k.I]=g[k.L+'-'+k.I]||[]).push(k)});
Object.entries(g).forEach(([k,list])=>{const [li,ii]=k.split('-').map(Number);list.forEach((rk,j)=>{const cx=L+(ii-1)*c+14+(j%3)*24,cy=T+(5-li)*r+16+Math.floor(j/3)*22;
const ci=el('circle',{cx,cy,r:10,fill:'#191919',stroke:'#fff','stroke-width':2},s);el('text',{x:cx,y:cy+3.5,'text-anchor':'middle','font-size':8.5,fill:'#fff','pointer-events':'none'},s).textContent=rk.id;
ci.addEventListener('mousemove',e=>showTip(e,`<b>${rk.id} ${rk.category}</b><br>${rk.desc}<br>L${rk.L} x I${rk.I} = ${rk.rating} (${rk.band})`));ci.addEventListener('mouseleave',hideTip)})});
$('#risktbl').innerHTML='<tr><th>Rank</th><th>ID</th><th>Description</th><th>Category</th><th>Affected</th><th>Likelihood</th><th>Impact</th><th class="n">Rating</th><th>Mitigation</th><th>Owner</th></tr>'+
D.risks.map(k=>`<tr><td>${k.rank}</td><td><b>${k.id}</b></td><td>${k.desc}<br><span class="note">${k.basis}</span></td><td>${k.category}</td><td>${k.where}</td><td>${k.likelihood}</td><td>${k.impact}<br><span class="note">${k.pct!=null&&k.pct!=='nan'&&!isNaN(k.pct)?fmt(k.pct,1)+'% of forecast':''}${k.sales!=null&&!isNaN(k.sales)?'; Rs '+fmt(k.sales,1)+' lakh':''}</span></td><td class="n"><span class="badge ${k.band}">${k.rating} ${k.band}</span></td><td class="note">${k.mitigation}</td><td>${k.owner}</td></tr>`).join('');
// budget
const b=D.budget,bx=$('#budget');const W2=520,H2=120;const s2=el('svg',{viewBox:`0 0 ${W2} ${H2}`,width:'100%',role:'img','aria-label':'Budget utilisation'},bx);const x=v=>10+(W2-20)*v/120;
const firm=b.total-b.conditional;el('rect',{x:x(0),y:30,width:x(120)-x(0),height:34,rx:4,fill:'#eef0f3'},s2);
const r1=el('rect',{x:x(0),y:30,width:x(firm)-x(0)-1,height:34,rx:4,fill:'var(--s1)'},s2);const r2=el('rect',{x:x(firm)+1,y:30,width:x(b.total)-x(firm)-2,height:34,rx:4,fill:'var(--s1l)'},s2);
el('text',{x:x(0),y:20,'font-size':12,fill:'#191919'},s2).textContent=`Proposed Rs ${fmt(b.total,1)} lakh (${fmt(b.total/1.2,1)}%)`;el('text',{x:x(120),y:20,'font-size':12,'text-anchor':'end',fill:'#5b5f66'},s2).textContent='Budget Rs 120 lakh';
el('text',{x:x(0),y:86,'font-size':11.5,fill:'#5b5f66'},s2).textContent=`Unconditional Rs ${fmt(firm,1)}  |  Conditional on Varanasi lease Rs ${fmt(b.conditional,1)}  |  Remaining Rs ${fmt(b.remaining,1)}`;
[r1,r2].forEach((rr,i)=>{rr.addEventListener('mousemove',e=>showTip(e,i?`Conditional: Rs ${fmt(b.conditional,1)} lakh (REQ-05, blocked until lease signed)`:`Unconditional proposals: Rs ${fmt(firm,1)} lakh`));rr.addEventListener('mouseleave',hideTip)});
$('#budgetnote').innerHTML=`Total proposed is within the Rs 120 lakh cap. ${b.remaining>=24?'Rs 24 lakh of the headroom is held for the Varanasi temporary bay (REQ-01) if the lease is signed.':''} No action is approved or committed until the approver named in the register signs off.`;
const st=[...new Set(D.actions.map(a=>a.status))];$('#asel').innerHTML+=st.map(x=>`<option>${x}</option>`).join('');
function drawA(){const v=$('#asel').value;$('#acttbl').innerHTML='<tr><th>ID</th><th>Action</th><th>Depot / plant</th><th>Owner</th><th class="n">Owner limit Rs L</th><th>Approval / escalation</th><th>Deadline</th><th>Dependencies</th><th class="n">Cost Rs L</th><th>Risk</th><th>Status</th></tr>'+
D.actions.filter(a=>v=='All'||a.status==v).map(a=>`<tr><td><b>${a.id}</b></td><td>${a.desc}</td><td>${a.where}</td><td>${a.owner}<br><span class="note">${a.owner_role}</span></td><td class="n">${a.authority}</td><td class="note">${a.approval}</td><td>${a.deadline}</td><td class="note">${a.deps}</td><td class="n">${fmt(a.cost,1)}</td><td>${a.risk_id}</td><td><span class="pill">${a.status}</span></td></tr>`).join('')+`<tr><td colspan="8"><b>Total proposed</b></td><td class="n"><b>${fmt(D.budget.total,1)}</b></td><td colspan="2"></td></tr>`}
$('#asel').onchange=drawA;drawA();
$('#exctbl').innerHTML='<tr><th>Request</th><th>Depot</th><th>Type</th><th class="n">Rs lakh</th><th>Why excluded / held</th><th>Consequence</th></tr>'+D.excluded.map(e=>`<tr><td>${e.req}</td><td>${e.depot}</td><td>${e.type}</td><td class="n">${fmt(e.cost,1)}</td><td class="note">${e.reason}</td><td class="note">${e.consequence}</td></tr>`).join('');
})();
// ---------- Section 5
(function(){const R=D.register;const grp=t=>t.startsWith('Corrected')?'Corrected':t;const types=['Missing','Provisional','Corrected','Duplicated','Flagged','Verified'];
$('#dqtiles').innerHTML=types.map(t=>`<div class="tile"><div class="v">${R.filter(x=>grp(x.type)==t).length}</div><div class="l">${t} figures / items</div></div>`).join('');
$('#dqsel').innerHTML+=types.map(t=>`<option>${t}</option>`).join('');
function draw(){const v=$('#dqsel').value;$('#dqtbl').innerHTML='<tr><th>ID</th><th>Type</th><th>Source</th><th>Record</th><th>Original</th><th>Corrected</th><th>Reason</th><th>Impact on readiness</th></tr>'+
R.filter(x=>v=='All'||grp(x.type)==v).map(x=>`<tr class="${x.type=='Missing'?'miss':''}"><td>${x.id}</td><td><span class="pill">${x.type}</span></td><td class="note">${x.source}</td><td>${x.ref}</td><td>${x.original}</td><td>${x.corrected}</td><td class="note">${x.reason}</td><td class="note">${x.impact}</td></tr>`).join('')}
$('#dqsel').onchange=draw;draw()})();
</script></body></html>'''
open('/mnt/project-files/festival-readiness/Festival_Readiness_Dashboard.html', 'w').write(html.replace('__DATA__', payload))
print('ok', len(html) + len(payload))
