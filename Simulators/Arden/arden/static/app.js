'use strict';

// The browser side of Arden.  The server computes all steps at once (see derivation.py for their format);
// this script carries them out one by one and undoes them.  Below the graph of the DFA, the page shows the
// system of equations after the last step that has been carried out.

const $ = (id) => document.getElementById(id);

let first = null;        // the line of r(F), which the computation starts with
let dfaText = '';        // the DFA in the notation of the notebooks, which the editor starts with
let fileName = '';       // the name of the file the DFA was opened from or saved to
let editorName = '';     // the name of the file whose text the editor shows, if it has an error
let steps = [];          // the steps of the current computation
let done = 0;            // the number of steps carried out so far
const lines = new Map(); // line number -> { block, pending, header, rows }
let highlighted = [];    // the rows that are highlighted for the current step

// A row is an object { cells, expr, plain }: the four cells of the row, the cell of its expression, and
// the LaTeX code of the expression without colors.  The relation of every row is ≐, since equations between
// regular expressions only hold up to equivalence.

function tex(element, latex) {
  katex.render(latex, element, { throwOnError: false });
}

function addCell(parent, cls) {
  const div = document.createElement('div');
  div.className = cls;
  parent.appendChild(div);
  return div;
}

function addCells(block) {
  return ['lhs', 'rel', 'expr', 'rule'].map((cls) => addCell(block, cls));
}

function addLine(step) {
  const block = document.createElement('div');
  block.className = 'line';
  $('formulas').appendChild(block);
  const cells = addCells(block);
  tex(cells[0], step.lhs);
  tex(cells[1], '\\doteq');
  tex(cells[2], step.pending);
  for (const rule of step.rule ?? []) {
    tex(addCell(cells[3], 'rule-item'), rule);
  }
  const header = { cells, expr: cells[2], plain: step.pending };
  lines.set(step.line, { block, pending: step.pending, header, rows: [] });
}

function removeLine(step) {
  lines.get(step.line).block.remove();
  lines.delete(step.line);
}

function addRow(step) {
  const line = lines.get(step.line);
  const cells = addCells(line.block);
  tex(cells[1], '\\doteq');
  tex(cells[2], step.plain);
  for (const rule of step.rule) {
    tex(addCell(cells[3], 'rule-item'), rule);
  }
  line.rows.push({ cells, expr: cells[2], plain: step.plain });
  if (step.done) {
    line.header.plain = step.done;
    tex(line.header.expr, step.done);
  }
}

function removeRow(step) {
  const line = lines.get(step.line);
  const row = line.rows.pop();
  row.cells.forEach((cell) => cell.remove());
  if (step.done) {
    line.header.plain = line.pending;
    tex(line.header.expr, line.pending);
  }
}

// Highlight the rows that the step changed: the new row shows the parts the step created in blue and
// the previous row shows the parts the step replaced in red.
function highlight(step) {
  const line = lines.get(step.line);
  if (step.kind === 'line') {
    mark(line.header, null);
    line.header.expr.scrollIntoView({ block: 'nearest' });
    return;
  }
  const rows = line.rows;
  const row = rows[rows.length - 1];
  const previous = rows.length >= 2 ? rows[rows.length - 2] : line.header;
  if (step.prev_marked) {
    mark(previous, step.prev_marked);
  }
  mark(row, step.marked);
  if (step.done) {
    mark(line.header, null);
    line.header.expr.scrollIntoView({ block: 'nearest' });
  }
  row.expr.scrollIntoView({ block: 'nearest' });
}

function mark(row, latex) {
  row.cells.forEach((cell) => cell.classList.add('current'));
  if (latex) {
    tex(row.expr, latex);
  }
  highlighted.push(row);
}

function clearHighlight() {
  for (const row of highlighted) {
    row.cells.forEach((cell) => cell.classList.remove('current'));
    tex(row.expr, row.plain);
  }
  highlighted = [];
}

function carryOut(step) {
  if (step.kind === 'line') {
    addLine(step);
  } else {
    addRow(step);
  }
}

function undo(step) {
  if (step.kind === 'line') {
    removeLine(step);
  } else {
    removeRow(step);
  }
}

// Highlight the last step carried out or, if there is none, the line of r(F).
function highlightCurrent() {
  if (done > 0) {
    highlight(steps[done - 1]);
  } else {
    mark(lines.get(0).header, null);
    lines.get(0).header.expr.scrollIntoView({ block: 'nearest' });
  }
}

// Next and Previous stop after the last step of a line, so that Next carries out a whole line at once.
function isStop(step) {
  return Boolean(step.done) || Boolean(step.last);
}

