#!/usr/bin/env python3
"""Make one picture with Qwen Image 2.1 in the local ComfyUI, from text or from reference pictures.

For start pictures, portraits and empty rooms. With --ref the same person or room can be kept (name them
<image1>, <image2> ... in the prompt). It never overwrites: each take gets its own file, with a .json beside it
that records the prompt, seed and models. Check the model's licence: docs/IMAGES.md.
"""
import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import auth  # noqa: E402  (its folder also holds picture.json, this computer's choice of models)

OFFICIAL = 'qwen_image_2.1_int8_convrot.safetensors'
TEXT_ENCODER = 'qwen3vl_8b_int8_convrot.safetensors'
VAE = 'qwen_image_2.1_vae_bf16.safetensors'


def call(url, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(url, data, {'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=90) as answer:
        return json.load(answer)


def saved():
    try:
        return json.loads((auth.home() / 'picture.json').read_text('utf8'))
    except (OSError, ValueError):
        return {}


def pick_model(wanted, installed):
    """The model to use: the one asked for, else the official name, else any installed Qwen Image 2.1."""
    if wanted:
        return wanted
    if OFFICIAL in installed:
        return OFFICIAL
    found = sorted(n for n in installed if 'qwen' in n.lower() and '2.1' in n.replace('_', '.'))
    if not found:
        raise ValueError(f'No Qwen Image 2.1 model in ComfyUI. Put {OFFICIAL} into models/diffusion_models, '
                         'or name yours with --model (docs/IMAGES.md)')
    return found[0]


def pick_turbo(wanted, installed):
    """The turbo LoRA: the one asked for, else any installed LoRA for Qwen Image 2.1 with turbo in its name."""
    if wanted:
        return wanted
    found = sorted(n for n in installed if 'turbo' in n.lower() and 'qwen' in n.lower() and '2.1' in n.replace('_', '.'))
    if not found:
        raise ValueError('No turbo LoRA for Qwen Image 2.1 in ComfyUI (models/loras). Leave --turbo out, '
                         'or name yours with --turbo-lora')
    return found[0]


def graph(prompt, model, text_encoder, vae, seed, width, height, steps, turbo=None, refs=()):
    g = {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': model, 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': text_encoder, 'type': 'qwen_image', 'device': 'default'}},
        '3': {'class_type': 'VAELoader', 'inputs': {'vae_name': vae}},
        '4': {'class_type': 'QwenImage21Cache', 'inputs': {'model': ['1', 0], 'device': 'auto', 'dtype': 'default'}},
        '5': {'class_type': 'TextEncodeQwenImage21', 'inputs': {'clip': ['2', 0], 'vae': ['3', 0], 'prompt': prompt,
              'negative_prompt': '', 'resolution': 2048 if refs else 1024}},
        '6': {'class_type': 'EmptyLatentImage', 'inputs': {'width': width, 'height': height, 'batch_size': 1}},
        '7': {'class_type': 'KSampler', 'inputs': {'model': ['4', 0], 'positive': ['5', 0], 'negative': ['5', 1],
              'latent_image': ['6', 0], 'seed': seed, 'steps': steps, 'cfg': 1, 'sampler_name': 'euler',
              'scheduler': 'simple', 'denoise': 1}},
        '8': {'class_type': 'VAEDecode', 'inputs': {'samples': ['7', 0], 'vae': ['3', 0]}},
        '9': {'class_type': 'SaveImage', 'inputs': {'images': ['8', 0], 'filename_prefix': 'filmworkbench_picture'}},
    }
    if turbo:
        g['10'] = {'class_type': 'LoraLoaderModelOnly',
                   'inputs': {'model': ['1', 0], 'lora_name': turbo, 'strength_model': 1.0}}
        g['4']['inputs']['model'] = ['10', 0]
    for i, name in enumerate(refs, 1):
        g[str(20 + i)] = {'class_type': 'LoadImage', 'inputs': {'image': name}}
        g['5']['inputs'][f'images.image_{i}'] = [str(20 + i), 0]
    return g


def inside(path, what):
    path = Path(path)
    path = (path if path.is_absolute() else ROOT / path).resolve()
    if ROOT not in path.parents:
        raise ValueError(f'{what} must be inside {ROOT}')
    return path


def target(out):
    path = inside(out, '--out')
    if path.suffix.lower() != '.png':
        raise ValueError('--out must end in .png')
    if path.exists():
        raise ValueError(f'{path.name} exists already. Every take gets its own name, for example {path.stem}_2.png')
    return path


def parser():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--prompt', required=True, help='what the picture shows, in English')
    p.add_argument('--out', required=True, help='new .png inside the Filmworkbench folder, e.g. projects/my-film/opening.png')
    p.add_argument('--ref', action='append', help='a reference picture inside the folder; repeat for more. <image1> is the first')
    p.add_argument('--seed', type=int, help='default: random; printed so a take can be repeated')
    p.add_argument('--width', type=int, default=2048)
    p.add_argument('--height', type=int, default=1152)
    p.add_argument('--turbo', action='store_true', help='8 steps with the turbo LoRA instead of 40: faster, rougher')
    p.add_argument('--steps', type=int, help='default: 40, or 8 with --turbo')
    p.add_argument('--turbo-lora', help='the LoRA --turbo uses; default: an installed Qwen Image 2.1 turbo LoRA')
    p.add_argument('--model', help='diffusion model name in ComfyUI')
    p.add_argument('--text-encoder', help=f'default: {TEXT_ENCODER}')
    p.add_argument('--vae', help=f'default: {VAE}')
    p.add_argument('--comfy-url', default=os.environ.get('FILMWORKBENCH_COMFY_URL') or 'http://127.0.0.1:8188')
    p.add_argument('--comfy-root', help='ComfyUI base directory; default: the one saved by setup')
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    out = target(a.out)
    refs = [inside(r, '--ref') for r in a.ref or []]
    for r in refs:
        if not r.is_file():
            raise ValueError(f'No reference picture at {r}')
    if len(refs) > 16:
        raise ValueError('At most 16 reference pictures')
    root = a.comfy_root
    if not root:
        try:
            root = json.loads((ROOT / '.workbench-setup.json').read_text('utf8')).get('comfy_root')
        except (OSError, ValueError):
            root = None
    if not root or not (Path(root) / 'output').is_dir() or not (Path(root) / 'input').is_dir():
        raise ValueError('Specify --comfy-root: the ComfyUI base directory containing input and output')
    root = Path(root)
    choice = saved()
    try:
        models = call(a.comfy_url + '/object_info/UNETLoader')['UNETLoader']['input']['required']['unet_name'][0]
    except urllib.error.URLError as exc:
        raise ValueError(f'ComfyUI at {a.comfy_url} is not reachable: {exc.reason}')
    model = pick_model(a.model or choice.get('model'), models)
    turbo = None
    if a.turbo:
        loras = call(a.comfy_url + '/object_info/LoraLoaderModelOnly')['LoraLoaderModelOnly']['input']['required']['lora_name'][0]
        turbo = pick_turbo(a.turbo_lora or choice.get('turbo_lora'), loras)
    names = []
    for r in refs:
        name = f'filmworkbench_refs/{hashlib.sha256(r.read_bytes()).hexdigest()[:16]}{r.suffix.lower()}'
        (root / 'input' / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(r, root / 'input' / name)
        names.append(name)
    seed = a.seed if a.seed is not None else random.randrange(1, 2**31)
    steps = a.steps or (8 if a.turbo else 40)
    used = dict(model=model, text_encoder=a.text_encoder or choice.get('text_encoder') or TEXT_ENCODER,
                vae=a.vae or choice.get('vae') or VAE)
    job = graph(a.prompt, used['model'], used['text_encoder'], used['vae'], seed, a.width, a.height, steps,
                turbo, names)
    try:
        sent = call(a.comfy_url + '/prompt', {'prompt': job})
    except urllib.error.HTTPError as exc:
        raise ValueError('ComfyUI refused the picture job. Are the models installed? ' + exc.read().decode()[:600])
    pid = sent['prompt_id']
    print(f'Picture job {pid}: {model}, {a.width}x{a.height}, {steps} steps, seed {seed}', flush=True)
    started = time.time()
    while True:
        found = call(f'{a.comfy_url}/history/{pid}').get(pid)
        if found and found.get('status', {}).get('completed') is not None:
            break
        if time.time() - started > 1800:
            raise ValueError("The picture job has not finished after 30 minutes. Look at ComfyUI's queue.")
        time.sleep(1)
    if found['status'].get('status_str') != 'success':
        raise ValueError('ComfyUI could not make the picture: ' + json.dumps(found['status'])[:1500])
    image = found['outputs']['9']['images'][0]
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / 'output' / image.get('subfolder', '') / image['filename'], out)
    record = dict(used, prompt=a.prompt, seed=seed, steps=steps, turbo=turbo, width=a.width, height=a.height,
                  refs=[r.relative_to(ROOT).as_posix() for r in refs], made=time.strftime('%Y-%m-%d %H:%M'))
    Path(f'{out}.json').write_text(json.dumps(record, indent=1, ensure_ascii=False), 'utf8')
    print(f'Saved {out.relative_to(ROOT).as_posix()} in {time.time() - started:.0f} s. Seed {seed}.')


if __name__ == '__main__':
    try:
        main()
    except ValueError as exc:
        sys.exit(f'Filmworkbench screen: {exc}')
