from pathlib import Path
import argparse,base64,datetime,html,json,math,re
from PIL import Image
from io import BytesIO
R=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description='Собрать статистическую книгу для публикации или автономного чтения.')
parser.add_argument('--standalone',type=Path,metavar='HTML',help='Встроить иллюстрации и записать отдельный HTML')
standalone=parser.parse_args().standalone
def j(name):return json.loads((R/(name+'.json')).read_text())
def e(x):return html.escape(str(x),quote=True)
def n(v):return f'{v:,}'.replace(',',' ').replace('.',',')
metrics={x['id']:x for x in j('data')};sources={x['id']:x for x in j('sources')};media=j('media');stories={x['id']:x for x in j('stories')}
def stamp(t):
 if '–' in t:return sum(map(int,t.split('–')))/2
 if len(t)==4:return int(t)
 d=datetime.date.fromisoformat(t if len(t)>7 else t+'-01');return d.year+(d.timetuple().tm_yday-1)/365.25
def period_text(period):
 if re.fullmatch(r'\d{4}-\d{2}',period):
  year,month=period.split('-')
  return 'янв фев мар апр май июн июл авг сен окт ноя дек'.split()[int(month)-1]+' '+year
 if re.fullmatch(r'\d{4}-\d{2}-\d{2}',period):
  day=datetime.date.fromisoformat(period)
  return f'{day.day} '+ 'янв фев мар апр май июн июл авг сен окт ноя дек'.split()[day.month-1]+f' {day.year}'
 return period


def source_link(key,label):
 return f'<a href="{e(sources[key]["url"])}" target="_blank" rel="noopener">{e(label)} ↗</a>'


def source_table(key):
 m=metrics[key]
 ids=list(dict.fromkeys(point['source'] for point in m['points']))
 numbers={src:i for i,src in enumerate(ids,1)}
 mixed=len(ids)>1
 links=[]
 for src in ids:
  title=sources[src]['title']
  links.append(source_link(src,f'{numbers[src]}. {title}' if mixed else title))
 rows=[]
 for pt in m['points']:
  date=' '.join(filter(None,[period_text(pt['period']),pt.get('label','')]))
  ref=f'<td>{numbers[pt["source"]]}</td>' if mixed else ''
  rows.append(f'<tr><td>{e(date)}</td><td>{n(pt["value"])}</td>{ref}</tr>')
 head='<th scope="col">№ источника</th>' if mixed else ''
 return (f'<section class="table-series" data-series="{key}"><h4>{e(m["title"])}</h4>'
         f'<p>{e(m["territory"])}. {e(m["method"])}</p><div class="figure-sources">{"".join(links)}</div>'
         f'<div class="scroll-table"><table><thead><tr><th scope="col">Период и категория</th><th scope="col">{e(m["unit"])}</th>{head}</tr>'
         f'</thead><tbody>{"".join(rows)}</tbody></table></div></section>')

