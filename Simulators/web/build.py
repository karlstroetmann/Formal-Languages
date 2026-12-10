"""Build the web version of the simulators, which runs in the browser without any installation.

Usage: python build.py [directory]

The script assembles a static web site in the directory (default: _site next to this script), which the
workflow .github/workflows/simulators.yml publishes on GitHub Pages.  Every simulator gets a directory with
its page, its scripts, and the archive python.zip, which contains its Python package and the Python package
graphviz.  The directory common contains what all simulators share: Pyodide and Graphviz-WASM, which run
Python and Graphviz in the browser, KaTeX, and the scripts web.js and bridge.py, which connect the page of a
simulator with its Python package.  The page of a simulator is the page of its local version, whose paths
are made relative and which loads web.js before app.js.

Pyodide and Graphviz-WASM are downloaded from the npm registry once and kept in the directory .cache; their
SHA-256 hashes are checked.  The Python package graphviz is taken from the Python that runs this script.
The directory of the site is deleted and created again: the script refuses to delete a directory that it
has not created.
"""

from __future__ import annotations

import hashlib
import html
import importlib
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIMULATORS_DIR = HERE.parent
CACHE = HERE / '.cache'
MARKER = '.simulators-site'
"""A file in the directory of the site that shows that this script has created it."""
GITHUB = 'https://github.com/karlstroetmann'
REPOSITORY = f'{GITHUB}/Formal-Languages'
LECTURE_NOTES = f'{REPOSITORY}/releases/download/lecture-notes/formal-languages.pdf'
NOTEBOOKS = f'{REPOSITORY}/tree/master/Python'


@dataclass(frozen=True)
class Download:
    """A package of the npm registry and the files that the site needs from it."""
    name: str
    url: str
    sha256: str
    directory: str
    """The directory in common that receives the files."""
    files: tuple[str, ...]
    """The files, relative to the directory package of the archive."""


DOWNLOADS = [
    Download('Pyodide', 'https://registry.npmjs.org/pyodide/-/pyodide-314.0.8.tgz',
             '9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb', 'pyodide',
             ('pyodide.js', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json',
              'README.md')),
    Download('Graphviz-WASM', 'https://registry.npmjs.org/@hpcc-js/wasm-graphviz/-/wasm-graphviz-1.32.0.tgz',
             'afb664005947071815bf1e0cd768e3e2533a31179037e86ce8ad33f5b4416696', 'graphviz',
             ('dist/index.js', 'LICENSE', 'THIRD-PARTY-NOTICES.txt')),
]

NOTICES = {
    'pyodide': 'Pyodide 314.0.8, https://pyodide.org, distributed under the Mozilla Public License 2.0.\n'
               'The source code is available at https://github.com/pyodide/pyodide.\n',
}


@dataclass(frozen=True)
class Simulator:
    command: str
    """The name of the command of the local version, which is also the name of the directory of the site."""
    directory: str
    """The directory of the simulator in the directory Simulators."""
    package: str
    section: str
    title: str
    description: str


SIMULATORS = [
    Simulator('NFA2DFA', 'NFA2DFA', 'nfa2dfa', '4.3', 'From an NFA to a DFA',
              'shows step by step how an NFA is transformed into a DFA, including the computation of the '
              'ε-closures.'),
    Simulator('RegExp2NFA', 'RegExp2NFA', 'regexp2nfa', '4.4', 'From a Regular Expression to an NFA',
              'shows step by step how the NFA of a regular expression is constructed from the NFAs of its '
              'subexpressions.'),
    Simulator('DFA2RegExp', 'DFA2RegExp', 'dfa2regexp', '4.5', 'From a DFA to a Regular Expression',
              'shows step by step how a DFA is converted into a regular expression.'),
    Simulator('Arden', 'Arden', 'arden', '4.5', "From a DFA to a Regular Expression with Arden's Lemma",
              "shows step by step how a DFA is converted into a regular expression by solving a system of "
              "equations with Arden's lemma."),
    Simulator('MinimizeDFA', 'MinimizeDFA', 'minimizedfa', '4.7', 'Minimizing a DFA',
              'shows step by step how a DFA is minimized: the reachable states, the table of the separable '
              'pairs of states, and the equivalence classes.'),
    Simulator('LRStates', 'LR-Table', 'lrstates', '10.5', 'The LR States of a Grammar',
              'shows step by step how the states of a canonical LR parser are computed for a grammar and how '
              'they are examined for conflicts.'),
]



