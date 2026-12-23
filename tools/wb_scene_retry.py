"""Scene-local retakes for a complete stage 1 preview, before refinement in Quality."""
from collections import Counter
import hashlib
import json
from pathlib import Path

from wb_jobs import binding, key
from wb_receipt import load, sha
import wb_recipe
import wb_review as review


MEDIA = ('.wav', '.flac', '.mp3', '.m4a', '.mp4', '.mov', '.mkv', '.webm')


def links(item, digest):
    """What a file was made from, as (path, hash). Portable receipts and existing project manifests both count."""
    bundle = Path(str(item) + '.provenance')
    docs = []
    receipt = bundle / 'receipt.json'
    if receipt.is_file():
        doc = load(receipt)
        docs.append((doc['output'] == digest, list(doc['inputs'].items())))
    for path in sorted(bundle.glob('*/manifest.json')):
        doc = load(path)
        docs.append((any(out['sha256'] == digest for out in doc['ausgaben']),
                     [(item.get('pfad', ''), item['sha256']) for item in doc['quellen']]))
    if docs and not any(fits for fits, _ in docs):
        raise ValueError('The receipt describes another version of ' + Path(item).name)
    return {pair for fits, pairs in docs if fits for pair in pairs}


def trace(p, name, digest, ours=()):
    """Follow an input back to where it came from. Ends at takes in `ours`, which the caller has already judged.

    Returns the hashes of everything it was made from, and those that prove nothing: other files of this film,
    and media that is missing or has changed since, unless its own receipt still explains this version."""
    found, loose, seen, todo = set(), set(), set(), [(p / name, digest)]
    while todo:
        for source, digest in links(*todo.pop()):
            path = Path(source)
            if (path, digest) in seen:      # a plain copy has the same hash, but a receipt of its own
                continue
            seen.add((path, digest))
            found.add(digest)
            if digest in ours:
                continue
            if not path.is_absolute() or path.resolve().is_relative_to(p.resolve()):
                loose.add(digest)
            bundle = Path(source + '.provenance')
            intact = path.is_absolute() and path.is_file() and sha(path) == digest
            if intact or path.is_absolute() and [*bundle.glob('receipt.json'), *bundle.glob('*/manifest.json')]:
                todo.append((path, digest))     # the receipt counts even if the copy itself is gone
            elif path.suffix.lower() in MEDIA:
                loose.add(digest)
    return found, loose


UNREADABLE = (OSError, ValueError, KeyError, TypeError, AttributeError)


def hashes(records):
    return {r.get(f) for r in records for f in ('file_sha', 'latent_sha')} - {None}


def discarded(st, scope=()):
    """Hashes of every take set aside so far, and of the jobs in scope that are about to be.

    A joint video or an assembled film only counts once a take in it was replaced. Making it again changes nothing."""
    records = st['records']
    stay = hashes(r for k, r in records.items() if k not in scope)
    result, replaced = set(), False
    for event in [{k: records[k] for k in scope}] + [e['records'] for e in reversed(st.get('retries', []))]:
        replaced |= any(k.startswith(('s1-', 's2-', 'fast-')) and hashes([r]) for k, r in event.items())
        for k, r in event.items():
            if k in ('preview', 'master', 'final4k') and not replaced:
                continue
            if r.get('parents') and set(r['parents']) <= stay:
                continue
            result |= hashes([r])
    return result - stay


def decodes(records):
    """Fast scenes with several clips: decode job -> scene number."""
    return {k: int(k.split('-')[1]) for k in records if k.startswith('s1decode-')}


def complete(plan, job, r):
    """An accepted take with everything it saves. The clips of a joint Fast scene have no video of their own."""
    fields = ('id', 'latent', 'latent_sha') if wb_recipe.joint(plan, job) else ('id', 'file', 'latent', 'file_sha', 'latent_sha')
    return bool(r.get('accepted')) and all(r.get(f) for f in fields)


