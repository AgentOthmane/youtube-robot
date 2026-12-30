"""Effets « grand sujet » du moteur pixel (demandés le 30/12) : volume tramé, contour, faisceau de lumière, traînées.
shaded(img, forme, rampe) : forme(d) dessine la silhouette en blanc (255) ; le volume et la trame sont calculés."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from engine import W, H

BAYER = (np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])+.5)/16
RAMP_BLUE = [(8,16,40), (18,40,92), (32,76,164), (58,122,222), (128,190,255), (226,240,255)]
RAMP_DARK = [(6,11,28), (12,24,56), (22,44,96), (36,70,140), (62,108,188), (120,170,236)]
RAMP_ICE  = [(28,48,96), (70,104,170), (122,160,218), (176,206,245), (222,236,255), (255,255,255)]

def _bayer(h, w): return np.tile(BAYER, (h//4+1, w//4+1))[:h, :w]

def shaded(img, shape, ramp=RAMP_BLUE, bevel=6, light=(-.55, -.7), ink=(2,5,16)):
    """Silhouette en relief : lumière venant d'en haut à gauche, dégradé en points, contour sombre."""
    m = Image.new('L', img.size, 0); shape(ImageDraw.Draw(m))
    box = m.getbbox()
    if not box: return
    x0, y0, x1, y1 = max(0, box[0]-2), max(0, box[1]-2), min(img.width, box[2]+2), min(img.height, box[3]+2)
    m = m.crop((x0, y0, x1, y1))
    a = np.array(m) > 127
    z = np.array(m.filter(ImageFilter.GaussianBlur(bevel)), float)/255
    gy, gx = np.gradient(z*bevel*2.2)
    n = np.dstack([-gx, -gy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array([light[0], light[1], .55]); l /= np.linalg.norm(l)
    i = np.clip((n @ l)*.95+.05, 0, 1)**1.15
    idx = np.clip(np.floor(i*(len(ramp)-1)+_bayer(*a.shape)), 0, len(ramp)-1).astype(int)
    col = np.array(ramp, np.uint8)[idx]
    edge = (np.array(m.filter(ImageFilter.MaxFilter(3))) > 127) & ~a
    out = np.array(img.crop((x0, y0, x1, y1)))
    out[a] = col[a]; out[edge] = ink
    img.paste(Image.fromarray(out), (x0, y0))

def sphere(img, x, y, r, ramp=RAMP_BLUE):
    shaded(img, lambda d: d.ellipse([x-r, y-r, x+r, y+r], fill=255), ramp, bevel=max(1.5, r*.45))

def cluster(img, cx, cy, r, ball=7, seed=1):
    """Noyau fait de billes en relief (deux couleurs)."""
    rn = random.Random(seed); pts = []
    for i in range(int((r/ball)**2*2.6)+3):
        an = rn.random()*6.283; q = math.sqrt(rn.random())*r
        pts.append((cy+math.sin(an)*q, cx+math.cos(an)*q, i))
    for y, x, i in sorted(pts): sphere(img, x, y, ball, RAMP_BLUE if i % 2 else RAMP_ICE)

def capsule(d, a, b, r):
    d.line([a, b], fill=255, width=int(2*r))
    for x, y in (a, b): d.ellipse([x-r, y-r, x+r, y+r], fill=255)

def pen_hand(img, x, y, s=1.0, ramp=RAMP_BLUE):
    """Main qui écrit ; (x, y) = pointe de la plume. La main entre par la droite."""
    P = lambda dx, dy: (x+dx*s, y+dy*s)
    shaded(img, lambda d: capsule(d, P(1, -2), P(34, -52), 3.5*s), RAMP_DARK, bevel=2)
    def arm(d):
        d.polygon([P(34, -34), P(66, -52), P(150, 6), P(130, 46), P(58, -4)], fill=255)
    shaded(img, arm, RAMP_DARK, bevel=9)
    shaded(img, lambda d: d.polygon([P(24, -34), P(46, -48), P(74, -38), P(66, -4), P(38, -6)], fill=255), ramp, bevel=9)
    shaded(img, lambda d: capsule(d, P(48, -12), P(22, -8), 6*s), ramp, bevel=4)
    shaded(img, lambda d: capsule(d, P(30, -38), P(10, -17), 6.5*s), ramp, bevel=4)
    shaded(img, lambda d: capsule(d, P(36, -20), P(13, -14), 6*s), ramp, bevel=4)

def spotlight(img, cx=108, top=16, bottom=96, color=(52,96,180), strength=.55, y0=0, y1=None):
    """Faisceau tramé venant du haut."""
    y1 = y1 or img.height
    a = np.array(img).astype(float)
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    half = top+(bottom-top)*np.clip((yy-y0)/(y1-y0), 0, 1)
    v = np.clip(1-np.abs(xx-cx)/half, 0, 1)**.5*np.clip(1-(yy-y0)/(y1-y0)*.45, 0, 1)*((yy >= y0) & (yy <= y1))
    q = np.clip(np.floor(v*4+_bayer(img.height, img.width))/4, 0, 1)*strength
    a = a*(1-q[..., None])+np.array(color, float)*q[..., None]
    img.paste(Image.fromarray(a.astype(np.uint8)))

def streaks(img, t, seed=5, n=22, speed=60):
    """Traînées lumineuses verticales qui tombent, sur les côtés."""
    d = ImageDraw.Draw(img); r = random.Random(seed)
    for i in range(n):
        x = r.choice((r.randrange(2, 54), r.randrange(162, 214))); L = r.randrange(10, 46); v = speed*r.uniform(.5, 1.5)
        y = (r.random()*440+t*v) % 440-40; c = r.choice(((24,52,116), (40,86,170), (90,150,240)))
        d.line([x, y, x, y+L], fill=c)
        for k in range(3): d.point((x, y+L+3+k*3), fill=c)