@dataclass(frozen=True)
class Tool:
    """A program of the lecture that is installed with pip."""
    name: str
    repository: str
    """The repository of the program on GitHub."""
    package: str
    """The name of the package on PyPI."""
    where: str
    """The chapters or the section of the lecture notes that use the program."""
    description: str
    web: str = ''
    """The web version of the program, which runs in the browser (empty: there is none)."""


TOOLS = [
    Tool('Larkita', f'{GITHUB}/Larkita', 'larkita', 'Chapters 7 and 11',
         'is a parser generator for LR(1) grammars: a single grammar describes both the scanner and the parser, '
         'and the generated parser returns the abstract syntax tree as nested tuples.'),
    Tool('Pytunia', f'{GITHUB}/pytunia', 'pytunia', 'Chapter 12',
         'is the assembler for the Java Virtual Machine: it translates the assembler programs of the lecture and '
         'the code generated by the compiler of Chapter 13 into Java byte code, which is executed with the '
         'command java.', 'https://karlstroetmann.github.io/pytunia/'),
    Tool('Pytunium', f'{GITHUB}/pytunium', 'pytunium', 'Section 12.5',
         'is a simulator for these assembler programs: it executes them instruction by instruction and shows the '
         'stack, the stack frames of the methods, and what every instruction does.',
         'https://karlstroetmann.github.io/pytunium/'),
]

def download(item: Download) -> Path:
    """The archive of the package, downloaded into the cache if it is not there yet."""
    CACHE.mkdir(exist_ok=True)
    archive = CACHE / item.url.rsplit('/', 1)[1]
    if not archive.exists():
        print(f'downloading {item.url}')
        with urllib.request.urlopen(item.url) as response:
            data: bytes = response.read()
        archive.write_bytes(data)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != item.sha256:
        archive.unlink()
        sys.exit(f'{item.url} has the SHA-256 hash {digest} instead of {item.sha256}: it has been deleted')
    return archive


def vendor(item: Download, common: Path) -> None:
    """Copy the files of the package that the site needs into the directory common."""
    target = common / item.directory
    target.mkdir(parents=True)
    with tarfile.open(download(item)) as archive:
        for name in item.files:
            member = archive.extractfile(f'package/{name}')
            if member is None:
                sys.exit(f'{item.name}: package/{name} is not a file')
            (target / Path(name).name).write_bytes(member.read())
    if item.directory in NOTICES:
        (target / 'NOTICE.txt').write_text(NOTICES[item.directory], encoding='utf-8')


def add_package(archive: zipfile.ZipFile, directory: Path) -> None:
    """Add the Python files of the package in the directory to the archive."""
    for file in sorted(directory.rglob('*.py')):
        if '__pycache__' not in file.parts:
            archive.write(file, file.relative_to(directory.parent).as_posix())


def web_page(simulator: Simulator, page: str) -> str:
    """The page of the local version with relative paths, which loads Pyodide and web.js before app.js and
    links to the front page.
    """
    replacements = [
        ('"/static/katex/', '"../common/katex/'),
        ('"/static/', '"'),
        ('<script defer src="app.js"></script>',
         '<script defer src="../common/pyodide/pyodide.js"></script>\n'
         f'  <script defer src="../common/web.js" data-package="{simulator.package}"></script>\n'
         '  <script defer src="app.js"></script>'),
        ('</footer>', '  <span style="margin-left: auto"><a href="../">All simulators</a></span>\n  </footer>'),
    ]
    for old, new in replacements:
        if old not in page:
            sys.exit(f'{simulator.command}: the page does not contain {old}')
        page = page.replace(old, new)
    if '/static/' in page:
        sys.exit(f'{simulator.command}: the page still contains an absolute path')
    return page


