"""One deterministic production schedule for an approved film plan."""
from pathlib import Path
from wb_backend import *
import wb_was
import wb_recipe
from wb_graph import compiled
import wb_fast as fast
import wb_uhd as uhd
visible=fast.visible

# s1_format -> (stage 1 frame size, stage 2 frame size). The master is always cropped to 1920x1080.
S1_FORMATS={'864x480':((864,480),(1952,1088)),'960x544':((960,544),(1920,1088))}
ALL_FORMATS={**S1_FORMATS,wb_recipe.FORMAT:((1344,768),(1920,1080))}     # Fast has no stage 2. Its film is enlarged to 1080p.

def dims(plan):
    """Frame sizes of stages 1 and 2. A plan without s1_format keeps the size used before v0.3.0."""
    return ALL_FORMATS[plan.get('s1_format','864x480')]

def deferred(plan,job):
    """Only chains have a joint decoder. A standalone S2 is the master's actual input."""
    return (job[0] in ('s2','decode') and plan.get('defer_s2_decode') is True
            and plan['mode']=='quality' and plan.get('s1_format')=='960x544'
            and len(plan['scenes'][job[1]]['shots'])>1)

def latents_only(plan,job):
    """This clip gets no video of its own. The joint decode of its scene makes the picture."""
    return job[0]=='s2' and deferred(plan,job) or wb_recipe.joint(plan,job)

def target(plan):
    """Last stage this film should reach: 1 fast film, 2 1080p master, 3 4K."""
    n=plan.get('stage',3 if plan.get('uhd') else 2)
    if n not in (1,2,3) or isinstance(n,bool):raise ValueError('stage must be 1, 2 or 3')
    if plan.get('uhd') and n!=3:raise ValueError('Plan asks for uhd and for stage '+str(n)+'. Keep only stage.')
    return n

def asset(p,name):
    path=(p/name).resolve()
    path.relative_to(p.resolve())
    if not path.is_file():raise ValueError(f'Missing project input {name}')
    return path