function stepForward() {
  if (done >= steps.length) {
    return;
  }
  clearHighlight();
  carryOut(steps[done]);
  done += 1;
  highlightCurrent();
  update();
}

// Carry out the steps up to the end of the computation of the current line at once.  While the lines are
// added, Next is the same as Step.  Only the last step is highlighted.
function nextLine() {
  if (done >= steps.length) {
    return;
  }
  clearHighlight();
  do {
    carryOut(steps[done]);
    done += 1;
  } while (done < steps.length && !isStop(steps[done - 1]));
  highlightCurrent();
  update();
}

function stepBack() {
  if (done === 0) {
    return;
  }
  clearHighlight();
  undo(steps[done - 1]);
  done -= 1;
  highlightCurrent();
  update();
}

// Undo the steps back to the previous step where Next stops, so that Previous undoes what Next has done.
// In the middle of the computation of a line, Previous undoes the steps of this line that are done.
function previousLine() {
  if (done === 0) {
    return;
  }
  clearHighlight();
  do {
    undo(steps[done - 1]);
    done -= 1;
  } while (done > 0 && !isStop(steps[done - 1]));
  highlightCurrent();
  update();
}

// Undo all steps at once: the page shows the same DFA and only the line of r(F), as right after Start.
function reset() {
  $('formulas').innerHTML = '';
  lines.clear();
  highlighted = [];
  done = 0;
  if (first !== null) {
    addLine(first);
    mark(lines.get(0).header, null);
    lines.get(0).header.expr.scrollIntoView({ block: 'nearest' });
  }
  update();
}

function update() {
  $('step').disabled = done >= steps.length;
  $('next').disabled = done >= steps.length;
  $('back').disabled = done === 0;
  $('previous').disabled = done === 0;
  $('reset').disabled = done === 0;
  $('save').disabled = dfaText === '' && $('editor').hidden;
  const status = $('status');
  status.classList.remove('error', 'notice');
  if (steps.length === 0) {
    status.textContent = '';
  } else if (done === steps.length) {
    status.textContent = `Step ${done} of ${steps.length}: r(F) has been computed.`;
  } else {
    status.textContent = `Step ${done} of ${steps.length}. Next: ${steps[done].what}.`;
  }
  showSystem();
}

// Show the system of equations after the last step that has been carried out.
function showSystem() {
  const latex = done > 0 ? steps[done - 1].system : '';
  $('system-box').hidden = latex === '';
  if (latex === '') {
    $('system').innerHTML = '';
  } else {
    tex($('system'), latex);
  }
}

function showError(message) {
  const status = $('status');
  status.textContent = message;
  status.classList.add('error');
}

// The editor replaces the graph of the DFA by its text in the notation of the notebooks.
function openEditor(text = dfaText) {
  $('dfa-text').value = text;
  $('view').hidden = true;
  $('edit').hidden = true;
  $('editor').hidden = false;
  $('dfa-text').focus();
  update();
}

function closeEditor() {
  editorName = '';
  $('editor').hidden = true;
  $('view').hidden = false;
  $('edit').hidden = false;
  update();
}

function showMessage(message) {
  const status = $('status');
  status.classList.remove('error');
  status.textContent = message;
  status.classList.add('notice');
}

// Select the line with the given number in the editor, so that an error can be found.
function selectLine(number) {
  const textarea = $('dfa-text');
  const lines = textarea.value.split('\n');
  const index = Math.min(Math.max(number, 1), lines.length) - 1;
  const start = lines.slice(0, index).reduce((sum, line) => sum + line.length + 1, 0);
  textarea.focus();
  textarea.setSelectionRange(start, start + lines[index].length);
}

// Send a DFA in the notation of the notebooks to the server.  If it is correct, it replaces the DFA and the
// computation starts again; otherwise, the editor shows the DFA with the line of the error selected.  The
// result tells whether the DFA is correct.
async function useDFA(text, prefix = '') {
  let data;
  try {
    const response = await fetch('/api/dfa', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    data = await response.json();
  } catch (e) {
    showError('The program Arden does not answer.  Is it still running?');
    return false;
  }
  if (data.error) {
    if ($('editor').hidden || $('dfa-text').value !== text) {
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
  first = data.first;
  steps = data.steps;
  showGraph(data);
  reset();
  return true;
}

function applyDFA() {
  useDFA($('dfa-text').value);
}

const FILE_TYPES = [{ description: 'DFA in the notation of the notebooks', accept: { 'text/plain': ['.py'] } }];

// Open a file with a DFA in the notation of the notebooks.  Browsers that can show a dialog for files
// (e.g. Chrome) use it; the other browsers use an invisible input element for files.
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
  if (await useDFA(text, `${file.name}: `)) {
    fileName = file.name;
  } else {
    editorName = file.name;
  }
}

// Save the DFA in a file: the text in the editor if it is open, and the DFA shown otherwise.  Browsers
// that can show a dialog for saving (e.g. Chrome) use it; the other browsers download the file.
async function saveFile() {
  const editing = !$('editor').hidden;
  const text = editing ? $('dfa-text').value : dfaText;
  const suggested = (editing && editorName) || fileName || 'dfa.py';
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
    showMessage(`The DFA has been saved in the file ${handle.name}.`);
  } else {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }));
    link.download = suggested;
    link.click();
    URL.revokeObjectURL(link.href);
    showMessage(`The DFA has been downloaded as ${suggested}.`);
  }
}

