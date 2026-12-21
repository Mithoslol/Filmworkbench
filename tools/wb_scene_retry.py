"""Scene-local retakes for a complete Quality preview before refinement."""
from collections import Counter
import hashlib
import json

from wb_jobs import binding, key
from wb_receipt import load, sha
import wb_review as review


def sources(p, name, digest):
    """Recognize portable receipts and existing project manifests. Never follow source paths."""
    bundle = p / (name + '.provenance')
    result = set()
    receipt = bundle / 'receipt.json'
    if receipt.is_file():
        doc = load(receipt)
        if doc['output'] == digest:
            result.update(doc['inputs'].values())
    for path in bundle.glob('*/manifest.json'):
        doc = load(path)
        if any(out['sha256'] == digest for out in doc['ausgaben']):
            result.update(item['sha256'] for item in doc['quellen'])
    return result


def independent(p, records, keep, drop):
    """A fixed picture is an input approved by the operator. Audio needs a known donor."""
    removed = {records[k][field] for k in drop for field in ('file_sha', 'latent_sha')}
    donors = {records[k]['file_sha'] for k in keep} - removed
    seen = set()
    for k in keep + drop:
        b = records[k]['binding']
        for name, digest in b['files']:
            voice = name in b['shot'].get('voices', [])
            if (name, digest, voice) in seen:
                continue
            seen.add((name, digest, voice))
            if digest in removed or 'runs' in (p / name).resolve().relative_to(p).parts:
                return 'clip used as an input'
            try:
                refs = sources(p, name, digest)
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                return 'unreadable source receipt'
            if voice and (not refs or not refs <= donors):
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
    if plan.get('finish', {}).get('repaired_audio'):
        raise ValueError('Detach the old repaired soundtrack before a scene retry.')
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
            if r.get(field + '_sha') != digest or not unchanged(r[field], digest):
                raise ValueError('Changed retained output: ' + name)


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


def check_limit(st, scope, *, full=False):
    attempts = Counter(k for retry in st.get('retries', []) for k, v in retry['records'].items()
                       if v.get('file_sha'))
    exhausted = [k for k in scope if k.startswith('s1-') and attempts[k] >= 2
                 and st['records'].get(k, {}).get('file_sha')]
    if exhausted:
        why = ('--full-retry includes later scenes.' if full else
               'The limit applies to every clip this retry would set aside.')
        raise ValueError('Already three takes for ' + ', '.join(exhausted) + '. ' + why +
                         ' Saved progress is unchanged. Report the unresolved issue.')


def fallback(p, st, scope, reason, *, full=False):
    """Never use a voice or an extracted picture from a discarded donor unchanged."""
    check_limit(st, scope, full=full)
    records = st['records']
    removed = {records[k].get(f) for k in scope for f in ('file_sha', 'latent_sha')} - {None}
    stale = {}
    for k in scope:
        for name, digest in records[k].get('binding', {}).get('files', []):
            try:
                refs = sources(p, name, digest)
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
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
    if not history:
        return
    if job[0] == 's1':
        stale = {digest for event in history
                 for digest in event['scene_retry'].get('refresh', {}).values()}
        if stale:
            removed = {r[field] for event in history for r in event['records'].values()
                       for field in ('file_sha', 'latent_sha') if field in r}
            for name, digest in binding(p, plan, job)['files']:
                if digest in stale:
                    raise ValueError('Refresh the sample or picture from the replacement take: ' + name)
                if (p / (name + '.provenance')).exists():
                    try:
                        refs = sources(p, name, digest)
                    except (OSError, KeyError, ValueError, TypeError, AttributeError) as err:
                        raise ValueError('Unreadable source receipt: ' + name) from err
                    if refs & removed or (not refs and any(
                            name in event['scene_retry'].get('refresh', {}) for event in history)):
                        raise ValueError('Refresh the source receipt for the new version: ' + name)
    finish = plan.get('finish', {})
    if job[0] == 'master' and finish.get('repaired_audio'):
        preview = st['records'].get('preview', {}).get('file_sha')
        if not preview or finish.get('repaired_audio_preview_sha') != preview:
            raise ValueError('Renew the mix and bind finish.repaired_audio_preview_sha to this preview or use preview audio.')


