"""Voiceover, music, sound effects and cue times.  Writes build/*.wav, build/cues.json, output/*.srt
Usage: python3 src/audio.py <kokoro.onnx> <voices.bin>"""
import json, sys, os, re, hashlib
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR = 24000; DUR = 60.0; N = int(SR*DUR)
os.makedirs('build/seg', exist_ok=True); os.makedirs('output', exist_ok=True)
VOICE = 'af_heart'

# Text in {braces} is raw phonemes, for Malay names and spelled-out letters.
# (cue id, caption, spoken, speed, earliest start or gap after previous "+x")
L = [
 ('ask','Looking for new property developments…','Looking for new property developments,',.92,'0.7'),
 ('area','in the area of','in the area of',.95,'5.35'),
 ('sepang','Sepang,','{səpˈɑŋ},',.88,'+.02'),
 ('cyberjaya','Cyberjaya,','{sˌaɪbəɹdʒˈɑjə},',.92,'+.1'),
 ('warisan','Kota Warisan,','{kˈoʊtə wɑɹˈisɑn},',.92,'+.1'),
 ('putrajaya','Putrajaya,','{pˌutɹədʒˈɑjə},',.92,'+.1'),
 ('labu','Labu,','{lˈɑbu},',.88,'+.1'),
 ('jenderam','Jenderam Hilir,','{dʒˌɛndəɹˈɑm hˈilɪɹ},',.92,'+.1'),
 ('puchong','Puchong','{pˈutʃɔŋ},',.88,'+.1'),
 ('kl','and selected locations across KL and Klang Valley?','and selected locations across {kˌeɪˈɛl} and {klˈɑŋ} Valley?',1.0,'+.1'),
 ('hi','Hi, I am the Real Estate Negotiator, REN,','Hi! I am the Real Estate Negotiator, {ˈɑɹ}, {ˈi}, {ˈɛn},',.98,'17.5'),
 ('yuniza','Yuniza,','{junˈizə},',.9,'+.12'),
 ('ys','or you can call me YS.','or you can call me {wˌaɪ ˈɛs}!',.92,'+.35'),
 ('job','My job includes assisting homebuyers and property investors','My job includes assisting home buyers and property investors',.92,'25.6'),
 ('opps','with new property opportunities,','with new property opportunities,',.92,'+.08'),
 ('fit','property selection and affordability guidance,','property selection, and affordability guidance,',.95,'33.7'),
 ('inside','project information and exclusive viewings,','project information, and exclusive viewings,',.95,'38.7'),
 ('journey','and guidance throughout the property purchase journey.','and guidance throughout the property purchase journey.',.9,'43.7'),
 ('well','Well, I am','Well, I am',.9,'49.6'),
 ('committed','committed,','committed,',.88,'+.05'),
 ('professional','professional,','professional,',.88,'+.2'),
 ('reliable','reliable.','reliable.',.88,'+.2'),
 ('tag','Connecting People Through Properties.','Connecting People, Through Properties.',.88,'+.45'),
]
LIMIT = {'ask':5,'kl':17,'ys':25,'opps':33,'fit':38,'inside':43,'journey':49,'tag':57}

_k = None
def say(text, speed):
    global _k
    f = 'build/seg/'+hashlib.md5(f'{VOICE}{text}{speed}'.encode()).hexdigest()+'.wav'
    if not os.path.exists(f):
        if _k is None:
            from kokoro_onnx import Kokoro
            _k = Kokoro(sys.argv[1], sys.argv[2])
        ph = ''
        for p in re.split(r'(\{.*?\})', text):
            if p.startswith('{'): ph += p[1:-1]
            elif p.strip(' ,.!?') == '': ph += p
            else: ph += (' ' if p[0]==' ' else '') + _k.tokenizer.phonemize(p,'en-us').strip() + (' ' if p[-1]==' ' else '')
        a, sr = _k.create(ph, voice=VOICE, speed=speed, is_phonemes=True, trim=False)
        assert sr == SR
        env = np.convolve(np.abs(a), np.ones(240)/240, 'same'); on = np.where(env > .006)[0]
        a = a[max(0,on[0]-480):on[-1]+1200].copy()
        a[:120] *= np.linspace(0,1,120); a[-600:] *= np.linspace(1,0,600)
        sf.write(f, a, SR)
    return sf.read(f)[0]

voice = np.zeros(N); cues = {}; t = 0
for cid, cap, text, speed, at in L:
    a = say(text, speed)
    t = t+float(at) if at[0]=='+' else float(at)
    end = t+len(a)/SR
    if cid in LIMIT: assert end <= LIMIT[cid], (cid, end, LIMIT[cid])
    i = int(t*SR); voice[i:i+len(a)] += a
    cues[cid] = [round(t,3), round(end,3)]; t = end
json.dump(cues, open('build/cues.json','w'), indent=1)
for c,v in cues.items(): print(f'{c:13}{v[0]:6.2f} {v[1]:6.2f}')

# ---- subtitles
def ts(x): m=int(round(x*1000)); return f'{m//3600000:02}:{m//60000%60:02}:{m//1000%60:02},{m%1000:03}'
G = [['ask'],['area','sepang','cyberjaya'],['warisan','putrajaya','labu'],['jenderam','puchong'],['kl'],['hi','yuniza'],['ys'],['job'],['opps'],['fit'],['inside'],['journey'],['well','committed','professional','reliable'],['tag']]
C = {l[0]:l[1] for l in L}
with open('output/meet-ys.srt','w') as f:
    for n,g in enumerate(G,1): f.write(f"{n}\n{ts(cues[g[0]][0])} --> {ts(cues[g[-1]][1]+.15)}\n{' '.join(C[c] for c in g)}\n\n")