def time_figure(keys,title,names,unit,territory,difference=False):
 series=[metrics[k] for k in keys]
 periods=[pt['period'] for pt in series[0]['points']]
 assert all([pt['period'] for pt in m['points']]==periods for m in series), keys
 assert len({m['unit'] for m in series})==1
 xs=[stamp(t) for t in periods]
 assert all(a<b for a,b in zip(xs,xs[1:])),keys
 values=[pt['value'] for m in series for pt in m['points']]
 base=100 if keys[0] in ('real','ipi','ipiAnnual') else 0
 low,high=min(base,*values),max(base,*values)
 magnitude=10**math.floor(math.log10((high-low or 1)/3))
 step=next(k*magnitude for k in [1,2,2.5,5,10] if k*magnitude>=(high-low)/4)
 ymin=math.floor(low/step)*step
 ymax=max(ymin+step,math.ceil(high/step)*step)
 x=[round(44+(t-xs[0])/(xs[-1]-xs[0])*422,2) for t in xs]
 def ordinate(v):return round(146-128*(v-ymin)/(ymax-ymin),2)
 axes=[]
 for i in range(round((ymax-ymin)/step)+1):
  value=round(ymin+i*step,6);y=ordinate(value)
  number=int(value) if value==int(value) else value
  axes.append(f'<path class="grid" d="M44 {y}H466"/><text x="37" y="{y+4}" text-anchor="end">{n(number)}</text>')
 if ymin<base<ymax:axes.append(f'<path class="baseline" d="M44 {ordinate(base)}H466"/>')
 tick_ids=[0,len(xs)-1]
 if len(xs)>3 and '–' not in periods[0]:
  middle=(xs[0]+xs[-1])/2
  tick_ids.insert(1,min(range(len(xs)),key=lambda i:abs(xs[i]-middle)))
 for i in tick_ids:
  anchor='start' if i==0 else 'end' if i==len(xs)-1 else 'middle'
  axes.append(f'<text x="{x[i]}" y="171" text-anchor="{anchor}">{e(period_text(periods[i]))}</text>')
 marks=[];notes=set();coordinates=[]
 for j,m in enumerate(series):
  points=m['points']
  ys=[ordinate(pt['value']) for pt in points];coordinates.append(ys)
  for i in range(1,len(points)):
   date=periods[i];prev=periods[i-1]
   monthly=re.fullmatch(r'\d{4}-\d{2}(-01)?',date) and re.fullmatch(r'\d{4}-\d{2}(-01)?',prev)
   gap=monthly and (xs[i]-xs[i-1]>.13)
   change=date in m.get('breakBefore',[])
   est=points[i].get('label','').startswith('Оценка')
   if gap:notes.add('Пунктир соединяет месяцы, между которыми нет наблюдений.')
   if change:notes.add('Пунктир между 1939 и 1959 годами обозначает переход от наличного населения к постоянному.')
   if est:notes.add('Полая точка и пунктир обозначают предварительную оценку за '+date+' год.')
   dashed=' dash' if gap or change or est else ''
   marks.append(f'<path class="pen s{j}{dashed}" d="M{x[i-1]} {ys[i-1]}L{x[i]} {ys[i]}"/>')
  for i,pt in enumerate(points):
   if len(points)>20 and i not in (0,len(points)-1):continue
   if j==2:
    marks.append(f'<path class="dot s{j}" d="M{x[i]} {ys[i]-3.4}l3.4 3.4-3.4 3.4-3.4-3.4Z"/>')
   elif j==1:
    marks.append(f'<rect class="dot s{j}" x="{x[i]-2.4}" y="{ys[i]-2.4}" width="4.8" height="4.8"/>')
   else:
    style=' estimate-dot' if pt.get('label','').startswith('Оценка') else ''
    marks.append(f'<circle class="dot s{j}{style}" cx="{x[i]}" cy="{ys[i]}" r="2.7"/>')
 dates=[period_text(t) for t in periods]
 suffix='%' if unit.startswith('%') else ''
 display=[[n(pt['value'])+suffix for pt in m['points']] for m in series]
 payload=dict(dates=dates,x=x,ys=coordinates,values=display)
 if difference:
  payload['gap']=[n(round(a['value']-b['value'],2)) for a,b in zip(series[0]['points'],series[1]['points'])]
 guide=f'<path class="cursor" d="M{x[-1]} 10V146"/>'
 legend=''.join(f'<span class="legend-item s{j}"><i></i>{e(name)} <b data-reading>{val[-1]}</b></span>' for j,(name,val) in enumerate(zip(names,display)))
 if difference:legend+=f'<span class="difference">Разница <b data-gap>{payload["gap"][-1]}</b> п. п.</span>'
 selected=f'<output class="read-date">{e(dates[-1])}</output>'
 selection=(f'<div class="reading">{selected}<div class="legend">{legend}</div></div>')
 controls=(f'<label class="period-control" hidden><span>Выбрать период</span><input type="range" min="0" max="{len(x)-1}" value="{len(x)-1}" '
           f'aria-label="Период графика «{e(title)}»" aria-valuetext="{e(dates[-1])}"></label>')
 note=''.join(f'<p class="chart-note">{e(v)}</p>' for v in sorted(notes))
 return (f'<figure class="time-chart" data-chart="{e(json.dumps(payload,ensure_ascii=False,separators=(",",":")))}">'
         f'<h3>{e(title)}</h3><div class="unit">{e(unit)} · {e(territory)} · {e(dates[0])} — {e(dates[-1])}</div>'
         f'{selection}<svg class="time-plot" viewBox="0 0 490 182" role="img" aria-label="{e(title)}">{"".join(axes+marks)}{guide}</svg>'
         f'{controls}{note}<details><summary>Значения и методика</summary>{"".join(map(source_table,keys))}</details></figure>')

