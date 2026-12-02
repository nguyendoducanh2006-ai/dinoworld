"""Create the original mono Ogg Vorbis sound bank (NumPy and SoundFile).

The checked-in Ogg files are sufficient to build and run the mod. Each recipe
describes the source motion, modal frequencies and duration in seconds.
"""
from pathlib import Path
import json
import zlib
import numpy as np
import soundfile as sf

ASSETS=Path(__file__).resolve().parents[1]/'src/main/resources/assets/dinoworld'
RATE=32000
# event: family, duration, fundamental or noise centre, secondary resonance
RECIPES={
    'step_heavy':('impact',.38,67,290),'step_light':('impact',.15,210,1250),
    'paw':('impact',.21,110,380),'hoof':('knock',.20,250,1150),
    'joint':('ticks',.19,1100,3100),'silt':('grit',.29,230,950),
    'mud':('slosh',.40,180,630),'scrape':('grit',.35,720,2100),
    'stomp':('impact',.53,54,200),'fall':('impact',.69,59,390),
    'antler':('knock',.32,405,1050),'snap':('knock',.14,670,1820),
    'wet_snap':('wetknock',.21,280,800),'beak':('knock',.12,1150,2400),
    'clack':('knock',.15,890,2270),'crush':('wetknock',.34,185,560),
    'tongue':('ticks',.10,1800,3200),'nibble':('ticks',.22,850,2350),
    'chew':('wetknock',.29,210,720),'leaf':('grit',.29,1400,3800),
    'dig':('grit',.47,440,1300),'scale':('friction',.60,780,1920),
    'snow':('grit',.57,1050,2700),'ruffle':('friction',.34,610,1350),
    'brush':('friction',.48,560,1260),'feather':('friction',.32,1350,3600),
    'air':('sweep',.24,410,1800),'rush':('sweep',.31,240,950),
    'claw':('sweep',.19,910,2910),'whip':('sweep',.23,1000,3800),
    'club':('sweep',.35,180,740),'membrane':('flap',.49,160,840),
    'water_drift':('flow',.43,170,480),'water_push':('flow',.43,330,1020),
    'water_cut':('flow',.27,530,1480),'paddle':('slosh',.56,280,1100),
    'water_roll':('slosh',.75,240,900),'surface_out':('spray',.34,600,1950),
    'splash':('spray',.72,410,2400),'submerge':('slosh',.51,210,700),
    'gulp':('bubble',.27,370,920),'suction':('bubble',.39,245,690),
    'spit':('spray',.24,1100,2800),'breath':('breath',.67,385,1130),
    'snort':('breath',.34,270,880),'hiss':('breath',1.1,1900,4100),
    'roar':('voice',1.10,76,530),'roar_long':('voice',1.77,61,450),
    'rasp':('voice',.84,116,740),'rumble':('voice',1.16,59,325),
    'growl':('voice',.91,88,410),'grunt':('voice',.47,108,480),
    'bellow':('voice',1.01,96,580),'resonance':('pipe',1.02,136,500),
    'trumpet':('pipe',.95,285,1030),'howl':('sing',1.67,340,720),
    'song':('sing',1.81,190,460),'chirp':('bird',.21,1030,2400),
    'screech':('bird',.72,720,1950),'click':('ticks',.085,1800,3500),
    'buzz_hover':('buzz',1.0,116,248),'buzz_fly':('buzz',.8,135,270),
    'buzz_fly_fast':('buzz',.6,160,340),'buzz_pass':('pass',.47,171,360),
}
SUBTITLES={
 'step':'step_heavy step_light paw hoof stomp fall mud',
 'call':'roar roar_long rasp rumble growl grunt bellow resonance trumpet howl song chirp screech hiss click',
 'strike':'snap wet_snap beak clack crush antler claw whip club rush',
 'water':'surface_out splash paddle water_roll submerge',
 'wing':'feather membrane buzz_pass buzz_fly buzz_hover buzz_fly_fast',
 'eat':'gulp nibble chew suction',
 'dig':'dig scrape',
}

