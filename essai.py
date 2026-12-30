"""Essai YouTube 16:9 : le bateau de Thésée. python3 essai.py check | render"""
import sys, math, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, 'pixel')
import engine
from engine import pixel_mask, mix, clamp, ease, ICE, WHITE, INK
from fx import shaded, sphere, capsule, RAMP_BLUE, RAMP_ICE, RAMP_DARK
W,H,K,FPS=384,216,5,30
engine._G['%']='11001 11010 00010 00100 01000 01011 10011'
OVER=[]
WOOD_OLD=[(20,10,8),(48,26,16),(78,44,24),(112,66,34),(146,92,48),(180,122,70)]
WOOD_NEW=[(70,40,18),(132,82,34),(184,122,50),(222,164,76),(246,204,118),(255,236,174)]
SAIL=[(90,70,60),(140,116,96),(182,160,132),(214,196,166),(236,224,198),(255,246,224)]
SKY_W=[(22,14,48),(58,28,72),(128,52,78),(208,96,72),(246,164,88)]
SKY_C=[(3,6,18),(7,14,36),(12,26,62),(22,46,96),(38,74,138)]
BAY=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])+.5)/16
def sky(img,cols,y1):
    yy,xx=np.mgrid[0:y1,0:W]; v=yy/max(1,y1-1)*(len(cols)-1)
    i=np.clip(np.floor(v+BAY[yy%4,xx%4]),0,len(cols)-1).astype(int)
    img.paste(Image.fromarray(np.array(cols,np.uint8)[i]),(0,0))
STAR=[(random.Random(i).randrange(W),random.Random(i+500).randrange(110),random.Random(i+9).random()) for i in range(140)]
def stars(d,t,drift=0):
    for x,y,p in STAR: d.point(((x-drift*(.3+p))%W,y),fill=mix((60,70,130),WHITE,(.5+.5*math.sin(t*2+p*40))*p))
def sea(d,t,y0,a,b,glint,sun=None):
    for y in range(y0,H): d.line([0,y,W,y],fill=mix(a,b,(y-y0)/(H-y0)))
    r=random.Random(4)
    for i in range(170):
        q=r.random()**1.4; y=y0+1+q*(H-y0-2); x=(r.random()*W+t*(3+q*16)+math.sin(t*1.4+i)*4)%W
        d.line([x,y,x+2+q*12,y],fill=mix(b,glint,.35+.5*q))
    if sun:
        for k in range(26):
            y=y0+2+k*3; w=(6+k*1.4)*(.6+.4*math.sin(t*4+k))
            if y<H: d.line([sun-w,y,sun+w,y],fill=glint)
