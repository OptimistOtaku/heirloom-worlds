"""Original nonmusical film effects. Render room tone, street noise and prop sounds."""
from pathlib import Path
import sys
import wave
import numpy as np

rate = 48000
rng = np.random.default_rng(516)
mix = np.zeros((rate*174, 2), dtype=np.float32)


def place(at, signal, pan=0):
    start = round(at*rate)
    block = mix[start:start+len(signal)]
    x = signal[:len(block)]
    block[:, 0] += x*np.sqrt(.5-pan*.46)
    block[:, 1] += x*np.sqrt(.5+pan*.46)


def time(length):
    return np.arange(round(length*rate))/rate


def noise(t, cutoff):
    n = round(len(t)*cutoff/rate)+2
    return np.interp(t*cutoff, np.arange(n), rng.normal(size=n))


def air(at, length, level, pan):
    t = time(length)
    place(at, (noise(t, 220)+.23*noise(t, 1300)+.04*noise(t, 7000))
          * np.sin(np.pi*t/length)**1.2 * level, pan)


def knock(at, freq, level, pan=0, decay=.06):
    t = time(.4)
    hit = (np.sin(2*np.pi*freq*t) + .38*np.sin(2*np.pi*freq*2.72*t)
           + .25*np.sin(2*np.pi*freq*4.12*t))
    x = hit*np.exp(-t/decay)*(1-np.exp(-1900*t))+.56*noise(t,6500)*np.exp(-t/.008)
    place(at, x*level, pan)
    place(at+.047, x*level*.12, -pan)


def street(at, length):
    t = time(length)
    envelope = np.minimum(1, np.minimum(t, length-t)*2)
    speed = 85+18*np.sin(t*.65)+7*t/length
    phase = np.cumsum(speed)*2*np.pi/rate
    gain = (.4+.6*np.sin(t*np.pi/length)**3)*envelope
    engine = (.64*np.sin(phase)+.26*np.sin(phase*2)+.1*np.sin(phase*3))
    place(at, gain*(.078*engine+.016*noise(t,1900)+.036*noise(t,205)), .78-1.56*t/length)
    for i in range(2):
        air(at+i*.4,length-.5,.014,(-1)**i)
    for p in np.arange(.35,length-.3,1.9):
        knock(at+p,112,.061,.2)


# Physical effects only. Keep the captioned cut usable in a noisy venue.
for a,b in [(0,6),(18,24),(32,38),(38,45),(45,52),(65,71),(71,81),(81,87),
            (115,123),(131,137),(137,145),(167,174)]:
    street(a,b-a)
for start in range(0,174,5):
    air(start,min(174-start,8),.008,-.6)
    air(start,min(174-start,7),.008,.65)
for a,b in [(6,18),(52,65),(94,100),(125,131),(161,167)]:
    for second in range(a,b):
        knock(second+.52,1091 if second%2 else 936,.044,.23,.009)
        knock(second+.543,630,.024,.19,.012)
for at,p in [(6,.6),(12,-.56),(52,0),(58,-.48),(94,0),(125,0),(161,.55)]:
    t=time(.25)
    place(at+.07,.16*np.sin(2*np.pi*(302*t+610*t*t))*np.exp(-t*21)*(1-np.exp(-160*t)),p)
    air(at,.27,.036,p)
    air(at+.52,.72,.016,p)
for at in [6,12,18,24,31,38,45,52,58,65,71,81,87,94,100,107,115,125,131,137,145,152,161,167]:
    air(at-.3,.69,.035,-.47)
    air(at-.27,.67,.035,.5)
    knock(at+.014,72,.17,decay=.11)
for j in range(8):
    knock(29.2+j*.24,220+j*12,.119,(j%4-1.5)*.36)
for at in [24.3,24.65,25.01,28.23,28.62,28.96]:
    air(at,.34,.05,.3)
    knock(at+.2,178,.065)
for at in [45.2,45.75,76.72,77.04,79.66,80.4,100.29,107.2,116.67,118.95,123.12,131,137,145,152,154.45,154.86,155.23]:
    knock(at,881,.09,0,.012)
    knock(at+.056,462,.112,0,.024)
for at in np.arange(87.2,92,.167):
    knock(at,544,.033,.03,.012)
air(108.3,2.9,.057,-.45)
air(109.5,2.3,.045,.46)
for a,b,p in [(153.1,158.4,-.38),(153.1,155.28,.43)]:
    for at in np.arange(a,b,.18):
        knock(at,178+rng.normal()*12,.09,p,.027)
        knock(at+.048,533,.04,p,.013)
air(155.23,.84,.043,-.4)
knock(156.02,342,.12,-.45,.042)
knock(155.32,97,.178,.42,.061)
mix[-rate:] *= np.linspace(1,0,rate)[:,None]
mix = np.tanh(2*mix)
with wave.open(str(Path(sys.argv[1])), 'wb') as f:
    f.setparams((2,2,rate,len(mix),'NONE','not compressed'))
    f.writeframes((mix*31000).astype('<i2').tobytes())
