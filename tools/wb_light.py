"""Local Pi seam equalization. Only call across actual first-frame continuations."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

import av
import cv2
import numpy as np

import wb_receipt as provenance

KNOTS=(0,2,5,8,12,18,24,34)
IDENT=np.arange(256,dtype=np.float32)
cv2.setNumThreads(2)


def planes(f):
    if f.format.name!="yuv420p":
        raise ValueError("Expected 8-bit yuv420p")
    return [np.frombuffer(p,np.uint8).reshape(p.height,p.line_size)[:,:p.width] for p in f.planes]


def mini(frame):
    return [cv2.resize(a,(252,144),interpolation=cv2.INTER_AREA) for a in planes(frame)]


def match(reference,current):
    """Robust per-channel response of corresponding pixels. No full-clip histogram matching."""
    b,a=current[0],reference[0]
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    # Estimate motion on contrast-normalised copies. Fit tone on the original Y'CbCr values.
    flow=dis.calc(cv2.equalizeHist(b),cv2.equalizeHist(a),None)
    yy,xx=np.indices(b.shape,dtype=np.float32)
    x,y=xx+flow[:,:,0],yy+flow[:,:,1]
    warped=[cv2.remap(v,x,y,cv2.INTER_LINEAR) for v in reference]
    valid=(x>=1)&(x<b.shape[1]-2)&(y>=1)&(y<b.shape[0]-2)
    valid &= (np.abs(warped[0].astype(float)-b)<36)
    for c in (1,2):valid &= np.abs(warped[c].astype(float)-current[c])<17
    quality=float(valid.mean())
    curves=[]
    for c in range(3):
        src=current[c][valid].astype(float)
        dst=warped[c][valid].astype(float)
        bins=np.array([17,24,32,45,64,88,119,154,191,221,234] if not c
                      else [48,75,95,106,115,122,128,134,141,150,161,183,216])
        ix=np.digitize(src,(bins[1:]+bins[:-1])/2)
        centers,delta=[],[]
        for j in range(len(bins)):
            keep=ix==j
            if keep.sum()<80:continue
            diffs=dst[keep]-src[keep]
            med=np.median(diffs)
            mad=np.median(np.abs(diffs-med))
            if mad>(9 if not c else 6):continue
            robust=diffs[np.abs(diffs-med)<=max(2,2.5*mad)]
            centers.append(float(np.mean(src[keep])))
            delta.append(float(robust.mean()))
        if len(centers)<2:
            curves.append(IDENT.copy())
        else:
            bound=24 if not c else 13
            d=np.interp(IDENT,[0,*centers,255],[0,*np.clip(delta,-bound,bound),0])
            d=cv2.GaussianBlur(d.reshape(1,-1),(21,1),4).ravel()
            # Compression noise and specular colours must not invert the local response.
            curves.append(np.maximum.accumulate(IDENT+d).clip(0,255))
    return np.array(curves),quality


def correct(raw,lut):
    return [cv2.LUT(v,np.rint(t).clip(0,255).astype("uint8")) for v,t in zip(raw,lut)]


def plan(samples,reference,mode="adaptive",chroma="adaptive"):
    luts,confidence=[],[]
    for idx in KNOTS:
        table,quality=match(reference,samples[idx])
        if idx==0 and quality<.88:
            raise ValueError("No reliable shared frame at seam. Split at the camera cut.")
        if quality<.8:table=luts[-1]
        luts.append(table)
        confidence.append(round(quality,3))
    tables=np.array(luts)
    if mode=="step":
        tables[:]=tables[0]
    else:
        # A short transition near the start settles to ONE curve for the rest of the shot.
        # Light changes from subsequent action therefore remain intact.
        settled=np.median(tables[-3:],axis=0)
        tables[-1]=settled
    if chroma=="seam":
        # During a head turn, the neck and cheek are not interchangeable colour samples.
        tables[:,1:]=tables[0,1:]
    elif chroma=="reveal":
        delta=tables[0,1:]-IDENT
        for j,idx in enumerate(KNOTS):
            t=min(1,idx/18.)
            tables[j,1:]=IDENT+delta*(1-t*t*(3-2*t))
    elif chroma=="none":
        tables[:,1:]=IDENT
    elif chroma!="adaptive":
        raise ValueError("Unknown colour matching mode")
    return tables,confidence


def lookup(tables,i):
    if i>=KNOTS[-1]:return tables[-1]
    k=np.searchsorted(KNOTS,i,side="right")-1
    f=(i-KNOTS[k])/(KNOTS[k+1]-KNOTS[k])
    return tables[k]*(1-f)+tables[k+1]*f


def avframe(raw):
    y,u,v=raw
    stacked=np.concatenate((y,u.reshape(-1,y.shape[1]),v.reshape(-1,y.shape[1])),axis=0)
    out=av.VideoFrame.from_ndarray(stacked,format="yuv420p")
    out.colorspace=1
    out.color_range=1
    return out


def guide(rows):
    """Project the last original frame back to the light of this chain's opening."""
    target=None
    for row in rows:
        with av.open(row["movie"]) as src:
            samples={}
            for i,f in enumerate(src.decode(video=0)):
                if i in KNOTS:samples[i]=mini(f)
            assert i==239
            tables,_=plan(samples,target or samples[0])
            full=correct(planes(f),tables[-1])
            end=avframe(full)
            target=mini(end)
    return end.reformat(format="rgb24",src_colorspace="ITU709").to_ndarray().astype(np.float32)


