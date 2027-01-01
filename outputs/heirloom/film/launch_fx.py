"""Original nonmusical film effects. Render room tone, street noise and prop sounds."""
from pathlib import Path
import sys
import wave
import numpy as np

rate = 48000
rng = np.random.default_rng(516)
mix = np.zeros((rate*132, 2), dtype=np.float32)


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


# Diegetic effects synced to the lanyard, mechanical keys, vehicle motion and UI.
for j in range(0,132,6):
    air(j,min(132-j,9),.0055,-.86)
    air(j,min(132-j,8),.0055,.78)
for start,stop in [(6.2,8),(28.17,36.2),(36.2,44),(56.1,63.15),(66,71),(82,86.9),(121.7,125.75)]:
    street(start,stop-start)
for j in range(9):
    knock(4.1+rng.uniform(.04,.6),rng.uniform(1790,3750),.068,-.44,.041)
for start in [4,11.9,21.85,28.17,36.2,54,63.15,71,82,88,103,115.8,125.75]:
    air(start-.38,.76,.049,-.73)
    air(start-.19,.60,.041,.79)
    knock(start+.03,62,.14,0,.134)
for at in [.45,2.6,6.22,8.05,12.15,16.1,18.76,24.66,25,25.29,31.68,34.62,
           36.5,36.73,40.47,44.08,48.56,56.1,61.99,62.68,72.19,75.66,78,79,80.3,83,84.4,
           86.9,93.09,93.26,99,103.2,104.4,108,115.98,121.8,125.92]:
    knock(at,410,.075,-.21,.028)
    knock(at+.027,941,.047,.25,.009)
for at in np.arange(66,70.7,.17):
    knock(at,635+rng.uniform(-40,40),.021,.52,.011)
for at in [5,10,20,27,47,53,76,102,110,118,124]:
    air(at-.3,.5,.024,-.16)
mix[-rate:] *= np.linspace(1,0,rate)[:,None]
mix = np.tanh(2*mix)
with wave.open(str(Path(sys.argv[1])), 'wb') as f:
    f.setparams((2,2,rate,len(mix),'NONE','not compressed'))
    f.writeframes((mix*31000).astype('<i2').tobytes())
