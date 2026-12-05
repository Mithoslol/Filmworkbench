"""Transcribe the actual export on CPU. Supply a trusted local openai-whisper checkpoint."""
import argparse
from pathlib import Path
from wb_receipt import sha,save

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
    result=model.transcribe(str(a.video),language=a.language,word_timestamps=True,
                            condition_on_previous_text=False,fp16=False)
    save(a.report,dict(file_sha=sha(a.video),language=a.language,transcript=result))
    print(result['text'])

if __name__=='__main__':main()
