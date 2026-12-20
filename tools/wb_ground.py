"""Optional placement hints for a still image from a new camera angle."""

import argparse
import json
import math
from pathlib import Path


def _point(value):
    if not (isinstance(value, list) and len(value) == 2 and
            all(type(n) in (int, float) and math.isfinite(n) and n >= 0 for n in value)):
        raise ValueError("Each point needs two finite, nonnegative pixel coordinates.")
    return tuple(map(float, value))


def _area(a, b, c):
    """Signed double area of a triangle."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])


class _View:
    """Project a physical rectangle (unit square) to four ordered image corners."""

    def __init__(self, corners, label):
        if not isinstance(corners, list) or len(corners) != 4:
            raise ValueError(f"{label} needs four corners in perimeter order.")
        self.corners = [_point(p) for p in corners]
        a, b, c, d = self.corners
        turns = [_area(a, b, c), _area(b, c, d), _area(c, d, a), _area(d, a, b)]
        span = max(max(axis) - min(axis) for axis in zip(*self.corners))
        # Reject crossed, concave or nearly flat marks in either winding.
        limit = max(1.0, span, 1e-4 * span * span)
        if not all(math.isfinite(t) for t in turns) or not (
                all(t >= limit for t in turns) or all(t <= -limit for t in turns)):
            raise ValueError(f"{label} needs four distinct, clearly separated convex corners.")
        self.det = turns[3]
        # In the basis AB, AD the fourth constraint C fixes both perspective weights.
        self.s = turns[2] / turns[1]
        self.t = turns[0] / turns[1]

    def floor(self, point):
        a, b, _, d = self.corners
        x = _area(a, point, d) / self.det
        y = _area(a, b, point) / self.det
        w = 1 - x - y + x / self.s + y / self.t
        if w > 0:
            u, v = x / self.s / w, y / self.t / w
            if all(-1e-10 <= n <= 1 + 1e-10 for n in (u, v)):
                return u, v
        raise ValueError("A contact falls outside the marked source area.")

    def image(self, u, v):
        a, b, _, d = self.corners
        w = 1 - u - v + self.s * u + self.t * v
        return [p + (self.s * u * (q - p) + self.t * v * (r - p)) / w
                for p, q, r in zip(a, b, d)]


def _project(data):
    if not isinstance(data, dict) or set(data) != {"source", "target", "target_size", "objects"}:
        raise ValueError("Expected source, target, target_size and objects.")
    size = data["target_size"]
    if not (isinstance(size, list) and len(size) == 2 and all(type(n) is int and n > 0 for n in size)):
        raise ValueError("target_size needs positive integer width and height in pixels.")
    source = _View(data["source"], "Source")
    target = _View(data["target"], "Target")
    if (source.det > 0) != (target.det > 0):
        raise ValueError("Opposite winding would mirror the view. Check corner correspondence.")
    if any(x > size[0] or y > size[1] for x, y in target.corners):
        raise ValueError("Target corners must lie within the target frame.")
    if not isinstance(data["objects"], list) or not data["objects"]:
        raise ValueError("Supply at least one object.")
    positions, phrases, names = [], [], set()
    for obj in data["objects"]:
        if not isinstance(obj, dict) or set(obj) != {"name", "points"}:
            raise ValueError("Each object needs a name and points.")
        name, points = obj["name"], obj["points"]
        if not (isinstance(name, str) and name.isprintable() and name.strip()):
            raise ValueError("Use a nonempty, single-line object name.")
        name = " ".join(name.split())
        if name.casefold() in names:
            raise ValueError("Use distinct object names.")
        names.add(name.casefold())
        if not isinstance(points, list) or len(points) not in (1, 2):
            raise ValueError("Supply one base point or two sole contacts per object.")
        # Check each foot before averaging. A midpoint in the image would bias depth.
        contacts = [source.floor(_point(p)) for p in points]
        if len(contacts) == 2 and contacts[0] == contacts[1]:
            raise ValueError("The two sole contacts must be distinct.")
        pixel = target.image(*(sum(axis) / len(contacts) for axis in zip(*contacts)))
        x, y = [100 * (p / n) for p, n in zip(pixel, size)]
        if not all(-1e-8 <= n <= 100 + 1e-8 for n in (x, y)):
            raise ValueError("The projection is outside the target frame.")
        # A corner on the image boundary can be a few ulps below zero.
        x, y = max(0.0, x), max(0.0, y)
        positions.append({"name": name, "percent": [round(x, 2), round(y, 2)]})
        mark = "midpoint between feet" if len(points) == 2 else "base"
        phrases.append(f"{name} ({mark}) at about ({x:.1f}% across, {y:.1f}% down)")
    prompt = "From the left and top of the full target frame, place " + ", ".join(phrases) + "."
    return {"ok": True, "positions": positions, "prompt": prompt}


def _fallback(reason):
    return {"ok": False, "positions": [], "prompt": "", "reason": f"{reason} Use normal staging."}


def guide(data):
    """Return one complete still-image hint or an empty hint for normal staging."""
    try:
        return _project(data)
    except ValueError as exc:
        return _fallback(str(exc))
    except ArithmeticError:
        return _fallback("Unstable geometry or unsupported pixel range.")


def _unique_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON field.")
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Measure [x,y] in pixels from the top left of each view.
Use the four corners of one flat rectangle, in perimeter order in both
views. Match the same physical corner at each index, even for a 180-degree
turn. Check the landmarks yourself. No camera turn is inferred.
In the accepted source view give one base point or two grounded sole
points per subject. Use normal staging if the marks are uncertain.

Example with a 180-degree turn
{"source":[[0,0],[100,0],[100,100],[0,100]],
 "target":[[900,470],[60,470],[220,310],[740,310]],"target_size":[960,540],
 "objects":[{"name":"woman","points":[[40,66],[50,70]]},
            {"name":"chest","points":[[20,30]]}]}

Read JSON on stdout. Only add the prompt to the still-image request if
ok is true. Invalid data gives an empty prompt and a reason, exit 0.""")
    parser.add_argument("file", type=Path, help="UTF-8 JSON file with measured points")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.file.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_keys)
    except (OSError, ValueError, RecursionError) as exc:
        result = _fallback(f"Cannot read the input JSON ({exc}).")
    else:
        result = guide(data)
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
