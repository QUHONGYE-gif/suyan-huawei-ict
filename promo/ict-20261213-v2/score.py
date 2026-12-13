"""回声 · Original chamber-electronic score for the ICT cut, 48 kHz stereo."""
import json
import subprocess
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).parent
BUILD = ROOT / "build"
BUILD.mkdir(exist_ok=True)
SR = 48000
TL = json.loads((ROOT / "timeline.json").read_text())
SCENES = {s["id"]: s for s in TL["scenes"]}
N = round(TL["total"] * 30) * (SR // 30)
rng = np.random.default_rng(20261213)
tau = 2 * np.pi
score = np.zeros((N, 2), np.float32)
voice = np.zeros(N, np.float32)


def line(scene, number):
    s = SCENES[scene]
    return s["start"] + s["lines"][number]["s"]


def put(at, samples, gain, pan=0):
    i = round(at * SR)
    n = min(len(samples), N-i)
    if n <= 0:
        return
    score[i:i+n, 0] += samples[:n] * gain * np.sqrt(1-pan)
    score[i:i+n, 1] += samples[:n] * gain * np.sqrt(1+pan)


def axis(seconds):
    return np.arange(round(seconds * SR)) / SR


def hz(midi):
    return 440 * 2 ** ((midi-69)/12)


def brushed(at, key, duration, gain, pan):
    # Slowly flexing pitch and independently bowed partials.
    t = axis(duration)
    env = np.sin(np.pi*t/duration)**1.15
    pitch = tau*hz(key)*t + .16*np.sin(tau*.31*t + rng.random()*tau)
    y = np.zeros_like(t)
    for k, amplitude in [(1,.88), (2,.24), (3,.095), (4,.04)]:
        y += amplitude*np.sin(k*pitch+rng.random()*tau + .27*np.sin(k*3.1*t))
    put(at, y*env, gain, pan)


def tine(at, key, gain=.085, pan=0, decay=1.25, metal=.38):
    # Damp the inharmonic modes before the pitched body of the note.
    t = axis(4*decay)
    phase = tau*hz(key)*t
    y = np.sin(phase+.19*np.sin(phase*2.003)*np.exp(-12*t))
    y += metal*np.sin(2.011*phase)*np.exp(-3*t/decay)
    y += .38*metal*np.sin(4.37*phase)*np.exp(-15*t/decay)
    y += .24*np.sin(.997*phase)*np.exp(-t/decay)
    env = (1-np.exp(-t/.005))*np.exp(-t/decay)*np.minimum(1,(4*decay-t)/.06)
    put(at, y*env, gain, pan)


def tap(at, key, level, pan=0):
    t = axis(.41)
    y = np.sin(tau*(hz(key)*t+1.8*(1-np.exp(-t*37))))*np.exp(-14*t)
    y += .24*np.sin(tau*hz(key)*3.28*t)*np.exp(-44*t)
    put(at, y*np.minimum(t/.002,1), level, pan)


def air(at, duration, lo, hi, gain, pan=0):
    t = axis(duration)
    noise = signal.sosfilt(signal.butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),rng.normal(size=len(t)))
    put(at, noise/np.std(noise)*np.sin(t*np.pi/duration)**2, gain, pan)


# The same four notes return with different spacing as a file is re-used.
def motif(at, keys, times, gain=1, length=1):
    for i,(pitch,dt) in enumerate(zip(keys,times)):
        tine(at+dt,pitch,gain*[.10,.077,.067,.085][i%4],[-.28,.18,.42,-.1][i%4],length)