def fig(key):
 m=metrics[key];points=m['points']
 if m['kind']=='time' and len(points)>1:
  return time_figure([key],m['title'],['Значение'],m['unit'],m['territory'])
 if m['kind']=='categories':
  maxi=max(t['value'] for t in points)
  shown=points[:7] if key=='sectors' else points
  bars=''.join(f'<div class="bar"><span>{e(t["label"])}</span><span class="track"><i style="width:{t["value"]/maxi*100:.3f}%"></i></span><b>{n(t["value"])}</b></div>' for t in shown)
  graphic=f'<div class="bars">{bars}</div>'
 else:graphic=f'<p class="big">{n(points[0]["value"])}</p>'
 return (f'<figure><h3>{e(m["title"])}</h3><div class="unit">{e(m["unit"])} · {e(m["territory"])} · {e(period_text(points[0]["period"]))}</div>'
         f'{graphic}<details><summary>Значения и методика</summary>{source_table(key)}</details></figure>')


def ornament(motif, style, viewbox):
 return (f'<svg class="{style}" viewBox="{viewbox}" aria-hidden="true" focusable="false">'
         f'<use href="#orn-{motif}"></use></svg>')

def chapter_divider(motif):
 tip=(f'<svg class="divider-tip" viewBox="0 0 56 44" preserveAspectRatio="none" focusable="false">'
      f'<use href="#orn-tip-{motif}"></use></svg>')
 return (f'<div class="chapter-divider divider-{motif}" aria-hidden="true">{tip}'
         f'<svg class="divider-run" focusable="false"><rect width="100%" height="44" '
         f'fill="url(#orn-divider-{motif})"/></svg>{tip}</div>')


def chapter_opening(st, title):
 sid=st['id']
 viewbox={'kvartira':'21 7 430 451','tseny':'25 6 104 96','eshelony':'11 10 130 84',
          'gorod':'13 8 123 90','uezdy':'21 0 110 110'}.get(sid,'7 4 136 100')
 return (f'<section class="chapter" id="{sid}"><div class="chapter-intro">'
         f'<div class="chaphead"><span class="ey">{e(st["period"])} · {e(st["era"])}</span>'
         f'<button class="ctx" data-context="{sid}"><span class="plus" aria-hidden="true">+</span>Контекст эпохи</button></div>'
         f'<h2>{e(title)}</h2><p class="lead">{e(st["lead"])}</p>'
         +ornament(sid,'chapter-sign',viewbox)+'</div>')

albums={
 'uezdy':['kazanmap','river','rittich','simbmap','people','plan'],
 'zemlya':['village','oct29','dec29','fair84','institute','landAtlas','school','map28','hops'],
 'eshelony':['evacSheet','shumerlyaAid','warHospitals','hospital3061','order','press'],
 'tsekh':['tractor','sewing','admin66','workersSheet','cottonMill','chemicalPhoto','factoryAlbum','bulldozer','cottonSale'],
 'volga':['quay60','shore','bay87','dam','control','waterLevels','lowWater'],
 'gorod':['house','town83','street87','firstBuilders','city','cityplan'],
 'kvartira':['crossing','alatyr94','sheetpreview','aerial','bay','quarterPlan','mono'],
 'tseny':['chuvashCoin','relayShop','portPhoto','riverPort','transport','streetbus','tractorToday','profile','regionEstimate'],
}