def independent(p, records, keep, drop, removed):
    """A fixed picture is an input approved by the operator. Audio needs a known donor."""
    donors = {records[k].get('file_sha') for k in keep} - removed - {None}
    seen = set()
    for k in keep + drop:
        b = records[k]['binding']
        if 'shot' not in b:     # a joint decode has no pictures or voices of its own
            continue
        for name, digest in b['files']:
            voice = name in b['shot'].get('voices', [])
            if (name, digest, voice) in seen:
                continue
            seen.add((name, digest, voice))
            if digest in removed or 'runs' in (p / name).resolve().relative_to(p).parts:
                return 'clip used as an input'
            try:
                refs, loose = trace(p, name, digest, donors)
            except UNREADABLE:
                return 'unreadable source receipt'
            if voice and (not refs or refs & removed or loose):
                return 'replaced or unverified voice source'
            if not voice and (refs or (p / (name + '.provenance')).exists()):
                # No general proof for indirect crops, frame extracts or layered edits yet.
                return 'picture with a separate source chain'
    return None


def fingerprint(info):
    # Only a new seed and prompt are within scope. Replacements retain duration,
    # clip identity, voice files, references, model choice and scene position.
    data = dict(info, shot={k: v for k, v in info['shot'].items() if k not in ('seed', 'prompt')},
                dialogue='<d>' in info['shot']['prompt'])
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def verify(p, plan, st, jobs, active, unchanged):
    """Validate all retained takes even when the ordinary scheduler sees a hole first."""
    if not (wb_recipe.active(plan) and plan.get('finish', {}).get('repaired_audio') and mix_fits(plan, st)):
        detached(plan)
    expected = active['takes']
    if [key(j) for j in jobs if j[0] == 's1'] != list(expected):
        raise ValueError('Scene retry requires the original layout. Restore it or use --full-retry from the first affected take.')
    for job in jobs:
        if job[0] != 's1':
            continue
        name = key(job)
        saved = expected[name]
        current = binding(p, plan, job)
        if fingerprint(current) != saved['inputs']:
            raise ValueError('Changed scene retry input: ' + name)
        if 'proof' in saved and saved['proof'] != receipt_state(p, current):
            raise ValueError('Changed source receipt: ' + name)
        r = st['records'].get(name)
        if 'id' not in saved:  # a replacement, checked as usual by the scheduler
            continue
        if not r or not r.get('accepted') or r['binding'] != current or r.get('id') != saved['id']:
            raise ValueError('Changed retained take: ' + name)
        if 'reviews' in saved and saved['reviews'] != approvals(r):
            raise ValueError('Changed retained review: ' + name)
        for field in ('file', 'latent'):
            digest = saved[field + '_sha']
            if digest is None and field not in r:
                continue
            if r.get(field + '_sha') != digest or not unchanged(r[field], digest):
                raise ValueError('Changed retained output: ' + name)
    for name, saved in active.get('decodes', {}).items():
        r = st['records'].get(name)
        if saved is None:       # being made again from the same latents, protected again once accepted
            continue
        if not r or decoded(r) != saved or not unchanged(r['file'], r['file_sha']):
            raise ValueError('Changed retained scene: ' + name)


def receipt_state(p, info):
    """Pin supporting records as well as media while a hole exists in the timeline."""
    result = {}
    for name, _ in info['files']:
        bundle = p / (name + '.provenance')
        docs = [bundle/'receipt.json', *sorted(bundle.glob('*/manifest.json'))]
        result[name] = {str(f.relative_to(p)): sha(f) for f in docs if f.is_file()}
    return result


def approvals(r):
    return {k: r.get(k) for k in ('accepted', 'input_review')}


def decoded(r):
    """The reviewed video of a Fast scene that stays while another scene is made again."""
    return {k: r.get(k) for k in ('id', 'parents', 'file', 'file_sha', 'artifacts', 'accepted')}


