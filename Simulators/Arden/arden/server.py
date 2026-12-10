"""The command Arden: a local web server that shows the simulator in the browser.

The browser asks the server for a random DFA or sends it a DFA that has been edited.  The server computes
all steps of the conversion of this DFA into a regular expression with Arden's lemma at once.  Then the
browser replays these steps one by one and undoes them.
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

from .derivation import derive
from .dfa import DFA, caption_latex, random_dfa, svg_width, to_svg
from .notation import MAX_LENGTH, DFAError, parse_dfa, to_python

STATIC = Path(__file__).parent / 'static'
MAX_N  = 6

CONTENT_TYPES = {
    '.html':  'text/html; charset=utf-8',
    '.css':   'text/css; charset=utf-8',
    '.js':    'text/javascript; charset=utf-8',
    '.woff2': 'font/woff2',
}


def answer(dfa: DFA, text: str) -> dict[str, object]:
    """The answer to the browser: the graph of dfa, its alphabet, start state, and accepting states, its text
    in the notation of the notebooks, and the steps that convert it into a regular expression with Arden's
    lemma.
    """
    svg = to_svg(dfa)
    first, steps = derive(dfa)
    return {'svg': svg, 'width': svg_width(svg), 'caption': caption_latex(dfa), 'text': text,
            'first': first, 'steps': steps}


def start(n: int, transitions: int, seed: int | None) -> dict[str, object]:
    """Create a random DFA and compute the steps that convert it into a regular expression."""
    if not 0 <= n <= MAX_N:
        raise ValueError(f'n must be between 0 and {MAX_N}')
    rng = random.Random(seed)
    dfa = random_dfa(n, transitions, rng)
    return answer(dfa, to_python(dfa))


def edited(text: str) -> dict[str, object]:
    """Read a DFA in the notation of the notebooks and compute the steps that convert it into a regular
    expression.
    """
    return answer(parse_dfa(text), text)


def respond(method: str, path: str, query: dict[str, list[str]], body: bytes) -> dict[str, object] | None:
    """The answer to a request of the browser: "GET /api/start" creates a random DFA, whose properties
    the query specifies, and "POST /api/dfa" reads a DFA that has been edited, which the body
    contains in JSON.  The result is None for any other request.  The web version of the simulator, which runs
    in the browser, calls this function directly.
    """
    try:
        if method == 'GET' and path == '/api/start':
            n           = int(query.get('n', ['2'])[0])
            transitions = int(query.get('transitions', ['4'])[0])
            seed_text   = query.get('seed', [''])[0]
            seed        = int(seed_text) if seed_text else None
            return start(n, transitions, seed)
        if method == 'POST' and path == '/api/dfa':
            text = str(json.loads(body.decode('utf-8')).get('text', ''))
            return edited(text)
    except DFAError as e:
        return {'error': str(e), 'line': e.line}
    except (ValueError, AttributeError) as e:
        return {'error': str(e)}
    except ExecutableNotFound:
        return {'error': 'Graphviz is not installed: the program "dot" was not found.'}
    return None


class Handler(BaseHTTPRequestHandler):
    """Serves the files of the directory static and answers the requests of the browser for a new DFA."""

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
        prog='Arden',
        description="Shows step by step how a DFA is converted into a regular expression with Arden's lemma.")
    parser.add_argument('--port', type=int, default=0,
                        help='the port of the local web server (default: any free port)')
    parser.add_argument('--no-browser', action='store_true',
                        help='do not open the browser, only print the address')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'Arden runs at {url}')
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

