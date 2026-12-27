"""Fast is Quality stage 1 with a short list of differences. These tests show which mode a change reaches."""
import contextlib
import copy
import io
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import numpy as np

import test_wb_review as fixtures
import wb_graph as graphs
import wb_jobs as jobs
import wb_latent as lat
import wb_quick_hd as hd
import wb_receipt as receipt
import wb_review as review
import wb_recipe as recipe
import wb_scene_retry as scene_retry
import wb_setup
import workbench as wb


def graph(fast, number, opening='room.png'):
    shot = dict(prompt='A <Audio 1> line', frames=277, seed=7)
    slots = dict(ld1=('take', 1)) if number == 2 else None
    if number == 2 and not fast:
        slots['ks_g1'] = ('take', 1)
    size = jobs.dims(dict(s1_format=recipe.FORMAT if fast else '960x544'))
    return graphs.compiled('s1', number, shot, 'fwb/x', opening, ['empty.png', 'anna.png'], ['anna.wav'], slots,
                           dims=size, recipe=fast)


def differences(number):
    quality, fast = graph(False, number), graph(True, number)
    changed = {}
    for node in quality.keys() & fast.keys():
        assert quality[node]['class_type'] == fast[node]['class_type'], node
        a, b = quality[node]['inputs'], fast[node]['inputs']
        fields = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
        if fields:
            changed[node] = fields
    return quality.keys() - fast.keys(), fast.keys() - quality.keys(), changed


def grid(path):
    n = int(Path(path).read_text().split()[0])
    full = lambda *s: np.broadcast_to(np.float32(.5), s)
    return dict(video=full(1, 24, lat.tokens_fuer_bilder(n), 48, 84), audio=full(1, 32, 2, lat.ton_token(n))), {}


class Graphs(unittest.TestCase):
    RAW = {'s1_raw_trim', 's1_raw_video', 's1_raw_save'}

    def test_everything_else_is_shared(self):
        """A failure here means that a change to the shared graphs reaches Fast in a new way. Decide if it should."""
        gone, new, changed = differences(1)
        self.assertEqual((gone, new), (self.RAW, {'shift'}))
        self.assertEqual(changed, {'7': {'model'}, '12': {'sampler_name'}, '13': {'scheduler', 'steps'},
                                   '40': {'width', 'height'}})
        gone, new, changed = differences(2)
        self.assertEqual((gone, new), (self.RAW | {'st1', 'ks_front', 'ks_g1'}, {'shift'}))
        self.assertEqual(changed, {'5t': {'lora_name'}, '7t': {'model'}, '12': {'sampler_name'},
                                   '13': {'scheduler', 'steps'}, '15': {'sigmas', 'latent_image'},
                                   '40': {'width', 'height'}, 'mc1': {'context_length'}})

    def test_the_recipe_itself(self):
        for number in (1, 2):
            g = graph(True, number)
            value = lambda node, field: g[node]['inputs'][field]
            self.assertEqual((value('12', 'sampler_name'), value('13', 'scheduler'), value('13', 'steps')), ('lcm', 'simple', 4))
            self.assertEqual((value('shift', 'shift_video'), value('shift', 'shift_audio')), (12, 2))
            self.assertEqual((value('40', 'width'), value('40', 'height')), (1344, 768))
        self.assertEqual(g['mc1']['inputs']['context_length'], '22')
        self.assertEqual((g['15']['inputs']['sigmas'], g['15']['inputs']['latent_image']), (['13', 0], ['40', 1]))

    def test_every_input_leads_to_a_node(self):
        for g in (graph(True, 1), graph(True, 1, ''), graph(True, 2)):
            for node in g.values():
                for value in node['inputs'].values():
                    if isinstance(value, list) and len(value) == 2 and isinstance(value[1], int):
                        self.assertIn(value[0], g)
            loras = {n['inputs']['lora_name'] for n in g.values() if 'lora_name' in n['inputs']}
            self.assertEqual(loras, {graphs.GRAPHS['s11']['5']['inputs']['lora_name']})

    def test_opening_is_optional(self):
        g = graph(True, 1, '')
        self.assertFalse({'ag1', 'sl1'} & g.keys())
        self.assertNotIn('', [n['inputs'].get('image') for n in g.values()])

    def test_quality_templates_are_untouched(self):
        before = json.dumps(graphs.GRAPHS, sort_keys=True)
        graph(True, 1), graph(True, 2)
        self.assertEqual(json.dumps(graphs.GRAPHS, sort_keys=True), before)

    def test_only_the_nodes_of_a_job_are_asked_for(self):
        asked = []
        def ask(path):
            asked.append(path)
            return {path.rsplit('/', 1)[1]: {}}
        info = graphs.node_info([graph(True, 1)], ask)
        self.assertEqual(set(info), {n['class_type'] for n in graph(True, 1).values()})
        self.assertEqual(len(asked), len(set(asked)))
        self.assertNotIn('/object_info', asked)


