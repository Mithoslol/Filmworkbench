"""Review decisions for a film. No backend calls or interactive prompts."""
import time

from wb_receipt import save, sha


def prepare(p, plan, st):
    """Keep immutable trial templates and existing projects on their original schema."""
    if 'voice_samples' in plan and type(plan['voice_samples']) is not bool:
        raise ValueError('voice_samples must be true or false')
    if not st.get('review_version') or plan.get('trial_join'):
        return
    if plan['mode'] == 'quality' and 'voice_samples' not in plan:
        raise ValueError('Restore voice_samples in the Quality project before approval')
    assign_ids(p, plan, 0)


def assign_ids(p, plan, revision):
    """An ID travels with the clip. Prompt, seed, length and pictures can change."""
    seen = set()
    changed = False
    for c, scene in enumerate(plan['scenes'], 1):
        for i, shot in enumerate(scene['shots'], 1):
            if 'clip_id' not in shot:
                shot['clip_id'] = f'r{revision}-{c}-{i}'
                changed = True
            uid = shot['clip_id']
            if not isinstance(uid, str) or not uid.strip() or uid in seen:
                raise ValueError('Keep unique clip_id strings. Omit clip_id on a new clip.')
            seen.add(uid)
    if changed:
        save(p / 'production.json', plan)


def voice_exception(plan, st, job):
    """Keep the first speaking clip free. A later debut needs a named reason."""
    if job[0] != 's1' or not st.get('review_version') or not plan.get('voice_samples'):
        return
    shot = plan['scenes'][job[1]]['shots'][job[2]]
    if 'voices' in shot and not isinstance(shot['voices'], list):
        raise ValueError('voices must be a list of sample paths')
    if shot.get('voices') != [] or '<d>' not in shot['prompt']:
        return
    first = next((s for c in plan['scenes'] for s in c['shots'] if '<d>' in s['prompt']), None)
    if shot is not first and not (isinstance(shot.get('voice_debut'), str) and shot['voice_debut'].strip()):
        raise ValueError('List the voice samples. If all speakers are new, name them in voice_debut for this clip.')


def layout(plan, ids):
    # Keep historical layouts byte-compatible. Changing a scene's adapter is
    # a logged replan, and existing S1 bindings still require a fresh scene.
    def scene_key(scene):
        clips = [s.get('clip_id') for s in scene['shots']] if ids else len(scene['shots'])
        if 's1_adapter' in scene:
            return dict(clips=clips, s1_adapter=scene['s1_adapter'])
        return clips
    return [scene_key(scene) for scene in plan['scenes']]


def changes(plan, st):
    initial = st['plan']['initial']
    ids = bool(st['plan'].get('clip_ids'))
    history = st.get('replans')
    before = history[-1]['after'] if history else layout(initial, ids)
    return before, layout(plan, ids), ids


def guard(p, plan, st, cmd):
    """Run before scheduling work, including run's early returns and stage changes."""
    if not st.get('plan'):
        return
    initial = st['plan']['initial']
    if st['plan']['sha'] != sha(p / 'plan.md'):
        raise ValueError('Approved story is fixed. Restore plan.md.')
    fixed = ('brief', 'family', 'review', 'mode', 's1_format', 's1_recipe', 'voice_samples',
             'trial_join', 'preview_hd', 'fast_route', 'image_route')
    for field in fixed:
        if ((field in initial) != (field in plan) or type(initial.get(field)) is not type(plan.get(field))
                or initial.get(field) != plan.get(field)):
            raise ValueError(f'{field} is fixed at plan approval. Restore its approved value.')
    if cmd in ('retry', 'replan'):
        return
    before, after, ids = changes(plan, st)
    if before != after:
        unit = 'clip IDs' if ids else 'clip counts'
        if any(isinstance(c, dict) for c in before + after):
            unit += ' or S1 adapter'
        raise ValueError(f'Changed {unit} by scene: {before} -> {after}. Restore the plan or use '
                         'replan PROJECT --note "reason and where the action went" before continuing.')


def replan(p, plan, st, note):
    """Called after the existing render and assembly bindings have been verified."""
    if not (note or '').strip():
        raise ValueError('Use --note to explain the change and what happens to the action.')
    before, after, ids = changes(plan, st)
    if before == after:
        raise ValueError('No change in clip order or scene boundaries to record. The S1 adapter is also unchanged.')
    if ids:
        assign_ids(p, plan, len(st.get('replans', [])) + 1)
        after = layout(plan, True)
    st.setdefault('replans', []).append(dict(before=before, after=after,
                                             note=note.strip(), at=time.time()))
    st.pop('delivered', None)


def open_issues(st):
    # A retry can set aside the take that proved a fix. Its resolution then
    # moves into retries with it. Never silently close an earlier observation.
    closed = set()
    for record in st['records'].values():
        decision = record.get('accepted')
        if isinstance(decision, dict):
            closed.update(decision.get('resolved', []))
    pending = []
    for issue in st.get('issues', []):
        if issue['id'] in closed:
            continue
        job = issue['job']
        source = st['records'].get(job, {})
        changed = job != 'plan' and (source.get('file_sha') != issue['sha']
                                     or source.get('id') != issue.get('attempt'))
        pending.append(dict(issue, recheck=changed))
    return pending


def record(st, job, decision, texts, resolved=()):
    if resolved:
        unknown = set(resolved) - {issue['id'] for issue in open_issues(st)}
        if unknown:
            raise ValueError(f'Not open: {sorted(unknown)}. Check status before resolving.')
        if not decision['note'].strip():
            raise ValueError('Explain the verified correction in --note.')
        decision['resolved'] = sorted(set(resolved))
    for text in texts:
        if not text.strip():
            raise ValueError('Describe each remaining issue.')
        issues = st.setdefault('issues', [])
        source = st['records'].get(job, {})
        issues.append(dict(id=len(issues) + 1, job=job, text=text.strip(),
                           by=decision['by'], at=decision['at'],
                           clip_id=source.get('binding', {}).get('shot', {}).get('clip_id'),
                           attempt=source.get('id'),
                           sha=source.get('file_sha', st['plan']['sha'])))


def handover(st):
    if 'delivered' in st:
        st['delivered']['open_issues'] = open_issues(st)
        st['delivered']['replans'] = st.get('replans', [])


def report(st):
    for change in st.get('replans', []):
        print('Replan:', change['note'])
    for issue in open_issues(st):
        source = issue['job']
        if issue['clip_id']:
            source += ' ' + issue['clip_id']
        if issue['recheck']:
            source += ', recheck after replacement'
        print(f"Open #{issue['id']} ({source}): {issue['text']}")
