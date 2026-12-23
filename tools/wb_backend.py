"""Submit one render at a time, preserving the request and the server job ID."""
import re
import shutil
import sys
import time
import urllib.error
from pathlib import Path,PureWindowsPath
from wb_credit import credit_filter
from types import SimpleNamespace
from wb_graph import api,node_info,other_card,requirements
from wb_receipt import save,load,sha,post,ff,probe
from wb_setup import selected

class RenderFailed(RuntimeError):
    """ComfyUI ran the job and reported an error. Running it again needs a new submission."""

CARD,RAM='The graphics card ran out of memory','The computer ran out of memory (RAM and page file)'
# In this order: the name "OutOfMemoryError" contains "MemoryError" too.
SHORTAGE=((RAM,('defaultcpuallocator',"can't allocate memory",'cannot allocate memory','os error 1455')),
          (CARD,('outofmemory','cuda out of memory','cuda error: out of memory','hip out of memory','hip error: out of memory','xpu out of memory')),
          (RAM,('memoryerror','not enough memory')),
          ('The graphics card or the computer ran out of memory',('out of memory',)))
def out_of_memory(record):
    """What to tell someone whose memory was too small, or '' for any other fault."""
    for kind,data in record['status'].get('messages',[]):
        if kind!='execution_error':continue
        fault=f"{data.get('exception_type')} {data.get('exception_message')}".lower()
        for short,signs in SHORTAGE:
            if any(sign in fault for sign in signs):
                return (f"{short} in {data.get('node_type','a node')}. Accepted clips stay valid. Restart ComfyUI, "
                        'then follow "If memory runs out" in docs/HARDWARE.md. ')
    return ''

def release_models(enough,limit=60):
    """ComfyUI keeps its models in RAM and VRAM after a render. Ask it to let go of them and wait until enough() is true.
    The next render loads them again."""
    try:api('/free',dict(unload_models=True,free_memory=True))
    except (OSError,ValueError) as exc:    # normally a ValueError, because the answer has no content
        if isinstance(getattr(exc,'reason',None),ConnectionError):return     # nobody answers: the render itself says so
    end=time.monotonic()+limit
    while not enough() and time.monotonic()<end:time.sleep(1)

def half_free():
    """Is at least half of the graphics card's memory free? On Windows ComfyUI can't tell: it doesn't see what other
    programs hold. With several cards each one counts. A card without a number, such as one that shares the RAM, doesn't."""
    import re
    import subprocess
    try:rows=subprocess.check_output(['nvidia-smi','--query-gpu=memory.free,memory.total','--format=csv,noheader,nounits'],text=True,timeout=60)
    except (OSError,subprocess.SubprocessError):return True
    return all(2*int(free)>=int(total) for free,total in re.findall(r'(\d+), *(\d+)',rows))

def listening():
    """The processes that listen on 127.0.0.1:8188."""
    import psutil
    try:found=psutil.net_connections(kind='tcp')
    except psutil.AccessDenied:     # macOS shows the whole list only to root, but every user their own programs
        found=[]
        for process in psutil.process_iter():
            own=getattr(process,'net_connections',None) or process.connections     # its name before psutil 6
            try:found+=[SimpleNamespace(pid=process.pid,status=c.status,laddr=c.laddr) for c in own(kind='tcp')]
            except psutil.Error:pass
    return {c.pid for c in found if c.status=='LISTEN' and c.laddr.port==8188 and c.laddr.ip=='127.0.0.1'}

def stage(root,path):
    name='wb_'+sha(path)+path.suffix.lower()
    target=root/'input'/name
    if not target.exists():shutil.copyfile(path,target)
    if sha(target)!=sha(path):raise ValueError('Staged file mismatch')
    return name

def _render_copy(path,local):
    """Publish a complete copy. Retain interrupted copies for inspection."""
    import tempfile
    expected=sha(path)
    if local.is_symlink():raise ValueError('Refusing linked render destination')
    if local.exists():
        if sha(local)==expected:return
        # Older backends wrote directly to render.mp4. Only recover a proven prefix,
        # never replace a different film or a file with a receipt.
        if Path(str(local)+'.provenance').exists() or local.stat().st_size>=path.stat().st_size:
            raise ValueError('Render copy mismatch')
        with path.open('rb') as src,local.open('rb') as part:
            while block:=part.read(1024*1024):
                if src.read(len(block))!=block:raise ValueError('Render copy mismatch')
        import uuid
        local.rename(local.with_name('partial-'+uuid.uuid4().hex))
    with tempfile.NamedTemporaryFile(dir=local.parent,suffix='.part',delete=False) as tmp:
        staged=Path(tmp.name)
    shutil.copyfile(path,staged)
    if sha(staged)!=expected:raise ValueError('Render copy mismatch')
    staged.rename(local)

