from pathlib import Path
import base64,datetime,html,json,math,re
from PIL import Image
from io import BytesIO
R=Path(__file__).resolve().parent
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
 return period


def source_link(key,label):
 return f'<a href="{e(sources[key]["url"])}" target="_blank" rel="noopener">{e(label)} ↗</a>'


def plot_line(m):
 points=m['points']
 xs=[stamp(p['period']) for p in points]
 values=[p['value'] for p in points]
 low=min(0,min(values));high=max(0,max(values))
 if m['id'] in ('real','ipi','ipiAnnual'):
  low=math.floor(min(100,min(values))/5)*5
  high=math.ceil(max(100,max(values))/5)*5
 x=lambda i:58+(xs[i]-xs[0])/(xs[-1]-xs[0])*440
 y=lambda v:150-(v-low)/(high-low or 1)*123
 tags=[f'<svg role="img" aria-label="{e(m["title"])}" viewBox="0 0 535 190">']
 guides=[low,(low+high)/2,high]
 baseline=100 if m['id'] in ('real','ipi','ipiAnnual') else 0
 if low<baseline<high and all(abs(v-baseline)>(high-low)/10 for v in guides):
  guides.append(baseline)
 for v in guides:
  cls='zero-line' if v==baseline else 'grid'
  tags.append(f'<path class="{cls}" d="M58 {y(v):.2f}H498"/><text x="50" y="{y(v)+4:.2f}" text-anchor="end">{n(round(v,2))}</text>')
 monthly=all(re.fullmatch(r'\d{4}-\d{2}',p['period']) for p in points)
 statuses=set()
 for i,p in enumerate(points):
  label=p['period'];estimated=p.get('label','').startswith('Оценка')
  if i:
   missing=monthly and (xs[i]-xs[i-1])>.13
   change=label in m.get('breakBefore',[])
   if estimated:statuses.add('estimate')
   if missing:statuses.add('missing')
   if change:statuses.add('change')
   dashed=estimated or missing or change
   cls='bridge' if dashed else 'series'
   tags.append(f'<path class="{cls}" d="M{x(i-1):.2f} {y(values[i-1]):.2f} L{x(i):.2f} {y(values[i]):.2f}"/>')
  styles=' style="fill:var(--paper);stroke:var(--red);stroke-width:2"' if estimated else ''
  radius=4 if estimated else (1.7 if len(points)>35 else 3.3)
  tags.append(f'<circle cx="{x(i):.2f}" cy="{y(values[i]):.2f}" r="{radius}"{styles}><title>{e(label)} · {n(p["value"])} {e(m["unit"])} {e(p.get("label",""))}</title></circle>')
 indices=[0,len(points)-1]
 if len(points)>14:
  indices.extend([round((len(points)-1)/3),round(2*(len(points)-1)/3)])
 for j in sorted(set(indices)):
  anchor='start' if j==0 else 'end' if j==len(points)-1 else 'middle'
  tags.append(f'<text x="{x(j):.2f}" y="178" text-anchor="{anchor}">{e(period_text(points[j]["period"]))}</text>')
 tags.append('</svg>')
 if 'estimate' in statuses:tags.append('<p class="chart-note">○ 2025 · предварительная оценка</p>')
 if 'missing' in statuses:tags.append('<p class="chart-note">Пунктир соединяет наблюдения через пропущенные месяцы.</p>')
 if 'change' in statuses:tags.append('<p class="chart-note">Пунктир обозначает смену методики или границ ряда.</p>')
 return ''.join(tags)


