"""One password for the parts of the screen that can run anything: the chat and the handoff commands.

The password lives outside the Filmworkbench folder, so /api/file can never hand it out. The page is plain HTTP:
someone who can watch the network traffic could still read it.
"""
import hashlib
import hmac
import os
import secrets
from pathlib import Path

COOKIE = 'filmworkbench'


def home():
    return Path(os.environ.get('FILMWORKBENCH_SCREEN_HOME') or Path.home() / '.config' / 'filmworkbench-screen')


def password_file():
    return home() / 'password'


def password():
    """The saved password; made on first use, readable by its owner only."""
    path = password_file()
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as out:
            out.write(secrets.token_urlsafe(18) + '\n')
    value = path.read_text().strip()
    if len(value) < 8:
        raise RuntimeError(f'The password in {path} is shorter than 8 characters')
    return value


def token():
    """What the browser keeps instead of the password. A new password ends all logins."""
    return hmac.new(password().encode(), b'filmworkbench-screen-cookie', hashlib.sha256).hexdigest()


def same(a, b):
    return hmac.compare_digest(str(a or '').encode(), str(b or '').encode())


def allowed(cookies, headers):
    return same(cookies.get(COOKIE), token()) or same(headers.get('x-screen-password'), password())
