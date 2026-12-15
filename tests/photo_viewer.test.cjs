const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync('static/users/photo_viewer.js', 'utf8');
function browser() {
  class Element {
    constructor() {
      this.listeners = {}; this.style = {}; this.dataset = {}; this.classes = new Set();
      this.classList = {add: v => this.classes.add(v), remove: v => this.classes.delete(v),
        toggle: (v, on) => on ? this.classes.add(v) : this.classes.delete(v)};
    }
    addEventListener(name, fn) { this.listeners[name] = fn; }
    emit(name, extra = {}) {
      const event = {preventDefault() { this.prevented = true; }, ...extra};
      this.listeners[name]?.(event); return event;
    }
    showModal() { this.open = true; }
    close() { this.open = false; this.emit('close'); }
    focus(options) { this.focusOptions = options; }
    setAttribute(name, value) { this[name] = value; }
    removeAttribute(name) { delete this[name]; }
    setPointerCapture(id) { this.pointer = id; }
    hasPointerCapture(id) { return this.pointer === id; }
    releasePointerCapture() { delete this.pointer; }
  }
  const ids = Object.fromEntries(['photo-viewer', 'photo-viewer-stage', 'photo-viewer-image',
    'photo-viewer-status', 'photo-viewer-caption', 'photo-zoom-out', 'photo-zoom-in',
    'photo-fit', 'photo-rotate-left', 'photo-rotate-right', 'photo-zoom-level',
    'photo-viewer-close', 'photo-viewer-previous', 'photo-viewer-next', 'photo-viewer-position'].map(id => [id, new Element()]));
  const document = new Element(), window = new Element();
  document.documentElement = {style: {overflow: 'auto'}};
  document.getElementById = id => ids[id];
  ids['photo-viewer-stage'].clientWidth = 800; ids['photo-viewer-stage'].clientHeight = 600;
  const image = ids['photo-viewer-image']; image.naturalWidth = 1600; image.naturalHeight = 1200;
  const makeLink = path => {
    const thumbnail = new Element();
    thumbnail.path = path;
    thumbnail.getAttribute = () => thumbnail.path;
    thumbnail.closest = selector => selector === '[data-photo-gallery]' ? thumbnail.gallery : thumbnail;
    return thumbnail;
  };
  const link = makeLink('/photos/11111111-1111-4111-8111-111111111111/');
  link.dataset.caption = '<script>synthetic caption</script>';
  vm.runInNewContext(source, {document, window});
  const open = () => document.emit('click', {target: link, button: 0});
  return {ids, document, window, image, link, open, makeLink};
}
test('opens private photo, fits dimensions and restores focus without scrolling on close', () => {
  const b = browser(); assert.equal(b.open().prevented, true);
  assert.equal(b.ids['photo-viewer'].open, true);
  assert.equal(b.document.documentElement.style.overflow, 'hidden');
  assert.equal(b.ids['photo-viewer-caption'].textContent, b.link.dataset.caption);
  b.image.emit('load'); assert.equal(b.image.style.width, '800px');
  assert.equal(b.image.hidden, false);
  b.ids['photo-viewer-close'].emit('click');
  assert.equal(b.image.src, undefined); assert.equal(b.image.hidden, true);
  assert.equal(b.document.documentElement.style.overflow, 'auto');
  assert.equal(b.link.focusOptions.preventScroll, true);
});
test('zoom and mouse/touch pointer pan stay bounded; fit and resize work', () => {
  const b = browser(); b.open(); b.image.emit('load');
  b.ids['photo-zoom-in'].emit('click'); b.ids['photo-zoom-in'].emit('click');
  const stage = b.ids['photo-viewer-stage'];
  stage.emit('pointerdown', {button: 0, pointerId: 4, clientX: 0, clientY: 0});
  stage.emit('pointermove', {pointerId: 4, clientX: 5000, clientY: -5000});
  assert.equal(b.image.style.transform, 'translate(400px, -300px) rotate(0deg) scale(2)');
  stage.emit('pointercancel', {pointerId: 4}); assert.equal(stage.pointer, undefined);
  for (let i = 0; i < 20; i++) b.ids['photo-zoom-in'].emit('click');
  assert.equal(b.ids['photo-zoom-level'].textContent, '600%');
  assert.equal(b.ids['photo-zoom-in'].disabled, true);
  stage.clientWidth = 400; b.window.emit('resize'); assert.equal(b.image.style.width, '400px');
  b.ids['photo-fit'].emit('click'); assert.equal(b.image.style.transform, 'translate(0px, 0px) rotate(0deg) scale(1)');
  b.ids['photo-zoom-out'].emit('click'); assert.equal(b.ids['photo-zoom-level'].textContent, '100%');
});
test('keyboard zoom/pan, Escape and load failure retain usable exit', () => {
  const b = browser(); b.open(); b.image.emit('load'); const dialog = b.ids['photo-viewer'];
  dialog.emit('keydown', {key: '+'}); dialog.emit('keydown', {key: 'ArrowLeft'});
  assert.equal(b.image.style.transform, 'translate(50px, 0px) rotate(0deg) scale(1.5)');
  dialog.emit('keydown', {key: '0'}); assert.equal(b.ids['photo-zoom-level'].textContent, '100%');
  dialog.emit('cancel'); assert.equal(dialog.open, false);
  b.open(); b.image.emit('error'); assert.match(b.ids['photo-viewer-status'].textContent, /try again/);
  assert.equal(b.ids['photo-zoom-in'].disabled, true);
  b.ids['photo-viewer-close'].emit('click'); assert.equal(dialog.open, false);
});
test('rotation fits the new orientation and resets when another photo opens', () => {
  const b = browser();
  b.open();
  assert.equal(b.ids['photo-rotate-right'].disabled, true);
  b.image.emit('load');
  b.ids['photo-rotate-right'].emit('click');
  assert.equal(b.image.style.width, '600px');
  assert.equal(b.image.style.height, '450px');
  assert.match(b.image.style.transform, /rotate\(90deg\)/);
  b.ids['photo-rotate-left'].emit('click');
  assert.equal(b.image.style.width, '800px');
  b.ids['photo-rotate-left'].emit('click');
  b.ids['photo-viewer-close'].emit('click');
  b.open();
  b.image.emit('load');
  assert.match(b.image.style.transform, /rotate\(0deg\)/);
});
test('opens originals on a hospital-scoped photo route', () => {
  const b = browser();
  b.link.path = '/workspaces/22222222-2222-4222-8222-222222222222' + b.link.path;
  assert.equal(b.open().prevented, true);
  assert.equal(b.image.src, b.link.path);
});
test('opens My visits photos in place with zoom, fit, rotation, and Escape', () => {
  const b = browser();
  b.link.path = '/workspaces/22222222-2222-4222-8222-222222222222/my-visits' + b.link.path;
  const dialog = b.ids['photo-viewer'];
  assert.equal(b.open().prevented, true);
  assert.equal(dialog.open, true);
  assert.equal(b.image.src, b.link.path);
  b.image.emit('load');
  b.ids['photo-zoom-in'].emit('click');
  b.ids['photo-zoom-in'].emit('click');
  b.ids['photo-zoom-out'].emit('click');
  assert.equal(b.ids['photo-zoom-level'].textContent, '150%');
  b.ids['photo-rotate-left'].emit('click');
  assert.match(b.image.style.transform, /rotate\(270deg\)/);
  b.ids['photo-rotate-right'].emit('click');
  b.ids['photo-fit'].emit('click');
  assert.equal(b.image.style.transform, 'translate(0px, 0px) rotate(0deg) scale(1)');
  dialog.emit('cancel');
  assert.equal(dialog.open, false);
  assert.equal(b.image.src, undefined);
  assert.equal(b.link.focusOptions.preventScroll, true);
});
test('external and modified links retain normal navigation', () => {
  const b = browser(); b.link.path = 'https://external.example/photos/11111111-1111-4111-8111-111111111111/';
  assert.equal(b.open().prevented, undefined); assert.equal(b.image.src, undefined);
  b.link.path = '/photos/11111111-1111-4111-8111-111111111111/';
  assert.equal(b.document.emit('click', {target: b.link, ctrlKey: true}).prevented, undefined);
});
test('side arrows browse the current gallery in order without closing or carrying over zoom', () => {
  const b = browser();
  const second = b.makeLink('/photos/22222222-2222-4222-8222-222222222222/');
  const outside = b.makeLink('/photos/33333333-3333-4333-8333-333333333333/');
  const invalid = b.makeLink('https://external.example/photos/44444444-4444-4444-8444-444444444444/');
  b.link.gallery = second.gallery = {querySelectorAll: () => [b.link, invalid, second]};
  outside.gallery = {querySelectorAll: () => [outside]};
  second.dataset.caption = 'Second synthetic photograph';
  const previous = b.ids['photo-viewer-previous'], next = b.ids['photo-viewer-next'];
  const dialog = b.ids['photo-viewer'], position = b.ids['photo-viewer-position'];
  b.open();
  assert.equal(previous.hidden, false);
  assert.equal(previous['aria-disabled'], 'true');
  assert.equal(position.textContent, 'Photo 1 of 2');
  b.image.emit('load');
  b.ids['photo-zoom-in'].emit('click');
  b.ids['photo-rotate-right'].emit('click');
  dialog.emit('keydown', {key: 'ArrowRight'});
  assert.equal(b.image.src, b.link.path);
  next.emit('click');
  assert.equal(dialog.open, true);
  assert.equal(b.image.src, second.path);
  assert.equal(b.image.hidden, true);
  assert.equal(position.textContent, 'Photo 2 of 2');
  assert.equal(next['aria-disabled'], 'true');
  assert.equal(b.ids['photo-viewer-caption'].textContent, second.dataset.caption);
  b.image.emit('load');
  assert.match(b.image.style.transform, /rotate\(0deg\) scale\(1\)/);
  next.emit('click');
  assert.equal(b.image.src, second.path);
  dialog.emit('keydown', {key: 'ArrowLeft'});
  assert.equal(b.image.src, b.link.path);
  dialog.emit('cancel');
  assert.equal(b.link.focusOptions.preventScroll, true);
  b.document.emit('click', {target: outside, button: 0});
  assert.equal(previous.hidden, true);
  assert.equal(next.hidden, true);
});
