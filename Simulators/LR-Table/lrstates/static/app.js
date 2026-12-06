'use strict';

// The browser side of LRStates.  The server computes all steps at once (see steps.py for their format);
// this script carries them out one by one and undoes them.

const $ = (id) => document.getElementById(id);

let steps = [];          // the steps of the current computation
let done = 0;            // the number of steps carried out so far
const blocks = new Map(); // the name of a block -> its element
let records = [];        // for every step carried out: the elements and rows it has created
let highlighted = [];    // the rows that are highlighted for the current step
let grammarText = '';    // the grammar in Larkita syntax, which the editor starts with
let fileName = '';       // the name of the file the grammar was opened from or saved to
let editorName = '';     // the name of the file whose text the editor shows, if it has an error

// KaTeX has no slanted font: the names of functions like closure and goto, which the lecture notes set with
// \textsl, are set in italics.
const KATEX = { throwOnError: false, macros: { '\\textsl': '\\textit{#1}' } };

// Render a text that may contain formulas enclosed in \( and \).
function renderMixed(element, text) {
  const parts = text.split(/\\\((.*?)\\\)/s);
  parts.forEach((part, i) => {
    if (i % 2 === 0) {
      if (part) {
        element.appendChild(document.createTextNode(part));
      }
    } else {
      const span = document.createElement('span');
      katex.render(part, span, KATEX);
      element.appendChild(span);
    }
  });
}

function addCell(parent, cls) {
  const div = document.createElement('div');
  div.className = cls;
  parent.appendChild(div);
  return div;
}

// Show the pieces of an expression; the line may be broken between two pieces.
function setPieces(cell, pieces) {
  cell.innerHTML = '';
  pieces.forEach((piece) => {
    const span = document.createElement('span');
    span.className = 'piece';
    renderMixed(span, piece);
    cell.appendChild(span);
    cell.appendChild(document.createTextNode(' '));
  });
}

function addRow(block, data) {
  const cells = ['lhs', 'rel', 'expr', 'rule'].map((cls) => addCell(block, cls));
  renderMixed(cells[0], data.lhs);
  renderMixed(cells[1], data.rel);
  setPieces(cells[2], data.expr);
  for (const rule of data.rule) {
    renderMixed(addCell(cells[3], 'rule-item'), rule);
  }
  if (data.cls) {
    cells.forEach((cell) => cell.classList.add(data.cls));
  }
  if (data.only) {
    cells.forEach((cell) => cell.classList.add(`only-${data.only}`));
  }
  return { cells, data };
}

function graphElements(ids) {
  return ids.map((id) => document.getElementById(id)).filter((element) => element !== null);
}

function carryOut(step) {
  const record = { elements: [], rows: [] };
  if (step.kind === 'block') {
    if (step.heading) {
      const heading = document.createElement('h2');
      heading.textContent = step.heading;
      $('steps').appendChild(heading);
      record.elements.push(heading);
    }
    const block = document.createElement('div');
    block.className = 'block';
    $('steps').appendChild(block);
    blocks.set(step.block, block);
    record.elements.push(block);
  }
  const block = blocks.get(step.block);
  for (const data of step.rows) {
    const row = addRow(block, data);
    record.rows.push(row);
    record.elements.push(...row.cells);
  }
  graphElements(step.reveal).forEach((element) => element.classList.add('shown'));
  graphElements(step.flag).forEach((element) => element.classList.add('conflict'));
  records.push(record);
}

function undo(step) {
  const record = records.pop();
  record.elements.forEach((element) => element.remove());
  if (step.kind === 'block') {
    blocks.delete(step.block);
  }
  graphElements(step.reveal).forEach((element) => element.classList.remove('shown'));
  graphElements(step.flag).forEach((element) => element.classList.remove('conflict'));
}

// Highlight the rows that the micro steps from first to done - 1 have added and the elements of the graph
// that they concern.
function highlight(first) {
  const rows = records.slice(first, done).flatMap((record) => record.rows);
  for (const row of rows) {
    row.cells.forEach((cell) => cell.classList.add('current'));
    if (row.data.marked) {
      setPieces(row.cells[2], row.data.marked);
    }
    highlighted.push(row);
  }
  const ids = [...new Set(steps.slice(first, done).flatMap((step) => step.focus))];
  const focus = graphElements(ids);
  focus.forEach((element) => element.classList.add('current'));
  if (focus.length > 0) {
    focus[focus.length - 1].scrollIntoView({ block: 'nearest' });
  }
  const shown = rows.filter((row) => row.cells[2].getClientRects().length > 0);
  if (shown.length > 0) {
    shown[0].cells[2].scrollIntoView({ block: 'nearest' });
    shown[shown.length - 1].cells[2].scrollIntoView({ block: 'nearest' });
  }
}