class Plan(unittest.TestCase):
    def plan(self, *scenes, **extra):
        p = wb.preset('', 'fast', False, 'codex', False)
        p.update(extra)
        p['scenes'] = [dict(image='a.png', refs=[], shots=[dict(prompt='x', frames=n, seed=1) for n in s])
                       for s in scenes or [(277,)]]
        return p

    def test_schedule_joins_each_scene_before_the_next(self):
        names = [jobs.key(j) for j in jobs.schedule(self.plan((277, 277), (243,), (124, 345, 124)))]
        self.assertEqual(names, ['s1-0-0', 's1-0-1', 's1decode-0', 's1-1-0', 's1decode-1', 's1-2-0', 's1-2-1',
                                 's1-2-2', 's1decode-2', 'preview'])

    def test_what_fast_does_not_do(self):
        for extra in (dict(stage=2), dict(stage=3), dict(uhd=True), dict(trial_join=True), dict(defer_s2_decode=True),
                      dict(s1_format='960x544'), dict(mode='fast'), dict(s1_recipe='fast-v9')):
            with self.subTest(extra), self.assertRaises(ValueError):
                jobs.schedule(self.plan(**extra))
        with self.assertRaisesRegex(ValueError, 'init --mode fast'):
            jobs.schedule(dict(wb.preset('', 'quality', False, 'codex', False, stage=1), s1_format=recipe.FORMAT,
                               defer_s2_decode=False))
        with self.assertRaisesRegex(ValueError, 'again in Quality'):
            wb.set_stage(None, self.plan(), {}, 2, None)
        for bad in (dict(stage=1), dict(uhd=True), dict(s1_format='960x544')):
            with self.subTest(bad), self.assertRaises(ValueError):
                wb.preset('', 'fast', bad.get('uhd', False), 'codex', False, bad.get('s1_format'), bad.get('stage'))

    def test_visible_frames(self):
        p = self.plan((277, 277, 277, 277))
        self.assertEqual([wb.visible(p, i, s) for i, s in enumerate(p['scenes'][0]['shots'])], [277, 255, 255, 255])
        q = wb.preset('', 'quality', False, 'codex', False)
        self.assertEqual([wb.visible(q, i, dict(frames=277)) for i in (0, 1)], [277, 221])
        self.assertEqual(lat.KONTEXT_TOKENS, lat.tokens_fuer_bilder(lat.KONTEXT_BILDER))

    def test_joint_latent_has_no_drift(self):
        def data(path):
            n = int(path)
            video = np.zeros((1, 24, lat.tokens_fuer_bilder(n), 2, 2), 'float32')
            video[:, :, :, 0, 0] = np.arange(video.shape[2])
            return dict(video=video, audio=np.zeros((1, 32, 2, lat.ton_token(n)), 'float32')), {}
        with patch('wb_latent.st_lesen', data):
            for lengths, frames, tokens, sound in (((277,) * 4, 1042, 307, 1737), ((277, 277), 532, 157, 887),
                                                   ((124, 345, 141, 243), 787, 232, 1312)):
                parts = [dict(nr=i + 1, bilder=n - (22 if i else 0), s2_latent=str(n)) for i, n in enumerate(lengths)]
                whole = lat.gesamt_latent(parts, recipe.CONTEXT)
                self.assertEqual((whole['bilder'], whole['video'].shape[2], whole['audio'].shape[3]),
                                 (frames, tokens, sound))
                joins = np.cumsum([g['tokens'] for g in whole['glieder']])[:-1]
                self.assertTrue(all(whole['video'][0, 0, j, 0, 0] == 7 for j in joins))
                with self.assertRaises(ValueError):
                    lat.gesamt_latent(parts)

    def test_setup_asks_for_what_fast_uses(self):
        templates = [copy.deepcopy(graphs.GRAPHS[k]) for k in ('s11', 's12', 'decode')]
        recipe.convert(templates)
        kinds = {n['class_type'] for g in templates for n in g.values()}
        self.assertIn('MiniMaxH3SigmaShift', kinds)
        for g, n in zip(templates, (1, 2)):
            self.assertEqual({k: v['class_type'] for k, v in g.items() if k not in ('r1', 'r2', 'a1')}.keys()
                             & {'shift', 'st1', 'ks_g1'}, {'shift'})


