"""Fast identity, optional provider and first-start regression checks (CPU only)."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wb_fast as F
import wb_setup as S
import wb_graph as G
import wb_jobs as J
import workbench as W

class FastSetupTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for name in ('input','output'):(self.root/name).mkdir()
        self.pref=patch.object(S,'PREFERENCES',self.root/'preferences.json')
        self.pref.start();self.addCleanup(self.pref.stop)
        self.settings=self.root/'local_provider.json'
        self.settings.write_text(json.dumps(dict(schema='synthetic-schema',values=dict(antiburn=False))), 'utf8')

    def plan(self,route='standard'):
        p=W.preset('Test','fast',False,'codex',False)
        if route=='obvpm':p.update(fast_route=route,obvpm_settings=str(self.settings))
        return p

    def test_reference_wiring_and_optional_absence(self):
        for variant in ('fast','stock4'):
            args=(variant,1,dict(prompt='Two people',frames=124,seed=10),'fwb/ID','open')
            bare=G.compiled(*args)
            self.assertEqual(bare,G.compiled(*args,refs=[]))
            with_refs=G.compiled(*args,refs=['cast1','cast2'])
            self.assertEqual(with_refs['9']['inputs']['conditioning'],['fast_ref1_apply',0])
            self.assertEqual(with_refs['fast_ref0_apply']['inputs']['conditioning'],['6',0])
            self.assertEqual(with_refs['fast_ref1_apply']['inputs']['conditioning'],['fast_ref0_apply',0])
            self.assertEqual(with_refs['fast_ref0_extract']['inputs']['vae'],['4',0])
            self.assertEqual(with_refs['fast_ref0_apply']['inputs']['retention'],.7)
            self.assertFalse(any(k.startswith('ref_images') for k in with_refs['6']['inputs']))
            self.assertEqual(bare,{k:v for k,v in with_refs.items() if not k.startswith('fast_ref')}|{'9':bare['9']})

    def test_reference_asset_bound_and_voice_stays_quality(self):
        p=self.plan();c=p['scenes'][0];c['refs']=['actor.png']
        c['shots'][0]['prompt']='Actor waits'
        for name in ('opening.png','actor.png'):(self.root/name).write_bytes(b'old')
        J.schedule(p);old=J.binding(self.root,p,('fast',0,0))
        (self.root/'actor.png').write_bytes(b'new')
        self.assertNotEqual(old,J.binding(self.root,p,('fast',0,0)))
        c['shots'][0]['voices']=['voice.wav']
        with self.assertRaisesRegex(ValueError,'voice references'):J.schedule(p)

    def test_fourth_link_is_advice_not_gate(self):
        p=self.plan();p['scenes'][0]['shots']*=10
        log=io.StringIO()
        with contextlib.redirect_stderr(log):
            self.assertEqual(len(J.schedule(p)),11)
        self.assertIn('vierten Glied',log.getvalue())
        p['mode']='quality'
        with contextlib.redirect_stderr(io.StringIO()) as log:
            p['scenes'][0]['shots']=p['scenes'][0]['shots'][:2]
            J.schedule(p);self.assertEqual(log.getvalue(),'')

    def test_pmd_is_real_lab_graph_with_local_payload(self):
        shot=dict(prompt='Actor waits',frames=141,seed=7)
        g=F.pmd_graph(2,shot,'fwb/new','','cast'.split(), 'fwb/prev.mp4','fwb/chain',self.settings)
        self.assertEqual(g['30']['inputs']['pin_window'],'39')
        self.assertEqual(g['31']['inputs']['masked_audio_feather'],8)
        self.assertEqual(g['9']['inputs']['model'],['32',0])
        self.assertEqual(g['10']['inputs']['latent_image'],['32',1])
        self.assertEqual(g['fast_ref0_apply']['inputs']['conditioning'],['31',0])
        self.assertEqual(g['11']['class_type'],'VAEDecode')
        self.assertEqual(g['6']['inputs']['max_raw_t'],1.)
        self.assertNotIn('DWD Decode',[n['class_type'] for n in g.values()])
        for n in g.values():
            for value in n['inputs'].values():
                if isinstance(value,list):self.assertIn(value[0],g)
        self.assertEqual(F.visible(self.plan('obvpm'),1,shot),102)
        packaged=json.loads((Path(F.__file__).parent/'rezepte/fast_obvpm.json').read_text('utf8'))
        self.assertEqual(packaged['follow']['dg']['inputs'],dict(schema='',preset='custom',values=''))

    def test_pmd_missing_never_falls_back_silently(self):
        self.assertTrue(F.capabilities({},self.root))
        p=self.plan('obvpm')
        with self.assertRaises(ValueError),patch('wb_graph.api',return_value={}):
            F.run_pmd(self.root,p,{},('fast',0,0),self.root,self.root)
        p['mode']='quality'
        with self.assertRaisesRegex(ValueError,'Fast only'):J.schedule(p)
        self.settings.write_text('{}','utf8')
        with self.assertRaises(ValueError):F.provider_settings(self.settings)

    def test_pmd_cannot_shorten_a_link_before_context_handoff(self):
        p=self.plan('obvpm');p['scenes'][0]['shots'][0]['use']=80
        with self.assertRaisesRegex(ValueError,'entire new segment'):J.schedule(p)
        p['scenes'][0]['shots'][0]['use']=243
        self.assertEqual(J.schedule(p)[0],('fast',0,0))

    def test_standard_selection_ignores_missing_paid_settings(self):
        S.save(S.PREFERENCES,dict(image_route='provided',fast_route='obvpm',obvpm_settings=str(self.root/'gone.json')))
        a=SimpleNamespace(mode='fast',uhd=False,image_route='provided',fast_route='standard',
                          comfy_root=self.root,online=False,verify=False,image_ready=False,obvpm_settings=None)
        with contextlib.redirect_stdout(io.StringIO()):choice=S.configure(a)
        self.assertEqual(choice['fast_route'],'standard')
        for n in choice['last_inventory']['nodes']:self.assertNotIn('obvpm',n)

    def test_project_inventory_does_not_require_optional_refs_or_stock4(self):
        p=self.plan()
        report=S.inventory(p,dict(image_route='provided'),self.root)
        self.assertNotIn('MiniMaxH3RefModApply',report['nodes'])
        self.assertNotIn('pi_h3_1_5_4step_dwd_adapter_int8_convrot.safetensors',report['models'])
        p['scenes'][0]['refs']=['cast.png']
        report=S.inventory(p,dict(image_route='provided'),self.root)
        self.assertIn('MiniMaxH3RefModApply',report['nodes'])

    def test_pmd_first_context_saves_ref_conditioning(self):
        g=F.pmd_graph(1,dict(prompt='',frames=124,seed=1),'fwb/one','opening.png',['cast'],None,'fwb/chain',self.settings)
        self.assertEqual(g['50']['inputs']['conditioning'],g['9']['inputs']['conditioning'])

    def test_pmd_resume_does_not_reset_completed_provider_state(self):
        p=self.plan('obvpm');p['scenes'][0]['shots']*=2
        (self.root/'opening.png').write_bytes(b'opening')
        context=self.root/'output/previous.mp4';context.write_bytes(b'context')
        state=self.root/'_colour_hold.json';state.write_bytes(b'old-state')
        out=self.root/'resumed';out.mkdir()
        current_folder=self.root/'output/fwb/obvpm/resumed';current_folder.mkdir(parents=True)
        current_state=current_folder/state.name;current_state.write_bytes(b'new-state')
        (out/'submission.json').write_text('{}','utf8')
        records={'fast-0-0':dict(context=str(context),provider_state=[dict(file=str(state),sha=J.sha(state))]),'fast-0-1':{}}
        with patch.object(F,'capabilities',return_value=[]),patch('wb_graph.api',return_value={}),patch('wb_backend.render',side_effect=RuntimeError('after submission')):
            with self.assertRaises(RuntimeError):F.run_pmd(self.root,p,records,('fast',0,1),self.root,out)
        self.assertEqual(current_state.read_bytes(),b'new-state')

    def test_setup_requires_explicit_choices_and_can_rescan(self):
        with contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(ValueError,'First start'):
            S.apply(self.plan())
        self.assertFalse(S.PREFERENCES.exists())
        a=SimpleNamespace(mode='fast',uhd=False,image_route='provided',fast_route='standard',
                          comfy_root=self.root,online=False,verify=False,image_ready=False,obvpm_settings=None)
        with contextlib.redirect_stdout(io.StringIO()):choice=S.configure(a)
        self.assertEqual(S.selected()['image_route'],'provided')
        self.assertEqual(S.apply(self.plan())['image_route'],'provided')
        self.assertNotIn('obvpm_settings',choice)
        self.assertFalse(any('obvpm' in n for n in choice['last_inventory']['nodes']))
        self.assertIn('pi_h3_1_5_2step_dwd_adapter_int8_convrot.safetensors',choice['last_inventory']['models'])
        with contextlib.redirect_stdout(io.StringIO()):S.configure(a)
        self.assertEqual(S.selected()['fast_route'],'standard')

    def test_context_hash_checked_on_resume(self):
        p=self.plan();p['scenes'][0]['shots'][0]['prompt']='Example'
        (self.root/'opening.png').write_bytes(b'input')
        movie=self.root/'movie';movie.write_bytes(b'clip')
        ctx=self.root/'context';ctx.write_bytes(b'latent')
        r=dict(binding=J.binding(self.root,p,('fast',0,0)),file=str(movie),file_sha=J.sha(movie),accepted=True,
               artifacts=[dict(file=str(ctx),sha=J.sha(ctx))])
        st=dict(records={'fast-0-0':r});ctx.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'context artifact'):
            W.checked(self.root,p,st,J.schedule(p))

    def test_doctor_uses_saved_route_and_root_before_verify(self):
        S.save(S.PREFERENCES,dict(image_route='provided',fast_route='obvpm',comfy_root=str(self.root),obvpm_settings=str(self.settings)))
        result=dict(issues=[])
        with patch.object(S,'inventory',return_value=result) as inventory,contextlib.redirect_stdout(io.StringIO()):
            W.main(['doctor','--mode','fast','--verify'])
        plan,choice,root,online,verify=inventory.call_args.args
        self.assertEqual(plan['fast_route'],'obvpm');self.assertEqual(root,self.root);self.assertTrue(verify)
        with patch.object(S,'inventory',return_value=result) as inventory,contextlib.redirect_stdout(io.StringIO()):
            W.main(['doctor','--mode','fast','--fast-route','standard'])
        self.assertEqual(F.route(inventory.call_args.args[0]),'standard')

    def test_gpu_guard_allows_only_exact_codex_helper(self):
        import wb_backend as B
        import psutil
        good='2, C:\\Program Files\\WindowsApps\\OpenAI.Codex_1_x64\\app\\ChatGPT.exe, N/A'
        rows=[(good,True),(good.replace('ChatGPT.exe','OtherChatGPT.exe'),False),
              ('2, C:\\other\\ChatGPT.exe, N/A',False),('2, C:\\models\\worker.exe, 1000',False)]
        address=SimpleNamespace(ip='127.0.0.1',port=8188)
        listener=SimpleNamespace(status='LISTEN',laddr=address,pid=1)
        for row,allowed in rows:
            with self.subTest(row=row),patch.object(B,'requirements',return_value=dict(issues=[])),patch.object(B,'api',return_value=dict(queue_running=[1],queue_pending=[])),patch.object(psutil,'net_connections',return_value=[listener]),patch('subprocess.check_output',return_value='1, backend, 200\n'+row):
                # A busy queue proves the guard was passed; submission never occurs.
                with self.assertRaisesRegex((ValueError,RuntimeError),'busy' if allowed else 'GPU processes'):
                    B.render({},'none',self.root,self.root,{})
        with patch.object(B,'requirements',return_value=dict(issues=[])),patch.object(B,'api',return_value={}),patch.object(psutil,'net_connections',return_value=[]),patch('subprocess.check_output',return_value=good):
            with self.assertRaisesRegex(RuntimeError,'GPU processes'):B.render({},'none',self.root,self.root,{})

if __name__=='__main__':unittest.main()
