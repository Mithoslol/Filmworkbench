"""Portable production graphs. Local ComfyUI only. No installation or downloads."""
import copy
import functools
import importlib.util
import json
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from wb_receipt import load,sha
import wb_was
from wb_credit import credit_filter

ROOT=Path(__file__).resolve().parent/'rezepte'
GRAPHS=load(ROOT/'production.json')
WEIGHTS=load(ROOT/'weights.json')
# The same text encoder in a smaller format. A project may name it under "models" in production.json.
SMALLER={'qwen3vl_32b_minimax_h3_int8_convrot.safetensors':'qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors'}
SMALLER_HINT=' The smaller text encoder is there. To use it, name it under "models" in production.json: docs/HARDWARE.md.'
PACKS={
    'MiniMaxH3Motion':'NikoDemon80/ComfyUI-H3-Motion-Context',
    'MiniMaxH3SigmasTail':'NikoDemon80/ComfyUI-H3-Motion-Context',
    'H3Clown':'roycho87/geiru_context_suite',
    'MinimaxH3Latent':'LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler',
    'FilmworkbenchChain':'Mithoslol/Filmworkbench/tree/main/comfyui_nodes/filmworkbench_chain_noise',
    'DenoMini':'Deno2026/comfyui-deno-custom-nodes',
    'H3Sparse':'Zironic/H3-Optimizations','H3Memory':'Zironic/H3-Optimizations',
    'PiH3HyperFlow':'BennyDaBall930/comfyui_hyperflow_int8_nodes',
    'HyperFlowLoader':'Video-Rebirth/ComfyUI-HyperFlow-Flash',
    'pi-Flow':'Lakonik/ComfyUI-piFlow','Load Lakon':'Lakonik/ComfyUI-piFlow',
    'DWD':'Lakonik/ComfyUI-piFlow','VHS':'Kosinkadink/ComfyUI-VideoHelperSuite',
    'MiniMaxH3RefMod':'Luisacaotica/ComfyUI-MiniMaxH3Mod',
    'MiniMaxH3Spark':'zechengtang/Spark-H3','MiniMaxH3Sol':'zechengtang/Spark-H3',
}
DENO='DenoMiniMaxH3TiledSampler'     # the 4K wrapper looks it up at runtime
def source(kind):
    if kind.endswith('(obvpm)'):return 'https://github.com/chanon/comfyui-obvpm-timeline'
    return 'https://github.com/'+next((v for k,v in PACKS.items() if kind.startswith(k)),'Comfy-Org/ComfyUI')

def node_info(graphs,ask=None):
    """What ComfyUI knows about the nodes of these graphs. Asking for all installed nodes can take many seconds."""
    info=info_for({n['class_type'] for g in graphs for n in g.values()},ask)
    if 'FilmworkbenchChainTiledSampler' in info:info.update(info_for([DENO],ask))
    return info

def info_for(kinds,ask=None):
    info={}
    for kind in sorted(kinds):info.update((ask or api)('/object_info/'+urllib.parse.quote(kind,safe='')))
    return info

def api(path,payload=None):
    data=None if payload is None else json.dumps(payload).encode()
    with urllib.request.urlopen('http://127.0.0.1:8188'+path,data,timeout=90) as f:
        return json.load(f)

@functools.lru_cache
def credit_gap():
    """Why this ffmpeg cannot draw the credit on a frame and encode it, or None. Tried once per process."""
    cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','gray','-s','64x36','-i','-','-vf',credit_filter(),
         '-frames:v','1','-c:v','libx264','-pix_fmt','yuv420p','-f','null','-']
    try:done=subprocess.run(cmd,input=bytes(64*36),capture_output=True,timeout=60)
    except (OSError,subprocess.TimeoutExpired) as exc:return str(exc)
    if done.returncode:return ' '.join(done.stderr.decode('utf8','replace').split())[-300:] or 'no reason given'