function clearHighlight() {
  for (const row of highlighted) {
    row.cells.forEach((cell) => cell.classList.remove('current'));
    if (row.data.marked) {
      setPieces(row.cells[2], row.data.expr);
    }
  }
  highlighted = [];
  document.querySelectorAll('#graph .current').forEach((element) => element.classList.remove('current'));
}

// Without micro steps, a step ends after the closure of a state, after a goto that yields a state found
// before, and after every step of the examination for conflicts: these steps have the key stop.
function micro() {
  return $('micro').checked;
}

// Without micro steps, the rows of the micro steps, like the iterations of a closure, are hidden, and only
// the result of every goto is shown.
function showMode() {
  $('steps').classList.toggle('coarse', !micro());
}

// Highlight the current step: the last micro step or, without micro steps, all micro steps since the
// previous stop.
function highlightCurrent() {
  clearHighlight();
  if (done === 0) {
    return;
  }
  let first = done - 1;
  while (!micro() && first > 0 && !steps[first - 1].stop) {
    first -= 1;
  }
  highlight(first);
}

// Carry out the next step: a micro step or, without micro steps, all micro steps up to the next stop.
function stepForward() {
  if (done >= steps.length) {
    return;
  }
  do {
    carryOut(steps[done]);
    done += 1;
  } while (!micro() && done < steps.length && !steps[done - 1].stop);
  highlightCurrent();
  update();
}

// Undo the last step: a micro step or, without micro steps, all micro steps back to the previous stop.
function stepBack() {
  if (done === 0) {
    return;
  }
  clearHighlight();
  do {
    undo(steps[done - 1]);
    done -= 1;
  } while (!micro() && done > 0 && !steps[done - 1].stop);
  highlightCurrent();
  update();
}

// Undo all steps at once: the page shows the same grammar as right after it was created or opened.
function reset() {
  clearHighlight();
  $('steps').innerHTML = '';
  blocks.clear();
  records = [];
  done = 0;
  document.querySelectorAll('#graph .shown, #graph .conflict').forEach((element) => {
    element.classList.remove('shown', 'conflict');
  });
  update();
}

function update() {
  $('step').disabled = done >= steps.length;
  $('back').disabled = done === 0;
  $('reset').disabled = done === 0;
  $('save').disabled = grammarText === '' && $('editor').hidden;
  const status = $('status');
  status.classList.remove('error', 'notice');
  if (steps.length === 0) {
    status.textContent = '';
    return;
  }
  let count = done;
  let total = steps.length;
  let kind = 'Micro step';
  if (!micro()) {
    count = steps.slice(0, done).filter((step) => step.stop).length;
    total = steps.filter((step) => step.stop).length;
    kind = 'Step';
  }
  if (done === steps.length) {
    status.textContent = `${kind} ${count} of ${total}: the computation is finished.`;
  } else if (!micro() && done > 0 && !steps[done - 1].stop) {
    status.textContent = `${kind} ${count} of ${total}. Next: complete the current step.`;
  } else {
    status.textContent = `${kind} ${count} of ${total}. Next: ${steps[done].desc}.`;
  }
}

function showError(message) {
  const status = $('status');
  status.classList.remove('notice');
  status.textContent = message;
  status.classList.add('error');
}

function showMessage(message) {
  const status = $('status');
  status.classList.remove('error');
  status.textContent = message;
  status.classList.add('notice');
}

// Show the notices about the parts of an edited grammar that have been ignored in the status line.
function showNotices(notices) {
  if (notices.length > 0) {
    showMessage(`${notices.join(' ')} ${$('status').textContent}`);
  }
}

// The editor replaces the grammar, which is shown as a formula, by its text in Larkita syntax.
function openEditor(text = grammarText) {
  $('grammar-text').value = text;
  $('grammar').hidden = true;
  $('edit').hidden = true;
  $('editor').hidden = false;
  $('grammar-text').focus();
  update();
}

function closeEditor() {
  editorName = '';
  $('editor').hidden = true;
  $('grammar').hidden = false;
  $('edit').hidden = false;
  update();
}

