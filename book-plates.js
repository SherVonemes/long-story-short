const number=(n,d=0)=>n.toLocaleString('ru-RU',{minimumFractionDigits:d,maximumFractionDigits:d});
const artQ=(root,s)=>root.querySelector(s), artAll=(root,s)=>[...root.querySelectorAll(s)];
const pts=id=>figuresData[id].points;
const vals=id=>pts(id).map(v=>v.value);
const artIndex={
 zemlya:['cereals','fodder','sown'], eshelony:['evacPeople','arrival'], tsekh:['machineWorkers','forestWorkers'],
 volga:['unitsTotal','units'], gorod:['share','urban','rural','shareRu'], kvartira:['housing','flats']
};
const notes={
 zemlya:'Один из ста ромбов соответствует одному проценту посевной площади. Площади кормовых и зерновых поделены на площадь всех посевов за тот же год. Оставшиеся ромбы показывают другие культуры.',
 eshelony:'Один стежок соответствует примерно 1% всех эвакуированных к 15 апреля 1942 года. Среди приехавших с предприятиями тоже были дети. Обе группы входят в общее число эвакуированных.',
 tsekh:'Каждая полоса слева направо показывает распределение ста промышленных рабочих по отраслям. Охристая нить обозначает машиностроение и металлообработку, чёрная — лесную, деревообрабатывающую и бумажную промышленность.',
 volga:'Каждая секция на рисунке — один гидроагрегат Чебоксарской ГЭС. Золотом отмечены все агрегаты, введённые в работу к концу выбранного года. Рисунок условный.',
 gorod:'Веер над театром состоит из ста лучей. Красные обозначают долю городских жителей, остальные — сельских. Для рисунка доля округлена до целого процента. С 1959 года учтено постоянное население, раньше — наличное.',
 kvartira:'Высота каждого столбца показывает площадь домов, сданных за выбранный год. Сравнение дано с 1990 годом. На фотографии в окне — Чебоксарский залив в мае 2018-го.'
};
function makeArt(sid,seed){
 const root=el(sid).querySelector('.work'), q=s=>artQ(root,s), all=s=>artAll(root,s);
 const ids=artIndex[sid], years=pts(ids[0]).map(p=>p.period), series=ids.map(vals);
 let at=seed;
 let options=sid==='eshelony'?all('.waroptions button'):[], ticks=[];
 root.dataset.at=at;
 if(sid==='eshelony'){
   options.forEach((b,i)=>b.onclick=()=>set(i));
 }else{
   years.forEach((y,i)=>{
    const b=document.createElement('button');b.textContent=y;b.setAttribute('aria-label',y+' год');
    if(sid==='kvartira'){
     b.style.setProperty('--frac',series[0][i]/Math.max(...series[0]));
     b.innerHTML='<i></i><span>'+y+'</span>';b.title=y+' · '+number(series[0][i],1)+' тыс. м²'
    }
    b.onclick=()=>set(i);q('.ticks').appendChild(b);ticks.push(b)
   });
   q('.prevyear').onclick=()=>root.step(-1);q('.nextyear').onclick=()=>root.step(1)
 }
 if(sid==='tsekh')q('.shuttle').innerHTML=years.map((y,i)=>'<button class="wrow" aria-label="'+y+' год" title="'+y+'"><span>'+y+'</span><i style="width:'+series[0][i]+'%"></i><i style="width:'+series[1][i]+'%"></i><i></i></button>').join('');
 all('.wrow').forEach((b,i)=>b.onclick=()=>set(i));
 function set(i){
  at=i;root.dataset.at=i;
  let y=years[i],a=series[0][i],b=series[1]?.[i],c=series[2]?.[i];
  if(q('.yearout'))q('.yearout').textContent=y;
  [...ticks,...options].forEach((e,j)=>e.setAttribute('aria-pressed',j===i));
  if(sid==='zemlya'){
    let x=a*100/c,z=b*100/c,f=100-x-z;
    all('.fieldkey b').forEach((el,j)=>el.textContent=number([x,z,f][j],1)+'%');
    const cnt=[x,z,f].map(Math.floor),seq=[0,1,2].sort((a,b)=>[x,z,f][b]%1-[x,z,f][a]%1);
    for(let n=100-cnt.reduce((a,b)=>a+b);n>0;n--)cnt[seq.shift()]++;
    all('.field-bit').forEach(el=>{let k=Number(el.dataset.rank);el.setAttribute('href','#field'+(k<cnt[0]?0:k<cnt[0]+cnt[1]?1:2))});
    q('.natural').textContent='Из '+number(c,1)+' тыс. га под кормовые культуры отвели '+number(b,1)+' тыс. га'+(i===0?'.':' против 4,2 тыс. га в 1928-м.')
  }
  if(sid==='eshelony'){
    let pct=series[0][i+1]/series[0][0]*100;
    all('.stitch').forEach((e,j)=>e.classList.toggle('filled',j<Math.round(pct)));
    q('figcaption').textContent=i===0?'Дети младше 15 лет составляли 44% всех эвакуированных.':'Вместе с предприятиями приехали 8% эвакуированных, включая членов семей.'
  }
  if(sid==='tsekh'){
   all('.workerkey strong').forEach((e,j)=>e.textContent=number([a,b][j],1)+'%');
   all('.wrow').forEach((e,j)=>{e.setAttribute('aria-pressed',i===j);e.setAttribute('aria-label',years[j]+'. Машиностроение — '+number(series[0][j],1)+'%, лесной комплекс — '+number(series[1][j],1)+'%')})
  }
  if(sid==='volga'){
    all('.bay').forEach((e,j)=>e.classList.toggle('live',j<a));
    q('.power b').textContent=a;
    q('.natural').textContent=['В декабре запустили первый агрегат.','За год заработали ещё два агрегата.','За год заработали ещё четыре агрегата.','За год заработали ещё четыре агрегата.','Третий год подряд вводили по четыре агрегата.','Оставался один пуск.','На станции запустили последний, восемнадцатый агрегат.'][i]
  }
  if(sid==='gorod'){
    all('.ray').forEach((e,j)=>e.classList.toggle('lit',j<Math.round(a)));
    q('.townpercent').textContent=number(a,1)+'%';
    q('.townpop').innerHTML='<div>В городе <b>'+number(b,1)+' тыс.</b></div><div>В селе <b>'+number(c,1)+' тыс.</b></div>'+(i?'<div>Доля горожан в России <b>'+number(series[3][i-1],1)+'%</b></div>':'')
  }
  if(sid==='kvartira'){
    q('.houseamt').textContent=number(a,1);
    let rel=(a/series[0][years.indexOf('1990')]-1)*100;
    q('.comparison').textContent=rel===0?'За следующие пять лет ввод жилья сократился на четверть.':'На '+number(Math.abs(rel),1)+'% '+(rel>0?'больше':'меньше')+', чем в 1990 году.'
  }
 }
 root.step=delta=>set((at+delta+(options.length||years.length))%(options.length||years.length));set(at)
}
Object.entries({zemlya:7,eshelony:0,tsekh:6,volga:4,gorod:6,kvartira:12}).forEach(([sid,i])=>makeArt(sid,i))

