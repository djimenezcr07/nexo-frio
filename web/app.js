'use strict';
const el = id => document.getElementById(id);
const put = (id, text) => el(id).textContent = text;
const d = JSON.parse(el('data').textContent);
const t = d.test, a = d.assumptions;
const model = id => d.models.find(m => m.id === id);
const proposed = model('boost');
const number = (n, digits=0) => n.toLocaleString('de-DE', {minimumFractionDigits:digits, maximumFractionDigits:digits});
const money = n => (n < 0 ? '−' : '') + '₡' + number(Math.abs(n));
const pct = (n, decimals=1) => number(n*100, decimals) + ' %';
const months = 'ene feb mar abr may jun jul ago set oct nov dic'.split(' ');
const date = iso => (+iso.slice(8)) + ' ' + months[+iso.slice(5,7)-1];
const shortDate = iso => date(iso) + ' ' + iso.slice(0,4);
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function stat(label, value, note='') {
  return '<div><small>'+esc(label)+'</small><strong>'+esc(value)+'</strong><small>'+esc(note)+'</small></div>';
}
function bar(v) {
  return '<div class="bar"><div><i style="width:'+(v*100)+'%"></i></div>'+pct(v)+'</div>';
}
el('hubs').innerHTML = d.slices.map(h =>
  '<div class="hub"><div class="line"><strong>'+esc(h.hub)+'</strong><small>'+number(h.caught)+' de '+number(h.rejections)+
  ' rechazos</small></div>'+bar(h.recall)+bar(h.rule_recall)+'</div>').join('');

// Shared SVG frame. Each chart uses its actual rendered width to keep labels readable.
function frame(id, lo, hi, format, labels, label, count=0) {
  const w = el(id).clientWidth, left=45, right=w-14, top=12, bottom=192;
  const x = f => left + f*(right-left), y = val => bottom-(val-lo)/(hi-lo)*(bottom-top);
  let svg = '<svg role="img" aria-label="'+esc(label)+'" viewBox="0 0 '+w+' 226" style="font:12px Arial,sans-serif;fill:#4c6668">';
  for (let i=0;i<=4;i++) {
    const v = lo+(hi-lo)*i/4;
    svg += '<line x1="'+left+'" x2="'+right+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#d7e5e2"/>'+
      '<text text-anchor="end" x="'+(left-9)+'" y="'+(y(v)+4)+'">'+format(v)+'</text>';
  }
  if(lo<0&&hi>0) svg += '<line x1="'+left+'" x2="'+right+'" y1="'+y(0)+'" y2="'+y(0)+'" stroke="#8ca5a4"/>';
  const ticks = w<440 ? 3 : 5;
  for(let i=0;i<ticks;i++){
    const raw=i/(ticks-1), f=count ? Math.round(raw*(count-1))/(count-1) : raw;
    svg+='<text x="'+x(f)+'" y="216" text-anchor="'+(i===0?'start':i===ticks-1?'end':'middle')+'">'+labels(f)+'</text>';
  }
  return {svg,x,y,left,right,top,bottom};
}
function line(points) {
  return '<polyline points="'+points+'" fill="none" stroke="#067564" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>';
}
const release = JSON.parse(el('v2').textContent), q = release.quality;
const riskOnly = JSON.parse(el('risk').textContent);
const names = {peak:'Pico de temperatura',rule:'Pico de temperatura',thermal_value:'Exposición × valor',logistic:'Regresión logística',boost:'Modelo por valor'};
const policy = id => s.policies.find(p=>p.id===id);
let s, n, cumulative, daily, idx, mode='total', view;

