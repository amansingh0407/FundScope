'use strict';
const iso = d=>d.toISOString().slice(0,10);
const span = (a,b)=>(Date.parse(b)-Date.parse(a))/86400000;
function shift(s,n){
  const d=new Date(s), day=d.getUTCDate();
  d.setUTCMonth(d.getUTCMonth()+n+1,0);
  d.setUTCDate(Math.min(day,d.getUTCDate()));
  return iso(d);
}
function lower(a,x){
  let l=0,h=a.length;
  while(l<h){const m=(l+h)>>1;if(a[m]<x)l=m+1;else h=m}
  return l;
}
function annual(cash,last,v){
  const terms=cash.map(([s,p])=>[span(s,last)/365,p/v]);
  const balance=r=>terms.reduce((sum,[t,p])=>sum+p*Math.exp(r*t),0)-1;
  let l=-1,h=1;
  while(balance(l)>0)l*=2;
  while(balance(h)<0)h*=2;
  for(let i=0;i<80;i++){let m=(l+h)/2;if(balance(m)>0)h=m;else l=m}
  return h<709?Math.expm1((l+h)/2):null;
}
function runModel(db,keys,first,last,amount,sip,step){
  const shared=Object.keys(db[keys[0]].prices).filter(d=>keys.every(k=>db[k].prices[d]>0));
  const dates=shared.filter(d=>d>=first&&d<=last), end=dates.at(-1);
  if(dates.length<2)throw Error('Choose a longer period with at least two shared dates.');
  const closes={};
  shared.forEach(d=>closes[d.slice(0,4)]=d);
  const anchor=first<shared[0]?dates[0]:first;
  const pay=new Map();
  if(!sip)pay.set(dates[0],amount);
  else for(let i=0;shift(anchor,i)<end;i++){
    const when=dates[lower(dates,shift(anchor,i))];
    if(when<end)pay.set(when,(pay.get(when)||0)+Number((amount*(1+step)**Math.floor(i/12)).toFixed(2)));
  }
  let paid=0;
  const invested=dates.map(d=>paid+=pay.get(d)||0);
  const rows=keys.map(key=>{
    const {prices,name,category}=db[key],nav=dates.map(d=>prices[d]);
    let units=0,top=0,peak=0,bottom=0,deepest=0;
    const values=dates.map((d,i)=>(units+=(pay.get(d)||0)/nav[i])*nav[i]);
    const losses=nav.map((v,i)=>{
      if(v>=nav[top])top=i;
      const loss=v/nav[top]-1;
      if(loss<deepest){deepest=loss;peak=top;bottom=i}
      return loss;
    });
    const recovered=deepest?nav.findIndex((v,i)=>i>bottom&&v>=nav[peak]):-1;
    const final=values.at(-1), calendar={}, trailing={}, rolling={};
    for(const y of Object.keys(closes)){
      const d=closes[y],p=closes[y-1];
      if(p>=dates[0]&&d<=end&&d.slice(5)>='12-28'&&p.slice(5,7)==='12')
        calendar[y]=prices[d]/prices[p]-1;
    }
    const rate=(i,j)=>(nav[j]/nav[i])**(365/span(dates[i],dates[j]))-1;
    for(const years of [1,3,5,7,10]){
      const n=years*12, j=lower(dates,shift(end,-n)+'Z')-1;
      trailing[years]=j<0?null:rate(j,dates.length-1);
      const w=rolling[years]=[];
      for(let i=0;i<dates.length;i++){
        const target=shift(dates[i],n);
        if(target>end)break;
        const k=lower(dates,target+'Z')-1;
        if(k>i)w.push(rate(i,k));
      }
    }
    const one=rolling[1],mean=one.reduce((a,b)=>a+b,0)/one.length;
    const spread=one.length<2?null:Math.sqrt(one.reduce((s,v)=>s+(v-mean)**2,0)/one.length);
    return {key,name,category,nav,values,units,final,profit:final-paid,absolute:final/paid-1,
      growth:nav.map(n=>n/nav[0]-1),annualized:annual([...pay],end,final),calendar,trailing,rolling,
      losses,deepest,spread,peak:dates[peak],trough:dates[bottom],
      recovery:recovered<0?null:span(dates[bottom],dates[recovered])};
  });
  return {dates,rows,paid,invested,count:pay.size};
}
if(typeof module!=='undefined')module.exports={runModel};
