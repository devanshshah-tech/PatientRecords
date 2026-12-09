const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');

const source = fs.readFileSync('static/users/theme.js', 'utf8');
const key = 'patientrecords.theme';

function browser({matches = false, saved = null, blocked = false} = {}) {
  function events() {
    const handlers = new Map();
    return {
      addEventListener(name, callback) { handlers.set(name, callback); },
      emit(name, payload) { handlers.get(name)?.(payload); },
    };
  }
  const root = {dataset: {}};
  const control = {hidden: true};
  const picker = {...events(), closest: () => control};
  const system = {...events(), matches};
  const storage = new Map([[key, saved]]);
  const document = {...events(), documentElement: root, getElementById: () => picker};
  const window = {
    ...events(),
    matchMedia: () => system,
    get localStorage() {
      if (blocked) throw Error('storage unavailable');
      return {getItem: name => storage.get(name), setItem: (name, value) => storage.set(name, value)};
    },
  };
  vm.runInNewContext(source, {document, window});
  return {root, control, picker, system, storage, document, window};
}

test('uses the system appearance before rendering and follows system changes', () => {
  const b = browser({matches: true, saved: 'invalid'});
  assert.equal(b.root.dataset.theme, 'dark');
  b.document.emit('DOMContentLoaded');
  assert.equal(b.control.hidden, false);
  assert.equal(b.picker.value, 'system');
  b.system.matches = false;
  b.system.emit('change');
  assert.equal(b.root.dataset.theme, 'light');
});

test('saves manual overrides and returns to the system preference', () => {
  const b = browser({saved: 'light', matches: true});
  assert.equal(b.root.dataset.theme, 'light');
  b.document.emit('DOMContentLoaded');
  b.picker.value = 'dark';
  b.picker.emit('change');
  assert.equal(b.root.dataset.theme, 'dark');
  assert.equal(b.storage.get(key), 'dark');
  b.system.matches = false;
  b.system.emit('change');
  assert.equal(b.root.dataset.theme, 'dark');
  b.picker.value = 'system';
  b.picker.emit('change');
  assert.equal(b.root.dataset.theme, 'light');
  assert.equal(b.storage.get(key), 'system');
});

test('applies a preference changed in another tab', () => {
  const b = browser();
  b.document.emit('DOMContentLoaded');
  b.window.emit('storage', {key, newValue: 'dark'});
  assert.equal(b.picker.value, 'dark');
  assert.equal(b.root.dataset.theme, 'dark');
  b.window.emit('storage', {key: null, newValue: null});
  assert.equal(b.picker.value, 'system');
  assert.equal(b.root.dataset.theme, 'light');
});

test('still switches the current page when browser storage is blocked', () => {
  const b = browser({blocked: true});
  b.document.emit('DOMContentLoaded');
  b.picker.value = 'dark';
  b.picker.emit('change');
  assert.equal(b.root.dataset.theme, 'dark');
});
