"""One deterministic production schedule for an approved film plan."""
from pathlib import Path
from wb_backend import *
from wb_graph import compiled
import wb_fast as fast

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
        raise ValueError('Choose quality, quality plus UHD, or fast')
    scenes=plan['scenes']
    if not scenes:raise ValueError('Plan at least one scene')
    jobs=[]
    for stage in (['fast'] if mode=='fast' else ['s1','s2']):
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
            if stage=='s2' and len(scene['shots'])>1:
                count=sum(visible(mode,i,s) for i,s in enumerate(scene['shots']))
                if count*1952*1088*12>40e9:
                    raise ValueError('Joint decode exceeds 40 GB. Plan shorter chains before rendering.')
                jobs.append(('decode',c))
        jobs.append(('preview',) if stage=='s1' else ('master',))
    if plan.get('uhd'):
        for c,scene in enumerate(scenes):
            for i,s in enumerate(scene['shots']):
                jobs.extend(('uhd',c,i,j) for j,_ in enumerate(windows(s['frames'],56 if i else 0)))
        jobs.append(('final4k',))
    return jobs

def key(job):return '-'.join(map(str,job))

def binding(p,plan,job):
    stage=job[0]
    base=dict(mode=plan['mode'],review=plan['review'],family=plan['family'],brief=plan['brief'],
              model_map=plan.get('models',{}))
    if stage in ('fast','s1','s2','uhd'):
        scene=plan['scenes'][job[1]]
        s=scene['shots'][job[2]]
        if not s['prompt'].strip():raise ValueError('Write a prompt before rendering')
        names=[scene['image'],*scene.get('refs',[]),*s.get('voices',[])]
        base.update(shot=s,stock4=scene.get('stock4',False),files=[[n,sha(asset(p,n))] for n in names])
        if stage=='fast' and fast.route(plan)=='obvpm':
            base.update(fast_route='obvpm',provider_settings_sha=sha(Path(plan['obvpm_settings'])))
    if stage=='master':
        base.update(finish=plan.get('finish',{}),light=[[c.get('match_light',True),c.get('flicker',[])] for c in plan['scenes']])
        for role in ('score','repaired_audio'):
            if base['finish'].get(role):base[role]=sha(asset(p,base['finish'][role]))
    return base

