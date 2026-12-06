"""The bridge between the web version of a simulator and its Python package.

In the web version, the browser runs Python with Pyodide and Graphviz with Graphviz-WASM, both compiled to
WebAssembly.  The script web.js unpacks the Python packages of the simulator into the directory LIBRARY,
executes this module, calls setup() once, and then calls respond() for every request that the script app.js
of the simulator sends to the server of the local version.  The program dot of Graphviz cannot be started in
the browser: setup() replaces the method pipe of graphviz.Digraph, which the simulators use to lay out their
graphs, by a function that calls Graphviz-WASM.
"""

from __future__ import annotations

import importlib
import json
import sys
from collections.abc import Callable
from typing import Protocol
from urllib.parse import parse_qs, urlsplit

LIBRARY = '/lib/simulator'
"""The directory of the Python packages of the simulator in the file system of Pyodide."""

type Layout = Callable[[str], str]
type Respond = Callable[[str, str, dict[str, list[str]], bytes], dict[str, object] | None]


class Graph(Protocol):
    @property
    def source(self) -> str: ...


class Bridge:
    """The function of Graphviz-WASM that lays out a graph and the function respond of the simulator."""

    def __init__(self) -> None:
        self.layout: Layout | None = None
        self.respond: Respond | None = None


BRIDGE = Bridge()


def pipe(graph: Graph, format: str = 'svg', encoding: str = 'utf-8', **_: object) -> str:
    """Lay out the graph in DOT with Graphviz-WASM.  The result is an SVG document, as the simulators expect."""
    assert BRIDGE.layout is not None, 'setup() has not been called'
    assert format == 'svg' and encoding == 'utf-8', 'the web version only creates SVG documents'
    return BRIDGE.layout(graph.source)


def setup(package: str, layout: Layout) -> None:
    """Prepare the simulator in the Python package package; layout lays out a graph in DOT as SVG."""
    if LIBRARY not in sys.path:
        sys.path.insert(0, LIBRARY)
    graphviz = importlib.import_module('graphviz')
    setattr(graphviz.Digraph, 'pipe', pipe)
    BRIDGE.layout = layout
    server = importlib.import_module(f'{package}.server')
    BRIDGE.respond = getattr(server, 'respond')


def respond(method: str, url: str, body: str | None) -> str:
    """The answer in JSON to the request of app.js with the given method, URL, and body."""
    assert BRIDGE.respond is not None, 'setup() has not been called'
    parts = urlsplit(url)
    try:
        answer = BRIDGE.respond(method, parts.path, parse_qs(parts.query), (body or '').encode('utf-8'))
    except Exception as e:      # an error in the simulator must not stop the page
        answer = {'error': f'Internal error of the simulator: {type(e).__name__}: {e}'}
    if answer is None:
        answer = {'error': f'Internal error of the simulator: unknown request {method} {parts.path}'}
    return json.dumps(answer)