# ---- music: original, C major, 96 bpm = 2.5 s bars, 24 bars
rng = np.random.default_rng(4); BEAT = .625
hz = lambda m: 440*2**((m-69)/12)
music = np.zeros(N+SR*4)
def add(buf, t, s, g=1):
    i=int(t*SR); s=s[:len(buf)-i]; buf[i:i+len(s)] += s*g
def pluck(m, d=1.3):
    x=np.arange(int(d*SR))/SR; f=hz(m)
    return sum(np.sin(2*np.pi*f*h*x)*np.exp(-x*(3+2.2*h))/h**1.4 for h in (1,2,3,4,5))*np.minimum(1,x/.004)
def pad(ms, d):
    x=np.arange(int(d*SR))/SR; e=np.minimum(1,x/.5)*np.minimum(1,(d-x)/.6)
    return e*sum(np.sin(2*np.pi*hz(m)*r*x) for m in ms for r in (.998,1.002))/len(ms)
def bass(m, d=.55):
    x=np.arange(int(d*SR))/SR; return (np.sin(2*np.pi*hz(m)*x)+.3*np.sin(4*np.pi*hz(m)*x))*np.exp(-x*4)*np.minimum(1,x/.008)
hp=butter(4,5000,'hp',fs=SR,output='sos')
def shake(): x=np.arange(int(.09*SR))/SR; return sosfilt(hp,rng.normal(size=len(x)))*np.exp(-x*55)
def kick(): x=np.arange(int(.22*SR))/SR; return np.sin(2*np.pi*(48*x+ 5*(1-np.exp(-x*30))))*np.exp(-x*16)
CH={'C':(48,[60,64,67,72]),'G':(43,[59,62,67,71]),'Am':(45,[60,64,69,72]),'F':(41,[60,65,69,72])}
for bar in range(24):
    t0=bar*2.5
    last=bar>=22
    r,ch=CH['C' if last else ['C','G','Am','F'][bar%4]]
    if bar==23: break
    add(music,t0,pad(ch[:3],4.6 if last else 2.9),.10)
    if last:
        for i,m in enumerate([60,64,67,72,76,84]): add(music,t0+i*.09,pluck(m,3),.2)
        add(music,t0,bass(36,2.5),.3); break
    for i,s in enumerate([0,2,1,3,2,1,3,2]): add(music,t0+i*BEAT/2+(.012 if i%2 else 0),pluck(ch[s]+(12 if i in(3,6) else 0)),.15 if i%2 else .2)
    if bar>=2:
        for b in (0,1.5,2): add(music,t0+b*BEAT,bass(r),.28)
        for i in range(8): add(music,t0+i*BEAT/2,shake(),.03 if i%2==0 else .055)
    if bar>=6:
        for b in (0,2): add(music,t0+b*BEAT,kick(),.3)
ir=rng.normal(size=int(.9*SR))*np.exp(-np.arange(int(.9*SR))/SR*6); ir/=np.sqrt((ir**2).sum())
music=music[:N]; music=music+.22*fftconvolve(music,ir)[:N]
music*=np.minimum(1,np.arange(N)/SR/.4)*np.minimum(1,(DUR-np.arange(N)/SR)/1.2)

# ---- effects
sfx=np.zeros(N)
def pop(f=620): x=np.arange(int(.12*SR))/SR; return np.sin(2*np.pi*(f*x+900*x*x))*np.exp(-x*38)*np.minimum(1,x/.002)
def tick(): x=np.arange(int(.08*SR))/SR; return (np.sin(2*np.pi*2100*x)+.5*np.sin(2*np.pi*3300*x))*np.exp(-x*75)
def chime(ms): 
    o=np.zeros(int(1.6*SR))
    for i,m in enumerate(ms): add(o,i*.08,pluck(m,1.4))
    return o
def whoosh(d=.5):
    n=int(d*SR); x=rng.normal(size=n); x=sosfilt(butter(2,[400,2400],'bp',fs=SR,output='sos'),x); return x*np.sin(np.pi*np.arange(n)/n)**2
for i,c in enumerate(['sepang','cyberjaya','warisan','putrajaya','labu','jenderam','puchong','kl']): add(sfx,cues[c][0],pop(520+30*i),.35)
for s in (5,17,25,33,38,43,49): add(sfx,s-.25,whoosh(),.16)
for x in (34.0,34.6,35.2): add(sfx,x,tick(),.16)
add(sfx,cues['yuniza'][0]-.1,whoosh(.35),.14)
for i,x in enumerate((44.0,45.0,46.0)): add(sfx,x,pop(560+60*i),.22)
add(sfx,47.1,chime([79,84,88]),.16)
for c in ('committed','professional','reliable'): add(sfx,cues[c][0],pop(700),.16)

# ---- mix: music ducks under speech
env=np.zeros(N)
for a,b in cues.values(): env[int(max(0,a-.15)*SR):int((b+.25)*SR)]=1
w=int(.3*SR); env=np.convolve(np.pad(env,w,'edge'),np.hanning(w)/np.hanning(w).sum(),'same')[w:-w]
v=voice/np.abs(voice).max()*.85; mu=music/np.abs(music).max()
sf.write('build/mix.wav', v+mu*(.42-.29*env)+sfx*.8, SR, subtype='FLOAT')
sf.write('build/mix_novoice.wav', mu*.42+sfx*.8, SR, subtype='FLOAT')
sf.write('build/voice.wav', v, SR)