def schedule(plan):
    mode=plan['mode']
    fast.route(plan)
    fast.chain_warning(plan)
    if mode not in ('fast','quality') or (mode=='fast' and plan.get('uhd')):
        raise ValueError('Choose quality (stage 1, 2 or 3) or fast')
    if mode=='fast' and 'stage' in plan:raise ValueError('Stages 1 to 3 belong to quality mode. Fast mode has no stages.')
    if mode=='fast' and 's1_format' in plan:raise ValueError('s1_format belongs to quality mode')
    wb_recipe.validate(plan)
    if plan.get('s1_format','864x480') not in ALL_FORMATS:raise ValueError('s1_format must be 960x544 or 864x480')
    defer=plan.get('defer_s2_decode',False)
    if type(defer) is not bool or (defer and (mode!='quality' or plan.get('s1_format')!='960x544')):
        raise ValueError('defer_s2_decode must be boolean and requires 960x544 quality when enabled')
    if plan.get('uhd_window',158) not in uhd.WINDOWS:raise ValueError('uhd_window must be 158 or 90')
    stop=target(plan) if mode=='quality' else 2
    s2w,s2h=dims(plan)[1]
    scenes=plan['scenes']
    if not scenes:raise ValueError('Plan at least one scene')
    wb_was.validate(plan)
    trial=plan.get('trial_join',False)
    if not isinstance(trial,bool) or trial and (mode!='quality' or len(scenes)!=1 or
            [s['frames'] for s in scenes[0]['shots']]!=[124,124]):
        raise ValueError('trial_join requires one Quality scene with two 124-frame clips')
    jobs=[]
    for stage in (['fast'] if mode=='fast' else ['s1','s2'] if stop>1 else ['s1']):
        for c,scene in enumerate(scenes):
            if not 1<=len(scene['shots'])<=10:raise ValueError('Use 1 to 10 shots per scene')
            if scene.get('stock4') and mode!='fast':raise ValueError('Stock4 is a fast retake')
            if mode=='fast' and fast.route(plan)=='obvpm' and (scene.get('stock4') or scene.get('flicker') or scene.get('guide_detail',plan.get('guide_detail'))):
                raise ValueError('PMD is not Stock4, Geiru Drop or a last-frame guide variant')
            for i,s in enumerate(scene['shots']):
                n=s['frames']
                if mode=='fast' and fast.route(plan)=='obvpm' and s.get('use',n-(39 if i else 0))!=n-(39 if i else 0):
                    raise ValueError('PMD must deliver the entire new segment before extending its latent context')
                if n not in range(124,346,17) or not isinstance(s['seed'],int) or s['seed']<0:
                    raise ValueError('Use 124..345 frames on the 17k+5 grid and a nonnegative seed')
                minimum=35 if scene.get('match_light',True) and len(scene['shots'])>1 else 3
                if mode=='fast' and not minimum<=fast.visible(plan,i,s)<=n-(39 if fast.route(plan)=='obvpm' and i else int(i>0)):
                    raise ValueError('Invalid visible fast frame count')
                if mode=='quality' and 'use' in s:raise ValueError('Quality trims the context automatically')
                if len(s.get('voices',[]))>3:raise ValueError('Maximum three voice references')
                if mode=='fast' and s.get('voices'):
                    raise ValueError('Fast uses native audio; voice references require Quality')
                jobs.append((stage,c,i))
            together=stage=='s1' and wb_recipe.active(plan)
            if together or stage=='s2' and len(scene['shots'])>1:
                count=sum(visible(plan,i,s) for i,s in enumerate(scene['shots']))
                w,h=dims(plan)[0] if together else (s2w,s2h)
                if count*w*h*12>40e9:
                    raise ValueError('Joint decode exceeds 40 GB. Plan shorter chains before rendering.')
                jobs.append(('s1decode' if together else 'decode',c))
        if stage=='s1' and trial:jobs.append(('s1decode',0))
        jobs.append(('preview',) if stage=='s1' else ('master',))
    if stop==3:
        # Refine every link first, then decode: the models are loaded once per group.
        links=[(c,i,s) for c,scene in enumerate(scenes) for i,s in enumerate(scene['shots'])]
        jobs.extend(('uhd',c,i) for c,i,s in links)
        for c,i,s in links:
            jobs.extend(('uhddec',c,i,j) for j,_ in enumerate(uhd.windows(s['frames'],i,plan.get('uhd_window',158))))
        jobs.append(('final4k',))
    return jobs

def key(job):return '-'.join(map(str,job))

def memory(plan):
    """Notes for check: scenes too long for a later 1080p version, and decodes that need more RAM than is free right now."""
    if plan['mode']!='quality':return []
    import wb_latent as L
    free=L.ram_frei_gb()
    stop=target(plan)
    notes=[]
    for c,scene in enumerate(plan['scenes']):
        if len(scene['shots'])<2:continue
        n=sum(visible(plan,i,s) for i,s in enumerate(scene['shots']))
        if (plan.get('trial_join') or wb_recipe.active(plan)) and free is not None:
            need=L.ram_gb(n,*dims(plan)[0])+6
            who='The trial' if plan.get('trial_join') else f'Scene {c+1}'
            if free<need:notes.append(f'{who} needs about {need:.1f} GB free RAM for its joint decode. Free RAM before s1decode-{c}.')
        if wb_recipe.active(plan):continue
        gb=L.ram_gb(n,*dims(plan)[1])
        if stop==1 and gb>40:
            notes.append(f'Scene {c+1} has {n} visible frames. That is too long to raise this film to 1080p or 4K later. '
                         'See "Planning numbers" in docs/STAGES.md.')
        elif stop>1 and free is not None and free<gb+6:
            notes.append(f'Scene {c+1} (decode-{c}) needs about {gb+6:.1f} GB of free RAM for its 1080p decode. '
                         f'{free:.1f} GB are free right now. Shorten the scene, or free RAM before stage 2.')
    if stop==3 and free is not None:
        size=plan.get('uhd_window',158)
        count=max(k for scene in plan['scenes'] for i,s in enumerate(scene['shots']) for _,k in uhd.windows(s['frames'],i,size))
        gb=L.ram_gb(count,uhd.W,uhd.H)*uhd.RAM_FACTOR
        if free<gb:
            notes.append(f'The largest 4K piece ({count} frames) needs about {gb:.0f} GB of free RAM. {free:.1f} GB are free right now.'
                         +(' "uhd_window": 90 in production.json needs less.' if size==158 else ''))
    if free is None and (plan.get('trial_join') or wb_recipe.active(plan) or stop==3 or stop==2 and any(len(scene['shots'])>1 for scene in plan['scenes'])):
        notes.append('Free RAM could not be measured, so check cannot tell whether the decodes of this film will fit. '
                     'See that the Python module psutil works.')
    return notes