// Select the line with the given number in the editor, so that an error can be found.
function selectLine(number) {
  const textarea = $('grammar-text');
  const lines = textarea.value.split('\n');
  const index = Math.min(Math.max(number, 1), lines.length) - 1;
  const start = lines.slice(0, index).reduce((sum, line) => sum + line.length + 1, 0);
  textarea.focus();
  textarea.setSelectionRange(start, start + lines[index].length);
}

// Send a grammar in Larkita syntax to the server.  If it is correct, it replaces the grammar and the
// computation starts again; otherwise, the editor shows the grammar with the line of the error selected.
// The result tells whether the grammar is correct.
async function useGrammar(text, prefix = '') {
  let data;
  try {
    const response = await fetch('/api/grammar', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    data = await response.json();
  } catch (e) {
    showError('The program LRStates does not answer.  Is it still running?');
    return false;
  }
  if (data.error) {
    if ($('editor').hidden || $('grammar-text').value !== text) {
      openEditor(text);
    }
    showError(prefix + data.error);
    if (data.line) {
      selectLine(data.line);
    }
    return false;
  }
  if (editorName) {
    fileName = editorName;
  }
  steps = data.steps;
  showGrammar(data);
  reset();
  showNotices(data.notices);
  return true;
}

function applyGrammar() {
  useGrammar($('grammar-text').value);
}

// Open a file with a grammar in Larkita syntax.  Browsers that can show a dialog for files (e.g. Chrome)
// use it; the other browsers use an invisible input element for files.
async function openFile() {
  if (window.showOpenFilePicker) {
    let handle;
    try {
      [handle] = await window.showOpenFilePicker({ types: FILE_TYPES });
    } catch (e) {
      return;       // the dialog was cancelled
    }
    readFile(await handle.getFile());
  } else {
    $('file').click();
  }
}

async function readFile(file) {
  const text = await file.text();
  if (await useGrammar(text, `${file.name}: `)) {
    fileName = file.name;
  } else {
    editorName = file.name;
  }
}

const FILE_TYPES = [{ description: 'Larkita grammar', accept: { 'text/plain': ['.lark'] } }];

// Save the grammar in a file: the text in the editor if it is open, and the grammar shown otherwise.
// Browsers that can show a dialog for saving (e.g. Chrome) use it; the other browsers download the file.
async function saveFile() {
  const editing = !$('editor').hidden;
  const text = editing ? $('grammar-text').value : grammarText;
  const suggested = (editing && editorName) || fileName || 'grammar.lark';
  if (window.showSaveFilePicker) {
    let handle;
    try {
      handle = await window.showSaveFilePicker({ suggestedName: suggested, types: FILE_TYPES });
    } catch (e) {
      return;       // the dialog was cancelled
    }
    try {
      const writable = await handle.createWritable();
      await writable.write(text);
      await writable.close();
    } catch (e) {
      showError(`The file ${handle.name} could not be written: ${e.message}`);
      return;
    }
    fileName = handle.name;
    showMessage(`The grammar has been saved in the file ${handle.name}.`);
  } else {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }));
    link.download = suggested;
    link.click();
    URL.revokeObjectURL(link.href);
    showMessage(`The grammar has been downloaded as ${suggested}.`);
  }
}

function showGrammar(data) {
  grammarText = data.larkita;
  closeEditor();
  katex.render(data.grammar, $('grammar'), KATEX);
  const first = $('first');
  first.innerHTML = '';
  for (const line of data.first) {
    const div = document.createElement('div');
    katex.render(line, div, KATEX);
    first.appendChild(div);
  }
  const graph = $('graph');
  graph.innerHTML = data.svg;
  const svg = graph.querySelector('svg');
  svg.removeAttribute('width');
  svg.removeAttribute('height');
  // Graphviz measures in points: the graph is shown at most a little larger than its natural size.
  svg.style.maxWidth = `${Math.round(data.width * 1.5)}px`;
}

// Create a random grammar with the numbers of variables and rules given.
async function createGrammar(seed = '') {
  const variables = parseInt($('variables').value, 10);
  const rules = parseInt($('rules').value, 10);
  if (Number.isNaN(variables) || variables < 1 || variables > 5) {
    showError('The number of variables must be between 1 and 5.');
    return;
  }
  if (Number.isNaN(rules) || rules < variables || rules > 8) {
    showError('The number of rules must be between the number of variables and 8.');
    return;
  }
  let data;
  try {
    const response = await fetch(`/api/start?variables=${variables}&rules=${rules}&seed=${seed}`);
    data = await response.json();
  } catch (e) {
    showError('The program LRStates does not answer.  Is it still running?');
    return;
  }
  if (data.error) {
    showError(data.error);
    return;
  }
  steps = data.steps;
  fileName = '';
  showGrammar(data);
  reset();
}

