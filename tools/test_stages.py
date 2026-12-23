"""Three stages: frame sizes, schedules, combining stages later, and the 4K assembly (CPU only)."""
import contextlib
import copy
import io
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import numpy as np
import wb_graph as g
import wb_jobs as jobs
import wb_latent as L
import wb_uhd as uhd
import workbench as wb
from test_wb_review import latents_only

SHOT=dict(prompt='x',frames=243,seed=7)
GRID=range(124,346,17)

class Sizes(unittest.TestCase):
    def test_new_default_and_old_plan(self):
        p=wb.preset('','quality',False,'claude',False)
        self.assertEqual((p['s1_format'],p['stage']),('960x544',2))
        self.assertEqual(jobs.dims(p),((960,544),(1920,1088)))
        self.assertEqual(jobs.dims({}),((864,480),(1952,1088)))
        s1=g.compiled('s1',1,SHOT,'fwb/x')['40']['inputs']
        self.assertEqual((s1['width'],s1['height']),(864,480))
        self.assertEqual(g.compiled('s2',2,SHOT,'fwb/x')['21']['inputs']['mode'],'megapixels')

    def test_graphs(self):
        d=jobs.dims(dict(s1_format='960x544'))
        for n in (1,2):
            s1=g.compiled('s1',n,SHOT,'fwb/x',dims=d)['40']['inputs']
            self.assertEqual((s1['width'],s1['height']),(960,544))
            s2=g.compiled('s2',n,SHOT,'fwb/x',dims=d)
            c=s2['40s2']['inputs'];u=s2['21']['inputs']
            self.assertEqual((c['width'],c['height']),(1920,1088))
            self.assertEqual((u['mode'],u['mode.width'],u['mode.height']),('target dimensions',1920,1088))
            self.assertNotIn('mode.megapixels',u)
        uhd_graph=g.compiled('uhd',3,SHOT,'fwb/x',refs=['a'],window=(55,347))
        t=uhd_graph['tiles']['inputs']
        self.assertEqual((t['noise_offset'],t['noise_total']),(55,347))
        self.assertEqual(uhd_graph['40s2']['inputs']['length'],243)
        self.assertEqual((uhd_graph['save']['inputs']['filename_prefix'],uhd_graph['save']['inputs']['clip_index']),('fwb/x_uhd/clip',3))
        for graph in (uhd_graph,g.compiled('uhddec',1,{},'fwb/x',slots={'lr':('a',1),'ls':('b',1)})):
            for node in graph.values():
                for v in node['inputs'].values():
                    if isinstance(v,list):self.assertIn(v[0],graph)

    def test_rejects(self):
        for wrong in (dict(s1_format='1024x576'),dict(stage=4),dict(stage=True),dict(stage=2,uhd=True),dict(uhd_window=120)):
            p=wb.preset('','quality',False,'claude',False);p.update(wrong)
            with self.assertRaises(ValueError,msg=wrong):jobs.schedule(p)
        for wrong in (dict(s1_format='960x544'),dict(stage=2),dict(uhd=True)):
            p=wb.preset('','fast',False,'claude',False);p.update(wrong)
            with self.assertRaises(ValueError,msg=wrong):jobs.schedule(p)
        with self.assertRaises(ValueError):wb.preset('','quality',True,'claude',False,stage=2)
        with self.assertRaises(ValueError):wb.preset('','fast',False,'claude',False,stage=2)

