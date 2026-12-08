"""Our Fast graph wiring. Optional provider software and settings stay local."""
import copy
import json
import sys
from pathlib import Path
from wb_receipt import load,sha

ROUTES=('standard','obvpm')
PMD_NODES=('H3LoadMCtx (obvpm)','H3MCtxApplyPins (obvpm)',
           'H3DegradationPrevention (obvpm)','H3TrimAndSaveVideoWithMCtx (obvpm)',
           'ValuePresets (obvpm)')

def route(plan):
    value=plan.get('fast_route','standard')
    if value not in ROUTES:raise ValueError('fast_route must be standard or obvpm')
    if value!='standard' and plan['mode']!='fast':raise ValueError('Drift prevention is Fast only')
    return value

def references(g,paths,conditioning=None,vae='4'):
    """Identity RefMods 0.7, as in the paired pi-H3 reference experiment."""
    cond=conditioning or g['9']['inputs']['conditioning']
    for i,path in enumerate(paths):
        k=f'fast_ref{i}'
        g[k]=dict(class_type='LoadImage',inputs=dict(image=path))
        g[k+'_extract']=dict(class_type='MiniMaxH3RefModExtract',inputs=dict(
            name=f'character_{i+1}',mode='Full Reference',concept_type='identity',
            background_retention=0.,ref_resolution=1024,pool_h=16,pool_w=16,
            latent_frames=16,identity=0,merge=False,motion_only=False,multiplier=1,
            max_tokens=5120,description=f'Returning film character {i+1}',save=False,
            vae=[vae,0],budget_policy='error',extraction_preset='manual',
            **{'refs_image.ref_image_0':[k,0]}))
        g[k+'_apply']=dict(class_type='MiniMaxH3RefModApply',inputs=dict(
            conditioning=cond,mods=[k+'_extract',0],override=False,retention=.7,
            curve_direction='constant',curve_shape='linear',curve_value=1.,scramble_seed=-1))
        cond=[k+'_apply',0]
    g['9']['inputs']['conditioning']=cond
    return g

def chain_warning(plan):
    if plan['mode']=='fast':
        for i,c in enumerate(plan['scenes']):
            if len(c['shots'])>=4:
                print(f'Fast scene {i}: ab dem vierten Glied wird das Bild sichtbar weicher; '
                              'harter Schnitt mit frischem Startbild empfohlen. '
                              'This is advice, not a render limit.',file=sys.stderr)

def visible(plan,i,shot):
    from wb_backend import visible as original
    if plan['mode']=='fast' and route(plan)=='obvpm':
        return shot.get('use',shot['frames']-(39 if i else 0))
    return original(plan['mode'],i,shot)

def provider_settings(path):
    """Read a user's own API workflow/configuration; never ship its payload."""
    data=load(Path(path))
    if isinstance(data,dict) and 'prompt' in data:data=data['prompt']
    if isinstance(data,dict) and 'schema' in data and 'values' in data:
        value=data
    else:
        candidates=[n['inputs'] for n in data.values() if isinstance(n,dict)
                    and n.get('class_type')=='ValuePresets (obvpm)'] if isinstance(data,dict) else []
        if len(candidates)!=1:raise ValueError('Provide your own API workflow with one OBVPM ValuePresets node')
        value=candidates[0]
    if not isinstance(value.get('schema'),str) or not value['schema'].strip():
        raise ValueError('Local OBVPM settings need a nonempty schema')
    values=json.loads(value['values']) if isinstance(value.get('values'),str) else value.get('values')
    if not isinstance(values,dict) or values.get('antiburn') is not False:
        raise ValueError('Use the tested provider settings with antiburn=false; review other differences locally')
    return dict(schema=value['schema'],preset='custom',values=json.dumps(values))

def capabilities(info,root):
    """Gate PMD on installed MC0.9 capabilities, without changing production."""
    issues=[]
    if info is None:return ['Connect to local ComfyUI to verify Motion Context 0.9.x and the licensed OBVPM nodes']
    for name in PMD_NODES:
        if name not in info:issues.append('Missing licensed provider node: '+name)
    mc=info.get('MiniMaxH3MotionContext',{})
    fields={**mc.get('input',{}).get('required',{}),**mc.get('input',{}).get('optional',{})}
    outputs=mc.get('output',[])
    if not {'hold','geiru_drop','sound_release'}<=fields.keys() or len(outputs)<4 or outputs[2]!='LATENT':
        issues.append('Motion Context 0.9.x capabilities missing; keep standard or update with permission')
    # Version plus API capabilities avoids treating a partial backport as the tested package.
    if root:
        import re
        manifest=Path(root)/'custom_nodes/ComfyUI-H3-Motion-Context/pyproject.toml'
        match=re.search(r'(?m)^version\s*=\s*[\"\x27](\d+)\.(\d+)\.(\d+)',manifest.read_text('utf8')) if manifest.is_file() else None
        if not match or tuple(map(int,match.groups()))[:2]!=(0,9):
            issues.append('Cannot verify installed Motion Context 0.9.x from its pyproject.toml')
    else:issues.append('Specify --comfy-root to verify the installed Motion Context version')
    return issues