def stream_hash(movie,stream="a"):
    return subprocess.check_output(["ffmpeg","-v","error","-i",str(movie),"-map","0:"+stream+":0",
                                    "-c","copy","-f","hash","-hash","sha256","-"]).decode().strip()


def sizes(frames,requested,reset):
    counts=list(requested or [240])
    if not all(type(n) is int and n>KNOTS[-1] for n in counts):
        raise ValueError("Each segment must contain at least 35 frames")
    if len(counts)==1:
        counts*=frames//counts[0]
    if not counts or sum(counts)!=frames or any(k<0 or k>=len(counts) for k in reset):
        raise ValueError("Shot lengths or reset positions disagree with the source")
    return counts


def detail_luma(y):
    """Modestly raise local contrast within existing extrema. Leave flat areas alone."""
    blur=cv2.GaussianBlur(y,(5,5),1.05)
    d=np.arange(256,dtype=np.float32)-128
    gain=np.minimum(4,.40*np.maximum(0,np.abs(d)-2))*np.sign(d)
    code=cv2.addWeighted(y,1,blur,-1,128)
    shift=cv2.LUT(code,np.rint(gain+128).astype('uint8'))
    boosted=cv2.addWeighted(y,1,shift,1,-128)
    return cv2.min(cv2.dilate(y,None),cv2.max(cv2.erode(y,None),boosted))