def reopen(st, old, every=False):
    """Findings about a result that goes are open again, even if an approval that stays had closed them.

    A finding about an earlier version stays closed when only the same result is made again."""
    records = st['records']
    affected = {i['id'] for i in st.get('issues', []) if i['job'] in old
                and (every or i.get('attempt') == records.get(i['job'], {}).get('id'))}
    result = {}
    for k, r in records.items():
        decision = r.get('accepted')
        if k in old or not isinstance(decision, dict) or not affected.intersection(decision.get('resolved', [])):
            continue
        # Archive the exact earlier decision. Keep this take's approval, but transfer
        # obsolete resolutions to the retry history with the old take.
        result[k] = dict(id=r['id'], accepted=decision)
        r['accepted'] = dict(decision, resolved=[i for i in decision['resolved'] if i not in affected])
        active = st.get('scene_retry', {})
        if 'reviews' in active.get('takes', {}).get(k, {}):
            active['takes'][k]['reviews'] = approvals(r)
        protect(st, k)
    return result


def protect(st, name):
    """Guard the approved video of a scene that stays, again after it was made again."""
    active = st.get('scene_retry', {}).get('decodes', {})
    if name in active and st['records'][name].get('accepted'):
        active[name] = decoded(st['records'][name])


def clip(k, r):
    """A new clip in the same place starts at its first take. Older projects only know the place."""
    uid = r.get('binding', {}).get('shot', {}).get('clip_id')
    return ('id', uid) if uid else ('place', k)


def archived(st):
    """How many finished takes of each clip have been set aside."""
    return Counter(clip(k, r) for retry in st.get('retries', []) for k, r in retry['records'].items()
                   if k.startswith('s1-') and hashes([r]))


def check_limit(st, scope, *, full=False):
    attempts, records = archived(st), st['records']
    exhausted = [k for k in scope if k.startswith('s1-') and hashes([records.get(k, {})])
                 and sum(attempts[n] for n in {('place', k), clip(k, records[k])}) >= 2]
    if exhausted:
        why = ('--full-retry includes later scenes.' if full else
               'The limit applies to every clip this retry would set aside.')
        raise ValueError('Already three takes for ' + ', '.join(exhausted) + '. ' + why +
                         ' Saved progress is unchanged. Report the unresolved issue.')


def fallback(p, st, scope, reason, *, full=False):
    """Never use a voice or an extracted picture from a discarded donor unchanged."""
    check_limit(st, scope, full=full)
    records = st['records']
    removed = discarded(st, scope)
    ours = hashes(r for k, r in records.items() if k not in scope)
    stale = {}
    for k in scope:
        for name, digest in records[k].get('binding', {}).get('files', []):
            try:
                refs, _ = trace(p, name, digest, ours)
            except UNREADABLE:
                refs = removed
            if digest in removed or refs & removed:
                stale[name] = digest
    print('Normal retry:', reason, '- refresh dependent inputs before continuing.')
    if stale:
        print('Replace these inputs:', ', '.join(sorted(stale)))
    return scope, dict(fallback=reason, refresh=stale)


def prerequisites(p, plan, st, job):
    """Check a replaced donor before its consumer, then bind post-production to this edit."""
    history = [event for event in st.get('retries', []) if 'scene_retry' in event]
    if job[0] == 's1' and st.get('retries'):
        refresh = {}
        for event in history:
            refresh.update(event['scene_retry'].get('refresh', {}))
        stale = {digest for event in history for digest in event['scene_retry'].get('refresh', {}).values()}
        info = binding(p, plan, job)
        removed, ours = discarded(st), hashes(st['records'].values())
        for name, digest in info['files']:
            # A director may start from a frame of a rejected take. A voice from one never stays.
            voice = name in info['shot'].get('voices', [])
            if not voice and not stale:
                continue
            if digest in stale or digest in removed:
                raise ValueError('Refresh the sample or picture from the replacement take: ' + name)
            if not (p / (name + '.provenance')).exists():
                continue
            try:
                refs, _ = trace(p, name, digest, ours)
            except UNREADABLE as err:
                raise ValueError('Refresh the source receipt. It is unreadable or describes another version: ' + name) from err
            if refs & removed or not refs and name in refresh:
                raise ValueError('Refresh the source receipt for the new version, or cut the sample from a take '
                                 'that is still in the film: ' + name)
    finish = plan.get('finish', {})
    if job[0] == 'master' and finish.get('repaired_audio') and (
            history or finish.get('repaired_audio_preview_sha') or replaced(st)):
        preview = st['records'].get('preview', {}).get('file_sha')
        if not preview or finish.get('repaired_audio_preview_sha') != preview:
            raise ValueError('Renew the mix and bind finish.repaired_audio_preview_sha to this preview or use preview audio.')
    if job[0] == 'preview' and finish.get('repaired_audio') and wb_recipe.active(plan):
        if not mix_fits(plan, st):
            raise ValueError('Set finish.repaired_audio_preview_sha to the preview this mix was made for. '
                             'After a scene was replaced, make a new mix.')


