import assert from 'node:assert/strict';
import { test } from 'node:test';

import { compare, readFrame, report } from './design-diff.mjs';

const METRICS = { cap: 0.7, ascent: 1, descent: 0.2 };
const solid = (hex, opacity = 1) => {
  const [r, g, b] = [1, 3, 5].map((at) => parseInt(hex.slice(at, at + 2), 16) / 255);
  return [{ type: 'SOLID', color: { r, g, b, a: 1 }, opacity }];
};

function layer(type, [x, y, width, height], rest = {}) {
  return { type, name: type, absoluteBoundingBox: { x: x + 1000, y: y + 500, width, height }, ...rest };
}

function label(characters, box, style = {}, rest = {}) {
  return layer('TEXT', box, {
    characters,
    fills: solid('#111111'),
    style: { fontFamily: 'Inter', fontWeight: 400, fontSize: 20, lineHeightPx: 24, letterSpacing: 0, ...style },
    ...rest,
  });
}

const frameOf = (...children) => readFrame(layer('FRAME', [0, 0, 400, 800], { children }));

let runId = 0;
function seen(text, [x, y, w], style = {}, selector = '.text') {
  const size = style.size ?? 20;
  const first = y + 20;
  const lines = style.lines ?? 1;
  runId += 1;
  return {
    runIds: [runId], whole: true, text, selector, metrics: METRICS, x, y, w, h: 24 * lines, first, last: first + (lines - 1) * 24, lines,
    runs: [{ text, family: 'Inter', weight: 400, size, letterSpacing: 0, color: { r: 17, g: 17, b: 17, a: 1 }, ...style }],
  };
}

const pageOf = (texts, boxes = []) => ({ texts, boxes });
const found = (design, page) => compare(design, page).differences.map(({ kind, what, expected, actual }) => [kind, what, expected, actual]);

test('a page built as drawn has no differences', () => {
  const design = frameOf(label('Title', [20, 0, 100, 24]), label('Text', [20, 40, 100, 24]));
  const page = pageOf([seen('Title', [20, 0, 100]), seen('Text', [20, 40, 100])]);
  assert.deepEqual(found(design, page), []);
});

test('font, weight, size and colour are reported', () => {
  const design = frameOf(label('Vote', [20, 0, 100, 24], { fontFamily: 'Montserrat', fontWeight: 500 }, { fills: solid('#1a3f9e') }));
  const page = pageOf([seen('Vote', [20, 0, 100], { size: 16 })]);
  assert.deepEqual(found(design, page), [
    ['text', 'font', 'Montserrat', 'Inter'],
    ['text', 'weight', 500, 400],
    ['text', 'size', 20, 16],
    ['text', 'colour', '#1a3f9e', '#111111'],
  ]);
});

test('non-breaking spaces, letter case, quotes and a variable font name do not count', () => {
  const design = frameOf(label('«Все» о нас', [20, 0, 100, 24], { fontFamily: 'Inter VF', fontWeight: 9, fontStyle: 'Regular' }));
  const page = pageOf([seen('"ВСЕ" о\u00a0нас', [20, 0, 100])]);
  assert.deepEqual(found(design, page), []);
});

test('one wrong gap is one line, the texts below it are not reported', () => {
  const design = frameOf(label('One', [20, 0, 100, 24]), label('Two', [20, 40, 100, 24]), label('Three', [20, 80, 100, 24]));
  const page = pageOf([seen('One', [20, 0, 100]), seen('Two', [20, 48, 100]), seen('Three', [20, 88, 100])]);
  assert.deepEqual(found(design, page), [['gap', 'gap', 26, 34]]);
});

test('a text box trimmed to capitals gives the same gaps as an untrimmed one', () => {
  const trimmed = (text, y) => label(text, [20, y + 8, 100, 14], { leadingTrim: 'CAP_HEIGHT' });
  const page = pageOf([seen('One', [20, 0, 100]), seen('Two', [20, 40, 100])]);
  assert.deepEqual(found(frameOf(trimmed('One', 0), trimmed('Two', 40)), page), []);
});

test('chips that drift apart in a row are reported by their gap', () => {
  const design = frameOf(label('16', [20, 0, 40, 24]), label('25', [70, 0, 40, 24]), label('40', [120, 0, 40, 24]));
  const page = pageOf([seen('16', [20, 0, 40]), seen('25', [74, 0, 40]), seen('40', [128, 0, 40])]);
  assert.deepEqual(found(design, page), [['row', 'gap', 10, 14], ['row', 'gap', 10, 14]]);
});

