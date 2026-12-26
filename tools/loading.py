"""Packs the loading-screen pictures and writes their positions into the page. usage: loading.py <coast.png>"""
import sys, os, json, re
from PIL import Image
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); L=os.path.join(R,'blender','loading'); O=os.path.join(R,'site','loading'); os.makedirs(O,exist_ok=True)
W,H,K=1920,1344,1080                 # the bottom 264 rows are cropped away
Image.open(sys.argv[1]).convert('RGB').resize((W,H),Image.LANCZOS).crop((0,0,W,K)).save(O+'/coast.webp',quality=82,method=6)
I=json.load(open(L+'/info.json')); b=Image.open(L+'/bus.png').convert('RGBA'); a=b.getchannel('A').point(lambda v:255 if v>6 else 0)
x0,y0,x1,y1=a.getbbox(); x0=max(x0,int(I['tail'][0]*W)-60); x1=min(x1,int(I['nose'][0]*W)+60); y1=min(y1,int((1-I['nose'][1])*H)+110)
c=b.crop((x0,y0,x1,y1)); al=c.getchannel('A'); px=al.load(); w,h=c.size                # feather the shadow into the road
for x in range(w):
    for y in range(int(h*.80),h):
        e=min(1,(h-1-y)/(h*.10)); 
        if x<60 or x>w-60: e*=min(1,min(x,w-1-x)/50)
        if e<1 and px[x,y]<250: px[x,y]=int(px[x,y]*e)
c.putalpha(al); c.save(O+'/coach.webp',quality=86,method=6)
F=[Image.open(f'{L}/w{k}.png').convert('RGBA') for k in range(24)]; r=int(I['r']*H*.855); out=[]
for n,(u,v) in enumerate(I['wheels']):
    cx,cy=round(u*W),round((1-v)*H); s=Image.new('RGBA',(48*r,2*r))
    for k,f in enumerate(F): s.paste(f.crop((cx-r,cy-r,cx+r,cy+r)),(2*r*k,0))
    s.save(f'{O}/wheel{n}.webp',quality=84,method=6); out.append(f'<span class="wheel" style="left:{(cx-x0)/w:.3%};top:{(cy-y0)/h:.3%};width:{2*r/w:.3%}"><img src="loading/wheel{n}.webp" alt=""></span>')
html=f'<div class="coach" id="coach" style="--bw:{w/W:.4f};--bb:{(K-y1)/W:.4f};--ba:{w}/{h}"><img src="loading/coach.webp" alt="">{"".join(out)}</div>'
p=os.path.join(R,'godot','shell.html'); s=open(p,encoding='utf8').read(); s=re.sub(r'@@COACH@@|<div class="coach".*?</div>',lambda m:html,s,flags=re.S); open(p,'w',encoding='utf8').write(s); print(html[:300]); [print(f,os.path.getsize(O+'/'+f)) for f in os.listdir(O)]
