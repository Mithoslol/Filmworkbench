"""Agent-driven film production. Run doctor before planning a new film."""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time
import uuid
from wb_graph import GRAPHS, requirements, api
import wb_setup
import wb_fast
from wb_receipt import load, save, sha
from wb_jobs import binding, schedule, key, run_job, visible

def preset(brief,mode,uhd,family,guided):
    if mode=='fast' and uhd:raise ValueError('Deno requires Quality S2 latents')
    return dict(brief=brief,mode=mode,uhd=uhd,family=family,review='guided' if guided else 'autonomous',
                scenes=[dict(image='opening.png',refs=[],shots=[dict(prompt='',frames=243,seed=1234)])])

def doctor(a,plan=None):
    if plan is None:
        plan=preset('',a.mode,a.uhd,a.family,a.guided)
        if a.mode=='fast':
            choice=wb_setup.selected()
            chosen=getattr(a,'fast_route',None) or choice.get('fast_route','standard')
            if chosen=='obvpm':plan.update(fast_route=chosen,obvpm_settings=choice.get('obvpm_settings'))
        if a.stock4 and a.mode!='fast':raise ValueError('Use --mode fast --stock4')
        plan['scenes'][0]['stock4']=a.stock4
        plan['scenes'][0]['shots']*=2
    if plan['mode']=='fast':
        schedule(plan)
        choice=dict(wb_setup.selected())
        if a.comfy_root is None and choice.get('comfy_root'):a.comfy_root=Path(choice['comfy_root'])
        choice.update({k:plan[k] for k in ('fast_route','obvpm_settings') if k in plan})
        result=wb_setup.inventory(plan,choice,a.comfy_root,a.online,a.verify)
        print(json.dumps(result,indent=2))
        if result['issues']:raise ValueError('Resolve the listed issues. No models were installed.')
        return
    names=set()
    for job in schedule(plan):
        k=job[0]
        if k in ('s1','s2'):names.add(k+str(min(2,job[2]+1)))
        if k=='fast':names.add('stock4' if plan['scenes'][job[1]].get('stock4') else 'fast')
        if k in ('decode','uhd'):names.add(k)
    graphs=[copy.deepcopy(GRAPHS[k]) for k in sorted(names)]
    if plan['mode']=='quality':
        graphs.append({'ref':dict(class_type='ImageScaleToTotalPixels',inputs=dict(image=['ref',0],
                       upscale_method='lanczos',megapixels=.5,resolution_steps=32)),
                       'audio':dict(class_type='LoadAudio',inputs=dict(audio='voice.wav'))})
    info=None
    if a.online:
        try:info=api('/object_info')
        except OSError:pass
    result=requirements(graphs,info,a.comfy_root,a.verify,plan.get('models'))
    if a.online and info is None:result['issues'].append('Start your local ComfyUI at 127.0.0.1:8188 and repeat.')
    print(json.dumps(result,indent=2))
    if result['issues']:raise ValueError('Resolve the listed issues. No models were installed.')

def attestation(a,plan):
    if not a.note or not a.by:raise ValueError('Record actual review with --by and --note')
    expected='user' if plan['review']=='guided' else plan['family']+'/'
    if not (a.by=='user' if expected=='user' else a.by.startswith(expected) and len(a.by)>len(expected)):
        raise ValueError('Reviewer must be user (guided) or FAMILY/reviewer-id (autonomous)')
    return dict(by=a.by,note=a.note,at=time.time())

def checked(p,plan,st,jobs):
    records=st['records']
    if list(records)!=[key(j) for j in jobs[:len(records)]]:
        raise ValueError('Schedule changed. Retry from first affected job using original plan.')
    for j,r in zip(jobs,records.values()):
        if r['binding']!=binding(p,plan,j):raise ValueError('Changed inputs. Retry '+key(j))
        for field in ('file','latent'):
            if field in r and sha(r[field])!=r[field+'_sha']:raise ValueError('Changed output. Retry '+key(j))
        for item in r.get('artifacts',[]):
            if sha(item['file'])!=item['sha']:raise ValueError('Changed context artifact. Retry '+key(j))
        if not r.get('accepted'):return j
    return jobs[len(records)] if len(records)<len(jobs) else None

