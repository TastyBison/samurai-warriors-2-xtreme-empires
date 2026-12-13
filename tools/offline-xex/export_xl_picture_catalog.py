"""Read-only visual catalog of XL roster artwork from local game assets."""
import sys, json, struct, html
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw
from xl_roster_inventory import Archive, ROOT
from inspect_ui_archive import texture
from prepare_gracia import atlas
OUT=ROOT/'XL Picture Catalog';OUT.mkdir(exist_ok=True);(OUT/'images').mkdir(exist_ok=True);(OUT/'sheets').mkdir(exist_ok=True)
NAMES=['Yukimura Sanada','Keiji Maeda','Nobunaga Oda','Mitsuhide Akechi','Kenshin Uesugi','Oichi','Okuni','Magoichi Saika','Shingen Takeda','Masamune Date','No','Hanzo Hattori','Ranmaru Mori','Hideyoshi Toyotomi','Tadakatsu Honda','Ina','Ieyasu Tokugawa','Mitsunari Ishida','Nagamasa Azai','Sakon Shima','Yoshihiro Shimazu','Ginchiyo Tachibana','Kanetsugu Naoe','Nene','Kotaro Fuma','Musashi Miyamoto','Toshiie Maeda','Motochika Chosokabe','Gracia','Yoshimoto Imagawa','Kojiro Sasaki','Katsuie Shibata']
a=Archive('xl');cache={};rows=[]
def blob(entry):
 if entry not in cache:cache[entry]=a.get(entry)
 return cache[entry]
def add(char,kind,entry,tile=None):
 im=texture(blob(entry),tile) if tile is not None else texture(atlas([blob(entry)]),0)
 key=f'{entry:04d}-{tile if tile is not None else 0:03d}';filename=f'images/{key}.png';im.save(OUT/filename)
 row=dict(character=NAMES[char] if char is not None else 'Other faces',character_index=char,kind=kind,entry=entry,tile=tile,file=filename,width=im.width,height=im.height);rows.append(row)
 return row
for c in range(32):
 add(c,'Large face',70,c)
 for e in range(4):add(c,f'Dialogue expression {e+1}',26,4*c+e)
 add(c,'Battle HUD plate',33+c)
 add(c,'Selection dark render',24,c)
 for v in range(3):add(c,f'Selection render {v+1}',24,32+3*c+v)
 add(c,'Title render',23,c)
 add(c,'Gallery bust',101,c)
 add(c,'Gallery full body',101,32+c)
 add(c,'Loading artwork',220+c)
for t in range(128,struct.unpack_from('>I',blob(26),4)[0]):add(None,'Other dialogue faces',26,t)
def sheet(selected,path,cols=6,cell=(210,245),title=''):
 w,h=cell;canvas=Image.new('RGB',(w*cols,45+h*((len(selected)+cols-1)//cols)),(54,53,50));draw=ImageDraw.Draw(canvas);draw.text((12,12),title,fill='white')
 for i,r in enumerate(selected):
  im=Image.open(OUT/r['file']);bounds=im.getbbox();im=im.crop(bounds) if bounds else im
  thumb=ImageOps.contain(im,(w-12,h-63),Image.Resampling.LANCZOS);x=(i%cols)*w;y=45+(i//cols)*h
  canvas.paste(thumb,(x+(w-thumb.width)//2,y+(h-63-thumb.height)//2),thumb)
  for j,t in enumerate([r['character'],r['kind'],f"XL {r['entry']}:{r['tile'] if r['tile'] is not None else 0}"]):draw.text((x+7,y+h-57+j*17),t,fill='white')
 canvas.save(OUT/path)
for kind in dict.fromkeys(r['kind'] for r in rows):
 selected=[r for r in rows if r['kind']==kind];slug=kind.lower().replace(' ','-');sheet(selected,f'sheets/{slug}.png',title=kind)
for c in [26,27,28,29,30,31]:sheet([r for r in rows if r['character_index']==c],f'sheets/{NAMES[c].split()[0].lower()}-all.png',cols=4,cell=(250,275),title=f'{NAMES[c]} - all roster artwork variants')
style='body{background:#282827;color:#eee;font:17px system-ui;margin:24px}a{color:#b6d9ff}nav{position:sticky;top:0;background:#282827;padding:12px;display:flex;gap:12px;flex-wrap:wrap}section{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}figure{margin:0;background:#44413b;padding:12px}img{width:100%;height:270px;object-fit:contain}figcaption{font-size:14px}h2{scroll-margin-top:130px}'
body='<h1>Samurai Warriors 2 XL - character picture catalog</h1><p>Original local XL textures, shown without repainting or replacement. Click any image for its full resolution PNG. Archive:tile labels identify each source. Includes all 32 playable roster characters, every dialogue-face variant, selection/title renders, gallery bust/full-body art, HUD plates, loading art and remaining face tiles. This is character artwork, not backgrounds, item icons, cutscene frames or model textures.</p><nav>'+''.join(f'<a href="#c{i}">{html.escape(n)}</a>' for i,n in enumerate(NAMES))+'</nav>'
for c,n in list(enumerate(NAMES))+[(None,'Other faces')]:
 body+=f'<h2 id="c{c}">{html.escape(n)}</h2><section>'
 for r in rows:
  if r['character_index']!=c:continue
  label=f"{r['kind']} - XL {r['entry']}:{r['tile'] if r['tile'] is not None else 0} - {r['width']}x{r['height']}"
  body+=f'<figure><a href="{r["file"]}"><img loading="lazy" src="{r["file"]}" alt="{html.escape(label)}"></a><figcaption>{html.escape(label)}</figcaption></figure>'
 body+='</section>'
(OUT/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>XL Character Pictures</title><style>'+style+'</style>'+body,encoding='utf-8')
(OUT/'catalog.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print(json.dumps(dict(images=len(rows),characters=32,index=str(OUT/'index.html'))))
