import numpy as np, sherpa_onnx, wave, json, subprocess, re, difflib, unicodedata
import os
S=json.load(open('script.json')); L=S['scenes']
def parse(t):
    spoken=[];words=[]
    for m in re.finditer(r'\{([^|}]*)\|([^}]*)\}([.,?!:]*)|(\S+)',t):
        if m.group(4):
            w=m.group(4); spoken.append(w)
            if w in('?','!',':'): words[-1]['w']+=' '+w
            else: words.append(dict(w=w,sp=[w]))
        else:
            spoken.append(m.group(2)+m.group(3)); words.append(dict(w=m.group(1)+m.group(3),sp=m.group(2).split()))
    return ' '.join(spoken),words
sr=44100; T=0; out=[]; meta=[]
def norm(s): return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
A=os.environ.get('ASR','/home/claude/viet/asr/')+'sherpa-onnx-streaming-zipformer-fr-2023-04-14/'
rec=sherpa_onnx.OnlineRecognizer.from_transducer(tokens=A+'tokens.txt',encoder=A+'encoder-epoch-29-avg-9-with-averaged-model.int8.onnx',
 decoder=A+'decoder-epoch-29-avg-9-with-averaged-model.onnx',joiner=A+'joiner-epoch-29-avg-9-with-averaged-model.int8.onnx',num_threads=2)
def listen(seg):
    y=np.interp(np.arange(int(len(seg)*16000/sr))*sr/16000,np.arange(len(seg)),seg).astype(np.float32)
    s=rec.create_stream()
    for c in (np.zeros(4800,np.float32),y,np.zeros(16000,np.float32)): s.accept_waveform(16000,c)
    s.input_finished()
    while rec.is_ready(s): rec.decode_stream(s)
    hw=[]
    for k,t in zip(rec.tokens(s),rec.timestamps(s)):
        if k.startswith(('▁',' ')) or not hw: hw.append([k.strip('▁ '),max(0,t-.3)])
        else: hw[-1][0]+=k
    return hw
def trim(x,maxp=.42):
    """Coupe les silences du début et de la fin et raccourcit les pauses trop longues."""
    x=x*.8/np.abs(x).max(); nz=np.where(np.abs(x)>.012)[0]; x=x[max(0,nz[0]-400):nz[-1]+1600]
    nz=np.where(np.abs(x)>.012)[0]; keep=np.ones(len(x),bool); m=int(maxp*sr)
    for i in np.where(np.diff(nz)>m)[0]: keep[nz[i]+m//2:nz[i+1]-m//2]=False
    return x[keep]
# Voix des anciennes vidéos du propriétaire, copiée (choisie le 30/12, « essai 1 ») : voix/ref_ancienne.mp3, sans retouche de hauteur ni de débit.
# Secours : Piper « Tom A » si Qwen ne se charge pas.
REF_TEXT=("Il manque plus de deux cents kilos d'uranium, de quoi fabriquer plusieurs bombes atomiques. "
          "Tout commence à Pierrelatte, l'usine qui enrichit l'uranium de la bombe française.")
TAKES=int(os.environ.get('TAKES','2'))
try:
    if os.environ.get('VOIX')=='tom': raise RuntimeError('Tom A demandé')
    import torch, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','voix/ref_ancienne.mp3','ref.wav'],check=True)
    model=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base",device_map="cpu",dtype=torch.float32)
    prompt=model.create_voice_clone_prompt(ref_audio="ref.wav",ref_text=REF_TEXT)
    def take(text,seed):
        torch.manual_seed(seed)
        w,r=model.generate_voice_clone(text=text,language="French",voice_clone_prompt=prompt)
        w=np.asarray(w[0],np.float32)
        return np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-f','f32le','-ac','1','-ar',str(r),'-i','-','-f','f32le','-ar',str(sr),'-'],
            input=w.tobytes(),capture_output=True,check=True).stdout,np.float32).astype(float)
    def say(text):
        best=None
        for k in range(TAKES):
            x=trim(take(text,1+k))
            score=difflib.SequenceMatcher(None,norm(text),norm(''.join(h[0] for h in listen(x))),autojunk=False).ratio()
            rate=len(text)/(len(x)/sr)   # débit normal : environ 12 à 18 caractères par seconde
            score-=.02*max(0,11-rate)+.02*max(0,rate-19)
            print('prise',k+1,round(score,3),round(rate,1),text[:50],flush=True)
            if best is None or score>best[0]: best=(score,x)
        return best[1]
    FILTER='highpass=f=50,acompressor=threshold=-18dB:ratio=2:makeup=1.6,alimiter=limit=0.95'
    print('voix : Qwen',flush=True)
