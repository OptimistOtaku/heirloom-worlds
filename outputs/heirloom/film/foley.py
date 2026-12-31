"""Original nonmusical film effects. Render room tone, street noise and prop sounds."""
from pathlib import Path
import sys
import wave
import numpy as np

rate = 48000
rng = np.random.default_rng(516)
mix = np.zeros((rate*150, 2), dtype=np.float32)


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


for a, b in [(0,5),(14,20),(37,44),(50,56),(90,99),(126,138),(144,150)]:
    street(a,b-a)
for start in range(0,150,5):
    air(start,min(150-start,8),.008,-.6)
    air(start,min(150-start,7),.008,.65)
for a,b in [(5,14),(20,37),(44,50),(63,70),(120,126),(138,144)]:
    for second in range(a,b):
        knock(second+.52,1091 if second%2 else 936,.044,.23,.009)
        knock(second+.543,630,.024,.19,.012)
for at,p in [(5,-.6),(10,.6),(20,0),(26,.45),(44,-.5),(63,0),(120,.5),(138,-.6)]:
    t=time(.25)
    place(at+.07,.196*np.sin(2*np.pi*(301*t+610*t*t))*np.exp(-t*21)*(1-np.exp(-160*t)),p)
    air(at,.27,.04,p)
    air(at+.46,.71,.018,p)
for i in range(6):
    knock(32.4+i*.18,205+i*9,.154,.27*(i-2.5))
for at in [14,31,37,50,56,63,70,82,90,99,108,120,126,132,138,144]:
    air(at-.35,.74,.044,-.5)
    air(at-.26,.57,.041,.48)
    knock(at+.017,69,.21,decay=.106)
for at in [15.5,16.1,73,76,79,82,90,99,111,111.48,111.96]:
    knock(at,881,.09,0,.009)
    knock(at+.058,462,.134,0,.024)
for a,b,p in [(109.5,116.35,-.38),(109.47,112.17,.43)]:
    for at in np.arange(a,b,.21):
        knock(at,178+rng.normal()*12,.09,p,.027)
        knock(at+.048,533,.04,p,.013)
air(112.25,1.08,.05,-.4)
knock(113.3,342,.13,-.45,.042)
knock(112.27,97,.23,.42,.061)
mix[-rate:] *= np.linspace(1,0,rate)[:,None]
mix = np.tanh(2*mix)
with wave.open(str(Path(sys.argv[1])), 'wb') as f:
    f.setparams((2,2,rate,len(mix),'NONE','not compressed'))
    f.writeframes((mix*31000).astype('<i2').tobytes())