def render(event,variant):
    mode,duration,freq,colour=RECIPES[event]
    rng=np.random.default_rng(zlib.crc32(f'{event}/{variant}'.encode()))
    n=round(duration*RATE); t=np.arange(n)/RATE; u=t/duration
    pitch=1 if mode=='buzz' else rng.uniform(.96,1.04)
    freq*=pitch
    def band(center, width=.60):
        hz=np.fft.rfftfreq(n,1/RATE)
        response=np.exp(-.5*(np.log2(np.maximum(hz,1)/center)/width)**2)
        wave=np.fft.irfft(np.fft.rfft(rng.normal(size=n))*response,n)
        return wave/(np.std(wave)+1e-9)
    def oscillator(hz):return np.sin(2*np.pi*np.cumsum(np.broadcast_to(hz,(n,)))/RATE)
    def tone(hz,decay):return oscillator(hz)*np.exp(-t*decay)
    def bump(at,width):return np.exp(-.5*((t-at)/width)**2)
    soft=np.maximum(0,np.sin(np.pi*u))
    noise=band(colour)
    if mode in ('impact','knock','wetknock'):
        body=tone(freq*(1+.50*np.exp(-t*28)),8/duration)
        ring=tone(freq*1.61,13/duration)
        y=.76*body+.27*ring+.34*noise*np.exp(-t*19/duration)+.24*band(colour*.42)*np.exp(-t*6/duration)
        if mode=='knock':y+=.34*tone(colour,25/duration)
        if mode=='wetknock':y+=.30*oscillator(freq*(1.2+1.9*u))*bump(duration*.32,.04)
    elif mode in ('grit','ticks','friction'):
        envelope=np.zeros(n)
        count={'grit':30,'ticks':3,'friction':48}[mode]
        for at in rng.uniform(.008,duration*.91,count):
            envelope+=rng.uniform(.2,1)*bump(at,rng.uniform(.0007,.007))
        y=(noise*.60+band(freq)*.33)*(envelope+(.17 if mode!='ticks' else .015))*soft**.65
    elif mode in ('sweep','flap','breath'):
        peak={'flap':.34,'sweep':.69,'breath':.47}[mode]
        y=band(freq)*bump(duration*(peak-.12),duration*.20)+noise*.55*bump(duration*peak,duration*.13)
        if mode=='flap':y+=.58*tone(freq*.68,8)*bump(duration*.32,.04)
        if event=='snort':y*=.65+.35*np.cos(2*np.pi*(21*t+9*t*t))
    elif mode in ('flow','spray','slosh','bubble'):
        y=(band(freq)*.52+noise*(.36 if mode=='spray' else .14))*soft**1.4
        count={'flow':5,'bubble':4,'slosh':10,'spray':42}[mode]
        for at in rng.uniform(.008,duration*.88,count):
            elapsed=np.maximum(t-at,0); pitch0=rng.uniform(.6,2)*freq
            bubble=np.sin(2*np.pi*pitch0*(elapsed+4*elapsed**2))
            tail=rng.uniform(.008,.038)
            y+=bubble*(1-np.exp(-elapsed/.001))*np.exp(-elapsed/tail)*rng.uniform(.13,.47)
        if mode=='spray':y+=noise*np.exp(-t/(duration*.22))*.65
    elif mode in ('voice','sing','pipe','bird'):
        # A changing glottal source and two resonances, with irregular breath.
        wobble=(.026 if mode=='voice' else .008)*np.sin(2*np.pi*(5.1*t+1.5*t*t))
        contour=np.interp(u,[0,.16,.37,.71,1],[.76,1.06,1.12,.93,.64])
        if mode=='bird':contour=np.interp(u,[0,.32,.58,1],[.70,1.24,1.13,.82])
        instantaneous=freq*(contour+wobble);phase=2*np.pi*np.cumsum(instantaneous)/RATE
        y=np.zeros(n)
        for h in range(1,19):
            resonator=.55*np.exp(-.5*((h*freq-colour)/(colour*.28))**2)
            y+=np.sin(h*phase+rng.uniform(-.2,.2))*(1/h**(1.6 if mode=='sing' else 1.05)+resonator*.25)
        if mode=='voice':
            y=y*(.74+.26*np.sin(.51*phase))+.32*band(colour*.78)+.12*noise
        elif mode=='pipe':y+=.12*noise
        else:y+=.045*noise
        y*=soft**(.8 if mode=='voice' else 1.4)
        if event=='roar_long':y*=1+.15*np.sin(2*np.pi*u*2.3)
    else:
        hz=freq*(1+.08*np.sin(np.pi*u)) if mode=='pass' else np.full(n,round(freq*duration)/duration)
        phase=2*np.pi*np.cumsum(hz)/RATE
        y=(np.sin(phase)+.40*np.sin(phase*2)+.25*np.sin(phase*3)+.13*np.sin(phase*5))
        y*=.78+.22*np.cos(2*np.pi*(4 if mode=='buzz' else 2)*u)
        if mode=='pass':y*=soft
    # Remove DC and avoid clicks at both sample boundaries.
    y-=np.mean(y)
    fade=.001 if mode=='buzz' else .004
    y*=np.minimum(1,t/fade)*np.minimum(1,(duration-t)/fade)
    headroom=.32 if event in ('water_drift','breath','tongue','joint') else .77
    return (y*headroom/max(np.max(np.abs(y)),.001)).astype('float32')

def main():
    folder=ASSETS/'sounds'/'creatures';folder.mkdir(parents=True,exist_ok=True)
    subs={key:group for group,keys in SUBTITLES.items() for key in keys.split()}
    bank={}
    for name,(mode,*_) in RECIPES.items():
        files=[]
        for index in range(1,2 if mode=='buzz' else 3):
            stem=f'{name}_{index}'
            sf.write(folder/(stem+'.ogg'),render(name,index),RATE,format='OGG',subtype='VORBIS')
            files.append('dinoworld:creatures/'+stem)
        entry={'sounds':files}
        if name in subs:entry['subtitle']='subtitles.dinoworld.'+subs[name]
        bank[name]=entry
    (ASSETS/'sounds.json').write_text(json.dumps(bank,indent=2)+'\n',encoding='utf8')
    print(len(bank),'sound events,',sum(len(v['sounds']) for v in bank.values()),'samples')

if __name__=='__main__':main()
