"""Moteur pixel 2D : cartes, globe, texte pixel, titres et cartouches (réutilisable d'une vidéo à l'autre)."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, K = 216, 384, 5                     # image pixel, agrandie x5 -> 1080x1920
NIGHT=(5,8,18); DEEP=(9,17,40); SEA=(8,20,48); LAND=(22,46,96); LAND2=(30,62,124); EDGE=(62,120,214)
BLUE=(36,110,240); ICE=(120,200,255); WHITE=(236,242,255); GREY=(128,144,176); INK=(10,14,30)

clamp = lambda x, a=0, b=1: max(a, min(b, x))
ease = lambda x: (lambda u: u*u*(3-2*u))(clamp(x))
def pop(x):                                # rebond d'apparition
    x = clamp(x); return 1 + 2.2*(x-1)**3 + 1.2*(x-1)**2 if x < 1 else 1
mix = lambda a, b, u: tuple(int(a[i]+(b[i]-a[i])*u) for i in range(3))

# ---------- police pixel 5x7 (dessinée ici, rien à télécharger) ----------
_G = {
'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
'C':"01111 10000 10000 10000 10000 10000 01111",'D':"11110 10001 10001 10001 10001 10001 11110",
'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
'G':"01111 10000 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
'I':"111 010 010 010 010 010 111",'J':"00111 00010 00010 00010 00010 10010 01100",
'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 11001 10101 10011 10001 10001 10001",
'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
'W':"10001 10001 10001 10101 10101 11011 10001",'X':"10001 10001 01010 00100 01010 10001 10001",
'Y':"10001 10001 01010 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
'0':"01110 10001 10011 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
'2':"01110 10001 00001 00010 00100 01000 11111",'3':"11110 00001 00001 01110 00001 00001 11110",
'4':"00010 00110 01010 10010 11111 00010 00010",'5':"11111 10000 11110 00001 00001 10001 01110",
'6':"00110 01000 10000 11110 10001 10001 01110",'7':"11111 00001 00010 00100 01000 01000 01000",
'8':"01110 10001 10001 01110 10001 10001 01110",'9':"01110 10001 10001 01111 00001 00010 01100",
' ':"000 000 000 000 000 000 000",'.':"0 0 0 0 0 0 1",',':"00 00 00 00 00 01 10",':':"0 0 1 0 0 1 0",
'?':"01110 10001 00001 00110 00100 00000 00100",'!':"1 1 1 1 1 0 1",'-':"000 000 000 111 000 000 000",
'+':"00000 00100 00100 11111 00100 00100 00000",'×':"00000 10001 01010 00100 01010 10001 00000",
"'":"1 1 0 0 0 0 0",'²':"110 001 010 111 000 000 000",'/':"00001 00001 00010 00100 01000 10000 10000",
}
_ACC = {'É':('E','a'),'È':('E','g'),'Ê':('E','c'),'À':('A','g'),'Â':('A','c'),'Ï':('I','t'),'Î':('I','c'),'Ô':('O','c'),'Ç':('C','d')}
_MARK = {'a':["00010","00100"],'g':["01000","00100"],'c':["00100","01010"],'t':["101","000"]}
def _glyph(ch):
    if ch in _ACC:
        b, m = _ACC[ch]; rows = _G[b].split()
        if m == 'd': return rows + ["00100","01000"], 0
        return _MARK[m] + rows, -2
    return _G.get(ch, _G['?']).split(), 0

def pixel_mask(text, scale=1, gap=1):
    gl = [_glyph(c) for c in text.upper().replace('’', "'")]
    w = sum(len(r[0])+gap for r, _ in gl) - gap
    im = Image.new('L', (max(1, w), 11), 0); px = im.load(); x = 0
    for rows, off in gl:
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c == '1': px[x+i, 2+off+j] = 255
        x += len(rows[0]) + gap
    return im.resize((im.width*scale, im.height*scale), Image.NEAREST) if scale != 1 else im

# ---------- polices lisses (titres) ----------
_AR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ArchivoBlack-Regular.ttf')
_F = {}
def font(s):
    s = int(s)
    if s not in _F: _F[s] = ImageFont.truetype(_AR, s)
    return _F[s]

# ---------- cartes ----------
def _load(name):
    d = json.load(open(name)); sx, sy = d['transform']['scale']; tx, ty = d['transform']['translate']
    arcs = []
    for a in d['arcs']:
        p = np.cumsum(np.array(a, float), axis=0); arcs.append(np.c_[p[:,0]*sx+tx, p[:,1]*sy+ty])
    def ring(ix):
        out = []
        for i in ix:
            a = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.append(a if not out else a[1:])
        return np.vstack(out)
    C = {}
    for g in d['objects']['countries']['geometries']:
        polys = [g['arcs']] if g['type'] == 'Polygon' else g['arcs'] if g['type'] == 'MultiPolygon' else []
        rs = []
        for p in polys:
            r = ring(p[0]); rs.append((r, r[:,0].min(), r[:,0].max(), r[:,1].min(), r[:,1].max()))
        C.setdefault(g['properties']['name'], []).extend(rs)
    return C

ATLAS = os.environ.get('ATLAS', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'node_modules', 'world-atlas', ''))
C10 = _load(ATLAS+'countries-10m.json')
C50 = _load(ATLAS+'countries-50m.json')

class Cam:
    """lon, lat au centre (au point (108, cy) de l'image), s = pixels par degré de longitude."""
    def __init__(self, lon, lat, s, cy=200):
        self.lon, self.lat, self.s, self.cy = lon, lat, s, cy
        self.k = 1/math.cos(math.radians(lat))
    def __call__(self, lon, lat):
        d = (lon - self.lon + 180) % 360 - 180
        return (W/2 + d*self.s, self.cy - (lat-self.lat)*self.s*self.k)
    def arr(self, r):
        d = (r[:,0] - self.lon + 180) % 360 - 180
        return np.c_[W/2 + d*self.s, self.cy - (r[:,1]-self.lat)*self.s*self.k]

def camlerp(a, b, u, cy=200):
    """Zoom fluide entre (lon, lat, s) : échelle exponentielle, centre qui suit le zoom."""
    u = ease(u); s = a[2]*(b[2]/a[2])**u
    v = u if abs(b[2]-a[2]) < 1e-6 else (1-a[2]/s)/(1-a[2]/b[2])
    return Cam(a[0]+(b[0]-a[0])*v, a[1]+(b[1]-a[1])*v, s, cy)

_rng = np.random.default_rng(3)
GRAIN = (_rng.random((H//3+1, W//3+1)) < .12).repeat(3, 0).repeat(3, 1)[:H, :W]

def draw_map(img, cam, fills=None, atlas=None, noedge=(), grid=True):
    """fills : {pays: couleur}. Dessine la mer, les pays, les frontières et un halo côtier."""
    atlas = atlas or (C10 if cam.s > 9 else C50); fills = fills or {}
    d = ImageDraw.Draw(img); d.rectangle([0, 0, W, H], fill=SEA)
    if grid:
        step = 30 if cam.s < 4 else 10 if cam.s < 12 else 2 if cam.s < 60 else .5 if cam.s < 400 else .05
        lo = math.floor((cam.lon - W/cam.s)/step)*step; n = int(2*W/cam.s/step)+2
        for i in range(n):
            x = cam(lo+i*step, cam.lat)[0]
            for y in range(0, H, 3): d.point((x, y), fill=(18,36,76))
        la = math.floor((cam.lat - H/cam.s)/step)*step
        for i in range(int(2*H/cam.s/step)+2):
            y = cam(cam.lon, la+i*step)[1]
            for x in range(0, W, 3): d.point((x, y), fill=(18,36,76))
    land = Image.new('L', (W, H), 0); dl = ImageDraw.Draw(land); todo = []
    hw = W/cam.s; hh = H/cam.s
    for name, rs in atlas.items():
        for r, x0, x1, y0, y1 in rs:
            if y0 > cam.lat+hh or y1 < cam.lat-hh: continue
            if x1-x0 < 180:
                m = ((x0+x1)/2 - cam.lon + 180) % 360 - 180
                if abs(m) - (x1-x0)/2 > hw: continue
            p = cam.arr(r)
            if (np.abs(np.diff(p[:,0])) > 180*cam.s).any(): continue
            todo.append((name, [tuple(v) for v in p])); dl.polygon(todo[-1][1], fill=255)
    halo = land.filter(ImageFilter.MaxFilter(5))
    img.paste((20,44,92), (0, 0), halo)
    for name, p in todo:
        d.polygon(p, fill=fills.get(name, LAND))
    a = np.array(img); m = np.array(land) > 0
    sel = m & GRAIN; a[sel] = np.clip(a[sel].astype(int) + 9, 0, 255); img.paste(Image.fromarray(a))
    d = ImageDraw.Draw(img)
    for name, p in todo:
        if name not in noedge: d.line(p + [p[0]], fill=EDGE, width=1)
    return d

def dashed(d, pts, color, u=1.0, on=4, off=3, width=1, phase=0):
    """Ligne pointillée qui se dessine (u de 0 à 1)."""
    seg = [(pts[i], pts[i+1], math.dist(pts[i], pts[i+1])) for i in range(len(pts)-1)]
    total = sum(s[2] for s in seg)*clamp(u); acc = 0
    for a, b, L in seg:
        if L <= 0: continue
        x = 0
        while x < L and acc+x < total:
            if (acc+x+phase) % (on+off) < on:
                q = x/L; d.rectangle([a[0]+(b[0]-a[0])*q-(width-1)/2, a[1]+(b[1]-a[1])*q-(width-1)/2,
                                      a[0]+(b[0]-a[0])*q+(width-1)/2, a[1]+(b[1]-a[1])*q+(width-1)/2], fill=color)
            x += 1
        acc += L

def pin(d, x, y, t, color=ICE):
    x, y = int(x), int(y)
    r = int((t*14) % 12) + 3
    d.ellipse([x-r, y-r//2, x+r, y+r//2], outline=mix(color, SEA, r/16))
    d.line([x, y-11, x, y], fill=WHITE); d.rectangle([x-2, y-15, x+2, y-11], fill=color, outline=INK)

# ---------- globe ----------
def _equirect():
    im = Image.new('L', (1440, 720), 0); d = ImageDraw.Draw(im); edge = Image.new('L', (1440, 720), 0); de = ImageDraw.Draw(edge)
    for name, rs in C50.items():
        for r, x0, x1, y0, y1 in rs:
            if x1-x0 > 300: continue
            p = [((x+180)*4, (90-y)*4) for x, y in r]; d.polygon(p, fill=255); de.line(p, fill=255, width=2)
    a = np.where(np.array(d._image if hasattr(d,'_image') else im) > 0, 1, 0); a[np.array(edge) > 0] = 2
    return a
EQ = _equirect()
def globe(img, lon0, lat0, cx, cy, R, hi=None):
    yy, xx = np.mgrid[0:H, 0:W]; x = (xx-cx)/R; y = -(yy-cy)/R; r2 = x*x+y*y; m = r2 <= 1
    z = np.sqrt(np.clip(1-r2, 0, 1)); la0 = math.radians(lat0)
    lat = np.arcsin(np.clip(y*math.cos(la0) + z*math.sin(la0), -1, 1))
    lon = math.radians(lon0) + np.arctan2(x, z*math.cos(la0) - y*math.sin(la0))
    u = ((np.degrees(lon)+180) % 360*4).astype(int) % 1440; v = np.clip(((90-np.degrees(lat))*4).astype(int), 0, 719)
    cls = EQ[v, u]
    base = np.array([SEA, LAND2, EDGE], float)[cls]
    light = np.clip(.35 + .75*(x*-.45 + y*.5 + z*.74), .18, 1.05)
    light = np.floor(light*7)/7                                   # ombrage en paliers, style pixel
    a = np.array(img).astype(float); a[m] = base[m]*light[m][:, None]
    halo = (r2 > 1) & (r2 < 1.14); g = np.clip((1.14-r2)/.14, 0, 1)[..., None]
    a = np.where(halo[..., None], a*(1-g*.8) + np.array(EDGE)*g*.8, a)
    img.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)))

# ---------- décor ----------
def vgrad(img, stops, y0=0, y1=H, dither=True):
    a = np.array(img).astype(float); n = y1-y0
    ys = np.linspace(0, 1, n); pos = [s[0] for s in stops]
    col = np.stack([np.interp(ys, pos, [s[1][i] for s in stops]) for i in range(3)], 1)
    g = np.floor(col/7)[:, None, :].repeat(W, 1)
    if dither:
        f = (col/7 % 1)[:, None, :]; yy, xx = np.mgrid[0:n, 0:W]
        th = (((xx % 2)*2 + (yy % 2)*3) % 4 + .5)/4
        g = g + (f > th[..., None])
    a[y0:y1] = np.clip(g*7, 0, 255); img.paste(Image.fromarray(a.astype(np.uint8)))

STARS = [(random.Random(i).randrange(W), random.Random(i+999).randrange(230), random.Random(i+7).random()) for i in range(110)]
def stars(d, t, ymax=230):
    for x, y, p in STARS:
        if y < ymax:
            v = .5+.5*math.sin(t*2+p*30); d.point((x, y), fill=mix((40,60,110), WHITE, v*p))

# ---------- calque pleine résolution : titres, texte pixel, cartouches ----------
class Over:
    def __init__(self, im): self.im = im; self.d = ImageDraw.Draw(im, 'RGBA'); self.boxes = []
    def log(self, name, box): self.boxes.append((name, box))
    def title(self, parts, age, y=190, size=64):
        """parts : liste de lignes ; chaque ligne = liste de (texte, accent?)."""
        a = int(255*clamp(age/.22)); dy = int((1-ease(age/.25))*18)
        for j, line in enumerate(parts):
            s = size
            while sum(font(s).getlength(t) for t, _ in line) > 980: s -= 2
            f = font(s); x = 540 - sum(f.getlength(t) for t, _ in line)/2; yy = y + j*(size+14) + dy; x0 = x
            for t, acc in line:
                self.d.text((x+4, yy+5), t, font=f, fill=(0,0,0,int(a*.7)), anchor='lm')
                self.d.text((x, yy), t, font=f, fill=(ICE if acc else WHITE)+(a,), anchor='lm'); x += f.getlength(t)
            self.log('titre:'+''.join(t for t, _ in line), (x0, yy-size*.55, x, yy+size*.55))
    def punch(self, lines, age, y=190):
        """Titre choc : lignes (texte, taille, accent), très grandes, contour noir épais, arrivée en claquant."""
        if age <= 0: return
        for j, (text, size, acc) in enumerate(lines):
            u = clamp((age-j*.12)/.2)
            if u <= 0: y += size*1.08; continue
            s = size
            while font(s).getlength(text) > 1000: s -= 4
            f = font(int(s*(1+.25*(1-ease(u))))); cy = y+size*.5
            self.d.text((546, cy+10), text, font=f, fill=(0,0,0,int(180*u)), anchor='mm')
            self.d.text((540, cy), text, font=f, fill=(ICE if acc else WHITE)+(int(255*u),), anchor='mm', stroke_width=7, stroke_fill=INK+(int(255*u),))
            w = font(s).getlength(text); self.log('titre:'+text, (540-w/2, cy-s*.42, 540+w/2, cy+s*.42)); y += size*1.08
    def pix(self, text, cx, cy, scale=7, color=ICE, age=9, shadow=True, gap=1):
        if age <= 0: return
        n = int(len(text)*clamp(age/.45)+.999)                 # apparition lettre par lettre
        m = pixel_mask(text, 1, gap)
        while m.width*scale > 1000: scale -= 1
        vis = pixel_mask(text[:n], 1, gap) if n < len(text) else m
        big = vis.resize((vis.width*scale, vis.height*scale), Image.NEAREST)
        x = int(cx - m.width*scale/2); y = int(cy - 5.5*scale)
        if shadow: self.im.paste((0,0,0), (x+scale//2+1, y+scale//2+1), big)
        self.im.paste(color, (x, y), big)
        self.log('pix:'+text, (x, y+2*scale, x+m.width*scale, y+9*scale))
    def card(self, label, value, cx, cy, age, fill=BLUE, fg=WHITE, size=68):
        if age <= 0: return
        k = pop(age/.35); f = font(size); lm = pixel_mask(label) if label else None; ls = 4
        w = max(f.getlength(value), lm.width*ls if lm else 0) + 60; h = size + (70 if label else 44)
        ww, hh = w*k, h*k
        self.d.rounded_rectangle([cx-ww/2+8, cy-hh/2+10, cx+ww/2+8, cy+hh/2+10], 14, fill=(0,0,0,130))
        self.d.rounded_rectangle([cx-ww/2, cy-hh/2, cx+ww/2, cy+hh/2], 14, fill=fill+(255,), outline=INK+(255,), width=4)
        if age > .2:
            if label:
                big = lm.resize((lm.width*ls, lm.height*ls), Image.NEAREST)
                self.im.paste(fg, (int(cx-big.width/2), int(cy-h/2+10)), big)
            self.d.text((cx, cy+(16 if label else 0)), value, font=f, fill=fg+(255,), anchor='mm')
        self.log('carte:'+value, (cx-w/2, cy-h/2, cx+w/2, cy+h/2))
    def tag(self, text, anchor, at, age, fill=WHITE, fg=INK, size=34):
        """Étiquette reliée par un trait à un point de la carte (coordonnées 1080x1920)."""
        if age <= 0: return
        u = ease(age/.3); ax, ay = anchor; x, y = at
        self.d.line([ax, ay, ax+(x-ax)*u, ay+(y-ay)*u], fill=INK+(255,), width=10)
        self.d.line([ax, ay, ax+(x-ax)*u, ay+(y-ay)*u], fill=WHITE+(255,), width=4)
        self.d.rectangle([ax-8, ay-8, ax+8, ay+8], fill=WHITE+(255,), outline=INK+(255,), width=3)
        if u >= 1:
            f = font(size); w = f.getlength(text)+34; h = size+26
            self.d.rounded_rectangle([x-w/2+5, y-h/2+7, x+w/2+5, y+h/2+7], 10, fill=(0,0,0,130))
            self.d.rounded_rectangle([x-w/2, y-h/2, x+w/2, y+h/2], 10, fill=fill+(255,), outline=INK+(255,), width=4)
            self.d.text((x, y), text, font=f, fill=fg+(255,), anchor='mm')
            self.log('tag:'+text, (x-w/2, y-h/2, x+w/2, y+h/2))

# ---------- finition : lignes d'écran, vignettage, haut assombri ----------
def _finish_mask():
    yy, xx = np.mgrid[0:H*K, 0:W*K].astype(np.float32)
    m = np.ones_like(yy)
    m[(yy.astype(int) % 5) == 4] *= .86
    r = ((xx-540)/760)**2 + ((yy-960)/1300)**2
    m *= np.clip(1.08 - .38*r, .55, 1)
    m *= np.clip(.30 + .70*(yy-60)/360, .30, 1)
    m *= np.where(yy > 1650, np.clip(1-(yy-1650)/380, .5, 1), 1)
    return (m*256).astype(np.uint16)[..., None]
FIN = _finish_mask()
def finish(low):
    a = np.asarray(low).repeat(K, 0).repeat(K, 1).astype(np.uint32)
    return Image.fromarray(((a*FIN) >> 8).astype(np.uint8))
