"""Filmworkbench chain noise (MIT): run the installed Deno tiled sampler with noise that is fixed per scene.

The Deno sampler draws fresh noise for every latent it gets. Two links of one scene overlap by 56 frames; with fresh
noise the overlap would look different in each link. This node draws one noise field for the whole scene and hands
the Deno sampler the part that belongs to this link. Nothing else changes. No Deno code is copied here; ComfyUI and the Deno add-on are
GPL-3.0 and have to be installed separately.

Needs: https://github.com/Deno2026/comfyui-deno-custom-nodes (tested with 0baa7ab7949020bc92cb664cf42f89d19850ce9a)
"""
import nodes
import torch

DENO='DenoMiniMaxH3TiledSampler'


class _TorchWithChainNoise:
    """Passes everything to torch. The first randn for the video latent returns a slice of the scene's noise."""
    def __init__(self,shape,offset,total):
        self.shape=tuple(shape);self.offset=offset;self.total=total;self.used=0

    def __getattr__(self,name):return getattr(torch,name)

    def randn(self,*size,**kw):
        shape=tuple(size[0]) if len(size)==1 and not isinstance(size[0],int) else tuple(size)
        if self.used or shape!=self.shape:return torch.randn(*size,**kw)
        self.used+=1
        full=torch.randn((*shape[:2],self.total,*shape[3:]),**kw)
        return full[:,:,self.offset:self.offset+shape[2]].contiguous()


class FilmworkbenchChainTiledSampler:
    RETURN_TYPES=('LATENT',)
    FUNCTION='sample'
    CATEGORY='Filmworkbench'
    DESCRIPTION='Deno MiniMax H3 Tiled Sampler with one noise field for the whole scene.'

    @classmethod
    def INPUT_TYPES(cls):
        whole=lambda default:('INT',dict(default=default,min=0,max=100000))
        return dict(required=dict(model=('MODEL',),positive=('CONDITIONING',),latent=('LATENT',),sigmas=('SIGMAS',),
            seed=('INT',dict(default=0,min=0,max=0xffffffffffffffff)),tile_width=whole(1472),tile_height=whole(1216),
            overlap_x=whole(256),overlap_y=whole(256),
            noise_offset=('INT',dict(default=0,min=0,max=100000,tooltip='First latent token of this link in the scene.')),
            noise_total=('INT',dict(default=0,min=0,max=100000,tooltip='Latent tokens of the whole scene; 0 = plain Deno.'))))

    def sample(self,model,positive,latent,sigmas,seed,tile_width,tile_height,overlap_x,overlap_y,noise_offset,noise_total):
        deno=nodes.NODE_CLASS_MAPPINGS.get(DENO)
        if deno is None:raise RuntimeError('Install comfyui-deno-custom-nodes: node '+DENO+' is missing')
        try:scope=deno.sample.__func__.__globals__
        except AttributeError:scope={}
        if scope.get('torch') is not torch:
            raise RuntimeError('This Deno version is not supported. Use commit 0baa7ab7949020bc92cb664cf42f89d19850ce9a.')
        args=(model,positive,latent,sigmas,seed,tile_width,tile_height,overlap_x,overlap_y)
        if not noise_total:return self.result(deno.execute(*args))
        video=latent['samples'].unbind()[0]
        if noise_offset+video.shape[2]>noise_total:
            raise ValueError(f'noise_offset {noise_offset} + {video.shape[2]} tokens > noise_total {noise_total}')
        chain=_TorchWithChainNoise(video.shape,int(noise_offset),int(noise_total))
        scope['torch']=chain
        try:out=deno.execute(*args)
        finally:scope['torch']=torch
        if chain.used!=1:raise RuntimeError('Deno did not draw its noise as expected; result discarded')
        return self.result(out)

    @staticmethod
    def result(out):
        out=getattr(out,'result',out)
        if isinstance(out,dict):out=out['result']
        return (out[0],)


NODE_CLASS_MAPPINGS={'FilmworkbenchChainTiledSampler':FilmworkbenchChainTiledSampler}
NODE_DISPLAY_NAME_MAPPINGS={'FilmworkbenchChainTiledSampler':'Filmworkbench Deno Sampler (chain noise)'}