def render(source,dest,mode="adaptive",smooth=0,reset=(0,),lengths=None,detail=False,chroma="adaptive"):
    t=time.perf_counter()
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():raise FileExistsError(dest)
    report={"mode":mode,"smooth_frames":smooth,"reset":reset,"source":str(source),"shots":[]}
    if detail:report["detail"]="limited local contrast on Y only, max 4 units"
    report["chroma"]=chroma
    prev=None
    with av.open(str(source)) as src,av.open(str(dest),"w",options={"movflags":"+faststart"}) as out:
        v,a=src.streams.video[0],src.streams.audio[0]
        assert v.average_rate==24
        if v.codec_context.colorspace!=1 or v.codec_context.color_range!=1:
            raise ValueError("Expected limited-range BT.709")
        counts=sizes(v.frames,lengths,reset)
        report["frame_counts"]=counts
        stream=out.add_stream("libx264",rate=24,options={"crf":"16","preset":"veryfast",
            "x264-params":"colorprim=bt709:transfer=bt709:colormatrix=bt709"})
        stream.width,stream.height=v.width,v.height
        stream.pix_fmt="yuv420p"
        stream.codec_context.thread_count=8
        snd=out.add_stream_from_template(a)
        count=block=offset=0
        for packet in src.demux(v,a):
            if packet.stream==a:
                if packet.dts is not None:
                    packet.stream=snd
                    out.mux(packet)
                continue
            for f in packet.decode():
                if count-offset==counts[block]:
                    offset=count
                    block+=1
                i=count-offset
                if abs(float(f.time)-count/24)>.001:
                    raise ValueError("Expected continuous 24 fps with zero start time")
                count+=1
                if i==0:
                    buf=[]
                    if block in reset:prev=None
                buf.append(f)
                if i<KNOTS[-1]:continue
                if i==KNOTS[-1]:
                    samples={k:mini(buf[k]) for k in KNOTS}
                    tables,confidence=plan(samples,mini(prev) if prev is not None else samples[0],mode,chroma)
                    report["shots"].append(dict(index=block,confidence=confidence,
                       y_delta=np.round(tables[:,0,[20,48,96,150]]-IDENT[[20,48,96,150]],2).tolist()))
                for j,frame in enumerate(buf,start=i+1-len(buf)):
                    raw=correct(planes(frame),lookup(tables,j))
                    if prev is not None and smooth and j<smooth:
                        # Fade only local texture residuals where both images agree spatially.
                        if j==0:
                            residue=[np.clip(b.astype(np.int16)-a.astype(np.int16),-12,12)
                                     for a,b in zip(raw,planes(prev))]
                        factor=.70*(1-j/smooth)**2
                        raw=[np.rint(np.clip(a+d*factor,0,255)).astype('uint8') for a,d in zip(raw,residue)]
                    # Never propagate the optional finish into the next match.
                    if j==counts[block]-1:prev=avframe(raw)
                    if detail:raw[0]=detail_luma(raw[0])
                    img=avframe(raw)
                    img.pts=offset+j
                    for coded in stream.encode(img):out.mux(coded)
                buf=[]
        assert count==v.frames
        for coded in stream.encode():out.mux(coded)
    assert stream_hash(dest)==stream_hash(source)
    with av.open(str(dest)) as out:
        assert out.streams.video[0].frames==count and out.streams.video[0].average_rate==24
    report.update(seconds=time.perf_counter()-t,frames=count,sound_sha256=stream_hash(source))
    dest.with_suffix(".json").write_text(json.dumps(report,indent=2),"utf8")
    if not provenance.post(str(dest),[str(source)],report,script=__file__,werkzeug="Pi-H3 seam match"):
        raise RuntimeError("Missing provenance")
    print(dest,round(report["seconds"],2),flush=True)



KURVE={'klassenmitte': [8.0, 24.0, 40.0, 56.0, 72.0, 88.0, 104.0, 120.0, 136.0, 152.0, 168.0, 184.0, 200.0, 216.0, 232.0, 248.0], 'median': [-2.681778907775879, -7.464684009552002, -7.312051296234131, -6.95318341255188, -5.8082873821258545, -4.561128377914429, -4.015087962150574, -3.100827932357788, -3.092137932777405, -2.3749297857284546, -0.2918449491262436, 2.133849322795868, 1.9658905267715454, 0.5190017819404602, -0.5579109191894531, -0.3470870926976204]}
BAND_GAIN=(1.18,1.21,1.16,1.09)
CHROMA_GAIN=1.09
TON_STAERKE=0.85
def luma(x):
    return x @ np.array([0.2126, 0.7152, 0.0722], np.float32)

def vorhalt2(rgb, band=BAND_GAIN, chroma=CHROMA_GAIN, ton=TON_STAERKE):
    y = luma(rgb)
    g = [y] + [cv2.GaussianBlur(y, (0, 0), s) for s in (1, 2, 4, 8)]
    y2 = g[4] + sum((g[i] - g[i + 1]) / band[i] for i in range(4))
    out = np.clip(rgb + (y2 - y)[..., None], 0, 255)
    cen, med = np.array(KURVE["klassenmitte"]), np.array(KURVE["median"], float)
    ok = ~np.isnan(med)
    delta = np.interp(np.arange(256), cen[ok], med[ok]) * ton
    out = np.clip(out - delta[np.clip(luma(out), 0, 255).astype(int)][..., None], 0, 255)
    yp = luma(out)[..., None]
    return np.clip(yp + (out - yp) / chroma, 0, 255)