except Exception as e:
    print('voix de secours Tom A :',e,flush=True)
    from piper import PiperVoice, SynthesisConfig
    VOICE=PiperVoice.load(os.environ.get('VOICE','/home/claude/voice/fr_FR-tom-medium/vits-piper-fr_FR-tom-medium/fr_FR-tom-medium.onnx'))
    CFG=SynthesisConfig(length_scale=.79,noise_scale=.6,noise_w_scale=.8)
    def say(text):
        parts=[]
        for sent in re.split(r'(?<=[.?!])\s+',text):
            if not sent: continue
            ch=list(VOICE.synthesize(sent,CFG)); x=np.concatenate([c.audio_float_array for c in ch]); r=ch[0].sample_rate
            x=np.interp(np.arange(int(len(x)*sr/(r*1.05)))*r*1.05/sr,np.arange(len(x)),x)
            parts+=[trim(x),np.zeros(int(.32*sr))]
        return np.concatenate(parts[:-1])
    FILTER='highpass=f=50,rubberband=pitch=0.9,bass=g=4:f=130,treble=g=-1.5:f=5000,acompressor=threshold=-18dB:ratio=2.5:makeup=2,alimiter=limit=0.95'
for sid,t in L:
    spoken,words=parse(t); x=say(spoken)
    gap=.65 if sid in('hook','draw','child') else .45
    meta.append(dict(id=sid,a=T,b=T+len(x)/sr+gap,d=len(x)/sr,words=words)); out+=[x,np.zeros(int(gap*sr))]; T+=len(x)/sr+gap
x=np.concatenate(out+[np.zeros(int(1.2*sr))]); meta[-1]['b']=len(x)/sr; x*=.9/np.abs(x).max()
def save(n,x,r=sr):
    with wave.open(n,'wb') as f: f.setnchannels(1);f.setsampwidth(2);f.setframerate(r);f.writeframes((x*32000).astype(np.int16).tobytes())
save('vo_raw.wav',x)
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','vo_raw.wav','-af',FILTER,'vo.wav'],check=True)
# word timestamps
heard_all=[]; sc=0; st=0
for m in meta:
    seg=x[int(m['a']*sr):int((m['a']+m['d'])*sr)]
    hw=listen(seg)
    heard=' '.join(h[0] for h in hw); heard_all.append((m['id'],heard))
    sp=[(i,norm(p)) for i,w in enumerate(m['words']) for p in w['sp'] if norm(p)]
    hn=[norm(h[0]) for h in hw]
    sm=difflib.SequenceMatcher(None,[p for _,p in sp],hn,autojunk=False)
    anchor={}
    for i,j,n in sm.get_matching_blocks():
        for k in range(n):
            wi=sp[i+k][0]
            if wi not in anchor: anchor[wi]=hw[j+k][1]
    W=m['words']; cl=np.cumsum([0]+[len(w['w'])+2 for w in W])
    pts={0:0.0,len(W):m['d']}
    for i,v in anchor.items():
        if i>0: pts[i]=min(v,m['d'])
    keys=sorted(pts); clean=[keys[0]]
    for k in keys[1:]:
        if pts[k]>pts[clean[-1]] or k==len(W): clean.append(k)
    st+=len(anchor); sc+=len(W)
    for i,w in enumerate(W):
        w['t']=m['a']+float(np.interp(cl[i],[cl[k] for k in clean],[pts[k] for k in clean])); del w['sp']
json.dump(meta,open('meta.json','w'),ensure_ascii=False)
print('total',len(x)/sr,'anchored',st,'/',sc)
for h in heard_all: print(*h)