def compiled(stage,number,shot,ns,opening='',refs=(),voices=(),slots=None,window=None,dims=None,fast_route='standard',recipe=False):
    key=stage+str(min(number,2)) if stage in ('s1','s2') else stage
    if stage in ('fast','stock4'):
        from wb_fast import template
        g=template(stage,fast_route)
    else:g=copy.deepcopy(GRAPHS[key])
    if recipe:
        import wb_recipe
        wb_recipe.apply(g,number)
        if number==1 and not opening:wb_recipe.without_opening(g)
    for node in g.values():
        v=node['inputs']
        if 'filename_prefix' in v:
            v['filename_prefix']=ns+v['filename_prefix'][4:]
            if 'clip_index' in v:v['clip_index']=number
        if 'noise_seed' in v:v['noise_seed']=shot['seed']+(500 if stage=='s2' else 0)
        if node['class_type']=='LoadImage':v['image']=opening
    if dims and stage=='s1':g['40']['inputs'].update(width=dims[0][0],height=dims[0][1])
    if dims and stage=='s2':
        g['40s2']['inputs'].update(width=dims[1][0],height=dims[1][1])
        up=g['21']['inputs']
        up.pop('mode.megapixels',None)
        up.update({'mode':'target dimensions','mode.width':dims[1][0],'mode.height':dims[1][1]})
    for key,(path,index) in (slots or {}).items():
        g[key]['inputs'].update(latent_path=path,clip_index=index)
    if stage in ('decode','uhddec'):return g
    target='6' if stage in ('fast','stock4') else '40' if stage=='s1' else '40s2'
    cond=g[target]['inputs']
    cond.update(prompt=shot['prompt'],length=shot['frames'])
    if stage=='uhd':
        # A whole link is one Deno pass. The noise is a slice of one field for the whole scene.
        g['tiles']['inputs'].update(noise_offset=window[0],noise_total=window[1])
    if stage in ('fast','stock4'):
        from wb_fast import references
        references(g,refs)
        return g
    for i,p in enumerate(refs):
        k=f'ref{i}'
        g[k]=dict(class_type='LoadImage',inputs={'image':p})
        if stage!='s1':
            g[k+'_05']=dict(class_type='ImageScaleToTotalPixels',inputs=dict(image=[k,0],upscale_method='lanczos',megapixels=.5,resolution_steps=32))
            k+='_05'
        cond[f'ref_images.ref_image_{i}']=[k,0]
    for i,p in enumerate(voices):
        g[f'aud{i}']=dict(class_type='LoadAudio',inputs={'audio':p})
        cond[f'ref_audios.ref_audio_{i}']=[f'aud{i}',0]
    return g

def other_card(ask,alone=False):
    """The graphics device ComfyUI renders on if it is no NVIDIA card: AMD, Intel or Apple. Otherwise, or in doubt, ''.
    PyTorch for ROCm calls an AMD card "cuda" too, so its version or the name of the card tells them apart.
    ComfyUI lists the device it renders on first. With alone, every other listed device must be no NVIDIA card either."""
    try:
        stats=ask('/system_stats')
        devices=[(d['type'],d['name'].strip()) for d in stats['devices']]
        build=stats['system']['pytorch_version'].lower()
        first=devices[0][1]
    except Exception:return ''      # only a question: whatever goes wrong here must not stop a render
    def other(kind,name):
        name=name.lower()
        if not name or 'nvidia' in name:return False
        amd=kind=='cuda' and '+cu' not in build and ('rocm' in build or 'amd' in name or 'radeon' in name)
        return amd or kind in ('xpu','mps')
    return first if all(other(*d) for d in (devices if alone else devices[:1])) else ''