def route(p, plan, st, jobs, name, ordinary, unchanged, *, strict=False, full=False):
    """Default to a local repair only for a complete Quality preview before refinement."""
    if strict:
        return select(p, plan, st, jobs, name, ordinary, unchanged)
    records = st['records']
    active = st.get('scene_retry')
    if active:
        # A reviewer may reject a replacement. Keep earlier approved replacements and
        # later independent scenes, but recheck every retained source before proceeding.
        if not full and name in active['takes'] and 'id' not in active['takes'][name]:
            verify(p, plan, st, jobs, active, unchanged)
            scope = [k for k in ordinary if k == 'preview' or
                     (k in active['takes'] and 'id' not in active['takes'][k])]
            check_limit(st, scope)
            return scope, dict(start=name, repeat=True)
        cancel(st, ordinary)
        return fallback(p, st, ordinary, 'restart during a scene repair', full=full)
    if name.startswith('s1-') and not records.get('preview', {}).get('file') and any(
            'scene_retry' in event for event in st.get('retries', [])):
        return fallback(p, st, ordinary, 'repair in progress without a complete preview', full=full)
    if (plan['mode'] != 'quality' or plan.get('trial_join') or plan.get('preview_hd')
            or not name.startswith('s1-') or not st.get('plan')
            or not records.get('preview', {}).get('file')
            or any(k != 'preview' and not k.startswith('s1-') for k in records)):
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
        if not old.get('accepted') or not all(old.get(f) for f in ('id', 'file', 'latent', 'file_sha', 'latent_sha')):
            first = min(first, i)
            reason = reason or 'incomplete take'
    if reason:
        return fallback(p, st, prior[first:] + ['preview'], reason)
    return select(p, plan, st, jobs, name, ordinary, unchanged)


def select(p, plan, st, jobs, name, ordinary, unchanged):
    """Return records to set aside and an audit entry. Never expand past the normal retry."""
    records = st['records']
    if (plan['mode'] != 'quality' or plan.get('trial_join') or plan.get('preview_hd')
            or st.get('scene_retry') or not records.get('preview', {}).get('file')):
        raise ValueError('Scene retry requires a normal Quality preview before refinement.')
    takes = {key(j): j for j in jobs if j[0] == 's1'}
    if name not in takes or set(records) != set(takes) | {'preview'}:
        raise ValueError('Scene retry only supports completed S1 takes before refinement.')
    before, after, _ = review.changes(plan, st)
    if before != after:
        raise ValueError('Restore the shot sequence before a scene retry.')
    scene = takes[name][1]
    drop = [k for k in ordinary if k in takes and takes[k][1] == scene]
    keep = [k for k in takes if k not in drop]
    for k in takes:
        r = records[k]
        if not r.get('accepted') or not all(r.get(v) for v in ('id', 'file', 'latent', 'file_sha', 'latent_sha')):
            raise ValueError('Incomplete take: ' + k)
    reason = independent(p, records, keep, drop)
    check_limit(st, ordinary if reason else drop)
    # Before taking anything out of service, check the unchanged production and its outputs.
    active = dict(start=name, takes={})
    for k in takes:
        r = records[k]
        active['takes'][k] = dict(inputs=fingerprint(r['binding']), id=r['id'],
                                  file_sha=r['file_sha'], latent_sha=r['latent_sha'])
    verify(p, plan, st, jobs, active, unchanged)
    if reason:
        return fallback(p, st, ordinary, reason)
    for k in drop:
        active['takes'][k] = dict(inputs=active['takes'][k]['inputs'])
    # An approval on another clip may have closed a finding about the old version.
    affected = {i['id'] for i in st.get('issues', []) if i['job'] in drop + ['preview']}
    reopen = {}
    for k in keep:
        decision = records[k]['accepted']
        resolved = decision.get('resolved', [])
        if affected.intersection(resolved):
            # Archive the exact earlier decision. Keep this clip's approval, but
            # transfer obsolete resolutions to the retry history with the old take.
            reopen[k] = dict(id=records[k]['id'], accepted=decision)
            records[k]['accepted'] = dict(decision, resolved=[i for i in resolved if i not in affected])
    for k in takes:
        saved = active['takes'][k]
        saved['proof'] = receipt_state(p, records[k]['binding'])
        if k in keep:
            saved['reviews'] = approvals(records[k])
    st['scene_retry'] = active
    print('Scene retry:', ', '.join(drop), 'and preview. Recheck both scene boundaries and sound.')
    return drop + ['preview'], dict(start=name, kept=[k for k in keep if k in ordinary],
                                    reopen=reopen)


def cancel(st, old):
    """A plain retry during a repair must not leave unguarded later clips behind."""
    active = st.pop('scene_retry')
    suffix = False
    for k in active['takes']:
        suffix |= k == active['start']
        if suffix and k in st['records'] and k not in old:
            old.append(k)
