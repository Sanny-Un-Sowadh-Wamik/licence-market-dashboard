(function(){
const D = window.__DATA__;
const $ = (s, el=document) => el.querySelector(s);
const nf = new Intl.NumberFormat('en-AU');
const fmt = n => n==null || isNaN(n) ? '–' : nf.format(Math.round(n));
const pct = (x, d=1) => (x>=0?'+':'')+(x*100).toFixed(d)+'%';
const sgn = n => (n>0?'+':n<0?'−':'')+nf.format(Math.abs(Math.round(n)));
const cssv = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
let COLORS = ['--g0','--g1','--g2','--g3','--g4','--g5','--g6'].map(cssv);
const GC = i => COLORS[i % COLORS.length];
const mi = Object.fromEntries(D.months.map((m,i)=>[m,i]));
const LAST = mi[D.meta.last_month], PREV = mi[D.meta.year_ago_month], WIN0 = mi[D.meta.events_window_start];
const monthName = m => { const [y,mm]=m.split('-'); return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+mm-1]+' '+y; };
const S = {groups:new Set(D.groups.map((_,i)=>i)), metro:'all', late:'all', gaming:'all', period:'all', page:'overview', scatter:'late250', rank:'per1000'};
const esc = s => String(s).replace(/[&<>"]/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

// ---------- filtering and aggregation ----------
const ok = (g, late, metro) => S.groups.has(g) && (S.late==='all' || +S.late===late) && (S.metro==='all' || +S.metro===metro);
function stockSeries(){
  const n=D.months.length, act=Array(n).fill(null), cap=Array(n).fill(null), capn=Array(n).fill(0), late=Array(n).fill(null);
  D.observed.forEach(m=>{ const i=mi[m]; act[i]=0; cap[i]=0; late[i]=0; });
  for(const r of D.stock){ if(!ok(r[2],r[3],r[4])) continue; act[r[0]]+=r[5]; cap[r[0]]+=r[6]; capn[r[0]]+=r[7]; if(r[3]) late[r[0]]+=r[5]; }
  return {act,cap,capn,late};
}
function eventSeries(){
  const n=D.months.length, o=Array(n).fill(0), re=Array(n).fill(0), cr=Array(n).fill(0), cg=Array(n).fill(0), lc=Array(n).fill(0);
  for(const r of D.events){ if(!ok(r[2],r[3],r[4])) continue; o[r[0]]+=r[5]; re[r[0]]+=r[6]; cr[r[0]]+=r[7]; cg[r[0]]+=r[8]; lc[r[0]]+=r[9]; }
  return {o,re,cr,cg,lc};
}
const sum = (a, i0, i1) => { let s=0; for(let i=i0;i<=i1;i++) s+=a[i]||0; return s; };
const pearson = (x,y) => { const n=x.length; if(n<3) return null; const mx=x.reduce((a,b)=>a+b)/n,my=y.reduce((a,b)=>a+b)/n;
  let sxy=0,sxx=0,syy=0; for(let i=0;i<n;i++){const a=x[i]-mx,b=y[i]-my; sxy+=a*b; sxx+=a*a; syy+=b*b;} return sxy/Math.sqrt(sxx*syy); };

// ---------- SVG helpers ----------
const W=720;
function scale(d0,d1,r0,r1){ return v => r0 + (v-d0)/((d1-d0)||1)*(r1-r0); }
function niceTicks(lo,hi,n=5){ const span=hi-lo||1, step0=span/n, mag=Math.pow(10,Math.floor(Math.log10(step0))); const f=step0/mag;
  const step=(f<1.5?1:f<3?2:f<7?5:10)*mag; const a=Math.floor(lo/step)*step, t=[]; for(let v=a; v<=hi+step*0.5; v+=step) t.push(+v.toFixed(10)); return t; }
function axisY(y,ticks,w,fmtf,m){ return ticks.map(t=>`<line class="grid-l" x1="${m.l}" x2="${w-m.r}" y1="${y(t)}" y2="${y(t)}"/><text x="${m.l-8}" y="${y(t)+4}" text-anchor="end" class="axis"><tspan fill="var(--muted)" font-size="11">${fmtf(t)}</tspan></text>`).join(''); }
function tipRects(n, x, h, m, tipf, w){ let s=''; const bw=(w-m.l-m.r)/Math.max(n-1,1);
  for(let i=0;i<n;i++){ const t=tipf(i); if(t==null) continue; s+=`<rect x="${x(i)-bw/2}" y="${m.t}" width="${bw}" height="${h-m.t-m.b}" fill="transparent" data-tip="${esc(t)}"/>`; } return s; }
function xLabels(idxs, x, h, m, label){ return idxs.map(i=>`<text x="${x(i)}" y="${h-m.b+16}" text-anchor="middle" font-size="11" fill="var(--muted)">${label(i)}</text>`).join(''); }

function lineChart({series, n, h=250, yfmt=fmt, notes=[], gaps=[], tip, yMin=null, labelEvery=12, xlabel}){
  const m={l:56,r:14,t:12,b:26}, w=W; const x=scale(0,n-1,m.l,w-m.r);
  const vals=series.flatMap(s=>s.v.filter(v=>v!=null)); let lo=yMin!=null?yMin:Math.min(...vals), hi=Math.max(...vals);
  if(yMin==null){ const pad=(hi-lo)*0.12||1; lo=Math.max(0,lo-pad); hi+=pad; }
  const ticks=niceTicks(lo,hi,5); const y=scale(ticks[0],ticks[ticks.length-1],h-m.b,m.t);
  let s=`<svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="line chart">`+axisY(y,ticks,w,yfmt,m);
  for(const g of gaps){ s+=`<rect x="${x(g)-4}" y="${m.t}" width="8" height="${h-m.t-m.b}" fill="var(--line)" opacity=".7"><title>No source file for ${monthName(D.months[g])}</title></rect>`; }
  for(const a of notes){ const xx=x(a.i), right=xx>w*0.7; s+=`<line x1="${xx}" x2="${xx}" y1="${m.t}" y2="${h-m.b}" stroke="${a.color||'var(--warn)'}" stroke-dasharray="3 3"/>`+(a.label?`<text x="${right?xx-4:xx+4}" text-anchor="${right?'end':'start'}" y="${m.t+11+(a.row||0)*13}" font-size="10.5" fill="${a.color||'var(--warn)'}">${esc(a.label)}</text>`:''); }
  for(const se of series){ let d='',prev=null,dash='';
    for(let i=0;i<n;i++){ const v=se.v[i]; if(v==null) continue; d+=(prev==null?'M':'L')+x(i).toFixed(1)+' '+y(v).toFixed(1); prev=i; }
    s+=`<path d="${d}" fill="none" stroke="${se.color}" stroke-width="2.2" stroke-linejoin="round" ${se.dash?'stroke-dasharray="5 4"':''}/>`;
    const last=[...se.v].reverse().findIndex(v=>v!=null); if(last>=0){ const li=n-1-last; s+=`<circle cx="${x(li)}" cy="${y(se.v[li])}" r="3.5" fill="${se.color}"/>`; } }
  const lab=[]; for(let i=0;i<n;i+=labelEvery) lab.push(i);
  s+=xLabels(lab,x,h,m,xlabel||(i=>D.months[i].slice(0,4)))+(tip?tipRects(n,x,h,m,tip,w):'')+'</svg>';
  return s;
}
function legend(items){ return `<div class="legend">${items.map(i=>`<span><i style="background:${i.color}"></i>${esc(i.name)}</span>`).join('')}</div>`; }
function dataTable(head, rows){ return `<details><summary>View data table</summary><div style="max-height:220px;overflow:auto"><table class="dt"><thead><tr>${head.map(h=>`<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>`<td class="${i?'n':''}">${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>`; }
function card(cls, title, q, body, insight, extra=''){ return `<section class="card ${cls}"><h2>${esc(title)}</h2><p class="q">${esc(q)}</p>${body}${insight?`<p class="insight">${insight}</p>`:''}${extra}</section>`; }
function spark(v, color){ const pts=v.map((a,i)=>[i,a]).filter(p=>p[1]!=null); const x=scale(0,v.length-1,0,120), lo=Math.min(...pts.map(p=>p[1])), hi=Math.max(...pts.map(p=>p[1])), y=scale(lo,hi,26,2);
  return `<svg width="120" height="28" aria-hidden="true"><path d="${pts.map((p,i)=>(i?'L':'M')+x(p[0]).toFixed(1)+' '+y(p[1]).toFixed(1)).join('')}" fill="none" stroke="${color}" stroke-width="1.8"/></svg>`; }
function kpi(label, value, delta, cls, sub, svg){ return `<section class="card kpi c3"><div class="lbl">${esc(label)}</div><div class="val">${value}</div><div class="delta ${cls}">${delta}</div>${svg||''}<div class="note" style="color:var(--muted)">${sub||''}</div></section>`; }
const dcls = x => x>0?'up':x<0?'down':'flat';

// ---------- derived numbers shared by pages ----------
function compute(){
  const st=stockSeries(), ev=eventSeries(); const now=st.act[LAST], prev=st.act[PREV];
  const opened=sum(ev.o,WIN0,LAST), closedR=sum(ev.cr,WIN0,LAST), closedG=sum(ev.cg,WIN0,LAST), reopened=sum(ev.re,WIN0,LAST);
  const suburbs={};
  for(const r of D.suburb_rows){ if(!ok(r[1],r[2],r[3])) continue; const s=suburbs[r[0]]||(suburbs[r[0]]={now:0,prev:0,o:0,c:0}); s.now+=r[4]; s.prev+=r[5]; s.o+=r[6]; s.c+=r[7]; }
  const subList=Object.entries(suburbs).map(([k,v])=>({k, name:D.suburbs[k][0], pc:D.suburbs[k][1], council:D.councils[D.suburbs[k][2]], ...v, net:v.now-v.prev}));
  return {st,ev,now,prev,opened,closedR,closedG,reopened,subList};
}

// ---------- pages ----------
function pageOverview(c){
  const {st,ev,now,prev}=c; const yoy=now-prev, yoyp=prev?yoy/prev:0, net12=c.opened+c.reopened-c.closedR-c.closedG;
  const lateNow=st.late[LAST], latePrev=st.late[PREV];
  const k=[
    kpi('Active licences', fmt(now), `${sgn(yoy)} (${pct(yoyp)}) vs ${monthName(D.meta.year_ago_month)}`, dcls(yoy), `Register at ${monthName(D.meta.last_month)}`, spark(st.act, 'var(--wine)')),
    kpi('New licences, last 12 months', fmt(c.opened), `${fmt(c.closedR+c.closedG)} left the register · ${fmt(c.reopened)} returned`, dcls(c.opened-c.closedR-c.closedG), `Net ${sgn(net12)} incl. returns. Excludes the Jan-2022 cohort and re-issue waves`, spark(ev.o.map((v,i)=>D.observed.includes(D.months[i])?v:null), 'var(--g2)')),
    kpi('Late-night trading licences', fmt(lateNow), `${sgn(lateNow-latePrev)} vs a year ago`, 'flat', `<span style="color:var(--warn)">Break in ${monthName(D.meta.recode_month)}: the publisher moved ≈${fmt(D.meta.recode_hours_changes)} licences to "trading to 1am" (${fmt(D.meta.late_before_recode)} → ${fmt(D.meta.late_after_recode)}). Do not read the change as new openings.</span>`, spark(st.late,'var(--g1)')),
    kpi('Total patron capacity', fmt(st.cap[LAST]/1000)+'k', `${fmt(st.capn[LAST])} of ${fmt(now)} licences report a capacity`, 'flat', 'Sum of maximum capacity; blank capacity counts as unknown, not zero', spark(st.cap,'var(--g0)')),
  ].join('');
  const notes=[{i:mi['2022-11'],label:'Nov-22 licence re-issue',row:0},{i:mi[D.meta.recode_month],label:'Apr-26 hours recode',row:0}];
  ['2023','2024','2025','2026'].forEach((y,k)=>notes.push({i:mi[y+'-07'],label:k===0?'July lapses':'',color:'var(--faint)',row:1}));
  const gaps=D.months.map((m,i)=>D.observed.includes(m)?null:i).filter(i=>i!=null);
  const trend=lineChart({series:[{v:st.act,color:'var(--wine)'}], n:D.months.length, gaps, notes, tip:i=>st.act[i]==null?null:`${monthName(D.months[i])}: ${fmt(st.act[i])} active licences`, yfmt:v=>(v/1000).toFixed(1)+'k'});
  const peak=st.act.reduce((a,v,i)=>v!=null&&v>a.v?{v,i}:a,{v:0,i:0}), low=st.act.reduce((a,v,i)=>v!=null&&v<a.v?{v,i}:a,{v:1e9,i:0});
  const jy=D.meta.july; const jd=Object.entries(jy).filter(([y,v])=>v.dropped>0&&+y<=2026);
  const trendIns=`Active licences peak at ${fmt(peak.v)} (${monthName(D.months[peak.i])}) and bottom at ${fmt(low.v)} (${monthName(D.months[low.i])}). Each July the register loses ${fmt(Math.min(...jd.map(([,v])=>v.dropped)))}–${fmt(Math.max(...jd.map(([,v])=>v.dropped)))} licences and almost none reappear later (${jd.map(([y,v])=>y+': '+(v.back_later/v.dropped*100).toFixed(0)+'%').join(', ')} returned), consistent with an annual clear-out of licences not renewed; the register then refills through the year. Grey bars mark the 3 months with no source file.`;
  const rows=D.groups.map((g,i)=>({g,i,n:D.stock.filter(r=>r[0]===LAST&&r[2]===i&&ok(r[2],r[3],r[4])).reduce((a,r)=>a+r[5],0)})).filter(r=>S.groups.has(r.i)).sort((a,b)=>b.n-a.n);
  const tot=rows.reduce((a,r)=>a+r.n,0)||1;
  const mix=rows.map(r=>`<div class="bar-row"><div class="nm">${esc(r.g)}</div><div class="trk"><div class="fill" style="width:${(r.n/rows[0].n*100).toFixed(1)}%;background:${GC(r.i)}" data-tip="${esc(r.g)}: ${fmt(r.n)} (${(r.n/tot*100).toFixed(1)}%)"></div></div><div class="v">${(r.n/tot*100).toFixed(1)}%</div></div>`).join('');
  const noSub=c.subList.filter(s=>s.name==='(no suburb)').reduce((a,s)=>a+s.net,0);
  const sorted=[...c.subList].filter(s=>s.now+s.prev>=5 && s.name!=='(no suburb)');
  const up=[...sorted].sort((a,b)=>b.net-a.net).slice(0,10), dn=[...sorted].sort((a,b)=>a.net-b.net).slice(0,10);
  const grew=sorted.filter(s=>s.net>0).length, shrank=sorted.filter(s=>s.net<0).length;
  const maxAbs=Math.max(1,...up.map(s=>Math.abs(s.net)),...dn.map(s=>Math.abs(s.net)));
  const rank=(list,col)=>list.map(s=>`<div class="bar-row" style="grid-template-columns:140px 1fr 46px"><div class="nm" title="${esc(s.name)} ${esc(s.pc||'')}">${esc(s.name)}</div><div class="trk"><div class="fill" style="width:${Math.abs(s.net)/maxAbs*100}%;background:${col}" data-tip="${esc(s.name)} (${esc(s.council)}): ${fmt(s.prev)} → ${fmt(s.now)}; ${fmt(s.o)} new, ${fmt(s.c)} left in 12 months"></div></div><div class="v">${sgn(s.net)}</div></div>`).join('');
  const rankIns=up.length?`${fmt(grew)} suburbs grew and ${fmt(shrank)} shrank over 12 months (suburbs with 5+ licences). Biggest gain: ${esc(up[0].name)} (${sgn(up[0].net)}); biggest fall: ${esc(dn[0].name)} (${sgn(dn[0].net)}).`:'No suburb matches the current filters.';
  return `<div class="grid">${k}
  ${card('c8','Is the licence market growing or shrinking?','Active licences on the first of each month, with data gaps and known breaks marked',trend,trendIns,dataTable(['Month','Active licences'],D.observed.map(m=>[monthName(m),fmt(st.act[mi[m]])])))}
  ${card('c4','What is the mix?',`Share of active licences by category group, ${monthName(D.meta.last_month)}`,mix+`<div class="legend" style="margin-top:8px">Groups follow the colour keys used on every page.</div>`,rows.length?`${esc(rows[0].g)} licences are ${(rows[0].n/tot*100).toFixed(0)}% of the filtered register.`:'')}
  ${card('c6','Where are licences growing?','Top 10 suburbs by net change in active licences over 12 months',rank(up,'var(--good)'),rankIns)}
  ${card('c6','Where are they shrinking?','Bottom 10 suburbs by net change over 12 months',rank(dn,'var(--bad)'),`Net change = licences on the register now minus a year ago, so it includes returns after an absence. Licences with no suburb (mostly remote sellers) are left out of the ranking: their net change is ${sgn(noSub)}.`)}
  </div>`;
}

function pageGeo(c){
  const withPop=D.councils.map((name,i)=>({name,i,pop:D.council_pop[i]})).filter(x=>x.pop);
  const cnt=Array(D.councils.length).fill(0);
  for(const r of D.stock){ if(r[0]===LAST && ok(r[2],r[3],r[4])) cnt[r[1]]+=r[5]; }
  const rows=withPop.map(x=>({...x,n:cnt[x.i],per:cnt[x.i]/x.pop*1000})).filter(x=>x.n>0);
  const key=S.rank==='per1000'?'per':'n'; rows.sort((a,b)=>b[key]-a[key]);
  const top=rows.slice(0,14), mx=Math.max(1,...top.map(r=>r[key]));
  const nice=n=>n.replace(/ (CITY|SHIRE|RURAL CITY|BOROUGH OF)?\s?COUNCIL$/,'').replace(/ (RURAL CITY|CITY|SHIRE)$/,'').toLowerCase().replace(/(^|[ -])\w/g,s=>s.toUpperCase());
  const bars=top.map(r=>`<div class="bar-row" style="grid-template-columns:150px 1fr 62px"><div class="nm" title="${esc(r.name)}">${esc(nice(r.name))}</div><div class="trk"><div class="fill" style="width:${r[key]/mx*100}%;background:var(--wine)" data-tip="${esc(nice(r.name))}: ${fmt(r.n)} licences, ${(r.per).toFixed(1)} per 1,000 residents (ERP ${D.meta.erp_year}: ${fmt(r.pop)})"></div></div><div class="v">${S.rank==='per1000'?r.per.toFixed(1):fmt(r.n)}</div></div>`).join('');
  const tot=rows.reduce((a,r)=>a+r.n,0), totp=rows.reduce((a,r)=>a+r.pop,0);
  const metroN=rows.filter(r=>D.council_metro[r.i]==='Metro'), regN=rows.filter(r=>D.council_metro[r.i]==='Regional');
  const rate=a=>{const n=a.reduce((s,r)=>s+r.n,0), p=a.reduce((s,r)=>s+r.pop,0); return p?n/p*1000:0;};
  const ins=`Statewide there are ${(tot/totp*1000).toFixed(1)} filtered licences per 1,000 residents; metro councils ${rate(metroN).toFixed(1)} vs regional ${rate(regN).toFixed(1)}. A high rate can reflect visitors and tourism (for example alpine and coastal areas) rather than local drinking: population counts residents only.`;
  const ctl=`<div class="seg" role="group" aria-label="Map view"><button data-act="mapview" data-v="state" aria-pressed="${mapView==='state'}">Victoria</button><button data-act="mapview" data-v="metro" aria-pressed="${mapView==='metro'}">Melbourne</button></div> <div class="seg" role="group" aria-label="Gaming filter"><button data-act="gaming" data-v="all" aria-pressed="${S.gaming==='all'}">All</button><button data-act="gaming" data-v="1" aria-pressed="${S.gaming==='1'}">Gaming venue</button><button data-act="gaming" data-v="0" aria-pressed="${S.gaming==='0'}">No gaming</button></div>`;
  return `<div class="grid">
  ${card('c8','Where do licences cluster?','Current licences by location, coloured by category group (filters above apply)',`<div style="margin-bottom:8px">${ctl}</div><div class="mapwrap"><canvas id="map" width="1100" height="640" aria-label="Map of current licences"></canvas></div>${legend(D.groups.map((g,i)=>({name:g,color:GC(i)})).filter((_,i)=>S.groups.has(i)))}`,`<span id="mapins"></span>`,`<p class="q" style="margin-top:8px">Gaming: the publisher dropped this field in 2026-06, so licences first seen after May 2026 have an unknown gaming status and are shown only under "All".</p>`)}
  ${card('c4','Which councils have the most licences?',S.rank==='per1000'?`Licences per 1,000 residents (ABS ERP ${D.meta.erp_year})`:'Active licences',`<div class="seg" style="margin-bottom:8px"><button data-act="rank" data-v="per1000" aria-pressed="${S.rank==='per1000'}">Per 1,000 residents</button><button data-act="rank" data-v="n" aria-pressed="${S.rank==='n'}">Total</button></div>${bars}`,ins,dataTable(['Council','Licences','Population','Per 1,000'],rows.map(r=>[nice(r.name),fmt(r.n),fmt(r.pop),r.per.toFixed(1)])))}
  </div>`;
}
let mapView='state';
function drawMap(){
  const cv=$('#map'); if(!cv) return; const ctx=cv.getContext('2d'); const Wd=cv.width, Ht=cv.height;
  const ext = mapView==='state' ? {la0:-39.2,la1:-33.9,lo0:140.9,lo1:150.1} : {la0:-38.3,la1:-37.45,lo0:144.4,lo1:145.55};
  const kx=Math.cos(-37.8*Math.PI/180); const spanX=(ext.lo1-ext.lo0)*kx, spanY=ext.la1-ext.la0; const sc=Math.min(Wd/spanX,Ht/spanY);
  const ox=(Wd-spanX*sc)/2, oy=(Ht-spanY*sc)/2; const px=lo=>ox+(lo-ext.lo0)*kx*sc, py=la=>oy+(ext.la1-la)*sc;
  ctx.clearRect(0,0,Wd,Ht); ctx.fillStyle=cssv('--map'); ctx.fillRect(0,0,Wd,Ht);
  ctx.strokeStyle=cssv('--line'); ctx.lineWidth=1; ctx.font='20px -apple-system, system-ui, sans-serif'; ctx.fillStyle=cssv('--faint');
  const stepLa=mapView==='state'?1:0.25, stepLo=mapView==='state'?1:0.25;
  for(let la=Math.ceil(ext.la0/stepLa)*stepLa; la<=ext.la1; la+=stepLa){ ctx.beginPath(); ctx.moveTo(ox,py(la)); ctx.lineTo(ox+spanX*sc,py(la)); ctx.stroke(); if(py(la)>oy+24) ctx.fillText(la.toFixed(2)+'°',ox+6,py(la)-4); }
  for(let lo=Math.ceil(ext.lo0/stepLo)*stepLo; lo<=ext.lo1; lo+=stepLo){ ctx.beginPath(); ctx.moveTo(px(lo),oy); ctx.lineTo(px(lo),oy+spanY*sc); ctx.stroke(); }
  let n=0; const r=mapView==='state'?2.6:3.4; ctx.globalAlpha=.62;
  const RS=D.groups.indexOf('Remote seller'); const order=[...D.points].sort((a,b)=>(b[2]===RS)-(a[2]===RS));
  for(const p of order){ if(S.metro!=='all' && D.council_metro[p[4]]!==D.metro[+S.metro]) continue;
    if(!S.groups.has(p[2])) continue; if(S.late!=='all' && +S.late!==p[3]) continue; if(S.gaming!=='all' && String(p[5])!==S.gaming) continue;
    if(p[0]<ext.la0||p[0]>ext.la1||p[1]<ext.lo0||p[1]>ext.lo1) continue;
    ctx.fillStyle=GC(p[2]); ctx.beginPath(); ctx.arc(px(p[1]),py(p[0]),r,0,6.283); ctx.fill(); n++; }
  ctx.globalAlpha=1; ctx.fillStyle=cssv('--ink'); ctx.font='600 22px -apple-system, system-ui, sans-serif';
  const places=mapView==='state'?[['Melbourne',-37.81,144.96],['Geelong',-38.15,144.36],['Ballarat',-37.56,143.85],['Bendigo',-36.76,144.28],['Shepparton',-36.38,145.4],['Warrnambool',-38.38,142.48],['Mildura',-34.19,142.16],['Traralgon',-38.2,146.54],['Wodonga',-36.12,146.89]]:[['CBD',-37.814,144.963],['St Kilda',-37.867,144.98],['Footscray',-37.8,144.9],['Brunswick',-37.767,144.96],['Richmond',-37.82,145.0],['Dandenong',-37.987,145.215],['Frankston',-38.14,145.12]];
  for(const [nm,la,lo] of places){ ctx.fillStyle=cssv('--ink'); ctx.fillText(nm,px(lo)+8,py(la)-8); }
  const ins=$('#mapins'); if(ins) ins.textContent=`${fmt(n)} licences shown in this view. The densest clusters are the Melbourne CBD and inner suburbs, then the regional city centres; large parts of the state have very few licences.`;
}

function pageChurn(c){
  const {ev,st}=c; const obs=D.observed.map(m=>mi[m]); const n=D.months.length; const h=270, m={l:56,r:14,t:14,b:26}; const w=W;
  const up=ev.o.map((v,i)=>v+ev.re[i]), dn=ev.cr.map((v,i)=>v+ev.cg[i]);
  const peaks=obs.filter(i=>i>0).map(i=>Math.max(up[i],dn[i])).sort((a,b)=>a-b);
  const med=peaks[Math.floor(peaks.length/2)]||50; const clip=Math.max(100,Math.ceil(med*4/50)*50);
  const maxV=clip; const clipped=[];
  const ticks=niceTicks(-maxV,maxV,6); const y=scale(ticks[0],ticks[ticks.length-1],h-m.b,m.t), x=scale(0,n-1,m.l,w-m.r); const bw=Math.max(2,(w-m.l-m.r)/n*0.72);
  let s=`<svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Openings and closures by month">`+axisY(y,ticks,w,v=>fmt(Math.abs(v)),m);
  s+=`<line x1="${m.l}" x2="${w-m.r}" y1="${y(0)}" y2="${y(0)}" stroke="var(--faint)"/>`;
  for(const i of obs){ if(i===0) continue; const t=`${monthName(D.months[i])}: ${fmt(ev.o[i])} new, ${fmt(ev.re[i])} returned, ${fmt(ev.cr[i])} left and later returned, ${fmt(ev.cg[i])} left (not returned yet)`;
    const bx=x(i)-bw/2; let y0=y(0); let up0=0, dn0=0; if(up[i]>maxV||dn[i]>maxV) clipped.push(i);
    const seg=(val,col,up_)=>{ val=Math.min(val,maxV-(up_?up0:dn0)); if(val<=0) return ''; const hh=Math.abs(y(val)-y(0)); const yy=up_?y0-hh:y0; const r=`<rect x="${bx}" y="${yy}" width="${bw}" height="${hh}" fill="${col}" data-tip="${esc(t)}"/>`; y0=up_?y0-hh:y0+hh; if(up_) up0+=val; else dn0+=val; return r; };
    s+=seg(ev.o[i],'var(--g2)',true)+seg(ev.re[i],'var(--good-l)',true);
    y0=y(0); s+=seg(ev.cg[i],'var(--bad)',false)+seg(ev.cr[i],'var(--bad-l)',false); }
  const lab=[]; for(let i=0;i<n;i+=12) lab.push(i);
  for(const g of D.meta.gaps){ const gi=mi[g]; s+=`<rect x="${x(gi)-bw/2}" y="${m.t}" width="${bw}" height="${h-m.t-m.b}" fill="var(--line)" opacity=".6"><title>No source file</title></rect>`; }
  clipped.forEach((i,k)=>{ const top=up[i]>maxV; s+=`<text x="${x(i)+(k%2?10:-10)}" y="${(top?m.t+10:h-m.b-4)+(k%2?12*(top?1:-1):0)}" text-anchor="middle" font-size="10.5" font-weight="700" fill="var(--ink)">▲ ${fmt(Math.max(up[i],dn[i]))}</text>`; });
  s+=xLabels(lab,x,h,m,i=>D.months[i].slice(0,4))+'</svg>';
  const cl12=c.closedR+c.closedG, share=cl12?c.closedR/cl12:0;
  const ins=`Axis is capped at ${fmt(maxV)} a month; taller bars (▲, labelled with their value) are publisher waves: the July lapses and the Nov-2022 re-issue. In the last 12 months ${fmt(c.opened)} genuinely new licences appeared and ${fmt(cl12)} left the register (${fmt(c.reopened)} returned after an absence). The first month and the Nov-2022 re-issue wave are excluded. Closures from recent months may still return, so "left the register" overstates real closures.`;
  const surv=D.survival; const names=['All new licences',...D.groups.filter((g,i)=>S.groups.has(i)&&surv[g])];
  const ws=440, sx=scale(0,48,m.l-8,ws-m.r), sy=scale(0.4,1,h-m.b,m.t); const st2=niceTicks(0.4,1,6);
  let sv=`<svg viewBox="0 0 ${ws} ${h}" width="100%" role="img" aria-label="Survival curves">`+axisY(sy,st2,ws,v=>(v*100).toFixed(0)+'%',{...m,l:m.l-8});
  names.forEach(nm=>{ const cu=surv[nm].curve.filter(p=>p[2]>=20); const col=nm==='All new licences'?'var(--ink)':GC(D.groups.indexOf(nm));
    sv+=`<path d="${cu.map((p,i)=>(i?'L':'M')+sx(p[0]).toFixed(1)+' '+sy(Math.max(.4,p[1])).toFixed(1)).join('')}" fill="none" stroke="${col}" stroke-width="${nm==='All new licences'?3:1.8}" ${nm==='All new licences'?'':'opacity=".9"'}/>`; });
  for(const t of [0,12,24,36,48]) sv+=`<text x="${sx(t)}" y="${h-m.b+16}" text-anchor="middle" font-size="11" fill="var(--muted)">${t}m</text>`;
  sv+=names.flatMap(nm=>surv[nm].curve.filter(p=>[12,24,36].includes(p[0])&&p[2]>=20).map(p=>`<circle cx="${sx(p[0])}" cy="${sy(Math.max(.4,p[1]))}" r="7" fill="transparent" data-tip="${esc(nm)} after ${p[0]} months: ${(p[1]*100).toFixed(1)}% still on the register (${fmt(p[2])} at risk)"/>`)).join('')+'</svg>';
  const a12=surv['All new licences'].curve[12][1], a36=surv['All new licences'].curve[36][1];
  const worst=names.filter(x=>x!=='All new licences').map(nm=>({nm,s:surv[nm].curve[24][1]})).sort((a,b)=>a.s-b.s)[0];
  const sins=`After 12 months ${(a12*100).toFixed(0)}% of new licences are still on the register, after 36 months ${(a36*100).toFixed(0)}%${worst?`. Lowest at 24 months: ${esc(worst.nm)} (${(worst.s*100).toFixed(0)}%)`:''}. Kaplan–Meier, new licences only; a licence that disappears counts as an exit even if it later returns.`;
  // licensee turnover
  const act12=D.groups.map((g,i)=>{ let a=0,k=0; for(const r of D.stock){ if(r[0]>=WIN0&&r[0]<=LAST&&r[2]===i&&ok(r[2],r[3],r[4])){a+=r[5];} } k=D.observed.filter(mm=>mi[mm]>=WIN0&&mi[mm]<=LAST).length; return a/Math.max(k,1); });
  const chg=D.groups.map((g,i)=>{ let a=0; for(const r of D.events){ if(r[0]>=WIN0&&r[0]<=LAST&&r[2]===i&&ok(r[2],r[3],r[4])) a+=r[9]; } return a; });
  const turn=D.groups.map((g,i)=>({g,i,rate:act12[i]?chg[i]/act12[i]*100:0,chg:chg[i]})).filter(r=>S.groups.has(r.i)).sort((a,b)=>b.rate-a.rate);
  const tm=Math.max(1,...turn.map(r=>r.rate));
  const tb=turn.map(r=>`<div class="bar-row" style="grid-template-columns:150px 1fr 56px"><div class="nm">${esc(r.g)}</div><div class="trk"><div class="fill" style="width:${r.rate/tm*100}%;background:${GC(r.i)}" data-tip="${esc(r.g)}: ${fmt(r.chg)} licensee changes in 12 months"></div></div><div class="v">${r.rate.toFixed(1)}</div></div>`).join('');
  const tins=turn.length?`Licensee changes per 100 licences in the last 12 months. ${esc(turn[0].g)} turns over fastest (${turn[0].rate.toFixed(1)} per 100). Reversing changes (A to B and back within 2 months) and the 2022 data waves are excluded.`:'';
  // table by group
  const rowsT=D.groups.map((g,i)=>{ let o=0,re=0,cr=0,cg=0; for(const r of D.events){ if(r[0]>=WIN0&&r[0]<=LAST&&r[2]===i&&ok(r[2],r[3],r[4])){o+=r[5];re+=r[6];cr+=r[7];cg+=r[8];} } return {g,i,o,re,cl:cr+cg,cr}; }).filter(r=>S.groups.has(r.i));
  const tbl=`<table class="dt"><thead><tr><th>Category group</th><th class="n">New</th><th class="n">Returned</th><th class="n">Left</th><th class="n">Net</th></tr></thead><tbody>${rowsT.map(r=>`<tr><td><i style="display:inline-block;width:9px;height:9px;border-radius:50%;background:${GC(r.i)};margin-right:6px"></i>${esc(r.g)}</td><td class="n">${fmt(r.o)}</td><td class="n">${fmt(r.re)}</td><td class="n">${fmt(r.cl)}</td><td class="n">${sgn(r.o+r.re-r.cl)}</td></tr>`).join('')}</tbody></table>`;
  return `<div class="grid">
  ${card('c8','Are licences opening faster than they leave?','Monthly new and returning licences (up) against licences that left the register (down)',s+legend([{name:'New',color:'var(--g2)'},{name:'Returned',color:'var(--good-l)'},{name:'Left, not returned yet',color:'var(--bad)'},{name:'Left, later returned',color:'var(--bad-l)'}]),ins,dataTable(['Month','New','Returned','Left (gone)','Left (returned)'],obs.filter(i=>i>0).map(i=>[monthName(D.months[i]),fmt(ev.o[i]),fmt(ev.re[i]),fmt(ev.cg[i]),fmt(ev.cr[i])])))}
  ${card('c4','How long do new licences last?','Share of new licences still on the register, by months since first seen',sv+legend(names.map(nm=>({name:nm,color:nm==='All new licences'?'var(--ink)':GC(D.groups.indexOf(nm))}))),sins)}
  ${card('c6','Which categories change hands most?','Licensee changes per 100 licences, last 12 months',tb,tins)}
  ${card('c6','Churn by category, last 12 months','New, returned and departed licences',tbl,'Counts follow the filters above. "Left" includes licences that may still return.')}
  </div>`;
}

function pageFoot(){
  const F=D.footfall; const use=F.sensors.filter(s=>s.usable&&s.night_avg!=null); const key=S.scatter; const lab={lic250:'licences within 250 m',late250:'late-night licences within 250 m',lic500:'licences within 500 m',late500:'late-night licences within 500 m'}[key];
  const xs=use.map(s=>s[key]), ys=use.map(s=>s.night_avg); const r=pearson(xs,ys);
  const h=300,m={l:56,r:16,t:14,b:36},w=W; const xm=Math.max(...xs,1), ym=Math.max(...ys,1);
  const xt=niceTicks(0,xm,6), yt=niceTicks(0,ym,5); const x=scale(0,xt[xt.length-1],m.l,w-m.r), y=scale(0,yt[yt.length-1],h-m.b,m.t);
  let sc=`<svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Scatter of night-time footfall against nearby licences">`+axisY(y,yt,w,fmt,m);
  sc+=xt.map(t=>`<text x="${x(t)}" y="${h-m.b+16}" text-anchor="middle" font-size="11" fill="var(--muted)">${fmt(t)}</text>`).join('')+`<text x="${(m.l+w-m.r)/2}" y="${h-4}" text-anchor="middle" font-size="11.5" fill="var(--muted)">${esc(lab)}</text><text transform="translate(14 ${h/2}) rotate(-90)" text-anchor="middle" font-size="11.5" fill="var(--muted)">avg pedestrians per hour, 22:00–04:00</text>`;
  if(use.length>3){ const mx=xs.reduce((a,b)=>a+b)/xs.length, my=ys.reduce((a,b)=>a+b)/ys.length; let sxy=0,sxx=0; xs.forEach((v,i)=>{sxy+=(v-mx)*(ys[i]-my);sxx+=(v-mx)**2;}); const b=sxy/sxx, a0=my-b*mx; sc+=`<line x1="${x(0)}" y1="${y(a0)}" x2="${x(xt[xt.length-1])}" y2="${y(a0+b*xt[xt.length-1])}" stroke="var(--faint)" stroke-dasharray="5 4"/>`; }
  sc+=use.map(s=>`<circle cx="${x(s[key])}" cy="${y(s.night_avg)}" r="5.5" fill="var(--g0)" fill-opacity=".62" stroke="var(--card)" data-tip="${esc(s.name)}: ${fmt(s.night_avg)} pedestrians/hour at night; ${s.lic250} licences (${s.late250} late-night) within 250 m"/>`).join('')+'</svg>';
  const ins=`${use.length} sensors with at least 80% data coverage. Correlation r = ${r==null?'–':r.toFixed(2)}: ${r!=null&&r>0.5?'sensors with more late-night venues around them record busier nights':'a weak or moderate relationship'}. This is association only: venues cluster where people already walk, so licences do not necessarily draw the crowd.`;
  const top=[...use].sort((a,b)=>b.night_avg-a.night_avg).slice(0,12); const tmx=Math.max(1,...top.map(s=>s.night_avg));
  const tb=top.map(s=>`<div class="bar-row" style="grid-template-columns:190px 1fr 96px"><div class="nm" title="${esc(s.name)}">${esc(s.name)}</div><div class="trk"><div class="fill" style="width:${s.night_avg/tmx*100}%;background:var(--g0)" data-tip="${esc(s.name)}: ${fmt(s.night_avg)}/hour at night, ${fmt(s.day_avg)}/hour by day"></div></div><div class="v">${fmt(s.night_avg)} · ${s.late250} LN</div></div>`).join('');
  const mo=F.monthly, WW=1380; const xi=scale(0,mo.length-1,56,WW-14); const vals=mo.flatMap(o=>[o.night,o.day]); const ticks=niceTicks(0,Math.max(...vals),5); const yy=scale(0,ticks[ticks.length-1],240-26,12);
  let ln=`<svg viewBox="0 0 ${WW} 240" width="100%" role="img" aria-label="Monthly average pedestrians per hour">`+axisY(yy,ticks,WW,fmt,{l:56,r:14,t:12,b:26});
  for(const [k,col] of [['day','var(--g4)'],['night','var(--g5)']]) ln+=`<path d="${mo.map((o,i)=>(i?'L':'M')+xi(i).toFixed(1)+' '+yy(o[k]).toFixed(1)).join('')}" fill="none" stroke="${col}" stroke-width="2.2"/>`;
  ln+=mo.map((o,i)=>i%3===0?`<text x="${xi(i)}" y="${240-8}" text-anchor="middle" font-size="11" fill="var(--muted)">${o.m}</text>`:'').join('')+mo.map((o,i)=>`<rect x="${xi(i)-8}" y="12" width="16" height="200" fill="transparent" data-tip="${o.m}: ${fmt(o.night)}/hour at night, ${fmt(o.day)}/hour by day (${o.sensors} sensors reporting)"/>`).join('')+'</svg>';
  const peakN=mo.reduce((a,o)=>o.night>a.night?o:a,mo[0]);
  return `<div class="grid">
  ${card('c12','What this page can and cannot tell you',`Footfall comes from the City of Melbourne Pedestrian Counting System, ${F.sensors.length} sensors in the CBD and inner city.`,`<p class="note" style="font-size:13px;color:var(--ink);margin:0">The portal's hourly dataset holds only ${F.portal_range[0]} to ${F.portal_range[1]}, so this page uses the ${F.window.days} days ${F.window.start} to ${F.window.end}. ${use.length} of ${F.sensors.length} sensors have at least 80% of their hours in that window; the rest are excluded (outages and sensors added or moved). Licences are counted from the current register. Sensors cover only the City of Melbourne, so nothing here applies to suburban or regional areas. Category filters above do not apply to this page.</p>`)}
  ${card('c6','Do busier night-time streets have more late-night licences?','Each dot is a sensor',`<div class="seg" style="margin-bottom:8px">${Object.entries({late250:'Late-night ≤250 m',lic250:'All ≤250 m',late500:'Late-night ≤500 m',lic500:'All ≤500 m'}).map(([k,v])=>`<button data-act="scatter" data-v="${k}" aria-pressed="${S.scatter===k}">${v}</button>`).join('')}</div>`+sc,ins,dataTable(['Sensor','Night avg/hr','Day avg/hr','Licences ≤250m','Late-night ≤250m','Licences ≤500m'],use.map(s=>[s.name,fmt(s.night_avg),fmt(s.day_avg),s.lic250,s.late250,s.lic500])))}
  ${card('c6','Which streets are busiest at night?','Top 12 sensors by average pedestrians per hour, 22:00–04:00; LN = late-night licences within 250 m',tb,`The busiest night-time sensor averages ${fmt(top[0].night_avg)} pedestrians per hour (${esc(top[0].name)}).`)}
  ${card('c12','How does footfall move through the year?','Average pedestrians per hour across reporting sensors, by month (last month excluded if partial)',ln+legend([{name:'Night 22:00–04:00',color:'var(--g5)'},{name:'Rest of day',color:'var(--g4)'}]),`Night-time footfall peaks in ${peakN.m} at ${fmt(peakN.night)} per hour. The set of reporting sensors changes between months, so month-to-month moves partly reflect sensor coverage.`)}
  </div>`;
}

function pageMethod(){
  const M=D.meta; const dq=M.dq||{};
  const waves=M.waves.map(w=>`<tr><td>${w.month}</td><td>${esc(w.type)}</td><td class="n">${fmt(w.n)}</td></tr>`).join('');
  return `<div class="grid"><section class="card c8 method"><h2>Methodology and data quality</h2>
  <h3>Sources</h3><ul>
  <li><b>Victorian liquor licences by location</b>, Liquor Control Victoria via DataVic, CC BY 4.0. ${M.observed_months} monthly snapshots, ${M.first_month} to ${M.last_month}; processed by the P01 lakehouse (SCD2 history, inferred events).</li>
  <li><b>Estimated resident population by LGA</b>, Australian Bureau of Statistics (ERP, ${M.erp_year}), CC BY 4.0, matched to councils by name.</li>
  <li><b>Pedestrian Counting System</b>, City of Melbourne, CC BY. Hourly counts ${D.footfall.portal_range[0]} to ${D.footfall.portal_range[1]}.</li></ul>
  <h3>Definitions</h3><ul>
  <li><b>Active licences</b>: licences present in the monthly snapshot. <b>New</b>: first appearance after the first snapshot, excluding returns after an absence and the Nov-2022 licence re-issue (Limited to Remote Seller's, new numbers).</li>
  <li><b>Left the register</b>: absent from a snapshot. ${(M.closed_returned/M.closed_total*100).toFixed(0)}% of departures later return, so absence is not proof a business closed; July departures almost never return (an annual clear-out, probably unrenewed licences; the publisher does not say).</li>
  <li><b>Late-night trading</b>: licence trades past 11 pm. From 2026-06 the publisher dropped the field; it is derived from trading-hours text (consistent with the published code on every earlier row).</li>
  <li><b>Per 1,000 residents</b>: licences in a council divided by that council's resident population (${M.erp_year}). Council level only.</li></ul>
  <h3>Known limits</h3><ul>
  <li>No open or close dates exist; events are inferred at month resolution.</li>
  <li>Three months (${M.gaps.join(', ')}) have no source file; the charts mark them rather than interpolate.</li>
  <li>${monthName(M.recode_month)}: about ${fmt(M.recode_hours_changes)} licences moved to "trading to 1am" in the publisher's own data, lifting late-night counts from ${fmt(M.late_before_recode)} to ${fmt(M.late_after_recode)}. Late-night levels before and after are not comparable.</li>
  <li>The 2022-07 file carries a 2021 title date; July and August 2022 show unusually many changes.</li>
  <li>Footfall covers about two years and only the City of Melbourne; association is not causation.</li></ul>
  <h3>Pipeline results</h3>
  <p>${fmt(dq.silver_rows)} licence-month rows, ${fmt(dq.licences)} licences, ${fmt(dq.versions)} SCD2 versions, ${fmt(dq.events_total)} events; ${dq.dbt&&dq.dbt.available?`${dq.dbt.tests} dbt tests, ${dq.dbt.fail} failing`:''}. Generated ${esc(M.generated)}.</p></section>
  <section class="card c4"><h2>Event-volume waves</h2><p class="q">Months where an event type is far above its normal volume. These are publisher recodes or seasonal lapses.</p>
  <div style="max-height:520px;overflow:auto"><table class="dt"><thead><tr><th>Month</th><th>Event</th><th class="n">Count</th></tr></thead><tbody>${waves}</tbody></table></div></section></div>`;
}

// ---------- shell ----------
const PAGES={overview:['Overview',pageOverview],geography:['Geography',pageGeo],churn:['Churn',pageChurn],footfall:['CBD foot traffic',pageFoot],method:['Method & quality',pageMethod]};
function renderFilters(){
  $('#filters').innerHTML=`<div><label class="t">Category</label><span class="chips">${D.groups.map((g,i)=>`<button class="chip" style="color:${GC(i)}" data-act="group" data-v="${i}" aria-pressed="${S.groups.has(i)}"><i style="background:${GC(i)}"></i><span style="color:var(--ink)">${esc(g)}</span></button>`).join('')}<button class="chip" data-act="allgroups" aria-pressed="false" style="color:var(--muted)">All</button></span></div>
  <div><label class="t">Area</label><span class="seg" role="group" aria-label="Metro or regional">${[['all','All'],['0','Metro'],['1','Regional']].map(([v,t])=>`<button data-act="metro" data-v="${v}" aria-pressed="${S.metro===v}">${t}</button>`).join('')}</span></div>
  <div><label class="t">Trading</label><span class="seg" role="group" aria-label="After 11 pm">${[['all','Any hours'],['1','After 11 pm'],['0','Not after 11 pm']].map(([v,t])=>`<button data-act="late" data-v="${v}" aria-pressed="${S.late===v}">${t}</button>`).join('')}</span></div>`;
}
function render(){
  renderFilters(); const c=compute(); const [,fn]=PAGES[S.page];
  $('#page').innerHTML=`<div class="page active" role="tabpanel">${fn(c)}</div>`;
  document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-selected',b.dataset.page===S.page));
  $('#filters').style.display=(S.page==='method')?'none':'flex';
  if(S.page==='geography') drawMap();
}
document.addEventListener('click',e=>{
  const b=e.target.closest('[data-act],[data-page]'); if(!b) return;
  if(b.dataset.page){ S.page=b.dataset.page; location.hash=S.page; render(); return; }
  const v=b.dataset.v;
  switch(b.dataset.act){
    case 'group': { const i=+v; if(S.groups.has(i)){ if(S.groups.size>1) S.groups.delete(i);} else S.groups.add(i); break; }
    case 'allgroups': S.groups=new Set(D.groups.map((_,i)=>i)); break;
    case 'metro': S.metro=v; break; case 'late': S.late=v; break; case 'gaming': S.gaming=v; break;
    case 'mapview': mapView=v; break; case 'rank': S.rank=v; break; case 'scatter': S.scatter=v; break;
  }
  render();
});
const tip=$('#tip');
document.addEventListener('mousemove',e=>{ const t=e.target.closest('[data-tip]'); if(!t){ tip.style.opacity=0; return; }
  tip.textContent=t.dataset.tip; tip.style.opacity=1; const x=Math.min(e.clientX+14,innerWidth-280), y=e.clientY+16; tip.style.left=x+'px'; tip.style.top=y+'px'; });
document.querySelectorAll('nav button').forEach((b,i,all)=>b.addEventListener('keydown',e=>{ if(e.key==='ArrowRight'||e.key==='ArrowLeft'){ const j=(i+(e.key==='ArrowRight'?1:-1)+all.length)%all.length; all[j].focus(); all[j].click(); }}));
function fromHash(){ const h=location.hash.slice(1); if(PAGES[h]) S.page=h; }
window.addEventListener('hashchange',()=>{fromHash();render();});
$('#asof').textContent='Register as at '+monthName(D.meta.last_month);
$('#nav').innerHTML=Object.entries(PAGES).map(([k,[t]])=>`<button role="tab" data-page="${k}" aria-selected="false">${t}</button>`).join('');
fromHash(); render();
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',()=>{COLORS=['--g0','--g1','--g2','--g3','--g4','--g5','--g6'].map(cssv);render();});
window.__LICENCE_DASH__={state:S, compute, kpis:()=>{const c=compute(); return {active:c.now, prev:c.prev, opened:c.opened, closed:c.closedR+c.closedG, reopened:c.reopened, late:c.st.late[LAST], capacity:c.st.cap[LAST]};}};
})();