comparisons={
 'workers':(['machineWorkers','forestWorkers'],'Кем работали на предприятиях Чувашии',['Машиностроение и металлообработка','Лесной комплекс'],'% промышленных рабочих','Чувашская АССР'),
 'settlements':(['urban','rural'],'Сколько людей жило в городе и селе',['Город','Село'],'тыс. человек','В границах ряда Чувашстата'),
 'vital':(['births','deaths'],'Рождения и смерти за год',['Рождения','Смерти'],'на 1 000 жителей','Чувашия'),
 'unemployment':(['unempCh','unempRu'],'Безработица в годы перехода к рынку',['Чувашия','Россия'],'% рабочей силы','По методологии МОТ'),
 'sentiment':(['optim','life'],'Как жители оценивали свою жизнь',['Оптимизм','Удовлетворённость жизнью'],'индекс','Чувашия'),
 'prices':(['infl','inflRF'],'Годовая инфляция',['Чувашия','Россия'],'% к тому же месяцу годом ранее','Потребительские цены',True),
 'basket':(['food','goods','services'],'Какие покупки дорожали быстрее',['Продовольствие','Непродовольственные товары','Услуги'],'% за год','Чувашия')
}

def render_spread(sid,block):
 key=block['chart']
 links=[]
 for item,caption in block['items']:
  assert item in albums[sid]
  links.append(f'<button type="button" class="exhibit-link" data-context="{sid}" data-exhibit="{e(item)}"><span aria-hidden="true">⊞</span>{e(caption)}</button>')
 refs=' · '.join(source_link(k,sources[k].get('short',sources[k]['title'])) for k in block['refs'])
 body=(f'<div class="margin-copy"><h3>{e(block["title"])}</h3><p>{e(block["body"])}</p>{"".join(links)}'
       +(f'<div class="passage-sources">{refs}</div>' if refs else '')+'</div>')
 if key is None:return '<div class="text-break">'+body+'</div>'
 graphic=time_figure(*comparisons[key]) if key in comparisons else fig(key)
 composition={'settlements':' panorama','unitsTotal':' panorama','workers':' reverse',
              'unemployment':' reverse','evacPeople':' register'}.get(key,'')
 return f'<div class="spread{composition}"><div class="spread-figure">{graphic}</div>{body}</div>'

def fold(label,keys):
 return (f'<details class="more"><summary>{e(label)} <small>{len(keys)}</small></summary>'
         f'<div class="plots">{"".join(map(fig,keys))}</div></details>')