function onButton(id, action) {
  const button = $(id);
  // The buttons must not keep the focus, since a space would then press them again.
  button.addEventListener('mousedown', (event) => event.preventDefault());
  button.addEventListener('click', () => {
    button.blur();
    action();
  });
}

onButton('create', () => createGrammar());
onButton('open', openFile);
onButton('save', saveFile);
onButton('step', stepForward);
onButton('back', stepBack);
onButton('reset', reset);
onButton('edit', () => openEditor());
onButton('apply', applyGrammar);
onButton('cancel', closeEditor);

$('file').addEventListener('change', () => {
  const file = $('file').files[0];
  $('file').value = '';
  if (file) {
    readFile(file);
  }
});

// The switch must not keep the focus either, since a space would then toggle it.
$('micro').addEventListener('change', () => {
  $('micro').blur();
  showMode();
  highlightCurrent();
  update();
});

$('variables').addEventListener('input', () => {
  $('rules').min = $('variables').value;
});

document.addEventListener('keydown', (event) => {
  // In the editor, all keys are typed into the grammar.
  if (event.target.tagName === 'TEXTAREA') {
    return;
  }
  if (event.target.tagName === 'INPUT' && event.target.type === 'number') {
    if (event.key === 'Enter') {
      event.preventDefault();
      event.target.blur();
      createGrammar();
    }
    return;
  }
  if (event.key === ' ') {
    event.preventDefault();
    stepForward();
  } else if (event.key === 'Backspace') {
    event.preventDefault();
    stepBack();
  }
});

// The splitter between the panes changes the width of the left pane, which is a fraction of the width of
// both panes.  The browser remembers it; a double click restores the original width.
const LEFT_WIDTH = 'lrstates.leftWidth';

function setLeftWidth(fraction) {
  if (fraction === null) {
    $('left-pane').style.flexBasis = '';
    localStorage.removeItem(LEFT_WIDTH);
    return;
  }
  const width = Math.min(Math.max(fraction, 0.1), 0.9);
  $('left-pane').style.flexBasis = `${(width * 100).toFixed(2)}%`;
  localStorage.setItem(LEFT_WIDTH, String(width));
}

$('splitter').addEventListener('pointerdown', (event) => {
  event.preventDefault();
  const splitter = $('splitter');
  splitter.setPointerCapture(event.pointerId);
  document.body.classList.add('dragging');
  const main = document.querySelector('main').getBoundingClientRect();
  const move = (e) => setLeftWidth((e.clientX - main.left) / main.width);
  const stop = () => {
    document.body.classList.remove('dragging');
    splitter.removeEventListener('pointermove', move);
    splitter.removeEventListener('pointerup', stop);
    splitter.removeEventListener('pointercancel', stop);
  };
  splitter.addEventListener('pointermove', move);
  splitter.addEventListener('pointerup', stop);
  splitter.addEventListener('pointercancel', stop);
});

$('splitter').addEventListener('dblclick', () => setLeftWidth(null));

const savedWidth = parseFloat(localStorage.getItem(LEFT_WIDTH) ?? '');
if (!Number.isNaN(savedWidth)) {
  setLeftWidth(savedWidth);
}

// The page can be opened with the parameters variables, rules, seed, micro, and step, e.g.
// http://127.0.0.1:8000/?variables=3&rules=5&seed=7&micro=1&step=10.  Then it creates the grammar that the
// seed determines and carries out the given number of steps, which are micro steps if micro is 1.
async function startFromUrl() {
  const params = new URLSearchParams(window.location.search);
  $('micro').checked = params.get('micro') === '1';
  showMode();
  if (!params.has('variables') && !params.has('seed')) {
    return;
  }
  for (const id of ['variables', 'rules']) {
    if (params.has(id)) {
      $(id).value = params.get(id);
    }
  }
  await createGrammar(params.get('seed') ?? '');
  const count = parseInt(params.get('step') ?? '0', 10);
  for (let i = 0; i < count; i += 1) {
    stepForward();
  }
}

showMode();
update();
startFromUrl();
