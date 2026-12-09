"""Local receipts for portable Filmworkbench jobs."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

def sha(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def load(path):
    return json.loads(Path(path).read_text('utf-8-sig'))

def save(path,data):
    path=Path(path)
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(data,indent=2,ensure_ascii=False,default=str)+'\n','utf8')
    for attempt in range(50):
        try:
            tmp.replace(path)
            return
        except PermissionError:  # Windows: another command is reading the file right now
            if attempt==49:raise
            time.sleep(.1)

def post(path,sources,params,**kwargs):
    bundle=Path(str(path)+'.provenance')
    bundle.mkdir(exist_ok=True)
    save(bundle/'receipt.json',dict(output=sha(path),inputs={str(p):sha(p) for p in sources},
                                    settings=params,**kwargs))
    return True

def ff(*args):
    cmd=['ffmpeg','-n','-nostdin','-v','error',*map(str,args)]
    subprocess.run(cmd,check=True)
    if Path(__file__).with_name('provenance.py').is_file():
        import provenance
        if not provenance.ffmpeg(cmd,script=__file__):
            raise ValueError('Missing ffmpeg provenance')
    post(args[-1],[args[i+1] for i,v in enumerate(args) if v=='-i'],cmd)

def probe(path,n,w,h,audio=True):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
    streams={s['codec_type']:s for s in info['streams']}
    v=streams['video']
    if (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))!=(w,h,'24/1',n):
        raise ValueError(f'{path}: expected {w}x{h}, {n} frames at 24 fps')
    if audio and ('audio' not in streams or abs(float(streams['audio']['duration'])-n/24)>.16):
        raise ValueError(f'{path}: missing or misaligned audio')
    subprocess.run(['ffmpeg','-nostdin','-xerror','-v','error','-i',str(path),'-f','null','-'],check=True)
