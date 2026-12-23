"""Review aid. Positions and completed actions are observations by the reviewer.

Keep the reference on the accepted take so retry retires it with the decision.
The board samples actual delivered frames, never raw renders or model context.
"""
import json
import sys

from wb_fast import visible
from wb_recipe import reviewed
from wb_jobs import key
from wb_receipt import sha


def length(plan, job):
    shots = plan['scenes'][job[1]]['shots']
    if job[0] == 's1decode':
        return sum(visible(plan, i, s) for i, s in enumerate(shots))
    return visible(plan, job[2], shots[job[2]])


def mark_wide(plan, job, decision, frame):
    if not reviewed(plan, job) or type(frame) is not int or not 0 <= frame < length(plan, job):
        raise ValueError('--wide needs a visible frame in this take, starting at 0')
    decision['wide_frame'] = frame


def previous(plan, jobs, records, job):
    """Use narrative order. A scene retry can leave later scenes in records."""
    takes = [j for j in jobs[:jobs.index(job)] if reviewed(plan, j)]
    if not takes:
        return None, None
    prev = takes[-1]
    if not records.get(key(prev), {}).get('accepted'):
        return None, None
    # At a scene boundary the old view is evidence for the cut only.
    for j in reversed(takes):
        if j[1] != prev[1]:
            break
        decision = records[key(j)].get('accepted')
        if isinstance(decision, dict) and 'wide_frame' in decision:
            return prev, (j, decision['wide_frame'])
    return prev, None


def remind(plan, jobs, records, job):
    # A Fast scene is reviewed as a whole. Its first clip gets the reminder about the scene before.
    if not reviewed(plan, job) and (job[0] != 's1' or job[2]):
        return
    prev, wide = previous(plan, jobs, records, job)
    if not prev:
        if records.get(key(job), {}).get('file'):
            print('For movement, check cuts with continuity --job', key(job),
                  'and optionally mark a clear view with accept --wide FRAME.')
        return
    record = records[key(prev)]
    decision = record['accepted']
    note = decision.get('note') if isinstance(decision, dict) else None
    label = 'Same scene' if prev[1] == job[1] else 'Scene cut'
    print(f'{label} from {key(prev)}:', record.get('file', ''))
    line = ' '.join(str(note or 'Check the actual ending.').splitlines())
    encoding = getattr(sys.stdout, 'encoding', None) or 'utf-8'
    print('Previous review:', line.encode(encoding, 'backslashreplace').decode(encoding))
    if wide:
        print(f'Last marked view: {key(wide[0])}:{wide[1]} (visible frame, from 0)')
    if prev[1] != job[1]:
        print('For a returning storyline, check its own last view and elapsed time. Use --anchor to select it.')
        if not records.get(key(job)):
            print('If placement matters on a return, compare the opening with that accepted view before rendering.')
            print('Optional: tools/wb_ground.py for four matching corners on one plane. See docs/GROUND.md.')
        elif records[key(job)].get('file'):
            print('On a return, check placement at the first clear view, during movement and at the end.')
    print('Check what is already done and what remains. Compare rendered cuts with continuity --job', key(job))


def cut_pairs(diffs):
    """High motion and flashes can mimic a cut. These are viewing suggestions only."""
    from statistics import median
    cuts = []
    for i, d in enumerate(diffs):
        nearby = diffs[max(0, i-6):i+7]
        if d > max(12, 1.9 * median(nearby)) and d == max(nearby):
            cuts.append(i+1)
    return cuts


def similar_frame(gray, index):
    """Look 0.5 to 20 seconds back. A match suggests a comparison, never a verdict."""
    import numpy as np
    earlier = range(max(0, index - 20 * 24), index - 12)
    if not earlier:
        return None
    def distance(i):
        return float(np.abs(gray[index] - gray[i]).mean())
    before = distance(index - 1)
    if before > 3:
        best = min(earlier, key=distance)
        if distance(best) < 0.6 * before:
            return best
    return None


def read_take(path, count):
    import cv2
    frames, gray, diffs = [], [], []
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened() or abs(cap.get(cv2.CAP_PROP_FPS)-24) > 0.01:
            raise ValueError(f'Expected a readable 24 fps take: {path}')
        for i in range(count):
            ok, image = cap.read()
            if not ok:
                raise ValueError(f'Missing visible frame {i} in {path}')
            frames.append(cv2.resize(image, (256,144), interpolation=cv2.INTER_AREA))
            small = cv2.resize(image, (96,54), interpolation=cv2.INTER_AREA)
            if i:
                diffs.append(float(cv2.absdiff(small,last).mean()))
            last = small
            g = cv2.resize(image,(160,90),interpolation=cv2.INTER_AREA)
            gray.append(cv2.cvtColor(g,cv2.COLOR_BGR2GRAY).astype('float32'))
        if cap.read()[0]:
            raise ValueError(f'Unexpected extra frames in {path}')
    finally:
        cap.release()
    return frames, gray, cut_pairs(diffs)


