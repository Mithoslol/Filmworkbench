"""The Fast recipe: stage 1 of Quality with fewer steps at the final size.

Fast shares its graphs, schedule, reviews and film rules with Quality. This file holds everything that differs.
A change to the shared graphs in rezepte/production.json reaches both. test_recipe.py lists the differences,
so a change that should reach only one of them has to be made here.
"""
import wb_latent

NAME='fast-v1'
FORMAT='1344x768'
STEPS=4
FINISH={'gain_db','repaired_audio','repaired_audio_preview_sha','score'}     # sound options, applied when the film is assembled
CONTEXT=22      # repeated frames at the start of each continuation, 56 in Quality

def active(plan):return plan.get('s1_recipe')==NAME

def plan_fields():
    """What init writes into a new Fast project."""
    return dict(mode='quality',stage=1,s1_recipe=NAME,s1_format=FORMAT,voice_samples=True)

def context(plan):return CONTEXT if active(plan) else wb_latent.KONTEXT_BILDER

def joint(plan,job):
    """A Fast scene becomes video in one piece, also with a single clip. Its clips save latents only."""
    return active(plan) and job[0]=='s1'

def reviewed(plan,job):
    """The jobs a person or reviewer looks at in stage 1: clips in Quality, whole scenes in Fast."""
    if job[0]=='s1decode':return active(plan)
    return job[0] in ('s1','fast') and not joint(plan,job)

def validate(plan):
    if 's1_recipe' in plan and plan['s1_recipe']!=NAME:raise ValueError(f's1_recipe must be {NAME}, or leave it out for Quality')
    if not active(plan):
        if plan.get('s1_format')==FORMAT:raise ValueError(f'{FORMAT} belongs to Fast. Start a Fast project with init --mode fast.')
        return
    if plan['mode']!='quality' or plan.get('s1_format')!=FORMAT:raise ValueError(f'Fast needs mode quality and s1_format {FORMAT}. Use init --mode fast.')
    if plan.get('uhd') or plan.get('stage')!=1:
        raise ValueError('Fast ends with its own 1080p file. It has no stage 2 or 3. For those start the film in Quality.')
    if plan.get('trial_join') or plan.get('defer_s2_decode'):raise ValueError('trial_join and defer_s2_decode belong to Quality')
    extra=set(plan.get('finish',{}))-FINISH
    if extra:raise ValueError(f'Fast does not use finish.{sorted(extra)[0]}. It knows: '+', '.join(sorted(FINISH)))

def apply(g,number):
    """Turn a Quality stage 1 graph into Fast. Everything not named here stays shared."""
    first=number==1
    lora,attention=('5','7') if first else ('5t','7t')
    from wb_graph import GRAPHS
    g[lora]['inputs']['lora_name']=GRAPHS['s11']['5']['inputs']['lora_name']
    g['shift']=dict(class_type='MiniMaxH3SigmaShift',inputs=dict(model=[lora,0],shift_video=12.,shift_audio=2.))
    g[attention]['inputs']['model']=['shift',0]
    g['12']['inputs']['sampler_name']='lcm'
    g['13']['inputs'].update(scheduler='simple',steps=STEPS)
    for k in ('s1_raw_trim','s1_raw_video','s1_raw_save'):g.pop(k)      # a second, untrimmed copy nobody reads
    if first:return g
    g['mc1']['inputs']['context_length']=str(CONTEXT)
    g['15']['inputs'].update(sigmas=['13',0],latent_image=['40',1])
    for k in ('st1','ks_front','ks_g1'):g.pop(k)
    return g

def without_opening(g):
    """The start picture is optional in Fast: the empty view in refs can set the scene by itself."""
    g['14']['inputs']['conditioning']=['40',0]
    g.pop('ag1')
    g.pop('sl1')
    return g

def convert(graphs):
    """The saved Quality templates of setup and doctor, as Fast would send them."""
    for g in graphs:
        if '40' in g and ('5' in g or '5t' in g):apply(g,1 if '5' in g else 2)
    return graphs
