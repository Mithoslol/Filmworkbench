"""Transcribe the actual export on CPU. Supply a trusted local openai-whisper checkpoint."""
import argparse,sys
from pathlib import Path
from wb_receipt import sha,save

def pauses(transcript,duration,least=2.0):
    """Stretches without speech, from 0 to the end. Word times can be up to a second off."""
    words=[w for s in transcript.get('segments',[]) for w in s.get('words',[])]
    ends=[0]+[w['end'] for w in words];starts=[w['start'] for w in words]+[duration]
    return [[round(a,2),round(b,2)] for a,b in zip(ends,starts) if b-a>=least]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path)
    p.add_argument('--weights',type=Path,required=True)
    p.add_argument('--language',required=True)
    p.add_argument('--report',type=Path,required=True)
    a=p.parse_args()
    if not a.weights.is_file() or a.report.exists():raise ValueError('Missing weights or existing report')
    import torch
    import whisper
    torch.set_num_threads(2)
    model=whisper.load_model(str(a.weights.resolve()),device='cpu')
    audio=whisper.load_audio(str(a.video))
    result=model.transcribe(audio,language=a.language,word_timestamps=True,
                            condition_on_previous_text=False,fp16=False)
    gaps=pauses(result,len(audio)/16000)
    save(a.report,dict(file_sha=sha(a.video),language=a.language,transcript=result,pauses=gaps))
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    print(result['text'])
    for start,end in gaps:print(f'Silence {end-start:.1f} s, from {start} to {end}')

if __name__=='__main__':main()
