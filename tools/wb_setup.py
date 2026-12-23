"""Read-only inventory and explicit, repeatable local setup choices. No installer."""
import copy
import json
from pathlib import Path,PureWindowsPath
from wb_receipt import load,save
from wb_graph import GRAPHS,compiled,requirements,api
import wb_fast as fast
import wb_was
import wb_recipe

IMAGES=('subscription','local','provided')
PREFERENCES=Path(__file__).resolve().parents[1]/'.workbench-setup.json'
IMAGE_MODELS={
    'krea2_turbo_int8_convrot.safetensors':('diffusion_models','https://huggingface.co/Comfy-Org/Krea-2'),
    'qwen3vl_4b_bf16.safetensors':('text_encoders','https://huggingface.co/Comfy-Org/Krea-2'),
    'qwen_image_vae.safetensors':('vae','https://huggingface.co/Comfy-Org/Krea-2'),
    'minimax_h3_image_pruned_int8_convrot.safetensors':('diffusion_models','https://huggingface.co/Comfy-Org/MiniMax-H3-Image'),
    'minimax_h3_image_vae_fp16.safetensors':('vae','https://huggingface.co/Comfy-Org/MiniMax-H3-Image'),
    'qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors':('text_encoders','https://huggingface.co/Comfy-Org/MiniMax-H3'),
}

def selected():
    return load(PREFERENCES) if PREFERENCES.is_file() else {}

def image_inventory(choice,info,root):
    route=choice.get('image_route')
    ready=choice.get('image_ready',False)
    issues=[]
    if route=='subscription':
        if not ready:issues.append('Confirm the host image tool or your own subscription adapter is usable (--image-ready). No adapter is bundled.')
    elif route=='local':
        if not ready:issues.append('Configure your own local Krea2/H3-Image image runner, then confirm --image-ready; the video runner does not generate stills.')
        for name,(folder,source) in IMAGE_MODELS.items():
            if not root or not (root/'models'/folder/name).is_file():
                issues.append(f'Image weight: {name}; source {source}; target models/{folder}/ (external model paths need separate verification)')
        for name in ('UNETLoader','CLIPLoader','VAELoader','KSampler','MiniMaxH3ImageConditioning','VAEDecode','SaveImage'):
            if info is None or name not in info:issues.append('Verify local image node '+name+' — https://github.com/Comfy-Org/ComfyUI')
    elif route!='provided':issues.append('Choose image_route: subscription (preferred for spatial edits), local, or provided images')
    return dict(route=route,adapter_confirmed=ready,issues=issues,
                preferred='Your authorized ChatGPT/Codex subscription image tool; quota applies, no per-image API purchase',
                fallback='Configure local Krea2 + H3-Image, or bring finished images. See docs/IMAGES.md')

def inventory(plan,choice,root=None,online=False,verify=False):
    info=None
    if online:
        try:info=api('/object_info')
        except OSError:pass
    graphs=[]
    settings_issues=[]
    if plan['mode']=='fast':
        if fast.route(plan)=='obvpm':
            settings=choice.get('obvpm_settings')
            if settings:
                try:fast.provider_settings(settings)
                except (OSError,ValueError,TypeError) as exc:settings_issues.append('Local provider settings unavailable/invalid; select standard or supply your licensed workflow: '+str(exc))
            templates=load(Path(__file__).parent/'rezepte/fast_obvpm.json')
            for name in ('start','follow'):
                g=copy.deepcopy(templates[name])
                if 'scenes' not in plan or any(c.get('refs') for c in plan['scenes']):
                    fast.references(g,['character.png'],vae='3')
                graphs.append(g)
        else:
            names={'stock4' if c.get('stock4') else 'fast' for c in plan.get('scenes',[{}])}
            for name in sorted(names):
                g=fast.template(name,fast.route(plan))
                wants_refs=any(c.get('refs') for c in plan['scenes'] if ('stock4' if c.get('stock4') else 'fast')==name) if 'scenes' in plan else True
                if wants_refs:fast.references(g,['character.png'])
                graphs.append(g)
    else:
        names=['s11','s12','s21','s22','decode']
        stop=plan.get('stage') or (3 if plan.get('uhd') else 2)
        names=names[:2] if stop==1 else names+(['uhd','uhddec'] if stop==3 else [])
        if wb_recipe.active(plan):names=['s11','s12','decode']
        graphs=[copy.deepcopy(GRAPHS[n]) for n in names]
        if wb_recipe.active(plan):wb_recipe.convert(graphs)
    # Clip selectors are generated assets, not installation prerequisites.
    checked_info=copy.deepcopy(info)
    if checked_info and 'H3LoadMCtx (obvpm)' in checked_info:
        for group in ('required','optional'):
            fields=checked_info['H3LoadMCtx (obvpm)'].get('input',{}).get(group,{})
            if 'clip' in fields:fields['clip']=['STRING',{}]
    if plan['mode']=='quality' and plan.get('scenes'):
        wb_was.validate(plan)
        wb_was.preflight(plan,graphs)
    report=requirements(graphs,checked_info,root,verify,plan.get('models'))
    if plan['mode']=='quality':
        report['optional_was']=wb_was.inventory(root,info)
    report['issues'].extend(settings_issues)
    if plan['mode']=='fast' and fast.route(plan)=='obvpm':
        report['issues'].extend(fast.capabilities(info,root))
        if not choice.get('obvpm_settings'):report['issues'].append('Supply --obvpm-settings with your own licensed local API workflow; no provider settings are bundled')
    if online and info is None:report['issues'].append('Local ComfyUI unavailable at 127.0.0.1:8188; nothing was started')
    if not online:report['issues'].append('Node versions and backend loader paths unverified; repeat setup --online when your single local backend is running')
    report['images']=image_inventory(choice,info,root)
    report['ready']=not report['issues'] and not report['images']['issues'] and not report.get('warnings')
    if plan['mode']!='fast':
        report['model_targets']={name:'models/'+spec['folder']+'/'+name for name,spec in report['models'].items()}
        return report
    report['chosen_fast']=fast.route(plan)
    if report['chosen_fast'] in fast.INT8_ROUTES:
        report['experimental']='pi-H3 DWD on stock INT8. Untested here on RTX 30 and 40. Check docs/PI_H3.md before downloading.'
    else:
        report['preferred_fast']='OBVPM PMD: less colour drift in one five-link test; obtain provider software/license yourself'
        report['free_fast']='standard: complete pi-H3 DWD path without any paid extension'
    report['model_targets']={name:'models/'+spec['folder']+'/'+name for name,spec in report['models'].items()}
    return report