def render(g,node,root,out,mapping,latent=False):
    if not (root/'input').is_dir() or not (root/'output').is_dir():
        raise ValueError('Use the ComfyUI base directory containing input and output')
    guard='Check the loopback backend and GPU processes before rendering: '
    absent=guard+('no ComfyUI listens on 127.0.0.1:8188. Start it with --listen 127.0.0.1 --port 8188. '
                  'A server on another address or port does not count.')
    try:info=node_info([g],api)
    except urllib.error.URLError as exc:
        if not isinstance(exc.reason,ConnectionError):raise
        raise RuntimeError(absent) from None   # nothing answers: ComfyUI isn't running
    request=out/'graph.json'
    ticket=out/'submission.json'
    # A local LLM the user named in setup may share the card. It rests while the command that called us runs.
    choice=selected()
    llm=choice.get('llm_server') or ''
    sleeps=bool(llm and choice.get('llm_sleeps'))
    # A job ComfyUI already has is fetched first, whatever this ffmpeg can do. A new job waits for the credit.
    report=requirements([g],info,root,mapping=mapping,credit=not ticket.exists())
    if report['issues']:raise ValueError(report)
    notes=report.get('warnings',[])
    for note in notes:print('WARNING:',note,file=sys.stderr,flush=True)
    for note in report.get('notes',[]):print('NOTE:',note,file=sys.stderr,flush=True)
    if request.exists() and load(request)!=g:raise ValueError('Changed pending graph. Inspect the queue and retry.')
    if not ticket.exists():
        import subprocess
        try:stats=api('/system_stats')      # asked once, so that both questions below get the same answer
        except Exception:stats=None
        card=other_card(lambda path:stats)
        try:
            active=subprocess.check_output(['nvidia-smi','--query-compute-apps=pid,name,used_memory',
                                            '--format=csv,noheader'],text=True,timeout=60)
        except (OSError,subprocess.SubprocessError) as exc:
            if not other_card(lambda path:stats,alone=True):
                raise RuntimeError(guard+f'nvidia-smi did not answer ({exc}), and ComfyUI names no AMD, Intel or Apple graphics '
                                   'device. An NVIDIA card needs its driver tools (docs/HARDWARE.md).') from None
            active=''
        if card:
            print(f'WARNING: {card} is no NVIDIA card. This is experimental (docs/OTHER_HARDWARE.md). The runner cannot see other '
                  'programs on it: close games, a local LLM and other AI programs first.',file=sys.stderr,flush=True)
        # The Codex desktop helper is not a second film/model producer.
        # Require both its executable name and the desktop package identity.
        def helper(row):
            path=PureWindowsPath(row.split(',')[1].strip())
            parts=[p.lower() for p in path.parts]
            return path.name.lower()=='chatgpt.exe' and 'windowsapps' in parts and any(p.startswith('openai.codex_') for p in parts)
        def program(row):return row.partition(',')[2].rpartition(',')[0].strip()
        def resting(row):
            name=program(row)     # "[N/A]" is no name
            return bool(llm) and not name.startswith('[') and PureWindowsPath(name).name.lower()==llm.lower()
        listeners=listening()
        if not listeners:raise RuntimeError(absent)
        others=[row.strip() for row in active.splitlines() if row.strip() and not helper(row) and not resting(row)
                and int(row.split(',')[0]) not in listeners]
        if others:
            def short(row):   # not the folder: it may hold a user name, and people paste this message
                pid,name,used=row.partition(',')[0],program(row),row.rpartition(',')[2]
                return f"{pid.strip()}, {name if name.startswith('[') else PureWindowsPath(name).name or name}, {used.strip()}"
            raise RuntimeError(guard+'another program computes on the graphics card (process, name, memory): '+'; '.join(map(short,others))
                               +'. End it first. Only one GPU job runs at a time. If it is your local LLM, '
                               'docs/LOCAL_LLM.md says how it can stay loaded.')
        queue=api('/queue')
        if queue['queue_running'] or queue['queue_pending']:
            raise ValueError('ComfyUI is busy. Wait for an idle queue.')
        if request.exists():
            raise ValueError('Unconfirmed submission. Check server history/queue before retrying.')
        if sleeps and not half_free():
            # The LLM unloads itself a few seconds after its last word. A render that starts before it has left gets stuck.
            release_models(half_free)
            if not half_free():
                raise RuntimeError(guard+f'less than half of the graphics card is free after a minute. {llm} must unload '
                                   'itself after a few idle seconds (docs/LOCAL_LLM.md). Then use next.')
            time.sleep(2)
        save(request,g)
        response=api('/prompt',dict(prompt=g))
        save(ticket,response)
    job=load(ticket)['prompt_id']
    deadline=time.monotonic()+3600
    if (out/'history.json').exists():      # finished before an interruption
        try:
            record=load(out/'history.json')
            own=record['prompt'][1:3]==[job,g] and bool(record['status']['status_str'])
        except (ValueError,TypeError,KeyError):own=False
        if not own:raise RenderFailed(f'{out/"history.json"} is damaged or belongs to another job, so its result is not used. ')
    else:
        while time.monotonic()<deadline:
            history=api('/history/'+job)
            if job in history:break
            time.sleep(2)
        else:raise TimeoutError('Job may still be running. Recheck queue and resume with next.')
        record=history[job]
        save(out/'history.json',record)
        if sleeps:release_models(half_free,20)   # give the card back, so that the LLM can return
    if record['status']['status_str']!='success':
        raise RenderFailed('Render failed. '+out_of_memory(record)
                           +f'Inspect {out/"history.json"} first. After a CUDA or memory error restart ComfyUI.'
                           +''.join(' Warned before: '+note for note in notes))
    if latent:
        v=g[node]['inputs']
        path=root/'output'/f"{v['filename_prefix']}_{v['clip_index']:05}.safetensors"
        if not path.is_file():raise RenderFailed(f'Render finished without its latent {path}')
        return path
    prefix=root/'output'/g[node]['inputs']['filename_prefix']
    found=[]
    try:
        for items in record.get('outputs',{}).get(node,{}).values():
            if not isinstance(items,list):continue
            for item in items:
                if isinstance(item,dict) and str(item.get('filename','')).endswith('.mp4'):
                    found.append(root/'output'/item.get('subfolder','')/item['filename'])
    except (AttributeError,TypeError):
        raise RenderFailed(f'{out/"history.json"} is damaged, so its result is not used. ') from None
    # Only a file this node was told to write: SaveVideo adds _00001_, VideoHelperSuite _00001 or _00001-audio.
    # Compare the name from the graph. Windows may resolve it to a folder in another case.
    own=re.compile(re.escape(prefix.name)+r'_\d{5,}(_|-audio)?\.mp4')
    candidates={c for c in found or prefix.parent.glob('*.mp4')
                if own.fullmatch(c.name) and c.parent.resolve()==prefix.parent.resolve() and c.is_file()}
    if len(candidates)!=1:raise RenderFailed('Render finished, but its video is missing. ')
    path,=candidates
    path.resolve().relative_to((root/'output').resolve())
    local=out/'render.mp4'
    _render_copy(path,local)
    post(local,[request,ticket],{'job':job})
    return local