class Film(unittest.TestCase):
    """A whole film through separate command line calls. Only ComfyUI and the encoder are replaced."""
    cli = fixtures.ReviewFlow.cli
    accept = fixtures.ReviewFlow.accept
    take = fixtures.ReviewFlow.take

    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        import tempfile
        self.p = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve() / 'film'
        self.root = self.p.parent / 'comfy'
        for d in ('input', 'output'):
            (self.root / d).mkdir(parents=True)
        self.production, self.progress = self.p / 'production.json', self.p / 'progress.json'
        self.backend = ['--comfy-root', str(self.root)]
        self.rendered = []
        for stub in (patch('wb_setup.apply'), patch('wb_setup.selected', return_value={}),
                     patch('wb_jobs.render', side_effect=self.render), patch('wb_jobs.probe'),
                     # The fake render contains only a job ID. Never start a background listener on it.
                     patch.object(wb, 'audio_check', return_value=None, create=True),
                     patch('wb_jobs.concat', side_effect=self.concat), patch('wb_jobs.mux', side_effect=self.mux),
                     patch('wb_audio.gain', return_value=1.5), patch('wb_latent.st_lesen', grid),
                     patch('wb_latent.st_schreiben', side_effect=self.write),
                     patch('wb_latent.ram_frei_gb', return_value=100), patch.object(hd, 'probe'),
                     patch.object(hd, 'ff', side_effect=self.enlarge)):
            stack.enter_context(stub)

    def write(self, path, tensors, meta):
        frames = lat.bilder_vor_token(tensors['video'].shape[2] - 1) + 4
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(str(frames))

    def render(self, g, node, root, out, mapping, latent=False):
        self.rendered.append((node, g))
        wb.save(out / 'graph.json', g)
        wb.save(out / 'submission.json', dict(prompt_id=out.name))
        history = dict(prompt=[0, out.name, g], status=dict(status_str='success'), outputs={})
        saves = [k for k in g if k.startswith('lat_')]
        for k in saves:
            v = g[k]['inputs']
            path = root / 'output' / f"{v['filename_prefix']}_{v['clip_index']:05}.safetensors"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"{g['40']['inputs']['length']} seed {g['11']['inputs']['noise_seed']}")
            history['outputs'][k] = dict(latents=[dict(filename=path.name, type='output',
                                                       subfolder=path.parent.relative_to(root / 'output').as_posix())])
        wb.save(out / 'history.json', history)
        if latent:
            self.assertFalse(any('Decode' in v['class_type'] for v in g.values()))
            return path
        film = out / 'render.mp4'
        film.write_bytes(out.name.encode())
        return film

    def concat(self, parts, counts, dest, **kw):
        self.assertTrue(kw.get('credit'))
        self.joined = (list(map(Path, parts)), counts)
        dest.write_bytes(b''.join(Path(x).read_bytes() for x in parts))
        return dest

    def mux(self, picture, sound, dest, gain=0, score=None):
        self.sound = (Path(sound).name, gain, score and score.name)
        dest.write_bytes(picture.read_bytes())
        return dest

    @staticmethod
    def enlarge(*args):
        args[-1].write_bytes(b'upscaled')
        receipt.post(args[-1], [args[1]], args)

    def state(self):
        return wb.load(self.progress)

    def start(self, *scenes, **scene):
        self.cli('init', '--mode', 'fast', '--brief', 'A letter arrives.')
        (self.p / 'opening.png').write_bytes(b'opening')
        (self.p / 'plan.md').write_text('Read the letter, then leave.')
        plan = wb.load(self.production)
        plan['scenes'] = [dict(dict(image='opening.png', refs=[]), **scene, shots=[
            dict(seed=10 * c + i, frames=n, prompt=f'Action {c}.{i}') for i, n in enumerate(s)])
            for c, s in enumerate(scenes)]
        wb.save(self.production, plan)
        self.cli('approve', '--by', 'codex/plan', '--note', 'Openings compared')
        return wb.load(self.production)

    def scene(self, c, clips):
        """One review of the inputs, then run renders the rest of the scene up to its joint video."""
        self.take()
        self.cli('run', *self.backend)
        self.accept(f's1decode-{c}')

    def film(self):
        self.start((277, 277), (243,), (277, 277, 277))
        for c, n in enumerate((2, 1, 3)):
            self.scene(c, n)
        self.cli('run', *self.backend)

    def test_reviews_scenes_and_delivers_1080p(self):
        self.film()
        records = self.state()['records']
        self.assertEqual([k for k, r in records.items() if isinstance(r.get('accepted'), dict)
                          and r['accepted']['by'] != 'technical'], ['s1decode-0', 's1decode-1', 's1decode-2'])
        self.assertEqual(self.joined, ([Path(records[k]['file']) for k in ('s1decode-0', 's1decode-1', 's1decode-2')],
                                       [532, 243, 787]))
        self.assertNotIn('file', records['s1-0-0'])
        self.assertNotIn('delivered', self.state())
        self.accept('preview')
        state = self.state()
        self.assertEqual(state['delivered']['sha'], state['quick_hd']['file_sha'])
        self.assertIn('Delivered: ' + state['quick_hd']['file'], self.cli('status'))
        with self.assertRaisesRegex(ValueError, 'again in Quality'):
            self.cli('stage', '--to', '2')

    def test_run_stops_for_the_inputs_of_each_scene(self):
        self.start((277, 277), (277, 277))
        self.assertIn('s1-0-0 is a new take', self.cli('run', *self.backend))
        self.take()
        self.assertIn('review', self.cli('run', *self.backend))
        self.assertEqual(self.state()['records']['s1-0-1']['input_review']['by'], 'codex/input')
        self.accept('s1decode-0')
        self.assertIn('s1-1-0 is a new take', self.cli('run', *self.backend))

    def test_scene_retry_keeps_the_other_scenes(self):
        self.film()
        self.accept('preview')
        before = self.state()['records']
        self.cli('retry', '--job', 's1-2-1', '--note', 'She turns the wrong way')
        kept = self.state()['records']
        self.assertEqual(set(before) - set(kept), {'s1-2-1', 's1-2-2', 's1decode-2', 'preview'})
        plan = wb.load(self.production)
        plan['scenes'][2]['shots'][1].update(seed=99, prompt='She turns left.')
        wb.save(self.production, plan)
        self.assertIn('s1-2-1 is a new take', self.cli('run', *self.backend))
        self.take()
        self.cli('run', *self.backend)
        self.accept('s1decode-2')
        self.cli('run', *self.backend)
        self.accept('preview')
        after = self.state()['records']
        self.assertEqual(set(after), set(before))
        self.assertTrue(all(after[k] == kept[k] for k in kept))

    def test_first_clip_of_a_finished_film(self):
        self.film()
        self.cli('retry', '--job', 's1-0-0', '--note', 'Wrong room')
        self.assertEqual(set(self.state()['records']), {'s1-1-0', 's1decode-1', 's1-2-0', 's1-2-1', 's1-2-2',
                                                          's1decode-2'})
        self.scene(0, 2)
        self.assertIn('preview', self.cli('run', *self.backend))
        self.accept('preview')
        # A second correction in the same scene still leaves the others alone.
        self.cli('retry', '--job', 's1-0-1', '--note', 'Wrong line')
        self.assertIn('s1decode-2', self.state()['records'])
        self.assertNotIn('s1decode-0', self.state()['records'])

    def test_rejected_repair_and_decode_alone(self):
        self.film()
        self.cli('retry', '--job', 's1-0-1', '--note', 'Wrong line')
        self.cli('run', *self.backend)
        self.cli('retry', '--job', 's1-0-1', '--note', 'Still wrong')
        self.assertEqual(set(self.state()['records']), {'s1-0-0', 's1-1-0', 's1decode-1', 's1-2-0', 's1-2-1', 's1-2-2',
                                                          's1decode-2'})
        self.cli('run', *self.backend)
        self.accept('s1decode-0', 'Door flickers at 00:03')
        self.cli('run', *self.backend)
        # Assembling again in the middle of a repair costs no take.
        before = set(self.state()['records']) - {'preview'}
        self.cli('retry', '--job', 'preview', '--note', 'Damaged file')
        self.assertEqual(set(self.state()['records']), before)
        self.assertIn('scene_retry', self.state())
        self.cli('run', *self.backend)
        # The approved video of a scene that stays is guarded like its takes.
        state = self.state()
        for change in (dict(accepted=dict(by='codex/other', note='x')), dict(file=None)):
            bad = copy.deepcopy(state)
            bad['records']['s1decode-2'].update(change)
            wb.save(self.progress, bad)
            with self.assertRaisesRegex(ValueError, 'Changed retained scene'):
                self.cli('status')
        wb.save(self.progress, state)
        self.accept('preview', resolved=(1,))
        self.assertFalse(review.open_issues(self.state()))
        self.cli('retry', '--job', 's1decode-0', '--note', 'Damaged file')
        self.assertEqual([i['id'] for i in review.open_issues(self.state())], [1])
        self.assertEqual({'s1decode-0', 'preview'}, {jobs.key(j) for j in jobs.schedule(wb.load(self.production))}
                         - set(self.state()['records']))

    def test_changed_latent_and_missing_video(self):
        self.start((277, 277))
        self.scene(0, 2)
        state = self.state()
        Path(state['records']['s1-0-0']['latent']).write_text('124')
        wb.HASHES.clear()
        with self.assertRaisesRegex(ValueError, 'Changed output'):
            self.cli('status')

    def test_opening_can_be_left_out(self):
        plan = self.start((277,), image='')
        self.take()
        self.assertFalse({'ag1', 'sl1'} & self.rendered[0][1].keys())
        self.assertEqual(self.state()['records']['s1-0-0']['binding']['files'], [])
        plan = dict(wb.preset('', 'quality', False, 'codex', False), scenes=plan['scenes'])
        with self.assertRaises(ValueError):
            jobs.binding(self.p, plan, ('s1', 0, 0))

    def test_changed_inputs_need_their_own_review(self):
        plan = self.start((277, 277, 277))
        self.take()
        plan['scenes'][0]['shots'][1]['prompt'] = 'Somebody else enters.'
        wb.save(self.production, plan)
        self.assertIn('s1-0-1 is a new take', self.cli('run', *self.backend))
        self.assertNotIn('s1-0-1', self.state()['records'])
        self.take()
        plan['scenes'][0]['shots'][2]['seed'] += 1
        wb.save(self.production, plan)
        self.assertIn('s1-0-2 is a new take', self.cli('run', *self.backend))

    def test_start_picture_and_reference_are_different_inputs(self):
        plan = self.start((277,))
        (self.p / 'b.png').write_bytes(b'b')
        found = []
        for scene in (dict(image='opening.png', refs=['b.png']), dict(image='', refs=['opening.png', 'b.png'])):
            plan['scenes'][0].update(scene)
            found.append(jobs.binding(self.p, plan, ('s1', 0, 0)))
        self.assertEqual(found[0]['files'], found[1]['files'])
        self.assertNotEqual(*found)

    def test_replan_between_one_clip_and_several(self):
        plan = self.start((277, 277))
        self.take()
        second = plan['scenes'][0]['shots'].pop()
        plan = wb.load(self.production)
        second = plan['scenes'][0]['shots'].pop()
        wb.save(self.production, plan)
        self.cli('replan', '--note', 'The first clip says it all')
        self.cli('run', *self.backend)
        self.accept('s1decode-0')
        self.cli('run', *self.backend)
        self.assertEqual(self.joined[1], [277])
        # And back. The clip stays, its video is made again with the new one.
        self.cli('retry', '--job', 'preview', '--note', 'Needs an ending')
        plan['scenes'][0]['shots'].append(dict(second, seed=5))
        wb.save(self.production, plan)
        self.cli('replan', '--note', 'Add the ending')
        self.take()
        with self.assertRaisesRegex(ValueError, 'Changed latents'):
            self.cli('run', *self.backend)
        self.cli('retry', '--job', 's1decode-0', '--note', 'Now with the ending')
        self.cli('run', *self.backend)
        self.accept('s1decode-0')
        self.cli('run', *self.backend)
        self.assertEqual(self.joined[1], [532])

    def test_missing_1080p_file_is_made_again(self):
        self.start((277,))
        self.scene(0, 1)
        self.cli('run', *self.backend)
        with patch.object(hd, 'ff', side_effect=OSError('disk full')), self.assertRaisesRegex(ValueError, 'disk full'):
            self.accept('preview')
        self.assertNotIn('delivered', self.state())
        self.assertIn('1080p file is missing', self.cli('status'))
        self.assertIn('Delivered:', self.cli('run', *self.backend))
        self.assertIn('delivered', self.state())
        Path(self.state()['quick_hd']['file']).write_bytes(b'damaged')
        self.assertIn('1080p file is missing', self.cli('status'))
        def other(*args):
            args[-1].write_bytes(b'another encoder')
            receipt.post(args[-1], [args[1]], args)
        with patch.object(hd, 'ff', side_effect=other):
            self.cli('run', *self.backend)
        state = self.state()
        self.assertEqual(state['delivered']['sha'], state['quick_hd']['file_sha'])
        self.assertIn('Delivered:', self.cli('accept', '--job', 'preview', '--by', 'codex/x', '--note', 'again'))

    def test_sound_options(self):
        import wave
        plan = self.start((277,))
        self.scene(0, 1)
        self.cli('run', *self.backend)
        self.assertEqual(self.sound, ('joined.mp4', 1.5, None))
        with wave.open(str(self.p / 'mix.wav'), 'wb') as audio:
            audio.setparams((2, 2, 48000, 0, 'NONE', ''))
            audio.writeframes(bytes(277 * 2000 * 4))
        (self.p / 'music.wav').write_bytes(b'music')
        first = self.state()['records']['preview']['file_sha']
        plan = wb.load(self.production)
        plan['finish'] = dict(repaired_audio='mix.wav', gain_db=-2, score='music.wav')
        wb.save(self.production, plan)
        with self.assertRaisesRegex(ValueError, 'Changed inputs. Retry preview'):
            self.cli('status')
        self.cli('retry', '--job', 'preview', '--note', 'Clean the sound')
        with self.assertRaisesRegex(ValueError, 'repaired_audio_preview_sha'):
            self.cli('run', *self.backend)
        plan['finish']['repaired_audio_preview_sha'] = first
        wb.save(self.production, plan)
        self.cli('run', *self.backend)
        self.assertEqual(self.sound, ('mix.wav', -2, 'music.wav'))
        plan['finish']['bridges'] = False
        with self.assertRaisesRegex(ValueError, 'does not use finish.bridges'):
            jobs.schedule(plan)

    def test_voice_of_a_discarded_take(self):
        self.start((277,), (277,))
        self.scene(0, 1)
        def sample(name):
            (self.p / name).write_bytes(name.encode())
            source = Path(self.state()['records']['s1decode-0']['file'])
            receipt.post(self.p / name, [source], {})
        def use(name):
            plan = wb.load(self.production)
            plan['scenes'][1]['shots'][0].update(voices=[name], prompt='Anna <Audio 1> waits.')
            wb.save(self.production, plan)
        sample('anna.wav')
        use('anna.wav')
        # Making the same video again changes no voice.
        self.cli('retry', '--job', 's1decode-0', '--note', 'Damaged file')
        self.cli('run', *self.backend)
        self.accept('s1decode-0')
        self.take()
        self.cli('retry', '--job', 's1-0-0', '--note', 'Wrong voice')      # before there is a whole film
        plan = wb.load(self.production)
        plan['scenes'][0]['shots'][0]['seed'] += 1
        wb.save(self.production, plan)
        self.scene(0, 1)
        with self.assertRaisesRegex(ValueError, 'anna.wav'):
            self.take()
        # The same take through a copy outside the film that has been deleted or replaced since.
        old = Path(self.state()['retries'][-1]['records']['s1decode-0']['file'])
        for name, last in (('b.wav', lambda f: f.unlink()), ('c.wav', lambda f: f.write_bytes(b'other')), ('d.wav', None)):
            between = self.root / (name + '.mp4')
            between.write_bytes(b'copy ' + name.encode())
            receipt.post(between, [old], {})
            if not last:        # a plain copy of the copy, everything still there
                between, first = self.root / 'same.mp4', between
                between.write_bytes(first.read_bytes())
                receipt.post(between, [first], {})
                last = lambda f: None
            (self.p / name).write_bytes(name.encode())
            receipt.post(self.p / name, [between], {})
            last(between)
            use(name)
            with self.subTest(name), self.assertRaisesRegex(ValueError, name):
                self.take()
        sample('anna2.wav')
        use('anna2.wav')
        self.take()

    def test_retained_scene_can_be_decoded_again(self):
        self.film()
        self.cli('retry', '--job', 's1-0-1', '--note', 'Wrong line')
        self.cli('retry', '--job', 's1decode-2', '--note', 'Damaged file')
        self.assertIn('s1-0-1', self.cli('status'))
        self.cli('run', *self.backend)
        self.accept('s1decode-0')
        self.cli('run', *self.backend)
        self.accept('s1decode-2')
        state = self.state()
        state['records']['s1decode-2']['accepted']['note'] = 'changed'
        wb.save(self.progress, state)
        with self.assertRaisesRegex(ValueError, 'Changed retained scene'):      # guarded again
            self.cli('status')

    def test_damaged_take_can_be_replaced(self):
        self.film()
        self.accept('preview')
        Path(self.state()['records']['s1-0-0']['latent']).write_text('damaged')
        with self.assertRaisesRegex(ValueError, 'Changed output. Retry s1-0-0'):
            self.cli('status')
        self.cli('retry', '--job', 's1-0-0', '--note', 'Damaged file')
        self.assertIn('s1decode-2', self.state()['records'])
        self.scene(0, 2)

    def test_incomplete_take_keeps_the_other_scenes(self):
        self.film()
        self.accept('preview')
        state = self.state()
        del state['records']['s1-0-0']['latent']
        wb.save(self.progress, state)
        self.cli('retry', '--job', 's1-0-0', '--note', 'Lost file')
        self.assertLessEqual({'s1-1-0', 's1decode-1', 's1-2-2', 's1decode-2'}, set(self.state()['records']))

    def test_take_limit_survives_a_new_preview(self):
        self.start((277,), (277,))
        for i in range(3):
            self.take()
            self.cli('run', *self.backend)
            if i < 2:
                self.cli('retry', '--job', 's1-0-0', '--note', 'Again')
        self.accept('s1decode-0')
        self.scene(1, 1)
        self.cli('run', *self.backend)
        for _ in range(2):
            with self.assertRaisesRegex(ValueError, 'Already three takes for s1-0-0'):
                self.cli('retry', '--job', 's1-0-0', '--note', 'Fourth')
            if 'preview' in self.state()['records']:
                self.cli('retry', '--job', 'preview', '--note', 'Clean the sound')

    def test_new_clip_starts_at_its_first_take(self):
        self.start((277,), (277,))
        for i in range(3):
            self.take()
            self.cli('run', *self.backend)
            if i == 0:
                self.cli('retry', '--job', 's1-0-0', '--note', 'Again')
            if i == 1:
                self.cli('retry', '--job', 's1-0-0', '--note', 'Tell it differently')
                plan = wb.load(self.production)
                del plan['scenes'][0]['shots'][0]['clip_id']
                plan['scenes'][0]['shots'][0].update(prompt='She burns the letter.', seed=70)
                wb.save(self.production, plan)
                self.cli('replan', '--note', 'The letter burns instead.')
        self.accept('s1decode-0')
        self.scene(1, 1)
        self.cli('run', *self.backend)
        self.cli('retry', '--job', 'preview', '--note', 'Clean the sound')
        self.assertNotIn('has had', self.cli('retry', '--job', 's1-0-0', '--note', 'Second take of the new clip'))

    def test_finding_closed_in_another_scene(self):
        self.start((277,), (277,))
        self.take()
        self.cli('run', *self.backend)
        self.accept('s1decode-0', 'Door flickers at 00:03')
        self.take()
        self.cli('run', *self.backend)
        self.accept('s1decode-1', resolved=(1,))
        self.assertFalse(review.open_issues(self.state()))
        self.cli('retry', '--job', 's1decode-0', '--note', 'Damaged file')
        self.assertEqual([i['id'] for i in review.open_issues(self.state())], [1])

    def test_new_mix_during_a_repair(self):
        import wave
        self.film()
        self.accept('preview')
        first = self.state()['records']['preview']['file_sha']
        self.cli('retry', '--job', 's1-0-1', '--note', 'Wrong line')
        plan = wb.load(self.production)
        plan['scenes'][0]['shots'][1]['seed'] = 77
        wb.save(self.production, plan)
        self.take()
        self.cli('run', *self.backend)
        self.accept('s1decode-0')
        self.cli('run', *self.backend)
        new = self.state()['records']['preview']['file_sha']
        self.assertNotEqual(first, new)
        with wave.open(str(self.p / 'mix.wav'), 'wb') as audio:
            audio.setparams((2, 2, 48000, 0, 'NONE', ''))
            audio.writeframes(bytes(sum(self.joined[1]) * 2000 * 4))
        plan['finish'] = dict(repaired_audio='mix.wav', repaired_audio_preview_sha=first)
        wb.save(self.production, plan)
        with self.assertRaisesRegex(ValueError, 'Detach the old'):
            self.cli('status')
        plan['finish']['repaired_audio_preview_sha'] = new
        wb.save(self.production, plan)
        self.cli('retry', '--job', 'preview', '--note', 'Clean the sound')
        self.cli('run', *self.backend)
        self.assertEqual(self.sound[0], 'mix.wav')
        # The mix has to go first, and nothing is set aside before that is said.
        before = self.state()
        with self.assertRaisesRegex(ValueError, 'Detach the old'):
            self.cli('retry', '--job', 's1-0-1', '--note', 'Again')
        self.assertEqual(self.state(), before)
        self.accept('preview')
        before = self.state()
        with self.assertRaisesRegex(ValueError, 'Detach the old'):
            self.cli('retry', '--job', 's1-2-0', '--note', 'Again')
        self.assertEqual(self.state(), before)

    def test_older_projects_keep_their_bindings(self):
        for mode in ('quality', 'pi-h3'):
            plan = wb.preset('', mode, False, 'codex', False)
            self.p.mkdir(exist_ok=True)
            (self.p / 'opening.png').write_bytes(b'opening')
            plan['scenes'][0]['shots'][0]['prompt'] = 'x'
            self.assertNotIn('s1_recipe', jobs.binding(self.p, plan, jobs.schedule(plan)[0]))


