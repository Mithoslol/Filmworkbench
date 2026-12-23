"""CPU-only CLI tests for scene retries. Each command reloads the project."""
import unittest
from unittest.mock import patch

import test_wb_review as fixtures
import workbench as wb


class SceneRetry(unittest.TestCase):
    # Share the fake backend and CLI helpers without importing the other test cases.
    setUp = fixtures.ReviewFlow.setUp
    cli = fixtures.ReviewFlow.cli
    start = fixtures.ReviewFlow.start
    take = fixtures.ReviewFlow.take
    accept = fixtures.ReviewFlow.accept

    def film(self, findings=False, voice=False, shared=False):
        plan = self.start(3, 3, 3)
        for i, scene in enumerate(plan['scenes']):
            scene['image'] = f'room{i}.png'
            (self.p / scene['image']).write_bytes(f'Room {i}'.encode())
            if shared:
                scene['refs'] = ['opening.png']
        if voice:
            c, i = (1, 2) if voice == 'tail' else (2, 0)
            plan['scenes'][c]['shots'][i]['voices'] = ['voice.wav']
            (self.p / 'voice.wav').write_bytes(b'voice sample')
        wb.save(self.production, plan)
        for c in range(3):
            for i in range(3):
                name = f's1-{c}-{i}'
                self.take()
                if findings and name == 's1-1-1':
                    self.accept(name, 'Missing letter', 'Uneven voice')
                elif findings and name == 's1-2-1':
                    self.accept(name, resolved=[1])
                else:
                    self.accept(name)
        self.cli('run', *self.backend)
        self.accept('preview')
        self.rendered.clear()
        return wb.load(self.progress)

    def retry(self, name='s1-1-1', *, limited=None):
        flags = [] if limited is None else ['--scene-only' if limited else '--full-retry']
        self.cli('retry', '--job', name, '--note', 'Independent rooms. Fix a gesture.', *flags)
        state = wb.load(self.progress)
        self.assertNotIn('delivered', state)
        self.assertNotIn('preview', state['records'])
        return state

    def finish(self, *jobs):
        for job in jobs:
            self.take()
            self.accept(job)
        for _ in range(2):      # the fresh film, and the same film still waiting for its review
            self.assertIn('fresh reviewer', self.cli('run', *self.backend))
        self.assertIn('fresh reviewer', self.cli('status'))
        self.assertNotIn('delivered', wb.load(self.progress))
        self.accept('preview')
        state = wb.load(self.progress)
        self.assertEqual(self.rendered, [*jobs, 'preview'])
        self.assertEqual(state['delivered']['sha'], state['records']['preview']['file_sha'])
        return state

    def test_full_retry_still_retires_later_scenes(self):
        self.film()
        state = self.retry(limited=False)
        self.assertEqual(set(state['records']), {'s1-0-0', 's1-0-1', 's1-0-2', 's1-1-0'})

    def test_full_retry_checks_later_scenes_but_local_retry_keeps_them(self):
        state = self.film()
        later = 's1-2-2'
        state['retries'] = [dict(records={later: dict(file_sha=str(i))}) for i in range(2)]
        wb.save(self.progress, state)
        with self.assertRaisesRegex(ValueError, 'three takes.*s1-2-2.*--full-retry'):
            self.retry(limited=False)
        self.assertEqual(wb.load(self.progress), state)

        local = self.retry()
        self.assertEqual(set(local['retries'][-1]['records']), {'s1-1-1', 's1-1-2', 'preview'})
        self.assertEqual(local['records'][later], state['records'][later])
        # Expanding the repair before the first replacement must keep the same guard.
        with self.assertRaisesRegex(ValueError, 'three takes.*s1-2-2.*--full-retry'):
            self.retry(limited=False)
        self.assertEqual(wb.load(self.progress), local)

    def test_middle_retakes_only_the_scene_tail_and_reassembles(self):
        before = self.film()['records']
        state = self.retry()
        removed = {'s1-1-1', 's1-1-2', 'preview'}
        self.assertEqual(state['retries'][-1]['records'], {k: before[k] for k in removed})
        kept = {k: v for k, v in before.items() if k not in removed}
        self.assertEqual(state['records'], kept)
        plan = wb.load(self.production)
        plan['scenes'][1]['shots'][1].update(seed=404, prompt='She raises a hand.')
        wb.save(self.production, plan)
        after = self.finish('s1-1-1', 's1-1-2')['records']
        self.assertEqual(set(after), set(before))
        for job, record in kept.items():
            self.assertEqual(after[job], record)
            self.assertEqual(wb.sha(record['file']), record['file_sha'])
        for job in removed:
            self.assertNotEqual(after[job]['id'], before[job]['id'])

    def test_last_take_in_middle_scene(self):
        self.film()
        state = self.retry('s1-1-2')
        self.assertEqual(set(state['retries'][-1]['records']), {'s1-1-2', 'preview'})
        self.finish('s1-1-2')

    def test_resume_after_interrupted_take(self):
        before = self.film()['records']
        self.retry()
        with patch.object(wb, 'run_job', side_effect=RuntimeError('connection lost')):
            with self.assertRaisesRegex(RuntimeError, 'connection lost'):
                self.take()
        failed = wb.load(self.progress)
        self.assertNotIn('delivered', failed)
        self.assertIn('connection lost', failed['records']['s1-1-1']['failure'])
        after = self.finish('s1-1-1', 's1-1-2')['records']
        for i in range(3):
            name = f's1-2-{i}'
            self.assertEqual(after[name], before[name])

    def test_later_resolution_cannot_close_a_replaced_takes_finding(self):
        before = self.film(findings=True)
        self.assertEqual([x['id'] for x in before['delivered']['open_issues']], [2])
        self.retry()
        self.assertIn('Missing letter', self.cli('status'))
        after = self.finish('s1-1-1', 's1-1-2')
        pending = after['delivered']['open_issues']
        self.assertEqual({x['id'] for x in pending}, {1, 2})
        self.assertTrue(all(x['recheck'] for x in pending))
        self.assertEqual(after['records']['s1-2-1']['id'], before['records']['s1-2-1']['id'])
        old = after['retries'][-1]['scene_retry']['reopen']['s1-2-1']
        self.assertEqual(old['accepted'], before['records']['s1-2-1']['accepted'])

    def test_changed_later_source_blocks_before_any_new_render(self):
        self.film()
        state = self.retry()
        source = self.p / 'room2.png'
        source.write_bytes(b'changed later scene')
        with self.assertRaises(ValueError):
            self.take()
        self.assertEqual(self.rendered, [])
        self.assertEqual(wb.load(self.progress), state)
        source.write_bytes(b'Room 2')
        self.finish('s1-1-1', 's1-1-2')

    def voice_receipt(self, donor):
        sample = self.p / 'voice.wav'
        bundle = self.p / 'voice.wav.provenance'
        bundle.mkdir()
        wb.save(bundle / 'receipt.json', dict(output=wb.sha(sample), inputs={donor['file']:donor['file_sha']}))

    def test_voice_from_replaced_clip_falls_back(self):
        state = self.film(voice=True)
        self.voice_receipt(state['records']['s1-1-2'])
        result = self.retry()
        self.assertIn('voice', result['retries'][-1]['scene_retry']['fallback'])
        self.assertNotIn('s1-2-2', result['records'])
        self.assertNotIn('scene_retry', result)

    def test_voice_within_replaced_tail_must_be_refreshed(self):
        state = self.film(voice='tail')
        self.voice_receipt(state['records']['s1-1-1'])
        self.assertIn('fallback', self.retry()['retries'][-1]['scene_retry'])

    def test_remove_after_repair_uses_normal_schedule_order(self):
        before = self.film()
        self.retry()
        after = self.finish('s1-1-1', 's1-1-2')
        self.assertEqual(list(before['records']), list(after['records']))
        plan = wb.load(self.production)
        plan['scenes'][1]['shots'].pop()
        wb.save(self.production, plan)
        self.assertNotIn('s1-2-2', self.retry('s1-1-2', limited=False)['records'])

    def test_no_new_first_dialogue(self):
        self.film()
        self.retry()
        plan = wb.load(self.production)
        plan['scenes'][1]['shots'][1]['prompt'] = '<d>[English] Yes.</d>'
        wb.save(self.production, plan)
        with self.assertRaises(ValueError):
            self.take()

    def test_fallback_does_not_exceed_take_limit(self):
        state = self.film(voice=True)
        state['retries'] = [dict(records={'s1-2-2':dict(file_sha=str(i))}) for i in range(2)]
        wb.save(self.progress, state)
        with self.assertRaisesRegex(ValueError, 'three takes'):
            self.retry()
        self.assertEqual(wb.load(self.progress), state)

    def test_unknown_voice_from_another_scene_falls_back(self):
        self.film(voice=True)
        result = self.retry()
        self.assertNotIn('s1-2-0', result['records'])

    def test_known_independent_voice_stays(self):
        state = self.film(voice=True)
        self.voice_receipt(state['records']['s1-0-0'])
        self.retry()
        self.finish('s1-1-1', 's1-1-2')
        self.cli('stage', '--to', '2')
        self.cli('run', *self.backend)
        self.accept('master')
        self.assertEqual(self.rendered.count('s2-2-2'), 1)
        self.assertEqual(self.rendered.count('s1-2-2'), 0)
        refined = wb.load(self.progress)
        self.assertIn('delivered', refined)
        with self.assertRaises(ValueError):
            self.retry(limited=True)
        self.assertEqual(wb.load(self.progress), refined)

    def test_changed_shared_reference_or_layout_never_reused(self):
        state = self.film(shared=True)
        (self.p / 'opening.png').write_bytes(b'new reference')
        with self.assertRaises(ValueError):
            self.retry(limited=True)
        (self.p / 'opening.png').write_bytes(b'opening')
        plan = wb.load(self.production)
        plan['scenes'].reverse()
        wb.save(self.production, plan)
        with self.assertRaises(ValueError):
            self.retry(limited=True)
        self.assertEqual(wb.load(self.progress), state)

    def test_exhausted_followup_preserves_original(self):
        state = self.film()
        state['retries'] = [dict(records={'s1-1-2':dict(file_sha=str(i))}) for i in range(2)]
        wb.save(self.progress, state)
        with self.assertRaisesRegex(ValueError, 'three takes'):
            self.retry()
        self.assertEqual(wb.load(self.progress), state)

    def test_no_repaired_mix_or_duration_change(self):
        state = self.film()
        plan = wb.load(self.production)
        plan['finish'] = {'repaired_audio':'old.wav'}
        wb.save(self.production, plan)
        with self.assertRaises(ValueError):
            self.retry()
        self.assertEqual(wb.load(self.progress), state)
        del plan['finish']
        wb.save(self.production, plan)
        active = self.retry()
        plan['scenes'][1]['shots'][1]['frames'] += 17
        wb.save(self.production, plan)
        with self.assertRaises(ValueError):
            self.take()
        self.assertEqual(wb.load(self.progress), active)

    def test_full_retry_exits_local_repair(self):
        self.film()
        self.retry()
        self.take()
        state = self.retry(limited=False)
        self.assertNotIn('scene_retry', state)
        self.assertNotIn('s1-2-2', state['records'])

    def test_tampering_with_later_output_while_hole_exists(self):
        from pathlib import Path
        self.film()
        active = self.retry()
        Path(active['records']['s1-2-2']['file']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'retained output'):
            self.take()
        self.assertEqual(self.rendered, [])


    def test_auto_restarts_at_earliest_changed_picture(self):
        self.film(shared=True)
        (self.p / 'opening.png').write_bytes(b'changed')
        state = self.retry()
        self.assertIn('fallback', state['retries'][-1]['scene_retry'])
        self.assertEqual(state['records'], {})

    def test_auto_reorders_before_replan(self):
        self.film()
        plan = wb.load(self.production)
        plan['scenes'].reverse()
        wb.save(self.production, plan)
        state = self.retry()
        self.assertEqual(state['records'], {})
        with self.assertRaises(ValueError):
            self.take()
        self.cli('replan', '--note', 'Start at the last room.')
        self.take()

    def test_retained_decisions_are_pinned(self):
        self.film()
        state = self.retry()
        state['records']['s1-2-2']['accepted']['by'] = 'another/reviewer'
        wb.save(self.progress, state)
        with self.assertRaisesRegex(ValueError, 'retained review'):
            self.take()

    def test_voice_receipt_change_blocks_before_render(self):
        state = self.film(voice=True)
        self.voice_receipt(state['records']['s1-0-0'])
        self.retry()
        (self.p / 'voice.wav.provenance' / 'receipt.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'source receipt'):
            self.take()

    def test_cannot_reuse_sample_of_retired_donor(self):
        state = self.film(voice=True)
        self.voice_receipt(state['records']['s1-1-1'])
        self.retry()
        for name in ('s1-1-1', 's1-1-2'):
            self.take()
            self.accept(name)
        with self.assertRaisesRegex(ValueError, 'Refresh the sample'):
            self.take()
        (self.p / 'voice.wav').write_bytes(b'new voice')
        with self.assertRaisesRegex(ValueError, 'Refresh the source receipt'):
            self.take()
        # A fresh sample may be supplied separately under a new filename.
        plan = wb.load(self.production)
        plan['scenes'][2]['shots'][0]['voices'] = ['new.wav']
        (self.p / 'new.wav').write_bytes(b'new voice')
        wb.save(self.production, plan)
        self.take()

    def test_explicit_exit_before_first_replacement(self):
        self.film()
        self.retry('s1-0-0')
        (self.p / 'room0.png').write_bytes(b'new')
        state = self.retry('s1-0-0', limited=False)
        self.assertNotIn('scene_retry', state)
        self.assertEqual(state['records'], {})

    def test_rejecting_replacement_preserves_adjacent_scenes_and_limit(self):
        self.film()
        self.retry()
        self.take()
        self.accept('s1-1-1')
        self.take()
        second = self.retry('s1-1-2')
        self.assertIn('s1-1-1', second['records'])
        self.assertIn('s1-2-2', second['records'])
        self.take()
        third = wb.load(self.progress)
        with self.assertRaisesRegex(ValueError, 'three takes'):
            self.retry('s1-1-2')
        self.assertEqual(wb.load(self.progress), third)

    def test_old_mix_never_reaches_a_changed_master(self):
        import wb_scene_retry as scene_retry
        plan = dict(mode='quality', finish=dict(repaired_audio='old.wav'))
        film, take = dict(file='a', file_sha='a'), dict(file_sha='t')
        check = lambda: scene_retry.prerequisites(self.p, plan, st, ('master',))
        st = dict(records=dict(preview=dict(film, file_sha='b')), retries=[])
        check()                                                 # nothing was made again
        st['retries'] = [dict(records={'s1-0-0': take})]        # before there was a film
        check()
        st['retries'] = [dict(records=dict(preview=film)), dict(records={'s1-3-0': dict(failure='x')})]     # no take
        check()
        st['retries'] = [dict(records=dict(preview=film)), dict(records={'s1-0-0': take})]
        for retries in (st['retries'], [dict(records={'preview': film, 's1-0-0': take})]):
            st['retries'] = retries
            with self.assertRaisesRegex(ValueError, 'Renew the mix'):
                check()
        plan['finish']['repaired_audio_preview_sha'] = 'b'
        check()
        st['retries'] = []
        plan['finish']['repaired_audio_preview_sha'] = 'a'      # bound to another film, whatever happened since
        with self.assertRaisesRegex(ValueError, 'Renew the mix'):
            check()

    def test_reinserted_mix_needs_new_preview_binding(self):
        self.film()
        self.retry()
        after = self.finish('s1-1-1', 's1-1-2')
        self.cli('stage', '--to', '2')
        plan = wb.load(self.production)
        (self.p / 'mix.wav').write_bytes(b'mix')
        plan['finish'] = {'repaired_audio': 'mix.wav'}
        wb.save(self.production, plan)
        with self.assertRaisesRegex(ValueError, 'repaired_audio_preview_sha'):
            self.cli('run', *self.backend)
        self.assertNotIn('master', self.rendered)
        plan['finish']['repaired_audio_preview_sha'] = after['records']['preview']['file_sha']
        wb.save(self.production, plan)
        self.cli('run', *self.backend)
        self.accept('master')

if __name__ == '__main__':
    unittest.main()