test('a repeated text is matched by its place, not by its order', () => {
  const design = frameOf(label('Left', [20, 0, 40, 24]), label('Add', [20, 40, 40, 24]), label('Right', [220, 0, 40, 24]), label('Add', [220, 40, 40, 24], { fontWeight: 500 }));
  const page = pageOf([seen('Right', [220, 0, 40]), seen('Add', [220, 40, 40], { weight: 500 }), seen('Add', [20, 40, 40]), seen('Left', [20, 0, 40])]);
  assert.deepEqual(found(design, page), []);
});

test('a button with its size, radius, background and off-centre text', () => {
  const design = frameOf(layer('FRAME', [20, 0, 120, 40], { fills: solid('#ff0000'), cornerRadius: 20, children: [label('Buy', [60, 8, 40, 24])] }));
  const box = { x: 20, y: 0, w: 100, h: 40, radius: 8, fill: { r: 0, g: 0, b: 255, a: 1 }, border: null, shadow: false, selector: '.button' };
  const page = pageOf([seen('Buy', [60, 11, 40])], [box]);
  assert.deepEqual(found(design, page), [
    ['box', 'text below the middle by', 1, 4],
    ['box', 'width', 120, 100],
    ['box', 'radius', 20, 8],
    ['box', 'background', '#ff0000', '#0000ff'],
  ]);
});

test('a background lost on the page is reported, a white one on a white page is not', () => {
  const card = (fill) => frameOf(layer('FRAME', [0, 0, 400, 100], { fills: solid('#ff0000') }), layer('FRAME', [20, 0, 120, 40], { fills: solid(fill), children: [label('Buy', [60, 8, 40, 24])] }));
  const page = () => pageOf([seen('Buy', [60, 8, 40])]);
  assert.deepEqual(found(card('#0000ff'), page()), [['box', 'background or border', '#0000ff', 'none']]);
  assert.deepEqual(found(card('#ffffff'), page()), []);
});

test('a layer hidden, transparent or painted like its background is not compared', () => {
  const design = frameOf(
    label('Hidden', [20, 0, 100, 24], {}, { visible: false }),
    layer('FRAME', [0, 40, 400, 24], { opacity: 0, children: [label('Clear', [20, 40, 100, 24])] }),
    layer('FRAME', [0, 80, 400, 60], { fills: solid('#ffffff'), children: [label('Plain', [20, 90, 100, 24])] }),
  );
  assert.deepEqual(design.texts.map(({ text }) => text), ['Plain']);
  assert.deepEqual(design.boxes, []);
});

test('missing, extra and replaced texts are listed', () => {
  const design = frameOf(label('Price', [20, 0, 100, 24]), label('from 100', [20, 40, 100, 24]), label('Only in the frame', [20, 400, 100, 24]));
  const page = pageOf([seen('Price', [20, 0, 100]), seen('from 999', [20, 40, 100]), seen('Only on the page', [200, 700, 100])]);
  const text = report(compare(design, page));
  assert.match(text, /matched 2 of 3 texts/);
  assert.match(text, /In the frame, not on the page:\n«Only in the frame»/);
  assert.match(text, /On the page, not in the frame:\n«Only on the page»/);
  assert.match(text, /«from 100» → «from 999»/);
});

test('equal differences are one line, different values each name their text', () => {
  const design = frameOf(label('One', [20, 0, 100, 24]), label('Two', [20, 40, 100, 24]), label('Six', [20, 100, 100, 24]));
  const same = report(compare(design, pageOf([seen('One', [20, 0, 100], { size: 16 }), seen('Two', [20, 40, 100], { size: 16 })])));
  assert.match(same, /- \.text ×2: size 20 → 16 \(«One», «Two»\)/);
  const different = report(compare(design, pageOf([seen('One', [20, 0, 100]), seen('Two', [20, 50, 100]), seen('Six', [20, 115, 100])])));
  assert.match(different, /- \.text ↓ \.text ×2: gap 26 → 36 \(«One» ↓ «Two»\), 46 → 51 \(«Two» ↓ «Six»\)/);
});

test('one text with two styles is compared part by part', () => {
  const design = frameOf(label('from 100', [20, 0, 100, 24], {}, { characterStyleOverrides: [0, 0, 0, 0, 0, 1, 1, 1], styleOverrideTable: { 1: { fontWeight: 700 } } }));
  const text = seen('from 100', [20, 0, 100]);
  text.runs = [{ ...text.runs[0], text: 'from ' }, { ...text.runs[0], text: '100' }];
  assert.deepEqual(found(design, pageOf([text])), [['text', 'weight', 700, 400]]);
});