def requirements(graphs,info=None,root=None,verify=False,mapping=None,credit=True):
    def filename(path):return str(path).replace('\\','/').split('/')[-1]
    def used(name):   # the file a mapping really loads: its own size and hash count, not those of the standard file
        return SMALLER[name] if name in SMALLER and filename((mapping or {}).get(name))==SMALLER[name] else name
    issues=set()
    notes=set()
    models=set()
    nodes=set()
    for g in graphs:
        if 'testlora' in g:
            # The optional weights never enter the default download inventory.
            wb_was.check_selected(wb_was.inventory(root,info),info is not None)
        for n in g.values():
            kind=n['class_type']
            nodes.add(kind)
            schema=(info or {}).get(kind,{}).get('input',{})
            if info is not None and kind not in info:
                issues.add(f'Missing node {kind}: {source(kind)}')
            fields={**schema.get('required',{}),**schema.get('optional',{})}
            if kind=='MinimaxH3LatentUpscalerNode2D' and info is not None and 'mode' not in fields:
                issues.add('Old LBH 2D implementation. Use f34cadb or compatible with conv_v1 and target dimensions. Check duplicate node registrations.')
            for name in schema.get('required',{}):
                if name not in n['inputs'] and not any(k.startswith(name+'.') for k in n['inputs']):
                    issues.add(f'{kind} requires {name}. Check node revision at {source(kind)}')
            for k,v in n['inputs'].items():
                if isinstance(v,str) and v in WEIGHTS:
                    models.add(v)
                    v=(mapping or {}).get(v,v)
                    if not isinstance(v,str) or ':' in v or v.startswith(('/','\\')) or '..' in v.replace('\\','/').split('/'):
                        raise ValueError('Model mappings must be loader-relative')
                    n['inputs'][k]=v
                spec=fields.get(k,[])
                options=spec[0] if spec and isinstance(spec[0],list) else None
                if options is None and len(spec)>1 and isinstance(spec[1],dict):
                    options=spec[1].get('options')
                if isinstance(options,list) and options and isinstance(options[0],dict):
                    options=[x.get('key') for x in options]
                if options is not None and isinstance(v,str) and k not in ('image','audio','latent_path') and v not in options:
                    if (kind,k,v)==('ModelAttentionBackend','attention','comfy kitchen attention') and other_card(api):
                        notes.add(f'ComfyUI has no {v} on this graphics device. It uses PyTorch attention instead, which is slower.')
                        continue
                    issues.add(f'{kind}.{k} unavailable: {v}. Check model folder or node version.'
                               +(SMALLER_HINT if SMALLER.get(v) in map(filename,options) else ''))
    for tool in ('ffmpeg','ffprobe'):
        if not shutil.which(tool):issues.add(f'Install {tool} on PATH')
    # Every film ends with the credit. Without this the fault shows only when the film is put together.
    if credit and shutil.which('ffmpeg') and credit_gap():
        issues.add(f'This ffmpeg cannot add the credit ({credit_gap()}). It needs the drawtext filter with a font and libx264.')
    fast='DWD Decode' in nodes or 'MiniMaxH3SparkAttentionSM120' in nodes
    for mod in (['numpy','psutil','cv2','av'] if fast else ['numpy','psutil']):
        if not importlib.util.find_spec(mod):issues.add(f'Missing Python module {mod} (cv2 = opencv-python)')
    if info is not None and fast:
        from wb_fast import INT8_ROUTES,spark_node
        experimental=[cap for cap in INT8_ROUTES.values() if spark_node(cap) in nodes]
        try:
            caps=subprocess.check_output(['nvidia-smi','--query-gpu=compute_cap','--format=csv,noheader'],text=True,timeout=60)
            if experimental:
                # Never borrow the capability of a different card in a mixed rig.
                if len(experimental)!=1 or set(caps.split())!=set(experimental) or 'HyperFlowLoader' in nodes:
                    issues.add(f'Experimental pi-H3 requires compute capability {experimental[0]} on all NVIDIA devices. '
                               'Check --fast-route and the Spark-H3 build in docs/PI_H3.md.')
                devices=api('/system_stats')['devices']
                if devices[0]['type']!='cuda' or 'nvidia' not in str(devices[0]['name']).lower():
                    issues.add('Experimental pi-H3 needs ComfyUI running on the NVIDIA device')
                notes.add('Experimental pi-H3 INT8. No Filmworkbench render verified on RTX 30 or 40. Try one 124-frame clip first.')
            elif '12.0' not in caps.split():
                issues.add('pi-H3 requires SM120 and CUDA-compatible Spark-H3 kernels')
                notes.add('For RTX 30 or 40 see experimental routes in docs/PI_H3.md.')
        except (OSError,subprocess.SubprocessError,KeyError,IndexError,TypeError,ValueError):
            issues.add('Cannot verify the GPU for pi-H3 with nvidia-smi and ComfyUI' if experimental else 'Cannot verify SM120 with nvidia-smi')
    if verify and not root:raise ValueError('--verify requires --comfy-root')
    for name in sorted(models):
        spec=WEIGHTS[used(name)]
        folder=root/'models'/spec['folder'] if root else None
        path=folder/(mapping or {}).get(name,name) if root else None
        if path and path.is_file():
            if path.stat().st_size!=spec['bytes'] or (verify and sha(path)!=spec['sha256']):
                issues.add('Wrong model version: '+used(name))
        elif verify or (root and info is None):
            small=used(name)==name and name in SMALLER and (folder/SMALLER[name]).is_file()
            issues.add('Missing locally: '+used(name)+' (external model paths require separate hash verification)'+(SMALLER_HINT if small else ''))
    report=dict(issues=sorted(issues),backend_checked=info is not None,hash_check_requested=verify,
                models={m:WEIGHTS[m] for m in sorted(map(used,models))},nodes={k:source(k) for k in sorted(nodes)})
    if notes:report['notes']=sorted(notes)
    # The wrapper looks up Deno at runtime. /object_info can omit nodes on a metadata error.
    if 'FilmworkbenchChainTiledSampler' in nodes and info is not None and DENO not in info:
        report['warnings']=[f'4K requires {DENO}, which ComfyUI did not list. '
                            f'Check the ComfyUI log and Deno setup before rendering: {source(DENO)}']
    return report
