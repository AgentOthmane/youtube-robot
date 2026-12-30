"""Cadre commun des vidéos pixel : minutage sur la voix, plans, contrôle des chevauchements, rendu.
Une vidéo (pixel_scene.py) déclare ses plans avec @shot, sa miniature (@cover), ses bruitages (SFX), puis appelle main()."""
import json, math, re, subprocess, sys, unicodedata, os
from PIL import Image
from engine import *

SC = json.load(open('script.json'))
try: META = json.load(open('meta.json'))
except FileNotFoundError:                       # minutage provisoire en attendant la voix
    META = []; t = 0
    for pid, txt in SC['scenes']:
        ws = []; a = t
        for w in txt.split(): ws.append(dict(w=w, t=t)); t += (.16+.038*len(w))*1.08+(.3 if w[-1] in '.?!' else 0)
        META.append(dict(id=pid, a=a, b=t+.45, words=ws)); t += .45
END = META[-1]['b']
norm = lambda s: re.sub('[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode())
M = {m['id']: m for m in META}
def A(p, word=None, off=0):
    """Instant d'un mot (ou du début d'un paragraphe)."""
    m = M[p]
    if word is None: return (0 if p == 'p0' else m['words'][0]['t']-.15) + off
    for same in (str.__eq__, str.startswith):        # le mot exact d'abord : « et » ne doit pas accrocher « États-Unis »
        for w in m['words']:
            if same(norm(w['w']), norm(word)): return w['t']-.1+off
    raise KeyError(p+' '+word)

SHOTS = []; SFX = []; COVER_FN = []                                     # (début, nom, fonction)
def shot(start):
    def deco(fn): SHOTS.append((start, fn.__name__, fn)); return fn
    return deco
T = lambda *parts: list(parts)                 # lignes de titre
def L(s):                                      # « texte *accent* » -> segments
    return [(x, i % 2 == 1) for i, x in enumerate(s.split('*')) if x]
full = lambda p: (p[0]*K, p[1]*K)              # image pixel -> 1080x1920

def cover(fn): COVER_FN.append(fn); return fn
COVER = .2                                      # miniature : les 0,2 dernières secondes
def cover_frame():
    img = Image.new('RGB', (W, H)); ov = COVER_FN[0](img)
    im = finish(img); o = Over(im); ov(o)
    return im, o

def frame(t):
    if t >= END-COVER: return cover_frame()
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t+1e-6)
    a0, name, fn = SHOTS[i]; a1 = SHOTS[i+1][0] if i+1 < len(SHOTS) else END
    img = Image.new('RGB', (W, H), NIGHT)
    ov = fn(img, t, t-a0, a1-a0)
    im = finish(img); o = Over(im); ov(o)
    return im, o

def overlaps(o):
    bad = []
    for i, (n, b) in enumerate(o.boxes):
        if b[0] < 8 or b[2] > 1072 or b[1] < 120 or b[3] > 1680: bad.append(('hors zone', n, [int(v) for v in b]))
        for n2, b2 in o.boxes[i+1:]:
            if b[0] < b2[2]-4 and b2[0] < b[2]-4 and b[1] < b2[3]-4 and b2[1] < b[3]-4: bad.append((n, n2))
    return bad

FPS = 30
def main():
    SHOTS.sort(key=lambda s: s[0])
    mode = sys.argv[1]
    if mode == 'check':
        import os; os.makedirs('chk', exist_ok=True)
        for f in os.listdir('chk'): os.remove('chk/'+f)
        thumbs = []
        for i, (a0, name, fn) in enumerate(SHOTS):
            a1 = SHOTS[i+1][0] if i+1 < len(SHOTS) else END
            print(i, name, round(a0, 2), round(a1-a0, 2), 'LONG' if a1-a0 > 22 else '')
            im, o = frame(a0+(a1-a0)*.9); thumbs.append(im.resize((360, 640)))
        thumbs.append(cover_frame()[0].resize((360, 640)))
        for p in range(0, len(thumbs), 10):
            sheet = Image.new('RGB', (1800, 1280))
            for j, th in enumerate(thumbs[p:p+10]): sheet.paste(th, ((j % 5)*360, (j//5)*640))
            sheet.save(f'chk/s{p//10}.jpg', quality=88)
        seen = set(); t = 0
        while t < END:
            _, o = frame(t)
            i = max(k for k, s in enumerate(SHOTS) if s[0] <= t+1e-6)
            for b in overlaps(o):
                key = (SHOTS[i][1], str(b[:2]))
                if key not in seen: seen.add(key); print('PB', round(t, 1), SHOTS[i][1], b)
            t += .25
    else:                                       # render fichier.mp4 [audio.wav]
        out = sys.argv[2]; audio = sys.argv[3] if len(sys.argv) > 3 else None
        N = int(END*FPS)
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-']
        if audio: cmd += ['-i', audio, '-c:a', 'aac', '-b:a', '192k']
        cmd += ['-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(N): p.stdin.write(frame(i/FPS)[0].tobytes())
        p.stdin.close(); p.wait()
        cuts = [s[0] for s in SHOTS[1:]]+[END]
        S = {n: a0 for a0, n, _ in SHOTS}
        ev = [[round(S[n]+dt, 2), k, g] for n, dt, k, g in SFX]
        json.dump(dict(cuts=cuts, events=ev), open('info.json', 'w'))
        json.dump(META, open('meta_used.json', 'w'))
        print('fini', round(END, 1), 's', len(SHOTS), 'plans')