def pmd_graph(number,shot,ns,opening,refs,previous,chain,settings):
    """Own lab graph only; inject provider payload from the user's local file."""
    template=Path(__file__).parent/'rezepte/fast_obvpm.json'
    g=copy.deepcopy(load(template)['start' if number==1 else 'follow'])
    g['5']['inputs'].update(prompt=shot['prompt'],length=shot['frames'])
    g['8']['inputs']['noise_seed']=shot['seed']
    if number==1:g['20']['inputs']['image']=opening
    else:
        g['30']['inputs']['clip']=previous
        g['dg']['inputs']=provider_settings(settings)
    g['46']['inputs']['filename_prefix']=ns+'/raw'
    g['50']['inputs'].update(base_folder=chain,filename_prefix=f'clip{number:03}',seed=shot['seed'],metadata='{}')
    references(g,refs,['5' if number==1 else '31',0],vae='3')
    if number==1:g['50']['inputs']['conditioning']=g['9']['inputs']['conditioning']
    return g

def context_files(root,chain,number):
    """An exact unique run prefix, not the newest file in a shared output folder."""
    folder=Path(root)/'output'/chain
    videos=[p for p in folder.glob(f'clip{number:03}_*.mp4') if not p.name.endswith('-audio.mp4')]
    if len(videos)!=1:raise ValueError('Expected exactly one provider context clip for this run')
    video=videos[0]
    files=[video,video.with_suffix('.mctx.safetensors'),video.with_suffix('.cond.safetensors')]
    if not all(p.is_file() for p in files):raise ValueError('Provider context sidecars missing; preserve the run and inspect')
    for p in files:p.resolve().relative_to((Path(root)/'output').resolve())
    return files

def run_pmd(p,plan,records,job,root,out):
    import shutil
    import wb_backend as B
    from wb_graph import api
    issues=capabilities(api('/object_info'),root)
    if issues:raise ValueError(issues)
    provider_settings(plan['obvpm_settings'])
    _,c,i=job
    scene=plan['scenes'][c];shot=scene['shots'][i]
    from wb_jobs import asset,key
    current=records[key(job)]
    previous=records[key(('fast',c,i-1))] if i else None
    # Each run gets a branch of the predecessor's saved chain state. A retry never
    # inherits a later/rejected take's mutable provider colour/degradation state.
    chain='fwb/obvpm/'+out.name
    folder=root/'output'/chain
    folder.mkdir(parents=True,exist_ok=True)
    if previous and not (out/'submission.json').exists() and not (out/'graph.json').exists():
        for item in previous.get('provider_state',[]):
            path=Path(item['file'])
            if sha(path)!=item['sha']:raise ValueError('Changed provider chain state')
            shutil.copyfile(path,folder/path.name)
    if previous:
        context=Path(previous['context'])
        context.resolve().relative_to((root/'output').resolve())
        prev=context.relative_to(root/'output').as_posix()
    else:prev=None
    opening=B.stage(root,asset(p,scene['image'])) if not i else ''
    refs=[B.stage(root,asset(p,r)) for r in scene.get('refs',[])]
    g=pmd_graph(i+1,shot,'fwb/'+out.name,opening,refs,prev,chain,plan['obvpm_settings'])
    path=B.render(g,'46',root,out,plan.get('models',{}))
    B.probe(path,shot['frames'],1344,768)
    files=context_files(root,chain,i+1)
    current['context']=str(files[0])
    current['artifacts']=[dict(file=str(f),sha=sha(f)) for f in files]
    snapshot=out/'provider_state';snapshot.mkdir(exist_ok=True)
    current['provider_state']=[]
    for name in ('_colour_hold.json','_degradation_measure.json'):
        state=folder/name
        if state.is_file():
            copy=snapshot/name;shutil.copyfile(state,copy)
            item=dict(file=str(copy),sha=sha(copy))
            current['provider_state'].append(item);current['artifacts'].append(item)
    n=visible(plan,i,shot);a=39 if i else 0
    result=out/'film.mp4'
    B.ff('-i',path,'-vf',f'trim=start_frame={a}:end_frame={a+n},setpts=PTS-STARTPTS',
         '-af',f'aresample=48000,atrim=start_sample={a*2000}:end_sample={(a+n)*2000},asetpts=PTS-STARTPTS',
         '-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709',
         '-c:v','libx264','-preset','fast','-crf','17','-c:a','aac','-b:a','192k',result)
    B.probe(result,n,1344,768)
    return result,None
