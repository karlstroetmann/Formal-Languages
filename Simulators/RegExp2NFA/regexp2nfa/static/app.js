'use strict';

// The browser side of RegExp2NFA.  The server computes all steps at once (see steps.py for their format);
// this script carries them out one by one and undoes them.

const $ = (id) => document.getElementById(id);

let steps = [];          // the steps of the current construction
let done = 0;            // the number of steps carried out so far
let records = [];        // for every step carried out: the elements and rows it has created
let regexpLatex = '';    // the regular expression as a formula without colors
let regexpText = '';     // the regular expression in the syntax of the notebooks, which the editor starts with

const KATEX = { throwOnError: false };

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
  return cells;
}

function graphElements(ids) {
  return ids.map((id) => document.getElementById(id)).filter((element) => element !== null);
}

function carryOut(step) {
  const record = { elements: [], cells: [] };
  if (step.heading) {
    const heading = document.createElement('h2');
    heading.textContent = step.heading;
    $('steps').appendChild(heading);
    record.elements.push(heading);
  }
  const block = document.createElement('div');
  block.className = 'block';
  $('steps').appendChild(block);
  record.elements.push(block);
  for (const data of step.rows) {
    record.cells.push(...addRow(block, data));
  }
  graphElements(step.reveal).forEach((element) => element.classList.add('shown'));
  graphElements(step.unflag).forEach((element) => element.classList.remove('accepting'));
  graphElements(step.flag).forEach((element) => element.classList.add('accepting'));
  records.push(record);
}

function undo(step) {
  const record = records.pop();
  record.elements.forEach((element) => element.remove());
  graphElements(step.reveal).forEach((element) => element.classList.remove('shown'));
  graphElements(step.flag).forEach((element) => element.classList.remove('accepting'));
  graphElements(step.unflag).forEach((element) => element.classList.add('accepting'));
}

// Highlight the current step: its rows, the subexpression in the regular expression, the states of its
// operands in yellow, and the states and transitions that it adds in blue.
function highlightCurrent() {
  document.querySelectorAll('.block > .current').forEach((cell) => cell.classList.remove('current'));
  document.querySelectorAll('.graph .current, .graph .target').forEach((element) => {
    element.classList.remove('current', 'target');
  });
  if (done === 0) {
    katex.render(regexpLatex, $('regexp'), KATEX);
    return;
  }
  const step = steps[done - 1];
  const record = records[done - 1];
  record.cells.forEach((cell) => cell.classList.add('current'));
  katex.render(step.regexp, $('regexp'), KATEX);
  graphElements(step.focus).forEach((element) => element.classList.add('current'));
  const targets = graphElements(step.target);
  targets.forEach((element) => element.classList.add('target'));
  // If the graph is wider than the pane, the states and transitions that the step adds are scrolled into view.
  if (targets.length > 0) {
    targets[0].scrollIntoView({ block: 'nearest', inline: 'nearest' });
    targets[targets.length - 1].scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }
  if (record.cells.length > 0) {
    record.cells[2].scrollIntoView({ block: 'nearest' });
    record.cells[record.cells.length - 2].scrollIntoView({ block: 'nearest' });
  }
}

function stepForward() {
  if (done >= steps.length) {
    return;
  }
  carryOut(steps[done]);
  done += 1;
  highlightCurrent();
  update();
}

function stepBack() {
  if (done === 0) {
    return;
  }
  undo(steps[done - 1]);
  done -= 1;
  highlightCurrent();
  update();
}

// Undo all steps at once: the page shows the same regular expression as right after it was created.
function reset() {
  $('steps').innerHTML = '';
  records = [];
  done = 0;
  document.querySelectorAll('.graph .shown, .graph .accepting').forEach((element) => {
    element.classList.remove('shown', 'accepting');
  });
  highlightCurrent();
  update();
}

