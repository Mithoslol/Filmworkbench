"""CLI regression tests for visible positions and action continuity. No backend."""
import importlib.util
import unittest
from unittest.mock import patch

import test_wb_review as fixtures
import wb_continuity as wc
import workbench as wb

opencv = unittest.skipUnless(importlib.util.find_spec('cv2'), 'Optional OpenCV review sheet')


class Continuity(unittest.TestCase):
    setUp = fixtures.ReviewFlow.setUp
    cli = fixtures.ReviewFlow.cli
    take = fixtures.ReviewFlow.take
    start = fixtures.ReviewFlow.start
    accept = fixtures.ReviewFlow.accept

    def wide(self, job, frame, note='At the shutter'):
        self.cli('accept', '--job', job, '--by', 'codex/reviewer', '--note', note,
                 '--wide', str(frame))

    def test_directing_advice_at_init(self):
        base = self.p
        for mode in ('quality', 'fast'):
            with self.subTest(mode=mode):
                self.p = base / mode
                text = self.cli('init', '--mode', mode, '--brief', 'Returning to the table.')
                for phrase in ('without a cut', 'shorter pause', 'notice a reaction',
                               'opening picture', 'docs/ACTION_STAGING.md', 'docs/GROUND.md'):
                    self.assertIn(phrase, text)
                self.assertEqual(self.rendered, [])
                self.assertEqual(wb.load(self.p / 'progress.json')['records'], {})

    def test_legacy_mode_keeps_its_own_prompt_advice(self):
        text = self.cli('init', '--mode', 'pi-h3', '--brief', 'Returning to the table.')
        self.assertIn('without a cut', text)
        self.assertNotIn('ACTION_STAGING', text)

    def test_placement_is_optional_only_at_a_new_scene(self):
        plan = self.start(2, 1)
        self.assertNotIn('wb_ground.py', self.cli('status'))
        self.take()
        self.wide('s1-0-0', 55)
        self.assertNotIn('wb_ground.py', self.cli('status'))
        self.take()
        self.accept('s1-0-1')
        before = wb.load(self.progress)
        for text in [self.cli('status'), self.cli('run', *self.backend)]:
            self.assertIn('wb_ground.py', text)
        self.assertEqual(before, wb.load(self.progress))
        self.assertEqual(self.rendered, ['s1-0-0', 's1-0-1'])
        # Refresh only the unstarted scene. The opening used earlier stays bound.
        (self.p / 'reverse.png').write_bytes(b'reviewed reverse')
        plan['scenes'][1]['image'] = 'reverse.png'
        wb.save(self.production, plan)
        self.take()
        text = self.cli('status')
        self.assertNotIn('wb_ground.py', text)
        self.assertIn('first clear view', text)
        self.accept('s1-1-0')
        self.assertNotIn('wb_ground.py', self.cli('status'))
        self.assertEqual(self.rendered, ['s1-0-0', 's1-0-1', 's1-1-0'])

    def test_arrival_drops_remaining_approach_and_preserves_view(self):
        plan = self.start(3)
        self.take()
        self.assertIn('--wide', self.cli('status'))
        self.wide('s1-0-0', 0)
        plan['scenes'][0]['shots'].pop(1)
        wb.save(self.production, plan)
        self.cli('replan', '--note', 'Already there. Turn around.')
        for text in [self.cli('status'), self.cli('run', *self.backend)]:
            self.assertIn('Previous review: At the shutter', text)
            self.assertIn('s1-0-0:0 ', text)
        self.assertEqual(self.rendered, ['s1-0-0'])
        self.take()
        self.accept('s1-0-1')
        self.cli('run', *self.backend)
        with self.assertRaisesRegex(ValueError, 'visible frame'):
            self.wide('preview', 0)
        self.accept('preview')
        self.assertIn('delivered', wb.load(self.progress))

    def test_wide_belongs_only_to_the_live_attempt(self):
        self.start(3)
        self.take()
        self.wide('s1-0-0', 242)
        self.take()
        old = wb.load(self.progress)
        for n in (-1, 187, 242):
            with self.assertRaisesRegex(ValueError, 'visible frame'):
                self.wide('s1-0-1', n)
            self.assertEqual(old, wb.load(self.progress))
        self.wide('s1-0-1', 186, 'Old ending')
        self.assertIn('s1-0-1:186', self.cli('status'))
        self.cli('retry', '--job', 's1-0-1', '--note', 'Wrong stair')
        self.take()
        self.accept('s1-0-1')
        status = self.cli('status')
        self.assertIn('s1-0-0:242', status)
        self.assertNotIn('Old ending', status)
        self.assertNotIn('s1-0-1:186', status)

    def test_unicode_review_on_legacy_console(self):
        import io
        self.start(2)
        self.take()
        self.wide('s1-0-0', 0, 'Hand → shutter')
        with io.TextIOWrapper(io.BytesIO(), encoding='cp1252') as stream, patch('sys.stdout', stream):
            wb.main(['status', str(self.p)])
            stream.flush()
            self.assertIn(b'shutter', stream.buffer.getvalue())
        self.assertIn('Hand → shutter', self.cli('status'))

    def test_fast_uses_visible_frames(self):
        shot = dict(frames=243)
        plan = dict(mode='fast', scenes=[dict(shots=[{}, shot])])
        for route, use, end in [('standard', None, 240), ('obvpm', None, 204),
                                ('standard', 96, 96), ('obvpm', 204, 204)]:
            plan['fast_route'] = route
            if use:
                shot['use'] = use
            decision = {}
            wc.mark_wide(plan, ('fast', 0, 1), decision, end-1)
            self.assertEqual(decision['wide_frame'], end-1)
            with self.assertRaises(ValueError):
                wc.mark_wide(plan, ('fast', 0, 1), decision, end)

    def test_legacy_and_later_scene_do_not_supply_a_false_view(self):
        jobs = [('s1', i, 0) for i in range(3)]
        records = {'s1-0-0': dict(accepted=True), 's1-2-0': dict(accepted=dict(wide_frame=20))}
        self.assertEqual(wc.previous(dict(mode='quality'), jobs, records, jobs[1]), (jobs[0], None))
        self.assertEqual(wc.previous(dict(mode='quality'), jobs, records, jobs[0]), (None, None))

    @staticmethod
    def pictures(path, n):
        import numpy as np
        frames = [np.zeros((144, 256, 3), np.uint8)] * n
        gray = [np.array([value], dtype='float32') for value in [0]+[80]*29+[0]*(n-30)]
        return frames, gray, [30]

    def sheet(self, name, job, *args):
        path = self.p / (name+'.jpg')
        with patch.object(wc, 'read_take', self.pictures):
            self.cli('continuity', '--job', job, '--out', str(path), *args)
        meta = wb.load(path.with_suffix('.json'))
        self.assertEqual(wb.sha(path), meta['sheet_sha'])
        return meta

    @opencv
    def test_earlier_wide_cut_pairs_and_same_view_do_not_decide(self):
        self.start(3)
        self.take()
        self.wide('s1-0-0', 89)
        self.take()
        self.accept('s1-0-1')
        self.take()
        state = wb.load(self.progress)
        m = self.sheet('board', 's1-0-2', '--mark', '93', '159')
        self.assertEqual(m['anchor'], ['s1-0-0', 89])
        self.assertIn(m['anchor'], m['samples'])
        self.assertIn(['s1-0-1', 186], m['samples'])
        for i in (0, 29, 30, 92, 93, 158, 159, 186):
            self.assertIn(['s1-0-2', i], m['samples'])
        self.assertEqual(m['similar']['30'], ['s1-0-1', 0])
        self.assertEqual(m['sources']['s1-0-2']['attempt'], state['records']['s1-0-2']['id'])
        self.assertEqual(state, wb.load(self.progress))
        with self.assertRaisesRegex(ValueError, 'new .jpg'):
            self.sheet('board', 's1-0-2')
        (self.p/'used.json').write_text('existing')
        with self.assertRaisesRegex(ValueError, 'new .jpg'):
            self.sheet('used', 's1-0-2')
        self.assertEqual((self.p/'used.json').read_text(), 'existing')

    @opencv
    def test_return_to_a_different_storyline_needs_its_own_anchor(self):
        self.start(1, 1, 1)
        self.take()
        self.wide('s1-0-0', 98)
        self.take()
        self.accept('s1-1-0')
        self.assertIn('Scene cut', self.cli('status'))
        self.assertNotIn('s1-0-0:98', self.cli('status'))
        self.take()
        m = self.sheet('return', 's1-2-0', '--anchor', 's1-0-0:98')
        self.assertIn(['s1-0-0', 98], m['samples'])
        self.assertIn(['s1-1-0', 242], m['samples'])
        self.accept('s1-2-0')
        for key, value in [('--anchor', 's1-0-0:243'), ('--anchor', 's1-1-0:10'),
                           ('--anchor', 's1-2-0:4'), ('--mark', '0'), ('--mark', '243')]:
            with self.assertRaises(ValueError):
                self.sheet('bad', 's1-1-0', key, value)
            self.assertFalse((self.p/'bad.jpg').exists())
        self.cli('retry', '--job', 's1-1-0', '--note', 'Try again')
        with self.assertRaises(ValueError):
            self.sheet('future', 's1-2-0')

    @opencv
    def test_short_extra_and_changed_media(self):
        import cv2
        import numpy as np
        with patch.object(cv2, 'VideoCapture') as cap:
            reader = cap.return_value
            reader.get.return_value = 24
            ones = np.ones((8, 8, 3), np.uint8)
            for count in (4, 6, 5):
                reader.read.side_effect = [(True, ones * i) for i in (0, 0, 0, 60, 60)] + [(False, None)]
                if count == 5:
                    self.assertEqual(wc.read_take('file', count)[2], [3])
                else:
                    with self.assertRaises(ValueError):
                        wc.read_take('file', count)
            self.assertEqual(reader.release.call_count, 3)
        self.start(1)
        self.take()
        from pathlib import Path
        Path(wb.load(self.progress)['records']['s1-0-0']['file']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'Changed output'):
            self.sheet('changed', 's1-0-0')

    def test_optional_sheet_does_not_make_opencv_a_requirement(self):
        self.start(1)
        self.take()
        with patch.dict('sys.modules', {'cv2': None}):
            with self.assertRaisesRegex(ValueError, 'OpenCV'):
                self.sheet('none', 's1-0-0')
            self.wide('s1-0-0', 0)


if __name__ == '__main__':
    unittest.main()
