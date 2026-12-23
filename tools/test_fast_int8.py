"""CPU regression tests for explicit RTX 30/40 Fast routes. No GPU or network."""
import contextlib
import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wb_fast as F
import wb_graph as G
import wb_jobs as J
import wb_setup as S
import workbench as W


class FastInt8Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        pref = patch.object(S, 'PREFERENCES', self.root / 'user.json')
        pref.start()
        self.addCleanup(pref.stop)
        self.shot = dict(prompt='She looks up.', frames=124, seed=13)

    def test_upstream_stock_adapter_and_spark_wiring(self):
        originals = copy.deepcopy(G.GRAPHS)
        for choice, cap in F.INT8_ROUTES.items():
            for name, steps in [('fast', 2), ('stock4', 4)]:
                g = G.compiled(name, 2, self.shot, 'fwb/test', 'opening.png',
                               refs=['actor.png'], fast_route=choice)
                self.assertEqual(g['1']['class_type'], 'UNETLoader')
                self.assertEqual(g['1']['inputs']['unet_name'], 'minimax_h3_fl2va_pruned_int8_convrot.safetensors')
                self.assertEqual(g['2']['class_type'], 'Load LakonLab Adapter')
                self.assertEqual(g['2']['inputs']['adapter_name'],
                                 f'pi_h3_1_5_{steps}step_dwd_adapter_int8_convrot.safetensors')
                self.assertEqual(g['20']['class_type'], 'MiniMaxH3SparkAttentionSM' + cap.replace('.', ''))
                self.assertEqual(g['20']['inputs']['steps'], steps)
                self.assertEqual(g['8']['inputs'], dict(model=['20', 0], steps=steps, min_raw_t=0.,
                                                        max_raw_t=1., final_step_size_scale=.5))
                self.assertEqual(g['9']['inputs']['conditioning'], ['fast_ref0_apply', 0])
                self.assertEqual(g['6']['inputs']['length'], 124)
                self.assertEqual(g['6']['inputs']['first_frame'], ['23', 0])
                self.assertEqual(g['12']['class_type'], 'DWD Decode')
                self.assertEqual(g['video']['inputs']['audio'], ['13', 0])
                self.assertEqual(g['video']['inputs']['images'], ['12', 0])
                self.assertEqual(g['41']['inputs']['filename_prefix'], 'fwb/test')
                active = set()
                todo = ['41']
                while todo:
                    node = todo.pop()
                    if node in active:
                        continue
                    active.add(node)
                    todo.extend(v[0] for v in g[node]['inputs'].values() if isinstance(v, list))
                self.assertEqual(active, set(g))
        self.assertEqual(G.GRAPHS, originals)
        for name in ('fast', 'stock4'):
            self.assertEqual(F.template(name, 'standard'), originals[name])

    def test_setup_doctor_and_saved_project_agree(self):
        with contextlib.redirect_stdout(io.StringIO()):
            result = W.main(['setup', '--mode', 'pi-h3', '--fast-route', 'int8-sm86', '--image-route', 'provided'])
            inventory = result['last_inventory']
            self.assertFalse(inventory['ready'])
            self.assertEqual(inventory['chosen_fast'], 'int8-sm86')
            self.assertEqual(len(inventory['models']), 5)
            self.assertIn('MiniMaxH3SparkAttentionSM86', inventory['nodes'])
            self.assertNotIn('HyperFlowLoader', inventory['nodes'])
            self.assertNotIn('VHS_VideoCombine', inventory['nodes'])
            project = self.root / 'film'
            W.main(['init', str(project), '--mode', 'pi-h3', '--brief', 'A pause'])
            plan = W.load(project / 'production.json')
            self.assertEqual(plan['fast_route'], 'int8-sm86')
            with patch.object(S, 'inventory', return_value={'issues': []}) as inventory_call:
                W.main(['doctor', '--mode', 'pi-h3'])
                self.assertEqual(inventory_call.call_args.args[0]['fast_route'], 'int8-sm86')
                W.main(['doctor', '--mode', 'pi-h3', '--fast-route', 'int8-sm89', '--stock4'])
                args = inventory_call.call_args.args[0]
                self.assertEqual(args['fast_route'], 'int8-sm89')
                self.assertTrue(args['scenes'][0]['stock4'])
            W.main(['setup', '--mode', 'pi-h3', '--fast-route', 'standard'])
            self.assertEqual(S.inventory(plan, S.selected())['chosen_fast'], 'int8-sm86')
            del plan['fast_route']
            self.assertEqual(S.inventory(plan, {'fast_route': 'int8-sm86'})['chosen_fast'], 'standard')
            with self.assertRaises(ValueError):
                J.schedule(dict(plan, mode='quality', fast_route='int8-sm86'))

    def test_matching_card_and_nodes_required(self):
        g = F.template('fast', 'int8-sm89')
        info = {node['class_type']: {} for node in g.values()}
        def issues(caps, name='NVIDIA GeForce RTX 4090', schema=info):
            with (patch('subprocess.check_output', return_value=caps),
                  patch.object(G, 'api', return_value=dict(devices=[dict(type='cuda',name=name)])),
                  patch.object(G.shutil, 'which', return_value='tool'),
                  patch.object(G.importlib.util, 'find_spec', return_value=True)):
                return G.requirements([copy.deepcopy(g)], schema, credit=False)['issues']
        self.assertEqual(issues('8.9\n'), [])
        for caps in ('8.6\n', '12.0\n', '8.6\n8.9\n', ''):
            self.assertTrue(any('8.9' in issue for issue in issues(caps)))
        self.assertTrue(any('NVIDIA device' in issue for issue in issues('8.9', 'AMD Radeon')))
        wrong = dict(info)
        del wrong['MiniMaxH3SparkAttentionSM89']
        self.assertTrue(any('Missing node MiniMaxH3SparkAttentionSM89' in issue
                            for issue in issues('8.9', schema=wrong)))
        wrong = dict(info)
        wrong['Load LakonLab Adapter'] = {'input': {'required': {'adapter_name': [['other.safetensors']]}}}
        self.assertTrue(any('adapter_name unavailable' in issue for issue in issues('8.9', schema=wrong)))

    def test_live_job_recipe_matches_check_and_binds_route(self):
        plan = W.preset('Test', 'pi-h3', False, 'codex', False)
        plan['scenes'][0]['shots'] = [self.shot]
        (self.root / 'opening.png').write_bytes(b'test image')
        job = J.schedule(plan)[0]
        old = J.binding(self.root, plan, job)
        self.assertNotIn('fast_route', old)
        plan['fast_route'] = 'int8-sm86'
        new = J.binding(self.root, plan, job)
        self.assertEqual(new, dict(old, fast_route='int8-sm86'))
        self.assertNotEqual(new, J.binding(self.root, dict(plan, fast_route='int8-sm89'), job))
        report = S.inventory(plan, {'image_route': 'provided'})
        with (patch('wb_backend.stage', return_value='opening.png'),
              patch.object(J, 'render', return_value='video.mp4') as submit,
              patch.object(J, 'probe'), patch.object(J, 'ff')):
            J.run_job(self.root, plan, {}, job, self.root, self.root / 'test')
        graph, output = submit.call_args.args[:2]
        self.assertEqual(output, '41')
        self.assertEqual(graph['20']['class_type'], 'MiniMaxH3SparkAttentionSM86')
        checked = G.requirements([graph], credit=False)
        for field in ('nodes', 'models'):
            self.assertEqual(checked[field], report[field])
