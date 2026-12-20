import json
d=open('deep/wick_search/combo_curves.json',encoding='utf-8').read()
html=r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wick catcher mixes: P&amp;L</title><style>
:root{--surface:#fff;--page:#f9f9f9;--ink:#191919;--ink2:#666;--grid:#e6e6e6;--axis:#bdbdbd;--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--s5:#ee7fac;--s6:#008a17}
@media(prefers-color-scheme:dark){:root{--surface:#191919;--page:#0b0b0b;--ink:#efefef;--ink2:#9c9c9c;--grid:#2c2c2c;--axis:#4a4a4a;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--s5:#e24d8b;--s6:#0aac23}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1040px;margin:0 auto;padding:28px 20px 48px}h1{font-size:22px;margin:0 0 4px}h2{font-size:15px;margin:0 0 2px}
.sub{color:var(--ink2);margin:0 0 18px}.card{background:var(--surface);border-radius:10px;padding:18px 18px 12px;margin-bottom:16px}
.note{color:var(--ink2);font-size:12px;margin:0 0 10px}.bar{display:flex;gap:6px;align-items:center;margin-bottom:12px;flex-wrap:wrap}
.seg button{border:1px solid var(--axis);background:var(--surface);color:var(--ink);padding:4px 12px;font:inherit;font-size:13px;cursor:pointer}
.seg button:first-child{border-radius:6px 0 0 6px}.seg button:last-child{border-radius:0 6px 6px 0;margin-left:-1px}
.seg button[aria-pressed=true]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;margin:2px 0 8px}.legend button{all:unset;cursor:pointer;display:flex;align-items:center;gap:6px;font-size:13px;color:var(--ink)}
.legend button[aria-pressed=false]{opacity:.35}.sw{width:14px;height:3px;border-radius:2px;display:inline-block}
svg{display:block;width:100%;height:auto;overflow:visible}text{fill:var(--ink2);font-size:11px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}.mini{background:var(--surface);border-radius:10px;padding:12px 12px 6px}
.mini h3{font-size:13px;margin:0}.mini p{margin:0 0 4px;font-size:12px;color:var(--ink2)}.mini.rec{outline:2px solid var(--s1)}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:13px}th,td{padding:7px 8px;text-align:right;border-bottom:1px solid var(--grid)}
th{color:var(--ink2);font-weight:500}td:first-child,th:first-child{text-align:left}tr.rec td{font-weight:600}
#tip{position:fixed;pointer-events:none;background:var(--surface);color:var(--ink);border:1px solid var(--axis);border-radius:8px;padding:8px 10px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.18);display:none;z-index:9;min-width:200px}
#tip div{display:flex;justify-content:space-between;gap:14px;align-items:center}#tip b{font-weight:600}
</style></head><body><main>
<h1>Wick catcher mixes: P&amp;L</h1>
<p class="sub">Original = buy 2% drops on ETH and SOL. Deep = buy 4% drops on 17 other coins, at most N trades open. Phemex prices, Jan 2023 to Nov 2026, $1,000 per trade, no compounding, after costs. Backtest, not live results; the open-trade limits were chosen after seeing these years.</p>
<div class="bar"><span style="color:var(--ink2);font-size:13px;margin-right:4px">Show as</span><span class="seg"><button data-u="usd" aria-pressed="true">Dollars</button><button data-u="pct" aria-pressed="false">% of money needed</button></span></div>
<div class="card"><h2>Profit of the main mixes</h2><p class="note">Closed trades. Click a name to hide or show it.</p><div class="legend" id="lg"></div><div id="main"></div>
<h2 style="margin-top:10px">Drawdown from the last profit high</h2><p class="note">Includes open trades, at each day's worst minute. Deepest drawdowns are drawn at the back.</p><div id="dd"></div></div>
<div class="card"><h2>Every mix</h2><p class="note">Blue line: profit. Orange: drawdown including open trades. Same scale in every panel. Outlined: the best trade-off.</p><div class="grid" id="sm"></div></div>
<div class="card"><h2>Table</h2><table id="tb"></table></div>
</main><div id="tip"></div><script>
const D=__DATA__,DAY0=D.day0,N=D.curves[0].c.length,R=D.rows;
const MAIN=[4,0,9,3,6,10],REC=4;
let U='usd',hidden=new Set();
const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const ns='http://www.w3.org/2000/svg',el=(t,a,p)=>{const e=document.createElementNS(ns,t);for(const k in a)e.setAttribute(k,a[k]);p&&p.appendChild(e);return e};
const date=i=>new Date((DAY0+i*86400)*1000),fmtD=i=>date(i).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const val=(k,v)=>U=='usd'?v:v/R[k].capital*100;
const fmt=v=>U=='usd'?(v<0?'−':v>0?'+':'')+'$'+Math.abs(Math.round(v)).toLocaleString('en-US'):(v<0?'−':v>0?'+':'')+Math.abs(v).toFixed(1)+'%';
const tick=v=>U=='usd'?(v<0?'−':'')+'$'+Math.abs(v).toLocaleString('en-US'):(v<0?'−':'')+Math.abs(v)+'%';
function nice(lo,hi,n){const s=(hi-lo)/n,m=Math.pow(10,Math.floor(Math.log10(s))),st=[1,2,2.5,5,10].map(x=>x*m).find(x=>x>=s);const a=[];for(let v=Math.ceil(lo/st)*st;v<=hi+1e-9;v+=st)a.push(+v.toFixed(6));return a}
const years=[];for(let i=0;i<N;i++){const t=date(i);if(t.getUTCMonth()==0&&t.getUTCDate()==1)years.push(i)}
function frame(host,W,H,lo,hi,{left=56,ticks=5,yr=true}={}){host.innerHTML='';const s=el('svg',{viewBox:`0 0 ${W} ${H}`},host);const P={l:left,r:W-12,t:8,b:H-(yr?22:8)};
 const x=i=>P.l+(P.r-P.l)*i/(N-1),y=v=>P.b-(P.b-P.t)*(v-lo)/(hi-lo);
 for(const v of nice(lo,hi,ticks)){el('line',{x1:P.l,x2:P.r,y1:y(v),y2:y(v),stroke:v==0?css('--axis'):css('--grid'),'stroke-width':1},s);if(left>20)el('text',{x:P.l-8,y:y(v)+4,'text-anchor':'end'},s).textContent=tick(v)}
 if(yr)for(const i of years)el('text',{x:x(i)+3,y:H-6},s).textContent=date(i).getUTCFullYear();return {s,x,y,P}}
const path=(a,x,y)=>a.map((v,i)=>(i?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)).join('');
const col=k=>css('--s'+(MAIN.indexOf(k)+1));
const tip=document.getElementById('tip');
function hover(f,P,x,lines,host){const g=el('g',{},f.s),ln=el('line',{y1:P.t,y2:P.b,stroke:css('--axis'),'stroke-width':1,visibility:'hidden'},g),dots=lines.map(([k,a,c])=>el('circle',{r:4,fill:c,stroke:css('--surface'),'stroke-width':2,visibility:'hidden'},g));
 const r=el('rect',{x:P.l,y:P.t,width:P.r-P.l,height:P.b-P.t,fill:'transparent'},f.s);
 r.addEventListener('mousemove',e=>{const b=f.s.getBoundingClientRect(),sx=(e.clientX-b.left)*f.s.viewBox.baseVal.width/b.width,i=Math.max(0,Math.min(N-1,Math.round((sx-P.l)/(P.r-P.l)*(N-1))));
  ln.setAttribute('x1',x(i));ln.setAttribute('x2',x(i));ln.setAttribute('visibility','visible');
  lines.forEach(([k,a],j)=>{dots[j].setAttribute('cx',x(i));dots[j].setAttribute('cy',f.y(a[i]));dots[j].setAttribute('visibility','visible')});
  tip.innerHTML='<b>'+fmtD(i)+'</b>'+lines.slice().sort((p,q)=>q[1][i]-p[1][i]).map(([k,a,c,n])=>`<div><span><span class="sw" style="background:${c}"></span> ${n}</span><b>${fmt(a[i])}</b></div>`).join('');
  tip.style.display='block';const tx=e.clientX+16+tip.offsetWidth>innerWidth?e.clientX-16-tip.offsetWidth:e.clientX+16;tip.style.left=tx+'px';tip.style.top=Math.min(e.clientY+12,innerHeight-tip.offsetHeight-8)+'px'});
 r.addEventListener('mouseleave',()=>{tip.style.display='none';ln.setAttribute('visibility','hidden');dots.forEach(d=>d.setAttribute('visibility','hidden'))})}
function draw(){
 const lg=document.getElementById('lg');lg.innerHTML='';
 for(const k of MAIN){const b=document.createElement('button');b.setAttribute('aria-pressed',!hidden.has(k));b.innerHTML=`<span class="sw" style="background:${col(k)}"></span>${R[k].mix}`;b.onclick=()=>{hidden.has(k)?hidden.delete(k):hidden.add(k);draw()};lg.appendChild(b)}
 const vis=MAIN.filter(k=>!hidden.has(k)),C=vis.map(k=>[k,D.curves[k].c.map(v=>val(k,v)),col(k),R[k].mix]),O=vis.map(k=>[k,D.curves[k].o.map(v=>val(k,v)),col(k),R[k].mix]);
 const all=MAIN.map(k=>D.curves[k]),hiC=Math.max(...MAIN.map(k=>Math.max(...D.curves[k].c.map(v=>val(k,v))))),loO=Math.min(...MAIN.map(k=>Math.min(...D.curves[k].o.map(v=>val(k,v)))));
 let f=frame(document.getElementById('main'),1000,360,Math.min(0,-hiC*.03),hiC*1.04);
 for(const [k,a,c] of C){el('path',{d:path(a,f.x,f.y),fill:'none',stroke:css('--surface'),'stroke-width':4,'stroke-linejoin':'round'},f.s);el('path',{d:path(a,f.x,f.y),fill:'none',stroke:c,'stroke-width':k==REC?2.5:2,'stroke-linejoin':'round'},f.s)}
 hover(f,f.P,f.x,C);
 let g=frame(document.getElementById('dd'),1000,220,loO*1.06,0,{ticks:4});
 for(const [k,a,c] of O.slice().sort((p,q)=>Math.min(...p[1])-Math.min(...q[1]))){el('path',{d:path(a,g.x,g.y),fill:'none',stroke:c,'stroke-width':1.5,'stroke-linejoin':'round'},g.s)}
 hover(g,g.P,g.x,O);
 const sm=document.getElementById('sm');sm.innerHTML='';
 const hi=Math.max(...R.map((r,k)=>Math.max(...D.curves[k].c.map(v=>val(k,v))))),lo=Math.min(...R.map((r,k)=>Math.min(...D.curves[k].o.map(v=>val(k,v)))));
 R.forEach((r,k)=>{const d=document.createElement('div');d.className='mini'+(k==REC?' rec':'');
  d.innerHTML=`<h3>${r.mix}</h3><p>${fmt(val(k,r.profit))} · worst ${fmt(val(k,r.open_dd))} · $${r.capital.toLocaleString('en-US')} needed</p><div></div>`;sm.appendChild(d);
  const a=D.curves[k].c.map(v=>val(k,v)),o=D.curves[k].o.map(v=>val(k,v)),h=frame(d.lastChild,300,150,lo*1.04,hi*1.04,{left:44,ticks:3});
  el('path',{d:path(o,h.x,h.y)+`L${h.x(N-1)} ${h.y(0)}L${h.x(0)} ${h.y(0)}Z`,fill:css('--s2'),'fill-opacity':.35,stroke:css('--s2'),'stroke-width':1},h.s);
  el('path',{d:path(a,h.x,h.y),fill:'none',stroke:css('--s1'),'stroke-width':2},h.s);
  hover(h,h.P,h.x,[[k,a,css('--s1'),'Profit'],[k,o,css('--s2'),'Drawdown']])});
 const tb=document.getElementById('tb');
 tb.innerHTML='<tr><th>Mix</th><th>Money needed</th><th>Profit</th><th>Per year</th><th>Worst drop (with open trades)</th><th>Worst closed drop</th><th>2026</th><th>Sharpe</th></tr>'+R.map((r,k)=>`<tr class="${k==REC?'rec':''}"><td>${r.mix}</td><td>$${r.capital.toLocaleString('en-US')}</td><td>${fmt(val(k,r.profit))}</td><td>${r.per_year_pct.toFixed(1)}%</td><td>${fmt(val(k,r.open_dd))}</td><td>${fmt(val(k,r.closed_dd))}</td><td>${fmt(val(k,r.y2026))}</td><td>${r.sharpe.toFixed(2)}</td></tr>`).join('');
}
document.querySelectorAll('.seg button').forEach(b=>b.onclick=()=>{U=b.dataset.u;document.querySelectorAll('.seg button').forEach(x=>x.setAttribute('aria-pressed',x==b));draw()});
draw();matchMedia('(prefers-color-scheme: dark)').addEventListener('change',draw);
</script></body></html>'''
open('wick_mixes_pnl.html','w',encoding='utf-8').write(html.replace('__DATA__',d))