function update() {
  $('step').disabled = done >= steps.length;
  $('back').disabled = done === 0;
  $('reset').disabled = done === 0;
  const status = $('status');
  status.classList.remove('error', 'notice');
  if (steps.length === 0) {
    status.textContent = '';
  } else if (done === steps.length) {
    status.textContent = `Step ${done} of ${steps.length}: A(r) has been constructed.`;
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

// The editor replaces the regular expression, which is shown as a formula, by its text in the syntax of the
// notebooks.
function openEditor(text = regexpText) {
  $('regexp-text').value = text;
  $('view').hidden = true;
  $('edit').hidden = true;
  $('editor').hidden = false;
  $('regexp-text').focus();
  update();
}

function closeEditor() {
  $('editor').hidden = true;
  $('view').hidden = false;
  $('edit').hidden = false;
  update();
}

// Insert a character that is hard to type at the cursor of the editor.
function insert(c) {
  const input = $('regexp-text');
  const start = input.selectionStart ?? input.value.length;
  const end = input.selectionEnd ?? start;
  input.value = input.value.slice(0, start) + c + input.value.slice(end);
  input.focus();
  input.setSelectionRange(start + c.length, start + c.length);
}

// Send the regular expression in the editor to the server.  If it is correct, it replaces the regular
// expression and the construction starts again; otherwise, the error is selected in the editor.
async function applyRegexp() {
  const text = $('regexp-text').value;
  let data;
  try {
    const response = await fetch('/api/regexp', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    data = await response.json();
  } catch (e) {
    showError('The program RegExp2NFA does not answer.  Is it still running?');
    return;
  }
  if (data.error) {
    showError(data.error);
    if (data.start !== undefined) {
      const input = $('regexp-text');
      input.focus();
      input.setSelectionRange(data.start, data.end);
    }
    return;
  }
  steps = data.steps;
  showRegexp(data);
  reset();
}

// Show an SVG drawn by Graphviz, which measures in points: it is shown at most a little larger than its
// natural size and not much smaller, since the NFAs are wide; the pane scrolls if it is too narrow.
function showSvg(element, svgText, width, factor) {
  element.innerHTML = svgText;
  const svg = element.querySelector('svg');
  svg.removeAttribute('width');
  svg.removeAttribute('height');
  svg.style.maxWidth = `${Math.round(width * factor)}px`;
  svg.style.minWidth = `${Math.round(width * 0.85)}px`;
}

function showRegexp(data) {
  regexpLatex = data.regexp;
  regexpText = data.text;
  closeEditor();
  katex.render(data.caption, $('caption'), KATEX);
  showSvg($('graph'), data.svg, data.width, 1.6);
}

const LIMITS = { characters: [1, 6], stars: [0, 3] };

// Create a random regular expression with the numbers of characters and Kleene closures given.
async function createRegexp(seed = '') {
  const values = {};
  for (const [id, [low, high]] of Object.entries(LIMITS)) {
    const value = parseInt($(id).value, 10);
    if (Number.isNaN(value) || value < low || value > high) {
      showError(`The number of ${$(id).parentElement.textContent.trim()} must be between ${low} and ${high}.`);
      return;
    }
    values[id] = value;
  }
  let data;
  try {
    const response = await fetch(`/api/start?characters=${values.characters}&stars=${values.stars}&seed=${seed}`);
    data = await response.json();
  } catch (e) {
    showError('The program RegExp2NFA does not answer.  Is it still running?');
    return;
  }
  if (data.error) {
    showError(data.error);
    return;
  }
  steps = data.steps;
  showRegexp(data);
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

onButton('create', () => createRegexp());
onButton('step', stepForward);
onButton('back', stepBack);
onButton('reset', reset);
onButton('edit', () => openEditor());
onButton('apply', applyRegexp);
onButton('cancel', closeEditor);
onButton('insert-eps', () => insert('𝜀'));
onButton('insert-empty', () => insert('∅'));

document.addEventListener('keydown', (event) => {
  // In the editor, Enter applies the regular expression, Escape cancels, and all other keys are typed.
  if (event.target.id === 'regexp-text') {
    if (event.key === 'Enter') {
      event.preventDefault();
      applyRegexp();
    } else if (event.key === 'Escape') {
      event.preventDefault();
      closeEditor();
    }
    return;
  }
  if (event.target.tagName === 'INPUT' && event.target.type === 'number') {
    if (event.key === 'Enter') {
      event.preventDefault();
      event.target.blur();
      createRegexp();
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
const LEFT_WIDTH = 'regexp2nfa.leftWidth';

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

// The page can be opened with the parameters characters, stars, seed, and step, e.g.
// http://127.0.0.1:8000/?characters=4&stars=1&seed=7&step=5.  Then it creates the regular expression that
// the seed determines and carries out the given number of steps.
async function startFromUrl() {
  const params = new URLSearchParams(window.location.search);
  if (!params.has('characters') && !params.has('seed')) {
    return;
  }
  for (const id of Object.keys(LIMITS)) {
    if (params.has(id)) {
      $(id).value = params.get(id);
    }
  }
  await createRegexp(params.get('seed') ?? '');
  const count = parseInt(params.get('step') ?? '0', 10);
  for (let i = 0; i < count; i += 1) {
    stepForward();
  }
}

update();
startFromUrl();
