"""Petits éléments de décor pixel réutilisables (personnages, mer, ciel, objets)."""
import math, random
from PIL import Image, ImageDraw
from engine import *

def L(s):
    """'texte *accent*' -> segments pour Over.title."""
    return [(x, i % 2 == 1) for i, x in enumerate(s.split('*')) if x]
full = lambda p: (p[0]*K, p[1]*K)

def title(o, a, *lines, size=68, y=200):
    o.title([L(x) for x in lines], a, y=y, size=size)

def night(img, t, top=NIGHT, bottom=(20,44,96), ymax=260):
    vgrad(img, [(0, top), (1, bottom)], 0, H); d = ImageDraw.Draw(img); stars(d, t, ymax); return d

def gridbg(img):
    vgrad(img, [(0, NIGHT), (.5, DEEP), (1, NIGHT)]); d = ImageDraw.Draw(img)
    for x in range(0, W, 12): d.line([x, 0, x, H], fill=(14,26,54))
    for y in range(0, H, 12): d.line([0, y, W, y], fill=(14,26,54))
    return d

def ocean(img, t, y0, speed=3):
    vgrad(img, [(0, (34,72,150)), (1, (6,14,34))], y0, H); d = ImageDraw.Draw(img); r = random.Random(21)
    for i in range(110):
        y = y0+6+r.random()**1.3*(H-y0-10); x = (r.random()*W + math.sin(t*1.3+i)*5 + t*speed) % W
        d.line([x, y, x+3+(y-y0)/20, y], fill=(70,120,210) if i % 4 else ICE)
    return d

def moon(d, x, y, r, col=(214,232,255)):
    d.ellipse([x-r, y-r, x+r, y+r], fill=col)
    for dx, dy, q in ((-.35,-.3,.18),(.25,.15,.26),(-.15,.45,.13),(.45,-.35,.1),(-.5,.15,.09)):
        d.ellipse([x+(dx-q)*r, y+(dy-q)*r, x+(dx+q)*r, y+(dy+q)*r], fill=mix(col, (90,120,180), .45))

def person(d, x, y, s=1.0, col=(3,6,16), step=0, rim=None):
    """y = sol. step != 0 : jambes qui marchent."""
    h = 34*s
    d.ellipse([x-4*s, y-h, x+4*s, y-h+8*s], fill=col, outline=rim)
    d.polygon([(x-6*s, y-h+9*s), (x+6*s, y-h+9*s), (x+5*s, y-h+22*s), (x-5*s, y-h+22*s)], fill=col, outline=rim)
    w = max(2, int(3*s)); o = step*3*s
    d.line([x-2*s, y-h+22*s, x-3*s-o, y], fill=col, width=w); d.line([x+2*s, y-h+22*s, x+3*s+o, y], fill=col, width=w)

def ship(d, x, y, s=1.0, col=(6,10,24)):
    """Navire de guerre ancien ; y = ligne de flottaison."""
    d.polygon([(x-32*s, y-9*s), (x+34*s, y-9*s), (x+24*s, y+5*s), (x-26*s, y+5*s)], fill=col, outline=EDGE)
    for mx in (-18, 4, 22):
        d.line([x+mx*s, y-9*s, x+mx*s, y-40*s], fill=EDGE)
        d.line([x+(mx-8)*s, y-30*s, x+(mx+8)*s, y-30*s], fill=EDGE)
    d.rectangle([x-9*s, y-20*s, x-3*s, y-9*s], fill=col, outline=EDGE)

def smoke(d, x, y, t, n=7, col=(90,110,160), rise=50, spread=14, size=6):
    for i in range(n):
        u = (t*.45 + i/n) % 1; r = 2+size*u
        d.ellipse([x+u*spread-r, y-u*rise-r, x+u*spread+r, y-u*rise+r], fill=mix(col, (20,36,70), u))

def clock(d, cx, cy, r, h, m):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(226,236,255), outline=BLUE, width=3)
    for k in range(12):
        an = k/12*6.283
        d.line([cx+math.sin(an)*r*.72, cy-math.cos(an)*r*.72, cx+math.sin(an)*r*.84, cy-math.cos(an)*r*.84], fill=INK)
    an = (h % 12+m/60)/12*6.283; d.line([cx, cy, cx+math.sin(an)*r*.45, cy-math.cos(an)*r*.45], fill=INK, width=3)
    an = m/60*6.283; d.line([cx, cy, cx+math.sin(an)*r*.7, cy-math.cos(an)*r*.7], fill=BLUE, width=2)

def globe_xy(lon, lat, lon0, lat0, cx, cy, R):
    """Position d'un point sur le globe ; None s'il est derrière."""
    la, la0, dl = map(math.radians, (lat, lat0, lon-lon0))
    if math.sin(la0)*math.sin(la)+math.cos(la0)*math.cos(la)*math.cos(dl) < 0: return None
    return (cx+R*math.cos(la)*math.sin(dl), cy-R*(math.cos(la0)*math.sin(la)-math.sin(la0)*math.cos(la)*math.cos(dl)))

def station(d, x, y, s=1.0):
    d.line([x-18*s, y, x+18*s, y], fill=WHITE)
    for dx in (-18, -11, 11, 18):
        d.rectangle([x+(dx-3)*s, y-9*s, x+(dx+3)*s, y+9*s], fill=BLUE, outline=ICE)
    d.rectangle([x-5*s, y-3*s, x+5*s, y+3*s], fill=(226,236,255), outline=INK)
