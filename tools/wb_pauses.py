"""Find the pauses in a finished film, show them to a reviewer, and shorten the ones that run empty.

  wb_pauses.py list FILM --report transcript.json --out DIR      pictures and lines around every pause of 2 s or more
  wb_pauses.py trim FILM --report transcript.json --remove 63.0-67.8 [--remove ...] --out NEW.mp4

The report comes from wb_speech.py. A stretch may only be removed if it has no speech and ends up at a hard cut
that is already there, so no new jump appears. The film itself is never changed.
"""
import argparse
import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np
from wb_receipt import ff,load,save,sha

FPS=24
SIZE=(64,36)

def hard_cuts(gray):
    """First frame of every new shot. A cut differs far more than the frames around it."""
    d=np.abs(np.diff(gray.astype(np.float32),axis=0)).reshape(len(gray)-1,-1).mean(1)
    out=[]
    for i,v in enumerate(d):
        near=np.concatenate([d[max(0,i-8):i],d[i+1:i+9]])
        if v>8 and v>4*(np.median(near)+.5):out.append(i+1)
    return out

def speech(report):
    return sorted((w['start'],w['end'],w['word'].strip()) for s in report['transcript'].get('segments',[]) for w in s.get('words',[]))

def line(words,i,step):
    """The words that belong together with word i, reading backwards or forwards."""
    out=[words[i][2]]
    while 0<=i+step<len(words):
        a,b=(words[i+step],words[i]) if step<0 else (words[i],words[i+step])
        if b[0]-a[1]>1:break
        i+=step
        out=[words[i][2],*out] if step<0 else [*out,words[i][2]]
    return ' '.join(out)

def find(words,duration,cuts,least=2.):
    """Pauses with the line before and after. Word times can be up to a second off."""
    marks=[0,*(w[1] for w in words)],[*(w[0] for w in words),duration]
    out=[]
    for i,(a,b) in enumerate(zip(*marks)):
        if b-a<least:continue
        out.append(dict(number=len(out)+1,start=round(a,1),end=round(b,1),seconds=round(b-a,1),
                        before=line(words,i-1,-1) if i else '',after=line(words,i,1) if i<len(words) else '',
                        cuts=[round(c/FPS,1) for c in cuts if a-2<=c/FPS<=b+2]))
    return out

def plan(remove,cuts,words,frames):
    """Frame ranges to drop. Raises if a range has speech in it or would make a new jump."""
    out=[]
    for start,end in sorted(remove):
        a,b=round(start*FPS),round(end*FPS)
        inside=[c for c in cuts if a<=c<=b]
        if not inside:
            near=[c for c in cuts if min(abs(c-a),abs(c-b))<=8]
            if len(near)==1:
                inside=near
                a,b=(near[0],b) if abs(near[0]-a)<abs(near[0]-b) else (a,near[0])
        if not 0<a<b<frames:raise ValueError(f'{start}-{end}: not inside the film')
        if not inside:raise ValueError(f'{start}-{end}: no hard cut there, so removing it would make a jump')
        if len(inside)>1:raise ValueError(f'{start}-{end}: that would remove a whole shot')
        if any(x*FPS<b+2 and y*FPS>a-2 for x,y,_ in words):raise ValueError(f'{start}-{end}: someone is speaking')
        if out and a<=out[-1][1]:raise ValueError(f'{start}-{end}: overlaps the one before')
        out.append((a,b))
    return out

def kept(ranges,frames):
    edges=[0,*(x for r in ranges for x in r),frames]
    return list(zip(edges[::2],edges[1::2]))

def join_audio(sound,parts,rate=48000):
    """Keep the parts; blend 30 ms at each join. Length is exactly the kept frames."""
    n,h=rate//FPS,rate//66
    out=np.zeros((sum(b-a for a,b in parts)*n,sound.shape[1]),np.float32)
    ramp=np.linspace(0,np.pi/2,2*h)[:,None]
    at=0
    for k,(a,b) in enumerate(parts):
        left,right=h*(k>0),h*(k<len(parts)-1)
        piece=sound[a*n-left:b*n+right].copy()
        if left:piece[:2*h]*=np.sin(ramp)
        if right:piece[-2*h:]*=np.cos(ramp)
        out[at*n-left:at*n-left+len(piece)]+=piece
        at+=b-a
    return out