# Low string pedal, open voicings and a changing inner voice. Durations follow the edits.
sections = [
    ("open", [(37,56,63,64), (33,52,59,63)], .86),
    ("pipeline", [(40,52,59,66), (35,54,61,64), (37,56,59,64)], .8),
    ("pain", [(37,49,56,62), (36,47,54,59), (33,52,56,59), (32,47,51,57)], .72),
    ("reveal", [(33,52,59,64,75), (40,51,56,66)], 1.08),
    ("identity", [(37,52,59,63),(35,54,61,68),(33,52,59,63)], .84),
    ("reuse", [(38,54,61,64), (33,52,59,66), (35,54,61,63)], .87),
    ("provenance", [(37,56,59,64), (40,54,59,63), (33,52,61,68)], .97),
    ("estimate", [(40,52,59,66),(35,54,61,68),(37,52,59,63)], .8),
    ("compare", [(38,54,61,64),(35,54,61,66),(37,52,59,63)], .82),
    ("storage", [(33,52,59,64),(40,56,59,66),(38,54,61,68),(35,54,61,64)], .88),
    ("cloud", [(33,52,59,63), (35,54,61,64), (37,52,59,66), (40,56,63,71), (35,54,61,68)], .88),
    ("proof", [(33,52,59,64),(35,51,61,66)], .95),
    ("finale", [(37,52,59,63), (33,52,59,68), (40,52,59,66,68)], 1.08),
]
for name, harmonies, level in sections:
    sc=SCENES[name]
    length=sc['duration']/len(harmonies)
    for j,chord in enumerate(harmonies):
        start=sc['start']+length*j
        for k,key in enumerate(chord):
            brushed(max(0,start-1.15)+.073*k,key,length+2.2,
                    level*[.087,.05,.039,.024,.014][k],[0,-.52,.55,-.31,.36][k])
        if name in ('pipeline','identity','reuse','cloud','proof','provenance','storage','compare'):
            # Interleaved mallets in a 3+2+2 pattern, resting on alternate phrases.
            for rep in range(2):
                for i,(slot,degree) in enumerate([(0,0),(2,2),(3,1),(5,3),(6,2)]):
                    if (i==1 and rep==0) or (i==4 and j%2):
                        continue
                    beat=start+(7*rep+slot)*length/14
                    pitch=chord[degree]+(12 if degree==0 else 0)
                    if i==0:
                        tap(beat,pitch-12,.106)
                    else:
                        tine(beat,pitch,.042 if i!=2 else .056,(-1)**(i+rep)*.46,.29,.25)

motif(.45,[73,80,75,76],[0,1.05,2.05,3.3],.96,1.7)
motif(9.3,[68,71,75,76],[0,.85,2.2,3.7],.74)
for i,key in enumerate([64,71,75]):
    at=line('pipeline',2)+i*1.91
    air(at-.32,.56,610,2330,.006,(i-1)*.42)
    tine(at,key,.103,(i-1)*.52)
for i in range(8):
    tap(31.48+i*.55,64 if i%2 else 57,.053,(-1)**i*.29)
for i in range(4):
    tap(line('pain',2)+.42+i*.55,49-i,.096,-.42+i*.28)
for i in range(4):
    air(line('pain',4)+1.05+i*.5,.14,1150,4950,.018,.48*(-1)**i)
air(54.02,1.42,230,2010,.026)
air(55.85,2.62,440,5100,.015)
hit=SCENES['reveal']['start']+2.5
tap(hit,33,.28)
motif(hit,[57,64,71,75,76],[0,.09,.21,.35,.55],1.34,2.15)
motif(63.45,[76,75,68,71],[0,.74,1.9,3.14],.68)
motif(71.5,[61,68,63,64],[0,.09,.25,.49],1.0)
motif(88.46,[73,80,76],[0,.19,.42],.95)
for i,key in enumerate([61,64,71]):
    tine(94.6+i*.56,key,.087,.54*(i-1),.66)
air(105.94,2.15,290,2100,.009)
motif(111.05,[76,75,80,73],[0,.55,1.28,2.02],.71)
motif(117.22,[68,71,75,76],[0,.63,1.37,2.83],.95,1.5)
# Small pitch pairs connect the two ends of an interval.
motif(line('estimate',1),[64,71,75,76],[0,1.1,2.2,3.45],.76)
for i,key in enumerate([64,68,71,75,76,80]):
    tine(line('estimate',2)+.24*i,key,.046,-.5+.2*i,.38)