def bands(frame,phase=False):
    y=planes(frame)[0]
    low=cv2.GaussianBlur(y,(13,13),2.6) if phase else cv2.GaussianBlur(y,(7,7),1.45)
    return low,cv2.addWeighted(y,1,low,-1,128)


def combine(frame,a,b,c,enabled,idx=0):
    y,u,v=planes(frame)
    if not enabled:return avframe((y,u,v))
    if enabled=="phase":
        edge=(0,1,5,9,13)
        prev,nxt=idx%17 in edge,(idx+1)%17 in edge
        if not prev and not nxt:return avframe((y,u,v))
        if not prev:a=b
        if not nxt:c=b
    # Compare local coarse structure. Preserve pronounced motion / lips / moving edges.
    change=cv2.max(cv2.absdiff(a[0],b[0]),cv2.absdiff(c[0],b[0]))
    change=cv2.blur(change,(7,7))
    limits=[7,7,6,5,3,1] if enabled=="phase" else [5,5,4,3,2,1]
    radius=cv2.LUT(change,np.uint8(limits+[0]*250))
    avg=cv2.addWeighted(a[1],.5,c[1],.5,0)
    w=.68 if enabled=="phase" else .48
    delta=cv2.addWeighted(avg,w,b[1],-w,128)
    out=cv2.addWeighted(y,1,delta,1,-128)
    return avframe((cv2.max(cv2.subtract(y,radius),cv2.min(out,cv2.add(y,radius))),u,v))


def run(source,name,enabled,shots=((240,0),),active=None):
    """Each shot is (visible frames, first raw DWD frame). Never filter across a cut."""
    phases=[]
    if active is not None and not set(active)<=set(range(len(shots))):
        raise ValueError("Unknown shot")
    for n,(count,offset) in enumerate(shots):
        if count<3 or offset<0:raise ValueError("Invalid shot plan")
        phases.extend([None,*range(offset+1,offset+count-1),None]
                      if active is None or n in active else [None]*count)
    dest=Path(name)
    dest.mkdir()
    movie=dest/'shot01.mp4'
    start=time.perf_counter()
    with av.open(source) as src,av.open(movie,'w',options={'movflags':'+faststart'}) as out:
        video,audio=src.streams.video[0],src.streams.audio[0]
        assert video.average_rate==24 and video.codec_context.colorspace==1 and video.codec_context.color_range==1
        assert video.frames==len(phases)
        stream=out.add_stream('libx264',rate=24,options={'crf':'13','preset':'veryfast',
            'x264-params':'colorprim=bt709:transfer=bt709:colormatrix=bt709'})
        stream.width,stream.height=video.width,video.height
        stream.pix_fmt='yuv420p'
        stream.codec_context.thread_count=6
        snd=out.add_stream_from_template(audio)
        idx=0
        def send(f):
            nonlocal idx
            f.pts=idx
            idx+=1
            for pk in stream.encode(f):out.mux(pk)
        last=None
        for pk in src.demux(video,audio):
            if pk.stream==audio:
                if pk.dts is not None:
                    pk.stream=snd
                    out.mux(pk)
                continue
            for f in pk.decode():
                pos=idx+int(last is not None)
                needed=any(k is not None for k in phases[max(pos-1,0):pos+2])
                c=bands(f,enabled=="phase") if enabled and needed else None
                if last is not None:
                    send(combine(last,a,b,c,enabled if phases[idx] is not None else False,phases[idx]))
                    a=b
                else:a=c
                b=c
                last=f
        send(avframe(planes(last)))
        assert idx==video.frames
        for pk in stream.encode():out.mux(pk)
    assert stream_hash(movie)==stream_hash(source)
    report=dict(seconds=time.perf_counter()-start,filter=enabled,frames=idx,shots=shots,active=active)
    assert provenance.post(str(movie),[str(source)],report,script=__file__,werkzeug='Zeitlicher Texturvergleich')
    (dest/'filter.json').write_text(json.dumps(report),'utf8')
    print(name,report)