def guide(movie,dest,stock):
    import subprocess
    import wb_light as light
    n=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(movie)]))
    filt=f"select='eq(n,{n-1})',scale=1344:768:flags=lanczos:in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24"
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-vf',filt,'-vsync','0','-f','rawvideo','-'])
    rgb=light.np.frombuffer(raw,'uint8').reshape(768,1344,3).astype('float32')
    result=light.vorhalt2(rgb,band=(1,1,1,1) if stock else light.BAND_GAIN)
    ok,png=light.cv2.imencode('.png',light.np.rint(result).astype('uint8')[:,:,::-1])
    if not ok:raise ValueError('Could not encode guide')
    dest.write_bytes(png.tobytes())
    post(dest,[movie],dict(stock4=stock,method='C53'))
    return dest

def _batches(files):
    """Bound open decoders and leave room for filters below the Windows command line limit."""
    first=size=0
    for i,path in enumerate(files):
        cost=len(str(path).encode('utf-16-le'))//2+256  # input options, labels and trim filters
        if i>first and (i-first>=64 or size+cost>28000):
            yield slice(first,i)
            first,size=i,0
        size+=cost
    yield slice(first,len(files))

def concat(files,counts,dest,audio=True,scale=None,credit=False):
    if not files or len(files)!=len(counts):raise ValueError('Supply one frame count per input')
    batches=list(_batches(files))
    start=max(0,sum(counts)-48) if credit else None
    if len(batches)==1:
        return _join(files,counts,dest,audio,scale,start,False)

    # Encode each frame once. Keep PCM until the final AAC pass so there is no
    # encoder delay at a join. Only the last 48 frames of the film get the credit.
    folder=Path(dest).with_suffix('.parts')
    folder.mkdir()
    parts=[]
    manifest=folder/'list.ffconcat'
    with manifest.open('x',encoding='ascii') as f:
        f.write('ffconcat version 1.0\n')
        for i,b in enumerate(batches):
            n=sum(counts[b])
            at=start if start is not None and start<n else None
            part=folder/f'part{i:04}.mov'
            parts.append(_join(files[b],counts[b],part,audio,scale,at,True))
            f.write(f'file {part.name}\nduration {n/24:.6f}\n')
            if start is not None:start=max(0,start-n)
    post(manifest,parts,dict(frames=counts,fps=24))
    opts=['-map','0:a:0','-af','asetpts=N/SR/TB','-c:a','aac','-b:a','256k'] if audio else ['-an']
    ff('-f','concat','-safe','1','-i',manifest,'-map','0:v:0','-c:v','copy',*opts,dest)
    return dest

