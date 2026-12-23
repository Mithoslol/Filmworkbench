import contextlib
import copy
import io
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import http.client
import urllib.error
import workbench as wb
import wb_graph as g
import wb_jobs as jobs
import wb_latent
import wb_setup

class FilmTests(unittest.TestCase):
    def setUp(self):
        self.setup_folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.setup_folder.cleanup)
        self.preferences=Path(self.setup_folder.name)/'setup.json'
        wb.save(self.preferences,dict(image_route='provided',fast_route='standard'))
        self.setup_patch=patch('wb_setup.PREFERENCES',self.preferences)
        self.setup_patch.start();self.addCleanup(self.setup_patch.stop)

    def test_modes(self):
        with self.assertRaises(ValueError):wb.preset('','fast',True,'codex',False)
        p=wb.preset('','quality',True,'claude',False)
        p['scenes'][0]['shots']*=2
        seq=jobs.schedule(p)
        self.assertEqual([j[0] for j in seq[:7]],['s1','s1','preview','s2','s2','decode','master'])
        self.assertEqual(seq[-1],('final4k',))
        p['scenes'][0]['shots']*=5
        with self.assertRaisesRegex(ValueError,'40 GB'):jobs.schedule(p)

    def test_voice_samples(self):
        p=wb.preset('','quality',False,'claude',False)
        a=p['scenes'][0]['shots'][0]
        a['prompt']='<d>[English] Hello.</d>'
        b=copy.deepcopy(a)
        p['scenes'].append(dict(image='opening.png',refs=[],shots=[b,dict(prompt='She walks.',frames=243,seed=1)]))
        jobs.voice_gate(p,('s1',0,0))
        jobs.voice_gate(p,('s1',1,1))
        with self.assertRaisesRegex(ValueError,'voice samples'):jobs.voice_gate(p,('s1',1,0))
        b['voices']=['anna.wav']
        with self.assertRaisesRegex(ValueError,'<Audio 1>'):jobs.voice_gate(p,('s1',1,0))
        b['prompt']+=' <Audio 1>'
        jobs.voice_gate(p,('s1',1,0))
        b['voices']=[]
        jobs.voice_gate(p,('s1',1,0))
        del b['voices'],p['voice_samples']
        jobs.voice_gate(p,('s1',1,0))

    def test_fast_lengths(self):
        p=wb.preset('','pi-h3',False,'codex',False)
        c=p['scenes'][0]
        c['shots']*=2
        c['shots'][0]['use']=30
        with self.assertRaises(ValueError):jobs.schedule(p)
        c['match_light']=False
        self.assertEqual(jobs.schedule(p)[-1],('master',))

    def test_binding_and_links(self):
        shot=dict(seed=12,frames=226,prompt='Example')
        for stage in ('s1','s2'):
            for i in (1,2,5):
                graph=g.compiled(stage,i,shot,'ID','open',['cast','room'],['voice'])
                for node in graph.values():
                    for v in node['inputs'].values():
                        if isinstance(v,list):self.assertIn(v[0],graph)
                cond=graph['40' if stage=='s1' else '40s2']['inputs']
                self.assertEqual(cond['length'],226)
                self.assertNotIn('ref_images.ref_image_2',cond)
                self.assertEqual(graph['aud0']['inputs']['audio'],'voice')

    def test_inventory(self):
        all_names=set()
        for k,graph in g.GRAPHS.items():
            found={v for node in graph.values() for v in node['inputs'].values()
                   if isinstance(v,str) and v.endswith('.safetensors')}
            self.assertTrue(found<=g.WEIGHTS.keys())
            if k not in ('fast','stock4'):
                self.assertFalse(any('pi_h3' in v for v in found))
            all_names.update(found)
        self.assertEqual(all_names|{'pi_h3_1_5_4step_adapter.safetensors'},set(g.WEIGHTS))
        report=g.requirements([copy.deepcopy(g.GRAPHS['uhd'])],{})
        self.assertTrue(any('Old LBH' in v for v in report['issues']))

    def test_smaller_text_encoder(self):
        standard,small=next(iter(g.SMALLER.items()))
        loader=next(n for n in g.GRAPHS['s11'].values() if standard in n['inputs'].values())
        def offers(name):
            return {loader['class_type']:dict(input=dict(required={k:[[name]] for k,v in loader['inputs'].items() if v==standard}))}
        def check(name=None,**options):
            report=g.requirements([copy.deepcopy(g.GRAPHS['s11'])],mapping={standard:name} if name else None,**options)
            return report['models'],[v for v in report['issues'] if standard in v or small in v]
        # Only the small one is installed. ComfyUI's list names it, so say how to use it.
        self.assertIn('docs/HARDWARE.md',check(info=offers(small))[1][0])
        self.assertNotIn('docs/HARDWARE.md',check(info=offers('other.safetensors'))[1][0])
        for name in (small,'copies/'+small,'copies\\'+small):
            models,issues=check(name,info=offers(name))
            self.assertEqual(issues,[],name)
            # The report lists the file that is loaded. setup --targets then looks for that one.
            self.assertIn(small,models)
            self.assertNotIn(standard,models)
        self.assertIn(standard,check()[0])
        root=Path(self.setup_folder.name)
        folder=root/'models'/g.WEIGHTS[small]['folder']
        (folder/'copies').mkdir(parents=True)
        for place in (folder,folder/'copies'):(place/small).write_bytes(b'small')
        (folder/'other.safetensors').write_bytes(b'small')
        self.assertIn('docs/HARDWARE.md',check(root=root)[1][0])
        self.assertEqual(check(small,root=root)[1],['Wrong model version: '+small])
        sizes=copy.deepcopy(g.WEIGHTS)
        sizes[small].update(bytes=5,sha256=g.sha(folder/small))
        with patch.object(g,'WEIGHTS',sizes):
            for name in (small,'copies/'+small):self.assertEqual(check(name,root=root,verify=True)[1],[])
            # Any other name is measured against the standard file, as before.
            self.assertEqual(check('other.safetensors',root=root)[1],['Wrong model version: '+standard])

    def test_chain_sampler_dependency(self):
        deno='DenoMiniMaxH3TiledSampler'
        wrapper='FilmworkbenchChainTiledSampler'
        uhd=g.GRAPHS['uhd']
        def check(graph,info):
            with patch('wb_graph.subprocess.check_output',return_value='12.0'):
                return g.requirements([copy.deepcopy(graph)],info)
        report=check(uhd,{wrapper:{}})
        self.assertIn(deno,' '.join(report['warnings']))
        self.assertNotIn(deno,' '.join(report['issues']))
        self.assertFalse(check(uhd,None).get('warnings'))
        self.assertFalse(check(uhd,{wrapper:{},deno:{}}).get('warnings'))
        self.assertIn(wrapper,' '.join(check(uhd,{deno:{}})['issues']))
        for name in ('s11','s12','s21','s22','decode','fast'):
            self.assertFalse(check(g.GRAPHS[name],{wrapper:{}}).get('warnings'),name)

    def test_decode_fallback_needs_two_failures(self):
        def fake(p,plan,records,job,root,out):
            if job[0]=='decode':raise RuntimeError('mock memory limit')
            file=out/'clip'
            file.write_bytes(b'mock')
            return file,file
        with tempfile.TemporaryDirectory() as folder,patch.object(wb,'run_job',fake),contextlib.redirect_stdout(io.StringIO()):
            p=Path(folder)/'project'
            def cli(cmd,*args):wb.main([cmd,str(p),*args])
            cli('init','--brief','test')
            plan=wb.load(p/'production.json')
            plan['scenes'][0]['shots'][0]['prompt']='Example'
            plan['scenes'][0]['shots']*=2
            plan['defer_s2_decode']=False     # a film that keeps its single S2 videos; test_wb_defer covers the default
            wb.save(p/'production.json',plan)
            (p/'opening.png').write_bytes(b'test')
            (p/'plan.md').write_text('Story')
            for d in ('input','output'):(p/d).mkdir()
            review=['--by','codex/test','--note','mock']
            cli('approve',*review)
            for job in jobs.schedule(plan)[:5]:
                cli('next','--comfy-root',str(p),*review)
                if job[0]!='s2':cli('accept','--job',jobs.key(job),*review)
            for attempt in range(2):
                with self.assertRaises(RuntimeError):cli('next','--comfy-root',str(p))
                if not attempt:
                    with self.assertRaises(ValueError):cli('decode-fallback',*review)
                    cli('retry','--job','decode-0','--note','mock')
            with patch('wb_backend.concat',return_value=p/'plan.md'),patch('wb_backend.probe'):
                cli('decode-fallback',*review)
            with self.assertRaises(ValueError):cli('next')
            cli('accept','--job','decode-0',*review)

    def test_preview_requires_all_first_stage_takes(self):
        p=Path(self.setup_folder.name)
        (p/'opening.png').write_bytes(b'test')
        plan=wb.preset('test','quality',False,'codex',False,stage=1)
        first=plan['scenes'][0]
        first['shots'][0]['prompt']='Opening'
        def accepted(job):
            return dict(binding=jobs.binding(p,plan,job),accepted=True)
        records={'s1-0-0':accepted(('s1',0,0))}
        state=dict(records=records)
        preview=accepted(('preview',))
        preview.update(file='old.mp4',file_sha='old')
        for scene in (False,True):
            with self.subTest(new_scene=scene):
                plan['scenes']=[copy.deepcopy(first)]
                if scene:plan['scenes'].append(copy.deepcopy(first))
                else:plan['scenes'][0]['shots'].append(dict(first['shots'][0],prompt='Ending'))
                pending=('s1',1,0) if scene else ('s1',0,1)
                name=jobs.key(pending)
                schedule=jobs.schedule(plan)
                self.assertEqual(wb.checked(p,plan,state,schedule),pending)
                records['preview']=preview
                with self.assertRaisesRegex(ValueError,name):
                    wb.checked(p,plan,state,schedule)
                with self.assertRaisesRegex(ValueError,name):
                    wb.set_stage(p,plan,state,2,None)
                self.assertFalse((p/'production.json').exists())
                records[name]=dict(binding=jobs.binding(p,plan,pending))
                with self.assertRaisesRegex(ValueError,name):
                    wb.checked(p,plan,state,schedule)
                del records[name]
                self.assertEqual(wb.affected('preview',records,plan,schedule),['preview'])
                del records['preview']
                records[name]=accepted(pending)
                self.assertEqual(wb.checked(p,plan,state,schedule),('preview',))
                del records[name]

    def test_fast_master_requires_all_fast_takes(self):
        p=Path(self.setup_folder.name)
        (p/'opening.png').write_bytes(b'test')
        (p/'plan.md').write_text('Story')
        plan=wb.preset('test','pi-h3',False,'codex',False)
        shots=plan['scenes'][0]['shots']
        shots[0]['prompt']='Opening'
        def accepted(job):
            return dict(binding=jobs.binding(p,plan,job),accepted=True)
        records={jobs.key(j):accepted(j) for j in jobs.schedule(plan)}
        old=p/'old.mp4'
        old.write_bytes(b'old')
        records['master'].update(file=str(old),file_sha=wb.sha(old))
        state=dict(records=records,delivered=dict(sha=wb.sha(old)),
                   plan=dict(initial=copy.deepcopy(plan),sha=wb.sha(p/'plan.md')))
        self.assertIsNone(wb.checked(p,plan,state,jobs.schedule(plan)))
        shots.append(dict(shots[0],prompt='Ending'))
        wb.save(p/'production.json',plan)
        wb.save(p/'progress.json',state)
        with patch.object(wb,'run_job') as render,contextlib.redirect_stdout(io.StringIO()):
            for cmd in ('status','run','next'):
                with self.assertRaisesRegex(ValueError,'fast-0-1.*--job master'):
                    wb.main([cmd,str(p)])
            render.assert_not_called()
        self.assertEqual(wb.load(p/'progress.json'),state)
        wb.main(['retry',str(p),'--job','master','--note','added takes'])
        resumed=wb.load(p/'progress.json')
        self.assertNotIn('delivered',resumed)
        self.assertEqual(resumed['retries'][-1]['records'],{'master':records['master']})
        self.assertEqual(resumed['records'],{'fast-0-0':records['fast-0-0']})
        schedule=jobs.schedule(plan)
        pending=('fast',0,1)
        self.assertEqual(wb.checked(p,plan,resumed,schedule),pending)
        resumed['records']['fast-0-1']=accepted(pending)
        self.assertEqual(wb.checked(p,plan,resumed,schedule),('master',))

    def test_reviews_resume_retry(self):
        def fake(p,plan,records,job,root,out):
            f=out/'movie'; f.write_bytes(b'test')
            return f,None
        with tempfile.TemporaryDirectory() as folder,patch.object(wb,'run_job',fake),contextlib.redirect_stdout(io.StringIO()):
            p=Path(folder)/'new film'
            def cli(cmd,*args):wb.main([cmd,str(p),*args])
            cli('init','--brief','Three minutes')
            plan=wb.load(p/'production.json')
            self.assertEqual(plan['mode'],'quality')
            plan['scenes'][0]['shots'][0]['prompt']='Example'
            wb.save(p/'production.json',plan)
            (p/'opening.png').write_bytes(b'test')
            (p/'plan.md').write_text('Story')
            for d in ('input','output'):(p/d).mkdir()
            valid=['--by','codex/test','--note','mock']
            with self.assertRaises(ValueError):cli('approve','--by','claude/test','--note','mock')
            cli('approve',*valid)
            for job in jobs.schedule(plan):
                cli('next','--comfy-root',str(p),*valid)
                if job[0]!='s2':
                    with self.assertRaises(ValueError):cli('next')
                    cli('accept','--job',jobs.key(job),*valid)
            state=wb.load(p/'progress.json')
            self.assertIn('delivered',state)
            (p/'opening.png').write_bytes(b'changed')
            with self.assertRaises(ValueError):cli('status')
            cli('retry','--job','s1-0-0','--note','changed guide')
            state=wb.load(p/'progress.json')
            self.assertNotIn('delivered',state)
            self.assertFalse(state['records'])
            self.assertEqual(len(state['retries']),1)

    def test_one_clip_as_the_guide_describes_it(self):
        """The commands of "One clip" in docs/NEW_FILM.md, in that order."""
        def fake(p,plan,records,job,root,out):
            f=out/'file';f.write_bytes(jobs.key(job).encode())
            return f,f if job[0] in ('s1','s2') else None
        p=Path(self.setup_folder.name)/'clip'
        by=['--by','claude/worker','--note','single clip, no plan review']
        def cli(cmd,*args):
            log=io.StringIO()
            with contextlib.redirect_stdout(log):wb.main([cmd,str(p),*args])
            return log.getvalue()
        with patch.object(wb,'run_job',fake),patch.object(wb,'doctor'):
            cli('init','--family','claude','--stage','1','--brief','One clip')
            plan=wb.load(p/'production.json')
            self.assertEqual([len(scene['shots']) for scene in plan['scenes']],[1])
            self.assertEqual(plan['scenes'][0]['image'],'opening.png')
            plan['scenes'][0]['shots'][0]['prompt']='She opens the watch.'
            wb.save(p/'production.json',plan)
            (p/'opening.png').write_bytes(b'x')
            (p/'plan.md').write_text('One clip.')
            for d in ('input','output'):(p/d).mkdir()
            cli('approve',*by)
            self.assertIn('seconds',cli('check','--comfy-root',str(p),'--online'))
            cli('next','--comfy-root',str(p),*by)
            self.assertRegex(cli('status'),r's1-0-0 review .*file')
            cli('accept','--job','s1-0-0',*by)
            self.assertIn('preview',cli('run','--comfy-root',str(p)))
            cli('accept','--job','preview',*by)
            self.assertIn('Delivered',cli('status'))
            cli('stage','--to','2')
            self.assertIn('master',cli('run','--comfy-root',str(p)))
            self.assertEqual(list(wb.load(p/'progress.json')['records']),['s1-0-0','preview','s2-0-0','master'])

    def test_short_trial_as_the_guide_describes_it(self):
        """The commands of "The short trial" in docs/HARDWARE.md, without rendering."""
        import trial_voice
        import wave
        repo=Path(wb.__file__).resolve().parent.parent
        p=Path(self.setup_folder.name)/'trial'
        by=['--by','claude/worker','--note','hardware trial, no plan review']
        def cli(cmd,*args):
            log=io.StringIO()
            with contextlib.redirect_stdout(log):wb.main([cmd,str(p),*args])
            return log.getvalue()
        def fill():return subprocess.run([sys.executable,str(repo/'examples'/'trial'/'make.py'),str(p)],capture_output=True,text=True)
        sent=[]
        def fake(project,plan,records,job,root,out):
            sent.append((job,jobs.dims(plan)[0]))
            f=out/'render.mp4';f.write_bytes(jobs.key(job).encode())
            return f,f if job[0]=='s1' else None
        def fake_voice(*args):
            with wave.open(str(args[-1]),'wb') as audio:
                audio.setparams((1,2,44100,0,'NONE',''))
                audio.writeframes(bytes(90405*2))
            jobs.post(args[-1],[args[args.index('-i')+1]],args)
        with patch.object(wb,'run_job',fake),patch.object(wb,'doctor'):
            cli('init','--family','claude','--stage','1','--s1-format','864x480','--brief','Hardware trial')
            (p/'plan.md').write_text('my own plan')     # nothing of the user's is overwritten
            self.assertIn('already has trial inputs',fill().stderr)
            self.assertEqual(((p/'plan.md').read_text(),sorted(f.suffix for f in p.iterdir())),('my own plan',['.json','.json','.md']))
            (p/'plan.md').unlink()
            self.assertEqual(fill().returncode,0)
            self.assertIn('already has trial inputs',fill().stderr)
            for d in ('input','output'):(p/d).mkdir()
            cli('approve',*by)
            self.assertIn('seconds',cli('check','--comfy-root',str(p)))
            for job in ('s1-0-0','s1-0-1'):
                cli('next','--comfy-root',str(p),*by)
                cli('accept','--job',job,*by)
                if job=='s1-0-0':
                    with self.assertRaisesRegex(ValueError,'no voice samples'):
                        cli('next','--comfy-root',str(p),*by)
                    with patch.object(trial_voice,'ff',fake_voice),contextlib.redirect_stdout(io.StringIO()):
                        trial_voice.prepare(p)
            self.assertIn('preview',cli('run','--comfy-root',str(p)))
        self.assertEqual([job for job,size in sent],[('s1',0,0),('s1',0,1),('s1decode',0),('preview',)])
        self.assertEqual({size for job,size in sent},{(864,480)})

    def test_missing_numpy_is_named_before_any_traceback(self):
        code="import sys,runpy;sys.modules['numpy']=None;sys.argv=['workbench.py','doctor'];runpy.run_path('workbench.py',run_name='__main__')"
        done=subprocess.run([sys.executable,'-c',code],cwd=Path(wb.__file__).parent,capture_output=True,text=True)
        self.assertEqual(done.returncode,1)
        self.assertIn('numpy is missing',done.stderr)
        self.assertNotIn('Traceback',done.stderr)

    def test_quality_names_a_missing_start_image(self):
        folder=Path(self.setup_folder.name)/'noimage'
        with contextlib.redirect_stdout(io.StringIO()):wb.main(['init',str(folder),'--brief','test'])
        plan=wb.load(folder/'production.json')
        plan['scenes'][0]['shots'][0]['prompt']='x'
        for image in (None,''):
            plan['scenes'][0]['image']=image
            if image is None:del plan['scenes'][0]['image']
            wb.save(folder/'production.json',plan)
            with self.subTest(image),patch.object(wb,'doctor'),contextlib.redirect_stdout(io.StringIO()), \
                 self.assertRaisesRegex(ValueError,'Scene 1 needs a start image'):wb.main(['check',str(folder)])

    def test_at_most_nine_reference_pictures(self):
        folder=Path(self.setup_folder.name)/'ten'
        by=['--by','codex/test','--note','mock']
        def cli(cmd,*args):
            with contextlib.redirect_stdout(io.StringIO()):wb.main([cmd,str(folder),*args])
        cli('init','--brief','test')
        plan=wb.load(folder/'production.json')
        plan['scenes'][0]['shots'][0]['prompt']='x'
        plan['scenes'][0]['refs']=[f'{i}.png' for i in range(9)]
        jobs.refs_gate(plan,('s1',0,0))
        plan['scenes'][0]['refs'].append('9.png')
        wb.save(folder/'production.json',plan)
        for name in ('opening.png',*plan['scenes'][0]['refs']):(folder/name).write_bytes(b'x')
        (folder/'plan.md').write_text('Story')
        for d in ('input','output'):(folder/d).mkdir()
        with patch.object(wb,'doctor'),patch.object(wb,'open_ticket',return_value=True), \
             patch.object(wb,'run_job',return_value=(folder/'opening.png',None)) as run_job:
            cli('approve',*by)
            plan=wb.load(folder/'production.json')
            def refused():
                for cmd in (['check'],['next','--comfy-root',str(folder),*by]):
                    with self.assertRaisesRegex(ValueError,'Scene 1 lists more than nine reference pictures'):cli(*cmd)
                run_job.assert_not_called()
            def record(**r):
                state=wb.load(folder/'progress.json')
                state['records']['s1-0-0']=dict(binding=jobs.binding(folder,plan,('s1',0,0)),id='a',started=0,**r)
                wb.save(folder/'progress.json',state)
            # Refused until ComfyUI has the clip: no record yet, a record that was never sent, a render that failed.
            refused()
            self.assertEqual(wb.load(folder/'progress.json')['records'],{})
            cli('status')
            record(failure='another program computes on the graphics card')
            refused()
            (folder/'runs'/'a').mkdir(parents=True)
            (folder/'runs'/'a'/'submission.json').write_text('{}')
            record(failure='node error',render_failed=True)
            refused()
            # A film begun with an older version keeps what it has: a clip ComfyUI already has is fetched, a finished one stays.
            record()
            cli('check')
            cli('next','--comfy-root',str(folder),*by)
            run_job.assert_called_once()
            self.assertIn('file',wb.load(folder/'progress.json')['records']['s1-0-0'])
            cli('check')
            (folder/'runs'/'a'/'submission.json').unlink()
            cli('check')
        jobs.refs_gate(plan,('s2',0,0))

    def test_stage_1_film_carries_the_credit(self):
        folder=Path(self.setup_folder.name)
        p=wb.preset('','quality',False,'claude',False,stage=1)
        records={'s1-0-0':dict(file=str(folder/'clip.mp4'))}
        with patch.object(jobs,'concat') as concat,patch.object(jobs,'probe'):
            jobs.run_job(folder,p,records,('preview',),None,folder)
        self.assertIs(concat.call_args.kwargs.get('credit'),True)

    def test_ffmpeg_must_be_able_to_add_the_credit(self):
        self.addCleanup(g.credit_gap.cache_clear)
        graph=g.GRAPHS['s11']
        for reason,found in (("No such filter: 'drawtext'",True),(None,False)):
            with patch.object(g.shutil,'which',return_value='ffmpeg'),patch.object(g,'credit_gap',return_value=reason):
                issues=g.requirements([copy.deepcopy(graph)])['issues']
            self.assertEqual(any('cannot add the credit' in v and 'drawtext' in v for v in issues),found)
        # Fetching a job that was already sent does not ask.
        with patch.object(g.shutil,'which',return_value='ffmpeg'),patch.object(g,'credit_gap',return_value='No such filter') as probe:
            issues=g.requirements([copy.deepcopy(graph)],credit=False)['issues']
        self.assertFalse(any('credit' in v for v in issues))
        probe.assert_not_called()
        def tried(**result):
            g.credit_gap.cache_clear()
            with patch.object(g.subprocess,'run',**result):return g.credit_gap()
        self.assertIn("No such filter: 'drawtext' Error opening",
                      tried(return_value=SimpleNamespace(returncode=8,stderr=b"No such filter: 'drawtext'\r\nError opening output")))
        self.assertIn('not found',tried(side_effect=FileNotFoundError('ffmpeg not found')))
        self.assertIn('timed out',tried(side_effect=subprocess.TimeoutExpired('ffmpeg',60)))
        self.assertIsNone(tried(return_value=SimpleNamespace(returncode=0,stderr=b'Fontconfig error')))
        # The probe asks for what the film needs, and it cannot hang.
        g.credit_gap.cache_clear()
        with patch.object(g.subprocess,'run',return_value=SimpleNamespace(returncode=0,stderr=b'')) as run:g.credit_gap()
        self.assertIn(g.credit_filter(),run.call_args.args[0])
        self.assertIn("drawtext=text='MiniMax H3'",g.credit_filter())
        self.assertIn('libx264',run.call_args.args[0])
        self.assertTrue(run.call_args.kwargs.get('timeout'))

    def test_warnings_are_shown_and_setup_is_not_ready(self):
        note='4K requires a sampler, which ComfyUI did not list.'
        def report(notes):return dict(issues=[],warnings=list(notes),models={},nodes={})
        log=io.StringIO()
        with patch.object(wb,'requirements',return_value=report([note])),patch.object(wb,'api',return_value={}),\
             contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(log):
            wb.main(['doctor','--stage','3','--online','--comfy-root',self.setup_folder.name])
        self.assertIn('WARNING: '+note,log.getvalue())
        for notes,ready in (([note],False),([],True)):
            with patch.object(wb_setup,'requirements',return_value=report(notes)),patch.object(wb_setup,'api',return_value={}):
                found=wb_setup.inventory(dict(mode='quality',stage=3),dict(image_route='provided'),None,True)
            self.assertIs(found['ready'],ready)
        log=io.StringIO()
        with patch.object(wb_setup,'requirements',return_value=report([note])),patch.object(wb_setup,'api',return_value={}),\
             contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(log):
            wb.main(['setup','--stage','3','--online','--image-route','provided','--comfy-root',self.setup_folder.name])
        self.assertIn('WARNING: '+note,log.getvalue())

    def test_render_names_what_blocks_the_graphics_card(self):
        import psutil
        import wb_backend as B
        root=Path(self.setup_folder.name)
        for d in ('input','output','run'):(root/d).mkdir()
        def listener(ip):return SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(ip=ip,port=8188),pid=1)
        seen={}
        def render(listeners,notes=(),api=None,**rows):
            with patch.object(B,'requirements',return_value=dict(issues=[],warnings=list(notes))) as needs,patch.object(B,'api',api or (lambda *a:{})),\
                 patch.object(psutil,'net_connections',return_value=listeners),patch('subprocess.check_output',**rows) as smi:
                seen.update(needs=needs,smi=smi)
                B.render({'1':dict(class_type='X',inputs={})},'none',root,root/'run',{})
        with self.assertRaisesRegex(RuntimeError,'GPU processes.*no ComfyUI listens on 127.0.0.1:8188'):
            render([listener('0.0.0.0')],return_value='1, backend, 200')
        # Process id, program file and memory. Not the folder, which may hold a user name.
        with self.assertRaisesRegex(RuntimeError,r'GPU processes.*: 7, Worker, GPU\.exe, 1000; 8, \[N/A\], 30 MiB\. End it') as caught:
            render([listener('127.0.0.1')],return_value='1, backend, 200\n7, C:\\Users\\Jo, Doe\\Worker, GPU.exe, 1000\n8, [N/A], 30 MiB')
        for hidden in ('1, backend','Users','Doe'):self.assertNotIn(hidden,str(caught.exception))
        self.assertTrue(seen['smi'].call_args.kwargs.get('timeout'))
        for failure in (FileNotFoundError('nvidia-smi'),subprocess.TimeoutExpired('nvidia-smi',60)):
            with self.assertRaisesRegex(RuntimeError,'GPU processes.*nvidia-smi did not answer'):
                render([listener('127.0.0.1')],side_effect=failure)
        # Nothing answers at all: say that ComfyUI isn't running. Other network errors stay what they are.
        def refused(*a):raise urllib.error.URLError(ConnectionRefusedError(10061,'refused'))
        with self.assertRaisesRegex(RuntimeError,'GPU processes.*no ComfyUI listens on 127.0.0.1:8188'):
            render([],api=refused,return_value='')
        def slow(*a):raise urllib.error.URLError(TimeoutError('timed out'))
        with self.assertRaises(urllib.error.URLError):render([],api=slow,return_value='')
        # A warning is printed before the job and repeated if the job then fails.
        note='4K requires a sampler, which ComfyUI did not list.'
        answers={'/object_info/X':{},'/queue':dict(queue_running=[],queue_pending=[]),'/prompt':dict(prompt_id='j'),
                 '/history/j':dict(j=dict(prompt=[0,'j',{'1':dict(class_type='X',inputs={})}],status=dict(status_str='error')))}
        log=io.StringIO()
        with contextlib.redirect_stderr(log),self.assertRaisesRegex(B.RenderFailed,'Warned before: '+note):
            render([listener('127.0.0.1')],[note],lambda path,payload=None:answers[path],return_value='1, backend, 200')
        self.assertIn('WARNING: '+note,log.getvalue())
        self.assertIs(seen['needs'].call_args.kwargs['credit'],True)
        # A job ComfyUI already has is fetched whatever this ffmpeg can do. Only a new job waits for the credit.
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(B.RenderFailed):
            render([],[note],lambda path,payload=None:answers[path],return_value='')
        self.assertIs(seen['needs'].call_args.kwargs['credit'],False)
        seen['smi'].assert_not_called()
        # Interrupted after the job had finished, then ComfyUI was restarted: use the saved history, don't wait for an hour.
        def gone(path,*a):
            if path.startswith('/object_info'):return {}
            raise AssertionError('No need to wait for ComfyUI')
        with self.assertRaisesRegex(B.RenderFailed,'Render failed'):render([],api=gone,return_value='')
        done=root/'done'
        done.mkdir()
        lost={'none':dict(class_type='X',inputs=dict(filename_prefix='x/y'))}
        for f,data in (('graph',lost),('submission',dict(prompt_id='j')),('history',dict(prompt=[0,'j',lost],status=dict(status_str='success')))):wb.save(done/(f+'.json'),data)
        with patch.object(B,'api',gone),patch.object(B,'requirements',return_value=dict(issues=[],warnings=[])),\
             self.assertRaisesRegex(B.RenderFailed,'video is missing'):B.render(lost,'none',root,done,{})
        # A history from another job in the same folder must never bring in that job's video.
        for foreign in ([0,'other',lost],[0,'j',{}],None,dict(a=1)):
            wb.save(done/'history.json',dict(prompt=foreign,status=dict(status_str='success')))
            with patch.object(B,'api',gone),patch.object(B,'requirements',return_value=dict(issues=[],warnings=[])),\
                 self.assertRaisesRegex(B.RenderFailed,'another job'):B.render(lost,'none',root,done,{})
        (done/'history.json').write_text('{"prompt"')
        with patch.object(B,'api',gone),patch.object(B,'requirements',return_value=dict(issues=[],warnings=[])),\
             self.assertRaisesRegex(B.RenderFailed,'damaged'):B.render(lost,'none',root,done,{})
        # The right job, but the entry points to a video some other node wrote.
        (root/'output'/'other_00001.mp4').write_bytes(b'other')
        wb.save(done/'history.json',dict(prompt=[0,'j',lost],status=dict(status_str='success'),
                                         outputs=dict(none=dict(gifs=[dict(filename='other_00001.mp4',subfolder='')]))))
        with patch.object(B,'api',gone),patch.object(B,'requirements',return_value=dict(issues=[],warnings=[])),\
             self.assertRaisesRegex(B.RenderFailed,'video is missing'):B.render(lost,'none',root,done,{})
        # File names as ComfyUI writes them, next to a latent folder that differs in case only.
        clip={'none':dict(class_type='SaveVideo',inputs=dict(filename_prefix='runs/ab_S1'))}
        (root/'output'/'runs'/'ab_s1').mkdir(parents=True)
        wb.save(done/'graph.json',clip)
        def fetch(name,outputs=None):
            (root/'output'/'runs'/name).write_bytes(name.encode())
            wb.save(done/'history.json',dict(prompt=[0,'j',clip],status=dict(status_str='success'),
                    outputs=outputs or dict(none=dict(images=[dict(filename=name,subfolder='runs')]))))
            with patch.object(B,'api',gone),patch.object(B,'requirements',return_value=dict(issues=[],warnings=[])),\
                 patch.object(B,'post'):
                result=B.render(clip,'none',root,done,{})
            self.assertEqual(result.read_bytes(),name.encode())
            result.unlink()
        for name in ('ab_S1_00001_.mp4','ab_S1_00001.mp4','ab_S1_00012-audio.mp4'):
            with self.subTest(name):fetch(name)
        for bad in (dict(name='ab_S1_RAW_00001_.mp4'),dict(name='ab_S1_00001_.mp4',outputs=dict(none=[1])),
                    dict(name='ab_S1_00001_.mp4',outputs=dict(none=dict(images=[dict(filename='a.mp4',subfolder=None)])))):
            with self.subTest(bad),self.assertRaisesRegex(B.RenderFailed,'video is missing|is damaged'):fetch(**bad)
        (root/'run'/'history.json').unlink()
        # With a local LLM that unloads itself ComfyUI gives the card back after each job, also after a failed one.
        free=('/free',dict(unload_models=True,free_memory=True))
        def asked_with(**choice):
            wb.save(self.preferences,dict(image_route='provided',fast_route='standard',**choice))
            asked=[]
            def api(path,payload=None):
                asked.append((path,payload))
                if path=='/free':raise ValueError('The answer has no content')
                return answers[path]
            (root/'run'/'history.json').unlink(missing_ok=True)
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(B.RenderFailed):render([],api=api,return_value='')
            return asked
        self.assertNotIn(free,asked_with())
        self.assertNotIn(free,asked_with(llm_server='llama-server.exe'))
        sleeping=dict(llm_server='llama-server.exe',llm_sleeps=True)
        self.assertEqual(asked_with(**sleeping)[-1],free)
        # Before a new job it waits until that LLM has left the card, and doesn't render if it stays.
        def new_job(*looks):
            for f in (root/'run').iterdir():f.unlink()
            asked=[];looks=list(looks);clock=iter(range(0,10**6,10))
            def api(path,payload=None):
                asked.append(path)
                if path=='/free':raise ValueError('The answer has no content')
                return answers[path]
            with patch.object(B,'half_free',side_effect=lambda:looks.pop(0) if len(looks)>1 else looks[0]),\
                 patch.object(B,'time',SimpleNamespace(monotonic=lambda:next(clock),sleep=lambda s:None)),\
                 contextlib.redirect_stderr(io.StringIO()),self.assertRaises(RuntimeError) as caught:
                render([listener('127.0.0.1')],api=api,return_value='1, backend, 200\n2, C:\\my\\llama-server.exe, [N/A]')
            return asked,str(caught.exception)
        asked,told=new_job(True)
        self.assertEqual((asked.count('/free'),asked.count('/prompt')),(1,1))
        asked,told=new_job(False,False,False,True)
        self.assertEqual((asked.count('/free'),asked.count('/prompt')),(2,1))
        self.assertLess(asked.index('/free'),asked.index('/prompt'))
        asked,told=new_job(False)
        self.assertNotIn('/prompt',asked);self.assertRegex(told,'less than half of the graphics card is free.*llama-server.exe must unload.*docs/LOCAL_LLM.md')
        wb.save(self.preferences,dict(image_route='provided',fast_route='standard',llm_server='llama-server.exe'))
        self.assertEqual(new_job(False)[0].count('/prompt'),1)
        # Too little memory is no reason to give up: say which memory it was and where the next steps are.
        card,computer,either='graphics card','computer','graphics card or the computer'
        faults=[(card,'torch.OutOfMemoryError','Allocation on device'),
                (card,'RuntimeError','CUDA out of memory. Tried to allocate 2.00 GiB. Of the allocated memory 3 GiB is allocated by PyTorch'),
                (card,'RuntimeError','CUDA error: out of memory'),
                (card,'RuntimeError','HIP out of memory. Tried to allocate 2.00 GiB'),
                (card,'RuntimeError','XPU out of memory. Tried to allocate 2.00 GiB'),
                (either,'RuntimeError','MPS backend out of memory (MPS allocated: 40 GB)'),
                (either,'RuntimeError','out of memory'),
                (computer,'RuntimeError','DefaultCPUAllocator: not enough memory: you tried to allocate 9 bytes.'),
                (computer,'RuntimeError',"DefaultCPUAllocator: can't allocate memory: you tried to allocate 9 bytes."),
                (computer,'RuntimeError','DefaultCPUAllocator: out of memory'),
                (computer,'OSError','[Errno 12] Cannot allocate memory'),
                (computer,'SafetensorError','The paging file is too small for this operation to complete. (os error 1455)'),
                (computer,'MemoryError',''),
                ('','ValueError','shape mismatch')]
        for part,name,text in faults:
            fault=dict(exception_type=name,exception_message=text,node_type='VAEDecode')
            status=dict(status_str='error',messages=[['execution_start',{}],['execution_error',fault]])
            answers['/history/j']=dict(j=dict(status=status))
            for old in root.rglob('history.json'):old.unlink()      # the same folder stands for a new job each time
            with self.assertRaises(B.RenderFailed) as caught:
                render([],api=lambda path,payload=None:answers[path],return_value='')
            told=str(caught.exception)
            self.assertIn('Inspect',told)
            self.assertEqual('HARDWARE.md' in told,bool(part))
            if part:self.assertIn(f'The {part} ran out of memory',told)
        # The waiting itself: only if nobody answers there is nothing to wait for.
        for problem,looks in ((ValueError('no content'),3),(TimeoutError('timed out'),3),
                              (urllib.error.HTTPError('http://127.0.0.1:8188/free',405,'Method Not Allowed',{},None),3),
                              (urllib.error.URLError(ConnectionRefusedError(10061,'refused')),0)):
            states=[False,False,True]
            with patch.object(B,'api',side_effect=problem),patch.object(B,'time',SimpleNamespace(monotonic=lambda:0,sleep=lambda s:None)):
                B.release_models(lambda:states.pop(0))
            self.assertEqual(3-len(states),looks,problem)
        # Fast mode asks nvidia-smi for the card, with the same time limit.
        def sm120(**answer):
            with patch('subprocess.check_output',**answer) as asked:
                issues=g.requirements([copy.deepcopy(g.GRAPHS['fast'])],{},credit=False)['issues']
            self.assertTrue(asked.call_args.kwargs.get('timeout'))
            return [v for v in issues if v.startswith(('pi-H3 requires','Cannot verify'))]
        self.assertEqual(sm120(return_value='12.0\n'),[])
        self.assertEqual(sm120(return_value='8.6\n'),['pi-H3 requires SM120 and CUDA-compatible Spark-H3 kernels'])
        for failure in (FileNotFoundError('nvidia-smi'),subprocess.TimeoutExpired('nvidia-smi',60)):
            self.assertEqual(sm120(side_effect=failure),['Cannot verify SM120 with nvidia-smi'])

    def test_other_graphics_cards_get_a_try(self):
        import psutil
        import wb_backend as B
        def stats(kind,name,build='2.13.0'):return dict(system=dict(pytorch_version=build),devices=[dict(type=kind,name=name)])
        amd='cuda:0 AMD Radeon RX 9070 XT : native'
        open_to=[(stats('cuda',amd),amd),(stats('cuda','cuda:0 gfx1201 : native','2.13.0+rocm10.0'),'cuda:0 gfx1201 : native'),
                 (stats('xpu','xpu:0 Intel(R) Arc(TM) B580 Graphics'),'xpu:0 Intel(R) Arc(TM) B580 Graphics'),(stats('mps','mps'),'mps')]
        nvidia=dict(type='cuda',name='cuda:0 NVIDIA GeForce RTX 5090 : cudaMallocAsync')
        def devices(*several,build='2.11.0+cu130'):return dict(system=dict(pytorch_version=build),devices=list(several))
        closed=[devices(nvidia),devices(nvidia,build='2.13.0+rocm10.0'),devices(dict(type='cuda',name='cuda:0 AMD Radeon RX 9070 XT')),
                dict(system=dict(pytorch_version=['rocm']),devices=[dict(type='cuda',name='cuda:0 Tesla T4')]),stats('cpu','cpu'),stats('cuda',None),stats('xpu',''),dict(system=None,devices=[dict(type='mps',name='mps')]),{},dict(devices=[]),[],None]
        for answer,name in open_to:self.assertEqual(g.other_card(lambda path:answer),name)
        for answer in closed:self.assertEqual(g.other_card(lambda path:answer),'')
        def refused(path):raise urllib.error.URLError(ConnectionRefusedError(10061,'refused'))
        self.assertEqual(g.other_card(refused),'')
        def cut(path):raise http.client.IncompleteRead(b'{')
        self.assertEqual(g.other_card(cut),'')
        # Two cards: the one ComfyUI renders on counts, but next to an NVIDIA card a silent nvidia-smi is a fault.
        mixed=devices(dict(type='xpu',name='xpu:0 Intel Arc'),nvidia)
        unnamed=devices(dict(type='xpu',name='xpu:0 Intel Arc'),dict(type='cuda',name='cuda:0 Tesla T4'))
        self.assertEqual((g.other_card(lambda path:mixed),g.other_card(lambda path:mixed,alone=True)),('xpu:0 Intel Arc',''))
        # Without nvidia-smi the job is sent to such a card, with a warning. An NVIDIA card without its tools still stops.
        root=Path(self.setup_folder.name)
        for d in ('input','output','run'):(root/d).mkdir()
        listener=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(ip='127.0.0.1',port=8188),pid=1)
        def render(answer,failure=FileNotFoundError('nvidia-smi')):
            for f in (root/'run').iterdir():f.unlink()
            answers={'/object_info/X':{},'/system_stats':answer,'/queue':dict(queue_running=[],queue_pending=[]),'/prompt':dict(prompt_id='j'),
                     '/history/j':dict(j=dict(prompt=[0,'j',{'1':dict(class_type='X',inputs={})}],status=dict(status_str='error')))}
            asked=[];log=io.StringIO()
            def api(path,payload=None):
                asked.append(path)
                return answers[path]
            with patch.object(B,'requirements',return_value=dict(issues=[])),patch.object(B,'api',api),\
                 patch.object(psutil,'net_connections',return_value=[listener]),patch('subprocess.check_output',side_effect=failure),\
                 contextlib.redirect_stderr(log),self.assertRaises(RuntimeError) as caught:
                B.render({'1':dict(class_type='X',inputs={})},'none',root,root/'run',{})
            return '/prompt' in asked,log.getvalue(),str(caught.exception)
        for answer,name in open_to:
            sent,log,_=render(answer)
            self.assertTrue(sent);self.assertIn(name,log);self.assertIn('experimental',log)
        self.assertTrue(render(open_to[0][0],subprocess.CalledProcessError(9,'nvidia-smi'))[0])
        for answer in closed+[mixed,unnamed]:
            for failure in (FileNotFoundError('nvidia-smi'),subprocess.TimeoutExpired('nvidia-smi',60),subprocess.CalledProcessError(9,'nvidia-smi')):
                sent,_,told=render(answer,failure)
                self.assertFalse(sent);self.assertRegex(told,'GPU processes.*nvidia-smi did not answer')
        # A computer with both: nvidia-smi answers, but ComfyUI renders on the other card. An NVIDIA card alone gets no warning.
        for answer in (open_to[2][0],mixed):self.assertIn('experimental',render(answer,['1, backend, 200'])[1])
        self.assertEqual(render(closed[0],['1, backend, 200'])[:2],(True,''))
        # ComfyUI replaces its own attention by the one of PyTorch there. On an NVIDIA card that stays a fault of the installation.
        info={'ModelAttentionBackend':dict(input=dict(required=dict(attention=['COMBO',dict(options=['pytorch attention'])])))}
        graph={'1':dict(class_type='ModelAttentionBackend',inputs=dict(attention='comfy kitchen attention'))}
        for answer,other in ((open_to[0][0],True),(closed[0],False)):
            with patch.object(g,'api',return_value=answer):report=g.requirements([graph],info,credit=False)
            self.assertIs(any('comfy kitchen attention' in issue for issue in report['issues']),not other)
            self.assertIs('notes' in report,other)
            self.assertEqual(graph['1']['inputs']['attention'],'comfy kitchen attention')
        # macOS shows the list of all connections only to root. The user's own programs are enough.
        def denied():raise psutil.AccessDenied()
        mine=SimpleNamespace(pid=5,net_connections=lambda kind:[listener]);old=SimpleNamespace(pid=6,connections=lambda kind:[listener])
        root_owned=SimpleNamespace(pid=7,net_connections=lambda kind:denied())
        with patch.object(psutil,'net_connections',side_effect=psutil.AccessDenied()),patch.object(psutil,'process_iter',return_value=[root_owned,mine,old]):
            self.assertEqual(B.listening(),{5,6})

    def test_check_warns_about_memory_before_any_render(self):
        shot=dict(prompt='x',frames=243,seed=1)
        def plan(stage,clips,**extra):
            p=wb.preset('','quality',False,'codex',False,stage=stage)
            p['scenes'][0]['shots']=[dict(shot) for _ in range(clips)]
            p.update(extra)
            return p
        def notes(free,*args,**extra):
            with patch.object(wb_latent,'ram_frei_gb',return_value=free):return jobs.memory(plan(*args,**extra))
        self.assertEqual(notes(64,2,6),[])
        unmeasured=notes(None,2,6)
        self.assertEqual(len(unmeasured),1)
        self.assertIn('could not be measured',unmeasured[0])
        self.assertIn('could not be measured',notes(None,3,1)[0])
        self.assertEqual(notes(None,2,1),[])
        self.assertEqual(len(notes(None,1,9)),1)
        tight=notes(32,2,6)
        self.assertEqual(len(tight),1)
        self.assertRegex(tight[0],r'Scene 1 \(decode-0\) needs about 35\.5 GB .* 32\.0 GB are free')
        self.assertEqual(notes(8,1,8),[])
        self.assertRegex(notes(8,1,9)[0],'Scene 1 has 1739 visible frames.*too long')
        four_k=notes(50,3,2)
        self.assertEqual(len(four_k),1)
        self.assertRegex(four_k[0],r'\(209 frames\) needs about 63 GB .*"uhd_window": 90')
        self.assertEqual(notes(50,3,2,uhd_window=90),[])
        self.assertEqual(jobs.memory(wb.preset('','pi-h3',False,'codex',False)),[])
        # Every scene with several clips is measured at the stage 2 size of its format. A single clip has no joint decode.
        second=notes(32,2,2,scenes=plan(2,2)['scenes']+plan(2,6)['scenes'])
        self.assertEqual(len(second),1)
        self.assertIn('Scene 2 (decode-1)',second[0])
        self.assertEqual(notes(1,2,1),[])
        self.assertIn('needs about 36.0 GB',notes(32,2,6,s1_format='864x480')[0])
        self.assertIn('decode-0',notes(32,3,6)[0])
        # The command prints them last, also when the installation check has stopped it.
        p=Path(self.setup_folder.name)/'film'
        with contextlib.redirect_stdout(io.StringIO()):wb.main(['init',str(p),'--brief','test'])
        wb.save(p/'production.json',dict(wb.load(p/'production.json'),scenes=plan(2,6)['scenes']))
        (p/'opening.png').write_bytes(b'x')
        for failure in (None,ValueError('Resolve the listed issues.')):
            out,log=io.StringIO(),io.StringIO()
            with patch.object(wb,'doctor',side_effect=failure),patch.object(wb_latent,'ram_frei_gb',return_value=32),\
                 contextlib.redirect_stdout(out),contextlib.redirect_stderr(log):
                if failure:
                    with self.assertRaises(ValueError):wb.main(['check',str(p)])
                else:wb.main(['check',str(p)])
            self.assertEqual('seconds' in out.getvalue(),not failure)
            self.assertIn('WARNING: Scene 1 (decode-0)',log.getvalue())

    def test_joint_decode_frees_comfyui_when_ram_is_short(self):
        out=Path(self.setup_folder.name)
        (out/'job').mkdir()
        def decode(free,clips=2):
            """free: GB of RAM at each look, the last value stays. Returns the requests to ComfyUI and the renders."""
            p=wb.preset('','quality',False,'codex',False,stage=2)
            p['scenes'][0]['shots']=[dict(prompt='x',frames=158,seed=1) for _ in range(clips)]
            p['defer_s2_decode']=False
            records={f's2-0-{i}':dict(latent=str(out/f'{i}.safetensors')) for i in range(clips)}
            looks=iter(free)
            clock=iter(range(0,10**6,10))
            asked=[]
            def api(path,payload=None):
                asked.append((path,payload))
                raise ValueError('The answer has no content')
            with patch.object(wb_latent,'ram_frei_gb',side_effect=lambda:next(looks,free[-1])),\
                 patch.object(wb_latent,'gesamt_latent',return_value=dict(video=1,audio=1,meta={})),patch.object(wb_latent,'st_schreiben') as written,\
                 patch('wb_backend.api',api),patch('wb_backend.time',SimpleNamespace(monotonic=lambda:next(clock),sleep=lambda s:None)),\
                 patch.object(jobs,'render',return_value=out/'x.mp4') as render,patch.object(jobs,'probe'):
                try:jobs.run_job(out,p,records,('decode',0),out,out/'job')
                except ValueError as exc:return asked,render.call_count,str(exc)
            self.assertEqual(written.call_count,not (out/'job'/'submission.json').exists())
            return asked,render.call_count,''
        free=[('/free',dict(unload_models=True,free_memory=True))]
        self.assertEqual(decode([64]),([],1,''))
        self.assertEqual(decode([5,5,5,30]),(free,1,''))
        self.assertEqual(decode([10,10,13]),(free,1,''))     # enough for the pictures alone isn't enough
        asked,renders,told=decode([5])
        self.assertEqual((asked,renders),(free,0))
        self.assertRegex(told,r'needs about 12\.\d GB free RAM.*restart ComfyUI.*use next')
        # Too long for any computer: nothing to ask for.
        self.assertEqual(decode([64],clips=18)[:2],([],0))
        # ComfyUI already decodes it and holds the RAM: fetch the job, ask for nothing, leave its input alone.
        (out/'job'/'submission.json').write_text('{}')
        self.assertEqual(decode([5]),([],1,''))

if __name__=='__main__':unittest.main()