def city(d,y,off,col,lit=None):
    r=random.Random(8); x=-30
    while x<W+40:
        w=r.randrange(14,34); h=r.randrange(8,30); X=x-off
        d.rectangle([X,y-h,X+w,y],fill=col); d.polygon([(X-2,y-h),(X+w/2,y-h-7),(X+w+2,y-h)],fill=col)
        if lit and r.random()<.7: d.rectangle([X+w//2-1,y-h+6,X+w//2+1,y-h+9],fill=lit)
        x+=w+r.randrange(1,9)
def temple(d,x,y,col):
    d.rectangle([x-30,y-4,x+30,y],fill=col)
    for k in range(7): d.rectangle([x-27+k*9,y-24,x-24+k*9,y-4],fill=col)
    d.rectangle([x-31,y-28,x+31,y-24],fill=col); d.polygon([(x-32,y-28),(x,y-40),(x+32,y-28)],fill=col)

def planks(cx,cy,s):
    """Planches de la coque : 5 rangs, bords courbes ; (cx,cy) = centre du pont."""
    out=[]
    for row in range(5):
        half=(92-row*9)*s; y=cy+row*7*s; n=6-row//2; off=(row%2)*.5
        cuts=[-half]+[-half+(k+off)*2*half/n for k in range(1,n)]+[half]
        for a,b in zip(cuts,cuts[1:]):
            if b-a<4: continue
            c=lambda x:(x/(92*s))**2*-9*s
            out.append([(cx+a,y+c(a)),(cx+b,y+c(b)),(cx+b,y+7*s+c(b)),(cx+a,y+7*s+c(a))])
    return out
ORDER=list(range(40)); random.Random(12).shuffle(ORDER)
def ship(img,t,cx,cy,s,new,ramp_old=WOOD_OLD,ramp_new=WOOD_NEW,flash=None,sail=True):
    """new : part des planches neuves (0..1)."""
    cy=cy+math.sin(t*1.6+cx*.05)*2*s
    d=ImageDraw.Draw(img)
    if sail:
        d.line([cx,cy,cx,cy-84*s],fill=(70,40,24),width=max(2,int(3*s)))
        b=math.sin(t*2)*4*s
        shaded(img,lambda m:m.polygon([(cx-44*s,cy-76*s),(cx+44*s,cy-76*s),(cx+38*s+b,cy-46*s),(cx+34*s,cy-18*s),(cx-34*s,cy-18*s),(cx-38*s+b,cy-46*s)],fill=255),SAIL,bevel=11*s)
        d=ImageDraw.Draw(img)
        for k in (-22,0,22): d.line([cx+k*s,cy-75*s,cx+k*s*.82+b,cy-20*s],fill=(150,62,54),width=max(1,int(5*s)))
        d.line([cx-48*s,cy-77*s,cx+48*s,cy-77*s],fill=(90,54,30),width=2)
        d.polygon([(cx,cy-84*s),(cx+16*s+b,cy-81*s),(cx,cy-78*s)],fill=(214,72,60))
    pl=planks(cx,cy,s); n=len(pl); order=[i for i in ORDER if i<n]; done=new*n
    rank={p:k for k,p in enumerate(order)}
    for i,p in enumerate(pl):
        k=rank[i]; isnew=k<done; drop=0
        if isnew and done-k<1.2 and new<1: drop=-(1.2-(done-k))*14*s
        q=[(x,y+drop) for x,y in p]
        shaded(img,lambda m:m.polygon(q,fill=255),ramp_new if isnew else ramp_old,bevel=2.2*s+.3)
    d=ImageDraw.Draw(img)
    for sx in (-1,1):
        d.line([cx+sx*92*s,cy-8*s,cx+sx*104*s,cy-26*s],fill=(146,92,48),width=max(2,int(4*s)))
    d.ellipse([cx+70*s,cy+1*s,cx+78*s,cy+7*s],fill=WHITE); d.point((cx+74*s,cy+4*s),fill=INK)
    for k in range(7):
        x=cx-48*s+k*16*s; w=math.sin(t*3+k*.5)*4*s
        d.line([x,cy+18*s,x-12*s+w,cy+48*s],fill=(120,78,44))

def text(img,s,cy,age,col=WHITE,scale=2,cx=W//2):
    if age>0: OVER.append((s,cy,age,col,scale,cx))
def stamp(img,s,cy,age,col,scale,cx):
    n=int(len(s)*clamp(age/.7)+.999); full=pixel_mask(s); m=pixel_mask(s[:n]).resize((pixel_mask(s[:n]).width*scale,11*scale),Image.NEAREST)
    x=int(cx-full.width*scale/2); y=int(cy-5.5*scale)
    assert 0<=x and x+full.width*scale<=W, ('texte trop large',s)
    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1),(2,2),(1,1)): img.paste(INK,(x+dx,y+dy),m)
    img.paste(col,(x,y),m)

# ---------- minutage sur la voix ----------
import json,re,unicodedata
META=json.load(open('meta.json'))
norm=lambda x:re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',x.lower()).encode('ascii','ignore').decode())
def V(p,word):
    m=next(m for m in META if m['id']==p)
    return next(w['t'] for w in m['words'] if norm(w['w']).startswith(norm(word)))-m['a']
def DUR(p):
    m=next(m for m in META if m['id']==p); return m['b']-m['a']
# ---------- plans ----------
def p1(img,t,a):
    sky(img,SKY_W,128); d=ImageDraw.Draw(img); stars(d,t,a*2); sphere(img,290,108,20,WOOD_NEW); d=ImageDraw.Draw(img)
    d.polygon([(-20,130),(60,92),(130,112),(190,130)],fill=(48,22,56)); temple(d,66,94,(30,14,42))
    city(d,130,a*3,(22,10,34),(250,190,100)); sea(d,t,130,(96,44,70),(16,12,40),(246,170,100),sun=290)
    ship(img,t,-70+ease(a/DUR('p1'))*250,166,.62,0)
    text(img,"ATHÈNES GARDE UN BATEAU.",24,a-V('p1','athenes')); text(img,"CELUI DU HÉROS THÉSÉE.",46,a-V('p1','celui'),ICE)
def p2(img,t,a):
    sky(img,SKY_W,120); d=ImageDraw.Draw(img); city(d,124,20+a*4,(40,18,50),(250,190,100)); sea(d,t,122,(86,42,68),(14,12,38),(236,156,96))
    new=clamp((a-V('p2','remplace'))/(DUR('p2')-V('p2','remplace')-.6)); ship(img,t,192,135,1.3,new)
    d=ImageDraw.Draw(img); d.rectangle([112,200,272,205],fill=INK,outline=WHITE); d.rectangle([114,202,114+156*new,203],fill=(246,204,118))
    text(img,"UNE PLANCHE POURRIT ?",16,a-.2); text(img,"ON LA REMPLACE.",36,a-V('p2','on'),ICE); text(img,f"PLANCHES NEUVES : {int(new*100)} %",190,a-V('p2','remplace'),(246,204,118),1)
def p3(img,t,a):
    sky(img,SKY_C,130); d=ImageDraw.Draw(img); stars(d,t,a); sea(d,t,130,(20,40,90),(3,8,24),ICE)
    ship(img,t,192,150,1.05+.12*ease(a/6),1)
    text(img,"PLUS UNE SEULE PLANCHE D'ORIGINE.",22,a-.3); text(img,"EST-CE LE MÊME BATEAU ?",46,a-V('p3','estce'),ICE,3)
def p4(img,t,a):
    sky(img,SKY_C,126); d=ImageDraw.Draw(img); stars(d,t,a); sea(d,t,126,(20,40,90),(3,8,24),ICE)
    ship(img,t,104,146,.82,1)
    u=clamp((a-V('p4','reconstruise')+.3)/2.4)
    if u>.6: ship(img,t+2,282,146,.82,0,sail=u>.92)
    d=ImageDraw.Draw(img)
    if 0<u<=.6:
        r=random.Random(31)
        for k,p in enumerate(planks(282,146,.82)):
            q=ease(u/.6*1.5-r.random()*.5); ox=r.uniform(-120,90); oy=r.uniform(-150,-40)
            if q>0: shaded(img,lambda m:m.polygon([(x+ox*(1-q),y+oy*(1-q)) for x,y in p],fill=255),WOOD_OLD,bevel=2)
    if a<V('p4','reconstruise'): text(img,"MAIS QUELQU'UN A GARDÉ",18,a-.2); text(img,"LES VIEILLES PLANCHES.",40,a-V('p4','vieilles'))
    else: text(img,"ET IL RECONSTRUIT LE BATEAU.",28,a-V('p4','reconstruise'),ICE)
    text(img,"LEQUEL EST LE VRAI ?",196,a-V('p4','lequel'),(246,204,118),3)
def body(x,y):
    """Silhouette : tête, tronc, bras, jambes."""
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    d.ellipse([x-17,y,x+17,y+36],fill=255); d.polygon([(x-30,y+40),(x+30,y+40),(x+21,y+108),(x-21,y+108)],fill=255)
    for s in (-1,1):
        capsule(d,(x+s*30,y+46),(x+s*48,y+106),7); capsule(d,(x+s*12,y+108),(x+s*17,y+176),9)
    return np.array(m)>0
BODY=body(192,30); PTS=[(x,y) for y in range(30,210,4) for x in range(130,256,4) if BODY[y,x]]
def p5(img,t,a):
    sky(img,SKY_C,H); d=ImageDraw.Draw(img); stars(d,t,a*3); r=random.Random(5); new=clamp((a-V('p5','ton'))/(V('p5','pas')-V('p5','ton')))
    for i,(x,y) in enumerate(PTS):
        th=r.random(); ph=r.random()*6.28; fly=r.uniform(-1,1)
        x2=x+math.sin(t*3+ph)*.7; col=(64,120,214)
        if th<new*.96:
            col=(246,204,118); e=(new*.96-th)*7
            if e<1: d.rectangle([x+fly*90*e,y-50*e,x+fly*90*e+1,y-50*e+1],fill=(64,120,214)); col=WHITE
        d.rectangle([x2-1,y-1,x2+1,y+1],fill=col)
    text(img,"MAINTENANT, REGARDE-TOI.",14,a-.3)
    text(img,"TON CORPS REMPLACE",90,a-V('p5','ton'),WHITE,1,66); text(img,"SA MATIÈRE SANS ARRÊT.",104,a-V('p5','remplace'),WHITE,1,66)
    text(img,"PAS TOUT : LA PLUPART",90,a-V('p5','pas'),ICE,1,314); text(img,"DE TES NEURONES RESTENT.",104,a-V('p5','neurones')+.5,ICE,1,314)
def p6(img,t,a):
    sky(img,SKY_C,H); d=ImageDraw.Draw(img); stars(d,t,a*14)
    for k in range(5):
        r=((a*22+k*45)%230); d.ellipse([192-r*1.6,108-r,192+r*1.6,108+r],outline=mix((60,120,230),(5,10,28),r/230))
    text(img,"ALORS, ES-TU",78,a-V('p6','alors'),WHITE,5); text(img,"ENCORE TOI ?",138,a-V('p6','encore'),(246,204,118),5)

PLANS=[(f,DUR(f'p{i+1}')+(2.0 if i==5 else 0)) for i,f in enumerate((p1,p2,p3,p4,p5,p6))]
END=sum(d for _,d in PLANS); CUTS=np.cumsum([0]+[d for _,d in PLANS])
def frame(t):
    i=min(int(np.searchsorted(CUTS,t,'right'))-1,len(PLANS)-1); fn,dur=PLANS[i]; a=float(t-CUTS[i])
    OVER.clear(); img=Image.new('RGB',(W,H)); fn(img,t,a)
    z=1+.07*ease(a/dur)+.08*(1-ease(a/.35)) if fn not in (p4,p5) else 1+.05*(1-ease(a/.35))
    if z>1.001:
        w,h=W/z,H/z; img=img.resize((W,H),Image.NEAREST,box=((W-w)/2,(H-h)/2,(W+w)/2,(H+h)/2))
    for args in OVER: stamp(img,*args)
    big=img.resize((W*K,H*K),Image.NEAREST)
    f=min(1,(t+.02)/.6,(END-t)/.8)
    if f<1: big=Image.eval(big,lambda v:int(v*max(0,f)))
    return big

def audio():
    SR=44100; N=int(END*SR); T=np.arange(N)/SR; out=np.zeros(N); rng=np.random.default_rng(2)
    def add(t,s,g):
        i=int(t*SR); j=min(N,i+len(s)); out[i:j]+=s[:j-i]*g
    chords=[(110,164.8,220,261.6),(87.3,130.8,174.6,220),(130.8,196,261.6,329.6),(98,146.8,196,246.9)]
    for k in range(int(END/4)+1):
        n=int(4.6*SR); x=np.arange(n)/SR; env=np.minimum(1,x/1.2)*np.minimum(1,(4.6-x)/1.2)
        add(k*4,sum(np.sin(2*np.pi*f*x)+.4*np.sin(2*np.pi*f*1.004*x) for f in chords[k%4])*env,.035)
    def note(f,dur=.5):
        x=np.arange(int(dur*SR))/SR; return (np.sin(2*np.pi*f*x)+.3*np.sin(4*np.pi*f*x))*np.exp(-x*9)*np.minimum(1,x*300)
    for k,t in enumerate(np.arange(CUTS[1],CUTS[5],.5)): add(t,note([440,523.3,659.3,523.3,587.3,659.3,880,659.3][k%8]),.05)
    for k in range(40): add(CUTS[1]+V('p2','remplace')+(DUR('p2')-V('p2','remplace')-.6)*k/40,note(180+k*9,.18)+rng.normal(0,.5,int(.18*SR))*np.exp(-np.arange(int(.18*SR))/SR*60),.13)
    def boom():
        x=np.arange(int(1.6*SR))/SR; return np.sin(2*np.pi*(70*x-12*x*x))*np.exp(-x*2.6)
    for c in (CUTS[2]+V('p3','estce'),CUTS[3]+V('p4','lequel'),CUTS[5]+V('p6','alors'),CUTS[5]+V('p6','encore')): add(c,boom(),.5)
    for c in CUTS[1:-1]:
        n=int(.5*SR); s=np.convolve(rng.normal(0,1,n),np.ones(24)/24,'same')*np.linspace(0,1,n)**3; add(c-.45,s,.5)
    sea_=np.convolve(rng.normal(0,1,N),np.ones(60)/60,'same')*(.6+.4*np.sin(2*np.pi*T/5.3)); sea_[int(CUTS[4]*SR):]=0; out+=sea_*.12
    out*=.85/np.abs(out).max()
    v=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i','vo.flac','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.float32).astype(float)[:N]
    v=np.pad(v,(0,N-len(v)))
    parle=np.convolve((np.abs(v)>.02).astype(float),np.ones(SR//3)/(SR//3),'same'); duck=1-.55*np.clip(parle*4,0,1)   # la musique baisse quand la voix parle
    out=out*.5*duck+v*.9; out*=np.minimum(1,(END-T)/1.0); out*=min(1,.95/np.abs(out).max())
    with wave.open('son.wav','wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((out*32000).astype(np.int16).tobytes())

if sys.argv[1]=='check':
    ts=[float(CUTS[i]+DUR(f'p{i+1}')*q) for i,q in ((0,.9),(1,.6),(2,.9),(3,.4),(3,.95),(4,.3),(4,.9),(5,.9),(1,.95))]
    sheet=Image.new('RGB',(1920,1080))
    for j,t in enumerate(ts): sheet.paste(frame(t).resize((640,360)),((j%3)*640,(j//3)*360))
    sheet.save('planche.jpg',quality=90)
else:
    audio()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r',str(FPS),'-i','-','-i','son.wav',
        '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','essai-bateau-de-thesee.mp4'],stdin=subprocess.PIPE)
    for i in range(int(END*FPS)): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); p.wait(); print('ok',END)
