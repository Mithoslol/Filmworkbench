import contextlib
import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import workbench as wb
import wb_graph as g
import wb_jobs as jobs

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
        p=wb.preset('','fast',False,'codex',False)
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
        plan=wb.preset('test','fast',False,'codex',False)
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

if __name__=='__main__':unittest.main()