def fig(key):
 m=metrics[key];p=m['points']
 if m['kind']=='categories':
  maxi=max(t['value'] for t in p)
  shown=p[:7] if key=='sectors' else p
  graphic='<div class="bars">'+''.join(f'<div class="bar"><span>{e(t["label"])}</span><span class="track"><i style="width:{t["value"]/maxi*100:.3f}%"></i></span><b>{n(t["value"])}</b></div>' for t in shown)+'</div>'
 elif len(p)==1:graphic=f'<p class="big">{n(p[0]["value"])}</p>'
 else:graphic=plot_line(m)
 source_ids=list(dict.fromkeys(point['source'] for point in p))
 numbers={key:i for i,key in enumerate(source_ids,1)}
 mixed=len(source_ids)>1
 publications=[]
 for source_id in source_ids:
  name=sources[source_id]['title']
  if mixed:name=f'{numbers[source_id]}. {name}'
  publications.append(source_link(source_id,name))
 references='<div class="figure-sources">'+''.join(publications)+'</div>'
 rows=[]
 for point in p:
  source_id=point['source']
  ref=f'<td>{numbers[source_id]}</td>' if mixed else ''
  period=' '.join(filter(None,[period_text(point['period']),point.get('label','')]))
  rows.append(f'<tr><td>{e(period)}</td><td>{n(point["value"])}</td>{ref}</tr>')
 table=''.join(rows)
 source_header='<th scope="col">№ источника</th>' if mixed else ''
 periods=list(dict.fromkeys(t['period'] for t in p))
 dates=period_text(periods[0])+((' — '+period_text(periods[-1])) if len(periods)>1 else '')
 label=f'{m["unit"]} · {m["territory"]} · {dates}'
 return f'<figure><h3>{e(m["title"])}</h3><div class="unit">{e(label)}</div>{graphic}<details><summary>Значения и методика</summary><p>{e(m["method"])}</p>{references}<div class="scroll-table"><table><thead><tr><th>Период</th><th>{e(m["unit"])}</th>{source_header}</tr></thead><tbody>{table}</tbody></table></div></details></figure>'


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
 viewbox='21 7 430 451' if sid=='kvartira' else '0 0 152 108'
 return (f'<section class="chapter" id="{sid}"><div class="chapter-intro">'
         f'<div class="chaphead"><span class="ey">{e(st["period"])} · {e(st["era"])}</span>'
         f'<button class="ctx" data-context="{sid}"><span class="plus" aria-hidden="true">+</span>Контекст эпохи</button></div>'
         f'<h2>{e(title)}</h2><p class="lead">{e(st["lead"])}</p>'
         +ornament(sid,'chapter-sign',viewbox)+'</div>')

def chapter_passage(st, number):
 heading,body=st['parts'][number]
 references=st['partSources'][number]
 links=' · '.join(source_link(key,sources[key].get('short',sources[key]['title'])) for key in references)
 return (f'<div class="chapter-passage"><h3>{e(heading)}</h3><p>{e(body)}</p>'
         f'<div class="passage-sources">{links}</div></div>')


def modern_chapter(st):
 def plots(keys):
  return '<div class="plots modern-plots">'+''.join(fig(k) for k in keys)+'</div>'
 def extra(label,keys):
  return f'<details class="more"><summary>{e(label)}</summary>'+plots(keys)+'</details>'
 out=[chapter_opening(st,st['title']),
      '<p class="asof">Сведения проверены 7 декабря 2026 года. '+source_link('profile','Экономический профиль Банка России')+' · <a href="https://shervonemes.github.io/long-story-short/data.csv" download>Скачать данные CSV ↓</a></p>']
 out.append('<h3 class="subhead">Валовой региональный продукт</h3>'+plots(['grp','real','grp_pc']))
 out.append('<aside class="estimate"><strong>Оценка и прогноз</strong>За 2025 год республика оценивает ВРП в <b>775,9 млрд рублей</b> и реальный рост в <b>2,5%</b>. На 2026 год прогнозируется 834,8 млрд рублей и рост на 1,5%. Прогноз на графиках не показан. '+source_link('regionEstimate','Оценка от 30 ноября')+'</aside>')
 out.append('<h3 class="subhead">Из чего складывается экономика</h3>'+plots(['sectors'])+'<p class="note">'+e(st['parts'][0][1])+'</p>'+extra('Структура экономики в 2021 году для сравнения',['sectors21']))
 out.append('<h3 class="subhead">Выпуск, торговля и доходы</h3><p class="note">'+e(st['parts'][1][1])+'</p>'+plots(['now26','ipi','manufact','retailTrade'])+extra('Годовые итоги промышленности и реальная зарплата',['ipiAnnual','realWage']))
 out.append('<h3 class="subhead">Цены и сбережения</h3><p class="note">'+e(st['parts'][2][1])+'</p>'+plots(['infl','inflRF','food','goods','services','mom'])+extra('Банковские вклады и дополнительные ряды цен',['depositGrowth','bank','basic','produce']))
 return ''.join(out)+'</section>'

