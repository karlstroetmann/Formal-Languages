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

// Highlight the rows that the step has added and the elements of the graph that it concerns.
function highlight(step, record) {
  for (const row of record.rows) {
    row.cells.forEach((cell) => cell.classList.add('current'));
    if (row.data.marked) {
      setPieces(row.cells[2], row.data.marked);
    }
    highlighted.push(row);
  }
  const focus = graphElements(step.focus);
  focus.forEach((element) => element.classList.add('current'));
  if (focus.length > 0) {
    focus[focus.length - 1].scrollIntoView({ block: 'nearest' });
  }
  if (record.rows.length > 0) {
    record.rows[0].cells[2].scrollIntoView({ block: 'nearest' });
    record.rows[record.rows.length - 1].cells[2].scrollIntoView({ block: 'nearest' });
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

function stepForward() {
  if (done >= steps.length) {
    return;
  }
  clearHighlight();
  carryOut(steps[done]);
  done += 1;
  highlight(steps[done - 1], records[records.length - 1]);
  update();
}

// Carry out the steps up to the end of the next state at once: the steps that compute the closure of the
// state, together with the gotos that yield states found before.  During the examination for conflicts,
// Next is the same as Step.  Only the last step is highlighted.
function nextState() {
  if (done >= steps.length) {
    return;
  }
  clearHighlight();
  do {
    carryOut(steps[done]);
    done += 1;
  } while (done < steps.length && !steps[done - 1].stop);
  highlight(steps[done - 1], records[records.length - 1]);
  update();
}

function stepBack() {
  if (done === 0) {
    return;
  }
  clearHighlight();
  undo(steps[done - 1]);
  done -= 1;
  if (done > 0) {
    highlight(steps[done - 1], records[records.length - 1]);
  }
  update();
}

// Undo the steps back to the previous step where Next stops, so that Previous undoes what Next has done.
// In the middle of the computation of a state, Previous undoes the steps of this state that are done.
function previousState() {
  if (done === 0) {
    return;
  }
  clearHighlight();
  do {
    undo(steps[done - 1]);
    done -= 1;
  } while (done > 0 && !steps[done - 1].stop);
  if (done > 0) {
    highlight(steps[done - 1], records[records.length - 1]);
  }
  update();
}

// Undo all steps at once: the page shows the same grammar, as right after Start.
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
  $('next').disabled = done >= steps.length;
  $('back').disabled = done === 0;
  $('previous').disabled = done === 0;
  $('reset').disabled = done === 0;
  const status = $('status');
  status.classList.remove('error', 'notice');
  if (steps.length === 0) {
    status.textContent = '';
  } else if (done === steps.length) {
    status.textContent = `Step ${done} of ${steps.length}: the computation is finished.`;
  } else {
    status.textContent = `Step ${done} of ${steps.length}. Next: ${steps[done].desc}.`;
  }
}

function showError(message) {
  const status = $('status');
  status.classList.remove('notice');
  status.textContent = message;
  status.classList.add('error');
}

// Show the notices about the parts of an edited grammar that have been ignored in the status line.
function showNotices(notices) {
  if (notices.length > 0) {
    const status = $('status');
    status.textContent = `${notices.join(' ')} ${status.textContent}`;
    status.classList.add('notice');
  }
}

// The editor replaces the grammar, which is shown as a formula, by its text in Larkita syntax.
function openEditor() {
  $('grammar-text').value = grammarText;
  $('grammar').hidden = true;
  $('edit').hidden = true;
  $('editor').hidden = false;
  $('grammar-text').focus();
}

function closeEditor() {
  $('editor').hidden = true;
  $('grammar').hidden = false;
  $('edit').hidden = false;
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

// Send the edited grammar to the server.  If it is correct, it replaces the grammar and the computation
// starts again; otherwise, the editor stays open and the line with the error is selected.
async function saveGrammar() {
  const text = $('grammar-text').value;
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
    return;
  }
  if (data.error) {
    showError(data.error);
    if (data.line) {
      selectLine(data.line);
    }
    return;
  }
  steps = data.steps;
  showGrammar(data);
  reset();
  showNotices(data.notices);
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

async function startNew(seed = '') {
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

onButton('start', () => startNew());
onButton('step', stepForward);
onButton('next', nextState);
onButton('back', stepBack);
onButton('previous', previousState);
onButton('reset', reset);
onButton('edit', openEditor);
onButton('save', saveGrammar);
onButton('cancel', closeEditor);

$('variables').addEventListener('input', () => {
  $('rules').min = $('variables').value;
});

document.addEventListener('keydown', (event) => {
  // In the editor, all keys are typed into the grammar.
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
    nextState();
  } else if (event.key === ' ') {
    event.preventDefault();
    stepForward();
  } else if (event.key === 'Backspace' && event.shiftKey) {
    event.preventDefault();
    previousState();
  } else if (event.key === 'Backspace') {
    event.preventDefault();
    stepBack();
  }
});

// The page can be opened with the parameters variables, rules, seed, and step, e.g.
// http://127.0.0.1:8000/?variables=3&rules=5&seed=7&step=10.  Then it creates the grammar that the seed
// determines and carries out the given number of steps.
async function startFromUrl() {
  const params = new URLSearchParams(window.location.search);
  if (!params.has('variables') && !params.has('seed')) {
    return;
  }
  for (const id of ['variables', 'rules']) {
    if (params.has(id)) {
      $(id).value = params.get(id);
    }
  }
  await startNew(params.get('seed') ?? '');
  const count = parseInt(params.get('step') ?? '0', 10);
  for (let i = 0; i < count; i += 1) {
    stepForward();
  }
}

startFromUrl();