def configure(a):
    choice=selected()
    for name in ('image_route','fast_route','obvpm_settings'):
        if getattr(a,name,None) is not None:choice[name]=getattr(a,name)
    if getattr(a,'image_ready',False):choice['image_ready']=True
    if getattr(a,'llm_server',None) is not None:
        name=PureWindowsPath(a.llm_server).name
        if a.llm_server.strip().startswith('['):
            raise ValueError(f'--llm-server: {a.llm_server} is no name. It would allow every program that nvidia-smi cannot name.')
        if name.lower().startswith('python'):
            raise ValueError('--llm-server: "python" would allow every Python program, a second ComfyUI too. Use an LLM server with its own program name.')
        choice.update(llm_server=name,llm_sleeps=bool(name) and getattr(a,'llm_sleeps',False))
    elif getattr(a,'llm_sleeps',False):raise ValueError('--llm-sleeps goes together with --llm-server PROGRAM')
    if getattr(a,'image_route',None) and a.image_route!=selected().get('image_route'):
        choice['image_ready']=getattr(a,'image_ready',False)
    root=getattr(a,'comfy_root',None) or (Path(choice['comfy_root']) if choice.get('comfy_root') else None)
    if root:choice['comfy_root']=str(root)
    if choice.get('obvpm_settings') and choice.get('fast_route')=='obvpm':
        choice['obvpm_settings']=str(Path(choice['obvpm_settings']).resolve())
    if a.mode!='quality' and (a.uhd or getattr(a,'stage',None)):raise ValueError('Stages 1 to 3 (and 4K) belong to quality mode')
    if a.mode!='pi-h3' and getattr(a,'fast_route',None):raise ValueError('--fast-route belongs to --mode pi-h3')
    if a.mode=='pi-h3':plan=dict(mode='fast',fast_route=choice.get('fast_route','standard'))
    elif a.mode=='fast':plan=wb_recipe.plan_fields()
    else:plan=dict(mode='quality',uhd=a.uhd,stage=getattr(a,'stage',None))
    report=inventory(plan,choice,root,getattr(a,'online',False),getattr(a,'verify',False))
    print(json.dumps(report,indent=2))
    if choice.get('image_route') not in IMAGES or a.mode=='pi-h3' and choice.get('fast_route') not in fast.ROUTES:
        raise ValueError('Choose explicitly: setup --image-route subscription|local|provided, and for --mode pi-h3 also --fast-route '
                         +'|'.join(fast.ROUTES)+'. Nothing was selected or downloaded.')
    choice['last_inventory']=report
    save(PREFERENCES,choice)
    print('Saved local choices. Repeat setup to rescan or change them. Missing prerequisites still need attention.')
    return choice

def apply(plan):
    choice=selected()
    if choice.get('image_route') not in IMAGES or plan['mode']=='fast' and choice.get('fast_route') not in fast.ROUTES:
        # A first invocation gives the actual inventory before requesting choices.
        report=inventory(plan,choice)
        print(json.dumps(report,indent=2))
        raise ValueError('First start: run setup and choose the image route (for --mode pi-h3 also the Fast route). No download or project created.')
    plan['image_route']=choice['image_route']
    if plan['mode']=='fast' and choice['fast_route'] in fast.INT8_ROUTES:
        plan['fast_route']=choice['fast_route']
    if plan['mode']=='fast' and choice['fast_route']=='obvpm':
        if not choice.get('obvpm_settings'):raise ValueError('Configure your own local --obvpm-settings, or explicitly select standard')
        plan.update(fast_route='obvpm',obvpm_settings=choice['obvpm_settings'])
    root=Path(choice['comfy_root']) if choice.get('comfy_root') else None
    print(json.dumps(inventory(plan,choice,root),indent=2))
    return plan