groups=[
 ('uezdy','Земля до границ республики',['district','town','men','women']),
 ('zemlya','Что давал гектар земли',['grain','potY','potato','grainYear','potatoYear','potYYear','orchard','pressPrice']),
 ('eshelony',stories['eshelony']['title'],['evacPeople','evac','wagon']),
 ('tsekh',stories['tsekh']['title'],['textile','forestWorkers','machineWorkers','steel','forklift','hosiery','loom','dyes','wood','timber','brick','paper']),
 ('volga','Волга становится источником энергии',['power','units']),
 ('gorod','Когда Чувашия стала городской?',['share','urban','rural','pop']),
 ('kvartira','Где жить и как живётся',['housing','flats','schools','optim','life','safe','well']),
 ('tseny','Что производит республика и как меняются цены',['real','sectors','infl','grp','grp_pc','ipi','ipiAnnual','basic','food','produce','goods','services','mom','bank','inflRF','manufact','realWage','depositGrowth','retailTrade','now26','sectors21'])]
assert set(a for _,_,li in groups for a in li)==set(metrics)
short=['Уезды','Земля','Эвакуация','Промышленность','Волга','Город','Жильё','Цены']
css='''
:root{--ink:#28363c;--red:#963c31;--muted:#535b59;--line:#c7c3b9;--paper:#fcfaf5;--white:#fffefa;--book-sans:"Source Sans 3 Variable","Helvetica Neue",Arial,sans-serif;--book-serif:"PT Serif",Georgia,serif}*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:82px}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.53 var(--book-sans)}.wrap{max-width:1220px;margin:auto;padding:0 clamp(19px,4vw,70px)}header{border-bottom:1px solid var(--ink)}.brand{font-weight:bold;font-size:23px;letter-spacing:-.06em}.mast{display:flex;align-items:center;justify-content:space-between;min-height:64px}.mast a{font-size:15px}a{color:inherit;text-underline-offset:.2em}.strip{position:sticky;top:0;z-index:2;background:var(--paper);border-block:1px solid var(--ink)}nav{display:flex;gap:26px;overflow:auto;align-items:center;height:48px;white-space:nowrap;scrollbar-width:thin}nav a{text-decoration:none;font-size:14px}nav a:hover,a:hover,summary:hover{color:var(--red)}h1,h2,h3,p,figure{margin:0}h1{font:660 clamp(46px,7vw,100px)/.96 var(--book-sans);letter-spacing:-.045em;margin:19px 0 24px}h1 em{font:italic .89em/1.05 var(--book-serif);letter-spacing:-.045em}.intro{padding-block:52px 38px}.intro p{max-width:740px;font:clamp(19px,1.8vw,25px)/1.48 var(--book-serif)}.ey,.unit{font-size:13px;color:var(--muted)}.ey{color:var(--red);font-weight:bold;letter-spacing:.13em;text-transform:uppercase}.chapter{padding:58px 0 52px;border-bottom:1px solid var(--ink)}.chaphead{display:flex;align-items:center;justify-content:space-between;gap:15px}h2{max-width:1030px;font:400 clamp(36px,4.9vw,67px)/1.07 var(--book-serif);letter-spacing:-.035em;margin:17px 0 14px}.lead{max-width:820px;font:clamp(18px,1.75vw,23px)/1.5 var(--book-serif)}.ctx,.ctrl{display:inline-flex;align-items:center;gap:7px;border:0;background:transparent;color:var(--ink);font:inherit;cursor:pointer}.ctx{font-size:14px;white-space:nowrap}.plus{display:inline-grid;place-items:center;border:1px solid currentColor;width:23px;height:23px;border-radius:50%;font-size:19px;line-height:1}.ctx:hover,.ctrl:hover{color:var(--red)}.plots{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:35px;row-gap:36px;margin-top:30px}.plots>figure{border-top:2px solid var(--ink);padding-top:12px}.plots>figure:only-child{grid-column:1/-1}.plots>figure:first-child:nth-last-child(3){grid-column:1/-1}.plots>figure:first-child:nth-last-child(3)>svg{max-height:300px}h3{font-weight:620;font-size:clamp(22px,2.15vw,30px);letter-spacing:-.018em;line-height:1.15}.unit{margin:5px 0 13px}.bars{margin:17px 0}.bar{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1.2fr) auto;gap:10px;align-items:center;border-top:1px solid var(--line);padding:8px 0;font-size:14px}.track{height:11px}.track i{display:block;height:100%;background:var(--red)}svg{display:block;width:100%;max-height:260px}svg text{font:13px var(--book-sans);fill:var(--muted)}.grid{fill:none;stroke:var(--line);stroke-width:1}.series{fill:none;stroke:var(--red);stroke-width:3}figure svg circle{fill:var(--red)}.big{font-size:48px;font-weight:bold;color:var(--red)}summary{cursor:pointer;padding:9px 0;font-size:14px}.more{border-bottom:1px solid var(--line);padding:9px 0;margin:20px 0 0}.more>summary{font-size:18px;font-weight:bold}.note{font:clamp(18px,1.6vw,21px)/1.6 var(--book-serif);max-width:790px;margin-top:26px}.source-list{padding-block:40px 70px}.source-list li{margin:12px 0}.source-list small{display:block;color:var(--muted)}details p{font-size:14px;line-height:1.5;margin:6px 0 12px}table{width:100%;border-collapse:collapse;font-size:14px}td,th{border-top:1px solid var(--line);padding:5px;text-align:left}dialog{border:1px solid var(--ink);background:var(--white);color:var(--ink);padding:0;width:min(90vw,1020px);max-height:89vh}dialog::backdrop{background:#14201cc2}.dtop,.dfoot{display:flex;justify-content:space-between;align-items:center;padding:12px 20px;gap:12px}.dtop{border-bottom:1px solid var(--line)}.dfoot{border-top:1px solid var(--line)}.item{display:grid;grid-template-columns:1.55fr 1fr;gap:22px;padding:22px}.item img{max-height:55vh;width:100%;height:auto;object-fit:contain;align-self:center}.item div{align-self:center}.item h3{font:28px/1.1 var(--book-serif);margin:12px 0}.item p{font-size:14px;margin:12px 0}.credit{color:var(--muted)}.ctrl:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--red)}@media(max-width:680px){.intro{padding-block:32px}.chapter{padding-block:36px}.plots,.item{grid-template-columns:1fr}.plots{gap:20px}.item img{max-height:36vh}.chaphead{align-items:flex-start}.ctx{white-space:normal;text-align:left}.brand{font-size:19px}.mast a{font-size:13px}dialog{width:95vw}.dtop,.dfoot,.item{padding:12px 14px}.item{gap:8px}.item h3{font-size:23px}}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
'''
css=(R/'book-fonts.css').read_text()+css+(R/'book-details.css').read_text()
sprite=(R/'book-ornaments.svg').read_text()
cover=ornament('cover','cover-sign','39 -6 81 101')
chunks=['<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Чувашия экономическая · Статистическая книга</title><style>'+css+'</style><body>'+sprite+'<header><div class="wrap mast"><span class="brand">Long story short.</span><a href="#references">Источники ↓</a></div></header><main><div class="intro wrap"><p class="ey">1870 — 2026</p><h1>Чувашия<br><em>экономическая</em></h1><p>От уездных городов на Волге до сегодняшних Чебоксар. Восемь глав о том, где жили люди, что выращивали и производили, сколько строили и как менялись цены.</p>'+cover+'</div><div class="strip"><nav class="wrap" aria-label="Главы">']
for (sid,_,_),label in zip(groups,short):chunks.append(f'<a href="#{sid}">{label}</a>')
chunks.append('</nav></div><div class="wrap">')
# A narrow ornamental rule in each of the seven chapter breaks.
chapter_bands={'zemlya':'diamonds','eshelony':'steps','tsekh':'coins','volga':'diamonds',
               'gorod':'steps','kvartira':'diamonds','tseny':'coins'}
