"""Сборка восьми интерактивных разворотов с главами и архивом."""
from pathlib import Path
import base64, json, re


def render(orig, src, standalone=False):
    templates = dict(re.findall(r'<template id="([^"]+)">(.*?)</template>',
                               (src/'book-plates.html').read_text(), re.S))
    def read(p):
        if isinstance(p, Path):
            return p.read_text(encoding="utf-8")
        text = templates[p]
        if p.endswith('.css'):
            return text[len('<style>'):-len('</style>')]
        if p.endswith('.js'):
            return text[len('<script>'):-len('</script>')]
        return text
    def dump(t):return json.dumps(t,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    def asset(p):return 'data:image/'+str(p).split('.')[-1]+';base64,'+base64.b64encode(Path(p).read_bytes()).decode()
    def inline(t):return re.sub(r'@@([a-zA-Z0-9._-]+)@@',lambda m:asset(src/('loom-'+m.group(1))) if standalone else 'loom-'+m.group(1),t)
    def val(key):return json.loads(read(src/(key+'.json')))

    data={k['id']:k for k in val('data')}
    stories={k['id']:k for k in val('stories')}
    order=['uezdy','zemlya','eshelony','tsekh','volga','gorod','kvartira','tseny']
    labels=['Уезды','Земля','Эвакуация','Промышленность','Волга','Город','Жильё','Цены']
    M=json.JSONDecoder().raw_decode(orig.split('const items=')[1])[0]
    albums=json.JSONDecoder().raw_decode(orig.split(',albums=')[1])[0]
    short=['Урожай двух уездов','Поля Чувашии','Люди в эвакуации','Фабрики и заводы','Восемнадцать агрегатов','Век городов','Новые дома','Вес рубля']
    classes=['folk','farm','memory','mill','river','city','home','silver']
    def study(name):
     series = ('ryeCheb ryeTsiv oatsCheb oatsTsiv speltCheb speltTsiv rainCheb rainTsiv'
               if name=='keske' else 'level_infl level_food level_goods level_services')
     points = [data[k]['points'] for k in series.split()]
     dates = [p['period'] for p in points[0]]
     assert all([p['period'] for p in row]==dates for row in points)
     ids = dict.fromkeys(p['source'] for row in points for p in row)
     refs = {ref['id']:ref for ref in val('sources')}
     obj = dump(dict(dates=dates,v=[[p['value'] for p in row] for row in points],
                     sources=[refs[k] for k in ids]))
     css=(read('both.css')+read(name+'.css')+read(name+'-book.css')).replace(':root',':host').replace('body{',':host{')
     css=css.replace('body:has(dialog[open])','unneeded').replace('url(@@plain.png@@)','var(--linen)')
     html='<style>'+css+'</style><main>'+read(name+'.html')+'</main><dialog id="paper" aria-labelledby="dt"></dialog>'
     js=read('both.js')
     js=js[:js.index('let slide=')]+'''
     function showPanel(){
     dialog.innerHTML=head(panelTitle)+'<div class="content">'+tableContent()+'</div>';
     $('.close').onclick=()=>dialog.close();dialog.showModal();dialog.scrollTop=0;document.documentElement.classList.add('art-open')
     }
     dialog.onclose=()=>document.documentElement.classList.remove('art-open');
     dialog.onclick=e=>{if(e.target===dialog){let b=dialog.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)dialog.close()}};
     $$('.steer .arrow').forEach(b=>{b.innerHTML=arrow;b.onclick=()=>shift(b.classList.contains('next')?1:-1)});
     '''+read(name+'.js')+'\ninit();host.step=shift;host.panel=showPanel;'
     js=js.replace('document.querySelector','root.querySelector').replace('document.getElementById','root.getElementById')
     return '((host)=>{const root=host.attachShadow({mode:"open"});root.innerHTML='+dump(inline(html))+'; const book='+obj+';'+js+'\n})(document.querySelector("#'+('uezdy' if name=='keske' else 'tseny')+' .study"));'
    head=orig.split('<header class="masthead"')[0].replace('</style>',inline(read(src/'book-plates.css'))+'</style>',1)
    head=head.replace('.chapter>.spread','.read>.spread')
    head=head.replace('<body>','<body id="top">')
    nav=''.join('<a href="#'+key+'">'+lab+'</a>'for key,lab in zip(order,labels))
    bar='''<h1 class="sr-only">Чувашия экономическая. Статистическая книга, 1870–2026</h1>
    <div class="strip"><div class="wrap rail">
    <a class="signature" href="#top"><svg viewBox="39 -6 81 101"><use href="#orn-cover"/></svg><span>Чувашия<i>экономическая</i></span></a>
    <nav aria-label="Главы">'''+nav+'''</nav><div class="toolset">
    <button type="button" class="open-directory" aria-haspopup="dialog"><svg viewBox="0 0 24 24"><circle cx="10" cy="10" r="6.5"/><path d="m15 15 6 6"/></svg>Данные</button>
    <button type="button" class="menu" aria-haspopup="dialog" aria-label="Оглавление"><svg viewBox="0 0 24 24"><path d="M2 5h20M2 12h20M2 19h20"/></svg><span>Главы</span></button></div></div></div><main class="edition">'''
    contents='<dialog id="contents" aria-labelledby="contents-h"><div class="contents-top"><h2 id="contents-h">Оглавление</h2><button class="dismiss" aria-label="Закрыть">×</button></div><div class="amounts">1870–2026 · '+str(len(data))+' показателей · '+f'{sum(len(b["points"])for b in data.values()):,}'.replace(',',' ')+' наблюдений</div>'
    full=head+bar
    for idx,sid in enumerate(order):
     story=stories[sid];n=idx+1;number=str(n).zfill(2);ns=order[n] if n<8 else 'references'
     seg=orig.split('<section class="chapter" id="'+sid+'">',1)[1]
     if n<8:seg=seg.split('<div class="chapter-divider',1)[0]
     else:seg=seg.split('<section class="source-list"',1)[0]
     assert seg.rstrip().endswith('</section>')
     seg=seg.rstrip()[:-10]
     contents+='<a href="#'+sid+'"><b>'+number+'</b><span>'+story['title']+'</span><small>'+story['period']+'</small></a>'
     artbody='<div class="study"></div>' if n in [1,8] else read(sid+'.html')
     gallery='<button class="open-art" data-context="'+sid+'" '+ ('data-exhibit="rainTable"' if n==1 else '')+'><svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="1"/><circle cx="9" cy="10" r="1.8"/><path d="M3 19l5-4 3 2 5-6 5 5"/></svg>Архив <span>'+str(len(albums[sid]))+'</span></button>'
     full+=f'''<section class="chapter {classes[idx]}" id="{sid}" aria-label="{story["title"]}">
     <div class="aperture">
     <div class="work">{artbody}</div>
     <div class="footline"><span class="idtext"><b>{number}</b><span>{story["period"] if sid!="kvartira" else "1970–2026"}</span></span>
     <button class="unfold" aria-expanded="false" aria-controls="read-{sid}"><span>Читать главу</span> <svg viewBox="0 0 18 18"><path d="M2 9h14M9 2v14"/></svg></button>
     {gallery}
     <button class="tab-data" aria-haspopup="dialog">Таблица</button>
     <a href="#{ns}" aria-label="Далее" class="down"><svg viewBox="0 0 24 24"><path d="M12 2v19M4 13l8 8 8-8"/></svg></a></div>
     </div>
     <div class="hemline"></div>
     <div class="read wrap" id="read-{sid}" hidden>'''+seg+f'''<div class="closing"><button class="shut">Свернуть главу ↑</button><a href="#{ns}">Далее · {labels[n] if n<8 else "Источники"} ↓</a></div></div></section>'''
    contents+='<a href="#references"><b>↗</b><span>Источники и данные</span><small>'+str(len(val('sources'))) +' источников</small></a></dialog>'
    end='<div class="wrap"><section class="source-list"'+orig.split('<section class="source-list"',1)[1].split('<script>const items=')[0]
    end=end.replace('<a href="https://github.com/SherVonemes/long-story-short">Проект на GitHub ↗</a>','<button class="menu">Оглавление ↑</button>')
    contents=contents.replace('</dialog>','<button class="readall">Развернуть все главы</button></dialog>')
    full+=end+contents+'<dialog id="ledger" aria-labelledby="logtitle"></dialog>'
    if standalone:full=full.replace('href="data.csv" download','href="#" download="chuvashia.csv"')
    assetkey={x['local']:k for k,x in M.items() if x.get('local')}
    full=re.sub('src="(assets/photos/[^"]+)"',lambda m:'data-file="'+assetkey[m.group(1)]+'"',full)
    for k,x in M.items():
     if standalone and x.get('local'): x['local']=asset(src/x['local'])
    raw=orig.split('<script>const items=')[1].split(',timeline=')[1].split(';')[0]
    full+='<script>const items='+dump(M)+',albums='+dump(albums)+',timeline='+raw+';\n'
    full+='document.querySelectorAll("img[data-file]").forEach(im=>im.src=items[im.dataset.file].local);\n'
    context=read(src/'book-context.js').replace("const {figure} = target;","const {figure} = target;\n  expand(figure.closest('.chapter'),true);").replace('  (onFilm ?',"""  if(onFilm)expand(el('kvartira'),true);
      (onFilm ?""")
    full+=context+'\n'
    full+='const figuresData='+dump({k:data[k]for k in 'sown cereals fodder arrival evacPeople machineWorkers forestWorkers light foodWorks unitsTotal units urban rural share shareRu housing flats'.split()})+';\n'
    csv64=base64.b64encode((src/'data.csv').read_bytes()).decode() if standalone else ''
    full+="const csv64='"+csv64+"';\n"
    full+=study('keske')+'\n'+study('hushpu')+'\n'
    full+=read(src/'book-plates.js')+'\n</script></body></html>'
    assert not standalone or 'assets/photos/' not in full
    assert not re.search(r'@@[a-zA-Z0-9._-]+@@',full)
    assert full.count('class="table-series"')==len(data)
    print('Size',len(full),'charts',len(data),'photographs',len(assetkey),'media',len(M),'chapters',len(order))
    return full.replace('1980–2026','1970–2026')
