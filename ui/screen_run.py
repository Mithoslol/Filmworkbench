#!/usr/bin/env python3
"""Run a command through the running screen and wait for it. The agents in the chat window use this.

    python ui/screen_run.py tools/workbench.py next --values '{"project": "projects/x", "by": "user", "note": "..."}'
    python ui/screen_run.py ui/make_image.py --values '{"prompt": "...", "out": "projects/x/opening.png"}'

The person sees the command with its progress and preview, and the handoff commands run around it.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = os.environ.get('FILMWORKBENCH_SCREEN_URL', 'http://127.0.0.1:8790')


def call(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(URL + path, data, {'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=60) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as exc:
        try:
            detail = json.load(exc).get('detail')
        except ValueError:
            detail = exc.reason
        sys.exit(f'The screen refused: {detail}')
    except urllib.error.URLError as exc:
        sys.exit(f'No screen at {URL}: {exc.reason}')


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        sys.exit(__doc__)
    values = {}
    if '--values' in argv:
        i = argv.index('--values')
        values = json.loads(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    run = call('/api/run', dict(script=argv[0], command=argv[1] if len(argv) > 1 else None, values=values,
                                label='from chat', caller=os.environ.get('FILMWORKBENCH_CHAT_AGENT')))['id']
    try:
        while True:
            found = call(f'/api/history/{run}?tail=80')
            if found['run']['status'] != 'running':
                break
            time.sleep(1)
    except KeyboardInterrupt:
        call(f'/api/stop/{run}', {})
        sys.exit('Stopped.')
    print('\n'.join(found['log']))
    state = found['run']
    print(f"\n[{state['status']}] {state['display']}")
    if state['status'] != 'ok':
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