function compare(){
  const m=policy('boost'), other=policy(el('against').value);
  const ceiling=Math.max(m.cost_crc,other.cost_crc);
  el('policies').innerHTML=[m,other].map(r=>
    '<div class="compare"><div class="line">'+names[r.id]+'<strong>'+money(r.cost_crc)+'</strong></div>'+
    '<div class="track"><i style="width:'+100*r.cost_crc/ceiling+'%"></i></div>'+
    '<small>'+number(r.caught)+' rechazos priorizados</small></div>').join('');
  put('methodHint','Diferencia de costo a favor del modelo: '+money(other.cost_crc-m.cost_crc)+'. Esta referencia solo cambia esta tarjeta.');
}
el('against').onchange=compare;
function summary(){
  n=s.days;idx=n-1;
  let sum=0;
  daily=s.daily.map(o=>o.savings_crc);
  cumulative=daily.map(x=>sum+=x);
  el('trend').setAttribute('aria-valuemax',n);
  const m=policy('boost'), r=policy('thermal_value');
  put('heroLabel','Ahorro simulado en '+s.days+' días');
  put('saving',money(s.savings_vs_challenger_crc));
  put('relative', '↓ '+pct(s.cost_reduction));
  put('decision','Con '+a.capacity+' revisiones diarias, el modelo priorizó '+(m.caught-r.caught)+' rechazos más que la regla de exposición térmica por valor.');
  el('kpis').innerHTML=stat('Lotes evaluados',number(s.lots),number(s.rejections)+' rechazos posteriores')+
    stat('Revisiones',number(m.inspections),a.capacity+' por día entre los centros')+
    stat('Rechazos priorizados',number(m.caught),number(r.caught)+' con la regla')+
    stat('Tasa de detección',pct(m.recall),pct(r.recall)+' con la regla');
  put('explain','La regla multiplica los grados-minuto por encima del objetivo por el valor del lote. Restamos al costo de esta regla ('+money(r.cost_crc)+') el del modelo ('+money(m.cost_crc)+'). Ambos incluyen la pérdida no recuperada y '+money(a.inspection_crc)+' por revisión. Se recupera el '+pct(a.recovery,0)+' del valor de cada rechazo detectado. Solo los modelos predictivos suman '+money(a.fixed_daily_crc)+' diarios.');
  put('ci','El modelo costó menos en '+s.days_lower_cost+' días y más en '+s.days_higher_cost+'. Intervalo del 95 % para la diferencia: '+s.ci_vs_challenger_crc.map(money).join(' a ')+'. Se usaron 2.000 remuestreos de bloques de siete días. No refleja cambios en los supuestos ni garantiza ahorros reales.');
  el('hubsPanel').hidden=el('original').hidden=s.id!=='reference';
  compare();
}
put('objective','Ordenar solo por probabilidad permitió detectar más rechazos, pero dejó fuera lotes de mayor valor.');
el('objectiveStats').innerHTML=stat('Detecciones extra','+'+(riskOnly.caught-proposed.caught),'Solo por riesgo')+
  stat('Costo extra',money(riskOnly.cost_crc-proposed.cost_crc),'Frente al orden por valor');
const values = () => mode==='total' ? cumulative : daily;
function trendChart(){
  const v = values();
  const unit = 1e6;
  put('seriesUnit','Millones de colones · Exposición × valor menos modelo');
  const step = mode==='total'? 4e6 : 4e5;
  const f = frame('trend',Math.floor(Math.min(0,...v)/step)*step, Math.max(step,Math.ceil(Math.max(...v)/step)*step),
    x => number(x/unit,mode==='total'?0:1), x=>date(s.daily[Math.round(x*(n-1))].date), 'Ahorro neto en millones de colones', n);
  view=f;
  const points = v.map((value,i)=>f.x(i/(n-1))+','+f.y(value)).join(' ');
  let area='<defs><linearGradient id="area" x1="0%" x2="0%" y1="0%" y2="100%"><stop stop-color="#2cbb95" stop-opacity=".32"/><stop offset="100%" stop-color="#2cbb95" stop-opacity=".025"/></linearGradient></defs>'+
    '<polygon points="'+f.left+','+f.y(0)+' '+points+' '+f.right+','+f.y(0)+'" fill="url(#area)"/>';
  el('trend').innerHTML=f.svg+area+line(points)+'<line id="cursor" stroke="#32776c" stroke-dasharray="3 4" y1="'+f.top+'" y2="'+f.bottom+'"/>'+
    '<circle id="point" r="5.5" stroke="#fff" stroke-width="2" fill="#087667"/></svg>';
  highlight(idx);
}
function highlight(i) {
  idx=Math.max(0,Math.min(n-1,i));
  const x=view.x(idx/(n-1)), value=values()[idx];
  for(const key of ['x1','x2']) el('cursor').setAttribute(key,x);
  el('point').setAttribute('cx',x);
  el('point').setAttribute('cy',view.y(value));
  put('readout',date(s.daily[idx].date)+' · '+money(value));
  el('trend').setAttribute('aria-valuenow',idx+1);
  el('trend').setAttribute('aria-valuetext',el('readout').textContent);
}
function hover(e){
  const delta=e.clientX-el('trend').getBoundingClientRect().left-view.left;
  highlight(Math.round(delta/(view.right-view.left)*(n-1)));
}
el('trend').onpointermove=el('trend').onpointerdown=hover;
el('trend').onkeydown=e=>{
  const i={ArrowRight:idx+1,ArrowLeft:idx-1,ArrowUp:idx+1,ArrowDown:idx-1,Home:0,End:n-1}[e.key];
  if(i!==undefined){e.preventDefault();highlight(i);}
};
for(const button of el('mode').children)button.onclick=()=>{
  mode=button.dataset.mode;
  for(const tab of el('mode').children)tab.setAttribute('aria-pressed',tab===button);
  trendChart();
};

