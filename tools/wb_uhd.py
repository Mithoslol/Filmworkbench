"""Stage 3 (4K): window plan, chain noise offsets and the CPU assembly with blended joins.

Every link is refined in one Deno pass. Its noise is cut from one noise field that covers the whole scene, so the
same scene frame always gets the same noise. The refined latent is decoded in long overlapping windows. Windows and
links are blended, never hard-joined, so there is no visible step every few seconds.
"""
import subprocess
from pathlib import Path
import numpy as np
import wb_latent as L

W,H=3840,2176            # decoded size; the film is cropped to 3840x2160
CROP_TOP=8
WINDOWS=(158,90)         # frames per decode window, on the 17k+5 grid
OVERLAP=22
CONTEXT=L.KONTEXT_BILDER # frames 0..55 of a continuation repeat the previous link
JOIN=17                  # frames blended at the join of two links
EDGE=2                   # frames never used at an inner window edge
RAMP=19
RAM_FACTOR=3             # image stack, colour reference, colour result

def windows(frames,link,size=158):
    """[(first frame, frame count)] for one link. Starts are multiples of 17; a short rest joins the last window."""
    step=size-OVERLAP
    first=0 if not link else 34      # a continuation needs no frame before 39
    out=[]
    while True:
        rest=frames-first
        count=rest if rest<=size+51 else size
        out.append((first,count))
        if count==rest:return out
        first+=step

def noise(frames,link):
    """(first latent token of this link in the scene, latent tokens of the whole scene)."""
    tokens=[L.tokens_fuer_bilder(n) for n in frames]
    total=tokens[0]+sum(t-L.KONTEXT_TOKENS for t in tokens[1:])
    offset=tokens[0]+sum(t-L.KONTEXT_TOKENS for t in tokens[1:link])-L.KONTEXT_TOKENS if link else 0
    return offset,total

def s2_video(path,frames):
    data,meta=L.st_lesen(path)
    v=data['video']
    if v.shape[:4]!=(1,24,L.tokens_fuer_bilder(frames),68) or v.shape[4] not in (120,122):
        raise ValueError(f'Expected a stage 2 latent of 1920x1088 or 1952x1088, got {list(v.shape)}')
    return (v[...,1:-1] if v.shape[4]==122 else v),data['audio'],meta

def crop_s2(path,dest,frames):
    v,audio,meta=s2_video(path,frames)
    L.st_schreiben(str(dest),dict(video=v,audio=audio),meta)

def slice_window(refined,s2,output,ns,frames,first,count):
    """Write the refined window (output/ns_r) and the stage 2 window it takes its colour from (output/ns_s)."""
    gb=L.ram_gb(count,W,H)*RAM_FACTOR
    if (L.ram_frei_gb() or gb)<gb:
        raise ValueError(f'This 4K decode window needs about {gb:.0f} GB free RAM. Free RAM or set "uhd_window": 90 in production.json.')
    r,meta=L.st_lesen(str(refined))
    if r['video'].shape!=(1,24,L.tokens_fuer_bilder(frames),H//16,W//16):
        raise ValueError(f'Unexpected refined latent {list(r["video"].shape)}')
    v,audio,_=s2_video(s2,frames)
    a,b=first//17*5,L.ton_token(first)
    t,k=L.tokens_fuer_bilder(count),L.ton_token(count)
    for name,video,sound in (('_r',r['video'],r['audio']),('_s',v,audio)):
        b0=min(b,sound.shape[-1]-k)   # the sound is not used; keep its length valid
        part=dict(video=video[:,:,a:a+t],audio=sound[...,b0:b0+k])
        if part['video'].shape[2]!=t or part['audio'].shape[-1]!=k:raise ValueError('4K window leaves the latent')
        L.st_schreiben(str(Path(output)/(ns+name)/'clip_00001.safetensors'),part,meta)

def weights(frames,wins):
    """Weight of every window for every frame; inner window edges ramp linearly."""
    out=np.zeros((len(wins),frames),np.float32)
    last=len(wins)-1
    for i,(first,count) in enumerate(wins):
        lo=first if i==0 else first+EDGE
        hi=first+count if i==last else first+count-EDGE
        for x in range(lo,hi):
            out[i,x]=min(1.,(x-lo+1)/RAMP if i else 1.,(hi-x)/RAMP if i<last else 1.)
    return out

class Reader:
    """Decoded YUV 4:2:0 frames of one window, in order."""
    size=W*H*3//2
    def __init__(self,path,first):
        self.next=first;self.proc=None;self.path=path
    def skip_to(self,x):
        while True:
            frame=self.read()
            if self.next>x:return frame
    def read(self):
        if self.proc is None:
            self.proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-threads','4','-i',str(self.path),'-f','rawvideo',
                                        '-pix_fmt','yuv420p','-'],stdout=subprocess.PIPE,bufsize=self.size)
        data=self.proc.stdout.read(self.size)
        if len(data)!=self.size:raise ValueError(f'Too few frames in {self.path}')
        self.next+=1
        return np.frombuffer(data,np.uint8)
    def close(self):
        if self.proc:
            self.proc.stdout.close()
            self.proc.kill()
            self.proc.wait()
            self.proc=None

def blend(a,b,t):
    """(1-t)*a + t*b on 8-bit planes."""
    return np.rint(a*np.float32(1-t)+b*np.float32(t)).clip(0,255).astype(np.uint8)

def link_frames(link,start,reader=Reader):
    """Frames start..end of one link, put together from its decode windows."""
    files=link['files']
    wt=weights(link['frames'],[f[:2] for f in files])
    readers=[reader(f[2],f[0]) for f in files]
    try:
        for x in range(start,link['frames']):
            total=float(wt[:,x].sum())
            if total<=0:raise ValueError(f'Frame {x} has no decode window')
            parts=[]
            for i,(first,count,_) in enumerate(files):
                if wt[i,x]>0:parts.append((wt[i,x]/total,readers[i].skip_to(x)))
                elif x>=first+count:readers[i].close()
            if len(parts)==1:yield parts[0][1]
            else:
                (wa,a),(wb,b)=parts
                yield blend(a,b,wb)
    finally:
        for r in readers:r.close()

def scene_frames(links,reader=Reader):
    """All visible frames of a scene. The last 17 frames of a link blend into the same moment of the next link."""
    tail=[]
    for i,link in enumerate(links):
        source=link_frames(link,CONTEXT-JOIN if i else 0,reader)
        for j,old in enumerate(tail):yield blend(old,next(source),(j+1)/(JOIN+1))
        tail=[]
        keep=JOIN if i<len(links)-1 else 0
        for x,frame in enumerate(source,CONTEXT if i else 0):
            if x>=link['frames']-keep:tail.append(frame)
            else:yield frame

def assemble(links,dest,expected):
    if dest.exists():raise ValueError(f'{dest} exists')
    enc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-s',f'{W}x{H}','-r','24','-i','-',
        '-vf',f'crop={W}:2160:0:{CROP_TOP}','-c:v','libx264','-preset','fast','-crf','12','-pix_fmt','yuv420p','-colorspace','bt709',
        '-color_primaries','bt709','-color_trc','bt709','-color_range','tv',str(dest)],stdin=subprocess.PIPE)
    n=0
    try:
        for frame in scene_frames(links):
            enc.stdin.write(frame.tobytes())
            n+=1
    finally:
        enc.stdin.close()
        code=enc.wait()
    if code or n!=expected:raise ValueError(f'4K scene has {n} of {expected} frames, encoder result {code}')
    return dest
