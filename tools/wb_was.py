"""One optional, pinned stage-1 adapter. The director chooses per scene, in Quality and Fast."""
from pathlib import Path

import wb_recipe
from wb_receipt import sha

CHOICE = 'was-1.0'
FILE = 'minimax_h3_singularity_v3_lora_r16_bf16.safetensors'
SIZE = 155133616
SHA256 = 'cfbf31d37ae93398388054679e5412fb12c55c2192e6bc5e603c6489849d86f8'
HYBRID = 'minimax_h3_hybrid_fl2va_ref2va_b25-49-int8.safetensors'
LOADER = 'LoraLoaderModelOnly'


def validate(plan):
    scenes = plan['scenes']
    if 's1_adapter' in plan or any('s1_adapter' in shot for scene in scenes for shot in scene['shots']):
        raise ValueError('Set s1_adapter on a scene only, never on a clip or the whole film.')
    for scene in scenes:
        if 's1_adapter' not in scene:
            continue
        if scene['s1_adapter'] != CHOICE:
            raise ValueError('Use s1_adapter="was-1.0" or omit the field for Hybrid.')
        if plan['mode'] != 'quality' or plan.get('trial_join') or not (
                plan.get('s1_format') == '960x544' or wb_recipe.active(plan)):
            raise ValueError('WAS needs Fast or 960x544 Quality, outside the short trial.')
        mapping = plan.get('models', {})
        if str(mapping.get(HYBRID, HYBRID)).replace('\\', '/').split('/')[-1] != HYBRID:
            raise ValueError('WAS requires the b25-49 Hybrid base.')
        if mapping.get(FILE, FILE) != FILE:
            raise ValueError('Use the verified WAS file directly in models/loras.')


def binding():
    return dict(name=CHOICE, file=FILE, sha256=SHA256, strength=1.0)


def inject(graph, number):
    """Apply exactly once, between Hybrid and the speed LoRA (DMAD, or Turbo-8 in a Quality continuation)."""
    target = '5' if number == 1 else '5t'
    node = graph.get(target, {})
    if ('testlora' in graph or '40' not in graph or number < 1
            or graph.get('1', {}).get('inputs', {}).get('unet_name') != HYBRID
            or node.get('class_type') != LOADER or node['inputs'].get('model') != ['1', 0]):
        raise ValueError('WAS needs the original Hybrid S1 loader order.')
    graph['testlora'] = dict(class_type=LOADER, inputs=dict(
        model=['1', 0], lora_name=FILE, strength_model=1.0))
    node['inputs']['model'] = ['testlora', 0]


def preflight(plan, graphs):
    """Use the same input paths for a planned check as for a real submission."""
    selected = [s for s in plan.get('scenes', []) if s.get('s1_adapter') == CHOICE]
    if selected:
        for graph in graphs:
            if '40' in graph and '5' in graph:
                inject(graph, 1)
            elif '40' in graph and '5t' in graph and any(len(s['shots']) > 1 for s in selected):
                inject(graph, 2)


def inventory(root, info):
    """Offline checks verify bytes. Only the live loader can confirm availability."""
    result = dict(ready=False, verified=False, file='models/loras/' + FILE)
    if not root:
        return dict(result, reason='No local ComfyUI root to verify WAS.')
    path = Path(root) / 'models' / 'loras' / FILE
    try:
        if not path.is_file():
            return dict(result, reason='WAS is not installed in models/loras.')
        if path.stat().st_size != SIZE or sha(path) != SHA256:
            return dict(result, reason='WAS file failed size or SHA-256 verification.')
    except OSError:
        return dict(result, reason='Cannot read the local WAS file.')
    result['verified'] = True
    if info is None:
        return dict(result, reason='WAS file verified. Repeat with --online to check the loader.')
    schema = info.get(LOADER, {}).get('input', {})
    fields = {**schema.get('required', {}), **schema.get('optional', {})}
    spec = fields.get('lora_name', [])
    options = spec[0] if spec and isinstance(spec[0], list) else (
        spec[1].get('options', []) if len(spec) > 1 and isinstance(spec[1], dict) else [])
    names = [x.get('key') if isinstance(x, dict) else x for x in options or []]
    if FILE not in names or not {'model', 'strength_model'} <= fields.keys():
        return dict(result, reason='WAS is not offered by the local ComfyUI model-only loader.')
    return dict(result, ready=True)


def check_selected(state, online):
    if not state['verified'] or (online and not state['ready']):
        raise ValueError(state['reason'] + ' Use Hybrid for a new scene or restore the same adapter before continuing.')

