"""Fast identity, optional provider and first-start regression checks (CPU only)."""
import contextlib
import copy
import io
import json
from pathlib import Path
import subprocess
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
        p=W.preset('Test','pi-h3',False,'codex',False)
        if route=='obvpm':p.update(fast_route=route,obvpm_settings=str(self.settings))
        return p

    def parent_record(self,count):
        folder=self.root/'output/accepted';folder.mkdir(exist_ok=True)
        lineage=[]
        for i in range(1,count+1):
            for suffix in ('.mp4','.mctx.safetensors','.cond.safetensors'):
                f=folder/f'clip{i:03}_00001{suffix}';f.write_bytes(f.name.encode())
                lineage.append(dict(file=str(f),sha=J.sha(f)))
        state=self.root/'accepted_snapshot';state.mkdir(exist_ok=True)
        states=[]
        for name in F.STATE_FILES:
            f=state/name;f.write_bytes(('accepted '+name).encode())
            states.append(dict(file=str(f),sha=J.sha(f)))
        return dict(context=str(folder/f'clip{count:03}_00001.mp4'),
                    provider_lineage=lineage,artifacts=lineage+states,provider_state=states)

    def branch(self,name,parent,number,fresh=True):
        folder=self.root/'output'/name;folder.mkdir(parents=True,exist_ok=True)
        result=F.pmd_branch(self.root,self.root,folder,parent,number,fresh)
        return folder,result

    def test_pmd_third_clip_branch_has_all_ancestors_and_isolated_state(self):
        parent=self.parent_record(2)
        a,(loaded,lineage,checked)=self.branch('rejected',parent,3)
        self.assertEqual(Path(loaded).parent,Path('rejected'))
        self.assertEqual(len(lineage),6)
        self.assertEqual({Path(v['file']).parent for v in lineage},{a})
        (a/'_colour_hold.json').write_bytes(b'rejected take changed the state')
        b,unused=self.branch('retry',parent,3)
        for item in parent['provider_state']:
            self.assertEqual(J.sha(Path(item['file'])),item['sha'])
            self.assertEqual(J.sha(b/Path(item['file']).name),item['sha'])
        self.assertEqual({f.name for f in b.glob('clip*.mp4')},
                         {'clip001_00001.mp4','clip002_00001.mp4'})

    def test_pmd_legacy_multiclip_parent_fails_closed(self):
        parent=self.parent_record(2);parent.pop('provider_lineage')
        with self.assertRaisesRegex(ValueError,'lacks saved lineage'):
            self.branch('legacy',parent,3)

    def test_pmd_waits_for_new_branch_in_provider_file_list(self):
        clip='new/parent.mp4'
        info={'H3LoadMCtx (obvpm)':{'input':{'required':{'clip':[[clip]]}}}}
        with patch('wb_graph.api',side_effect=[{},info]),patch('time.sleep') as sleep:
            F.wait_for_context(clip)
        sleep.assert_called_once_with(.25)
        with patch('wb_graph.api',return_value={}),patch('time.monotonic',side_effect=[0,5]):
            with self.assertRaisesRegex(ValueError,'no render submitted'):F.wait_for_context(clip)

    def test_pmd_changed_ancestor_or_state_fails_closed(self):
        for field in ('provider_lineage','provider_state'):
            with self.subTest(field=field):
                parent=self.parent_record(2)
                Path(parent[field][0]['file']).write_bytes(b'changed after acceptance')
                with self.assertRaisesRegex(ValueError,'Changed'):
                    self.branch('changed_'+field,parent,3)

    def test_pmd_incomplete_ancestor_triplet_is_rejected(self):
        parent=self.parent_record(2);parent['provider_lineage'].pop()
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            self.branch('missing',parent,3)

    def test_pmd_captures_state_beside_loaded_branch_copy(self):
        parent=self.parent_record(1)
        p=self.plan('obvpm');p['scenes'][0]['shots']*=2
        out=self.root/'new';out.mkdir()
        records={'fast-0-0':parent,'fast-0-1':{}}
        def render(graph,node,root,folder,mapping):
            home=(root/'output'/graph['30']['inputs']['clip']).parent
            self.assertEqual(home,root/'output/fwb/obvpm/new')
            for name in F.STATE_FILES:(home/name).write_bytes(('new '+name).encode())
            for suffix in ('.mp4','.mctx.safetensors','.cond.safetensors'):
                (home/('clip002_00001'+suffix)).write_bytes(b'new context')
            raw=folder/'render.mp4';raw.write_bytes(b'raw');return raw
        def ff(*args):Path(args[-1]).write_bytes(b'finished')
        with patch.object(F,'capabilities',return_value=[]),patch.object(F,'wait_for_context'),patch('wb_graph.api',return_value={}),patch('wb_backend.render',side_effect=render),patch('wb_backend.probe'),patch('wb_backend.ff',side_effect=ff):
            F.run_pmd(self.root,p,records,('fast',0,1),self.root,out)
        current=records['fast-0-1']
        self.assertEqual(len(current['provider_lineage']),6)
        self.assertEqual(len(current['provider_state']),2)
        for item in current['provider_state']:
            self.assertEqual(Path(item['file']).read_bytes(),('new '+Path(item['file']).name).encode())
        for item in parent['provider_state']:
            self.assertEqual(J.sha(Path(item['file'])),item['sha'])

    def test_pmd_pending_branch_missing_state_is_rejected(self):
        parent=self.parent_record(2)
        with self.assertRaisesRegex(ValueError,'lost its drift state'):
            self.branch('pending_without_state',parent,3,fresh=False)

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
        a=SimpleNamespace(mode='pi-h3',uhd=False,image_route='provided',fast_route='standard',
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
        parent=self.parent_record(1)
        state=Path(parent['provider_state'][0]['file'])
        out=self.root/'resumed';out.mkdir()
        current_folder=self.root/'output/fwb/obvpm/resumed';current_folder.mkdir(parents=True)
        current_state=current_folder/state.name;current_state.write_bytes(b'new-state')
        (current_folder/F.STATE_FILES[1]).write_bytes(b'advanced second state')
        (out/'submission.json').write_text('{}','utf8')
        records={'fast-0-0':parent,'fast-0-1':{}}
        with patch.object(F,'capabilities',return_value=[]),patch.object(F,'wait_for_context'),patch('wb_graph.api',return_value={}),patch('wb_backend.render',side_effect=RuntimeError('after submission')):
            with self.assertRaises(RuntimeError):F.run_pmd(self.root,p,records,('fast',0,1),self.root,out)
        self.assertEqual(current_state.read_bytes(),b'new-state')

    def test_setup_requires_explicit_choices_and_can_rescan(self):
        with contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(ValueError,'First start'):
            S.apply(self.plan())
        self.assertFalse(S.PREFERENCES.exists())
        a=SimpleNamespace(mode='pi-h3',uhd=False,image_route='provided',fast_route='standard',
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
            W.main(['doctor','--mode','pi-h3','--verify'])
        plan,choice,root,online,verify=inventory.call_args.args
        self.assertEqual(plan['fast_route'],'obvpm');self.assertEqual(root,self.root);self.assertTrue(verify)
        with patch.object(S,'inventory',return_value=result) as inventory,contextlib.redirect_stdout(io.StringIO()):
            W.main(['doctor','--mode','pi-h3','--fast-route','standard'])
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

    def test_only_the_named_llm_server_may_stay_loaded(self):
        import wb_backend as B
        import psutil
        listener=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(ip='127.0.0.1',port=8188),pid=1)
        def outcome(*rows):
            with patch.object(B,'requirements',return_value=dict(issues=[])),patch.object(B,'api',return_value=dict(queue_running=[1],queue_pending=[])),\
                 patch.object(psutil,'net_connections',return_value=[listener]),patch('subprocess.check_output',return_value='\n'.join(('1, backend, 200',)+rows)):
                with self.assertRaises((ValueError,RuntimeError)) as caught:B.render({},'none',self.root,self.root,{})
            return str(caught.exception)
        def setup(name,*more):
            with contextlib.redirect_stdout(io.StringIO()):W.main(['setup','--image-route','provided','--llm-server',name,*more])
        server='2, C:\\my, tools\\llama-server.exe, [N/A]'
        refused=outcome(server)
        self.assertIn('2, llama-server.exe, [N/A]',refused);self.assertIn('docs/LOCAL_LLM.md',refused)
        setup('C:\\my, tools\\LLAMA-Server.exe')          # a path is fine, the name counts
        self.assertIn('busy',outcome(server))                 # past the guard, stopped by the busy queue
        for other in ('3, C:\\other\\worker.exe, 1000','3, C:\\llama-server.exe\\other.exe, 1000','3, [Insufficient Permissions], [N/A]'):
            with self.subTest(other=other):
                self.assertIn('GPU processes',outcome(other));self.assertNotIn('2, llama',outcome(server,other))
        setup('ollama')
        self.assertIn('busy',outcome('2, /usr/local/bin/ollama, 9000 MiB'));self.assertIn('GPU processes',outcome(server))
        with self.assertRaisesRegex(ValueError,'every Python program'):setup('python.exe')
        for unnamed in ('[N/A]','[Insufficient Permissions]'):
            with self.assertRaisesRegex(ValueError,'is no name'):setup(unnamed)
        self.assertEqual(S.selected()['llm_server'],'ollama')
        # A program without a name never passes, whatever is saved.
        W.save(S.PREFERENCES,dict(S.selected(),llm_server='A]'));self.assertIn('GPU processes',outcome('2, [N/A], [N/A]'))
        # "It unloads itself" belongs to the program it was said with.
        for said,kept in ((('ollama','--llm-sleeps'),True),(('llama-server.exe',),False),(('','--llm-sleeps'),False)):
            setup(*said);self.assertIs(S.selected()['llm_sleeps'],kept)
        with self.assertRaisesRegex(ValueError,'goes together'),contextlib.redirect_stdout(io.StringIO()):W.main(['setup','--image-route','provided','--llm-sleeps'])
        self.assertIn('GPU processes',outcome('2, /usr/local/bin/ollama, 9000 MiB'))
        with patch('subprocess.check_output') as smi:
            for rows,half in (('12000, 24000\n',True),('3319, 24564\n',False),('30000, 32000\n2000, 24000\n',False),
                              ('[N/A], [N/A]\n',True),('[N/A], [N/A]\n2000, 24000\n',False),('2000, 24000\n[N/A], 24000\n',False)):
                with self.subTest(rows=rows):smi.return_value=rows;self.assertIs(B.half_free(),half)
            smi.side_effect=subprocess.TimeoutExpired('nvidia-smi',60);self.assertIs(B.half_free(),True)

if __name__=='__main__':unittest.main()