def voice_gate(plan,job):
    """Every talking clip after the first one names its voice samples, and a prompt uses the ones it has. Older projects don't set voice_samples."""
    if not plan.get('voice_samples') or job[0]!='s1':return
    s=plan['scenes'][job[1]]['shots'][job[2]]
    talking=[(c,i) for c,scene in enumerate(plan['scenes']) for i,x in enumerate(scene['shots']) if '<d>' in x['prompt']]
    if job[1:] not in talking:return
    if job[1:]!=talking[0] and 'voices' not in s:
        raise ValueError(f'{key(job)} has dialogue but no voice samples. Cut a clean line per speaker from a finished clip and list '
                         'the files in "voices". Use [] if everyone in this clip speaks for the first time.')
    for n in range(1,len(s.get('voices',[]))+1):
        if f'<Audio {n}>' not in s['prompt']:raise ValueError(f'{key(job)}: the prompt never uses <Audio {n}>')

def refs_gate(plan,job):
    """H3 reads nine reference pictures. Asked until ComfyUI has the clip, so a film begun earlier keeps what it has."""
    if job[0]=='s1' and len(plan['scenes'][job[1]].get('refs',[]))>9:
        raise ValueError(f'Scene {job[1]+1} lists more than nine reference pictures (refs). H3 takes at most nine.')

def trial_voice_gate(p,plan,records):
    """A retake of clip one must not inherit the previous take's voice."""
    if 'voice.wav' not in plan['scenes'][0]['shots'][1].get('voices',[]):return
    first=records['s1-0-0']
    try:
        proof=load(asset(p,'voice.wav.provenance/receipt.json'))
        if (proof['inputs']=={str(Path(first['file']).resolve()):first['file_sha']}
                and proof['output']==sha(asset(p,'voice.wav'))):return
    except (OSError,ValueError,TypeError,KeyError):
        pass
    raise ValueError('Cannot match voice.wav to the accepted first clip. Check its receipt or start the trial in a new folder.')

def binding(p,plan,job):
    stage=job[0]
    base=dict(mode=plan['mode'],review=plan['review'],family=plan['family'],brief=plan['brief'],
              model_map=plan.get('models',{}))
    if 's1_format' in plan:base['s1_format']=plan['s1_format']
    if 's1_recipe' in plan:base['s1_recipe']=plan['s1_recipe']
    if deferred(plan,job):base['defer_s2_decode']=True
    if stage=='s1' and plan['scenes'][job[1]].get('s1_adapter')==wb_was.CHOICE:
        base['s1_adapter']=wb_was.binding()
    if plan.get('trial_join') and stage in ('s1decode','preview'):base['trial_join']=True
    if stage in ('fast','s1','s2','uhd'):
        scene=plan['scenes'][job[1]]
        s=scene['shots'][job[2]]
        if not s['prompt'].strip():raise ValueError('Write a prompt before rendering')
        if not scene.get('image') and not wb_recipe.active(plan):
            raise ValueError(f'Scene {job[1]+1} needs a start image ("image"). Only Fast can open a scene from its refs.')
        opening=[scene['image']] if scene.get('image') else []
        names=[*opening,*scene.get('refs',[]),*s.get('voices',[])]
        if wb_recipe.active(plan):base['opening']=scene.get('image') or ''     # the same files as refs only are another shot
        base.update(shot=s,stock4=scene.get('stock4',False),files=[[n,sha(asset(p,n))] for n in names])
        if stage=='fast' and fast.route(plan)=='obvpm':
            base.update(fast_route='obvpm',provider_settings_sha=sha(Path(plan['obvpm_settings'])))
        if stage=='fast' and fast.route(plan) in fast.INT8_ROUTES:
            base.update(fast_route=fast.route(plan))
    if stage=='uhddec':base['uhd_window']=plan.get('uhd_window',158)
    if stage=='master':
        base.update(finish=plan.get('finish',{}),light=[[c.get('match_light',True),c.get('flicker',[])] for c in plan['scenes']])
    if stage=='preview' and wb_recipe.active(plan) and plan.get('finish'):base['finish']=plan['finish']
    if 'finish' in base:
        for role in ('score','repaired_audio'):
            if base['finish'].get(role):base[role]=sha(asset(p,base['finish'][role]))
    return base