def front_page() -> str:
    items = '\n'.join(
        f'''    <li>
      <a href="{s.command}/">{html.escape(s.title)}</a> <span class="section">Section {s.section}</span>
      <p>{html.escape(s.command)} {html.escape(s.description)}</p>
    </li>''' for s in SIMULATORS)
    tools = '\n'.join(
        f'''    <li>
      <a href="{t.repository}">{t.name}</a> <span class="section">{t.where}</span>
      <p>{t.name} {html.escape(t.description)}  Install it with <code>pip install {t.package}</code>{
          f', or <a href="{t.web}">use it in the browser</a>' if t.web else ''}.</p>
    </li>''' for t in TOOLS)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Simulators for Formal Languages</title>
  <link rel="stylesheet" href="common/front.css">
</head>
<body>
  <header>
    <h1>Simulators for the Lecture on Formal Languages</h1>
  </header>
  <main>
    <p>These simulators show the algorithms of the lecture notes step by step.  They run in your browser:
    nothing has to be installed.  When a simulator is started for the first time, the browser loads Python and
    Graphviz, which takes a few seconds; later, the simulators start at once.</p>
    <p>The algorithms are explained in the <a href="{LECTURE_NOTES}">lecture notes</a> (PDF) and
    implemented in the <a href="{NOTEBOOKS}">Jupyter notebooks</a> of the repository.</p>
    <ul>
{items}
    </ul>
    <h2>Tools of the Lecture</h2>
    <p>The lecture and the notebooks also use the following programs.  They are Python packages that are installed
    with pip; Pytunia and Pytunium also run in the browser.</p>
    <ul>
{tools}
    </ul>
    <p class="hint">The simulators can also be installed and started as programs, see the directory
    <a href="{REPOSITORY}/tree/master/Simulators">Simulators</a> of the repository.  They use
    <a href="https://pyodide.org">Pyodide</a>, <a href="https://github.com/hpcc-systems/hpcc-js-wasm">Graphviz-WASM</a>,
    and <a href="https://katex.org">KaTeX</a>.</p>
  </main>
</body>
</html>
'''


def prepare(site: Path) -> None:
    """Delete the directory of the site, if this script has created it, and create it again."""
    if site.exists():
        if not (site / MARKER).exists() and any(site.iterdir()):
            sys.exit(f'{site} exists, but it has not been created by this script: delete it yourself')
        shutil.rmtree(site)
    site.mkdir(parents=True)
    (site / MARKER).write_text('created by Simulators/web/build.py\n', encoding='utf-8')


def build(site: Path) -> None:
    prepare(site)
    common = site / 'common'
    common.mkdir()
    for item in DOWNLOADS:
        vendor(item, common)
    katex = SIMULATORS_DIR / SIMULATORS[0].directory / SIMULATORS[0].package / 'static' / 'katex'
    shutil.copytree(katex, common / 'katex')
    for name in ('web.js', 'bridge.py', 'front.css'):
        shutil.copy(HERE / name, common / name)
    graphviz = Path(str(importlib.import_module('graphviz').__file__)).parent
    for simulator in SIMULATORS:
        source = SIMULATORS_DIR / simulator.directory / simulator.package
        static = source / 'static'
        if (static / 'katex' / 'katex.min.js').read_bytes() != (katex / 'katex.min.js').read_bytes():
            sys.exit(f'{simulator.command} uses another version of KaTeX than {SIMULATORS[0].command}')
        target = site / simulator.command
        target.mkdir()
        page = (static / 'index.html').read_text(encoding='utf-8')
        (target / 'index.html').write_text(web_page(simulator, page), encoding='utf-8')
        for name in ('app.js', 'style.css'):
            shutil.copy(static / name, target / name)
        with zipfile.ZipFile(target / 'python.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
            add_package(archive, source)
            add_package(archive, graphviz)
    (site / 'index.html').write_text(front_page(), encoding='utf-8')
    size = sum(file.stat().st_size for file in site.rglob('*') if file.is_file())
    print(f'built the web version of {len(SIMULATORS)} simulators in {site} ({size / 2**20:.1f} MiB)')


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / '_site')
