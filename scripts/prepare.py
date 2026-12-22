"""Reproducible, read-only import of paper/PPT sources into this site.

Requires Pillow. Run with the bundled Python runtime documented in README.md.
Only writes inside academic-site; source papers, scripts and data are never modified.
"""
from pathlib import Path
import html, io, json, re, zipfile
from PIL import Image, ImageOps
from collections import Counter

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parent
PAPER = ROOT / 'GTPO-paper'
DIST = SITE / 'dist'
for name in ('assets','data'):
    (DIST/name).mkdir(parents=True, exist_ok=True)

def save(name, value):
    (DIST/'data'/name).write_text(json.dumps(value, ensure_ascii=False, separators=(',',':')))

from real_world_data import paper_results
save('real-world.json',paper_results())

# Parse the table bodies rather than transcribing experimental values.
def group(s,i):
    assert s[i]=='{',s[i:i+40]
    depth=1;j=i+1
    while depth:
        if s[j]=='{' and s[j-1]!='\\':depth+=1
        elif s[j]=='}' and s[j-1]!='\\':depth-=1
        j+=1
    return s[i+1:j-1],j

def tex(s):
    out='';i=0
    symbols={'dagger':'†','ddagger':'‡','S':'§','uparrow':'↑','downarrow':'↓','pi':'π','tau':'τ','beta':'β','epsilon':'ε','eps':'ε','times':'×','sim':'∼','method':'GTPO','%':'%','&':'&','_':'_','delta':'δ','theta':'θ'}
    while i<len(s):
        c=s[i]
        if c=='$':i+=1;continue
        if c=='{':v,i=group(s,i);out+=tex(v);continue
        if c in '^_':
            tag='sup' if c=='^' else 'sub';i+=1
            if i<len(s) and s[i]=='{':v,i=group(s,i)
            else:v=s[i:i+1];i+=1
            out+=f'<{tag}>{tex(v)}</{tag}>';continue
        if c=='\\':
            m=re.match(r'\\([A-Za-z]+|.)',s[i:]);cmd=m[1];i+=len(m[0])
            if cmd in ('textbf','mathbf','mathrm','texttt','text','shortstack','textit'):
                while i<len(s) and s[i].isspace():i+=1
                if i<len(s) and s[i]=='{':
                    v,i=group(s,i);tag={'textbf':'strong','mathbf':'strong','textit':'em'}.get(cmd,'span');out+=f'<{tag}>{tex(v)}</{tag}>'
            elif cmd=='gainsr':
                a,i=group(s,i);b,i=group(s,i);out+=tex(a)+f' <span class="gain">(+{tex(b)})</span>'
            elif cmd=='textcolor':
                _,i=group(s,i);v,i=group(s,i);out+=tex(v)
            elif cmd in ('frac','tfrac'):
                a,i=group(s,i);b,i=group(s,i);out+=f'({tex(a)}/{tex(b)})'
            elif cmd=='\\':out+='<br>'
            elif cmd in ('footnotesize','small','scriptsize','quad','qquad',',',';','!',' '):out+=' '
            elif cmd in symbols:out+=symbols[cmd]
            else:out+=html.escape(cmd)
            continue
        out+=html.escape(c);i+=1
    return re.sub(r'\s+',' ',out).replace('~',' ').strip()

def split(s,delimiter):
    depth=0;parts=[];start=0;i=0
    while i<len(s):
        if depth==0 and s.startswith(delimiter,i):parts.append(s[start:i]);i+=len(delimiter);start=i;continue
        if s[i]=='{' and (i==0 or s[i-1]!='\\'):depth+=1
        if s[i]=='}' and (i==0 or s[i-1]!='\\'):depth-=1
        i+=1
    parts.append(s[start:]);return parts