def latent_graph(g):
    """Keep the latent saves and their complete dependencies, dropping every video branch."""
    keep=set()
    def visit(k):
        if k in keep:return
        keep.add(k)
        for value in g[k]['inputs'].values():
            if isinstance(value,list):visit(value[0])
    for k in ('lat_r2','lat_ein') if 'lat_r2' in g else ('lat_s1',):visit(k)
    return {k:g[k] for k in g if k in keep}

def check_grid(path,frames,wh=(1920,1088)):
    import numpy as np
    import wb_latent as lat
    try:data,_=lat.st_lesen(path)
    except SystemExit as exc:raise ValueError(str(exc)) from None
    shapes={'video':(1,24,lat.tokens_fuer_bilder(frames),wh[1]//16,wh[0]//16),'audio':(1,32,2,lat.ton_token(frames))}
    for k,shape in shapes.items():
        if k not in data or data[k].shape!=shape or not np.isfinite(data[k]).all():
            raise ValueError(f'Invalid deferred {k} in {path}, expected finite {shape}')

def checked_ticket(out,g):
    """A resumed ticket must belong to this exact graph, including its output namespace."""
    files={'graph':out/'graph.json','ticket':out/'submission.json','history':out/'history.json'}
    job=load(files['ticket'])['prompt_id']
    history=load(files['history'])
    if history['status']['status_str']!='success' or history['prompt'][1:3]!=[job,g] or load(files['graph'])!=g:
        raise ValueError('Render ticket or graph does not match server history')
    return job,files

class InputChanged(ValueError):
    """The file ComfyUI was told to read is no longer the one that was sent. Nobody can tell which one it read."""

def exact_slot(root,path,index):
    """A directory lookup can pick a newer backup sharing this clip's numeric suffix."""
    path=Path(path).resolve()
    name=path.relative_to((root/'output').resolve()).as_posix()
    if path.name!=f'clip_{index:05}.safetensors' or not path.is_file():
        raise ValueError(f'Expected an existing clip in latent slot {index}: {path}')
    return name,index

def save_latents(g,root,out,mapping,record,parents,frames,wh=(1920,1088)):
    """Render one clip up to its latents. Stage 2 also keeps the sampler input, stage 1 of Fast has just the result."""
    g=latent_graph(g)
    roles=('lat_ein','lat_r2') if 'lat_r2' in g else ('lat_s1',)
    def output(k):
        v=g[k]['inputs']
        return root/'output'/f"{v['filename_prefix']}_{v['clip_index']:05}.safetensors"
    saved=[(k,output(k)) for k in roles]
    result=saved[-1][1]
    if not (out/'submission.json').exists() and any(path.exists() for _,path in saved):
        raise ValueError('The latent already exists without a matching ticket. Inspect and retry.')
    if render(g,roles[-1],root,out,mapping,latent=True)!=result:
        raise ValueError('Unexpected latent output path')
    job,files=checked_ticket(out,g)
    inputs=[*files.values(),*parents]
    for node in g.values():
        field={'LoadImage':'image','LoadAudio':'audio'}.get(node['class_type'])
        if field:inputs.append(root/'input'/node['inputs'][field])
    outputs=load(files['history']).get('outputs',{})
    for key,path in saved:
        path.resolve().relative_to((root/'output').resolve())
        try:
            items=outputs.get(key,{}).get('latents',[])
            fits=(len(items)==1 and items[0].get('type')=='output'
                  and path==root/'output'/items[0].get('subfolder','')/items[0].get('filename',''))
        except (AttributeError,TypeError,KeyError):
            raise RenderFailed(f'{files["history"]} is damaged, so its result is not used. ') from None
        if not fits:raise RenderFailed(f'Unexpected server output for {key}. ')
        check_grid(path,frames,wh)
    note=dict(defer_s2_decode=True) if 'lat_r2' in g else dict(joint_decode=True)
    for _,path in saved:
        post(path,inputs,dict(job=job,**note))
    if 'lat_ein' in g:files['lat_ein']=dict(saved)['lat_ein']
    for name,path in saved:
        files[name+'_receipt']=Path(str(path)+'.provenance/receipt.json')
    record['artifacts']=[dict(role=k,file=str(path),sha=sha(path)) for k,path in files.items()]
    return None,result

def decode_s2_part(plan,root,out,record,i,frames):
    """Recreate one normal S2 video from the saved sampler output. Trim after AV decode."""
    import wb_latent as lat
    source=Path(record['latent'])
    slot=exact_slot(root,source,i+1)
    if sha(source)!=record['latent_sha']:
        raise ValueError('Wrong S2 latent for fallback')
    g=compiled('decode',1,{},'fwb/'+out.name,slots={'ld':slot})
    g['tr']['inputs']['trim_frames']=lat.KONTEXT_BILDER if i else 0
    path=render(g,'sv',root,out,plan.get('models',{}))
    job,files=checked_ticket(out,g)
    probe(path,frames,*dims(plan)[1])
    post(path,[*files.values(),source],dict(job=job,fallback=True,index=i,parent_sha=record['latent_sha']))
    return path

def run_job(p,plan,records,job,root,out):
    stage=job[0]
    def rec(*j):return records[key(j)]
    def file(*j):return Path(rec(*j)['file'])
    ns='fwb/'+out.name
    mode=plan['mode']
    scenes=plan['scenes']
    sizes=[[fast.visible(plan,i,s) for i,s in enumerate(c['shots'])] for c in scenes]
    total=sum(map(sum,sizes))
    result=out/'film.mp4'
    def soundtrack(audio):
        """The sound options in finish, for the 1080p master and for the finished Fast film. In the order of mux."""
        import wb_audio
        finish=plan.get('finish',{})
        if finish.get('repaired_audio'):
            import wave
            audio=asset(p,finish['repaired_audio'])
            with wave.open(str(audio)) as wav:
                if wav.getframerate()!=48000 or wav.getnframes()!=total*2000 or wav.getnchannels()!=2:
                    raise ValueError('Repaired WAV must be timeline-aligned, stereo, 48 kHz PCM')
        gain=float(finish['gain_db']) if 'gain_db' in finish else wb_audio.gain(audio)
        return audio,result,gain,asset(p,finish['score']) if finish.get('score') else None
    if stage in ('preview','master','final4k'):
        parts=[];counts=[]
        for c,scene in enumerate(scenes):
            n=sizes[c]
            if stage=='preview' and wb_recipe.active(plan):
                parts.append(file('s1decode',c))
                counts.append(sum(n))
            elif stage=='preview':
                parts.extend(file('s1',c,i) for i in range(len(n)))
                counts.extend(n)
            elif stage=='final4k':
                links=[]
                for i,s in enumerate(scene['shots']):
                    ws=uhd.windows(s['frames'],i,plan.get('uhd_window',158))
                    links.append(dict(frames=s['frames'],files=[(first,count,file('uhddec',c,i,j))
                                                               for j,(first,count) in enumerate(ws)]))
                parts.append(uhd.assemble(links,out/f'scene{c}.mp4',sum(n)))
                counts.append(sum(n))
            elif mode=='quality':
                parts.append(file('decode',c) if len(n)>1 else file('s2',c,0))
                counts.append(sum(n))
            else:
                import wb_light as light
                movie=concat([file('fast',c,i) for i in range(len(n))],n,out/f'chain{c}.mp4')
                if len(n)>1 and scene.get('match_light',True) and fast.route(plan)!='obvpm':
                    dest=out/f'light{c}.mp4'
                    light.render(movie,dest,lengths=n)
                    movie=dest
                active=scene.get('flicker',[])
                if active:
                    if not scene.get('stock4'):raise ValueError('Filter only confirmed Stock4 flicker')
                    folder=out/f'filtered{c}'
                    light.run(movie,folder,'phase',[(v,int(i>0)) for i,v in enumerate(n)],active)
                    movie=folder/'shot01.mp4'
                parts.append(movie);counts.append(sum(n))
        if stage=='preview':
            if plan.get('trial_join'):
                # Only the picture comes from the joint decode. Its audio rounds to whole latent tokens.
                audio=concat(parts,counts,out/'soundtrack.mp4')
                picture=concat([file('s1decode',0)],[total],out/'picture.mp4',audio=False,credit=True)
                mux(picture,audio,result)
            elif wb_recipe.active(plan):
                # This is the film, not a step towards a master. Bring it to the same loudness as one.
                movie=concat(parts,counts,out/'joined.mp4',credit=True)
                mux(movie,*soundtrack(movie))
            else:concat(parts,counts,result,credit=True)
            wh=dims(plan)[0]
        else:
            scale='crop=1920:1080' if stage=='master' and mode=='quality' else None
            picture=concat(parts,counts,out/'picture.mp4',mode=='fast',scale,True)
            audio=picture if mode=='fast' else file('master' if stage=='final4k' else 'preview')
            finish=plan.get('finish',{}) if stage=='master' else {}
            audio,_,gain,score=soundtrack(audio) if stage=='master' else (audio,result,0,None)
            if stage=='master' and mode=='quality' and finish.get('bridges',True):
                import wb_audio
                mixed=mux(picture,audio,out/'gain.mp4',gain)
                audio=wb_audio.bridge(mixed,out,sizes)
                gain=0
            mux(picture,audio,result,gain,score)
            wh=(3840,2160) if stage=='final4k' else (1344,768) if mode=='fast' else (1920,1080)
        probe(result,total,*wh)
        return result,None
    c=job[1]
    scene=scenes[c]
    mapping=plan.get('models',{})
    def slot(stage,i):
        lat=Path(rec(stage,c,i)['latent'])
        if deferred(plan,job) or wb_recipe.active(plan):return exact_slot(root,lat,i+1)
        return lat.parent.relative_to(root/'output').as_posix(),i+1
    staged=root/'output'/ns/'clip_00001.safetensors'
    if stage in ('s1decode','decode'):
        import wb_latent as L
        early=stage=='s1decode'
        trial=early and not wb_recipe.active(plan)
        source='s1' if early else 's2'
        defer=deferred(plan,job) or early and not trial
        n=sum(sizes[c])
        wh=dims(plan)[0 if early else 1]
        parents=[rec(source,c,i)['latent'] for i in range(len(sizes[c]))]
        if not (out/'submission.json').exists():     # else ComfyUI has the job already, and it is only fetched
            if early and shutil.disk_usage(root).free<2_000_000_000:
                raise ValueError(('The trial' if trial else 'The joint decode')+' needs 2 GB free on the ComfyUI drive.')
            gb=L.ram_gb(n,*wh)
            def fits():return (L.ram_frei_gb() or 0)>=gb+6
            if not trial and gb<=40 and not fits():release_models(fits)
            if gb>40 or not fits():
                raise ValueError(f'Joint decode needs about {gb+6:.1f} GB free RAM. Close other programs and restart ComfyUI, then use next. '
                                 'If that is not enough, shorten the scene.')
            combined=L.gesamt_latent([dict(nr=i+1,bilder=k,s2_latent=parents[i]) for i,k in enumerate(sizes[c])],
                                     wb_recipe.context(plan))
            if early:
                import numpy as np
                w,h=wh
                for role,shape in [('video',(1,24,L.tokens_fuer_bilder(n),h//16,w//16)),('audio',(1,32,2,L.ton_token(n)))]:
                    if combined[role].shape!=shape or not np.isfinite(combined[role]).all():
                        raise ValueError(f'Invalid {role} for joint decode, expected finite {shape}')
            L.st_schreiben(str(staged),{k:combined[k] for k in ('video','audio')},combined['meta'])
            del combined     # gives the RAM back before the decode
            if trial or defer:post(staged,parents,dict(stage=stage,frames=n))
        g=compiled('decode',1,{},ns,slots={'ld':exact_slot(root,staged,1) if defer else (ns,1)})
        path=render(g,'sv',root,out,mapping)
        if defer:
            # Written before the job was sent. A resumed job must not vouch for a latent that changed since.
            proof=Path(str(staged)+'.provenance/receipt.json')
            proof=load(proof) if proof.is_file() else {}
            if proof.get('output')!=sha(staged) or proof.get('inputs')!={str(x):sha(x) for x in parents}:
                raise InputChanged('Changed joint decode input. Retry '+key(job))
            ticket,files=checked_ticket(out,g)
            post(path,[*files.values(),staged,*parents],dict(job=ticket,**(dict(stage=stage) if early else dict(defer_s2_decode=True))))
        probe(path,n,*wh)
        return path,None
    i=job[2]
    s=scene['shots'][i]
    n=sizes[c][i]
    if stage=='uhddec':
        first,count=uhd.windows(s['frames'],i,plan.get('uhd_window',158))[job[3]]
        uhd.slice_window(file('uhd',c,i),rec('s2',c,i)['latent'],root/'output',ns,s['frames'],first,count)
        g=compiled('uhddec',1,{},ns,slots={'lr':(ns+'_r',1),'ls':(ns+'_s',1)})
        path=render(g,'sv_vierk',root,out,mapping)
        probe(path,count,3840,2176,False)
        return path,None
    opening=asset(p,scene['image']) if scene.get('image') or not wb_recipe.active(plan) else None
    stock=scene.get('stock4',False)
    if stage=='fast' and fast.route(plan)=='obvpm':
        return fast.run_pmd(p,plan,records,job,root,out)
    if stage=='fast' and i:opening=guide(file('fast',c,i-1),out/'guide.png',stock)
    slots={}
    window=None
    if stage=='s1' and i:
        slots=dict(ld1=slot(stage,i-1))
        if not wb_recipe.active(plan):slots['ks_g1']=slot(stage,0)
    if stage=='s2':
        slots['ld_s1']=slot('s1',i)
        if i:slots['ld2']=slot(stage,i-1)
    if stage=='uhd':
        window=uhd.noise([x['frames'] for x in scene['shots']],i)
        uhd.crop_s2(rec('s2',c,i)['latent'],staged,s['frames'])
        slots={'load':(ns,1)}
    from wb_backend import stage as upload
    g=compiled('stock4' if stock else stage,i+1,s,ns,upload(root,opening) if opening else '',
        [upload(root,asset(p,r)) for r in scene.get('refs',[])],
        [upload(root,asset(p,r)) for r in s.get('voices',[])],slots,window,dims(plan) if 's1_format' in plan else None,
        fast_route=fast.route(plan),recipe=wb_recipe.active(plan))
    if stage=='s1' and scene.get('s1_adapter')==wb_was.CHOICE:
        wb_was.inject(g,i+1)
    if stage=='uhd':return render(g,'save',root,out,mapping,True),None
    if stage=='s2' and deferred(plan,job):
        parents=[rec('s1',c,i)['latent']]
        if i:parents.append(rec('s2',c,i-1)['latent'])
        return save_latents(g,root,out,mapping,rec(*job),parents,s['frames'])
    if wb_recipe.joint(plan,job):
        return save_latents(g,root,out,mapping,rec(*job),[rec('s1',c,i-1)['latent']] if i else [],s['frames'],dims(plan)[0])
    path=render(g,{'s1':'s1_save','s2':'31','fast':'41'}[stage],root,out,mapping)
    if stage=='fast':
        probe(path,s['frames'],1344,768)
        a=int(i>0)
        ff('-i',path,'-vf',f'trim=start_frame={a}:end_frame={a+n},setpts=PTS-STARTPTS',
           '-af',f'aresample=48000,atrim=start_sample={a*2000}:end_sample={(a+n)*2000},asetpts=PTS-STARTPTS',
           '-r','24',   # ffmpeg 7.1 gives the last trimmed frame no duration: the average rate would miss 24
           '-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709',
           '-c:v','libx264','-preset','fast','-crf','17','-c:a','aac','-b:a','192k',result)
        probe(result,n,1344,768)
        return result,None
    probe(path,n,*dims(plan)[0 if stage=='s1' else 1])
    return path,root/'output'/(ns+'_'+stage)/f'clip_{i+1:05}.safetensors'
