function plotActions(id,figure,active){
  const actions=document.createElement('div');
  actions.className='actions';
  const expand=document.createElement('button'),png=document.createElement('button');
  const el=$(id);
  function exit(){
    el.classList.remove('expanded');document.body.classList.remove('locked');charts();
  }
  expand.textContent=el.classList.contains('expanded')?'Close chart':'Expand';
  expand.onclick=()=>{
    if(el.classList.contains('expanded'))return exit();
    el.classList.add('expanded');document.body.classList.add('locked');charts();
    el.querySelector('.actions button').focus();
  };
  png.textContent='Save PNG';
  png.onclick=()=>{
    const svg=figure.querySelector('svg').cloneNode(true);
    svg.querySelector('.cursor').remove();
    const {width,height}=svg.viewBox.baseVal;
    svg.setAttribute('width',width);svg.setAttribute('height',height);
    const canvas=document.createElement('canvas');
    const title=figure.closest('section').querySelector('h2').textContent;
    const label=id==='growth'?{values:'Portfolio value',growth:'Growth (%)',nav:'NAV'}[view]:id==='timing'?hold+' years':'';
    canvas.width=Math.max(width,420)*2;canvas.height=(height+102+22*active.length)*2;
    const c=canvas.getContext('2d');c.scale(2,2);c.fillStyle=chartInk().surface;c.fillRect(0,0,canvas.width,canvas.height);
    c.fillStyle=chartInk().ink;c.font='bold 16px Arial';c.fillText(title,15,26);
    c.font='13px Arial';c.fillText('FundScope   '+label+'   '+model.dates[0]+' to '+model.dates.at(-1),15,49);
    active.forEach((r,i)=>{
      c.fillStyle=r.color;c.fillRect(16,75+height+i*22,10,10);c.fillStyle=chartInk().ink;
      c.fillText(r.nick,34,85+height+i*22);
    });
    const image=new Image();
    image.onload=()=>{
      c.drawImage(image,0,56);
      const a=document.createElement('a');a.download='FundScope-'+id+'.png';a.href=canvas.toDataURL();a.click();
    };
    image.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(svg));
  };
  actions.append(expand,png);el.append(actions);
}
document.addEventListener('keydown',e=>{
  if(e.key==='Escape')document.querySelector('.expanded .actions button')?.click();
});