function options(id, choices, format=String) {
  for(const val of new Set(choices)) el(id).add(new Option(format(val),val));
}
options('cap',d.capacity.map(r=>r.k));
options('recovery',d.sensitivity.map(r=>r.recovery), v=>pct(v,0));
options('fee',d.sensitivity.map(r=>r.inspection_crc), money);
put('capHelp','Mismo cupo para el modelo y la regla de exposición × valor.');
put('sensHelp','El modelo suma '+money(a.fixed_daily_crc)+' diarios de operación.');
put('feeNote','El costo por revisión cambia ambos totales por igual. La diferencia no cambia porque ambos métodos revisan la misma cantidad de lotes.');

// The engine exports the value of rejected lots caught at each capacity.
// Both methods use the same cap; a uniform fee cannot affect lot order.
function capacity(){
  const k=+el('cap').value, fee=+el('fee').value, recovery=+el('recovery').value;
  el('slider').value=k;
  const rows=s.capacity.map(o=>{
    const gross=s.uninspected_loss_crc+o.inspections*fee;
    const cost=Math.round(gross-o.captured_value_crc*recovery+s.days*a.fixed_daily_crc);
    const ref=Math.round(gross-o.challenger_captured_value_crc*recovery);
    return {...o,cost_crc:cost,savings_crc:ref-cost,ref};
  });
  const r=rows[k-1];
  el('capStats').innerHTML=stat('Revisiones',number(r.inspections),k+' al día')+
    stat('Detección',pct(r.caught/s.rejections),number(r.caught)+' de '+number(s.rejections)+' rechazos');
  put('whatLabel',r.savings_crc>=0?'Ahorro simulado':'Sobrecosto simulado');
  put('whatIf',money(Math.abs(r.savings_crc)));
  put('whatDelta','Modelo: '+money(r.cost_crc)+' · Regla: '+money(r.ref));
  const alt=rows[k]||rows[k-2];
  function effect(amount){
    return amount===0 ? 'no cambiaría' : (amount>0 ? 'subiría ' : 'bajaría ')+money(Math.abs(amount));
  }
  put('tradeoff','Al pasar de '+k+' a '+alt.k+(alt.k===1?' cupo':' cupos')+', el costo del modelo '+effect(alt.cost_crc-r.cost_crc)+
    ' y el ahorro frente a la regla '+effect(alt.savings_crc-r.savings_crc)+'. La regla también cambia al variar los cupos.');
  const v=rows.map(o=>o.savings_crc/1e6);
  const f=frame('capPlot',Math.min(0,Math.floor(Math.min(...v)/4)*4),Math.ceil(Math.max(...v)/4)*4,
    val=>number(val)+' M',x=>rows[Math.round(x*(v.length-1))].k,'Ahorro neto en millones de colones según cupos diarios',v.length);
  const points=v.map((value,i)=>f.x(i/(v.length-1))+','+f.y(value)).join(' ');
  const cx=f.x(rows.indexOf(r)/(v.length-1));
  el('capPlot').innerHTML=f.svg+line(points)+'<line x1="'+cx+'" x2="'+cx+'" y1="'+f.top+'" y2="'+f.bottom+'" stroke="#987032" stroke-dasharray="3 4"/>'+
    '<circle cx="'+cx+'" cy="'+f.y(r.savings_crc/1e6)+'" r="6" fill="#fcb34f" stroke="#70400d" stroke-width="1.5"/></svg>';
}
function reset(){
  el('cap').value=a.capacity;el('fee').value=a.inspection_crc;el('recovery').value=a.recovery;
  if(!el('escenarios').hidden)capacity();
}
el('slider').oninput=()=>{el('cap').value=el('slider').value;capacity();};
el('cap').onchange=el('recovery').onchange=el('fee').onchange=capacity;
el('reset').onclick=reset;
reset();
function row(id, cells, picked){
  const tr=el(id).insertRow();
  if(picked) tr.className='pick';
  const headings=tr.closest('table').tHead.rows[0].cells;
  cells.forEach((value,i)=>{
    const td=tr.insertCell();
    td.dataset.label=headings[i].textContent;
    td.textContent=value;
  });
  return tr;
}
function modal(title,body){
  put('detailTitle',title);
  el('detailBody').innerHTML=body;
  el('detail').showModal();
}
el('close').onclick=el('accept').onclick=()=>el('detail').close();
el('help').onclick=()=>modal('Decidí en un minuto',
  '<ol><li>Elegí un período. El resumen compara el modelo con una regla que combina exposición al calor y valor del lote.</li>'+
  '<li>Entrá a Lotes y abrí un código para entender su posición. Podés exportar la selección a CSV.</li>'+
  '<li>En Escenarios, cambiá cupos, costos y recuperación. Probá cuánto cuesta sumar una revisión diaria.</li></ol>'+
  '<p>Calidad muestra errores de sensores por separado. Modelos permite comparar los cuatro métodos.</p>'+
  '<small>Demostración sin conexión con datos ficticios. No reemplaza la inspección humana.</small>');