def slice_uhd(path,dest,frames,first):
    import wb_latent as L
    data,meta=L.st_lesen(path)
    v=data['video']
    if v.shape!=(1,24,L.tokens_fuer_bilder(frames),68,122):
        raise ValueError('Expected the original 1952x1088 S2 AV latent')
    a=first//17*5
    b=L.ton_token(first)
    part=dict(video=v[:,:,a:a+27,:,1:-1],audio=data['audio'][...,b:b+150])
    if part['audio'].shape[-1]!=150:raise ValueError('Insufficient S2 audio tokens')
    L.st_schreiben(str(dest),part,meta)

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
    if stage in ('preview','master','final4k'):
        parts=[];counts=[]
        for c,scene in enumerate(scenes):
            n=sizes[c]
            if stage=='preview':
                parts.extend(file('s1',c,i) for i in range(len(n)))
                counts.extend(n)
            elif stage=='final4k':
                # Batch per shot to avoid opening dozens of UHD decoders simultaneously.
                small=[]
                for i,s in enumerate(scene['shots']):
                    ws=list(windows(s['frames'],56 if i else 0))
                    small.append(concat([file('uhd',c,i,j) for j in range(len(ws))],[w[2] for w in ws],
                                        out/f'u{c}_{i}.mp4',False,'crop=3840:2160:0:8'))
                parts.append(concat(small,n,out/f'scene{c}.mp4',False))
                counts.append(sum(n))
            elif mode=='quality':
                parts.append(file('decode',c) if len(n)>1 else file('s2',c,0))
                counts.append(sum(n))
            else:
                import wb_light as light
                movie=concat([file('fast',c,i) for i in range(len(n))],n,out/f'chain{c}.mp4')
                if len(n)>1 and scene.get('match_light',True) and fast.route(plan)=='standard':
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
            concat(parts,counts,result)
            wh=(864,480)
        else:
            scale='crop=1920:1080' if stage=='master' and mode=='quality' else None
            picture=concat(parts,counts,out/'picture.mp4',mode=='fast',scale,True)
            audio=picture if mode=='fast' else file('master' if stage=='final4k' else 'preview')
            finish=plan.get('finish',{}) if stage=='master' else {}
            if finish.get('repaired_audio'):
                import wave
                audio=asset(p,finish['repaired_audio'])
                with wave.open(str(audio)) as wav:
                    if wav.getframerate()!=48000 or wav.getnframes()!=total*2000 or wav.getnchannels()!=2:
                        raise ValueError('Repaired WAV must be timeline-aligned, stereo, 48 kHz PCM')
            score=asset(p,finish['score']) if finish.get('score') else None
            import wb_audio
            gain=float(finish['gain_db']) if 'gain_db' in finish else wb_audio.gain(audio) if stage=='master' else 0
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
        return lat.parent.relative_to(root/'output').as_posix(),i+1
    staged=root/'output'/ns/'clip_00001.safetensors'
    if stage=='decode':
        import wb_latent as L
        n=sum(sizes[c])
        gb=L.ram_gb(n,1952,1088)
        if gb>40 or (L.ram_frei_gb() or 0)<gb+6:
            raise ValueError(f'Joint decode needs about {gb+6:.1f} GB free RAM. Shorten scene or free RAM.')
        combined=L.gesamt_latent([dict(nr=i+1,bilder=k,s2_latent=rec('s2',c,i)['latent']) for i,k in enumerate(sizes[c])])
        L.st_schreiben(str(staged),{k:combined[k] for k in ('video','audio')},combined['meta'])
        g=compiled('decode',1,{},ns,slots={'ld':(ns,1)})
        path=render(g,'sv',root,out,mapping)
        probe(path,n,1952,1088)
        return path,None
    i=job[2]
    s=scene['shots'][i]
    n=sizes[c][i]
    opening=asset(p,scene['image'])
    stock=scene.get('stock4',False)
    if stage=='fast' and fast.route(plan)=='obvpm':
        return fast.run_pmd(p,plan,records,job,root,out)
    if stage=='fast' and i:opening=guide(file('fast',c,i-1),out/'guide.png',stock)
    slots={}
    window=None
    if stage=='s1' and i:slots=dict(ld1=slot(stage,i-1),ks_g1=slot(stage,0))
    if stage=='s2':
        slots['ld_s1']=slot('s1',i)
        if i:slots['ld2']=slot(stage,i-1)
    if stage=='uhd':
        window=list(windows(s['frames'],56 if i else 0))[job[3]]
        slice_uhd(rec('s2',c,i)['latent'],staged,s['frames'],window[0])
        slots={'load':(ns,1)}
    from wb_backend import stage as upload
    g=compiled('stock4' if stock else stage,i+1,s,ns,upload(root,opening),
        [upload(root,asset(p,r)) for r in scene.get('refs',[])],
        [upload(root,asset(p,r)) for r in s.get('voices',[])],slots,window)
    path=render(g,{'s1':'s1_save','s2':'31','fast':'41','uhd':'sv_vierk'}[stage],root,out,mapping)
    if stage=='fast':
        probe(path,s['frames'],1344,768)
        a=int(i>0)
        ff('-i',path,'-vf',f'trim=start_frame={a}:end_frame={a+n},setpts=PTS-STARTPTS',
           '-af',f'aresample=48000,atrim=start_sample={a*2000}:end_sample={(a+n)*2000},asetpts=PTS-STARTPTS',
           '-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709',
           '-c:v','libx264','-preset','fast','-crf','17','-c:a','aac','-b:a','192k',result)
        probe(result,n,1344,768)
        return result,None
    if stage=='uhd':
        probe(path,window[2],3840,2176,False)
        return path,None
    probe(path,n,*((864,480) if stage=='s1' else (1952,1088)))
    return path,root/'output'/(ns+'_'+stage)/f'clip_{i+1:05}.safetensors'
