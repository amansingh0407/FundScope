'use strict';
const $=id=>document.getElementById(id), db=JSON.parse($('snapshot').textContent);
const ref='NIFTY Midcap 150 TRI';
const lightPalette=['#006859','#3e62bf','#ba520e','#934898','#586574','#939899'];
const darkPalette=['#61dce1','#86dc96','#ffb86a','#b7a1ff','#c0cfdb','#78929c'];
const root=document.documentElement;
let colors=root.dataset.theme==='dark'?darkPalette:lightPalette;
const fmt=n=>n.toLocaleString('en-IN',{maximumFractionDigits:2});
const money=n=>'₹'+fmt(Math.round(n)), pct=n=>n==null?'—':(100*n).toFixed(2)+'%';
const short=n=>Math.abs(n)>=1e7?fmt(n/1e7)+'Cr':Math.abs(n)>=1e5?fmt(n/1e5)+'L':Math.abs(n)>=1000?fmt(n/1000)+'k':fmt(n);
const date=s=>new Date(s).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const dot=c=>`<i class="dot" style="--color:${c}"></i>`;
const options=Object.keys(db).filter(k=>k!==ref);
let sip=true, model, view='values', hold=3, zoom=null;
const hidden=new Map();
const selects=['118668','118989','119775','127042'].map((code,i)=>{
  const box=document.createElement('div');box.className='slot';
  box.innerHTML=dot(colors[i])+`<select aria-label="Fund ${i+1}"><option value="">+ Add fund</option></select>`;
  const s=box.lastElementChild;
  for(const cat of new Set(options.map(k=>db[k].category))){
    const group=document.createElement('optgroup');group.label=cat;
    for(const k of options.filter(k=>db[k].category===cat))group.append(new Option(db[k].name.replace(/ Fund$/,''),k));
    s.append(group);
  }
  s.value=code;$('funds').append(box);return s;
});
const selected=()=>selects.map(s=>s.value).filter(Boolean);
function buttons(id,items,active,action){
  const box=$(id);box.replaceChildren();
  for(const [key,label] of items){
    const b=document.createElement('button');b.type='button';b.textContent=label;
    b.setAttribute('aria-pressed',key===active);b.onclick=()=>action(key);box.append(b);
  }
}
function period(active){
  buttons('periods',[1,3,5,7,10,0].map(n=>[n,n?n+'Y':'Max']),active,n=>{
    const keys=selected();if(!keys.length)return update();
    if($('bench').checked)keys.push(ref);
    const shared=Object.keys(db[keys[0]].prices).filter(d=>keys.every(k=>db[k].prices[d]));
    const end=shared.at(-1),target=shift(end,-12*n);
    $('end').value=end;$('start').value=n?shared[lower(shared,target+'Z')-1]||target:shared[0];period(n);update();
  });
}
function strategy(state){
  sip=state;$('sip').setAttribute('aria-pressed',sip);$('lump').setAttribute('aria-pressed',!sip);
  $('stepBox').hidden=!sip;$('step').disabled=!sip;
  document.querySelector('.controls').classList.toggle('plain',!sip);
  $('amountLabel').textContent=sip?'Monthly amount':'Investment amount';update();
}
$('sip').onclick=()=>strategy(true);$('lump').onclick=()=>strategy(false);
$('method').onclick=()=>$('help').showModal();
$('pdf').onclick=()=>window.print();
$('setup').onsubmit=e=>{e.preventDefault();update()};
$('setup').onchange=e=>{if(e.target.type==='date'||e.target.tagName==='SELECT')period(null);update()};
$('reset').onclick=()=>{zoom=null;growth()};
function update(){
  const keys=selected(), mid=keys.length&&keys.every(k=>db[k].category==='Mid Cap');
  for(const s of selects){
    for(const o of s.options)o.disabled=!!o.value&&o.value!==s.value&&keys.includes(o.value);
    s.previousElementSibling.style.visibility=s.value?'visible':'hidden';
  }
  $('bench').disabled=!mid;if(!mid)$('bench').checked=false;
  if($('bench').checked)keys.push(ref);
  const first=$('start').value,last=$('end').value;
  $('error').textContent='';$('hint').textContent='';
  try{
    if(!keys.length)throw Error('Select at least one fund.');
    if(first && last && first>=last)throw Error('From must be earlier than To.');
    if(!$('setup').checkValidity())throw Error('Enter valid dates, a positive whole amount and an increase from 0 to 20%.');
    model=runModel(db,keys,first,last,+$('amount').value,sip,sip?$('step').value/100:0);
  }catch(e){
    $('tape').replaceChildren();$('error').textContent=e.message;$('output').hidden=true;$('csv').disabled=$('pdf').disabled=true;return;
  }
  const notes=[];
  if(!mid)notes.push('The mid-cap benchmark is available for mid-cap funds only.');
  if(new Set(keys.filter(k=>k!==ref).map(k=>db[k].category)).size>1)notes.push('These categories carry different risks.');
  if(first!==model.dates[0]||last!==model.dates.at(-1))notes.push('Dates adjusted to shared fund and index availability.');
  $('hint').textContent=notes.join(' ');
  $('output').hidden=false;$('csv').disabled=$('pdf').disabled=false;
  for(const r of model.rows){
    r.color=colors[r.key===ref?4:selects.findIndex(s=>s.value===r.key)];
    r.label=r.key===ref?'NIFTY Midcap 150 TRI':r.name.replace(/ Fund$/,'').replace('Nippon India','Nippon');
    r.nick=mid?r.label.replace(/( Growth)? Mid ?Cap$/i,''):r.label;
  }
  zoom=null;hidden.clear();summary();market();charts();
}
const tint=n=>n<0?'neg':'pos';
const metrics=[
 ['Invested',()=>money(model.paid)],['Ending value',r=>money(r.final),'final'],
 ['Profit / loss',r=>money(r.profit),'profit'],['Total return',r=>pct(r.absolute),'absolute'],
 ['Annual return',r=>pct(r.annualized),'annualized'],['Biggest fall',r=>pct(r.deepest),'deepest'],
 ['Recovery',r=>r.recovery==null?(r.deepest?'Still below peak':'No fall'):r.recovery+' days','recovery'],
 ['Best year',r=>yearResult(r,1)],['Worst year',r=>yearResult(r,-1)],
 ['Up / down years',r=>[1,-1].map(sign=>Object.values(r.calendar).filter(x=>x*sign>0).length).join(' / ')]
];
function yearResult(r,sign){
  const hit=Object.entries(r.calendar).sort((a,b)=>sign*(b[1]-a[1]))[0];
  return hit?hit[0]+' · '+pct(hit[1]):'—';
}
function winners(key){
  const rs=model.rows.filter(r=>r.key!==ref&&r[key]!=null);
  const best=(['recovery','spread'].includes(key)?Math.min:Math.max)(...rs.map(r=>r[key]));
  return rs.filter(r=>Math.abs(r[key]-best)<1e-10);
}
function summary(){
  const {rows,paid,count,dates}=model;
  const ranked=rows.filter(r=>r.key!==ref).sort((a,b)=>b.final-a.final);
  const bench=rows.find(r=>r.key===ref);
  $('range').textContent=date(dates[0])+' – '+date(dates.at(-1))+'  ·  '+(sip?count+' monthly payments':'Lump sum')+'  ·  '+money(paid)+' invested';
  $('ranking').innerHTML=[...ranked,...(bench?[bench]:[])].map(r=>`<div class="rank"><div class="key">${dot(r.color)}${r.label}</div><div class="bar"><strong>${money(r.final)}</strong><span class="${tint(r.annualized)}">${pct(r.annualized)}</span></div></div>`).join('');
  $('paid').innerHTML='<span>Total invested</span><b>'+money(paid)+'</b>';
  const cards=[['final','Highest ending value',money],['deepest','Smallest fall',pct],['recovery','Fastest recovery',v=>v+' days']];
  $('findings').innerHTML=cards.map(([k,label,format])=>{
    const top=winners(k);
    return '<div><b>'+label+'</b>'+(top.length?top.map(r=>r.nick).join(', ')+' · '+format(top[0][k]):'No completed recovery')+'</div>';
  }).join('');
  const steady=winners('spread'),beat=bench?ranked.filter(r=>r.final>bench.final+.005):[];
  $('table').innerHTML='<table><thead><tr><th>Measure</th>'+rows.map(r=>'<th>'+dot(r.color)+r.nick+'</th>').join('')+'</tr></thead><tbody>'+
    metrics.map(([title,render,k])=>'<tr><th>'+title+'</th>'+rows.map(r=>'<td class="'+(k&&winners(k).includes(r)?'best':'')+'">'+render(r)+'</td>').join('')+'</tr>').join('')+'</tbody></table>'+
    (steady.length?'<p>Most consistent one-year returns (lowest variation) · '+steady.map(r=>r.nick).join(', ')+'</p>':'')+
    (bench?'<p>Finished ahead of the benchmark · '+(beat.map(r=>r.nick).join(', ')||'None')+'</p>':'');
  const years=Object.keys(rows[0].calendar).reverse();
  $('heat').innerHTML=years.length?'<table><tr><th>Year</th>'+rows.map(r=>'<th>'+dot(r.color)+r.nick+'</th>').join('')+'</tr>'+
    years.map(y=>'<tr><th>'+y+'</th>'+rows.map(r=>{
      const v=r.calendar[y];return `<td style="background:rgba(${v<0?'210,65,38':'0,139,100'},${Math.min(.45,Math.abs(v)*.85)})">${pct(v)}</td>`;
    }).join('')+'</tr>').join('')+'</table>':'No full calendar years in this period.';
}
function chart(id,labels,series,format,mode='line'){
  const ink=chartInk();
  const el=$(id),off=hidden.get(id)||new Set();
  hidden.set(id,off);
  if(!labels.length){el.innerHTML='<div class="empty">Choose a longer comparison period to see this chart.</div>';return}
  if(series.every(r=>off.has(r.nick)))off.clear();
  const active=series.filter(r=>!off.has(r.nick));
  const w=Math.max(200,el.getBoundingClientRect().width),h=el.classList.contains('expanded')?Math.max(180,innerHeight-220):id==='growth'?300:230,left=w<410?57:70,right=16,base=h-30;
  const n=labels.length, band=(w-left-right)/n;
  let low=0,high=0;
  for(const row of active)for(const v of row.data){low=Math.min(low,v);high=Math.max(high,v)}
  if(low===high)high++;
  const step=(high-low)/4;
  const x=i=>mode==='bar'||n===1?left+(i+.5)*band:left+i*(w-left-right)/(n-1);
  const y=v=>base-(v-low)*(base-16)/(high-low);
  let svg='';
  const text=(a,b,s,anchor='end')=>`<text x="${a}" y="${b}" text-anchor="${anchor}" font-size="11" fill="${ink.muted}">${s}</text>`;
  for(let i=0;i<=4;i++){
    let v=low+step*i;
    svg+=`<path d="M${left} ${y(v)}H${w-right}" stroke="${ink.rule}"/>`+text(left-8,y(v)+4,format(v,true));
  }
  svg+=`<path d="M${left} ${y(0)}H${w-right}" stroke="${ink.muted}"/>`;
  const ticks=mode==='bar'?n:Math.min(n,Math.max(2,Math.floor((w-left)/98)));
  for(let j=0;j<ticks;j++){
    const i=ticks===1?0:Math.round(j*(n-1)/(ticks-1));
    const label=mode==='bar'?labels[i]:date(labels[i]).slice(span(labels[0],labels.at(-1))<120?0:3);
    svg+=text(x(i),h-6,label,mode==='bar'?'middle':j===0?'start':j===ticks-1?'end':'middle');
  }
  active.forEach((r,j)=>{
    if(mode==='bar'){
      const width=band*.78/active.length;
      r.data.forEach((v,i)=>svg+=`<rect fill="${r.color}" x="${x(i)-band*.39+j*width}" y="${Math.min(y(0),y(v))}" width="${Math.max(1,width-1)}" height="${Math.abs(y(v)-y(0))}"/>`);
    }else{
      const points=r.data.map((v,i)=>x(i).toFixed(1)+','+y(v).toFixed(2)).join(' ');
      svg+=`<polyline points="${points}" fill="none" stroke="${r.color}" stroke-width="${r.dash?1.6:2}" stroke-linejoin="round" stroke-dasharray="${r.dash||'none'}"/><circle cx="${x(n-1)}" cy="${y(r.data[n-1])}" r="3" fill="${r.color}"/>`;
    }
  });
  el.innerHTML=`<figure><svg class="chart" tabindex="0" role="img" aria-label="${el.closest('section').querySelector('h2').textContent}. Use arrow keys for values." viewBox="0 0 ${w} ${h}" xmlns="http://www.w3.org/2000/svg">${svg}<path class="cursor" stroke="${ink.muted}" stroke-dasharray="3 3"/></svg><div class="tip" hidden></div></figure><div class="legend"></div>`;
  plotActions(id,el.querySelector('figure'),active);
  const plot=el.querySelector('svg'),tip=el.querySelector('.tip'),cursor=el.querySelector('.cursor');
  let current=0,from=null;
  function show(i){
    current=Math.max(0,Math.min(i,n-1));
    cursor.setAttribute('d','M'+x(current)+' 14V'+base);
    tip.innerHTML='<b>'+(mode==='bar'?labels[current]:date(labels[current]))+'</b>'+active.map(r=>'<div><span>'+dot(r.color)+' '+r.nick+'</span><b>'+format(r.data[current],false)+'</b></div>').join('');
    tip.hidden=false;tip.style.left=Math.max(0,Math.min(w-tip.offsetWidth,x(current)+(x(current)>w*.55?-tip.offsetWidth-9:9)))+'px';
  }
  const hide=()=>{cursor.removeAttribute('d');tip.hidden=true};
  plot.onpointermove=plot.onpointerdown=e=>{
    const box=plot.getBoundingClientRect(),rel=((e.clientX-box.left)*w/box.width-left)/(w-left-right);
    show(mode==='bar'?Math.floor(rel*n):Math.round(rel*(n-1)));
    if(e.type==='pointerdown'){from=current;plot.setPointerCapture(e.pointerId)}
  };
  plot.onpointerup=()=>{
    if(id==='growth'&&from!==null&&Math.abs(current-from)>3){
      const offset=zoom?.[0]||0;zoom=[offset+Math.min(from,current),offset+Math.max(from,current)+1];growth();
    }
    from=null;
  };
  plot.onpointercancel=()=>{from=null;hide()};
  plot.onpointerleave=e=>{if(e.pointerType!=='touch')hide()};
  plot.onblur=hide;
  plot.onkeydown=e=>{if(e.key==='Escape')hide();if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(current+(e.key==='ArrowRight'?1:-1))}};
  for(const r of series){
    const b=document.createElement('button');b.innerHTML=dot(r.color)+' '+r.nick;
    b.setAttribute('aria-pressed',!off.has(r.nick));
    b.onclick=()=>{if(off.has(r.nick))off.delete(r.nick);else if(active.length>1)off.add(r.nick);chart(id,labels,series,format,mode)};
    el.querySelector('.legend').append(b);
  }
}
const percent=(v,tick)=>tick?(v*100).toFixed(1)+'%':pct(v);
const rupees=(v,tick)=>tick?short(v):money(v);
function lines(fn){return model.rows.map(r=>({nick:r.nick,color:r.color,data:fn(r),dash:r.key===ref?'6 4':''}))}
function growth(){
  buttons('views',[['values','Value'],['growth','Growth %'],['nav','NAV']],view,key=>{view=key;hidden.delete('growth');growth()});
  const slice=a=>zoom?a.slice(...zoom):a;
  let rows=lines(r=>slice(r[view]));
  if(view==='values')rows.push({nick:'Invested',color:colors[5],data:slice(model.invested),dash:'2 4'});
  if(view==='nav')rows=rows.filter((r,i)=>model.rows[i].key!==ref);
  $('reset').hidden=!zoom;
  $('guide').textContent=view==='nav'?'Unit prices only. A higher NAV does not imply a better return.':view==='growth'?'Change in NAV since the first date, excluding deposits.':'Tap or hover for values. Drag to zoom. Select a label to hide a line.';
  chart('growth',slice(model.dates),rows,view==='growth'?percent:view==='nav'?(v,t)=>t?short(v):'₹'+fmt(v):rupees);
}
function timing(){
  buttons('holds',[1,3,5,7,10].map(n=>[n,n+'Y']),hold,n=>{hold=n;timing()});
  const rows=lines(r=>r.rolling[hold]);
  $('timingText').textContent='Annualised growth of one deposit held for '+hold+' year'+(hold===1?'':'s')+'. The horizontal axis shows the purchase date.';
  chart('timing',model.dates.slice(0,rows[0].data.length),rows,percent);
  $('odds').innerHTML=rows[0].data.length?'<b>Profitable periods</b>'+rows.map(r=>'<span>'+dot(r.color)+' '+r.nick+' '+pct(r.data.filter(x=>x>0).length/r.data.length)+'</span>').join(''):'';
}
function charts(){
  growth();timing();
  chart('loss',model.dates,lines(r=>r.losses),percent);
  const years=Object.keys(model.rows[0].trailing).filter(y=>model.rows[0].trailing[y]!=null);
  chart('bars',years.map(y=>y+'Y'),lines(r=>years.map(y=>r.trailing[y])),percent,'bar');
  const max=Math.max(model.paid,...model.rows.map(r=>r.final));
  $('profits').innerHTML=model.rows.map(r=>`<div style="margin-top:14px"><div class="bar"><span>${dot(r.color)} ${r.nick}</span><b class="${tint(r.profit)}">${r.profit>0?'+':''}${money(r.profit)}</b></div><div style="display:flex;margin-top:5px;height:13px" title="Final value ${money(r.final)}"><span style="width:${100*Math.min(model.paid,r.final)/max}%;background:var(--capital)"></span><span style="width:${100*Math.abs(r.profit)/max}%;background:${r.profit<0?'var(--down)':'var(--up)'}"></span></div></div>`).join('')+'<p>Blue grey shows retained capital. Green shows gains and red shows losses.</p>';
}
$('csv').onclick=()=>{
  const rows=[['Date','Total invested',...model.rows.flatMap(r=>[r.name+' value',r.name+' NAV or index',r.name+' fall (%)'])],
    ...model.dates.map((d,i)=>[d,model.invested[i].toFixed(2),...model.rows.flatMap(r=>[r.values[i].toFixed(2),r.nav[i],(100*r.losses[i]).toFixed(4)])])];
  const a=document.createElement('a');a.download='FundScope-'+model.dates.at(-1)+'.csv';
  a.href=URL.createObjectURL(new Blob([rows.map(r=>r.join(',')).join('\r\n')],{type:'text/csv'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
let resize;
window.addEventListener('resize',()=>{clearTimeout(resize);resize=setTimeout(()=>{if(!$('output').hidden)charts()},120)});
function chartInk(){
  const style=getComputedStyle(root);
  return Object.fromEntries(['ink','surface','rule','muted'].map(k=>[k,style.getPropertyValue('--'+k).trim()]));
}
let lookback=12, sortKey='final', descending=true;
const signed=v=>(v>0?'+':'')+pct(v);
function spark(values,color,id,fill=true){
  const lo=Math.min(...values),hi=Math.max(...values),length=values.length;
  const points=values.map((v,i)=>[(i*300/(length-1)).toFixed(2),(54-48*(v-lo)/(hi-lo||1)).toFixed(2)]);
  const path='M'+points.map(p=>p.join(' ')).join('L');
  return `<svg class="spark" viewBox="0 0 300 62" preserveAspectRatio="none" aria-hidden="true">
  ${fill?'<defs><linearGradient id="'+id+'" x2="0" y2="1"><stop stop-color="'+color+'" stop-opacity=".19"/><stop offset="1" stop-color="'+color+'" stop-opacity="0"/></linearGradient></defs><path d="'+path+'L300 62H0Z" fill="url(#'+id+')"/>':''}
  <path d="${path}" fill="none" stroke="${color}" stroke-width="1.4" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`;
}
function miniCharts(){
  buttons('windows',[[1,'1M'],[3,'3M'],[12,'1Y'],[0,'All']],lookback,m=>{lookback=m;miniCharts()});
  const {dates,rows}=model,end=dates.at(-1);
  const begin=lookback?Math.max(0,lower(dates,shift(end,-lookback)+'Z')-1):0;
  const list=rows.filter(r=>r.key!==ref);
  $('minis').style.setProperty('--count',list.length);
  $('minis').innerHTML=list.map((r,i)=>{
    const v=r.nav.slice(begin),change=v.at(-1)/v[0]-1;
    return `<article><div class="key">${dot(r.color)}${r.label}</div>
    <div class="quote"><strong>₹${fmt(v.at(-1))}</strong><small>NAV</small><b class="${tint(change)}">${signed(change)}</b></div>
    <div class="trace">${spark(v,r.color,'shade'+i)}<div class="probe" hidden></div></div>
    <div class="axis"><span>${date(dates[begin])}</span><span>${date(end)}</span></div></article>`;
  }).join('');
  $('minis').querySelectorAll('.trace').forEach((el,i)=>{
    const marker=el.lastElementChild;
    el.onpointermove=el.onpointerdown=e=>{
      const rect=el.getBoundingClientRect(),f=Math.max(0,Math.min(1,(e.clientX-rect.left)/rect.width));
      const j=begin+Math.round(f*(dates.length-1-begin));
      marker.hidden=false;marker.style.left=f*100+'%';
      marker.textContent=date(dates[j])+'   ₹'+fmt(list[i].nav[j]);
      marker.style.transform=f>.5?'translateX(-100%)':'none';
    };
    el.onpointerleave=()=>marker.hidden=true;
  });
  for(const [i,m] of [1,3,12].entries())$('windows').children[i].disabled=shift(end,-m)<dates[0];
  $('windows').title='NAV change through the last comparison date';
}
function marketTable(){
  const columns=[['Fund','name'],['Ending value','final'],['Profit / loss','profit'],['Total return','absolute'],['Annual return','annualized'],['Biggest fall','deepest'],['Last 30 values',null]];
  const list=model.rows.filter(r=>r.key!==ref);
  list.sort((a,b)=>(descending?-1:1)*(sortKey==='name'?a.name.localeCompare(b.name):a[sortKey]-b[sortKey]));
  const bench=model.rows.find(r=>r.key===ref);
  if(bench)list.push(bench);
  $('leaderboard').innerHTML='<table><thead><tr>'+columns.map(([label,k])=>'<th>'+(k?'<button data-sort="'+k+'">'+label+(sortKey===k?(descending?' ↓':' ↑'):' ↕')+'</button>':label)+'</th>').join('')+'</tr></thead><tbody>'+
    list.map((r,i)=>{
      const v=r.nav.slice(-30);
      return `<tr class="${r.key===ref?'reference':''}"><th>${dot(r.color)}${r.label}</th><td><b>${money(r.final)}</b></td>
      <td class="${tint(r.profit)}">${money(r.profit)}</td><td class="${tint(r.absolute)}">${signed(r.absolute)}</td>
      <td class="${tint(r.annualized)}">${signed(r.annualized)}</td><td class="neg">${pct(r.deepest)}</td>
      <td>${spark(v,v.at(-1)>=v[0]?'var(--up)':'var(--down)','trend'+i,false)}</td></tr>`;
    }).join('')+'</tbody></table>';
  $('leaderboard').querySelectorAll('button').forEach(b=>b.onclick=()=>{
    const k=b.dataset.sort;descending=k===sortKey?!descending:k!=='name';sortKey=k;marketTable();
  });
}
function market(){
  const {dates,paid,rows}=model;
  if(lookback&&shift(dates.at(-1),-lookback)<dates[0])lookback=0;
  $('asof').textContent=money(paid)+' invested per fund · '+date(dates[0])+' – '+date(dates.at(-1));
  $('tape').innerHTML='<span>INDIA &nbsp; / &nbsp; '+date(dates.at(-1)).toUpperCase()+'</span>'+rows.map(r=>{
    const n=r.nav,move=n.at(-1)/n.at(-2)-1;
    return '<span>'+r.nick+' <b>'+fmt(n.at(-1))+'</b> <em class="'+tint(move)+'">'+signed(move)+'</em></span>';
  }).join('');
  $('tape').title='Last two shared dates in the selected period';
  miniCharts();marketTable();
}
let printTheme,previousZoom,previousHidden;
window.addEventListener('beforeprint',()=>{
  printTheme=root.dataset.theme;
  if(model){previousZoom=zoom;previousHidden=new Map(hidden);zoom=null;hidden.clear();theme('light')}
});
window.addEventListener('afterprint',()=>{if(printTheme){zoom=previousZoom;previousHidden?.forEach((v,k)=>hidden.set(k,v));theme(printTheme);printTheme=null}});
function theme(mode){
  root.dataset.theme=mode;
  colors=mode==='dark'?darkPalette:lightPalette;
  $('nightMode').setAttribute('aria-pressed',mode==='dark');
  $('dayMode').setAttribute('aria-pressed',mode==='light');
  if(!printTheme)try{localStorage.setItem('fundscope-theme',mode)}catch{}
  selects.forEach((s,i)=>s.previousElementSibling.style.setProperty('--color',colors[i]));
  if(model&&!$('output').hidden){
    model.rows.forEach(r=>r.color=colors[r.key===ref?4:selects.findIndex(s=>s.value===r.key)]);
    summary();market();charts();
  }
}
$('nightMode').onclick=()=>theme('dark');
$('dayMode').onclick=()=>theme('light');
theme(root.dataset.theme);period(null);update();
