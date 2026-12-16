"""Plan, download explicitly, or verify the exact recipe weights. No GPU use."""
import argparse
import json
from pathlib import Path,PureWindowsPath
import shutil
import subprocess
import sys
import render_example as r

SMALL_ENCODER='qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors'

def entries(all_models=False):
    return [m for m in r.load(r.ROOT/'docs/model_sources.json')['models'] if all_models or m['starter']]


def listed(name,weights):
    """An entry built from the runner's weight list."""
    w=weights[name]
    repo,_,rest=w['source'].removeprefix('https://huggingface.co/').partition('/blob/')
    revision,_,remote=rest.partition('/')
    return dict(id=Path(name).stem,name=name,repo_id=repo,revision=revision,remote_path=remote,folder=w['folder'],
                bytes=w['bytes'],sha256=w['sha256'],source=w['source'],starter=False)


def uhd_entries():
    """Extra weights of stage 3 (4K), taken from the production graph and its weight list."""
    weights=r.load(r.ROOT/'tools/rezepte/weights.json')
    graph=r.load(r.ROOT/'tools/rezepte/production.json')['uhd']
    known={m['name'] for m in entries(True)}
    names={v for n in graph.values() for v in n['inputs'].values() if isinstance(v,str) and v in weights}-known
    return [listed(name,weights) for name in sorted(names)]


def small_encoder(models,mapping=None):
    """The same list with the smaller text encoder. A project must name it too: docs/HARDWARE.md. A model map names it
    as the project does, under the standard name."""
    small=listed(SMALL_ENCODER,r.load(r.ROOT/'tools/rezepte/weights.json'))
    standard=next(m['name'] for m in models if m['folder']==small['folder'])
    if PureWindowsPath((mapping or {}).get(standard,SMALL_ENCODER)).name!=SMALL_ENCODER:
        raise ValueError(f'--small-encoder: the model map must lead from {standard} to {SMALL_ENCODER}, as in production.json')
    return [dict(small,mapped_as=standard) if m['name']==standard else m for m in models]


def valid_file(path, model):
    return path.is_file() and path.stat().st_size == model['bytes'] and r.digest(path) == model['sha256']


def download_command(model, staging, hf='hf'):
    return [hf,'download',model['repo_id'],model['remote_path'],'--revision',model['revision'],'--local-dir',str(staging)]


def target_for(root, model, mapping, model_roots=None):
    # Mapping values are loader-relative paths inside this model category.
    category_root=(model_roots or {}).get(model['folder'],root/'models'/model['folder'])
    return r.confined(category_root,mapping.get(model.get('mapped_as',model['name']),model['name']))


def install(model, target, staging, hf):
    if target.exists():
        if not valid_file(target,model):
            raise ValueError(f'Existing file differs; preserved without overwrite: {target}')
        return 'already verified'
    staging.mkdir(parents=True,exist_ok=True)
    subprocess.run(download_command(model,staging,hf),check=True)
    source=r.confined(staging,model['remote_path'])
    if not valid_file(source,model):
        raise ValueError(f'Download size or SHA-256 mismatch: {model["id"]}; not installed')
    target.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation also prevents races from overwriting an existing weight.
    # Interrupted copies are retained and rejected by the next verification.
    with source.open('rb') as src, target.open('xb') as dst:
        shutil.copyfileobj(src,dst,8*1024*1024)
    if not valid_file(target,model):
        raise ValueError(f'Installed copy verification failed: {target}; file retained for inspection')
    return 'downloaded and verified'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--download',action='store_true',help='Download and check the selected files')
    group.add_argument('--verify',action='store_true',help='Read full installed weights and check SHA-256; no network')
    p.add_argument('--all',action='store_true',help='All seven weights for stages 1 and 2, 54.5 GB')
    p.add_argument('--uhd',action='store_true',help='Also include the four stage 3 (4K) weights, 23.8 GB; implies --all')
    p.add_argument('--small-encoder',action='store_true',help='Text encoder in the smaller NVFP4 format, 15.7 instead of 27.1 GB: docs/HARDWARE.md')
    p.add_argument('--comfy-root',type=Path,required=True)
    p.add_argument('--model-map',type=Path,help='JSON mapping canonical filenames to loader-relative paths')
    p.add_argument('--model-root',action='append',default=[],metavar='CATEGORY=PATH',help='Explicit external model category directory; repeat as needed')
    p.add_argument('--cache',type=Path,help='Staging download directory; retained for resumable HF downloads')
    args=p.parse_args()
    if not (args.comfy_root/'models').is_dir(): p.error('--comfy-root must contain an existing models directory')
    extra=uhd_entries() if args.uhd else []
    mapping=r.read_model_map(args.model_map,extra_names=(m['name'] for m in extra))
    selected=entries(args.all or args.uhd)+extra
    if args.small_encoder:
        try:selected=small_encoder(selected,mapping)
        except ValueError as exc:p.error(str(exc))
    model_roots={}
    categories={m['folder'] for m in entries(True)}
    for item in args.model_root:
        category,sep,path=item.partition('=')
        if not sep or category not in categories or not Path(path).is_dir():
            p.error('--model-root requires a known category and an existing directory')
        model_roots[category]=Path(path)
    cache=args.cache or args.comfy_root/'.filmworkbench-downloads'
    hf=shutil.which('hf')
    if args.download and not hf: p.error('Install Hugging Face CLI first: python -m pip install -U huggingface_hub')
    failed=False
    for model in selected:
        target=target_for(args.comfy_root,model,mapping,model_roots)
        stage=r.confined(cache,model['id'])
        item={'id':model['id'],'file':model['name'],'bytes':model['bytes'],'target':str(target),'source':model['source']}
        try:
            if args.verify:
                item['status']='verified' if valid_file(target,model) else 'missing or hash/size mismatch'
                failed |= item['status']!='verified'
            elif args.download: item['status']=install(model,target,stage,hf)
            else:
                item['status']='plan only; nothing downloaded'
                item['command_argv']=download_command(model,stage)
            print(json.dumps(item,ensure_ascii=False),flush=True)
        except (OSError,ValueError,subprocess.CalledProcessError) as exc:
            # Do not echo subprocess environments, credentials or authentication output.
            print(json.dumps({'id':model['id'],'status':'failed','reason':str(exc)},ensure_ascii=False),flush=True)
            failed=True
            break
    return 2 if failed else 0

if __name__=='__main__': raise SystemExit(main())