def _join(files,counts,dest,audio,scale,credit_start,part):
    inputs=[]
    filters=[]
    labels=''
    for i,(path,n) in enumerate(zip(files,counts,strict=True)):
        inputs.extend(['-threads','2','-i',path])
        filters.append(f'[{i}:v]trim=end_frame={n},setpts=N/(24*TB),setsar=1[v{i}]')
        labels+=f'[v{i}]'
        if audio:
            filters.append(f'[{i}:a]aresample=48000,apad,atrim=end_sample={2000*n},asetpts=N/SR/TB[a{i}]')
            labels+=f'[a{i}]'
    filters.append(labels+f'concat=n={len(files)}:v=1:a={int(audio)}[v]'+('[a]' if audio else ''))
    edits=['setpts=N/(24*TB)']
    if scale:edits.append(scale)
    if credit_start is not None:
        edits.append(credit_filter()+":fontsize=h/35:fontcolor=white:box=1:boxcolor=black@0.55:x=(w-tw)/2:y=h-th-h/18:enable='gte(n,"+str(credit_start)+")'")
    filters.append('[v]'+','.join(edits)+'[final]')
    opts=['-map','[a]','-c:a','aac','-b:a','256k'] if audio else ['-an']
    if part:
        if audio:opts=['-map','[a]','-ac','2','-c:a','pcm_f32le']
        opts+=['-movie_timescale','24000','-video_track_timescale','24000']
    ff(*inputs,'-filter_complex_threads','2','-filter_complex',';'.join(filters),'-map','[final]',*opts,
       '-r','24','-c:v','libx264','-threads','6','-preset','fast','-crf','16','-pix_fmt','yuv420p',dest)
    return dest

def mux(video,audio,dest,gain=None,score=None):
    args=['-i',video,'-i',audio]
    if score:
        args+=['-stream_loop','-1','-i',score,'-filter_complex',
               f'[1:a]volume={gain or 0}dB[a];[a][2:a]amix=inputs=2:duration=first:normalize=0[mix]',
               '-map','[mix]','-c:a','aac','-b:a','256k']
    elif gain or audio.suffix.lower()=='.wav':
        args+=['-map','1:a:0','-af',f'volume={float(gain)}dB','-c:a','aac','-b:a','256k']
    else:args+=['-map','1:a:0','-c:a','copy']
    ff(*args,'-map','0:v:0','-c:v','copy','-movflags','+faststart',dest)
    return dest
