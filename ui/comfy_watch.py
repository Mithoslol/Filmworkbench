"""Listen to ComfyUI's websocket for step progress and live preview pictures.

Filmworkbench queues its graphs without a client_id. ComfyUI then sends progress and previews to every
connected socket, so listening is enough: nothing is queued or changed from here.
"""
import base64
import json
import struct
import subprocess
import threading
import time
import uuid
from urllib.parse import urlencode, urlparse

try:
    from websockets.exceptions import ConnectionClosed
    from websockets.sync.client import connect
except ImportError:          # the server reports this; tests of other parts don't need it
    connect = None
    ConnectionClosed = OSError


def decode_binary(msg):
    """(mime, base64 picture, metadata) of a preview frame, or None for other binary messages."""
    if len(msg) < 8:
        return None
    (etype,) = struct.unpack('>I', msg[:4])
    if etype == 1:                                   # PREVIEW_IMAGE: image type, then the picture
        (itype,) = struct.unpack('>I', msg[4:8])
        return ('image/png' if itype == 2 else 'image/jpeg', base64.b64encode(msg[8:]).decode(), {})
    if etype == 4:                                   # PREVIEW_IMAGE_WITH_METADATA
        (mlen,) = struct.unpack('>I', msg[4:8])
        try:
            meta = json.loads(msg[8:8 + mlen].decode())
        except ValueError:
            meta = {}
        return (meta.get('image_type') or 'image/jpeg', base64.b64encode(msg[8 + mlen:]).decode(), meta)
    return None


class ComfyWatch:
    """state is what the dock shows. resolve(prompt_id) names the Filmworkbench job, or returns None."""

    def __init__(self, url, emit, resolve=lambda prompt_id: None):
        self.url = url
        self.emit = emit
        self.resolve = resolve
        self.client_id = 'filmworkbench-ui-' + uuid.uuid4().hex[:8]
        self.state = dict(connected=False, error=None, queue=None, prompt_id=None, job=None, node=None,
                          node_type=None, value=None, max=None, started=None, step_times=[], last=None)
        self.preview = None
        self._stop = threading.Event()

    def ws_url(self):
        u = urlparse(self.url)
        scheme = {'http': 'ws', 'https': 'wss'}.get(u.scheme, u.scheme)
        return u._replace(scheme=scheme, path='/ws', query=urlencode({'clientId': self.client_id})).geturl()

    def public(self):
        s = {k: v for k, v in self.state.items() if k != 'step_times'}
        times = self.state['step_times']
        if len(times) > 1:
            s['step_s'] = (times[-1] - times[0]) / (len(times) - 1)
            if self.state['max'] and self.state['value'] is not None:
                s['eta'] = s['step_s'] * (self.state['max'] - self.state['value'])
        return s

    def _publish(self):
        self.emit('comfy', self.public())

    # ------------------------------------------------------------------ messages
    def handle(self, message):
        if isinstance(message, (bytes, bytearray)):
            found = decode_binary(bytes(message))
            if found:
                mime, data, meta = found
                self.preview = dict(mime=mime, b64=data, node=meta.get('node_id') or self.state['node'],
                                    prompt_id=meta.get('prompt_id') or self.state['prompt_id'],
                                    job=self.state['job'], at=time.time())
                self.emit('preview', self.preview)
            return
        try:
            event = json.loads(message)
        except ValueError:
            return
        kind, data = event.get('type'), event.get('data') or {}
        s = self.state
        s['last'] = time.time()
        if kind == 'status':
            s['queue'] = ((data.get('status') or {}).get('exec_info') or {}).get('queue_remaining')
            # A job sent without client_id (as Filmworkbench does) announces no end: an empty queue is the end.
            if s['queue'] == 0 and s['prompt_id'] and not s.get('finished'):
                self._end('finished')
                return
        elif kind == 'execution_start':
            self._begin(data.get('prompt_id'))
        elif kind == 'executing':
            if data.get('prompt_id') and data.get('prompt_id') != s['prompt_id']:
                self._begin(data['prompt_id'])
            node = data.get('node')
            if node is None:
                self._end('finished')
                return
            if node != s['node']:
                s.update(node=node, value=None, max=None, step_times=[])
                s['node_type'] = self._node_type(node)
        elif kind == 'progress':
            if data.get('prompt_id') and data.get('prompt_id') != s['prompt_id']:
                self._begin(data['prompt_id'])
            if data.get('node') and data.get('node') != s['node']:
                s.update(node=data['node'], step_times=[])
                s['node_type'] = self._node_type(data['node'])
            s.update(value=data.get('value'), max=data.get('max'))
            s['step_times'] = (s['step_times'] + [time.time()])[-30:]
        elif kind == 'kj_preview_override':
            if data.get('image'):
                self.preview = dict(mime=data.get('mime') or 'image/jpeg', b64=data['image'],
                                    node=str(data.get('node_id')), prompt_id=s['prompt_id'], job=s['job'],
                                    at=time.time())
                self.emit('preview', self.preview)
            if data.get('step') is not None:
                s.update(value=data.get('step'), max=data.get('total'))
        elif kind == 'execution_success':
            self._end('finished')
            return
        elif kind == 'execution_error':
            s['error'] = f"{data.get('node_type')}: {str(data.get('exception_message', '')).strip()[:500]}"
            self._end('failed')
            return
        elif kind == 'execution_interrupted':
            self._end('interrupted')
            return
        else:
            return
        self._publish()

    def _begin(self, prompt_id):
        found = self.resolve(prompt_id) if prompt_id else None
        self.state.update(prompt_id=prompt_id, job=found, node=None, node_type=None, value=None, max=None,
                          started=time.time(), step_times=[], error=None, finished=None)
        self.preview = None

    def _end(self, how):
        self.state.update(finished=how, node=None, node_type=None, value=None, max=None, step_times=[])
        self._publish()

    def _node_type(self, node):
        job = self.state.get('job') or {}
        return (job.get('nodes') or {}).get(str(node))

    # ------------------------------------------------------------------ connection
    def run(self):
        delay = 1
        while not self._stop.is_set():
            if connect is None:
                self.state.update(connected=False, error='Python package websockets is missing')
                self._publish()
                return
            try:
                with connect(self.ws_url(), max_size=64 * 1024 * 1024, open_timeout=10) as ws:
                    self.state.update(connected=True, error=None)
                    self._publish()
                    delay = 1
                    while not self._stop.is_set():
                        try:
                            self.handle(ws.recv(timeout=2))
                        except TimeoutError:
                            continue
            except (OSError, ConnectionClosed, TimeoutError) as exc:
                self.state.update(connected=False, error=f'ComfyUI at {self.url} is not reachable: {exc}'[:300])
            except Exception as exc:  # keep listening whatever one message did
                self.state.update(connected=False, error=f'{type(exc).__name__}: {exc}'[:300])
            self._publish()
            self._stop.wait(delay)
            delay = min(delay * 2, 30)

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()

    def stop(self):
        self._stop.set()


def gpu_stats():
    """Memory and use of each NVIDIA card, or None without nvidia-smi."""
    try:
        rows = subprocess.check_output(
            ['nvidia-smi', '--query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu',
             '--format=csv,noheader,nounits'], text=True, timeout=10, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    cards = []
    for row in rows.strip().splitlines():
        parts = [p.strip() for p in row.split(',')]
        if len(parts) < 5:
            continue
        def num(x):
            try:
                return float(x)
            except ValueError:
                return None
        cards.append(dict(name=parts[0], used_mb=num(parts[1]), total_mb=num(parts[2]), util=num(parts[3]),
                          temp=num(parts[4])))
    return cards