def replaced(st):
    """Whether a stage 1 take was made again after there had been a whole film to mix."""
    film = False
    for event in st.get('retries', []):
        film = film or bool(event['records'].get('preview', {}).get('file'))
        if film and any(k.startswith('s1-') and hashes([r]) for k, r in event['records'].items()):
            return True
    return False


def mix_fits(plan, st):
    """Fast has no master. A repaired mix belongs to an earlier assembly of exactly these scenes."""
    digest = plan['finish'].get('repaired_audio_preview_sha')
    now = scene_videos(st['records'])
    films = [e['records'].get('preview', {}) for e in st.get('retries', [])] + [st['records'].get('preview', {})]
    return bool(digest) and any(r.get('file_sha') == digest and r.get('parents') == now for r in films)


def scene_videos(records):
    return [records[k]['file_sha'] for k in sorted(decodes(records), key=decodes(records).get)]


def route(p, plan, st, jobs, name, ordinary, unchanged, *, strict=False, full=False):
    """Default to a local repair only for a complete Quality preview before refinement."""
    if strict:
        return select(p, plan, st, jobs, name, ordinary, unchanged)
    records = st['records']
    active = st.get('scene_retry')
    if name == 'preview' or wb_recipe.active(plan) and name.startswith('s1decode-'):
        if name in (active or {}).get('decodes', {}):
            active['decodes'][name] = None
        return ordinary, None       # the takes stay as they are, also in the middle of a repair
    if active:
        # A reviewer may reject a replacement. Keep earlier approved replacements and
        # later independent scenes, but recheck every retained source before proceeding.
        if not full and name in active['takes'] and 'id' not in active['takes'][name]:
            detached(plan)
            verify(p, plan, st, jobs, active, unchanged)
            redone = [k for k in active['takes'] if 'id' not in active['takes'][k]]
            scenes = {int(k.split('-')[1]) for k in redone}
            joined = decodes(ordinary)
            scope = [k for k in ordinary if k == 'preview' or k in redone or joined.get(k) in scenes]
            check_limit(st, scope)
            return scope, dict(start=name, repeat=True)
        cancel(st, ordinary)
        return fallback(p, st, ordinary, 'restart during a scene repair', full=full)
    if name.startswith('s1-') and not records.get('preview', {}).get('file'):
        if any('scene_retry' in event for event in st.get('retries', [])):
            return fallback(p, st, ordinary, 'repair in progress without a complete preview', full=full)
        if plan['mode'] == 'quality' and not plan.get('trial_join') and not plan.get('preview_hd') and any(
                event['records'].get('preview', {}).get('file') for event in st.get('retries', [])):
            check_limit(st, ordinary, full=full)    # setting the preview aside doesn't lift the limit
    if (plan['mode'] != 'quality' or plan.get('trial_join') or plan.get('preview_hd')
            or not name.startswith('s1-') or not st.get('plan')
            or not records.get('preview', {}).get('file')
            or any(k != 'preview' and not k.startswith('s1-') and k not in decodes(records) for k in records)):
        return ordinary, None
    if full:
        return fallback(p, st, ordinary, 'full retry requested', full=True)
    takes = {key(j): j for j in jobs if j[0] == 's1'}
    before, after, _ = review.changes(plan, st)
    # Layout edits may have removed jobs from the new schedule. Use the old
    # order to find the earliest shared input or position that actually changed.
    prior = sorted((k for k in records if k.startswith('s1-')),
                   key=lambda k: tuple(map(int, k.split('-')[1:])))
    first = prior.index(name)
    reason = None
    if before != after or set(prior) != set(takes):
        reason = 'changed layout, record the change with replan'
    for i, k in enumerate(prior):
        old = records[k]
        if k not in takes or old.get('binding') != binding(p, plan, takes[k]):
            first = min(first, i)
            reason = reason or 'changed picture, voice or clip inputs'
        if k not in takes or name in takes and not goes(takes, name, k) and not complete(plan, takes[k], old):
            first = min(first, i)
            reason = reason or 'incomplete take'
    if reason:
        start = int(prior[first].split('-')[1])
        joined = [k for k, scene in decodes(records).items() if scene >= start]
        return fallback(p, st, prior[first:] + joined + ['preview'], reason)
    return select(p, plan, st, jobs, name, ordinary, unchanged)