experiments=(PAPER/'sections/experiments.tex').read_text()
table_specs = {
    1: ('LIBERO success rate', ['Model','Paradigm','Object · SR ↑','Rank ↓','Spatial · SR ↑','Rank ↓','Goal · SR ↑','Rank ↓','Long · SR ↑','Rank ↓','Average · SR ↑','Rank ↓']),
    4: ('OT versus pointwise matching', ['Method','AUC-SR','Early SR','TTS@95','Final SR']),
    5: ('Design-analysis metrics on LIBERO-Object', ['Analysis','Setting','AUC','Early','TTS@95']),
}
tables=[]
for index,m in enumerate(re.finditer(r'\\begin\{tabular\*?\}.*?\\toprule(.*?)\\bottomrule',experiments,re.S)):
    if index+1 not in table_specs: continue
    title, headers = table_specs[index+1]
    body=m[1].split('\\midrule',1)[1]
    rows=[]
    for row in split(body,'\\\\'):
        section='\\midrule' in row
        row=re.sub(r'\\(?:midrule|addlinespace)(?:\[[^]]*\])?','',row).strip()
        row=re.sub(r'^\[[^]]*\]','',row).strip()
        if row:rows.append({'cells':[tex(c.strip()) for c in split(row,'&')],'section':section})
    tables.append(dict(number=index+1,title=title,headers=headers,rows=rows,source='GTPO-paper/sections/experiments.tex'))
assert [t['number'] for t in tables]==[1,4,5]
for t in tables:
    assert all(len(r['cells'])==len(t['headers']) for r in t['rows']),t
save('tables.json',tables)

z=zipfile.ZipFile(ROOT/'images.pptx')
photos=list(range(5,9))+[10]+list(range(19,25))+list(range(27,33))+list(range(63,84))
# Stable website IDs preserve task identity after the real-world PPT photos were reordered.
real_photo_sources = {63:65, 64:64, 65:66, 66:67, 67:63, 68:68}
assetmap={}
for n in photos:
    source_n = real_photo_sources.get(n,n)
    names=[p for p in z.namelist() if re.fullmatch(fr'ppt/media/image{source_n}\.(png|jpe?g)',p)]
    if not names:continue
    im=ImageOps.exif_transpose(Image.open(io.BytesIO(z.read(names[0])))).convert('RGB')
    im.thumbnail((1600,1400))
    path=f'assets/photo-{n}.webp';im.save(DIST/path,'WEBP',quality=89)
    assetmap[str(n)]=path
save('photos.json',assetmap)

# Reconstruct individual matrix cells and bars from supplied chart bitmaps.
# Colors/heights are visual evidence, NOT recovered experimental measurements.
graphics={}
for num,n in [(13,20),(25,25),(26,25),(43,25)]:
    im=Image.open(io.BytesIO(z.read(f'ppt/media/image{num}.png'))).convert('RGB')
    # Figure 1's white alignment guides cross cell centers. Use the modal
    # interior color so these guides remain separate native SVG paths.
    if num == 13:
        colors=[]
        for r in range(n):
            row=[]
            for c in range(n):
                box=(int((c+.12)*im.width/n),int((r+.12)*im.height/n),int((c+.88)*im.width/n),int((r+.88)*im.height/n))
                row.append(Counter(im.crop(box).getdata()).most_common(1)[0][0])
            colors.append(row)
    else:
        colors=[[im.getpixel((int((c+.5)*im.width/n),int((r+.5)*im.height/n))) for c in range(n)] for r in range(n)]
    graphics[str(num)]=dict(kind='matrix',size=n,colors=colors)
for num,n in [(11,20),(51,25)]:
    im=Image.open(io.BytesIO(z.read(f'ppt/media/image{num}.png'))).convert('RGB')
    graphics[str(num)]=dict(kind='strip',colors=[im.getpixel((int((c+.5)*im.width/n),im.height//2)) for c in range(n)])
for num,n in [(12,20),(15,20),(16,20),(58,25),(59,25),(62,25)]:
    im=Image.open(io.BytesIO(z.read(f'ppt/media/image{num}.png'))).convert('RGBA');bars=[]
    for c in range(n):
        x=int((c+.5)*im.width/n)
        ys=[y for y in range(im.height) if im.getpixel((x,y))[3]>128]
        bars.append(dict(height=(max(ys)-min(ys)+1)/im.height if ys else 0,color=im.getpixel((x,ys[len(ys)//2]))[:3] if ys else (0,0,0)))
    graphics[str(num)]=dict(kind='bars',bars=bars)
save('graphics.json',graphics)
print(f'Prepared {len(tables)} tables and {len(assetmap)} photographs.')