def read(film):
    w,h=SIZE
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(film),'-vf',f'scale={w}:{h}','-pix_fmt','gray','-f','rawvideo','-'])
    return np.frombuffer(raw,np.uint8).reshape(-1,h,w)

def listing(film,report,out):
    words=speech(report)
    gray=read(film)
    found=find(words,len(gray)/FPS,hard_cuts(gray))
    out.mkdir(parents=True)
    for p in found:
        start=max(0,p['start']-1.5)
        length=min(len(gray)/FPS,p['end']+1.5)-start
        p.update(sheet=f"pause_{p['number']:02}.jpg",first_picture=round(start,1),seconds_per_picture=.5)
        # A long stretch without dialogue can exceed the JPEG dimension limit.
        # Page the pictures, keeping the pause and its cut times together.
        pages=[]
        offset=0
        while offset<length:
            # Keep a short remainder on the last page.
            duration=length-offset if length-offset<=33 else 32
            name=p['sheet'] if not offset else f"pause_{p['number']:02}_{len(pages)+1:03}.jpg"
            rows=-(-(int(duration*2)+1)//4)
            pages.append(dict(sheet=name,first_picture=round(start+offset,1)))
            ff('-ss',f'{start+offset:.3f}','-t',f'{duration:.3f}','-i',film,'-vf',f'fps=2,scale=480:-2,tile=4x{rows}','-frames:v','1','-q:v','3',out/name)
            offset+=duration
        if len(pages)>1:p['pages']=pages
    save(out/'pauses.json',dict(film_sha=sha(film),pauses=found))
    for p in found:print(f"{p['number']:2} {p['start']}-{p['end']} ({p['seconds']} s) {p['before']!r} -> {p['after']!r} cuts {p['cuts']}")

def trim(film,report,remove,out):
    gray=read(film)
    ranges=plan(remove,hard_cuts(gray),speech(report),len(gray))
    parts=kept(ranges,len(gray))
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(film),'-ac','2','-ar','48000','-f','f32le','-'])
    sound=np.frombuffer(raw,np.float32).reshape(-1,2)
    need=len(gray)*48000//FPS
    sound=np.pad(sound[:need],((0,max(0,need-len(sound))),(0,0)))
    pick='+'.join(f'between(n,{a},{b-1})' for a,b in parts)
    with tempfile.TemporaryDirectory() as tmp:
        track=Path(tmp)/'sound.wav'
        with wave.open(str(track),'wb') as w:
            w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000)
            w.writeframes((np.clip(join_audio(sound,parts),-1,1)*32767).astype('<i2').tobytes())
        ff('-i',film,'-i',track,'-map','0:v','-map','1:a','-vf',f"select='{pick}',setpts=N/({FPS}*TB)",'-r',FPS,
           '-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709',
           '-c:v','libx264','-preset','slow','-crf','14','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',out)
    done=sum(b-a for a,b in parts)
    if len(read(out))!=done:raise ValueError('Wrong number of frames')
    save(Path(str(out)+'.trim.json'),dict(film_sha=sha(film),removed_frames=ranges,frames=done))
    print(f'{len(gray)/FPS:.1f} s -> {done/FPS:.1f} s')

def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command',choices=('list','trim'))
    p.add_argument('film',type=Path)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--remove',action='append',default=[],help='seconds, for example 63.0-67.8')
    a=p.parse_args()
    if a.out.exists():raise ValueError(f'{a.out} already exists')
    report=load(a.report)
    if report.get('file_sha')!=sha(a.film):
        raise ValueError(f'{a.report} was made from another file. Run wb_speech.py on {a.film} first.')
    if a.command=='list':return listing(a.film,report,a.out)
    if not a.remove:p.error('trim needs --remove')
    trim(a.film,report,[tuple(map(float,r.split('-'))) for r in a.remove],a.out)

if __name__=='__main__':main()
