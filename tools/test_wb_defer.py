"""CPU-only tests for deferred S2, including CLI recovery with simulated Comfy tickets."""
import contextlib
import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import wb_jobs as jobs
import wb_latent as lat
import workbench as wb
import wb_backend as backend


class CopyRecoveryTests(unittest.TestCase):
    def test_interrupted_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            src=Path(folder)/'server.mp4'
            dst=Path(folder)/'render.mp4'
            src.write_bytes(b'complete')
            def failing_copy(source,target):
                target.write_bytes(b'com')
                raise OSError('Interrupted')
            with patch('wb_backend.shutil.copyfile',side_effect=failing_copy):
                with self.assertRaises(OSError):backend._render_copy(src,dst)
            self.assertFalse(dst.exists())
            backend._render_copy(src,dst)
            self.assertEqual(src.read_bytes(),dst.read_bytes())
            with patch('wb_backend.shutil.copyfile',side_effect=AssertionError):
                backend._render_copy(src,dst)

    def test_old_prefix_only(self):
        with tempfile.TemporaryDirectory() as folder:
            src=Path(folder)/'server.mp4'
            dst=Path(folder)/'render.mp4'
            src.write_bytes(b'complete')
            dst.write_bytes(b'other')
            with self.assertRaises(ValueError):backend._render_copy(src,dst)
            self.assertEqual(dst.read_bytes(),b'other')
            dst.write_bytes(b'comp')
            backend._render_copy(src,dst)
            self.assertEqual(dst.read_bytes(),b'complete')
            self.assertEqual(next(dst.parent.glob('partial-*')).read_bytes(),b'comp')
            dst.write_bytes(b'com')
            Path(str(dst)+'.provenance').mkdir()
            with self.assertRaises(ValueError):backend._render_copy(src,dst)


class ReviewHintTests(unittest.TestCase):
    def test_corrected_preview_asks_for_fresh_eyes(self):
        def told(st,name):
            log=io.StringIO()
            with contextlib.redirect_stdout(log):wb.remind_preview(st,name)
            return log.getvalue()
        changed=dict(retries=[dict(records={'s1-0-0':{},'preview':{},'master':{}})])
        self.assertIn('fresh reviewer',told(changed,'preview'))
        self.assertEqual(told(changed,'master'),'')
        self.assertEqual(told(dict(retries=[dict(records={'s1-0-0':{}})]),'preview'),'')
        self.assertEqual(told({},'preview'),'')


