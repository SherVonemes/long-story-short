"""Two statistical plates. Nzeemin 2012, CC BY-SA 2.0, OSM and GSHHS.
Source and licence URLs are recorded in media.json. Coordinates below are
label anchors and approximate city centres on the 694 × 819 reference map.
"""
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import fitz
from PIL import Image

ROOT = Path(__file__).parent
INK, TEAL, RED, PAPER = '#153d3f', '#166662', '#963925', '#faf6e9'
def rgb(h):
    return tuple(i / 255 for i in bytes.fromhex(h[1:]))

def render(key, raw):
    metrics = {m['id']: m for m in json.loads((ROOT / 'data.json').read_text())}
    data = {k: m['points'] for k,m in metrics.items()}
    regional = key == 'regional'
    base = ET.fromstring(raw)
    paths = base.find(".//*[@id='layer2']")
    assert len(paths) == 37 and paths[0].get('id') == 'path3009'
    zones = {}
    anchors = [
        (11,250,697),(10,222,279),(0,402,617),(29,280,384),(21,296,515),
        (20,405,356),(4,606,254),(5,426,528),(31,338,267),(24,94,306),
        (35,509,170),(3,231,173),(2,146,532),(19,534,321),(18,430,245),
        (17,351,168),(14,397,692),(13,166,429),(12,127,205),(7,535,547),
        (6,508,407)]
    districts = {v['label']: v['value'] for v in data['raionChange']}
    labels = ['Алатырский','Аликовский','Батыревский','Вурнарский','Ибресинский',
        'Канашский','Козловский','Комсомольский','Красноармейский','Красночетайский',
        'Мариинско-Посадский','Моргаушский','Порецкий','Урмарский','Цивильский',
        'Чебоксарский','Шемуршинский','Шумерлинский','Ядринский','Яльчикский','Янтиковский']
    for label,(idx,x,y) in zip(labels,anchors,strict=True):
        zones[idx] = (districts[label],label,x,y)
    for i,point in zip([23,36,9,30,34],data['okrChange'],strict=True):
        zones[i] = (point['value'],point['label'],0,0)
    palette = ['#7a2c2d','#ae4c35','#db956f','#f3d9ad','#27756f']
    def fill(v):
        return palette[sum(v>=a for a in [-25,-20,-15,0])]
    for i,path in enumerate(paths):
        owner = {8:7,15:14,16:14,25:14,26:14,27:14,28:14,33:6}.get(i,i)
        c = fill(zones[owner][0]) if regional and owner in zones else '#e2e7d8'
        path.set('style','fill:'+c+';stroke:'+('#fffbef' if regional else '#b2bdac')+';stroke-width:1')
    for path in base.find(".//*[@id='layer3']"):
        path.set('style','fill:'+PAPER+';stroke:none')
    for path in base.find(".//*[@id='layer4']"):
        path.set('style','fill:none;stroke:#9b997e;stroke-width:1')
    for path in base.find(".//*[@id='layer5']"):
        path.set('style','fill:'+('#76b9c9' if '#c6ecff' in path.get('style') else 'none')+';stroke:#70a6b0;stroke-width:1')
    svg = fitz.open('svg', ET.tostring(base))
    art = fitz.open('pdf',svg.convert_to_pdf())
    pdf = fitz.open()
    p = pdf.new_page(width=820,height=1050)
    p.draw_rect(p.rect,fill=rgb(PAPER),color=None)
    p.show_pdf_page(fitz.Rect(63,97,757,916),art,0)
    fonts = {}
    folder = Path('/System/Library/Fonts/Supplemental')
    for font,name in [('regular','Arial'),('title','Georgia'),('strong','Arial Bold')]:
        path = folder / (name+'.ttf')
        if not path.exists():
            path=Path('/usr/share/fonts/truetype/dejavu')/dict(regular='DejaVuSans.ttf',title='DejaVuSerif.ttf',strong='DejaVuSans-Bold.ttf')[font]
        fonts[font]=fitz.Font(fontfile=str(path))
        p.insert_font(fontname=font,fontfile=str(path))
    def txt(x,y,text,size=15,c=INK,font='regular',align=0):
        x-=fonts[font].text_length(text,fontsize=size)*align
        p.insert_text((x,y),text,fontsize=size,fontname=font,color=rgb(c))
    def line(x,y,x1,y1,c=INK,width=.9):
        p.draw_line((x,y),(x1,y1),color=rgb(c),width=width)
    def pct(v):
        return ('+' if v>0 else '')+str(round(v,1)).replace('.',',').replace('-','−')+'%'
    txt(30,34,'ЧУВАШИЯ     /     НАСЕЛЕНИЕ',13,RED,'strong')
    txt(790,34,'2010   —   2021' if regional else '1989   —   2025',16,RED,'strong',1)
    txt(30,79,'Между двумя переписями' if regional else 'Девять городов Чувашии',35,INK,'title')
    line(30,95,790,95)
    if regional:
        for idx,(v,label,x,y) in zones.items():
            if not x:continue
            c=PAPER if v<-20 else '#382315'
            if idx in (31,35,13,24,5):
                label={31:'Красноарм.',35:'Мариинско-Пос.',13:'Шумерл.',24:'Красночет.',5:'Комсомол.'}[idx]
            size=min(13, (71 if idx in (5,6,7,31,35,13) else 95)/fonts['regular'].text_length(label,fontsize=1))
            txt(x+63,y+93,label,size,c,'regular',.5)
            txt(x+63,y+112,pct(v),16,c,'strong',.5)
        for i,(name,xy,pos) in enumerate(zip(['Чебоксары','Алатырь','Канаш','Новочебоксарск','Шумерля'],
             [(367,100),(184,702),(428,392),(430,115),(141,398)],
             [(219,50),(45,740),(578,463),(548,60),(19,459)])):
            x,y=xy[0]+63,xy[1]+97
            tx,ty=pos[0]+63,pos[1]+97
            line(x,y,tx,ty)
            p.draw_circle((x,y),3.7,color=rgb(PAPER),fill=rgb(INK))
            text=name+'  '+pct(data['okrChange'][i]['value'])
            wid=fonts['strong'].text_length(text,fontsize=13)/2
            p.draw_rect((tx-wid-6,ty-11,tx+wid+6,ty+11),fill=rgb(INK),color=None)
            txt(tx,ty+4,text,13,PAPER,'strong',.5)
        txt(30,947,'Изменение числа жителей, % к 2010 году',17,INK,'strong')
        txt(790,947,'На тёмных плашках — городские округа',13,INK,'regular',1)
        for i,s in enumerate(['ниже −25','от −25 до −20','от −20 до −15','от −15 до 0','рост']):
            x=i*152+30
            p.draw_rect((x,961,x+148,970),color=None,fill=rgb(palette[i]))
            txt(x,988,s,13)
    else:
        for i,(x,y,tx,ty) in enumerate([(363,99,188,25),(427,115,345,168),(427,394,467,356),
           (185,705,42,625),(140,399,11,330),(420,233,238,254),(84,190,2,114),(488,114,511,28),(628,244,551,308)]):
            pts=data['city'+str(i)]
            start=next(z['value'] for z in pts if z['period']=='1989')
            end=pts[-1]['value']
            delta=100*(end/start-1)
            t=TEAL if delta>0 else RED
            tx+=63;ty+=97;x+=63;y+=97
            size=7.5
            line(x,y,tx+55,ty+18,t,1.3)
            p.draw_circle((x,y),size,color=rgb(PAPER),fill=rgb(t),width=1.6)
            name=metrics['city'+str(i)]['territory']
            tw=max(146,fonts['strong'].text_length(name,fontsize=16)+14)
            p.draw_rect((tx-7,ty-18,tx+tw,ty+34),fill=rgb(PAPER),color=None)
            txt(tx,ty,name,16,INK,'strong')
            txt(tx,ty+24,pct(delta),17,t,'strong')
            txt(tx+75,ty+24,str(start).replace('.',',')+' → '+str(end).replace('.',','),12.5,INK)
        txt(30,947,'Число жителей, тыс. человек',19,INK,'strong')
        txt(30,977,'1989 → 2025',15)
        txt(395,977,'Рост населения',16,TEAL,'strong')
        txt(600,977,'Сокращение',16,RED,'strong')
    line(30,1003,790,1003)
    txt(30,1028,'Чувашстат  /  ВПН-2020' if regional else 'Источник  /  «Мой город»',12)
    txt(790,1028,'Nzeemin, 2012  ·  © OpenStreetMap contributors  ·  GSHHS  ·  CC BY-SA 2.0',12,INK,'regular',1)
    pix=p.get_pixmap(matrix=fitz.Matrix(3,3))
    return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)

