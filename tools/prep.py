# uv run -q --with pillow python tools/prep.py -> public/a (portraits and photos, cropped by hand)
# A new photo works without this: the page then uses the uploaded file itself.
import json,pathlib
from PIL import Image,ImageOps
S=pathlib.Path(__file__).resolve().parent.parent; D=S.parent/'drafts'; P=S/'public/images'; A=S/'public/a'
J=lambda n:json.load(open(S/f'src/data/{n}.json')); op=lambda p:ImageOps.exif_transpose(Image.open(p))
faces={l.split()[0]:l.split()[1:] for l in (S/'tools/faces.txt').read_text().splitlines()}
def face(p,big):
    f=pathlib.Path(p['photo']).name; b=faces[f]; W,H=int(b[0]),int(b[1]); r=1.18
    im=op(S/('public'+p['photo']))
    if b[2]=='none': cw=min(W,H/r); x0,y0=(W-cw)/2,0
    else:
        x,y,w,h=map(int,b[2:]); cw=min(max(w/(.29 if big else .36),60 if W<200 else 0),W,H/r); x0=min(max(x+w/2-cw/2,0),W-cw); y0=min(max(y+h/2-cw*r*.43,0),H-cw*r)
    box=tuple(round(v) for v in (x0,y0,x0+cw,y0+cw*r)); n=720 if big else 540; k=f.split('.')[0][-8:]; im.convert('RGB').crop(box).resize((n,round(n*r)),Image.LANCZOS).save(A/f'q-{k}.webp',quality=80)
for i,p in enumerate(J('people')): face(p,i==0)
def ph(src,name,w,crop=None,q=78,gamma=1):
    im=op(src).convert('RGB')
    if crop: im=im.crop(crop)
    if im.width>w: im=im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
    if gamma!=1: im=im.point([round(255*(i/255)**gamma) for i in range(256)]*3)
    im.save(A/(name+'.webp'),quality=q)
G=D/'photos/IMG_6376.jpg'  # the original group photo is not in the repository
if G.exists(): ph(G,'group',1900,(0,1090,4032,2960),gamma=.82)
# every news picture: a card and a large one. Nobody is cut off: a crop only takes away empty wall, ceiling or stage.
cut={'7332':(0,480,1600,1600),'20231216':(0,500,1600,2080),'img-7471':(0,420,1600,2133),'92809':(180,0,1130,800),'080a0494':(50,110,1300,1000)}
for f in sorted((P/'news').iterdir()):
    im=op(f)
    if im.width<440: continue
    k=next((v for s,v in cut.items() if f.name.startswith(s)),None); w,h=(k[2]-k[0],k[3]-k[1]) if k else im.size; g=.8 if f.name.startswith('7332') else 1
    ph(f,'c-'+f.stem[-8:],round(760*w/h),crop=k,gamma=g); ph(f,'w-'+f.stem[-8:],1600,crop=k,q=76,gamma=g)
print(len(list(A.iterdir())),'pictures',sum(f.stat().st_size for f in A.iterdir())//1024,'KB')
