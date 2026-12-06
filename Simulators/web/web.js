'use strict';

// The web version of a simulator.  This script runs the Python package of the simulator in the browser with
// Pyodide and Graphviz-WASM, which are Python and Graphviz compiled to WebAssembly.  The script app.js of the
// simulator is the same as in the local version: it sends its requests with fetch to the paths /api/...,
// which this script answers by calling the function respond of the module bridge.py.  The page loads this
// script before app.js; the attribute data-package of its element names the Python package.
(() => {
  const script = document.currentScript;
  const COMMON = new URL('.', script.src);
  const PACKAGE = script.dataset.package;
  const LOADING = 'Loading Python and Graphviz: the first time, this takes a few seconds …';

  function checked(response) {
    if (!response.ok) {
      throw new Error(`${response.url} could not be loaded (${response.status})`);
    }
    return response;
  }

  // Load Pyodide, Graphviz-WASM, the Python packages of the simulator, and the bridge.  The result is the
  // function respond of the bridge.
  async function start() {
    const [pyodide, graphviz, archive, bridge] = await Promise.all([
      loadPyodide({ indexURL: new URL('pyodide/', COMMON).href }),
      import(new URL('graphviz/index.js', COMMON).href).then((module) => module.Graphviz.load()),
      fetch('python.zip').then(checked).then((response) => response.arrayBuffer()),
      fetch(new URL('bridge.py', COMMON)).then(checked).then((response) => response.text()),
    ]);
    pyodide.unpackArchive(archive, 'zip', { extractDir: '/lib/simulator' });
    pyodide.runPython(bridge);
    pyodide.globals.get('setup')(PACKAGE, (source) => graphviz.layout(source, 'svg', 'dot'));
    return pyodide.globals.get('respond');
  }

  const python = start();

  // Requests to the paths /api/... are answered by the Python package; all other requests go to the network.
  const networkFetch = window.fetch.bind(window);
  window.fetch = async (input, init = {}) => {
    const url = new URL(input instanceof Request ? input.url : String(input), window.location.href);
    if (url.origin !== window.location.origin || !url.pathname.startsWith('/api/')) {
      return networkFetch(input, init);
    }
    let answer;
    try {
      const respond = await python;
      answer = respond(init.method ?? 'GET', url.pathname + url.search, init.body ?? null);
    } catch (e) {
      answer = JSON.stringify({ error: `The simulator could not be started in this browser: ${e.message}` });
    }
    return new Response(answer, { headers: { 'Content-Type': 'application/json' } });
  };

  // The status line tells that Python is being loaded.  It is set when the page is complete, since app.js
  // clears it when it starts.
  document.addEventListener('DOMContentLoaded', () => {
    const status = document.getElementById('status');
    let settled = false;
    python.then(
      () => {
        settled = true;
        if (status.textContent === LOADING) {
          status.classList.remove('notice');
          status.textContent = 'Ready: press Create.';
        }
      },
      (e) => {
        settled = true;
        status.classList.remove('notice');
        status.classList.add('error');
        status.textContent = `The simulator could not be started in this browser: ${e.message}`;
      },
    );
    if (!settled && status.textContent === '') {
      status.classList.add('notice');
      status.textContent = LOADING;
    }
  });
})();