def sheet(args, plan, records, jobs, pending):
    """Called under the project lock, after workbench.checked verified the active prefix."""
    try:
        import cv2
    except ImportError as exc:
        raise ValueError('The optional review sheet needs OpenCV (opencv-python). '
                         'You can compare the original videos without it.') from exc
    import numpy as np

    out = args.out
    meta = out.with_suffix('.json')
    if out.suffix.lower() != '.jpg' or out.exists() or meta.exists():
        raise ValueError('Choose a new .jpg path with no existing .json')
    prefix = jobs if pending is None else jobs[:jobs.index(pending)+1]
    takes = {key(j):j for j in prefix if reviewed(plan, j)}
    job = takes.get(args.job)
    if not job or not records.get(args.job, {}).get('file'):
        raise ValueError('Choose a verified take with a visible file (a clip, or s1decode-N for a scene in Fast)')
    prev, wide = previous(plan, jobs, records, job)
    if args.anchor:
        name, _, number = args.anchor.rpartition(':')
        if (name not in takes or jobs.index(takes[name]) >= jobs.index(job)
                or not records.get(name,{}).get('accepted')):
            raise ValueError('--anchor must name an earlier accepted take and frame')
        wide = takes[name], int(number)
    if wide and not 0 <= wide[1] < length(plan, wide[0]):
        raise ValueError('Reference outside visible frames')
    if any(not 0 < k < length(plan, job) for k in args.mark):
        raise ValueError('--mark needs the first visible frame after a cut inside this take')

    frames, sources, selected = {}, {}, set()
    history, order = [], []
    for j in dict.fromkeys([wide[0] if wide else None, prev, job]):
        if not j:
            continue
        name = key(j)
        r = records[name]
        n = length(plan,j)
        images, gray, cuts = read_take(r['file'],n)
        if sha(r['file']) != r['file_sha']:
            raise ValueError(f'Take changed while sampling {name}')
        frames[name] = images
        sources[name] = dict(file=r['file'], sha256=r['file_sha'], attempt=r.get('id'),
                             frames=n, cuts=cuts)
        if wide and j == wide[0]:
            selected.add((name,wide[1]))
        if j != prev and j != job:
            continue
        if j == job:
            offset = len(history)
        history.extend(gray)
        order.extend((name,k) for k in range(n))
        # Include the whole predecessor sparsely, its end more closely, and both
        # sides of actual candidate cuts, even for planned cuts in the prompt.
        wanted = set(range(0,n,8 if j == job else 24)) | {n-1}
        if j == prev:
            wanted.update(range(max(0,n-56),n,8))
        for k in cuts + (args.mark if j == job else []):
            wanted.update((k-1,k))
        selected.update((name,k) for k in wanted)

    similar = {}
    points = set(sources[args.job]['cuts'] + args.mark)
    if prev:
        points.add(0)
    for k in sorted(points):
        match = similar_frame(history, offset+k)
        if match is not None:
            earlier = order[match]
            selected.add(earlier)
            similar[k] = earlier

    samples = sorted(selected, key=lambda x: (list(sources).index(x[0]),x[1]))
    tiles = []
    for name,k in samples:
        tile = cv2.copyMakeBorder(frames[name][k],0,21,0,0,cv2.BORDER_CONSTANT)
        label = f'{name}   #{k}   {k/24:.2f}s'
        cv2.putText(tile,label,(5,159),0,.46,(235,235,235),1,cv2.LINE_AA)
        tiles.append(tile)
    while len(tiles)%5:
        tiles.append(np.zeros_like(tiles[0]))
    board = np.vstack([np.hstack(tiles[i:i+5]) for i in range(0,len(tiles),5)])
    ok, jpg = cv2.imencode('.jpg',board,[cv2.IMWRITE_JPEG_QUALITY,92])
    if not ok:
        raise ValueError('Cannot encode review sheet')
    with out.open('xb') as f:
        f.write(jpg)
    with meta.open('x',encoding='utf8') as f:
        json.dump(dict(job=args.job, sources=sources, samples=samples, fps=24,
                       anchor=[key(wide[0]),wide[1]] if wide else None,
                       manual=args.mark, similar=similar, sheet_sha=sha(out)),f,indent=2)
    print(out, 'cut candidates:',sources[args.job]['cuts'])
    print('Similar earlier views (check the action):',similar)
