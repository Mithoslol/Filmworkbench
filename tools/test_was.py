"""CPU-only tests for scene-level WAS selection in the regular Quality workflow."""
import contextlib
import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import wb_graph as graph
import wb_jobs as jobs
import wb_recipe
import wb_review as review
import wb_setup
import wb_was as was
import workbench as wb


class SceneAdapterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / 'film'
        for folder in ('input', 'output', 'models/loras', 'film'):
            (self.root / folder).mkdir(parents=True)
        self.adapter = self.root / 'models/loras' / was.FILE
        self.adapter.write_bytes(b'was')
        self.info = {was.LOADER: {'input': {'required': {
            'model': ['MODEL'], 'strength_model': ['FLOAT'], 'lora_name': [[was.FILE]]}}}}
        self.plan = wb.preset('Test', 'quality', False, 'codex', False)
        scene = self.plan['scenes'][0]
        scene['shots'] = [dict(prompt='Move.', frames=226, seed=k) for k in (21, 22, 23)]
        self.plan['scenes'].append(copy.deepcopy(scene))
        scene['s1_adapter'] = was.CHOICE
        (self.project / scene['image']).write_bytes(b'opening')
        for mocked in (patch.object(was, 'SIZE', 3), patch.object(was, 'SHA256', wb.sha(self.adapter)),
                       patch.object(wb_setup, 'PREFERENCES', self.root / 'unused.json')):
            mocked.start()
            self.addCleanup(mocked.stop)

    def test_pinned_file_and_live_loader(self):
        local = was.inventory(self.root, None)
        self.assertTrue(local['verified'])
        self.assertFalse(local['ready'])
        self.assertFalse(was.inventory(self.root, {})['ready'])
        self.assertTrue(was.inventory(self.root, self.info)['ready'])
        fields = self.info[was.LOADER]['input']['required']
        fields['lora_name'] = ['COMBO', {'options': [dict(key=was.FILE)]}]
        self.assertTrue(was.inventory(self.root, self.info)['ready'])
        fields['lora_name'] = [['other.safetensors']]
        self.assertFalse(was.inventory(self.root, self.info)['ready'])
        self.adapter.write_bytes(b'bad')
        self.assertFalse(was.inventory(self.root, self.info)['verified'])
        self.adapter.unlink()
        self.assertFalse(was.inventory(self.root, self.info)['verified'])

    def test_optional_in_setup_and_enforced_for_selected_graph(self):
        self.adapter.unlink()
        report = wb_setup.inventory(dict(mode='quality'), dict(image_route='provided'), self.root)
        self.assertFalse(report['optional_was']['ready'])
        self.assertNotIn(was.FILE, report['models'])
        self.assertFalse(any(was.FILE in issue for issue in report['issues']))
        graphs = [copy.deepcopy(graph.GRAPHS[k]) for k in ('s11', 's12', 's21', 's22', 'decode')]
        was.preflight(self.plan, graphs)
        self.assertEqual([i for i, g in enumerate(graphs) if 'testlora' in g], [0, 1])
        with self.assertRaisesRegex(ValueError, 'WAS'):
            graph.requirements(graphs, self.info, self.root)

    def test_bad_scope_is_rejected(self):
        for update in (dict(s1_adapter=was.CHOICE), dict(mode='fast'), dict(s1_format='864x480'),
                       dict(trial_join=True), dict(models={was.HYBRID: 'other.safetensors'}),
                       dict(models={was.FILE: 'other.safetensors'})):
            with self.subTest(update=update), self.assertRaises(ValueError):
                jobs.schedule(dict(self.plan, **update))
        scene = self.plan['scenes'][0]
        for choice in (True, 1.0, None, 'auto', 'was-0.5', {}):
            scene['s1_adapter'] = choice
            with self.assertRaisesRegex(ValueError, 's1_adapter'):
                jobs.schedule(self.plan)
        del scene['s1_adapter']
        scene['shots'][1]['s1_adapter'] = was.CHOICE
        with self.assertRaisesRegex(ValueError, 's1_adapter'):
            jobs.schedule(self.plan)

    def test_original_loader_order_and_templates(self):
        for key, n, target in [('s11', 1, '5'), ('s12', 2, '5t')]:
            g = copy.deepcopy(graph.GRAPHS[key])
            g[target]['inputs']['model'] = ['unrelated', 0]
            with self.assertRaises(ValueError):
                was.inject(g, n)
            self.assertNotIn('testlora', graph.GRAPHS[key])
        with self.assertRaises(ValueError):
            was.inject(copy.deepcopy(graph.GRAPHS['s21']), 1)

    def test_real_job_builder_both_stages_and_mixed_scenes(self):
        records = {}
        self.plan['defer_s2_decode'] = False    # test_wb_defer covers the latent-only S2 of new films
        def render(g, node, root, out, mapping):
            return out / 'render.mp4'
        with patch.object(jobs, 'render', side_effect=render) as sink, patch.object(jobs, 'probe'):
            for stage in ('s1', 's2'):
                for c in range(2):
                    for i in range(3):
                        job = (stage, c, i)
                        name = jobs.key(job)
                        out = self.project / name
                        _, latent = jobs.run_job(self.project, self.plan, records, job, self.root, out)
                        records[name] = dict(latent=str(latent))
                        g = sink.call_args[0][0]
                        enabled = stage == 's1' and c == 0
                        self.assertEqual('testlora' in g, enabled)
                        info = jobs.binding(self.project, self.plan, job)
                        self.assertEqual('s1_adapter' in info, enabled)
                        if enabled:
                            self.assertEqual(info['s1_adapter']['sha256'], was.SHA256)
                            self.assertEqual(g['testlora'], dict(class_type=was.LOADER, inputs=dict(
                                model=['1', 0], lora_name=was.FILE, strength_model=1.0)))
                            self.assertEqual(g['5t' if i else '5']['inputs']['model'], ['testlora', 0])
                            if i:
                                self.assertEqual(g['ld1']['inputs']['clip_index'], i)
                                self.assertEqual(g['ks_g1']['inputs']['clip_index'], 1)
        self.assertNotIn('testlora', graph.GRAPHS['s11'])

    def test_fast_uses_the_same_adapter_before_dmad(self):
        plan = dict(copy.deepcopy(self.plan), **wb_recipe.plan_fields())
        records = {}
        def save(g, root, out, *rest):
            path = root / 'output' / out.name[:-2] / f'clip_{int(out.name[-1]) + 1:05}.safetensors'
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b'latent')
            return path, path
        with patch.object(jobs, 'save_latents', side_effect=save) as sink:
            for c in range(2):
                for i in range(3):
                    job = ('s1', c, i)
                    records[jobs.key(job)] = {}
                    _, latent = jobs.run_job(self.project, plan, records, job, self.root, self.project / jobs.key(job))
                    records[jobs.key(job)] = dict(latent=str(latent))
                    g = sink.call_args[0][0]
                    self.assertEqual('testlora' in g, c == 0)
                    if c == 0:
                        lora, shift = ('5t', '7t') if i else ('5', '7')
                        self.assertEqual(g['testlora']['inputs']['model'], ['1', 0])
                        self.assertEqual(g[lora]['inputs']['model'], ['testlora', 0])
                        self.assertIn('DMAD', g[lora]['inputs']['lora_name'].upper())
                        self.assertEqual(g['shift']['inputs']['model'], [lora, 0])
                        self.assertEqual(g[shift]['inputs']['model'], ['shift', 0])
                        self.assertEqual(jobs.binding(self.project, plan, job)['s1_adapter']['sha256'], was.SHA256)
        graphs = wb_recipe.convert([copy.deepcopy(graph.GRAPHS[k]) for k in ('s11', 's12', 'decode')])
        was.preflight(plan, graphs)
        self.assertEqual([i for i, g in enumerate(graphs) if 'testlora' in g], [0, 1])

    def test_old_layout_and_binding_do_not_change(self):
        del self.plan['scenes'][0]['s1_adapter']
        self.assertEqual(review.layout(self.plan, False), [3, 3])
        self.assertEqual(review.layout(self.plan, True), [[None] * 3, [None] * 3])
        self.assertNotIn('s1_adapter', jobs.binding(self.project, self.plan, ('s1', 0, 0)))
        self.assertEqual(jobs.schedule(self.plan)[1], ('s1', 0, 1))

    def cmd(self, command, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            wb.main([command, str(self.project), *args])
        return buf.getvalue()

    def approve(self):
        (self.project / 'plan.md').write_text('Action', encoding='utf8')
        wb.save(self.project / 'production.json', self.plan)
        wb.save(self.project / 'progress.json', dict(records={}, review_version=1))
        self.cmd('approve', '--by', 'codex/plan', '--note', 'Action reviewed')

    def test_no_phantom_record_on_missing_adapter(self):
        self.approve()
        self.adapter.unlink()
        with patch.object(wb, 'api', return_value=self.info), patch.object(wb, 'run_job') as render:
            with self.assertRaisesRegex(ValueError, 'WAS'):
                self.cmd('next', '--comfy-root', str(self.root), '--by', 'codex/in', '--note', 'checked')
            render.assert_not_called()
        self.assertEqual(wb.load(self.project / 'progress.json')['records'], {})

    def test_replan_can_select_was_for_an_unstarted_scene(self):
        del self.plan['scenes'][0]['s1_adapter']
        self.approve()
        path = self.project / 'production.json'
        plan = wb.load(path)
        first = jobs.binding(self.project, plan, ('s1', 0, 0))
        plan['scenes'][1]['s1_adapter'] = was.CHOICE
        wb.save(path, plan)
        with self.assertRaisesRegex(ValueError, 'replan'):
            self.cmd('status')
        self.cmd('replan', '--note', 'An independent scene with free choreography')
        self.assertIn('s1-1-* Hybrid + WAS', self.cmd('status'))
        self.assertEqual(first, jobs.binding(self.project, plan, ('s1', 0, 0)))

    def test_doctor_checks_only_the_selected_starts_and_continuations(self):
        self.plan['scenes'][0]['shots'] = self.plan['scenes'][0]['shots'][:1]
        self.approve()
        with patch.object(wb, 'api', return_value=self.info), patch.object(
                wb, 'requirements', return_value=dict(issues=[])) as check:
            report = self.cmd('check', '--comfy-root', str(self.root), '--online')
        self.assertIn('"ready": true', report)
        self.assertIn('"was_scenes"', report)
        inputs = check.call_args[0][0]
        self.assertEqual(len([g for g in inputs if 'testlora' in g]), 1)
        self.assertTrue(any('5' in g and 'testlora' in g for g in inputs))
        self.assertTrue(any('5t' in g and 'testlora' not in g for g in inputs))

    def test_continuation_cannot_change_adapter_without_full_scene_retry(self):
        self.approve()
        self.assertIn('Hybrid + WAS', self.cmd('status'))
        path = self.project / 'production.json'
        progress = self.project / 'progress.json'
        plan = wb.load(path)
        st = wb.load(progress)
        first = ('s1', 0, 0)
        st['records']['s1-0-0'] = dict(id='test', accepted=dict(by='codex/review'),
                                       binding=jobs.binding(self.project, plan, first))
        wb.save(progress, st)
        del plan['scenes'][0]['s1_adapter']
        wb.save(path, plan)
        with self.assertRaisesRegex(ValueError, 'replan'):
            self.cmd('status')
        with self.assertRaisesRegex(ValueError, 's1-0-0'):
            self.cmd('replan', '--note', 'New choreography')
        self.cmd('retry', '--job', 's1-0-0', '--full-retry', '--note', 'Restart the scene')
        self.cmd('replan', '--note', 'Hybrid for exact contact')
        st = wb.load(progress)
        self.assertEqual(st['records'], {})
        self.assertIn('s1_adapter', st['retries'][0]['records']['s1-0-0']['binding'])
        self.assertNotIn('Hybrid + WAS', self.cmd('status'))
        self.assertEqual(st['replans'][0]['after'], review.layout(plan, True))


if __name__ == '__main__':
    unittest.main()
