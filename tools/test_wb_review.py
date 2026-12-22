"""Review and handover across independent CLI calls. No backend or media needed."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import workbench as wb


def latents_only(records, job, out, f):
    """New films save only latents in S2. The video first exists after the joint decode."""
    for name in ('graph.json', 'submission.json', 'history.json', f.name + '.provenance/receipt.json'):
        (out / name).parent.mkdir(exist_ok=True)
        if not (out / name).exists():       # a resumed job keeps its ticket
            (out / name).write_text('{}')
    if job[0] == 'decode':
        return f, None
    roles = ('lat_ein', 'graph', 'ticket', 'history', 'lat_ein_receipt', 'lat_r2_receipt')
    records[wb.key(job)]['artifacts'] = [dict(role=k, file=str(f), sha=wb.sha(f)) for k in roles]
    return None, f


class ReviewFlow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.p = Path(folder.name) / 'film'
        self.production = self.p / 'production.json'
        self.progress = self.p / 'progress.json'
        self.backend = ['--comfy-root', str(self.p)]
        self.rendered = []

        def fake_render(project, plan, records, job, root, out):
            self.rendered.append(wb.key(job))
            f = out / 'clip'
            f.write_bytes(wb.key(job).encode())
            if wb.deferred(plan, job):
                return latents_only(records, job, out, f)
            return f, f if job[0] in ('s1', 's2') else None

        for stub in (patch('wb_setup.apply', return_value=None),
                     patch('wb_setup.selected', return_value={}),
                     patch.object(wb, 'run_job', fake_render),
                     patch.object(wb, 'audio_check', return_value=None, create=True),
                     patch.object(wb, 'audio_note', return_value=None, create=True)):
            stub.start()
            self.addCleanup(stub.stop)

    def cli(self, cmd, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            wb.main([cmd, str(self.p), *args])
        return output.getvalue()

    def start(self, *lengths, legacy=False):
        self.cli('init', '--stage', '1', '--brief', 'A letter arrives.')
        for d in ('input', 'output'):
            (self.p / d).mkdir()
        (self.p / 'opening.png').write_bytes(b'opening')
        (self.p / 'plan.md').write_text('Read the letter, then leave.')
        plan = wb.load(self.production)
        plan['scenes'] = [
            dict(image='opening.png', refs=[], shots=[
                dict(seed=10 * c + i, frames=243, prompt=f'Action {c}.{i}')
                for i in range(count)])
            for c, count in enumerate(lengths)]
        if legacy:
            del plan['voice_samples']
            for shot in plan['scenes'][0]['shots']:
                shot['prompt'] = '<d>[English] Yes.</d>'
        wb.save(self.production, plan)
        if legacy:
            # Resume the saved state of a film approved before voice samples.
            state = wb.load(self.progress)
            state.update(stage=1, plan=dict(initial=plan, sha=wb.sha(self.p / 'plan.md')))
            wb.save(self.progress, state)
        else:
            self.cli('approve', '--by', 'codex/plan', '--note', 'Openings compared')
        return wb.load(self.production)

    def take(self):
        self.cli('next', *self.backend, '--by', 'codex/input', '--note', 'Guide matches')

    def accept(self, name, *issues, resolved=()):
        flags = [value for text in issues for value in ('--issue', text)]
        for number in resolved:
            flags.extend(('--resolve', str(number)))
        self.cli('accept', '--job', name, '--by', 'codex/' + name,
                 '--note', 'Checked the corrected action' if resolved else 'Story is clear', *flags)

    def test_voice_policy_is_fixed_including_presence_and_type(self):
        plan = self.start(2)
        self.take()
        self.accept('s1-0-0')
        previous = wb.load(self.progress)
        for override in ({'voice_samples': False}, {}, {'voice_samples': 1}):
            with self.subTest(override=override):
                plan.pop('voice_samples', None)
                plan.update(override)
                wb.save(self.production, plan)
                with self.assertRaises(ValueError):
                    self.take()
                with self.assertRaises(ValueError):
                    self.cli('run', *self.backend)
                with self.assertRaises(ValueError):
                    self.cli('stage', '--to', '2')
                self.assertEqual(self.rendered, ['s1-0-0'])
                self.assertEqual(wb.load(self.progress), previous)

    def test_legacy_dialogue_can_finish(self):
        self.start(2, legacy=True)
        for name in ('s1-0-0', 's1-0-1'):
            self.take()
            self.accept(name)
        self.cli('run', *self.backend)
        self.accept('preview')
        self.assertIn('delivered', wb.load(self.progress))

    def test_exception_for_new_speakers_is_explicit(self):
        plan = self.start(2)
        first, later = plan['scenes'][0]['shots']
        first.update(prompt='<d>[English] Yes.</d>')
        later.update(prompt='<d>[English] Hello.</d>')
        wb.save(self.production, plan)
        self.take()
        self.accept('s1-0-0')
        for value in ([], '', {}):
            with self.subTest(value=value):
                later['voices'] = value
                wb.save(self.production, plan)
                with self.assertRaises(ValueError):
                    self.take()
        later.update(voices=[], voice_debut='guard')
        wb.save(self.production, plan)
        self.take()
        self.assertEqual(self.rendered, ['s1-0-0', 's1-0-1'])

    def test_scene_finding_survives_merge_and_handover(self):
        plan = self.start(1, 1)
        self.take()
        self.accept('s1-0-0')
        self.cli('issue', '--job', 's1-0-0', '--by', 'codex/scene',
                 '--note', '00:02 hand position')
        plan['scenes'].pop()
        wb.save(self.production, plan)
        self.cli('replan', '--note', 'The door has already closed.')
        self.cli('run', *self.backend)
        self.accept('preview')
        delivered = wb.load(self.progress)['delivered']
        self.assertEqual(delivered['open_issues'][0]['clip_id'], plan['scenes'][0]['shots'][0]['clip_id'])
        self.assertEqual(delivered['replans'][0]['note'], 'The door has already closed.')
        self.cli('issue', '--job', 'preview', '--by', 'codex/film',
                 '--note', '00:05 playback unverified')
        self.assertEqual(len(wb.load(self.progress)['delivered']['open_issues']), 2)

    def test_new_clip_gets_an_id_and_later_loss_is_detected(self):
        plan = self.start(1)
        shots = plan['scenes'][0]['shots']
        shots.append(dict(shots[0]))
        wb.save(self.production, plan)
        with self.assertRaisesRegex(ValueError, 'clip_id'):
            self.cli('replan', '--note', 'Add a reaction.')
        del shots[1]['clip_id']
        wb.save(self.production, plan)
        self.cli('replan', '--note', 'Add a reaction.')
        plan = wb.load(self.production)
        shots = plan['scenes'][0]['shots']
        self.assertNotEqual(shots[0]['clip_id'], shots[1]['clip_id'])
        shots.pop()
        wb.save(self.production, plan)
        with self.assertRaisesRegex(ValueError, 'replan'):
            self.take()

    def test_guided_remains_guided(self):
        self.cli('init', '--stage', '1', '--guided', '--brief', 'A letter.')
        (self.p / 'plan.md').write_text('A letter.')
        self.cli('approve', '--by', 'user', '--note', 'Agreed', '--issue', 'Window unclear')
        self.assertIn('Window unclear', self.cli('status'))
        plan = wb.load(self.production)
        plan['review'] = 'autonomous'
        wb.save(self.production, plan)
        with self.assertRaisesRegex(ValueError, 'review'):
            self.cli('replan', '--note', 'Attempt to replace approval.')

    def test_pending_prompt_and_seed_need_no_new_approval(self):
        plan = self.start(2)
        self.take()
        self.accept('s1-0-0')
        plan['scenes'][0]['shots'][1].update(prompt='She folds the letter.', seed=99)
        wb.save(self.production, plan)
        self.take()
        self.accept('s1-0-1')
        self.assertFalse(wb.load(self.progress).get('replans'))

    def test_dropped_ending_requires_a_reason_before_assembly(self):
        plan = self.start(2)
        self.take()
        self.accept('s1-0-0')
        plan['scenes'][0]['shots'].pop()
        wb.save(self.production, plan)
        try:
            message = self.cli('status')
        except ValueError as exc:
            message = str(exc)
        self.assertIn('replan', message.lower())
        with self.assertRaises(ValueError):
            self.cli('run', *self.backend)
        with self.assertRaises(ValueError):
            self.cli('replan', '--note', '  ')
        self.assertEqual(self.rendered, ['s1-0-0'])
        self.assertNotIn('delivered', wb.load(self.progress))
        reason = 'The first clip already includes her exit.'
        self.cli('replan', '--note', reason)
        self.cli('run', *self.backend)
        self.accept('preview')
        state = wb.load(self.progress)
        self.assertEqual(state['replans'][-1]['note'], reason)
        self.assertEqual(len(state['plan']['initial']['scenes'][0]['shots']), 2)
        self.assertIn('delivered', state)
        self.assertEqual(self.rendered, ['s1-0-0', 'preview'])

    def test_merged_scenes_even_when_total_clip_count_is_unchanged(self):
        plan = self.start(1, 1)
        self.take()
        scenes = plan['scenes']
        scenes[0]['shots'].extend(scenes.pop()['shots'])
        wb.save(self.production, plan)
        with self.assertRaises(ValueError):
            self.accept('s1-0-0')
        self.cli('replan', '--note', 'Keep the exit in the same room.')
        self.accept('s1-0-0')
        self.take()
        self.accept('s1-0-1')
        self.assertEqual(self.rendered, ['s1-0-0', 's1-0-1'])

    def test_equal_counts_do_not_hide_a_reordered_ending(self):
        plan = self.start(3)
        shots = plan['scenes'][0]['shots']
        self.assertEqual(len({s['clip_id'] for s in shots}), 3)
        shots[1], shots[2] = shots[2], shots[1]
        wb.save(self.production, plan)
        with self.assertRaises(ValueError):
            self.take()
        self.assertEqual(self.rendered, [])
        self.cli('replan', '--note', 'Show the exit before revealing the letter.')
        self.take()
        self.assertEqual(self.rendered, ['s1-0-0'])

    def test_replan_cannot_discard_a_recorded_take(self):
        plan = self.start(2)
        self.take()
        self.accept('s1-0-0')
        self.take()
        self.accept('s1-0-1')
        previous = wb.load(self.progress)
        plan['scenes'][0]['shots'].pop()
        wb.save(self.production, plan)
        with self.assertRaises(ValueError):
            self.cli('replan', '--note', 'Omit the redundant exit.')
        self.assertEqual(wb.load(self.progress), previous)
        self.cli('retry', '--job', 's1-0-1', '--note', 'Exit duplicates first clip.')
        self.cli('replan', '--note', 'Exit retained in the first clip only.')
        self.cli('run', *self.backend)
        self.accept('preview')
        state = wb.load(self.progress)
        self.assertIn('s1-0-1', state['retries'][-1]['records'])
        self.assertIn('delivered', state)

    def test_issues_follow_the_film_across_stages_without_stopping_it(self):
        self.start(1)
        self.take()
        first = '00:02 hand jumps'
        second = '00:03 word unclear'
        third = '00:04 light flickers'
        self.accept('s1-0-0', first, second)
        self.assertIn(first, self.cli('status'))
        self.cli('run', *self.backend)
        self.accept('preview', third)

        def check_delivery():
            saved = json.dumps(wb.load(self.progress)['delivered']['open_issues'])
            status = self.cli('status')
            for issue in (first, second, third):
                self.assertIn(issue, saved)
                self.assertIn(issue, status)

        check_delivery()
        self.cli('stage', '--to', '2')
        self.cli('run', *self.backend)
        self.accept('master')
        check_delivery()
        self.cli('stage', '--to', '1', '--note', 'Preview requested.')
        check_delivery()

    def test_retry_reopens_fixes_and_keeps_findings_for_the_next_review(self):
        self.start(1)
        name = 's1-0-0'
        first = '00:01 hand jumps'
        second = '00:02 letter vanishes'
        self.take()
        self.accept(name, first, second)
        self.cli('retry', '--job', name, '--note', 'Repair the hand movement.')
        self.assertIn(first, self.cli('status'))
        self.take()
        with self.assertRaises(ValueError):
            self.accept(name, resolved=[99])
        self.accept(name, resolved=[1])
        self.cli('run', *self.backend)
        self.accept('preview')
        saved = json.dumps(wb.load(self.progress)['delivered']['open_issues'])
        self.assertNotIn(first, saved)
        self.assertIn(second, saved)
        self.cli('retry', '--job', name, '--note', 'Repair the letter.')
        self.assertIn(first, self.cli('status'))
        self.take()
        self.accept(name, resolved=[1, 2])
        self.cli('run', *self.backend)
        self.accept('preview')
        self.assertFalse(wb.load(self.progress)['delivered'].get('open_issues'))


if __name__ == '__main__':
    unittest.main()