for sid,title,rows in groups:
 if sid in chapter_bands:
  chunks.append(chapter_divider(chapter_bands[sid]))
 st=stories[sid]
 if sid=='tseny':
  chunks.append(modern_chapter(st))
  continue
 visible=2 if sid=='eshelony' else 3
 first=rows[:visible];rest=rows[visible:]
 chunks.append(chapter_opening(st,title))
 if 'partSources' in st:chunks.append(chapter_passage(st,0))
 chunks.append('<div class="plots">')
 chunks.extend(map(fig,first));chunks.append('</div>')
 if 'partSources' in st:
  chunks.extend(chapter_passage(st,i) for i in range(1,len(st['parts'])))
 else:
  chunks.append(f'<p class="note">{e(st["parts"][0][1])}</p>')
 if rest:chunks.append('<details class="more"><summary>Ещё показатели этой главы ('+str(len(rest))+')</summary><div class="plots">'+''.join(map(fig,rest))+'</div></details>')
 chunks.append('</section>')
chunks.append('<section class="source-list" id="references"><span class="ey">Библиография</span><h2>Источники</h2><ol>')
for s in sorted(sources.values(),key=lambda z:z['year'] or 9999):chunks.append(f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["title"])}</a><small>{e(s["year"] or "")} · {e(s["author"])}</small></li>')
chunks.append('</ol></section></div></main>\n<dialog id="context" aria-labelledby="modal-heading">\n <div class="folio">\n  <header class="folio-head"><div class="folio-series"><b id="modal-heading">Контекст эпохи</b><span id="context-chapter"></span></div><button type="button" class="close-folio" id="close-context" aria-label="Закрыть контекст">×</button></header>\n  <div id="folio-body" class="folio-main"><div class="plate" id="plate"><img id="photo" alt=""></div>\n   <div class="caption-block" aria-live="polite" aria-atomic="true"><div id="kind"></div><h3 id="caption"></h3><p id="credit"></p><p id="annotation"></p><div class="folio-sources"><a id="original" target="_blank" rel="noopener">Открыть оригинал ↗</a><a id="rights" target="_blank" rel="noopener"></a></div></div>\n  </div>\n  <footer class="folio-foot"><button type="button" id="zoom" aria-pressed="false">Увеличить</button><div class="folio-nav"><button type="button" id="prev" aria-label="Предыдущий материал"><span aria-hidden="true">←</span> Назад</button><span id="counter"></span><button type="button" id="next" aria-label="Следующий материал">Дальше <span aria-hidden="true">→</span></button></div></footer>\n </div>\n</dialog>\n')
# Select period evidence. Modern photographs illustrating locations are explicitly dated.
albums={
 'uezdy':['kazanmap','river','rittich','simbmap','people','plan'],
 'zemlya':['oct29','dec29','school','map28','hops'],
 'eshelony':['evacSheet','shumerlyaAid','warHospitals','hospital3061','order','press'],
 'tsekh':['workersSheet','cottonMill','chemicalPhoto','factoryAlbum','bulldozer','cottonSale'],
 'volga':['bay87','dam','lowWater'],
 'gorod':['firstBuilders','street87','city'],
 'kvartira':['bay','quarterPlan','mono'],
 'tseny':['retail','riverPort','profile','regionEstimate'],
}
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
 if m['local']:
  im=Image.open(R/m['local']);im.thumbnail((1500,1250));b=BytesIO();im.save(b,'WEBP',quality=78);m['local']='data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()
 items[k]=m
chunks.extend(['<script>const items=',json.dumps(items,ensure_ascii=False),',albums=',json.dumps(albums),';\n',(R/'book-context.js').read_text(),'</script></body></html>'])
(R/'index.html').write_text(''.join(chunks),encoding='utf-8')