air(line('estimate',2)+2.25,1.82,860,3160,.005)
motif(line('compare',0),[64,71],[.42,2.09],.8)
motif(line('compare',1),[61,68,75],[.47,1.07,3.2],.76)
tap(line('compare',2)+.82,49,.1)
motif(line('storage',0),[73,80,75,76],[0,.8,1.18,2.05],.74)
for i,key in enumerate([64,71,78]):
    tine(line('storage',1)+1.14+i*.64,key,.068,-.43+i*.38,.7)
motif(line('storage',2),[63,66,71],[1.8,2.8,4.31],.6)
air(line('storage',3)+1.33,1.8,290,1340,.009)
motif(line('storage',4),[61,68,63,64],[.23,.42,.84,1.88],.77)
proof=SCENES['proof']['start']
finale=SCENES['finale']['start']
for i,(dt,key) in enumerate([(1,61),(6,68),(10.75,75),(16.5,64),(18.2,71),(19.8,76)]):
    at=SCENES['cloud']['start']+dt
    air(at-.36,.52,580,2790,.005,.35)
    tine(at,key,.091,-.34 if i==1 else .32,.91)
motif(SCENES['cloud']['start']+23.806,[80,76,73],[0,1.04,1.96],.82)
for i in range(8):
    tap(proof+7.446+i*.294, [64,68,71,73,75,76,80,83][i],.042,-.3+.09*i)
motif(proof+9.936,[66,71,75],[0,.16,.36],.96,1.38)
motif(finale+.216,[61,68,63,64],[0,1.1,2.1,3.28],1.08,1.69)
air(finale+5.596,1.66,260,1500,.012)
motif(finale+6.976,[69,71,76],[0,.61,1.42],.9)
motif(line('finale',2),[64,71,78,80],[0,.41,1.15,2.08],1.08,1.51)

# Diffuse acoustic tail and quiet cross-channel reflections.
for delay,gain in [(.189,.096),(.392,.102),(.692,.061)]:
    d=round(delay*SR)
    score[d:]+=score[:-d,::-1]*gain
for ch in range(2):
    t=axis(2.9)
    impulse=rng.normal(size=len(t))*np.exp(-t*2.4)*np.minimum(1,t/.032)
    impulse=signal.sosfilt(signal.butter(2,3500,fs=SR,output='sos'),impulse)
    impulse=(impulse/np.linalg.norm(impulse)).astype('f')
    score[:,ch]+=.26*signal.oaconvolve(score[:,ch],impulse)[:N]
score[:SR]*=np.linspace(0,1,SR)[:,None]
score[-2*SR:]*=np.linspace(1,0,2*SR)[:,None]**1.35
score*=.084/np.sqrt(np.mean(score**2))
wavfile.write(BUILD/'score.wav',SR,score)
# Give the spoken brand name room over the logo chord.
duck=np.ones(N,np.float32)
for ln in TL['lines']:
    data=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(ROOT/'voice'/ln['clip']),
         '-ac','1','-ar',str(SR),'-af','highpass=f=80,acompressor=threshold=0.12:ratio=2.4:attack=14:release=130','-f','f32le','-'])
    clip=np.frombuffer(data,dtype='<f4')
    assert abs(len(clip)/SR-ln['duration']) < .12
    i=round(ln['start']*SR)
    voice[i:i+len(clip)]+=clip*.136/np.sqrt(np.mean(clip**2))
    a=i-round(.24*SR)
    b=min(N,i+len(clip)+round(.48*SR))
    t=np.arange(a,b)
    bed = .24 if ln["clip"] == "reveal_0.mp3" else .46
    envelope=np.interp(t,[a,i,i+len(clip)-.15*SR,b],[1,bed,bed,1])
    duck[a:b]=np.minimum(duck[a:b],envelope)
mix=voice[:,None]+score*duck[:,None]
print('score RMS',np.sqrt(np.mean(score**2)), 'voice',np.sqrt(np.mean(voice**2)), 'peak',np.max(np.abs(mix)))
wavfile.write(BUILD/'mix.wav',SR,(.91*np.tanh(mix*1.17)).astype('f'))
