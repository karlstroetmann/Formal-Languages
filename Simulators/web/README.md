# The Web Version of the Simulators

The simulators NFA2DFA, RegExp2NFA, DFA2RegExp, Arden, MinimizeDFA, and LRStates can be used in the browser
without any installation:

    https://karlstroetmann.github.io/Formal-Languages/

The web version runs the same Python packages as the local version, but in the browser: it uses
[Pyodide](https://pyodide.org), which is Python compiled to WebAssembly, and
[Graphviz-WASM](https://github.com/hpcc-systems/hpcc-js-wasm), which is Graphviz compiled to WebAssembly.
The page and the script `app.js` of every simulator are the same as in the local version.  The script
`web.js`, which the page loads before `app.js`, answers the requests that `app.js` sends to the server of the
local version by calling the function `respond` of the module `server` of the simulator.  The module
`bridge.py` connects `web.js` with the Python package and lays out the graphs with Graphviz-WASM instead of
the program `dot`.

## Publishing

The workflow `.github/workflows/simulators.yml` builds the site with `build.py` and publishes it on GitHub
Pages whenever a push to the branch `master` changes the directory `Simulators`.  It can also be started by
hand on the page *Actions* of the repository.  In the settings of the repository, the source of GitHub Pages
must be *GitHub Actions*.

## Building and Testing Locally

```
python build.py
python -m http.server 8000 --directory _site
```

Then the simulators can be opened at `http://127.0.0.1:8000/`.  `build.py` needs the Python package
`graphviz`, which it copies into the site.  It downloads Pyodide and Graphviz-WASM from the npm registry once
and keeps them in the directory `.cache`.  To use newer versions, change their URLs and SHA-256 hashes in
`build.py`; the hash of a file is printed by `shasum -a 256 file`.

A new simulator is added to the list `SIMULATORS` in `build.py`.  Its server must provide the function
`respond`, like the servers of the other simulators.