def project(a):
    p=a.project.resolve()
    plan=load(p/'production.json')
    jobs=schedule(plan)
    st=load(p/'progress.json')
    records=st['records']
    def persist():save(p/'progress.json',st)
    if a.cmd=='check':
        doctor(a,plan)
        for j in jobs:
            if j[0] in ('s1','fast'):binding(p,plan,j)
        print(sum(wb_fast.visible(plan,i,s) for c in plan['scenes'] for i,s in enumerate(c['shots']))/24,'seconds')
        return
    if a.cmd=='approve':
        if st.get('plan'):raise ValueError('Plan already approved. Update pending prompts and log corrections.')
        if not (p/'plan.md').read_text('utf8').strip():raise ValueError('Write plan.md')
        st['plan']=dict(sha=sha(p/'plan.md'),review=attestation(a,plan),initial=copy.deepcopy(plan))
        persist()
        return
    if a.cmd=='retry':
        if not a.note:raise ValueError('Give the correction and reason with --note')
        keys=list(records)
        old=keys[keys.index(a.job):]
        st.setdefault('retries',[]).append(dict(note=a.note,records={k:records.pop(k) for k in old}))
        st.pop('delivered',None)
        persist()
        return
    if not st.get('plan'):
        if a.cmd=='status':print('Plan review required');return
        raise ValueError('Review plan.md, then approve')
    if st['plan']['sha']!=sha(p/'plan.md') or any(plan[f]!=st['plan']['initial'][f] for f in ('brief','family','review','mode')):
        raise ValueError('Approved story, brief, mode and reviewer family are fixed')
    if st['plan']['initial'].get('uhd') and not plan.get('uhd'):
        raise ValueError('Approved UHD request is still open. Keep the 1080p master.')
    job=checked(p,plan,st,jobs)
    if job is None:
        print('Delivered:',records[key(jobs[-1])]['file'])
        return
    name=key(job)
    r=records.get(name)
    if a.cmd=='status':
        print(name, 'review '+r['file'] if r and 'file' in r else 'next')
        return
    if a.cmd=='accept':
        if name!=a.job or not r or 'file' not in r:raise ValueError('No matching review candidate')
        r['accepted']=attestation(a,plan)
        if job==jobs[-1]:
            st['delivered']=dict(sha=r['file_sha'],elapsed_since_init_s=time.time()-st['started'])
        persist()
        print(name,r['file'])
        return
    if r and 'file' in r:raise ValueError('Review and accept or retry '+name)
    if a.cmd=='decode-fallback':
        if job[0]!='decode' or not r or not r.get('failure'):
            raise ValueError('Requires a failed joint decode')
        prior=[retry['records'].get(name,{}) for retry in st.get('retries',[])]
        if not any(x.get('failure') and x.get('parents')==r.get('parents') for x in prior):
            raise ValueError('Investigate and retry joint decode once first')
        from wb_backend import concat,probe
        r['exception']=attestation(a,plan)
        c=job[1]
        counts=[visible('quality',i,s) for i,s in enumerate(plan['scenes'][c]['shots'])]
        parts=[Path(records[key(('s2',c,i))]['file']) for i in range(len(counts))]
        result=concat(parts,counts,p/'runs'/r['id']/'seams.mp4')
        probe(result,sum(counts),1952,1088)
        r.update(file=str(result),file_sha=sha(result))
        persist()
        print(name, result, 'review every seam before acceptance')
        return
    cpu=job[0] in ('preview','master','final4k')
    if not cpu and (not a.comfy_root or not (a.comfy_root/'input').is_dir() or not (a.comfy_root/'output').is_dir()):
        raise ValueError('Specify --comfy-root with input and output subdirectories')
    if not r:
        r=dict(binding=binding(p,plan,job),id=uuid.uuid4().hex,started=time.time())
        if job[0] in ('fast','s1'):r['input_review']=attestation(a,plan)
        records[name]=r
        persist()
    out=p/'runs'/r['id']
    out.mkdir(parents=True,exist_ok=True)
    if job[0]=='decode':
        r['parents']=[v.get('latent_sha') for k,v in records.items() if k.startswith(f's2-{job[1]}-')]
    try:
        path,latent=run_job(p,plan,records,job,a.comfy_root,out)
    except Exception as exc:
        r['failure']=str(exc)
        persist()
        raise
    r.update(file=str(path),file_sha=sha(path),elapsed_s=time.time()-r['started'])
    if latent:r.update(latent=str(latent),latent_sha=sha(latent))
    if job[0] in ('s2','decode','uhd') and plan['review']=='autonomous':
        r['accepted']=dict(by='technical',note='Decoded media and checked format, frame count and expected streams')
    persist()
    print(name,path, 'technical check passed' if 'accepted' in r else 'review required')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    for cmd in ('setup','init','doctor','approve','status','check','next','accept','retry','decode-fallback'):
        p=sub.add_parser(cmd)
        if cmd not in ('setup','doctor'):p.add_argument('project',type=Path)
        if cmd in ('setup','init','doctor'):
            p.add_argument('--mode',choices=['quality','fast'],default='quality')
            p.add_argument('--uhd',action='store_true')
            p.add_argument('--family',choices=['codex','claude','local'],default='codex')
            p.add_argument('--guided',action='store_true')
        if cmd=='setup':
            p.add_argument('--image-route',choices=wb_setup.IMAGES)
            p.add_argument('--fast-route',choices=wb_fast.ROUTES)
            p.add_argument('--image-ready',action='store_true')
            p.add_argument('--obvpm-settings')
        if cmd=='init':p.add_argument('--brief',required=True)
        if cmd=='doctor':
            p.add_argument('--stock4',action='store_true')
            p.add_argument('--fast-route',choices=wb_fast.ROUTES)
        if cmd in ('setup','check','doctor','next'):p.add_argument('--comfy-root',type=lambda s:Path(s).resolve())
        if cmd in ('setup','check','doctor'):
            p.add_argument('--online',action='store_true')
            p.add_argument('--verify',action='store_true')
        if cmd in ('approve','next','accept','retry','decode-fallback'):
            p.add_argument('--by')
            p.add_argument('--note')
        if cmd in ('accept','retry'):p.add_argument('--job',required=True)
    a=parser.parse_args(argv)
    if a.cmd=='setup':return wb_setup.configure(a)
    if a.cmd=='doctor':return doctor(a)
    if a.cmd=='init':
        plan=preset(a.brief,a.mode,a.uhd,a.family,a.guided)
        wb_setup.apply(plan)
        a.project.mkdir(parents=True)
        save(a.project/'production.json',plan)
        save(a.project/'progress.json',dict(started=time.time(),records={}))
        print('Write plan.md and complete production.json.')
        return
    lock=a.project/'controller.lock'
    with lock.open('x') as f:f.write(str(os.getpid()))
    try:project(a)
    finally:lock.unlink()

if __name__=='__main__':
    try:main()
    except Exception as exc:sys.exit(f'Filmworkbench: {exc}')
