"""Agent-driven film production. Run doctor before planning a new film."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid
import wave
try:import numpy   # the job modules need it at import: say so before a traceback does
except ModuleNotFoundError:sys.exit('Filmworkbench: Python module numpy is missing. Install it with: python -m pip install numpy psutil')
from wb_graph import GRAPHS, requirements, api
import wb_setup
import wb_was
import wb_fast
import wb_recipe
import wb_review as review
import wb_scene_retry as scene_retry
import wb_continuity as continuity
import wb_quick_hd
from wb_receipt import ff, load, save, sha
from wb_backend import RenderFailed
from wb_jobs import (binding, schedule, key, run_job, visible, dims, target, voice_gate, refs_gate, trial_voice_gate, memory, S1_FORMATS,
                     deferred, latents_only, decode_s2_part, InputChanged)

MODES=('quality','fast','pi-h3')     # pi-h3 is the older fast mode, saved as "mode": "fast" in its projects
STAGES={1:('preview','stage 1, first film'),2:('master','stage 2, 1080p master'),3:('final4k','stage 3, 4K')}
TECHNICAL=('s1decode','s2','decode','uhd','uhddec','preview','master','final4k')

def preset(brief,mode,uhd,family,guided,s1_format=None,stage=None):
    if mode!='quality' and (uhd or stage):raise ValueError('Stages 1 to 3 (and 4K) belong to quality mode')
    if mode!='quality' and s1_format:raise ValueError('--s1-format belongs to quality mode')
    if uhd and stage not in (None,3):raise ValueError('--uhd means --stage 3')
    plan=dict(brief=brief,mode='fast' if mode=='pi-h3' else 'quality',family=family,review='guided' if guided else 'autonomous',
              scenes=[dict(image='opening.png',refs=[],shots=[dict(prompt='',frames=243,seed=1234)])])
    if mode=='fast':plan.update(wb_recipe.plan_fields())
    if mode=='quality':plan.update(stage=stage or (3 if uhd else 2),s1_format=s1_format or '960x544',voice_samples=True)
    # Written into new projects only. An existing project without the field keeps its recorded bindings.
    if plan.get('s1_format')=='960x544':plan['defer_s2_decode']=True
    return plan

def warn(notes):
    """A warning stops nothing. Put it where it is seen: on stderr, apart from the report."""
    for note in notes:print('WARNING:',note,file=sys.stderr)

def doctor(a,plan=None):
    if plan is None:
        plan=preset('',a.mode,a.uhd,a.family,a.guided,stage=a.stage)
        if a.mode=='pi-h3':
            choice=wb_setup.selected()
            chosen=getattr(a,'fast_route',None) or choice.get('fast_route','standard')
            if chosen=='obvpm':plan.update(fast_route=chosen,obvpm_settings=choice.get('obvpm_settings'))
            if chosen in wb_fast.INT8_ROUTES:plan['fast_route']=chosen
        if a.stock4 and a.mode!='pi-h3':raise ValueError('Use --mode pi-h3 --stock4')
        if getattr(a,'fast_route',None) and a.mode!='pi-h3':raise ValueError('--fast-route belongs to --mode pi-h3')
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
        if k=='s1decode':names.add('decode')
        if k=='fast':names.add('stock4' if plan['scenes'][job[1]].get('stock4') else 'fast')
        if k in ('decode','uhd','uhddec'):names.add(k)
    graphs=[copy.deepcopy(GRAPHS[k]) for k in sorted(names)]
    if wb_recipe.active(plan):wb_recipe.convert(graphs)
    wb_was.preflight(plan,graphs)
    if plan['mode']=='quality':
        graphs.append({'ref':dict(class_type='ImageScaleToTotalPixels',inputs=dict(image=['ref',0],
                       upscale_method='lanczos',megapixels=.5,resolution_steps=32)),
                       'audio':dict(class_type='LoadAudio',inputs=dict(audio='voice.wav'))})
    info=None
    if a.online:
        try:info=api('/object_info')
        except OSError:pass
    saved=wb_setup.selected().get('comfy_root')
    if a.comfy_root is None and saved:a.comfy_root=Path(saved)
    result=requirements(graphs,info,a.comfy_root,a.verify,plan.get('models'))
    result['optional_was']=wb_was.inventory(a.comfy_root,info)
    result['was_scenes']=[i for i,sc in enumerate(plan['scenes']) if sc.get('s1_adapter')==wb_was.CHOICE]
    if info is None and not a.comfy_root:
        result['issues'].append('Nothing was checked on this computer. Add --comfy-root PATH (model files) and --online (add-ons).')
    if a.online and info is None:result['issues'].append('Start your local ComfyUI at 127.0.0.1:8188 and repeat.')
    print(json.dumps(result,indent=2))
    warn(result.get('warnings',[]))
    if result['issues']:raise ValueError('Resolve the listed issues. No models were installed.')

def attestation(a,plan):
    if not (a.note or '').strip() or not a.by:raise ValueError('Record actual review with --by and --note')
    expected='user' if plan['review']=='guided' else plan['family']+'/'
    if not (a.by=='user' if expected=='user' else a.by.startswith(expected) and len(a.by)>len(expected)):
        raise ValueError('Reviewer must be user (guided) or FAMILY/reviewer-id (autonomous)')
    return dict(by=a.by,note=a.note,at=time.time())

HASHES={}
def unchanged(path,digest):
    """Hash a file once per process. A long run would otherwise reread every take before every job."""
    info=os.stat(path)
    mark=(info.st_size,info.st_mtime_ns)
    if HASHES.get(path,(None,))[0]!=mark:HASHES[path]=(mark,sha(path))
    return HASHES[path][1]==digest

def affected(job,records,plan,jobs):
    """Records that a retry sets aside. Earlier stages pull everything after them; the 4K steps only what uses them."""
    names={key(j):j for j in jobs}
    j=names.get(job,('old',))
    keys=list(records)
    if j[0]=='uhd':hit=lambda k:k==job or k=='final4k' or names.get(k,('',))[0]=='uhddec' and names[k][1:3]==j[1:]
    elif j[0]=='uhddec':hit=lambda k:k in (job,'final4k') or records[k]['binding'].get('uhd_window',plan.get('uhd_window',158))!=plan.get('uhd_window',158)
    elif j[0]=='s1decode' and wb_recipe.active(plan):hit=lambda k:k in (job,'preview')
    elif j[0] in ('master','final4k'):hit=lambda k:k in (job,'final4k')
    elif j[0]=='old':return keys[keys.index(job):]
    else:
        order=list(names)
        hit=lambda k:k not in order or order.index(k)>=order.index(job)
    return [k for k in keys if hit(k)]

def check_assembly_inputs(records,jobs):
    """A saved quality preview or fast master cannot contain an outstanding take."""
    take,film=('fast','master') if jobs and jobs[0][0]=='fast' else ('s1','preview')
    saved=records.get(film,{})
    if 'file' not in saved and not saved.get('accepted'):return
    for job in jobs:
        if job[0] not in (take,'s1decode'):break
        name=key(job)
        if not records.get(name,{}).get('accepted'):
            raise ValueError(f'{film.capitalize()} is out of date: {name} has not been accepted. '
                             f'For appended takes use retry PROJECT --job {film} --note "added takes". '
                             f'This sets aside the {film} and any later stages. For edited takes retry the first change.')

def decode_parents(plan,records,c,source='s2'):
    return [records[key((source,c,i))]['latent_sha'] for i in range(len(plan['scenes'][c]['shots']))]

def decode_artifacts(out,path):
    """Keep the same ticket, server graph and input bindings through review and resume."""
    files=[out/'graph.json',out/'submission.json',out/'history.json',Path(str(path)+'.provenance/receipt.json')]
    return [dict(file=str(f),sha=sha(f)) for f in files]

def check_deferred(plan,records,job,r):
    if job[0]=='s2':
        roles={item.get('role') for item in r.get('artifacts',[])}
        if r.get('accepted') and ('file' in r or not r.get('latent') or not r.get('latent_sha')
                or not {'lat_ein','graph','ticket','history','lat_ein_receipt','lat_r2_receipt'}<=roles):
            raise ValueError('Incomplete deferred S2 record. Retry '+key(job))
        return
    ready='file' in r or r.get('accepted')
    if ready and (not r.get('file') or not r.get('file_sha')):
        raise ValueError('Incomplete deferred decode. Retry '+key(job))
    parents=decode_parents(plan,records,job[1])
    if (ready or 'parents' in r or 'fallback_parts' in r) and r.get('parents')!=parents:
        raise ValueError('Changed deferred decode inputs. Retry '+key(job))
    if 'fallback_parts' not in r and 'exception' not in r:return
    parts=r.get('fallback_parts',[])
    if len(parts)!=len(parents):raise ValueError('Wrong number of fallback parts. Retry '+key(job))
    for i,part in enumerate(parts):
        if part.get('index')!=i or part.get('parent_sha')!=parents[i]:
            raise ValueError('Changed fallback order or parent. Retry '+key(job))
        if 'file' not in part and not ready:continue
        if not part.get('file') or not unchanged(part['file'],part.get('sha')):
            raise ValueError('Changed fallback part. Retry '+key(job))
        receipt=part['file']+'.provenance/receipt.json'
        if not unchanged(receipt,part.get('receipt_sha')):
            raise ValueError('Changed fallback receipt. Retry '+key(job))
        proof=load(receipt)
        source=records[key(('s2',job[1],i))]['latent']
        if (proof['output']!=part['sha'] or proof['inputs'].get(source)!=parents[i]
                or proof['settings'].get('index')!=i or proof['settings'].get('parent_sha')!=parents[i]):
            raise ValueError('Fallback receipt does not match parent. Retry '+key(job))

def checked(p,plan,st,jobs,through_preview=False):
    records=st['records']
    unknown=set(records)-{key(j) for j in jobs}
    if unknown:
        raise ValueError('Schedule changed. Retry from the first affected job: '+next(k for k in records if k in unknown))
    check_assembly_inputs(records,jobs)
    for j in jobs:
        r=records.get(key(j))
        if r is None:return j
        if r['binding']!=binding(p,plan,j):raise ValueError('Changed inputs. Retry '+key(j))
        if deferred(plan,j):check_deferred(plan,records,j,r)
        if wb_recipe.joint(plan,j) and r.get('accepted') and ('file' in r or not r.get('latent') or not r.get('latent_sha') or not r.get('artifacts')):
            raise ValueError('Incomplete clip record. Retry '+key(j))
        if plan.get('trial_join') and r.get('accepted') and j[0] in ('s1','s1decode'):
            if not r.get('file') or j[0]=='s1' and not r.get('latent'):
                raise ValueError('Missing trial output. Retry '+key(j))
        if j[0]=='s1decode' and wb_recipe.active(plan) and r.get('accepted') and not all(r.get(k) for k in ('file','file_sha','artifacts')):
            raise ValueError('Incomplete scene record. Retry '+key(j))
        if j[0]=='s1decode' and r.get('parents')!=decode_parents(plan,records,j[1],'s1'):
            raise ValueError('Changed latents of the clips. Retry '+key(j))
        for field in ('file','latent'):
            if field in r and not unchanged(r[field],r[field+'_sha']):raise ValueError('Changed output. Retry '+key(j))
        for item in r.get('artifacts',[]):
            if not unchanged(item['file'],item['sha']):raise ValueError('Changed context artifact. Retry '+key(j))
        if not r.get('accepted'):return j
        if through_preview and j[0]=='preview':return None
    return None

def set_stage(p,plan,st,to,note):
    """Change how far this film goes. Raising it keeps every accepted take; lowering it needs a reason."""
    if plan['mode']!='quality':raise ValueError('Only quality films have stages')
    if wb_recipe.active(plan):raise ValueError('A Fast film ends with its own 1080p file. For stage 2 or 3 start the film again in Quality.')
    before=target(plan)
    if to<before and not note:raise ValueError('Give the reason for the lower stage with --note')
    new=copy.deepcopy(plan)
    new.pop('uhd',None)
    new['stage']=to
    jobs=schedule(new)
    records=st['records']
    check_assembly_inputs(records,jobs)
    beyond=[k for k in records if k not in {key(j) for j in jobs}]
    if beyond and to>=before:raise ValueError(f'Retry {beyond[0]} first. It belongs to an older version of this film.')
    if beyond:st.setdefault('retries',[]).append(dict(note=note,records={k:records.pop(k) for k in beyond}))
    save(p/'production.json',new)
    st['stage']=to
    st.setdefault('stages',[]).append(dict(before=before,to=to,note=note,at=time.time()))
    st.pop('delivered',None)
    last=records.get(key(jobs[-1]),{})
    if last.get('accepted'):st['delivered']=dict(sha=last['file_sha'],elapsed_since_init_s=time.time()-st['started'])
    print(f'Target is now {STAGES[to][1]}.')

def remind_preview(st,name):
    """A corrected film is a new film to its viewer. This stops nothing."""
    if name=='preview' and any(name in r['records'] for r in st.get('retries',[])):
        print('Changed since the last preview: have a fresh reviewer watch it without the plan before you accept it (check 5).')

def report(records):
    for job,name in STAGES.values():
        if records.get(job,{}).get('accepted'):print(f'Finished {name}:',records[job]['file'])

def needs_retry(record):
    """ComfyUI confirmed failure, lost the job, its input changed, or an older record names a CUDA fault directly."""
    fault=str(record.get('failure','')).lower()
    return bool(record.get('render_failed') or record.get('input_changed') or record.get('lost')) or fault.strip()=='cuda' or any(
        phrase in fault for phrase in ('cuda error','cuda out of memory','cuda failure','torch.outofmemoryerror'))

def unconfirmed_submission(p,name,record):
    """A saved graph can outlive a controller that never received the server job ID."""
    if not record or 'file' in record or not record.get('id'):return None
    out=p/'runs'/record['id']
    if (out/'graph.json').is_file() and not (out/'submission.json').exists():
        reason=f" ({record['failure']})" if record.get('failure') else ''
        return (f'{name} has no submission.json{reason}. ComfyUI may already have the job. '
                'Check the controller, queue and history first. Only if the job was rejected or lost, '
                f'fix the cause and use retry PROJECT --job {name} --note "what you checked and fixed".')

def failure_message(name,record):
    reason=record.get('failure') or 'ComfyUI reported a failed render.'
    if needs_retry(record):
        restart='After a CUDA or memory error restart ComfyUI.'
        if restart not in reason and not record.get('input_changed'):reason+=f' {restart}'
        return (f'{name} failed before: {reason} Stop and inspect the failed job. Only after resolving the cause, '
                f'use retry PROJECT --job {name} --note "what you checked and fixed".')
    return f'{name} failed before: {reason} Check the cause before using next to resume.'

def scene_inputs(p,plan,job):
    """What a reviewer has seen of a Fast scene when its first clip starts: every clip that is ready."""
    seen={}
    for i in range(len(plan['scenes'][job[1]]['shots'])):
        try:info=binding(p,plan,('s1',job[1],i))
        except (OSError,ValueError):continue
        seen[f's1-{job[1]}-{i}']=hashlib.sha256(json.dumps(info,sort_keys=True).encode()).hexdigest()
    return seen

def reviewed_inputs(p,plan,records,job):
    """The review of an earlier clip in this Fast scene, if it covered exactly these inputs."""
    if not wb_recipe.joint(plan,job) or not job[2]:return None
    review=records.get(key((*job[:2],job[2]-1)),{}).get('input_review') or {}
    return review if key(job) in review.get('scene',{}) and review['scene'][key(job)]==scene_inputs(p,plan,job).get(key(job)) else None

def run(a):
    """Do all technical jobs in a row. Stop at the target, at the next review, at the next take, or at any error."""
    while True:
        p=a.project.resolve()
        plan=load(p/'production.json')
        st=load(p/'progress.json')
        jobs=schedule(plan)
        validate(p,plan,st,jobs,'run')
        job=checked(p,plan,st,jobs) if st.get('plan') else None
        if job:
            continuity.remind(plan,jobs,st['records'],job)
            r=st['records'].get(key(job))
            if r and 'file' in r:
                review.report(st)
                print(key(job),'review '+r['file'],'- then accept or retry')
                remind_preview(st,key(job))
                return
            if r and 'fallback_parts' in r:raise ValueError(clip_fault(p,key(job),r) or 'Resume with decode-fallback or retry '+key(job))
            pending=unconfirmed_submission(p,key(job),r)
            if pending:raise ValueError(pending)
            if r and (r.get('failure') or r.get('render_failed')):raise ValueError(failure_message(key(job),r))
            if job[0] not in TECHNICAL:
                before=reviewed_inputs(p,plan,st['records'],job)
                if not before:
                    print(key(job),'is a new take. Check its image and prompt, then use next.')
                    return
                a.reviewed=before
        a.cmd='next'
        project(a)
        if job is None:return

def open_ticket(out):
    """Does ComfyUI still have this job? After a timeout it can be running. After a restart it is gone."""
    if not (out/'submission.json').exists() or (out/'history.json').exists():return False
    job=load(out/'submission.json')['prompt_id']
    try:
        queue=api('/queue')     # before the history, so a job that ends right now isn't missed
        return any(item[1]==job for k in ('queue_running','queue_pending') for item in queue[k]) or job in api('/history/'+job)
    except (OSError,ValueError) as exc:
        raise ValueError(f'ComfyUI must be running to look up the submitted job ({exc}). Start it and repeat.') from None

def clip_fault(p,name,r):
    """Why the fallback may not send its unfinished clip again without a deliberate retry, or None."""
    for part in r['fallback_parts']:
        if 'file' in part:continue
        out=p/'runs'/r['id']/part.get('id','new')
        if needs_retry(part):reason=part['failure']
        elif (out/'graph.json').is_file() and not (out/'submission.json').exists():
            reason='There is no submission.json, so ComfyUI may already have the job. Check its queue and history first.'
        else:return None
        return (f'{name}, fallback clip {part["index"]+1}: {reason} Resolve the cause, then repeat decode-fallback with '
                '--retry-clip --note "what you checked and fixed".')

def fallback_videos(a,plan,records,c,r,counts,persist):
    """Keep parts below the failed decoder, never reuse its graph or ticket."""
    root=a.comfy_root
    if not root:
        saved=wb_setup.selected().get('comfy_root')
        if saved:root=Path(saved)
    if not root or not (root/'input').is_dir() or not (root/'output').is_dir():
        raise ValueError('Deferred fallback requires --comfy-root with input and output subdirectories')
    parts=r.setdefault('fallback_parts',[dict(index=i,parent_sha=h) for i,h in enumerate(r['parents'])])
    for i,part in enumerate(parts):
        if 'file' in part:continue
        home=a.project.resolve()/'runs'/r['id']
        if 'id' in part:
            waiting=open_ticket(home/part['id'])
            if a.retry_clip and not waiting:
                part.setdefault('failed',[]).append({k:part.pop(k) for k in ('id','failure','render_failed','lost') if k in part}|dict(by=a.by,note=a.note))
                a.retry_clip=False      # for this clip only
            else:
                if not waiting and (home/part['id']/'submission.json').exists() and not (home/part['id']/'history.json').exists():
                    part.update(failure='ComfyUI no longer has the submitted job.',lost=True)
                    persist()
                fault=clip_fault(a.project.resolve(),key(('decode',c)),r)
                if fault:raise ValueError(fault)
        if 'id' not in part:
            part['id']=uuid.uuid4().hex
            persist()
        out=home/part['id']
        out.mkdir(parents=True,exist_ok=True)
        try:
            path=decode_s2_part(plan,root,out,records[key(('s2',c,i))],i,counts[i])
        except Exception as exc:
            part['failure']=str(exc)
            if isinstance(exc,RenderFailed):part['render_failed']=True
            persist()
            raise
        part.pop('failure',None)
        r.setdefault('artifacts',[]).extend(decode_artifacts(out,path))
        part.update(file=str(path),sha=sha(path),receipt_sha=sha(str(path)+'.provenance/receipt.json'))
        persist()
    return [Path(part['file']) for part in parts]

def validate(p,plan,st,jobs,cmd):
    if not st.get('plan'):return
    if cmd not in ('retry','replan','stage'):check_assembly_inputs(st['records'],jobs)
    review.guard(p,plan,st,cmd)
    if st.get('scene_retry') and cmd!='retry':
        if cmd in ('replan','stage'):raise ValueError('Finish the scene retry before changing the layout or stage.')
        scene_retry.verify(p,plan,st,jobs,st['scene_retry'],unchanged)
    if plan['mode']=='quality' and target(plan)!=st.get('stage',target(st['plan']['initial'])):
        raise ValueError('Change the target only with: workbench.py stage PROJECT --to 1|2|3')

def project(a):
    if a.cmd=='run':return run(a)
    p=a.project.resolve()
    plan=load(p/'production.json')
    jobs=schedule(plan)
    st=load(p/'progress.json')
    records=st['records']
    def persist():
        review.handover(st)
        save(p/'progress.json',st)
    if a.cmd=='status':
        review.report(st)
        for c,scene in enumerate(plan['scenes']):
            if scene.get('s1_adapter')==wb_was.CHOICE:
                print(f's1-{c}-* Hybrid + WAS 1.0 (stage 1 only)')
    validate(p,plan,st,jobs,a.cmd)
    def unsent(j):
        """True until ComfyUI has been handed this attempt of a clip. Until then its inputs can still be refused."""
        r=records.get(key(j))
        return not r or 'file' not in r and (bool(r.get('render_failed')) or not (p/'runs'/r['id']/'submission.json').exists())
    if a.cmd=='check':
        try:
            doctor(a,plan)
            for j in jobs:
                if j[0] in ('s1','fast'):
                    if unsent(j):refs_gate(plan,j)
                    binding(p,plan,j)
            print(sum(wb_fast.visible(plan,i,s) for c in plan['scenes'] for i,s in enumerate(c['shots']))/24,'seconds')
        finally:warn(memory(plan))   # last, so it is seen below the report, whatever doctor found
        return
    if a.cmd=='stage':
        set_stage(p,plan,st,a.to,a.note)
        persist()
        return
    if a.cmd=='approve':
        if st.get('plan'):raise ValueError('Plan already approved. Update pending prompts and log corrections.')
        if not (p/'plan.md').read_text('utf8').strip():raise ValueError('Write plan.md')
        decision=attestation(a,plan)
        review.prepare(p,plan,st)
        st['plan']=dict(sha=sha(p/'plan.md'),review=decision,initial=copy.deepcopy(plan),
                        clip_ids=bool(st.get('review_version') and not plan.get('trial_join')))
        review.record(st,'plan',decision,a.issue)
        if plan['mode']=='quality':st['stage']=target(plan)
        persist()
        return
    if a.cmd=='retry':
        if not (a.note or '').strip():raise ValueError('Give the correction and reason with --note')
        keys=list(records)
        escape=a.full_retry and st.get('scene_retry',{}).get('start')==a.job
        if a.job not in keys and not escape:raise ValueError(f'No result for {a.job} yet. Existing jobs: '+', '.join(keys))
        old=affected(a.job,records,plan,jobs) if a.job in keys else []
        old,audit=scene_retry.route(p,plan,st,jobs,a.job,old,unchanged,
                                    strict=a.scene_only,full=a.full_retry)
        reopened=scene_retry.reopen(st,old)     # needs the records that go
        st.setdefault('retries',[]).append(dict(note=a.note,records={k:records.pop(k) for k in old}))
        if audit:
            st['retries'][-1]['scene_retry']=audit
            print('Review both cuts and the rebuilt preview. Redo any separate sound edit before mastering.')
        if reopened:st['retries'][-1]['reopen']=reopened
        gone=st['retries'][-1]['records'].get(a.job)
        takes=scene_retry.archived(st)[scene_retry.clip(a.job,gone)] if gone else 0
        if takes>2:print(f'{a.job} has had {takes} takes. Simplify the action before the next one.')
        if 'preview' in old and 'quick_hd' in st:st['retries'][-1]['quick_hd']=st.pop('quick_hd')
        st.pop('delivered',None)
        persist()
        return
    if not st.get('plan'):
        if a.cmd=='status':print('Plan review required');return
        raise ValueError('Review plan.md, then approve')
    # A missing later master must not prevent a CPU copy of the intact stage 1 film.
    job=checked(p,plan,st,jobs,through_preview=a.cmd=='quick-hd')
    if a.cmd=='continuity':
        continuity.sheet(a,plan,records,jobs,job)
        return
    if a.cmd=='replan':
        review.replan(p,plan,st,a.note)
        persist()
        review.report(st)
        return
    if a.cmd=='issue':
        if not records.get(a.job,{}).get('accepted'):
            raise ValueError('Use an accepted job for a later observation.')
        review.record(st,a.job,attestation(a,plan),[a.note])
        persist()
        review.report(st)
        return
    if a.cmd=='quick-hd' or (a.cmd=='next' and job is None):review.report(st)
    def export_hd():
        if plan['mode']!='quality':raise ValueError('Quick HD requires a quality project with stage 1.')
        frames=sum(visible(plan,i,s) for scene in plan['scenes'] for i,s in enumerate(scene['shots']))
        hd=wb_quick_hd.export(p,st,frames)
        before=json.dumps([st.get('quick_hd'),st.get('delivered')])
        st['quick_hd']=hd
        if wb_recipe.active(plan) and st.get('delivered',{}).get('sha')!=hd['file_sha']:
            st['delivered']=dict(sha=hd['file_sha'],elapsed_since_init_s=time.time()-st['started'])
        if json.dumps([hd,st.get('delivered')])!=before:persist()
        if wb_recipe.active(plan):
            print('Delivered:',hd['file'])
        else:print('Quick HD (stage 1 enlarged to 1080p):',hd['file'])
    if a.cmd=='quick-hd':return export_hd()
    if a.cmd=='status':
        report(records)
        hd=wb_quick_hd.current(st)
        if hd:print('Quick HD (stage 1 enlarged to 1080p):',hd['file'])
    if job is None and wb_recipe.active(plan):
        # The film of a Fast project is the 1080p file. It can still be missing after a full disk or an interruption.
        if a.cmd=='next':return export_hd()
        hd=wb_quick_hd.current(st)
        print(f"Delivered: {hd['file']}" if hd else 'Film accepted, but its 1080p file is missing or damaged. Use run to make it again.')
        return
    if job is None:
        print('Delivered:',records[key(jobs[-1])]['file'])
        return
    name=key(job)
    r=records.get(name)
    pending=unconfirmed_submission(p,name,r)
    if a.cmd=='status':
        continuity.remind(plan,jobs,records,job)
        if r and 'file' in r:
            print(name,'review',r['file'])
            remind_preview(st,name)
        elif r and 'fallback_parts' in r:print(clip_fault(p,name,r) or name+' decode-fallback')
        elif pending:print(pending)
        elif r and (r.get('failure') or r.get('render_failed')):print(failure_message(name,r))
        else:print(name,'next')
        return
    if pending:raise ValueError(pending)
    if a.cmd=='accept':
        if name!=a.job or not r or 'file' not in r:raise ValueError('No matching review candidate')
        r['accepted']=attestation(a,plan)
        if getattr(a,'wide',None) is not None:
            continuity.mark_wide(plan,job,r['accepted'],a.wide)
        if name=='preview' and st.pop('scene_retry',None):
            st['records']={key(j):records[key(j)] for j in jobs if key(j) in records}
        review.record(st,name,r['accepted'],a.issue,a.resolve)
        scene_retry.protect(st,name)
        if job==jobs[-1] and not wb_recipe.active(plan):
            st['delivered']=dict(sha=r['file_sha'],elapsed_since_init_s=time.time()-st['started'])
        persist()
        review.report(st)
        print(name,r['file'])
        if name=='preview' and (plan.get('trial_join') or wb_recipe.active(plan)) and target(plan)==1:
            # The review stands, whatever happens to the CPU export.
            try:export_hd()
            except Exception as exc:
                raise ValueError(f'Film accepted. Quick HD failed ({exc}). '
                                 'After fixing the export, run quick-hd PROJECT. No new render is needed.') from exc
        return
    if r and 'file' in r:raise ValueError('Review and accept or retry '+name)
    if a.cmd=='decode-fallback':
        if job[0]!='decode' or not r or not r.get('failure'):
            raise ValueError('Requires a failed joint decode')
        if r.get('input_changed'):raise ValueError(failure_message(name,r))
        if 'fallback_parts' not in r and open_ticket(p/'runs'/r['id']):
            raise ValueError('ComfyUI still has the joint decode. Use next to wait for it or fetch its result.')
        prior=[retry['records'].get(name,{}) for retry in st.get('retries',[])]
        c=job[1]
        parents=decode_parents(plan,records,c)
        if r.get('parents')!=parents or not any(x.get('failure') and x.get('parents')==parents and not x.get('input_changed')
                and x.get('id') and x['id']!=r['id'] and not open_ticket(p/'runs'/x['id']) for x in prior):
            raise ValueError('Investigate and retry joint decode once first')
        from wb_backend import concat,probe
        r['exception']=attestation(a,plan)
        counts=[visible(plan,i,s) for i,s in enumerate(plan['scenes'][c]['shots'])]
        dest=p/'runs'/r['id']/'seams.mp4'
        if deferred(plan,job):
            parts=fallback_videos(a,plan,records,c,r,counts,persist)
            if dest.exists():dest=dest.with_name('seams-'+uuid.uuid4().hex+'.mp4')
        else:
            parts=[Path(records[key(('s2',c,i))]['file']) for i in range(len(counts))]
        result=concat(parts,counts,dest)
        probe(result,sum(counts),*dims(plan)[1])
        r.update(file=str(result),file_sha=sha(result))
        persist()
        print(name, result, 'review every seam before acceptance')
        return
    if r and 'fallback_parts' in r:raise ValueError(clip_fault(p,name,r) or 'Resume with decode-fallback or retry '+name)
    if not a.comfy_root and wb_setup.selected().get('comfy_root'):a.comfy_root=Path(wb_setup.selected()['comfy_root'])
    scene_retry.prerequisites(p,plan,st,job)
    cpu=job[0] in ('preview','master','final4k')
    if not cpu and (not a.comfy_root or not (a.comfy_root/'input').is_dir() or not (a.comfy_root/'output').is_dir()):
        raise ValueError('Specify --comfy-root with input and output subdirectories')
    if unsent(job):
        refs_gate(plan,job)
        if plan.get('trial_join') and job==('s1',0,1):trial_voice_gate(p,plan,records)
    # A terminal backend failure needs a deliberate retry. A timeout with a live
    # submission instead reuses its ticket and fetches the same job.
    if r and not cpu and not needs_retry(r) and (p/'runs'/r['id']/'submission.json').exists() \
            and not (p/'runs'/r['id']/'history.json').exists() and not open_ticket(p/'runs'/r['id']):
        r.update(failure='ComfyUI no longer has the submitted job.',lost=True)
        persist()
    if r and needs_retry(r):raise ValueError(failure_message(name,r))
    if not r:
        if job[0]=='s1' and plan['scenes'][job[1]].get('s1_adapter')==wb_was.CHOICE:
            wb_was.check_selected(wb_was.inventory(a.comfy_root,api('/object_info/'+wb_was.LOADER)),True)
        review.voice_exception(plan,st,job)
        voice_gate(plan,job)
        r=dict(binding=binding(p,plan,job),id=uuid.uuid4().hex,started=time.time())
        if job[0]=='s1decode':r['parents']=decode_parents(plan,records,job[1],'s1')
        if name=='preview' and wb_recipe.active(plan):r['parents']=scene_retry.scene_videos(records)
        if job[0] in ('fast','s1'):r['input_review']=getattr(a,'reviewed',None) or attestation(a,plan)
        if wb_recipe.joint(plan,job) and 'scene' not in r['input_review']:r['input_review']['scene']=scene_inputs(p,plan,job)
        records[name]=r
        persist()
    elif cpu:
        # A half-written CPU result stays in its folder. This attempt gets a new one.
        r['id']=uuid.uuid4().hex
        persist()
    out=p/'runs'/r['id']
    out.mkdir(parents=True,exist_ok=True)
    if job[0]=='decode':
        r['parents']=decode_parents(plan,records,job[1])
    try:
        path,latent=run_job(p,plan,records,job,a.comfy_root,out)
        if latent and not Path(latent).is_file():raise RenderFailed(f'Render finished without its latent {latent}')
        if job[0]=='decode' and deferred(plan,job) or job[0]=='s1decode' and wb_recipe.active(plan):r['artifacts']=decode_artifacts(out,path)
    except Exception as exc:
        r['failure']=str(exc)
        if isinstance(exc,RenderFailed):r['render_failed']=True
        if isinstance(exc,InputChanged):r['input_changed']=True     # putting the old file back proves nothing
        persist()
        pending=unconfirmed_submission(p,name,r)
        if pending:raise ValueError(pending) from exc
        raise
    r['elapsed_s']=time.time()-r['started']
    r.pop('failure',None)
    if latent:r.update(latent=str(latent),latent_sha=sha(latent))
    if latents_only(plan,job):
        if path is not None:raise ValueError('Unexpected video in a job that saves latents only')
        r['accepted']=dict(by='technical',note='Verified the AV grids of the saved latents. Video check follows after the joint decode.')
        if job[0]=='s2':check_deferred(plan,records,job,r)
        persist()
        print(name,latent,'latents checked, video follows with the joint decode')
        return
    r.update(file=str(path),file_sha=sha(path))
    if job[0] in ('s1decode','s2','decode','uhd','uhddec') and not wb_recipe.reviewed(plan,job):
        r['accepted']=dict(by='technical',note='Decoded media and checked format, frame count and expected streams')
    persist()
    if 'accepted' not in r:review.report(st)
    print(name,path, 'technical check passed' if 'accepted' in r else 'review required')
    remind_preview(st,name)

def cut_voice(a):
    """The receipt tells a later retake whether the sample came from a clip that has been set aside."""
    clip,result=a.clip.resolve(),(a.project/a.name).resolve()
    result.relative_to(a.project.resolve())
    if result.suffix.lower()!='.wav' or result.exists() or Path(str(result)+'.provenance').exists():raise ValueError('Give a new .wav name inside the project with --name')
    if a.at<0 or not 2<=a.seconds<=5:raise ValueError('Cut 2 to 5 seconds')
    with tempfile.TemporaryDirectory(dir=a.project) as folder:
        cut=Path(folder)/result.name
        options=('-ss',a.at,'-t',a.seconds,'-i',clip,'-vn','-ac','1','-ar','44100')
        subprocess.run(['ffmpeg','-nostdin','-v','error',*map(str,options),str(cut)],check=True)
        with wave.open(str(cut),'rb') as audio:
            if abs(audio.getnframes()/44100-a.seconds)>.1:raise ValueError('The clip ends too early. Choose another place.')
        result.parent.mkdir(parents=True,exist_ok=True)
        ff(*options,result)     # again under its final name, so that the receipt and every index point there
    print(result,'Listen to it: one person, a complete phrase, no other sound.')

def main(argv=None):
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(line_buffering=True)   # show progress in logs
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    sheet=sub.add_parser('continuity',help='compare visible frames across a take and its preceding cut, without rendering')
    sheet.add_argument('project',type=Path)
    sheet.add_argument('--job',required=True,help='current review candidate or earlier accepted s1 / fast job')
    sheet.add_argument('--out',required=True,type=Path,help='new .jpg with a matching .json for the coordinator')
    sheet.add_argument('--mark',type=int,nargs='+',default=[],help='additional cuts at visible frame numbers, first frame is 0')
    sheet.add_argument('--anchor',help='compare a particular earlier view, e.g. s1-0-0:89')
    sub.add_parser('quick-hd',help='enlarge an accepted stage 1 film to 1080p on the CPU').add_argument('project',type=Path)
    change=sub.add_parser('replan',help='record a change to the remaining clip sequence and continue')
    change.add_argument('project',type=Path)
    change.add_argument('--note',required=True,help='reason and where each affected action went')
    voice=sub.add_parser('voice',help='cut a voice sample and record which clip it comes from')
    voice.add_argument('project',type=Path)
    voice.add_argument('--clip',type=Path,required=True,help='finished clip in which this person speaks alone')
    voice.add_argument('--at',type=float,required=True,help='start in seconds')
    voice.add_argument('--seconds',type=float,required=True,help='length, 2 to 5')
    voice.add_argument('--name',required=True,help='new file in the project, for example anna.wav')
    for cmd in ('setup','init','doctor','approve','status','check','next','run','accept','retry','issue','stage','decode-fallback'):
        p=sub.add_parser(cmd)
        if cmd not in ('setup','doctor'):p.add_argument('project',type=Path)
        if cmd in ('setup','init','doctor'):
            p.add_argument('--mode',choices=MODES,default='quality',help='quality (default), fast (one pass at 1344x768, no stage 2 or 3), or the older pi-h3')
            p.add_argument('--stage',type=int,choices=[1,2,3],help='how far quality goes: 1 first film, 2 1080p master (default), 3 4K')
            p.add_argument('--uhd',action='store_true',help='same as --stage 3')
            p.add_argument('--family',choices=['codex','claude','local'],default='codex')
            p.add_argument('--guided',action='store_true')
        if cmd=='setup':
            p.add_argument('--image-route',choices=wb_setup.IMAGES)
            p.add_argument('--fast-route',choices=wb_fast.ROUTES)
            p.add_argument('--image-ready',action='store_true')
            p.add_argument('--obvpm-settings')
            p.add_argument('--llm-server',metavar='PROGRAM',help='your local LLM server, for example llama-server.exe: it may stay loaded while clips render (--llm-server= forgets it)')
            p.add_argument('--llm-sleeps',action='store_true',help='that server unloads its model when idle: before each render, wait until half of the graphics card is free, if nvidia-smi can tell')
        if cmd=='init':
            p.add_argument('--brief',required=True)
            p.add_argument('--s1-format',choices=list(S1_FORMATS),help='stage 1 frame size, default 960x544')
        if cmd=='decode-fallback':
            p.add_argument('--retry-clip',action='store_true',help='after you resolved the cause: render the failed or lost clip of the fallback again')
        if cmd=='stage':
            p.add_argument('--to',type=int,choices=[1,2,3],required=True)
            p.add_argument('--note')
        if cmd=='doctor':
            p.add_argument('--stock4',action='store_true')
            p.add_argument('--fast-route',choices=wb_fast.ROUTES)
        if cmd in ('setup','check','doctor','next','run','decode-fallback'):p.add_argument('--comfy-root',type=lambda s:Path(s).resolve())
        if cmd in ('setup','check','doctor'):
            p.add_argument('--online',action='store_true')
            p.add_argument('--verify',action='store_true')
        if cmd in ('approve','next','run','accept','retry','issue','decode-fallback'):
            p.add_argument('--by')
            p.add_argument('--note')
        if cmd in ('accept','retry','issue'):p.add_argument('--job',required=True)
        if cmd=='retry':
            scope=p.add_mutually_exclusive_group()
            scope.add_argument('--full-retry',action='store_true',help='Also set aside all later scenes after this take')
            scope.add_argument('--scene-only',action='store_true',help='Require a complete Quality preview and fixed layout. Source dependencies still trigger a full retry.')
        if cmd in ('approve','accept'):
            p.add_argument('--issue',action='append',default=[],help='open observation with time and effect (repeatable)')
        if cmd=='accept':
            p.add_argument('--wide',type=int,help='last clear view of positions in this take (visible frame, counting from 0)')
            p.add_argument('--resolve',type=int,action='append',default=[],help='verified issue number from status (repeatable)')
    a=parser.parse_args(argv)
    if a.cmd=='setup':
        choice=wb_setup.configure(a)
        warn(choice['last_inventory'].get('warnings',[]))
        return choice
    if a.cmd=='doctor':return doctor(a)
    if a.cmd=='init':
        plan=preset(a.brief,a.mode,a.uhd,a.family,a.guided,a.s1_format,a.stage)
        wb_setup.apply(plan)
        a.project.mkdir(parents=True)
        save(a.project/'production.json',plan)
        save(a.project/'progress.json',dict(started=time.time(),records={},review_version=1))
        print('Write plan.md and complete production.json.')
        print('When reviewing a film plan, compare scene openings and intended viewer reactions. Where does the staging repeat as the story advances?')
        if a.mode in ('quality', 'fast'):
            print('When should viewers notice a reaction and understand its consequence? What would they lose without a cut or with a shorter pause?')
            print('Can the decisive move still happen in the opening picture? Leave room for it. See docs/ACTION_STAGING.md.')
        else:
            print('Ask what the viewer would lose without a cut. A reaction or time to understand can be enough.')
        print('For a critical return, plan common floor or table landmarks. See docs/GROUND.md.')
        print('For movement, plan landmarks and the earliest plausible arrival. Drop any remaining approach once the goal is reached.')
        return
    if not (a.project/'production.json').is_file():raise ValueError(f'No film project at {a.project}')
    lock=a.project/'controller.lock'
    if a.cmd=='status':return project(a)
    if a.cmd=='voice':return cut_voice(a)
    try:
        with lock.open('x') as f:f.write(str(os.getpid()))
    except FileExistsError:
        raise ValueError(f'Another command is working on this film (process {lock.read_text()}). If that process has ended, move {lock} away.') from None
    try:project(a)
    finally:lock.unlink()

if __name__=='__main__':
    try:main()
    except Exception as exc:sys.exit(f'Filmworkbench: {exc}')