class DeferredTests(unittest.TestCase):
    review=['--by','codex/test','--note','test']

    def setUp(self):
        stack=contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.p=Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root=self.p/'backend'
        for d in ('input','output'):(self.root/d).mkdir(parents=True)
        self.cli_root=['--comfy-root',str(self.root)]
        stack.enter_context(patch('wb_setup.selected',return_value={}))
        self.calls=[]
        self.render=stack.enter_context(patch('wb_jobs.render',side_effect=self.fake_render))
        self.probe=stack.enter_context(patch('wb_jobs.probe'))
        self.final_probe=stack.enter_context(patch('wb_backend.probe'))
        self.concat=stack.enter_context(patch('wb_backend.concat',side_effect=self.fake_concat))
        stack.enter_context(patch('wb_latent.ram_frei_gb',return_value=0))
        stack.enter_context(patch('wb_jobs.release_models'))     # never ask a running ComfyUI
        stack.enter_context(patch('wb_latent.st_lesen',side_effect=self.data))
        self.plan=wb.preset('Test','quality',False,'codex',False)
        self.plan.update(defer_s2_decode=True)
        self.plan['scenes'][0]['shots']=[dict(prompt='Example',frames=n,seed=30+i) for i,n in enumerate((124,175))]
        self.jobs=jobs.schedule(self.plan)
        (self.p/'opening.png').write_bytes(b'image')
        (self.p/'plan.md').write_text('Test')
        wb.save(self.p/'production.json',self.plan)
        records={}
        for j in self.jobs[:3]:
            r=dict(binding=jobs.binding(self.p,self.plan,j),accepted={'by':'codex/test'})
            f=self.p/(jobs.key(j)+'.mp4')
            f.write_bytes(b'preview')
            r.update(file=str(f),file_sha=wb.sha(f))
            if j[0]=='s1':
                slot=self.root/'output'/'s1'/f'clip_{j[2]+1:05}.safetensors'
                slot.parent.mkdir(exist_ok=True)
                slot.write_bytes(b'S1')
                r.update(latent=str(slot),latent_sha=wb.sha(slot))
            records[jobs.key(j)]=r
        wb.save(self.p/'progress.json',dict(records=records))
        self.cli('approve',*self.review)

    def cli(self,cmd,*args):
        wb.main([cmd,str(self.p),*args])

    def told(self,cmd,*args):
        log=io.StringIO()
        with contextlib.redirect_stdout(log):self.cli(cmd,*args)
        return log.getvalue()

    def server(self,running=(),done=()):
        def api(path,payload=None):
            if path=='/queue':return dict(queue_running=[[0,x,{}] for x in running],queue_pending=[])
            return {x:{} for x in done if path=='/history/'+x}
        return patch.object(wb,'api',api)

    def submitted(self,g,node,root,out,mapping):
        self.last=out
        wb.save(out/'graph.json',g)
        wb.save(out/'submission.json',dict(prompt_id=out.name))
        raise TimeoutError('Job may still be running')

    def state(self):
        return wb.load(self.p/'progress.json')

    def data(self,path):
        n=int(Path(path).read_text())
        grid=lambda *s:np.broadcast_to(np.float32(0.5),s)
        return dict(video=grid(1,24,lat.tokens_fuer_bilder(n),68,120),
                    audio=grid(1,32,2,lat.ton_token(n))),{}

    def fake_render(self,g,node,root,out,mapping,latent=False):
        self.calls.append((g,node,out))
        wb.save(out/'graph.json',g)
        wb.save(out/'submission.json',dict(prompt_id=out.name))
        wb.save(out/'history.json',dict(prompt=[0,out.name,g],status=dict(status_str='success')))
        if latent:
            self.assertEqual(node,'lat_r2')
            self.assertFalse(any('Decode' in v['class_type'] or v['class_type']=='SaveVideo' for v in g.values()))
            history=wb.load(out/'history.json')
            history['outputs']={}
            for k in ('lat_ein','lat_r2'):
                v=g[k]['inputs']
                path=root/'output'/f"{v['filename_prefix']}_{v['clip_index']:05}.safetensors"
                path.parent.mkdir(parents=True)
                path.write_text(str(g['40s2']['inputs']['length']))
                subfolder=path.parent.relative_to(root/'output').as_posix()
                history['outputs'][k]={'latents':[dict(filename=path.name,subfolder=subfolder,type='output')]}
            wb.save(out/'history.json',history)
            return path
        self.assertEqual(node,'sv')
        path=out/'render.mp4'
        path.write_bytes(b'video')
        return path

    def fake_concat(self,parts,counts,dest):
        self.assertEqual(counts,[124,119])
        self.assertEqual(len(parts),2)
        self.assertFalse(dest.exists())
        dest.write_bytes(b'concat')
        return dest

    def test_new_films_only(self):
        for extra in ({},dict(stage=1),dict(stage=3)):
            self.assertIs(wb.preset('','quality',False,'codex',False,**extra)['defer_s2_decode'],True)
        for old in (wb.preset('','quality',False,'codex',False,'864x480'),wb.preset('','fast',False,'codex',False)):
            self.assertNotIn('defer_s2_decode',old)
            jobs.schedule(old)
        single=wb.preset('','quality',False,'codex',False)
        self.assertFalse(any(jobs.deferred(single,j) for j in jobs.schedule(single)))
        film=self.p/'new'
        with patch('wb_setup.apply'):wb.main(['init',str(film),'--brief','test'])
        self.assertIs(wb.load(film/'production.json')['defer_s2_decode'],True)
        # A film begun before the default has no field. It goes on with its single S2 videos.
        old=dict(self.plan)
        old.pop('defer_s2_decode')
        self.assertFalse(any(jobs.deferred(old,j) for j in jobs.schedule(old)))

    def test_back_to_single_videos_during_s2(self):
        self.cli('next',*self.cli_root)
        self.assertNotIn('file',self.state()['records']['s2-0-0'])
        single_videos=dict(wb.load(self.p/'production.json'),defer_s2_decode=False)
        before=wb.load(self.p/'production.json')
        wb.save(self.p/'production.json',single_videos)
        with self.assertRaisesRegex(ValueError,'Changed inputs'):self.cli('status')
        wb.save(self.p/'production.json',before)
        self.cli('retry','--job','s2-0-0','--note','single videos needed')
        wb.save(self.p/'production.json',single_videos)
        self.cli('status')
        self.assertFalse([k for k in self.state()['records'] if k.startswith('s2')])
        def single(g,node,root,out,mapping,latent=False):
            self.assertFalse(latent)
            self.assertTrue(any(v['class_type']=='SaveVideo' for v in g.values()))
            raise RuntimeError('single S2 video')
        self.render.side_effect=single
        with self.assertRaisesRegex(RuntimeError,'single S2 video'):self.cli('next',*self.cli_root)

    def test_scope_and_existing_bindings(self):
        p=copy.deepcopy(self.plan)
        for value in (1,None,'true'):
            with self.assertRaisesRegex(ValueError,'defer_s2_decode'):jobs.schedule(dict(p,defer_s2_decode=value))
        with self.assertRaisesRegex(ValueError,'defer_s2_decode'):jobs.schedule(dict(p,s1_format='864x480'))
        with self.assertRaisesRegex(ValueError,'defer_s2_decode'):
            jobs.schedule(dict(wb.preset('','fast',False,'codex',False),defer_s2_decode=True))
        p['scenes'].append(copy.deepcopy(p['scenes'][0]))
        p['scenes'][1]['shots'].pop()
        p['stage']=3
        old=dict(p)
        old.pop('defer_s2_decode')
        self.assertEqual(jobs.schedule(old),jobs.schedule(p))
        for j in jobs.schedule(p):
            default=jobs.binding(self.p,old,j)
            self.assertEqual(default,jobs.binding(self.p,dict(old,defer_s2_decode=False),j))
            self.assertEqual(default!=jobs.binding(self.p,p,j),j in (('s2',0,0),('s2',0,1),('decode',0)))

    def test_damaged_latent_history(self):
        for damage in (None,dict(lat_ein=[]),dict(lat_ein=dict(latents=[None])),dict(lat_ein=dict(latents={'0':1})),{}):
            def broken(g,node,root,out,mapping,latent=False):
                path=self.fake_render(g,node,root,out,mapping,latent)
                history=wb.load(out/'history.json')
                history['outputs']=damage
                wb.save(out/'history.json',history)
                return path
            self.render.side_effect=broken
            with self.subTest(damage),self.assertRaisesRegex(jobs.RenderFailed,'is damaged|Unexpected server output'):
                self.cli('next',*self.cli_root)
            self.assertTrue(self.state()['records']['s2-0-0']['render_failed'])
            self.cli('retry','--job','s2-0-0','--note','Damaged history')

    def test_wrong_latent_destination(self):
        def redirected(g,node,root,out,mapping,latent=False):
            path=self.fake_render(g,node,root,out,mapping,latent)
            history=wb.load(out/'history.json')
            history['outputs']['lat_ein']=history['outputs']['lat_r2']
            wb.save(out/'history.json',history)
            return path
        self.render.side_effect=redirected
        with self.assertRaisesRegex(jobs.RenderFailed,'Unexpected server output for lat_ein'):
            self.cli('next',*self.cli_root)
        self.assertNotIn('accepted',self.state()['records']['s2-0-0'])

    def test_inspectable_artifacts(self):
        self.cli('next',*self.cli_root)
        r=self.state()['records']['s2-0-0']
        self.assertNotIn('file',r)
        self.assertEqual(r['accepted']['by'],'technical')
        self.assertEqual(len(r['artifacts']),6)
        for item in r['artifacts']:
            self.assertEqual(wb.sha(item['file']),item['sha'])
            if item['role'].endswith('_receipt'):
                receipt=wb.load(item['file'])
                self.assertIn(self.state()['records']['s1-0-0']['latent'],receipt['inputs'])
        st=self.state()
        del st['records']['s2-0-0']['latent']
        with self.assertRaisesRegex(ValueError,'Incomplete'):wb.checked(self.p,self.plan,st,self.jobs)
        with self.assertRaisesRegex(ValueError,'Changed inputs'):
            wb.checked(self.p,dict(self.plan,defer_s2_decode=False),self.state(),self.jobs)
        f=next(Path(item['file']) for item in r['artifacts'] if item['role']=='lat_ein')
        f.write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'artifact'):self.cli('next',*self.cli_root)
        self.assertEqual(len(self.calls),1)

    def stale_ticket(self,g,node,root,out,mapping,latent=False):
        result=self.fake_render(g,node,root,out,mapping,latent)
        wb.save(out/'submission.json',dict(prompt_id='another-job'))
        return result

    def test_wrong_ticket(self):
        self.render.side_effect=self.stale_ticket
        with self.assertRaisesRegex(ValueError,'server history'):self.cli('next',*self.cli_root)
        self.assertNotIn('accepted',self.state()['records']['s2-0-0'])

    def test_slots_pin_files_despite_newer_backups(self):
        for i in range(2):
            records=self.state()['records']
            names={'ld_s1':f's1-0-{i}'}
            if i:names['ld2']='s2-0-0'
            for name in names.values():
                f=Path(records[name]['latent'])
                f.with_name('backup_'+f.name).write_bytes(b'wrong')
            self.cli('next',*self.cli_root)
            graph=self.calls[i][0]
            for node,name in names.items():
                filename=graph[node]['inputs']['latent_path']
                self.assertEqual(self.root/'output'/filename,Path(records[name]['latent']))

    def test_bad_grid_blocks_acceptance(self):
        path=self.p/'sample'
        path.write_text('124')
        data,_=self.data(path)
        for field in ('audio','video'):
            with patch('wb_latent.st_lesen',return_value=(dict(data,**{field:np.zeros(1)}),{})):
                with self.assertRaisesRegex(ValueError,field):jobs.check_grid('bad',124)
        data['audio']=np.full_like(data['audio'],np.nan)
        with patch('wb_latent.st_lesen',return_value=(data,{})):
            with self.assertRaisesRegex(ValueError,'audio'):self.cli('next',*self.cli_root)
        self.assertNotIn('accepted',self.state()['records']['s2-0-0'])

    def joint(self):
        def stage(path,tensors,meta):
            f=Path(path)
            f.parent.mkdir(parents=True)
            f.write_bytes(b'joint')
            f.with_name('backup_clip001.safetensors').write_bytes(b'wrong')
        with patch('wb_latent.ram_frei_gb',return_value=60),patch('wb_latent.st_schreiben',side_effect=stage) as write:
            self.cli('next',*self.cli_root)
        return write

    def test_wrong_joint_ticket(self):
        for _ in range(2):self.cli('next',*self.cli_root)
        self.render.side_effect=self.stale_ticket
        with self.assertRaisesRegex(ValueError,'server history'):self.joint()
        self.assertTrue((self.calls[-1][2]/'render.mp4').is_file())
        self.assertNotIn('accepted',self.state()['records']['decode-0'])

    def test_joint_decode_still_checks_media(self):
        for _ in range(2):self.cli('next',*self.cli_root)
        write=self.joint()
        av=write.call_args.args[1]
        self.assertEqual(av['video'].shape,(1,24,lat.tokens_fuer_bilder(243),68,120))
        self.assertEqual(av['audio'].shape,(1,32,2,lat.ton_token(243)))
        self.assertEqual(self.probe.call_args.args[1:],(243,1920,1088))
        graph,_,out=self.calls[-1]
        self.assertEqual(self.root/'output'/graph['ld']['inputs']['latent_path'],Path(write.call_args.args[0]))
        receipt=wb.load(out/'render.mp4.provenance'/'receipt.json')
        self.assertEqual(receipt['settings']['job'],out.name)
        records=self.state()['records']
        for i in range(2):
            r=records[f's2-0-{i}']
            self.assertEqual(receipt['inputs'][r['latent']],r['latent_sha'])
        self.assertEqual(records['decode-0']['accepted']['by'],'technical')
        self.assertEqual(wb.checked(self.p,self.plan,self.state(),self.jobs),('master',))
        for field in ('file','file_sha'):
            st=self.state()
            del st['records']['decode-0'][field]
            with self.assertRaisesRegex(ValueError,'Incomplete deferred decode'):
                wb.checked(self.p,self.plan,st,self.jobs)
        self.cli('retry','--job','s2-0-1','--note','changed S2')
        self.assertIn('s2-0-0',self.state()['records'])
        self.assertNotIn('decode-0',self.state()['records'])

    def fail_twice(self):
        with self.assertRaisesRegex(ValueError,'free RAM'):self.cli('run',*self.cli_root)
        with self.assertRaisesRegex(ValueError,'retry joint'):self.cli('decode-fallback',*self.review)
        self.cli('retry','--job','decode-0','--note','checked')
        with self.assertRaisesRegex(ValueError,'free RAM'):self.cli('next',*self.cli_root)
        with self.assertRaisesRegex(ValueError,'comfy-root'):self.cli('decode-fallback',*self.review)
        with self.assertRaisesRegex(ValueError,'review'):self.cli('decode-fallback',*self.cli_root)

    def test_resume_and_seam_gate(self):
        self.fail_twice()
        self.assertEqual(self.calls[1][0]['ld2']['inputs']['clip_index'],1)
        def interrupted(g,node,root,out,mapping):
            if g['ld']['inputs']['clip_index']==2:raise TimeoutError(out.name)
            return self.fake_render(g,node,root,out,mapping)
        self.render.side_effect=interrupted
        with self.assertRaises(TimeoutError) as err:self.cli('decode-fallback',*self.cli_root,*self.review)
        with self.assertRaisesRegex(ValueError,'decode-fallback'):self.cli('next',*self.cli_root)
        self.render.side_effect=self.fake_render
        self.cli('decode-fallback',*self.cli_root,*self.review)
        self.assertEqual(len(self.calls),4)
        self.assertEqual(self.calls[-1][2].name,str(err.exception))
        for i,(g,node,out) in enumerate(self.calls[2:]):
            self.assertEqual(g['tr']['inputs']['trim_frames'],56 if i else 0)
            self.assertTrue(g['ld']['inputs']['stock_format'])
            self.assertTrue(g['ld']['inputs']['latent_path'].endswith(f'/clip_{i+1:05}.safetensors'))
            receipt=wb.load(out/'render.mp4.provenance'/'receipt.json')
            parent=self.state()['records'][f's2-0-{i}']
            self.assertEqual(receipt['inputs'][parent['latent']],parent['latent_sha'])
            self.assertEqual(receipt['settings']['job'],out.name)
            self.assertEqual(self.probe.call_args_list[i].args[1:],((124,119)[i],1920,1088))
        self.assertEqual(self.final_probe.call_args.args[1:],(243,1920,1088))
        self.assertNotIn('accepted',self.state()['records']['decode-0'])
        with self.assertRaisesRegex(ValueError,'Review'):self.cli('next')
        self.cli('accept','--job','decode-0',*self.review)
        self.assertEqual(wb.checked(self.p,self.plan,self.state(),self.jobs),('master',))

    def test_running_joint_decode_blocks_the_fallback(self):
        for _ in range(2):self.cli('next',*self.cli_root)
        self.render.side_effect=self.submitted
        with self.assertRaises(TimeoutError):self.joint()
        first=self.last
        self.cli('retry','--job','decode-0','--note','checked')
        with self.assertRaises(TimeoutError):self.joint()
        def fallback():self.cli('decode-fallback',*self.cli_root,*self.review)
        for where in ('running','done'):
            with self.server(**{where:[self.last.name]}),self.assertRaisesRegex(ValueError,'still has the joint decode'):fallback()
        with patch.object(wb,'api',side_effect=ConnectionError('refused')),self.assertRaisesRegex(ValueError,'must be running'):fallback()
        with self.server(done=[first.name]),self.assertRaisesRegex(ValueError,'retry joint'):fallback()     # the first one was no failure
        self.assertNotIn('fallback_parts',self.state()['records']['decode-0'])
        self.render.side_effect=self.fake_render
        with self.server():fallback()       # ComfyUI crashed and lost it: that is a failed decode
        self.assertIn('file',self.state()['records']['decode-0'])

    def test_fallback_clip_ticket(self):
        self.fail_twice()
        def fallback(*more):self.cli('decode-fallback',*self.cli_root,*self.review,*more)
        self.render.side_effect=self.submitted
        with self.assertRaises(TimeoutError):fallback()
        first=self.last
        for more in ((),('--retry-clip',)):     # a live job is waited for, whatever was asked
            with self.server(running=[first.name]),self.assertRaises(TimeoutError):fallback(*more)
            self.assertEqual(self.last,first)
        sent=self.render.call_count
        with self.server(),self.assertRaisesRegex(ValueError,'no longer has.*--retry-clip'):fallback()
        self.assertEqual(self.render.call_count,sent)
        self.assertIn('no longer has',self.told('status'))
        def unconfirmed(g,node,root,out,mapping):
            self.last=out
            wb.save(out/'graph.json',g)
            raise ConnectionError('Lost response')
        self.render.side_effect=unconfirmed
        with self.server(),self.assertRaises(ConnectionError):fallback('--retry-clip')
        self.assertNotEqual(self.last,first)
        self.render.side_effect=self.fake_render
        with self.assertRaisesRegex(ValueError,'no submission.json.*queue and history'):fallback()
        self.assertIn('no submission.json',self.told('status'))
        fallback('--retry-clip')
        self.assertEqual(len(self.calls),4)
        self.cli('accept','--job','decode-0',*self.review)

    def test_joint_input_changed_while_it_ran(self):
        for _ in range(2):self.cli('next',*self.cli_root)
        self.render.side_effect=self.submitted
        with self.assertRaises(TimeoutError):self.joint()
        staged=self.root/'output'/wb.load(self.last/'graph.json')['ld']['inputs']['latent_path']
        content=staged.read_bytes()
        first=self.last
        self.render.side_effect=self.fake_render
        staged.write_bytes(b'swapped')
        with self.server(done=[first.name]),self.assertRaisesRegex(ValueError,'Changed joint decode input'):self.cli('next',*self.cli_root)
        self.assertNotIn('file',self.state()['records']['decode-0'])
        staged.write_bytes(content)     # nobody knows which of the two was decoded
        for command in ('next','run','decode-fallback'):
            with self.assertRaisesRegex(ValueError,'Changed joint decode input.*use retry'):
                self.cli(command,*self.cli_root,*self.review)
        self.assertIn('use retry',self.told('status'))
        self.cli('retry','--job','decode-0','--note','checked')
        self.joint()
        self.assertNotEqual(self.calls[-1][2],first)
        self.assertIn('accepted',self.state()['records']['decode-0'])

    def test_foreign_fallback_history(self):
        self.fail_twice()
        def foreign(g,node,root,out,mapping):
            result=self.stale_ticket(g,node,root,out,mapping)
            h=wb.load(out/'history.json')
            h['prompt'][1]='another-job'
            h['prompt'][2]['ld']['inputs']['latent_path']='wrong.safetensors'
            wb.save(out/'history.json',h)
            return result
        self.render.side_effect=foreign
        with self.assertRaisesRegex(ValueError,'server history'):
            self.cli('decode-fallback',*self.cli_root,*self.review)
        self.concat.assert_not_called()
        self.assertNotIn('file',self.state()['records']['decode-0']['fallback_parts'][0])

    def test_fallback_order_and_receipt(self):
        self.fail_twice()
        self.cli('decode-fallback',*self.cli_root,*self.review)
        for change in ('order','parent','receipt','file'):
            st=self.state()
            parts=st['records']['decode-0']['fallback_parts']
            if change=='order':parts.reverse()
            if change=='parent':parts[0]['parent_sha']=parts[1]['parent_sha']
            if change=='receipt':parts[0]['receipt_sha']=parts[1]['receipt_sha']
            if change=='file':del parts[0]['file']
            with self.assertRaisesRegex(ValueError,'fallback'):wb.checked(self.p,self.plan,st,self.jobs)
        st=self.state()
        parts=st['records']['decode-0']['fallback_parts']
        for field in ('file','sha','receipt_sha'):parts[0][field]=parts[1][field]
        with self.assertRaisesRegex(ValueError,'receipt does not match'):wb.checked(self.p,self.plan,st,self.jobs)

    def test_parent_mismatch(self):
        self.fail_twice()
        st=self.state()
        st['retries'][0]['records']['decode-0']['parents'].reverse()
        wb.save(self.p/'progress.json',st)
        with self.assertRaisesRegex(ValueError,'retry joint'):self.cli('decode-fallback',*self.cli_root,*self.review)
        self.assertEqual(len(self.calls),2)

    def test_failed_ticket_and_interrupted_concat(self):
        self.fail_twice()
        def resume(*more):self.cli('decode-fallback',*self.cli_root,*self.review,*more)
        self.render.side_effect=jobs.RenderFailed('simulated error')
        with self.assertRaises(jobs.RenderFailed):resume()
        failed=self.render.call_args.args[3]
        self.render.side_effect=self.fake_render
        sent=self.render.call_count
        for command in (resume,lambda:self.cli('run',*self.cli_root),lambda:self.cli('next',*self.cli_root)):
            with self.assertRaisesRegex(ValueError,'clip 1: simulated error.*--retry-clip'):command()
        self.assertIn('--retry-clip',self.told('status'))
        self.assertEqual(self.render.call_count,sent)       # nothing goes to the card before someone looked
        def partial(parts,counts,dest):
            dest.write_bytes(b'partial')
            raise RuntimeError('interrupted')
        self.concat.side_effect=partial
        with self.assertRaisesRegex(RuntimeError,'interrupted'):resume('--retry-clip')
        part=self.state()['records']['decode-0']['fallback_parts'][0]
        self.assertEqual(part['failed'],[dict(id=failed.name,failure='simulated error',render_failed=True,by='codex/test',note='test')])
        self.assertNotIn('failure',part)
        self.assertNotEqual(failed,self.calls[2][2])
        self.concat.side_effect=self.fake_concat
        resume()
        self.assertEqual(len(self.calls),4)
        self.assertNotEqual(self.concat.call_args.args[-1].name,'seams.mp4')
        (self.calls[2][2]/'render.mp4').write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'Changed fallback'):self.cli('accept','--job','decode-0',*self.review)


if __name__=='__main__':unittest.main()
