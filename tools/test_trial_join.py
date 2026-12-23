"""The eight-second trial shares its picture decode, never its decoded audio."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import wb_jobs as jobs
import wb_latent as latent
import workbench as wb
from test_wb_review import latents_only


def trial(fmt='960x544'):
    plan=wb.preset('trial','quality',False,'codex',False,fmt,1)
    plan['trial_join']=True
    plan['scenes'][0]['shots']=[dict(prompt='test',frames=124,seed=i) for i in range(2)]
    return plan


class TrialJoin(unittest.TestCase):
    def setUp(self):
        stack=contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.root=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.out=self.root/'decode'
        self.out.mkdir()
        self.records={f's1-0-{i}':dict(file=f'{i}.mp4',latent=f'{i}.safetensors') for i in range(2)}
        self.render=stack.enter_context(patch.object(jobs,'render',return_value=self.out/'render.mp4'))
        self.probe=stack.enter_context(patch.object(jobs,'probe'))
        self.ram=stack.enter_context(patch.object(latent,'ram_frei_gb',return_value=32))
        stack.enter_context(patch('shutil.disk_usage')).return_value.free=10**10

    def test_trial_only(self):
        plan=trial()
        expected=[('s1',0,0),('s1',0,1),('s1decode',0),('preview',)]
        self.assertEqual(jobs.schedule(plan),expected)
        plan['stage']=2
        self.assertEqual(jobs.schedule(plan),expected+[('s2',0,0),('s2',0,1),('decode',0),('master',)])
        self.assertRaises(ValueError,jobs.schedule,dict(plan,trial_join='false'))
        self.assertRaises(ValueError,jobs.schedule,dict(plan,scenes=plan['scenes']*2))
        self.assertRaises(ValueError,jobs.schedule,dict(plan,mode='fast'))
        plan['scenes'][0]['shots'][1]['frames']=141
        self.assertRaises(ValueError,jobs.schedule,plan)
        del plan['trial_join']
        self.assertNotIn(('s1decode',0),jobs.schedule(plan))

    def decode(self,plan):
        return jobs.run_job(self.root,plan,self.records,('s1decode',0),self.root,self.out)

    def test_layout_and_context_removal(self):
        for fmt,(size,_) in jobs.S1_FORMATS.items():
            w,h=size
            with self.subTest(fmt=fmt):
                for i,rec in enumerate(self.records.values()):
                    path=self.root/f'{fmt}-{i}.safetensors'
                    rec['latent']=str(path)
                    video=np.full((1,24,37,h//16,w//16),i,np.float16)
                    if i:video[:,:,:17]=-1
                    latent.st_schreiben(str(path),dict(video=video,audio=np.zeros((1,32,2,207))),{})
                self.decode(trial(fmt))
                graph=self.render.call_args.args[0]
                slot=graph['ld']['inputs']
                self.assertEqual(slot['clip_index'],1)
                data,_=latent.st_lesen(self.root/'output'/slot['latent_path']/'clip_00001.safetensors')
                self.assertEqual(data['video'].shape,(1,24,57,h//16,w//16))
                self.assertTrue(np.all(data['video'][:,:,:37]==0))
                self.assertTrue(np.all(data['video'][:,:,37:]==1))
                self.assertEqual(data['audio'].shape,(1,32,2,320))
                self.assertEqual(self.probe.call_args.args[1:],(192,w,h))

    def test_ram_guard_and_resume(self):
        self.ram.return_value=6
        with self.assertRaisesRegex(ValueError,'free RAM'):self.decode(trial())
        self.render.assert_not_called()
        wb.save(self.out/'submission.json',{'prompt_id':'existing'})
        self.decode(trial())
        self.render.assert_called_once()

    def test_original_sound_and_joint_picture(self):
        self.records['s1decode-0']=dict(file='joint.mp4')
        with patch.object(jobs,'concat',side_effect=lambda files,counts,dest,**kw:dest) as concat, patch.object(jobs,'mux') as mux:
            result,_=jobs.run_job(self.root,trial(),self.records,('preview',),self.root,self.out)
        audio,picture=concat.call_args_list
        self.assertEqual(audio.args[:2],([Path('0.mp4'),Path('1.mp4')],[124,68]))
        self.assertEqual(picture.args[:2],([Path('joint.mp4')],[192]))
        self.assertEqual(picture.kwargs,dict(audio=False,credit=True))
        mux.assert_called_once_with(picture.args[2],audio.args[2],result)

    def test_trial_voice_matches_the_accepted_take(self):
        plan=trial()
        plan['scenes'][0]['shots'][1]['voices']=['voice.wav']
        source=self.root/'first.mp4'
        sample=self.root/'voice.wav'
        source.write_bytes(b'original')
        sample.write_bytes(b'voice')
        first=self.records['s1-0-0']
        first.update(file=str(source.resolve()),file_sha=jobs.sha(source))
        with self.assertRaisesRegex(ValueError,'voice.wav'):jobs.trial_voice_gate(self.root,plan,self.records)
        jobs.post(sample,[source.resolve()],{})
        jobs.trial_voice_gate(self.root,plan,self.records)
        first['file_sha']='retake'
        with self.assertRaisesRegex(ValueError,'voice.wav'):jobs.trial_voice_gate(self.root,plan,self.records)
        first['file_sha']=jobs.sha(source)
        sample.write_bytes(b'another voice')
        with self.assertRaisesRegex(ValueError,'voice.wav'):jobs.trial_voice_gate(self.root,plan,self.records)

    def test_review_binding_upgrade_and_retry(self):
        p=self.root/'project'
        review=['--by','codex/test','--note','synthetic']
        def cli(cmd,*args):
            with contextlib.redirect_stdout(io.StringIO()):
                wb.main([cmd,str(p),*args])
        def fake(project,plan,records,job,root,out):
            f=out/'stub'
            f.write_bytes(jobs.key(job).encode())
            if jobs.deferred(plan,job):return latents_only(records,job,out,f)
            return f,f if job[0] in ('s1','s2') else None
        with patch('wb_setup.apply'),patch('wb_setup.selected',return_value={}),patch.object(wb,'run_job',fake):
            cli('init','--brief','trial')
            wb.save(p/'production.json',trial())
            (p/'opening.png').write_bytes(b'test')
            (p/'plan.md').write_text('Synthetic')
            for name in ('input','output'):(p/name).mkdir()
            cli('approve',*review)
            for i in range(2):
                cli('next','--comfy-root',str(p),*review)
                cli('accept','--job',f's1-0-{i}',*review)
            cli('run','--comfy-root',str(p))
            state=wb.load(p/'progress.json')
            decode=state['records']['s1decode-0']
            self.assertEqual(decode['accepted']['by'],'technical')
            self.assertNotIn('accepted',state['records']['preview'])
            with self.assertRaisesRegex(ValueError,'reviewed and accepted'):cli('quick-hd')
            decode['parents'].reverse()
            with self.assertRaisesRegex(ValueError,'Changed latents of the clips'):
                wb.checked(p,trial(),state,jobs.schedule(trial()))
            with patch.object(wb.wb_quick_hd,'export',return_value={'file':'stub.mp4'}):
                cli('accept','--job','preview',*review)
            cli('stage','--to','2')
            cli('run','--comfy-root',str(p))
            cli('accept','--job','master',*review)
            cli('retry','--job','s1decode-0','--note','test')
            self.assertEqual(list(wb.load(p/'progress.json')['records']),['s1-0-0','s1-0-1'])
            cli('run','--comfy-root',str(p))
            cli('retry','--job','s1-0-1','--note','test')
            self.assertEqual(list(wb.load(p/'progress.json')['records']),['s1-0-0'])
