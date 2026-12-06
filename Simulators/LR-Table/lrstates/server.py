"""The command LRStates: a local web server that shows the simulator in the browser.

The browser asks the server for a random grammar or sends it a grammar in Larkita syntax that has been
edited.  The server computes the LR states of this grammar and their conflicts at once and sends all steps
of this computation to the browser, which carries them out one by one and undoes them.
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

from .grammar import VARIABLES, first_latex, first_sets, grammar_latex, is_sensible, random_rules
from .graph import svg_width, to_svg
from .lr import Automaton, compute
from .steps import all_steps
from .syntax import MAX_LENGTH, GrammarError, parse_larkita, to_larkita

STATIC     = Path(__file__).parent / 'static'
MAX_RULES  = 8
MIN_STATES = 4
MAX_STATES = 20
"""The maximal number of states of random grammars."""
MAX_EDITED_STATES = 100
"""The maximal number of states of grammars that have been edited."""
TRIES      = 5000

CONTENT_TYPES = {
    '.html':  'text/html; charset=utf-8',
    '.css':   'text/css; charset=utf-8',
    '.js':    'text/javascript; charset=utf-8',
    '.woff2': 'font/woff2',
}


def random_automaton(n_variables: int, n_rules: int, rng: random.Random) -> Automaton:
    """Create a random grammar with the given numbers of variables and rules whose LR parser has between
    MIN_STATES and MAX_STATES states, and compute these states.
    """
    if not 1 <= n_variables <= len(VARIABLES):
        raise ValueError(f'the number of variables must be between 1 and {len(VARIABLES)}')
    if not n_variables <= n_rules <= MAX_RULES:
        raise ValueError(f'the number of rules must be between the number of variables and {MAX_RULES}')
    for _ in range(TRIES):
        grammar = random_rules(n_variables, n_rules, rng)
        if not is_sensible(grammar):
            continue
        automaton = compute(grammar, first_sets(grammar), MAX_STATES)
        if automaton is not None and len(automaton.states) >= MIN_STATES:
            return automaton
    raise ValueError('no suitable grammar was found: try other numbers of variables and rules')


def answer(automaton: Automaton, text: str, notices: list[str]) -> dict[str, object]:
    """The answer to the browser: the grammar as a formula and as Larkita text, the sets First(a), the graph
    of the states, the steps that compute the states and the conflicts, and the notices about the text.
    """
    svg = to_svg(automaton)
    first = first_latex(automaton.sets)
    if not automaton.sets.nullable:
        first.append(r'\text{no variable is } \lambda\text{-generating}')
    return {'grammar': grammar_latex(automaton.grammar), 'larkita': text, 'notices': notices, 'first': first,
            'svg': svg, 'width': svg_width(svg), 'steps': all_steps(automaton)}


def start(n_variables: int, n_rules: int, seed: int | None) -> dict[str, object]:
    """Create a random grammar and compute the steps that show its LR states and their conflicts."""
    automaton = random_automaton(n_variables, n_rules, random.Random(seed))
    return answer(automaton, to_larkita(automaton.grammar), [])


def edited(text: str) -> dict[str, object]:
    """Read a grammar in Larkita syntax and compute the steps that show its LR states and their conflicts."""
    grammar, notices = parse_larkita(text)
    automaton = compute(grammar, first_sets(grammar), MAX_EDITED_STATES)
    if automaton is None:
        raise ValueError(f'The grammar has more than {MAX_EDITED_STATES} states.')
    return answer(automaton, text, notices)


def respond(method: str, path: str, query: dict[str, list[str]], body: bytes) -> dict[str, object] | None:
    """The answer to a request of the browser: "GET /api/start" creates a random grammar, whose properties
    the query specifies, and "POST /api/grammar" reads a grammar that has been edited, which the body
    contains in JSON.  The result is None for any other request.  The web version of the simulator, which runs
    in the browser, calls this function directly.
    """
    try:
        if method == 'GET' and path == '/api/start':
            variables = int(query.get('variables', ['3'])[0])
            rules     = int(query.get('rules', ['5'])[0])
            seed_text = query.get('seed', [''])[0]
            seed      = int(seed_text) if seed_text else None
            return start(variables, rules, seed)
        if method == 'POST' and path == '/api/grammar':
            text = str(json.loads(body.decode('utf-8')).get('text', ''))
            return edited(text)
    except GrammarError as e:
        return {'error': str(e), 'line': e.line}
    except (ValueError, AttributeError) as e:
        return {'error': str(e)}
    except ExecutableNotFound:
        return {'error': 'Graphviz is not installed: the program "dot" was not found.'}
    return None


class Handler(BaseHTTPRequestHandler):
    """Serves the files of the directory static and answers the requests of the browser for a new grammar."""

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
        prog='LRStates',
        description='Shows step by step how the LR states of a grammar and their conflicts are computed.')
    parser.add_argument('--port', type=int, default=0,
                        help='the port of the local web server (default: any free port)')
    parser.add_argument('--no-browser', action='store_true',
                        help='do not open the browser, only print the address')
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'LRStates runs at {url}')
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