el('print').onclick=()=>window.print();
const products={berries:'Frutos rojos',stonefruit:'Frutas de hueso',greens:'Hortalizas de hoja'};
function detail(o){
  modal(esc(o.lot)+' · '+esc(o.hub),
    '<p>'+products[o.commodity]+' · '+shortDate(s.end)+'</p><p><b>Puesto '+o.rank+' de '+s.queue.length+
    ' · '+(o.selected?'Para revisión':'Fuera del cupo')+'</b>. Con la regla de exposición × valor quedaría en el puesto '+o.challenger_rank+'.</p>'+
    '<div class="stats">'+stat('Riesgo de rechazo',pct(o.risk,2))+stat('Valor del lote',money(o.value_crc))+
    stat('Retraso',o.delay_min+' min')+stat('Exposición',number(o.burden,1)+' °C·min')+'</div>'+
    '<p>Beneficio esperado: <b>'+money(o.benefit_crc)+'</b>. Se multiplica riesgo por valor y recuperación ('+pct(a.recovery,0)+') y se resta la revisión ('+money(a.inspection_crc)+'). El riesgo visible está redondeado.</p>'+
    '<small>Es una prioridad comercial simulada, no una autorización sanitaria.</small>');
}

options('hub',d.slices.map(h=>h.hub));
let filtered=[], page=0;
const pageSize=10;
function queue(){
  const hub=el('hub').value, state=el('state').value, search=el('search').value.trim().toUpperCase();
  filtered=s.queue.filter(o=>(!hub||o.hub===hub)&&(!state||o.selected===(state==='yes'))&&o.lot.toUpperCase().includes(search));
  el('queue').replaceChildren();
  for(const o of filtered.slice(page*pageSize,(page+1)*pageSize)){
    const tr=row('queue',[o.rank,'',o.hub,pct(o.risk),money(o.value_crc),money(o.benefit_crc),o.selected?'Revisar':'Fuera del cupo'],o.selected);
    const button=document.createElement('button');
    button.className='link';button.textContent=o.lot;button.onclick=()=>detail(o);
    tr.cells[1].append(button);
  }
  el('empty').hidden=!!filtered.length;
  el('download').disabled=!filtered.length;
  put('count',filtered.length+' de '+s.queue.length+' lotes · '+filtered.filter(o=>o.selected).length+' para revisión');
  const pages=Math.ceil(filtered.length/pageSize);
  el('paginator').hidden=pages<2;
  el('prev').disabled=page===0;el('next').disabled=page+1>=pages;
  put('pageno',(page+1)+' / '+pages);
}
el('hub').onchange=el('state').onchange=el('search').oninput=()=>{page=0;queue();};
function clearQueue(priority=''){
  el('hub').value=el('search').value='';el('state').value=priority;page=0;queue();
}
el('clear').onclick=()=>{clearQueue();el('search').focus();};
document.querySelector('.primary').onclick=()=>clearQueue('yes');
function paginate(delta){
  page+=delta;queue();
  el('queue').querySelector('button').focus();
  el('count').scrollIntoView({block:'start'});
}
el('prev').onclick=()=>paginate(-1);el('next').onclick=()=>paginate(1);
function download(name,rows,keys){
  function quote(v){
    if(typeof v!=='string')return String(v);
    return '"'+(/^\s*[=@+\-]/.test(v)?"'":'')+v.replaceAll('"','""')+'"';
  }
  const csv=[keys.join(','),...rows.map(o=>keys.map(k=>quote(o[k])).join(','))].join('\r\n');
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob(['\uFEFF'+csv],{type:'text/csv;charset=utf-8'}));
  link.download='nexo-frio-'+name+'.csv'; link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),3000);
};
el('download').onclick=()=>download('lotes-'+s.id+'-'+s.end,filtered.map(o=>({...o,scenario:s.id,date:s.end})),
  ['scenario','date','rank','lot','hub','commodity','risk','value_crc','benefit_crc','selected','challenger_rank','delay_min','burden']);