class VoiceSamples(unittest.TestCase):
    @unittest.skipUnless(shutil.which('ffmpeg'), 'needs FFmpeg')
    def test_cut_a_sample(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            film, clip = Path(folder).resolve() / 'film', Path(folder).resolve() / 'casting.wav'
            film.mkdir()
            (film / 'production.json').write_text('{}')
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=6', str(clip)],
                           check=True)
            def cut(*args):
                with contextlib.redirect_stdout(io.StringIO()):
                    wb.main(['voice', str(film), '--clip', str(clip), *args])
            cut('--at', '1', '--seconds', '4.5', '--name', 'anna.wav')
            proof = wb.load(film / 'anna.wav.provenance/receipt.json')
            self.assertEqual(proof['inputs'], {str(clip): wb.sha(clip)})
            self.assertEqual(scene_retry.trace(film, 'anna.wav', wb.sha(film / 'anna.wav')), ({wb.sha(clip)}, set()))
            for bad in (('--at', '1', '--seconds', '4', '--name', 'anna.wav'), ('--at', '0', '--seconds', '9', '--name', 'b.wav'),
                        ('--at', '5', '--seconds', '4', '--name', 'c.wav'), ('--at', '0', '--seconds', '4', '--name', '../d.wav')):
                with self.subTest(bad), self.assertRaises(ValueError):
                    cut(*bad)
            self.assertEqual({f.name for f in film.iterdir()}, {'production.json', 'anna.wav', 'anna.wav.provenance'})

    def test_voice_cast_outside_the_film_may_stay(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            film = root / 'film'
            film.mkdir()
            cast = root / 'casting' / 'take.mp4'
            cast.parent.mkdir()
            cast.write_bytes(b'line')
            sample = film / 'anna.wav'
            sample.write_bytes(b'voice')
            trace = lambda: scene_retry.trace(film, 'anna.wav', wb.sha(sample))
            self.assertEqual(trace(), (set(), set()))       # no receipt, no known origin
            receipt.post(sample, [cast], {})
            self.assertEqual(trace(), ({wb.sha(cast)}, set()))
            inside = film / 'own take.mp4'
            inside.write_bytes(b'own take')
            receipt.post(cast, [inside], {})                # the casting clip was itself edited from this film
            self.assertEqual(trace(), ({wb.sha(cast), wb.sha(inside)}, {wb.sha(inside)}))
            receipt.post(cast, [], {})
            take = wb.sha(cast)
            cast.write_bytes(b'another line')               # no longer the clip the sample came from
            self.assertEqual(trace(), ({take}, set()))      # but its receipt still describes that one
            cast.unlink()
            self.assertEqual(trace(), ({take}, set()))
            (cast.parent / 'take.mp4.provenance/receipt.json').unlink()
            self.assertEqual(trace(), ({take}, {take}))
            sample.write_bytes(b'another voice')            # the receipt describes the earlier sample
            with self.assertRaisesRegex(ValueError, 'another version'):
                trace()


if __name__ == '__main__':
    unittest.main()