class Schedule(unittest.TestCase):
    def plan(self,stage=None,**extra):
        p=wb.preset('','quality',False,'claude',False,stage=stage)
        p['scenes'][0]['shots']=[dict(SHOT),dict(SHOT)]
        p['scenes'].append(dict(image='b.png',shots=[dict(SHOT)]))
        p.update(extra)
        return p

    def test_each_stage_extends_the_one_before(self):
        one,two,three=(jobs.schedule(self.plan(n)) for n in (1,2,3))
        self.assertEqual(one[-1],('preview',))
        self.assertEqual(two[-1],('master',))
        self.assertEqual(three[-1],('final4k',))
        self.assertEqual(two[:len(one)],one)
        self.assertEqual(three[:len(two)],two)
        self.assertEqual([j for j in three if j[0]=='uhd'],[('uhd',0,0),('uhd',0,1),('uhd',1,0)])
        kinds=[j[0] for j in three[len(two):]]
        self.assertEqual(kinds,sorted(kinds,key=['uhd','uhddec','final4k'].index))

    def test_old_plans(self):
        old=self.plan();old.pop('stage');old.pop('s1_format');old.pop('defer_s2_decode');old['uhd']=False
        self.assertEqual(jobs.schedule(old)[-1],('master',))
        old['uhd']=True
        self.assertEqual(jobs.schedule(old)[-1],('final4k',))

    def test_stage_does_not_change_bindings(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for n in ('opening.png','b.png'):(p/n).write_bytes(b'x')
            for job in jobs.schedule(self.plan(2)):
                self.assertEqual(jobs.binding(p,self.plan(1),job),jobs.binding(p,self.plan(3),job))

class Film(unittest.TestCase):
    """Drive the command line with fake renders."""
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        folder=Path(self.temp.name)
        wb.save(folder/'setup.json',dict(image_route='provided'))
        self.fail=None
        def fake(p,plan,records,job,root,out):
            if jobs.key(job)==self.fail:raise RuntimeError('mock memory limit')
            f=out/'file';f.write_bytes(jobs.key(job).encode())
            if jobs.deferred(plan,job):return latents_only(records,job,out,f)
            return f,f if job[0] in ('s1','s2') else None
        for x in (patch('wb_setup.PREFERENCES',folder/'setup.json'),patch.object(wb,'run_job',fake)):
            x.start();self.addCleanup(x.stop)
        self.p=folder/'film'
        self.by=['--by','codex/reviewer','--note','looked at it']

    def cli(self,cmd,*args):
        log=io.StringIO()
        with contextlib.redirect_stdout(log):wb.main([cmd,str(self.p),*args])
        return log.getvalue()

    def state(self):return wb.load(self.p/'progress.json')
    def done(self):return list(self.state()['records'])
    def run_on(self):return self.cli('run','--comfy-root',str(self.p))

    def start(self,*args):
        self.cli('init','--brief','test',*args)
        plan=wb.load(self.p/'production.json')
        plan['scenes'][0]['shots']=[dict(SHOT),dict(SHOT)]
        wb.save(self.p/'production.json',plan)
        (self.p/'opening.png').write_bytes(b'x')
        (self.p/'plan.md').write_text('Story')
        for d in ('input','output'):(self.p/d).mkdir()
        self.cli('approve',*self.by)
        for i in range(2):
            self.assertIn('new take',self.run_on())
            self.cli('next','--comfy-root',str(self.p),*self.by)
            self.assertIn('review',self.run_on())
            self.cli('accept','--job',f's1-0-{i}',*self.by)
        self.assertIn('preview',self.run_on())

    def accept(self,job):self.cli('accept','--job',job,*self.by)

    def test_straight_through_to_stage_2(self):
        self.start()
        self.accept('preview')
        self.assertIn('master',self.run_on())
        self.accept('master')
        self.assertIn('delivered',self.state())
        self.assertEqual(self.done(),['s1-0-0','s1-0-1','preview','s2-0-0','s2-0-1','decode-0','master'])
        self.assertIn('Delivered',self.run_on())

    def test_stop_at_1_then_continue_to_2_then_3(self):
        self.start('--stage','1')
        self.accept('preview')
        self.assertIn('delivered',self.state())
        self.assertIn('Delivered',self.run_on())
        first=self.state()['records']
        self.cli('stage','--to','2')
        self.assertNotIn('delivered',self.state())
        self.assertIn('master',self.run_on())
        self.accept('master')
        self.assertEqual({k:self.state()['records'][k] for k in first},first)
        self.cli('stage','--to','3')
        self.assertIn('final4k',self.run_on())
        self.accept('final4k')
        out=self.cli('status')
        for text in ('stage 1','stage 2','stage 3','Delivered'):self.assertIn(text,out)
        self.assertEqual([s['to'] for s in self.state()['stages']],[2,3])

    def test_stop_at_1_then_4k(self):
        self.start('--stage','1')
        self.accept('preview')
        self.cli('stage','--to','3')
        self.assertIn('master',self.run_on())
        self.accept('master')
        self.assertIn('final4k',self.run_on())

    def test_straight_to_3_and_lower_again(self):
        self.start('--stage','3')
        self.accept('preview')
        self.run_on();self.accept('master')
        with self.assertRaisesRegex(ValueError,'--note'):self.cli('stage','--to','2')
        self.cli('stage','--to','2','--note','client needs HD only')
        self.assertIn('delivered',self.state())
        self.cli('stage','--to','3')
        self.fail='uhd-0-1'
        with self.assertRaises(RuntimeError):self.run_on()
        with self.assertRaisesRegex(ValueError,'failed before'):self.run_on()
        self.fail=None
        self.cli('stage','--to','2','--note','no 4K after all')
        self.assertFalse([k for k in self.done() if k.startswith('uhd')])
        self.assertIn('delivered',self.state())
        self.cli('stage','--to','3')
        self.assertIn('final4k',self.run_on())

    def test_saving_waits_for_a_reader(self):
        path=self.p.parent/'x.json'
        wb.save(path,{'a':1})
        real=wb.Path.replace
        calls=[]
        def busy(this,other):
            calls.append(1)
            if len(calls)<3:raise PermissionError
            return real(this,other)
        with patch.object(type(path),'replace',busy):wb.save(path,{'a':2})
        self.assertEqual(wb.load(path),{'a':2})

    def full(self):
        self.start('--stage','3')
        self.accept('preview');self.run_on();self.accept('master');self.run_on();self.accept('final4k')

    def test_retry_keeps_unrelated_4k_work(self):
        self.full()
        everything=set(self.done())
        for job,gone in (('master',{'master','final4k'}),('uhddec-0-0-1',{'uhddec-0-0-1','final4k'}),
                         ('uhd-0-0',{'uhd-0-0','uhddec-0-0-0','uhddec-0-0-1','final4k'}),('final4k',{'final4k'})):
            self.cli('retry','--job',job,'--note','test')
            self.assertEqual(everything-set(self.done()),gone,job)
            self.run_on()
            if job=='master':self.accept('master');self.run_on()
            self.accept('final4k')
            self.assertEqual(set(self.done()),everything)
            self.assertIn('Delivered',self.run_on())
        self.cli('retry','--job','s2-0-1','--note','test')
        self.assertEqual(set(self.done()),{'s1-0-0','s1-0-1','preview','s2-0-0'})

    def test_new_window_size(self):
        self.full()
        plan=wb.load(self.p/'production.json');plan['uhd_window']=90;wb.save(self.p/'production.json',plan)
        self.cli('retry','--job','uhddec-0-0-0','--note','less memory')
        self.assertFalse([k for k in self.done() if k.startswith('uhddec')])
        self.assertIn('uhd-0-1',self.done())
        self.assertIn('final4k',self.run_on())

    def test_old_4k_pieces(self):
        self.full()
        st=self.state()
        st['records']={k:v for k,v in st['records'].items() if not k.startswith('uhd') and k!='final4k'}
        st['records']['uhd-0-0-0']=dict(st['records']['master'])
        wb.save(self.p/'progress.json',st)
        with self.assertRaisesRegex(ValueError,'uhd-0-0-0'):self.run_on()
        self.cli('retry','--job','uhd-0-0-0','--note','v0.2.0 piece')
        self.assertIn('final4k',self.run_on())

    def test_failed_steps_run_again_in_a_new_folder(self):
        self.start('--stage','1')
        self.cli('accept','--job','preview',*self.by,'--issue','Check the door at 00:04')
        self.cli('stage','--to','2')
        render=wb.run_job
        for job,error in (('s2-0-1',wb.RenderFailed('CUDA')),('master',RuntimeError('ffmpeg'))):
            def fail(p,plan,records,j,root,out):
                if jobs.key(j)==job:raise error
                self.assertFalse((out/'file').exists())
                return render(p,plan,records,j,root,out)
            with patch.object(wb,'run_job',fail):
                with self.assertRaises(RuntimeError):self.run_on()
            first=self.state()['records'][job]['id']
            with self.assertRaisesRegex(ValueError,'failed before'):self.run_on()
            status=self.cli('status')
            self.assertIn(job+' failed before',status)
            self.assertIn(str(error),status)
            if isinstance(error,wb.RenderFailed):
                self.assertIn('retry PROJECT --job '+job,status)
                with self.assertRaisesRegex(ValueError,'retry PROJECT'):
                    self.cli('next','--comfy-root',str(self.p))
                self.assertEqual(self.state()['records'][job]['id'],first)
                with self.assertRaisesRegex(ValueError,'--note'):
                    self.cli('retry','--job',job,'--note','  ')
                self.cli('retry','--job',job,'--note','reviewed the error and restarted ComfyUI')
                self.assertEqual(self.state()['retries'][-1]['records'][job]['id'],first)
            self.cli('next','--comfy-root',str(self.p))
            r=self.state()['records'][job]
            self.assertNotEqual(r['id'],first)
            self.assertNotIn('failure',r)
            self.assertIn('Check the door',self.cli('status'))
        self.accept('master')
        self.assertEqual(self.state()['delivered']['open_issues'][0]['text'],'Check the door at 00:04')

    def test_cuda_error_without_backend_flag_needs_review(self):
        self.start()
        self.accept('preview')
        with patch.object(wb,'run_job',side_effect=RuntimeError('CUDA out of memory')):
            with self.assertRaises(RuntimeError):self.run_on()
        before=self.state()
        self.assertNotIn('render_failed',before['records']['s2-0-0'])
        self.assertIn('retry PROJECT --job s2-0-0',self.cli('status'))
        with self.assertRaisesRegex(ValueError,'CUDA out of memory'):
            self.cli('next','--comfy-root',str(self.p))
        self.assertEqual(self.state(),before)

    def test_timeout_keeps_the_same_submission(self):
        self.start()
        self.accept('preview')
        def wait(p,plan,records,j,root,out):
            wb.save(out/'graph.json',{'node':'test'})
            wb.save(out/'submission.json',{'prompt_id':'same'})
            raise TimeoutError('Job may still be running')
        with patch.object(wb,'run_job',wait):
            with self.assertRaises(TimeoutError):self.run_on()
        name='s2-0-0'
        record=self.state()['records'][name]
        self.assertNotIn('render_failed',record)
        self.assertIn('Job may still be running',self.cli('status'))
        def server(queue):return patch.object(wb,'api',lambda path:dict(queue_running=queue,queue_pending=[]) if path=='/queue' else {})
        progress=(self.p/'progress.json').read_bytes()
        with server([]),self.assertRaisesRegex(ValueError,'no longer has the submitted job.*use retry'):     # ComfyUI was restarted
            self.cli('next','--comfy-root',str(self.p))
        (self.p/'progress.json').write_bytes(progress)
        with server([[0,'same']]):self.cli('next','--comfy-root',str(self.p))
        resumed=self.state()['records'][name]
        self.assertEqual(resumed['id'],record['id'])
        self.assertNotIn('failure',resumed)
        self.assertEqual(wb.load(self.p/'runs'/resumed['id']/'submission.json')['prompt_id'],'same')

    def test_graph_without_ticket_requires_check_before_retry(self):
        self.start()
        self.accept('preview')
        def disconnected(p,plan,records,j,root,out):
            wb.save(out/'graph.json',{'node':'test'})
            raise ConnectionError('Lost response')
        with patch.object(wb,'run_job',disconnected):
            with self.assertRaisesRegex(ValueError,'Lost response'):self.run_on()
        name='s2-0-0'
        before=self.state()
        record=before['records'][name]
        for interrupted in (False,True):
            # A killed controller never got to save the exception.
            if interrupted:
                record.pop('failure')
                wb.save(self.p/'progress.json',before)
            with self.subTest(interrupted=interrupted),patch.object(wb,'run_job') as render:
                status=self.cli('status')
                self.assertIn('queue and history',status)
                self.assertIn('retry PROJECT --job '+name,status)
                self.assertNotIn('using next',status)
                for cmd in ('run','next'):
                    with self.assertRaisesRegex(ValueError,'queue and history'):self.cli(cmd)
                render.assert_not_called()
                self.assertEqual(self.state(),before)
        self.cli('retry','--job',name,'--note','confirmed rejection and fixed the cause')
        self.cli('next','--comfy-root',str(self.p))
        self.assertNotEqual(self.state()['records'][name]['id'],record['id'])

    def test_lock(self):
        self.start()
        (self.p/'controller.lock').write_text('123')
        self.assertIn('preview',self.cli('status'))
        with self.assertRaisesRegex(ValueError,'process 123'):self.run_on()

    def test_hand_edited_stage_is_caught(self):
        self.start('--stage','3')
        plan=wb.load(self.p/'production.json');plan['stage']=2;wb.save(self.p/'production.json',plan)
        with self.assertRaisesRegex(ValueError,'stage PROJECT'):self.cli('status')

    def test_v020_project_goes_on(self):
        self.start()
        plan=wb.load(self.p/'production.json')
        self.accept('preview')
        st=self.state()
        for x in (plan,st['plan']['initial']):
            x.pop('stage');x.pop('s1_format');x.pop('defer_s2_decode');x['uhd']=False
        st.pop('stage')
        wb.save(self.p/'production.json',plan)
        for k,r in st['records'].items():r['binding'].pop('s1_format')
        wb.save(self.p/'progress.json',st)
        self.assertIn('master',self.run_on())
        self.accept('master')
        self.cli('stage','--to','3')
        self.assertIn('final4k',self.run_on())

class Uhd(unittest.TestCase):
    def test_windows_cover_every_frame_on_the_grid(self):
        for size in uhd.WINDOWS:
            for n in GRID:
                for link in (0,1):
                    wins=uhd.windows(n,link,size)
                    for first,count in wins:
                        self.assertEqual(first%17,0)
                        self.assertEqual(count%17,5)
                        self.assertLessEqual(count,size+51)
                    self.assertEqual(sum(wins[-1]),n)
                    total=uhd.weights(n,wins).sum(0)
                    self.assertTrue((total[39 if link else 0:]>0).all())

    def test_noise_is_one_field_per_scene(self):
        self.assertEqual(uhd.noise([243]*6,0),(0,347))
        self.assertEqual([uhd.noise([243]*6,i)[0] for i in range(6)],[0,55,110,165,220,275])
        self.assertEqual(uhd.noise([124],0),(0,L.tokens_fuer_bilder(124)))

    def test_latent_slices(self):
        with tempfile.TemporaryDirectory() as d,patch.object(uhd.L,'ram_frei_gb',return_value=None):
            d=Path(d)
            for n in (124,243,345):
                t=L.tokens_fuer_bilder(n)
                audio=np.zeros((1,32,2,L.ton_token(n)),np.float32)
                ramp=np.arange(t,dtype=np.float32).reshape(1,1,t,1,1)
                for w in (120,122):
                    L.st_schreiben(str(d/'s2'),dict(video=np.broadcast_to(ramp,(1,24,t,68,w)),audio=audio),{})
                    uhd.crop_s2(d/'s2',d/'crop',n)
                    self.assertEqual(L.st_lesen(d/'crop')[0]['video'].shape,(1,24,t,68,120))
                L.st_schreiben(str(d/'ref'),dict(video=np.broadcast_to(ramp,(1,24,t,136,240)),audio=audio),{})
                for link in (0,1):
                    first,count=uhd.windows(n,link)[-1]
                    uhd.slice_window(d/'ref',d/'s2',d,'w',n,first,count)
                    for part in ('_r','_s'):
                        v=L.st_lesen(d/('w'+part)/'clip_00001.safetensors')[0]['video']
                        self.assertEqual(L.bilder_vor_token(int(v[0,0,0,0,0])),first)
                        self.assertEqual(int(v[0,0,-1,0,0]),t-1)

    def test_scene_blend(self):
        """Every decoded frame carries its own scene position. A seamless assembly returns 0,1,2,... exactly once."""
        offsets={}
        class Fake:
            def __init__(self,path,first):self.x=first;self.base=offsets[path]
            def skip_to(self,x):
                self.x=x
                return np.array([self.base+x],np.float32)
            def close(self):pass
        frames=[243,124,345]
        links=[];start=0
        for i,n in enumerate(frames):
            base=start-(56 if i else 0)
            files=[]
            for first,count in uhd.windows(n,i):
                files.append((first,count,f'{i}-{first}'));offsets[f'{i}-{first}']=base
            links.append(dict(frames=n,files=files))
            start+=n-(56 if i else 0)
        with patch.object(uhd,'blend',lambda a,b,t:a*(1-t)+b*t):
            out=[float(f[0]) for f in uhd.scene_frames(links,Fake)]
        self.assertEqual(len(out),start)
        np.testing.assert_allclose(out,range(start),atol=1e-3)

class ChainNoise(unittest.TestCase):
    """The node hands Deno one slice of the scene's noise and restores torch afterwards."""
    def load(self,deno):
        import importlib.util
        path=Path(__file__).parents[1]/'comfyui_nodes/filmworkbench_chain_noise/__init__.py'
        rng=types.SimpleNamespace()
        torch=types.ModuleType('torch')
        torch.randn=lambda shape,generator=None:types.SimpleNamespace(shape=tuple(shape),
            __class_getitem__=None) if generator is None else generator(tuple(shape))
        nodes=types.ModuleType('nodes');nodes.NODE_CLASS_MAPPINGS=deno
        with patch.dict(sys.modules,dict(torch=torch,nodes=nodes)):
            spec=importlib.util.spec_from_file_location('chain_noise',path)
            m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        return m,torch

    def call(self,code,total=9,offset=4):
        classes={}
        m,torch=self.load(classes)
        scope=dict(torch=torch,seen=[])
        exec(code,scope)
        classes['DenoMiniMaxH3TiledSampler']=scope.get('Deno')
        latent=dict(samples=types.SimpleNamespace(unbind=lambda:(np.zeros((1,2,3,4,4)),np.zeros((1,5)))))
        try:
            return m.FilmworkbenchChainTiledSampler().sample(None,None,latent,None,0,1,1,1,1,offset,total),scope
        finally:self.assertIs(scope['torch'],torch)

    DENO='''
import numpy as np
class A(np.ndarray):
    def contiguous(self):return self
def gen(shape):
    seen.append(shape)
    return np.arange(np.prod(shape)).reshape(shape).view(A)
class Deno:
    @classmethod
    def sample(cls,latent):
        v,a=latent['samples'].unbind()
        noise=torch.randn(v.shape,generator=gen);torch.randn(a.shape,generator=gen)
        return (noise,)
    @classmethod
    def execute(cls,model,positive,latent,*rest):return cls.sample(latent)
'''
    def test_slice(self):
        (out,),scope=self.call(self.DENO)
        full=np.arange(2*9*16).reshape(1,2,9,4,4)
        np.testing.assert_array_equal(out,full[:,:,4:7])
        self.assertEqual(scope['seen'],[(1,2,9,4,4),(1,5)])

    def test_errors(self):
        with self.assertRaisesRegex(ValueError,'noise_total'):self.call(self.DENO,offset=7)
        with self.assertRaisesRegex(RuntimeError,'not supported'):self.call(self.DENO.replace('def sample','def other').replace('cls.sample','cls.other'))
        with self.assertRaisesRegex(RuntimeError,'missing'):self.call('')
        with self.assertRaisesRegex(RuntimeError,'as expected'):self.call(self.DENO.replace('noise=torch.randn(v.shape,generator=gen)','noise=0'))

if __name__=='__main__':unittest.main()
