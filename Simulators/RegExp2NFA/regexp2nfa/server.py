"""The command RegExp2NFA: a local web server that shows the simulator in the browser.

The browser asks the server for a random regular expression or sends it a regular expression that has been
edited.  The server constructs the NFA A(r) at once and sends all steps of this construction to the browser,
which carries them out one by one and undoes them.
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

from .graph import nfa_svg, svg_width
from .regexp import (MAX_LENGTH, RegExp, RegExpError, count_states, parse, random_regexp, sigma_latex, to_latex,
                     to_text)
from .steps import compute

STATIC = Path(__file__).parent / 'static'
MAX_CHARACTERS = 6
"""The maximal number of characters of a random regular expression."""
MAX_STARS = 3
"""The maximal number of Kleene closures of a random regular expression."""
MAX_STATES = 60
"""The maximal number of states of A(r) for a regular expression that has been edited."""

CONTENT_TYPES = {
    '.html':  'text/html; charset=utf-8',
    '.css':   'text/css; charset=utf-8',
    '.js':    'text/javascript; charset=utf-8',
    '.woff2': 'font/woff2',
}


def answer(r: RegExp) -> dict[str, object]:
    """The answer to the browser: the regular expression as a formula and in the syntax of the notebooks, its
    alphabet, the graph of A(r), and the steps that construct A(r).
    """
    nfa, steps = compute(r)
    svg = nfa_svg(nfa)
    return {'regexp': to_latex(r), 'text': to_text(r), 'caption': sigma_latex(r), 'svg': svg,
            'width': svg_width(svg), 'steps': steps}


def start(characters: int, stars: int, seed: int | None) -> dict[str, object]:
    """Create a random regular expression and compute the steps that construct its NFA."""
    if not 1 <= characters <= MAX_CHARACTERS:
        raise ValueError(f'the number of characters must be between 1 and {MAX_CHARACTERS}')
    if not 0 <= stars <= min(MAX_STARS, 2 * characters - 1):
        raise ValueError(f'the number of Kleene closures must be between 0 and {min(MAX_STARS, 2 * characters - 1)}')
    return answer(random_regexp(characters, stars, random.Random(seed)))


def utf16(text: str, i: int) -> int:
    """The position i of text counted in the units of JavaScript strings, where '𝜀' has the length 2."""
    return len(text[:i].encode('utf-16-le')) // 2


def edited(text: str) -> dict[str, object]:
    """Read a regular expression in the syntax of the notebooks and compute the steps that construct its NFA."""
    r = parse(text)
    n = count_states(r)
    if n > MAX_STATES:
        raise ValueError(f'the NFA of this regular expression would have {n} states, but at most {MAX_STATES} '
                         'are allowed')
    return answer(r)


def respond(method: str, path: str, query: dict[str, list[str]], body: bytes) -> dict[str, object] | None:
    """The answer to a request of the browser: "GET /api/start" creates a random regular expression, whose
    properties the query specifies, and "POST /api/regexp" reads a regular expression that has been edited,
    which the body contains in JSON.  The result is None for any other request.  The web version of the
    simulator, which runs in the browser, calls this function directly.
    """
    text = ''
    try:
        if method == 'GET' and path == '/api/start':
            characters = int(query.get('characters', ['4'])[0])
            stars      = int(query.get('stars', ['1'])[0])
            seed_text  = query.get('seed', [''])[0]
            seed       = int(seed_text) if seed_text else None
            return start(characters, stars, seed)
        if method == 'POST' and path == '/api/regexp':
            text = str(json.loads(body.decode('utf-8')).get('text', ''))
            return edited(text)
    except RegExpError as e:
        return {'error': str(e), 'start': utf16(text, e.start), 'end': utf16(text, e.end)}
    except (ValueError, AttributeError) as e:
        return {'error': str(e)}
    except ExecutableNotFound:
        return {'error': 'Graphviz is not installed: the program "dot" was not found.'}
    return None


class Handler(BaseHTTPRequestHandler):
    """Serves the files of the directory static and answers the requests of the browser for a new regular
    expression."""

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
        if length > 16 * MAX_LENGTH:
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
        prog='RegExp2NFA',
        description='Shows step by step how a regular expression is transformed into an NFA.')
    parser.add_argument('--port', type=int, default=0,
                        help='the port of the local web server (default: any free port)')
    parser.add_argument('--no-browser', action='store_true',
                        help='do not open the browser, only print the address')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'RegExp2NFA runs at {url}')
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
