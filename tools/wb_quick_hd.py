"""Export an accepted stage 1 film on the CPU, outside the render schedule."""
from pathlib import Path
import time
import uuid

from wb_receipt import ff, load, probe, sha


# Both stage 1 sizes are close to 16:9. Preserve proportions and trim the edges.
FILTER = ('scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,'
          'crop=1920:1080,setsar=1,cas=0.5')


def current(state):
    """Return only an intact export of the currently accepted preview."""
    hd = state.get('quick_hd')
    preview = state['records'].get('preview', {})
    if not hd or not preview.get('accepted'):
        return None
    try:
        if (hd['source_id'], hd['source_sha'], hd['filter']) != (preview['id'], preview['file_sha'], FILTER):
            return None
        receipt = load(Path(hd['file'] + '.provenance') / 'receipt.json')
        if (receipt['inputs'] == {preview['file']: preview['file_sha']}
                and receipt['output'] == hd['file_sha'] == sha(hd['file'])):
            return hd
    except (OSError, ValueError, KeyError, TypeError):
        pass  # The optional copy can be made again. Leave the originals alone.
    return None


def export(project, state, frames):
    """Called with the project locked, after the usual story and input checks."""
    preview = state['records'].get('preview', {})
    if not preview.get('accepted'):
        raise ValueError('Quick HD needs a reviewed and accepted stage 1 film (preview).')
    existing = current(state)
    if existing:
        return existing
    start = time.monotonic()
    source = Path(preview['file'])
    result = project / 'runs' / uuid.uuid4().hex / 'quick-hd.mp4'
    result.parent.mkdir(parents=True)
    ff('-i', source, '-map', '0:v:0', '-map', '0:a:0', '-vf', FILTER,
       '-c:v', 'libx264', '-threads', '6', '-preset', 'fast', '-crf', '16',
       '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', result)
    probe(result, frames, 1920, 1080)
    receipt = load(Path(str(result) + '.provenance') / 'receipt.json')
    if receipt['inputs'] != {str(source): preview['file_sha']}:
        raise ValueError('The stage 1 file changed during Quick HD export. Check the preview.')
    return dict(file=str(result), file_sha=receipt['output'], source_id=preview['id'],
                source_sha=preview['file_sha'], filter=FILTER, elapsed_s=time.monotonic() - start)
