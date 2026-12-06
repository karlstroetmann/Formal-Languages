"""The command NFA2DFA: a local web server that shows the simulator in the browser.

The browser asks the server for a random NFA or sends it an NFA in the notation of the notebooks that has
been edited.  The server computes the DFA det(F) at once and sends all steps of this computation to the
browser, which carries them out one by one and undoes them.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from graphviz import ExecutableNotFound

from .graph import dfa_svg
from .nfa import NFA, caption_latex, nfa_svg, random_nfa, svg_width
from .notation import MAX_LENGTH, NFAError, parse_nfa, to_python
from .steps import TooManyStates, compute

STATIC = Path(__file__).parent / 'static'
MAX_N = 6
"""The maximal number n of random NFAs, whose states are 0, ..., n."""
MIN_STATES = 3
MAX_STATES = 10
"""The minimal and the maximal number of states of det(F) for random NFAs."""
MAX_EDITED_STATES = 64
"""The maximal number of states of det(F) for NFAs that have been edited."""
TRIES = 2000

CONTENT_TYPES = {
    '.html':  'text/html; charset=utf-8',
    '.css':   'text/css; charset=utf-8',
    '.js':    'text/javascript; charset=utf-8',
    '.woff2': 'font/woff2',
}


def answer(nfa: NFA, text: str, max_states: int) -> dict[str, object]:
    """The answer to the browser: the graph of the NFA, its alphabet, start state, and accepting states, its
    text in the notation of the notebooks, the graph of det(F), and the steps that compute det(F).
    """
    det, steps = compute(nfa, max_states)
    svg = nfa_svg(nfa)
    dfa = dfa_svg(det)
    return {'nfa': svg, 'nfaWidth': svg_width(svg), 'caption': caption_latex(nfa), 'text': text,
            'dfa': dfa, 'dfaWidth': svg_width(dfa), 'steps': steps}


def start(n: int, transitions: int, epsilons: int, seed: int | None) -> dict[str, object]:
    """Create a random NFA whose DFA det(F) has between MIN_STATES and MAX_STATES states, and compute the
    steps that show how det(F) is computed.
    """
    if not 1 <= n <= MAX_N:
        raise ValueError(f'n must be between 1 and {MAX_N}')
    if not 0 <= transitions <= 3 * (n + 1):
        raise ValueError(f'the number of transitions must be between 0 and {3 * (n + 1)}')
    if not 0 <= epsilons <= n + 1:
        raise ValueError(f'the number of ε-transitions must be between 0 and {n + 1}')
    rng = random.Random(seed)
    for _ in range(TRIES):
        nfa = random_nfa(n, transitions, epsilons, rng)
        try:
            det, _ = compute(nfa, MAX_STATES)
        except TooManyStates:
            continue
        if len(det.sets) >= MIN_STATES:
            return answer(nfa, to_python(nfa), MAX_STATES)
    raise ValueError('no suitable NFA was found: try other numbers of states and transitions')


def edited(text: str) -> dict[str, object]:
    """Read an NFA in the notation of the notebooks and compute the steps that show how det(F) is
    computed.
    """
    return answer(parse_nfa(text), text, MAX_EDITED_STATES)


def respond(method: str, path: str, query: dict[str, list[str]], body: bytes) -> dict[str, object] | None:
    """The answer to a request of the browser: "GET /api/start" creates a random NFA, whose properties
    the query specifies, and "POST /api/nfa" reads a NFA that has been edited, which the body
    contains in JSON.  The result is None for any other request.  The web version of the simulator, which runs
    in the browser, calls this function directly.
    """
    try:
        if method == 'GET' and path == '/api/start':
            n           = int(query.get('n', ['3'])[0])
            transitions = int(query.get('transitions', ['5'])[0])
            epsilons    = int(query.get('epsilons', ['2'])[0])
            seed_text   = query.get('seed', [''])[0]
            seed        = int(seed_text) if seed_text else None
            return start(n, transitions, epsilons, seed)
        if method == 'POST' and path == '/api/nfa':
            text = str(json.loads(body.decode('utf-8')).get('text', ''))
            return edited(text)
    except NFAError as e:
        return {'error': str(e), 'line': e.line}
    except (ValueError, AttributeError) as e:
        return {'error': str(e)}
    except ExecutableNotFound:
        return {'error': 'Graphviz is not installed: the program "dot" was not found.'}
    return None


class Handler(BaseHTTPRequestHandler):
    """Serves the files of the directory static and answers the requests of the browser for a new NFA."""

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == '/':
            self.send_file(STATIC / 'index.html')
        elif url.path.startswith('/static/'):
            file = (STATIC / url.path.removeprefix('/static/')).resolve()
            if file.is_relative_to(STATIC.resolve()) and file.is_file():
                self.send_file(file)
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        else:
            self.send_answer(respond('GET', url.path, parse_qs(url.query), b''))

    def do_POST(self) -> None:
        length = int(self.headers.get('Content-Length') or 0)
        if length > 8 * MAX_LENGTH:
            self.send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return
        self.send_answer(respond('POST', urlparse(self.path).path, {}, self.rfile.read(length)))

    def send_answer(self, answer: dict[str, object] | None) -> None:
        if answer is None:
            self.send_error(HTTPStatus.NOT_FOUND)
        else:
            self.send_bytes(json.dumps(answer).encode('utf-8'), 'application/json')

    def send_file(self, file: Path) -> None:
        content_type = CONTENT_TYPES.get(file.suffix, 'application/octet-stream')
        self.send_bytes(file.read_bytes(), content_type)

    def send_bytes(self, data: bytes, content_type: str) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:
        """Do not log every request."""


def main() -> None:
    parser = argparse.ArgumentParser(
        prog='NFA2DFA', description='Shows step by step how an NFA is transformed into a DFA.')
    parser.add_argument('--port', type=int, default=0,
                        help='the port of the local web server (default: any free port)')
    parser.add_argument('--no-browser', action='store_true',
                        help='do not open the browser, only print the address')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'NFA2DFA runs at {url}')
    print('Press Ctrl-C to stop it.')
    sys.stdout.flush()
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
