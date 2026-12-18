"""One FFmpeg credit filter for the preflight and both film runners."""
import os
import re
from pathlib import Path


def credit_filter():
    text = "drawtext=text='MiniMax H3'"
    if os.name == 'nt':
        # Some Windows FFmpeg builds crash when fontconfig has no default.
        # Use the system font directly and escape the drive colon for drawtext.
        font = Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'Fonts' / 'arial.ttf'
        if re.fullmatch(r"[a-zA-Z]:/[a-zA-Z0-9_ ./-]+", font.as_posix()) and font.is_file():
            text += ":fontfile='" + font.as_posix().replace(':', r'\:') + "'"
    return text