const contents=el('contents'),ledger=el('ledger');
const articleQ=(chapter,s)=>chapter.querySelector(s);
function expand(chapter,state){
 const btn=articleQ(chapter,'.unfold'), detail=articleQ(chapter,'.read');
 detail.hidden=!state;btn.setAttribute('aria-expanded',state);
 btn.querySelector('span').textContent=state?'Свернуть главу':'Читать главу';
 scheduleChapter()
}
function locationInside(id){
 let c=el(id);
 if(!c)return;
 if(c.closest('.read'))expand(c.closest('.chapter'),true);
 c.scrollIntoView({block:'start',behavior:'instant'})
}
function openLedger(ch){
 const cell=ch.querySelector('.study');
 if(cell){cell.panel();return}
 const name=ch.id;
 ledger.innerHTML='<div class="log-head"><h2 id="logtitle">'+ch.querySelector('.display').innerText.replace(/\n/g,' ')+'</h2><button class="dismiss" aria-label="Закрыть">×</button></div><div class="words"><p>'+notes[name]+'</p></div>';
 let fragment=ledger.querySelector('.words');
 artIndex[name].forEach(id=>{
  let table=el('series-'+id).cloneNode(true);table.removeAttribute('id');table.removeAttribute('data-series');fragment.append(table)
 });
 ledger.querySelector('button').onclick=()=>ledger.close();
 ledger.showModal();ledger.scrollTop=0
}
chapters.forEach((ch,n)=>{
 ch.querySelector('.unfold').onclick=()=>{
  const visible=ch.querySelector('.read').hidden;
  expand(ch,visible);
  if(visible){let top=ch.querySelector('.footline');top.scrollIntoView({block:'start',behavior:'instant'});ch.querySelector('.chapter-intro h2').tabIndex=-1;ch.querySelector('.chapter-intro h2').focus({preventScroll:true})}
 };
 ch.querySelector('.shut').onclick=()=>{expand(ch,false);ch.scrollIntoView({behavior:'instant',block:'start'});ch.querySelector('.unfold').focus({preventScroll:true})};
 ch.querySelector('.tab-data').onclick=()=>openLedger(ch)
});
for(const button of document.querySelectorAll('.menu'))button.onclick=()=>contents.showModal();
contents.querySelector('.dismiss').onclick=()=>contents.close();
contents.querySelectorAll('a').forEach(a=>a.onclick=()=>{contents.close();locationInside(a.hash.slice(1))});
[ledger,contents].forEach(p=>p.addEventListener('click',e=>{let b=p.getBoundingClientRect();if(e.target===p&&(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom))p.close()}));
const jumpClicks=()=>{if(location.hash==='#photos'){expand(el('kvartira'),true);locationInside('photos')}};
window.addEventListener('hashchange',jumpClicks);jumpClicks();
if(csv64){
const csvBlob=new Blob([Uint8Array.from(atob(csv64),c=>c.charCodeAt(0))],{type:'text/csv;charset=utf-8'});
const csvURL=URL.createObjectURL(csvBlob);
document.querySelectorAll('.download').forEach(a=>a.href=csvURL);
}
document.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey||!['ArrowLeft','ArrowRight'].includes(e.key)||document.querySelector('dialog[open]')||document.documentElement.classList.contains('art-open'))return;
 if(e.target.closest?.('.read,.strip,.source-list,input,select,textarea'))return;
 const y=innerHeight*.45;
 const ch=chapters.find(c=>{let b=c.querySelector('.aperture').getBoundingClientRect();return b.top<=y&&b.bottom>y});
 if(!ch)return;
 const thing=ch.querySelector('.study')||ch.querySelector('.work');
 e.preventDefault();thing.step(e.key==='ArrowRight'?1:-1)
});
document.querySelectorAll('.strip nav a').forEach(a=>a.addEventListener('click',()=>{if(a.hash===location.hash)locationInside(a.hash.slice(1))}));
const readAll=contents.querySelector('.readall');
const fullMode=()=>chapters.every(c=>!c.querySelector('.read').hidden);
const refreshAll=()=>{readAll.textContent=fullMode()?'Свернуть все главы':'Развернуть все главы'};
document.querySelectorAll('.menu').forEach(b=>b.onclick=()=>{refreshAll();contents.showModal()});
readAll.onclick=()=>{
 const full=!fullMode(), anchor=chapters[Math.max(0,active)];
 contents.close();chapters.forEach(c=>expand(c,full));refreshAll();
 anchor.scrollIntoView({block:'start',behavior:'instant'})
};
function sunShape(){
 let plate=document.querySelector('.linocut');
 const r=plate.getBoundingClientRect();
 const corr=(r.height/466)/(r.width/1200);
 const sun=plate.querySelector('circle[cx="835"]');
 if(sun&&corr>0)sun.setAttribute('transform','translate(835 0) scale('+corr+' 1) translate(-835 0)')
}
sunShape();window.addEventListener('resize',sunShape,{passive:true});