def cover_weave():
 shares={pt['period']:pt['value'] for pt in metrics['share']['points']}
 blocks=[]
 for year in ['1926','2021']:
  rate=shares[year];lozenges=[]
  for i in range(100):
   x=4+(i%20)*8;y=4+(i//20)*8
   fill='var(--thread-lit)' if i<round(rate) else 'var(--thread-idle)'
   lozenges.append(f'<path fill="{fill}" d="M{x} {y-3.1}l3.1 3.1-3.1 3.1-3.1-3.1Z"/>')
  blocks.append(f'<div class="sample"><div><span>{year}</span><b>{n(rate)}%</b></div><svg viewBox="0 0 160 40" aria-hidden="true">{"".join(lozenges)}</svg></div>')
 return ('<a class="frontispiece" href="#gorod"><span class="front-title">Доля городского населения <span aria-hidden="true">↗</span></span>'
         f'<div class="samples">{"".join(blocks)}</div><small>Один ромб ≈ 1% жителей</small></a>')

order=['uezdy','zemlya','eshelony','tsekh','volga','gorod','kvartira','tseny']
short=['Уезды','Земля','Эвакуация','Промышленность','Волга','Город','Работа и жильё','Цены']

css='''
:root{--ink:#28363c;--red:#963c31;--muted:#535b59;--line:#c7c3b9;--paper:#fcfaf5;--white:#fffefa;--book-sans:"Source Sans 3 Variable","Helvetica Neue",Arial,sans-serif;--book-serif:"PT Serif",Georgia,serif}*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:82px}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.53 var(--book-sans)}.wrap{max-width:1220px;margin:auto;padding:0 clamp(19px,4vw,70px)}header{border-bottom:1px solid var(--ink)}.brand{font-weight:bold;font-size:23px;letter-spacing:-.06em}.mast{display:flex;align-items:center;justify-content:space-between;min-height:64px}.mast a{font-size:15px}a{color:inherit;text-underline-offset:.2em}.strip{position:sticky;top:0;z-index:2;background:var(--paper);border-block:1px solid var(--ink)}nav{display:flex;gap:26px;overflow:auto;align-items:center;height:48px;white-space:nowrap;scrollbar-width:thin}nav a{text-decoration:none;font-size:14px}nav a:hover,a:hover,summary:hover{color:var(--red)}h1,h2,h3,p,figure{margin:0}h1{font:660 clamp(46px,7vw,100px)/.96 var(--book-sans);letter-spacing:-.045em;margin:19px 0 24px}h1 em{font:italic .89em/1.05 var(--book-serif);letter-spacing:-.045em}.intro{padding-block:52px 38px}.intro p{max-width:740px;font:clamp(19px,1.8vw,25px)/1.48 var(--book-serif)}.ey,.unit{font-size:13px;color:var(--muted)}.ey{color:var(--red);font-weight:bold;letter-spacing:.13em;text-transform:uppercase}.chapter{padding:58px 0 52px;border-bottom:1px solid var(--ink)}.chaphead{display:flex;align-items:center;justify-content:space-between;gap:15px}h2{max-width:1030px;font:400 clamp(36px,4.9vw,67px)/1.07 var(--book-serif);letter-spacing:-.035em;margin:17px 0 14px}.lead{max-width:820px;font:clamp(18px,1.75vw,23px)/1.5 var(--book-serif)}.ctx,.ctrl{display:inline-flex;align-items:center;gap:7px;border:0;background:transparent;color:var(--ink);font:inherit;cursor:pointer}.ctx{font-size:14px;white-space:nowrap}.plus{display:inline-grid;place-items:center;border:1px solid currentColor;width:23px;height:23px;border-radius:50%;font-size:19px;line-height:1}.ctx:hover,.ctrl:hover{color:var(--red)}.plots{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:35px;row-gap:36px;margin-top:30px}.plots>figure{border-top:2px solid var(--ink);padding-top:12px}.plots>figure:only-child{grid-column:1/-1}.plots>figure:first-child:nth-last-child(3){grid-column:1/-1}.plots>figure:first-child:nth-last-child(3)>svg{max-height:300px}h3{font-weight:620;font-size:clamp(22px,2.15vw,30px);letter-spacing:-.018em;line-height:1.15}.unit{margin:5px 0 13px}.bars{margin:17px 0}.bar{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1.2fr) auto;gap:10px;align-items:center;border-top:1px solid var(--line);padding:8px 0;font-size:14px}.track{height:11px}.track i{display:block;height:100%;background:var(--red)}svg{display:block;width:100%;max-height:260px}svg text{font:13px var(--book-sans);fill:var(--muted)}.grid{fill:none;stroke:var(--line);stroke-width:1}.series{fill:none;stroke:var(--red);stroke-width:3}figure svg circle{fill:var(--red)}.big{font-size:48px;font-weight:bold;color:var(--red)}summary{cursor:pointer;padding:9px 0;font-size:14px}.more{border-bottom:1px solid var(--line);padding:9px 0;margin:20px 0 0}.more>summary{font-size:18px;font-weight:bold}.note{font:clamp(18px,1.6vw,21px)/1.6 var(--book-serif);max-width:790px;margin-top:26px}.source-list{padding-block:40px 70px}.source-list li{margin:12px 0}.source-list small{display:block;color:var(--muted)}details p{font-size:14px;line-height:1.5;margin:6px 0 12px}table{width:100%;border-collapse:collapse;font-size:14px}td,th{border-top:1px solid var(--line);padding:5px;text-align:left}dialog{border:1px solid var(--ink);background:var(--white);color:var(--ink);padding:0;width:min(90vw,1020px);max-height:89vh}dialog::backdrop{background:#14201cc2}.dtop,.dfoot{display:flex;justify-content:space-between;align-items:center;padding:12px 20px;gap:12px}.dtop{border-bottom:1px solid var(--line)}.dfoot{border-top:1px solid var(--line)}.item{display:grid;grid-template-columns:1.55fr 1fr;gap:22px;padding:22px}.item img{max-height:55vh;width:100%;height:auto;object-fit:contain;align-self:center}.item div{align-self:center}.item h3{font:28px/1.1 var(--book-serif);margin:12px 0}.item p{font-size:14px;margin:12px 0}.credit{color:var(--muted)}.ctrl:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--red)}@media(max-width:680px){.intro{padding-block:32px}.chapter{padding-block:36px}.plots,.item{grid-template-columns:1fr}.plots{gap:20px}.item img{max-height:36vh}.chaphead{align-items:flex-start}.ctx{white-space:normal;text-align:left}.brand{font-size:19px}.mast a{font-size:13px}dialog{width:95vw}.dtop,.dfoot,.item{padding:12px 14px}.item{gap:8px}.item h3{font-size:23px}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
'''
css=(R/'book-fonts.css').read_text()+css+(R/'book-details.css').read_text()
sprite=(R/'book-ornaments.svg').read_text()
cover=ornament('cover','cover-sign','39 -6 81 101')
chunks=['<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Чувашия экономическая · Long story short</title><meta name="description" content="Экономическая история Чувашии с 1870 по 2026 год в графиках, переписях и архивных документах."><style>'+css+'</style><body>'+sprite,
 '<header class="masthead"><div class="wrap mast"><a class="brand" href="#top">'+cover+'<span>Long story short.</span></a><a href="#references">Источники ↓</a></div></header>',
 '<main id="top"><div class="jacket"><div class="book-cover wrap"><div class="cover-text"><p class="ey">Статистическая книга · 1870–2026</p><h1>Чувашия<br><em>экономическая</em></h1><p class="cover-lead">От уездной переписи до сегодняшних цен. Восемь глав о том, где жили люди, что выращивали и производили и как менялась работа в республике.</p></div>'+cover_weave()+'</div></div>',
 '<div class="strip"><nav class="wrap" aria-label="Главы">']
for sid,label in zip(order,short):chunks.append(f'<a href="#{sid}">{label}</a>')
chunks.append('</nav></div><div class="wrap">')
chapter_bands={'zemlya':'diamonds','eshelony':'steps','tsekh':'coins','volga':'diamonds','gorod':'steps','kvartira':'diamonds','tseny':'coins'}
used_charts=[]
for sid in order:
 st=stories[sid]
 if sid in chapter_bands:chunks.append(chapter_divider(chapter_bands[sid]))
 chunks.append(chapter_opening(st,st['title']))
 if sid=='tseny':
  chunks.append('<p class="asof">Срез данных на 7 декабря 2026 года · <a href="https://shervonemes.github.io/long-story-short/data.csv" download>Скачать все данные в CSV ↓</a></p>')
 # Keep related series together in print-like facing columns on wide screens.
 for block in st['spreads']:
  key=block['chart']
  if key in ('grain','prices'):chunks.append('<div class="facing-plots">')
  chunks.append(render_spread(sid,block))
  if key in ('potato','basket'):chunks.append('</div>')
  if key:used_charts.extend(comparisons[key][0] if key in comparisons else [key])
 for label,keys in st.get('extraGroups',[(st['extraLabel'],st['extraCharts'])]):
  if keys:chunks.append(fold(label,keys))
  used_charts.extend(keys)
 chunks.append('</section>')
assert sorted(used_charts)==sorted(metrics),set(metrics).symmetric_difference(used_charts)
chunks.append('<section class="source-list" id="references"><h2>Источники</h2><div class="shelves">')
recent=set(stories['tseny']['sources'])-{'riverPort'}
historical=set(['rit','kazan','simb','sov','pop','pop21','housing','mono','hops','border','museum','water','sevenYear','warLabour','warFinance','farmWomen','imperialLand','countyTrade'])
for label,ids in [('Переписи, статистические сборники и исследования',historical),
                  ('Архивы, местная пресса и история предприятий',set(sources)-historical-recent),
                  ('Современная экономика и цены',recent)]:
 records=sorted((sources[k] for k in ids),key=lambda s:s['year'] or 9999)
 chunks.append(f'<details class="source-shelf"><summary><span>{e(label)}</span><small>{len(records)}</small></summary><ol>')
 for s in records:
  credit=' · '.join(filter(None,[str(s['year'] or ''),s['author']]))
  chunks.append(f'<li>{source_link(s["id"],s["title"])}<small>{e(credit)}</small></li>')
 chunks.append('</ol></details>')
chunks.append("""</div></section></div></main>
<dialog id="context" aria-labelledby="modal-heading" aria-describedby="context-chapter">
 <div class="folio">
  <header class="folio-head">
   <div><b id="modal-heading">Контекст эпохи</b><span id="context-chapter"></span></div>
   <button id="close-context" type="button" aria-label="Закрыть контекст">×</button>
  </header>
  <div class="folio-work">
   <aside id="album-index" aria-label="Материалы главы"><h3>Материалы главы</h3><ol id="album-list"></ol></aside>
   <article id="folio-body" aria-labelledby="caption">
    <div class="record-head"><div class="record-meta"><span id="kind"></span><span id="item-date"></span></div>
     <h3 id="caption" tabindex="-1"></h3><svg class="document-sign" aria-hidden="true"><use></use></svg></div>
    <div id="visual"><div class="plate" id="plate"><img id="photo" alt=""></div>
     <button id="zoom" type="button" aria-pressed="false">Увеличить</button>
     <p id="image-failure" hidden>Иллюстрация доступна по ссылке на оригинал.</p></div>
    <div class="record-notes"><p id="annotation"></p><p id="credit"></p>
     <div class="folio-sources"><a id="original" target="_blank" rel="noopener">Открыть оригинал ↗</a><a id="rights" target="_blank" rel="noopener"></a></div>
    </div>
   </article>
  </div>
  <footer class="folio-foot">
   <button id="index-toggle" type="button" aria-expanded="false" aria-controls="album-index">Все материалы</button>
   <span id="counter" aria-live="polite"></span>
   <div class="folio-nav"><button id="prev" type="button" aria-label="Предыдущий материал">←</button><button id="next" type="button" aria-label="Следующий материал">→</button></div>
  </footer>
 </div>
</dialog>""")
# Select period evidence. Modern photographs illustrating locations are explicitly dated.
for keys in albums.values():
 for key in keys:
  if key in media:continue
  s=sources[key]
  media[key]=dict(title=s.get('cardTitle',s['title']),date=s.get('cardDate') or str(s['year'] or ''),
                  kind=s['type'],author=s['author'],source=s['url'],licenseUrl='',license='',
                  local='',description=s['note'])
used={k for keys in albums.values() for k in keys};items={}
for k in sorted(used):
 m=dict(media[k])
 if standalone and m['local']:
  im=Image.open(R/m['local']);im.thumbnail((1500,1250));b=BytesIO();im.save(b,'WEBP',quality=78);m['local']='data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
 items[k]=m
chunks.extend(['<script>const items=',json.dumps(items,ensure_ascii=False),',albums=',json.dumps(albums),';\n',(R/'book-context.js').read_text(),'</script></body></html>'])
output=standalone or R/'index.html'
page=''.join(chunks)
if not standalone:
 page=page.replace('href="https://shervonemes.github.io/long-story-short/data.csv" download','href="data.csv" download')
output.write_text(page,encoding='utf-8')