def goes(takes, name, k):
    """A scene retry replaces this clip and the later ones of its scene. Their files may be damaged."""
    return takes[k][1] == takes[name][1] and takes[k][2] >= takes[name][2]


def detached(plan):
    """Say so before a take goes. Afterwards the old mix would only block the repair."""
    if plan.get('finish', {}).get('repaired_audio'):
        raise ValueError('Detach the old repaired soundtrack before a scene retry.')


def select(p, plan, st, jobs, name, ordinary, unchanged):
    """Return records to set aside and an audit entry. Never expand past the normal retry."""
    detached(plan)
    records = st['records']
    if (plan['mode'] != 'quality' or plan.get('trial_join') or plan.get('preview_hd')
            or st.get('scene_retry') or not records.get('preview', {}).get('file')):
        raise ValueError('Scene retry requires a normal Quality preview before refinement.')
    takes = {key(j): j for j in jobs if j[0] == 's1'}
    joined = decodes(records)
    planned = {key(j) for j in jobs if j[0] == 's1decode'}
    if name not in takes or set(records) != set(takes) | planned | {'preview'}:
        raise ValueError('Scene retry only supports completed S1 takes before refinement.')
    before, after, _ = review.changes(plan, st)
    if before != after:
        raise ValueError('Restore the shot sequence before a scene retry.')
    scene = takes[name][1]
    drop = [k for k in ordinary if k in takes and takes[k][1] == scene]
    keep = [k for k in takes if k not in drop]
    for k in keep:
        r = records[k]
        if not complete(plan, takes[k], r):
            raise ValueError('Incomplete take: ' + k)
    gone = [k for k in joined if joined[k] == scene]
    stay = [k for k in joined if joined[k] != scene]
    reason = independent(p, records, keep + stay, drop + gone, discarded(st, drop + gone))
    check_limit(st, ordinary if reason else drop)
    # Before taking anything out of service, check the unchanged production and its outputs.
    active = dict(start=name, takes={})
    for k in takes:
        r = records[k]
        active['takes'][k] = dict(inputs=fingerprint(r['binding']))
        if k in keep:           # the file of a take that goes may be damaged
            active['takes'][k].update(id=r['id'], file_sha=r.get('file_sha'), latent_sha=r['latent_sha'])
    verify(p, plan, st, jobs, active, unchanged)
    if reason:
        return fallback(p, st, ordinary, reason)
    # An approval on another clip may have closed a finding about the old version.
    reopened = reopen(st, drop + gone + ['preview'], every=True)
    for k in takes:
        saved = active['takes'][k]
        saved['proof'] = receipt_state(p, records[k]['binding'])
        if k in keep:
            saved['reviews'] = approvals(records[k])
    active['decodes'] = {k: decoded(records[k]) for k in stay}
    st['scene_retry'] = active
    print('Scene retry:', ', '.join(drop + gone), 'and preview. Recheck both scene boundaries and sound.')
    return drop + gone + ['preview'], dict(start=name, kept=[k for k in keep if k in ordinary],
                                    reopen=reopened)


def cancel(st, old):
    """A plain retry during a repair must not leave unguarded later clips behind."""
    active = st.pop('scene_retry')
    suffix = False
    for k in active['takes']:
        suffix |= k == active['start']
        if suffix and k in st['records'] and k not in old:
            old.append(k)
    scenes = {int(k.split('-')[1]) for k in old if k.startswith('s1-')}
    old.extend(k for k, scene in decodes(st['records']).items() if scene in scenes and k not in old)