el('compareCSV').onclick=()=>download('metodos-'+s.id+'-'+s.end,s.policies.map(o=>({...o,scenario:s.id,start:s.start,end:s.end})),
  ['scenario','start','end','id','label','inspections','caught','precision','recall','cost_crc']);
el('exceptions').onclick=()=>download('excepciones-'+q.date,q.cases.map(o=>({...o,scenario:'intake',date:q.date})),
  ['scenario','date','lot','hub','code','reason','readings']);

el('intake').innerHTML=stat('Lotes recibidos',q.total_lots)+stat('Con puntaje',q.scored_lots)+
  stat('Revisión manual',q.manual_review_lots)+stat('Datos aptos',pct(q.eligible_rate));
for(const o of q.cases)row('issues',[o.lot,o.hub,o.reason]);
for(const m of d.models)row('scoreRows',[names[m.id],number(m.ap,3),number(m.auc,3)],m.id==='boost');
const prevalence=t.rejections/t.lots;
put('prevalence','Tasa de rechazo: '+pct(prevalence));
put('origin','Caso de un año con '+number(d.dataset.lots)+' lotes y '+number(d.dataset.readings)+' lecturas simuladas. Se reservaron los últimos '+t.days+' días para evaluar las políticas con datos posteriores al entrenamiento.');
function pr(){
  const f=frame('prPlot',0,1,x=>number(x*100)+'%',x=>number(x*100)+'%','Precisión frente a detección del modelo de boosting');
  const points=d.curve.map(o=>f.x(o.recall)+','+f.y(o.precision)).join(' ');
  const y=f.y(prevalence);
  el('prPlot').innerHTML=f.svg+'<line x1="'+f.left+'" x2="'+f.right+'" y1="'+y+'" y2="'+y+'" stroke="#a25109" stroke-width="2" stroke-dasharray="6 5"/>'+line(points)+'</svg>';
}

function render(){
  s=release.scenarios.find(o=>o.id===el('periodChoice').value);
  summary();
  put('rankNote','Último día · '+shortDate(s.end)+'. Se priorizan los primeros '+a.capacity+' lotes por beneficio esperado. Abrí el código para ver el cálculo. Los filtros no reasignan cupos. El CSV incluye todas las páginas filtradas.');
  clearQueue();
  put('policyNote',s.days+' días · '+number(s.rejections)+' rechazos. El modelo por valor usa árboles de decisión combinados (boosting).');
  el('modelRows').replaceChildren();
  for(const m of s.policies)row('modelRows',[names[m.id],number(m.inspections),number(m.caught),pct(m.precision),pct(m.recall),money(m.cost_crc)],m.id==='boost');
  navigate();
}
function draw(){
  if(!el('resumen').hidden)trendChart();
  if(!el('modelos').hidden&&!el('original').hidden)pr();
  if(!el('escenarios').hidden)capacity();
}
const titles={resumen:'Resumen de operación',escenarios:'Simulador de costos',cola:'Prioridad de revisión',calidad:'Calidad de los datos',modelos:'Comparación de métodos'};
function navigate(){
  const page=Object.keys(titles).find(x=>'#'+x===location.hash)||'resumen';
  for(const section of document.querySelectorAll('main section'))section.hidden=section.id!==page;
  for(const tab of document.querySelectorAll('nav a')){
    if(tab.hash==='#'+page)tab.setAttribute('aria-current','page');else tab.removeAttribute('aria-current');
  }
  put('pageTitle',titles[page]);
  document.title='Nexo Frío · '+titles[page];
  el('periodLabel').hidden=page==='calidad';
  el('shiftNote').hidden=page==='calidad'||s.id==='reference';
  put('period',page==='calidad'?'Prueba independiente · '+shortDate(q.date):date(s.start)+' – '+shortDate(s.end)+' · '+s.days+' días');
  draw();
  window.scrollTo(0,0);
}
for(const icon of document.querySelectorAll('nav svg,.utilities svg')){
  icon.setAttribute('viewBox','0 0 24 24');icon.setAttribute('aria-hidden','true');
}
window.addEventListener('resize',draw);
window.addEventListener('hashchange',()=>{
  if(location.hash!=='#main')navigate();
  el('main').focus({preventScroll:true});
});
el('periodChoice').onchange=render;
render();