function showGraph(data) {
  dfaText = data.text;
  closeEditor();
  const graph = $('graph');
  graph.innerHTML = data.svg;
  const svg = graph.querySelector('svg');
  svg.removeAttribute('width');
  svg.removeAttribute('height');
  svg.style.maxWidth = `${Math.round(data.width * 2.2)}px`;
  tex($('caption'), data.caption);
}

function maxTransitions() {
  const n = parseInt($('n').value, 10);
  return Number.isNaN(n) ? 0 : 2 * (n + 1);
}

async function startNew(seed = '') {
  const n = parseInt($('n').value, 10);
  const transitions = parseInt($('transitions').value, 10);
  if (Number.isNaN(n) || n < 0 || n > 6) {
    showError('n must be a number between 0 and 6.');
    return;
  }
  if (Number.isNaN(transitions) || transitions < 0 || transitions > maxTransitions()) {
    showError(`The number of transitions must be between 0 and ${maxTransitions()}.`);
    return;
  }
  let data;
  try {
    const response = await fetch(`/api/start?n=${n}&transitions=${transitions}&seed=${seed}`);
    data = await response.json();
  } catch (e) {
    showError('The program Arden does not answer.  Is it still running?');
    return;
  }
  if (data.error) {
    showError(data.error);
    return;
  }
  first = data.first;
  steps = data.steps;
  fileName = '';
  showGraph(data);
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

onButton('create', () => startNew());
onButton('open', openFile);
onButton('save', saveFile);
onButton('step', stepForward);
onButton('next', nextLine);
onButton('back', stepBack);
onButton('previous', previousLine);
onButton('reset', reset);
onButton('edit', () => openEditor());
onButton('apply', applyDFA);
onButton('cancel', closeEditor);

$('file').addEventListener('change', () => {
  const file = $('file').files[0];
  $('file').value = '';
  if (file) {
    readFile(file);
  }
});

$('n').addEventListener('input', () => {
  $('transitions').max = maxTransitions();
});

document.addEventListener('keydown', (event) => {
  // In the editor, all keys are typed into the DFA.
  if (event.target.tagName === 'TEXTAREA') {
    return;
  }
  if (event.target.tagName === 'INPUT') {
    if (event.key === 'Enter') {
      event.preventDefault();
      event.target.blur();
      startNew();
    }
    return;
  }
  if (event.key === ' ' && event.shiftKey) {
    event.preventDefault();
    nextLine();
  } else if (event.key === ' ') {
    event.preventDefault();
    stepForward();
  } else if (event.key === 'Backspace' && event.shiftKey) {
    event.preventDefault();
    previousLine();
  } else if (event.key === 'Backspace') {
    event.preventDefault();
    stepBack();
  }
});

// The splitter between the panes changes the width of the left pane, which is a fraction of the width of
// both panes.  The browser remembers it; a double click restores the original width.
const LEFT_WIDTH = 'arden.leftWidth';

function setLeftWidth(fraction) {
  if (fraction === null) {
    $('graph-pane').style.flexBasis = '';
    localStorage.removeItem(LEFT_WIDTH);
    return;
  }
  const width = Math.min(Math.max(fraction, 0.1), 0.9);
  $('graph-pane').style.flexBasis = `${(width * 100).toFixed(2)}%`;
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

// The page can be opened with the parameters n, transitions, seed, and step, e.g.
// http://127.0.0.1:8000/?n=2&transitions=4&seed=7&step=10.  Then it creates the DFA that the seed
// determines and carries out the given number of steps.
async function startFromUrl() {
  const params = new URLSearchParams(window.location.search);
  if (!params.has('n') && !params.has('seed')) {
    return;
  }
  for (const id of ['n', 'transitions']) {
    if (params.has(id)) {
      $(id).value = params.get(id);
    }
  }
  $('transitions').max = maxTransitions();
  await startNew(params.get('seed') ?? '');
  const count = parseInt(params.get('step') ?? '0', 10);
  for (let i = 0; i < count; i += 1) {
    stepForward();
  }
}

startFromUrl();
