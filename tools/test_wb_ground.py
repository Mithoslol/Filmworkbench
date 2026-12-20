"""CPU-only tests for the optional still-image placement guide."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import wb_ground
else:
    import wb_ground


SQUARE = [[0, 0], [100, 0], [100, 100], [0, 100]]


def example(**changes):
    return dict({"source": SQUARE, "target": SQUARE, "target_size": [100, 100],
                 "objects": [{"name": "pot", "points": [[20, 35]]}]}, **changes)


class GroundGuide(unittest.TestCase):
    def assertFallback(self, result):
        self.assertFalse(result["ok"])
        self.assertEqual(result["positions"], [])
        self.assertEqual(result["prompt"], "")
        self.assertIn("Use normal staging.", result["reason"])

    def test_explicit_corner_correspondence(self):
        for offset, expected in enumerate(([20, 35], [65, 20], [80, 65], [35, 80])):
            target = SQUARE[offset:] + SQUARE[:offset]
            for step in (1, -1):
                result = wb_ground.guide(example(source=SQUARE[::step], target=target[::step]))
                self.assertEqual(result["positions"], [{"name": "pot", "percent": expected}])
                self.assertIn("pot (base)", result["prompt"])

    def test_oblique_views(self):
        def src(u, v):
            w = 1 + .3*u + .1*v
            return [(20 + 440*u + 110*v) / w, (70 + 50*u + 300*v) / w]

        def dst(u, v):
            w = 1 + .26*u + .36*v
            return [(620 - 510*u - 45*v) / w, (390 - 35*u - 290*v) / w]

        corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
        data = example(source=[src(*p) for p in corners], target=[dst(*p) for p in corners],
                       target_size=[640, 400], objects=[{"name": "pot", "points": [src(.63, .28)]}])
        x, y = dst(.63, .28)
        self.assertEqual(wb_ground.guide(data)["positions"][0]["percent"], [round(x/6.4, 2), round(y/4, 2)])

    def test_midpoint_in_physical_plane_even_on_edges(self):
        quad = [[25, 0], [75, 0], [100, 100], [0, 100]]
        data = example(source=quad, target=quad,
                       objects=[{"name": "guard", "points": [[37.5, 0], [75, 100]]}])
        result = wb_ground.guide(data)
        self.assertEqual(result["positions"][0]["percent"], [50, 33.33])

    def test_measured_reverse_views(self):
        # Two measured frames and the corresponding independent OpenCV projections.
        cases = [
            ([[190,315],[755,315],[914,475],[41,475]], [[899,482],[51,482],[223,322],[730,322]],
             [[[385,404],[502,412]],[[126,408],[232,401]]], [[52.25,66.09],[74.12,66.56]]),
            ([[256,338],[703,338],[831,486],[131,486]], [[833,488],[119,488],[251,348],[700,348]],
             [[[229,474],[260,455]],[[614,341],[657,346]]], [[66.81,66.12],[25.02,88.11]]),
        ]
        for source, target, soles, expected in cases:
            data = example(source=source, target=target, target_size=[960, 540],
                           objects=[{"name": n, "points": p} for n, p in zip(("woman", "man"), soles)])
            result = wb_ground.guide(data)
            self.assertEqual([o["percent"] for o in result["positions"]], expected)
            self.assertIn("midpoint between feet", result["prompt"])
            self.assertEqual(len(result["prompt"].splitlines()), 1)

    def test_no_partial_hint_or_extrapolation(self):
        for points in ([[100.1, 50], [30, 50]], [[50, 110]], [[10, -1]]):
            data = example()
            data["objects"].append({"name": "guard", "points": points})
            self.assertFallback(wb_ground.guide(data))

    def test_duplicate_sole_contacts(self):
        data = example(objects=[{"name": "guard", "points": [[50, 30], [50, 30]]}])
        self.assertFallback(wb_ground.guide(data))

    def test_unclear_geometry(self):
        shapes = [None, SQUARE[:3], SQUARE[::-1], SQUARE[:3] + [[100, 100]],
                  SQUARE[:2] + [[10, 10], [0, 100]], SQUARE[:2] + SQUARE[:1:-1],
                  [[0, 0], [50, 0], [100, 0], [0, 80]], [[0, 0], [100, 0], [90, .001], [1, .001]]]
        for corners in shapes:
            for side in ("source", "target"):
                with self.subTest(side=side, corners=corners):
                    self.assertFallback(wb_ground.guide(example(**{side: corners})))

    def test_bad_input(self):
        for size in ([0, 10], [100, 80], [True, 100], [100.5, 200], [], None):
            self.assertFallback(wb_ground.guide(example(target_size=size)))
        for points in ([], [None], [[0]], [[0, 0, 0]], SQUARE[:3], [[False, 1]], [["1", 1]],
                       [[float("inf"), 0]], [[0, float("nan")]], [[10**400, 0]]):
            self.assertFallback(wb_ground.guide(example(objects=[{"name": "pot", "points": points}])))
        for name in ("", " ", " POT ", "a\nb", None):
            data = example()
            data["objects"].append({"name": name, "points": [[10, 30]]})
            self.assertFallback(wb_ground.guide(data))
        for data in (None, {}, [], example(objects=[]), example(objects=[{}]), example(uncertain=True)):
            self.assertFallback(wb_ground.guide(data))

    def cli(self, contents):
        output = io.StringIO()
        with patch.object(Path, "read_text", return_value=contents), redirect_stdout(output):
            wb_ground.main(["measured.json"])
        return json.loads(output.getvalue())

    def test_cli_json(self):
        self.assertEqual(self.cli(json.dumps(example())), wb_ground.guide(example()))
        self.assertFallback(self.cli("{"))
        self.assertFallback(self.cli('{"target_size":[10,20],' + json.dumps(example())[1:]))

    def test_help_example(self):
        output = io.StringIO()
        with self.assertRaises(SystemExit) as exit_code, redirect_stdout(output):
            wb_ground.main(["--help"])
        self.assertEqual(exit_code.exception.code, 0)
        help_text = output.getvalue()
        result = self.cli(help_text[help_text.index("{"):help_text.rindex("}") + 1])
        self.assertEqual([o["percent"] for o in result["positions"]], [[53.08, 64.09], [72.16, 74.92]])


if __name__ == "__main__":
    unittest.main()
