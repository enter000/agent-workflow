#!/usr/bin/env node
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, realpathSync, statSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const USAGE = `design-diff.mjs <figma link with node-id> (--url <address> | --tab <part of an open tab's address>) [options]
  --root <css>     the element the frame shows, when the frame is a block and not a page
  --width <px>     window width for --url, the frame's width by default
  --port <n>       Chrome remote debugging port; by default CHROME_DEVTOOLS_PORT, else 9222 or 9333, whichever answers
  --fresh          read the frame from Figma again instead of the saved copy
The Figma token comes from FIGMA_TOKEN or the macOS keychain item "figma-token".`;

const GAP_TOLERANCE = 2;
const SIZE_TOLERANCE = 1.5;
const SAME_PLACE = { x: 8, y: 12 };
const DEFAULT_PORTS = [9222, 9333];
const VALUES_PER_LINE = 6;
const ALIKE_LENGTH_RATIO = 2.5;
const SAME_BOX_AREA_RATIO = 3;
const CONTROL_HEIGHT = 80;
const PHONE_WIDTH = 768;

const STYLE_WEIGHTS = {
  thin: 100, extralight: 200, ultralight: 200, light: 300, regular: 400, normal: 400, book: 400,
  medium: 500, semibold: 600, demibold: 600, bold: 700, extrabold: 800, heavy: 800, black: 900,
};

export function textKey(text) {
  return text
    .toLowerCase()
    .replace(/[\s\u00a0\u200b\u00ad]+/g, '')
    .replace(/[«»„“”]/g, '"')
    .replace(/[‐‑–—−]/g, '-')
    .replace(/ё/g, 'е')
    .replace(/×/g, 'x');
}

const familyKey = (family) => family.toLowerCase().replace(/["']/g, '').replace(/\b(vf|variable|var)\b/g, '').replace(/[\s_-]+/g, '');

function figmaWeight(style) {
  if (style.fontWeight >= 100) return style.fontWeight;
  return STYLE_WEIGHTS[(style.fontStyle ?? '').toLowerCase().replace(/italic|[\s-]/g, '')] ?? null;
}

function over(top, bottom) {
  return { r: top.r * top.a + bottom.r * (1 - top.a), g: top.g * top.a + bottom.g * (1 - top.a), b: top.b * top.a + bottom.b * (1 - top.a), a: 1 };
}

const WHITE = { r: 255, g: 255, b: 255, a: 1 };
const hex = (color) => `#${[color.r, color.g, color.b].map((v) => Math.round(v).toString(16).padStart(2, '0')).join('')}`;
const sameColor = (a, b) => Math.max(Math.abs(a.r - b.r), Math.abs(a.g - b.g), Math.abs(a.b - b.b)) <= 4;

function solidPaint(paints, opacity) {
  const visible = (paints ?? []).filter((paint) => paint.visible !== false && (paint.opacity ?? 1) > 0);
  if (!visible.length) return null;
  const top = visible.at(-1);
  if (top.type !== 'SOLID') return { picture: true };
  return { r: top.color.r * 255, g: top.color.g * 255, b: top.color.b * 255, a: top.color.a * (top.opacity ?? 1) * opacity };
}

const contains = (outer, inner) =>
  outer.x <= inner.x + 1 && outer.y <= inner.y + 1 && outer.x + outer.w >= inner.x + inner.w - 1 && outer.y + outer.h >= inner.y + inner.h - 1;
const area = (box) => box.w * box.h;

function keepVisibleBoxes(boxes) {
  const sorted = [...boxes].sort((a, b) => area(b) - area(a));
  return sorted.filter((box, index) => {
    if (box.border || box.fill?.picture || box.shadow) return true;
    if (!box.fill) return false;
    const behind = sorted.slice(0, index).filter((other) => other.fill && contains(other, box)).at(-1);
    if (behind?.fill.picture) return true;
    return !sameColor(over(box.fill, WHITE), behind ? over(behind.fill, WHITE) : WHITE);
  });
}

export function readFrame(frame) {
  const origin = frame.absoluteBoundingBox;
  const texts = [];
  const boxes = [];
  const place = (box) => ({ x: box.x - origin.x, y: box.y - origin.y, w: box.width, h: box.height });

  function visit(node, opacity, clip) {
    const nodeOpacity = opacity * (node.opacity ?? 1);
    if (node.visible === false || nodeOpacity === 0 || !node.absoluteBoundingBox) return;
    const box = place(node.absoluteBoundingBox);
    const shown = box.x < clip.x + clip.w && box.x + box.w > clip.x && box.y < clip.y + clip.h && box.y + box.h > clip.y;
    if (node.type === 'TEXT') {
      const inside = box.x >= clip.x - 2 && box.x + box.w / 2 <= clip.x + clip.w;
      if (shown && inside && node.characters.trim()) texts.push(readText(node, box, nodeOpacity));
      return;
    }
    if (shown && node !== frame && ['FRAME', 'INSTANCE', 'COMPONENT', 'RECTANGLE', 'ELLIPSE'].includes(node.type)) {
      const fill = solidPaint(node.fills, nodeOpacity);
      const stroke = node.strokeWeight > 0 ? solidPaint(node.strokes, nodeOpacity) : null;
      const shadow = (node.effects ?? []).some((effect) => effect.visible !== false && effect.type === 'DROP_SHADOW');
      if (fill || stroke) {
        const radius = node.type === 'ELLIPSE' ? Math.min(box.w, box.h) / 2 : (node.rectangleCornerRadii?.[0] ?? node.cornerRadius ?? 0);
        boxes.push({ ...box, fill, border: stroke && !stroke.picture ? { color: stroke, width: node.strokeWeight } : null, shadow, radius, name: node.name });
      }
    }
    const inner = node.clipsContent ? intersect(clip, box) : clip;
    for (const child of node.children ?? []) visit(child, nodeOpacity, inner);
  }

  visit(frame, 1, { x: 0, y: 0, w: origin.width, h: origin.height });
  return { width: origin.width, height: origin.height, texts, boxes: keepVisibleBoxes(boxes) };
}

function intersect(a, b) {
  const x = Math.max(a.x, b.x);
  const y = Math.max(a.y, b.y);
  return { x, y, w: Math.max(0, Math.min(a.x + a.w, b.x + b.w) - x), h: Math.max(0, Math.min(a.y + a.h, b.y + b.h) - y) };
}

function readText(node, box, opacity) {
  const runs = [];
  [...node.characters].forEach((char, index) => {
    const id = node.characterStyleOverrides?.[index] ?? 0;
    if (runs.at(-1)?.id === id) runs.at(-1).text += char;
    else runs.push({ id, text: char });
  });
  return {
    ...box,
    text: node.characters.replace(/\s+/g, ' ').trim(),
    trimmed: node.style.leadingTrim === 'CAP_HEIGHT',
    lineHeight: node.style.lineHeightPx,
    runs: runs.filter((run) => run.text.trim()).map((run) => {
      const own = node.styleOverrideTable?.[run.id] ?? {};
      const style = { ...node.style, ...own };
      return {
        text: run.text,
        family: style.fontFamily,
        weight: figmaWeight(style),
        size: style.fontSize,
        letterSpacing: style.letterSpacing ?? 0,
        color: solidPaint(own.fills ?? node.fills, opacity),
      };
    }),
  };
}

function baselines(text, metrics) {
  const { size } = text.runs[0];
  if (text.trimmed) return { first: text.y + metrics.cap * size, last: text.y + text.h };
  const lines = Math.max(1, Math.round(text.h / text.lineHeight));
  const first = text.y + (text.lineHeight - (metrics.ascent + metrics.descent) * size) / 2 + metrics.ascent * size;
  return { first, last: first + (lines - 1) * text.lineHeight };
}

function matchTexts(designTexts, pageTexts) {
  const usedRuns = new Set();
  const pairs = [];
  const open = new Set(designTexts);
  const free = (candidate) => candidate.runIds.every((id) => !usedRuns.has(id));
  const take = (design, page, sameText) => {
    page.runIds.forEach((id) => usedRuns.add(id));
    open.delete(design);
    pairs.push({ design, page, sameText });
  };
  const byKey = Map.groupBy(pageTexts, (candidate) => textKey(candidate.text));
  const candidatesOf = (design) => (byKey.get(textKey(design.text)) ?? []).filter(free);

  const designByKey = Map.groupBy(designTexts, (design) => textKey(design.text));
  for (const [key, designs] of designByKey) {
    const candidates = (byKey.get(key) ?? []).filter(free);
    if (key.length > 1 && designs.length === 1 && candidates.length === 1) take(designs[0], candidates[0], true);
  }

  const expectedPlace = (design) => {
    const nearest = pairs
      .map((pair) => ({ pair, distance: Math.abs(pair.design.y - design.y) * 2 + Math.abs(pair.design.x - design.x) }))
      .sort((a, b) => a.distance - b.distance)[0]?.pair;
    return nearest ? { x: design.x, y: design.y + nearest.page.y - nearest.design.y } : design;
  };
  const sideDistance = (design, page, x) =>
    Math.min(Math.abs(page.x - x), Math.abs(page.x + page.w / 2 - x - design.w / 2), Math.abs(page.x + page.w - x - design.w));

  for (;;) {
    let best = null;
    for (const design of open) {
      const candidates = candidatesOf(design);
      if (!candidates.length) continue;
      const place = expectedPlace(design);
      for (const page of candidates) {
        const distance = sideDistance(design, page, place.x) + Math.abs(page.y - place.y);
        if (!best || distance < best.distance) best = { design, page, distance };
      }
    }
    if (!best) break;
    take(best.design, best.page, true);
  }

  const alike = (design, page) => {
    const lengths = [textKey(design.text).length, textKey(page.text).length];
    return Math.max(...lengths) / Math.min(...lengths) <= ALIKE_LENGTH_RATIO;
  };
  for (const design of [...open]) {
    const place = expectedPlace(design);
    const near = pageTexts
      .filter((page) => free(page) && alike(design, page) && sideDistance(design, page, place.x) <= SAME_PLACE.x && Math.abs(page.y - place.y) <= SAME_PLACE.y)
      .sort((a, b) => Math.abs(a.y - place.y) - Math.abs(b.y - place.y))[0];
    if (near) take(design, near, false);
  }
  const extra = pageTexts.filter((page) => page.whole && page.runIds.every((id) => !usedRuns.has(id)));
  return { pairs, missing: [...open], extra };
}

const round = (value) => Math.round(value * 10) / 10;
const smallestAround = (boxes, inner) => boxes.filter((box) => contains(box, inner)).sort((a, b) => area(a) - area(b))[0];
const inkOf = (text, lines, cap) => ({ x: text.x, w: text.w, y: lines.first - cap, h: lines.last - lines.first + cap });

export function compare(design, page) {
  const differences = [];
  const { pairs, missing, extra } = matchTexts(design.texts, page.texts);
  for (const pair of pairs) {
    const { cap } = pair.page.metrics;
    const lines = baselines(pair.design, pair.page.metrics);
    pair.designInk = inkOf(pair.design, lines, cap * pair.design.runs[0].size);
    pair.pageInk = inkOf(pair.page, pair.page, cap * pair.page.runs[0].size);
  }
  const adder = (kind, element, example) => (what, expected, actual) => differences.push({ kind, element, example, what, expected, actual });

  const comparedBoxes = new Set();
  for (const pair of pairs) {
    const { selector, text } = pair.page;
    compareTextStyle(pair, adder('text', selector, text));
    compareGapAbove(pair, pairs, differences);
    comparePlaceInRow(pair, pairs, differences);
    const designBox = smallestAround(design.boxes, pair.designInk);
    const pageBox = smallestAround(page.boxes, pair.pageInk);
    if (designBox && !pageBox && !isPlainWhite(designBox)) adder('box', selector, text)('background or border', describeBox(designBox), 'none');
    if (!designBox || !pageBox) continue;
    if (Math.max(area(designBox), area(pageBox)) / Math.min(area(designBox), area(pageBox)) > SAME_BOX_AREA_RATIO) continue;
    const add = adder('box', pageBox.selector, text);
    if (Math.max(designBox.h, pageBox.h) <= CONTROL_HEIGHT) compareCentring(pair, designBox, pageBox, add);
    const id = `${design.boxes.indexOf(designBox)}:${page.boxes.indexOf(pageBox)}`;
    if (!comparedBoxes.has(id)) compareBox(designBox, pageBox, add);
    comparedBoxes.add(id);
  }
  return { matched: pairs.length, total: design.texts.length, differences, missing, extra, replaced: pairs.filter((pair) => !pair.sameText) };
}

function compareTextStyle(pair, add) {
  const pageChars = pair.page.runs.flatMap((run) => [...textKey(run.text)].map(() => run));
  const longest = (runs) => [...runs].sort((a, b) => b.text.length - a.text.length)[0];
  let position = 0;
  for (const run of pair.sameText ? pair.design.runs : [longest(pair.design.runs)]) {
    const length = [...textKey(run.text)].length;
    const actual = pair.sameText ? pageChars[position + Math.floor(length / 2)] : longest(pair.page.runs);
    position += length;
    if (!actual || !length) continue;
    if (familyKey(run.family) !== familyKey(actual.family)) add('font', run.family, actual.family);
    if (run.weight && run.weight !== actual.weight) add('weight', run.weight, actual.weight);
    if (Math.abs(run.size - actual.size) > 0.3) add('size', round(run.size), round(actual.size));
    if (Math.abs(run.letterSpacing - actual.letterSpacing) > run.size * 0.01) add('letter spacing', round(run.letterSpacing), round(actual.letterSpacing));
    if (run.color && !run.color.picture) {
      const expected = over(run.color, WHITE);
      const seen = over(actual.color, WHITE);
      if (!sameColor(expected, seen)) add('colour', hex(expected), hex(seen));
    }
  }
  if (!pair.sameText) return;
  const designLines = Math.round((pair.designInk.h - pair.design.runs[0].size * pair.page.metrics.cap) / pair.design.lineHeight) + 1;
  if (designLines !== pair.page.lines) add('lines', designLines, pair.page.lines);
  else if (designLines > 1) {
    const pitch = (pair.page.last - pair.page.first) / (designLines - 1);
    if (Math.abs(pitch - pair.design.lineHeight) > 0.6) add('line height', round(pair.design.lineHeight), round(pitch));
  }
}

const isPlainWhite = (box) => !box.border && box.fill && !box.fill.picture && sameColor(over(box.fill, WHITE), WHITE);
const describeBox = (box) => [box.fill && !box.fill.picture && hex(over(box.fill, WHITE)), box.border && `border ${hex(over(box.border.color, WHITE))}`].filter(Boolean).join(', ') || 'picture';

function compareBox(expected, actual, add) {
  if (Math.abs(expected.w - actual.w) > SIZE_TOLERANCE) add('width', round(expected.w), round(actual.w));
  if (Math.abs(expected.h - actual.h) > SIZE_TOLERANCE) add('height', round(expected.h), round(actual.h));
  const radiusOf = (box) => round(Math.min(box.radius, box.w / 2, box.h / 2));
  if (Math.abs(radiusOf(expected) - radiusOf(actual)) > 1) add('radius', radiusOf(expected), radiusOf(actual));
  if (expected.fill?.picture || actual.fill?.picture) return;
  const fillOf = (box) => (box.fill ? over(box.fill, WHITE) : WHITE);
  if (!sameColor(fillOf(expected), fillOf(actual))) add('background', hex(fillOf(expected)), hex(fillOf(actual)));
  const borderOf = (box) => (box.border ? `${round(box.border.width)}px ${hex(over(box.border.color, WHITE))}` : 'none');
  const bothBordered = expected.border && actual.border;
  const sameBorder = bothBordered
    ? sameColor(over(expected.border.color, WHITE), over(actual.border.color, WHITE)) && Math.abs(expected.border.width - actual.border.width) < 0.6
    : !expected.border && !actual.border;
  if (!sameBorder) add('border', borderOf(expected), borderOf(actual));
}

function compareCentring(pair, designBox, pageBox, add) {
  const belowMiddle = (ink, box) => ink.y + ink.h / 2 - box.y - box.h / 2;
  const expected = belowMiddle(pair.designInk, designBox);
  const actual = belowMiddle(pair.pageInk, pageBox);
  if (Math.abs(expected - actual) > 1) add('text below the middle by', round(expected), round(actual));
}

const bottom = (ink) => ink.y + ink.h;
const right = (ink) => ink.x + ink.w;

function nearestAbove(pair, pairs, side) {
  const ink = pair[side];
  return pairs
    .filter((other) => other !== pair && bottom(other[side]) <= ink.y + 1 && other[side].x < right(ink) && right(other[side]) > ink.x)
    .sort((a, b) => bottom(b[side]) - bottom(a[side]))[0];
}

function compareGapAbove(pair, pairs, differences) {
  const above = nearestAbove(pair, pairs, 'designInk');
  if (!above || above !== nearestAbove(pair, pairs, 'pageInk')) return;
  const expected = pair.designInk.y - bottom(above.designInk);
  const actual = pair.pageInk.y - bottom(above.pageInk);
  if (Math.abs(expected - actual) <= GAP_TOLERANCE) return;
  differences.push({ kind: 'gap', element: `${above.page.selector} ↓ ${pair.page.selector}`, example: `${above.page.text.slice(0, 20)}» ↓ «${pair.page.text.slice(0, 20)}`, what: 'gap', expected: round(expected), actual: round(actual) });
}

function leftNeighbour(pair, pairs, side) {
  const ink = pair[side];
  return pairs
    .filter((other) => other !== pair && right(other[side]) <= ink.x + 1 && other[side].y < bottom(ink) && bottom(other[side]) > ink.y)
    .sort((a, b) => right(b[side]) - right(a[side]))[0];
}

function comparePlaceInRow(pair, pairs, differences) {
  const { designInk, pageInk } = pair;
  const shifts = [pageInk.x - designInk.x, pageInk.x + pageInk.w / 2 - designInk.x - designInk.w / 2, right(pageInk) - right(designInk)];
  const shift = shifts.reduce((a, b) => (Math.abs(b) < Math.abs(a) ? b : a));
  if (Math.abs(shift) <= GAP_TOLERANCE) return;
  const element = pair.page.selector;
  const left = leftNeighbour(pair, pairs, 'designInk');
  if (left && left === leftNeighbour(pair, pairs, 'pageInk')) {
    const expected = designInk.x - right(left.designInk);
    const actual = pageInk.x - right(left.pageInk);
    if (Math.abs(expected - actual) > GAP_TOLERANCE) {
      differences.push({ kind: 'row', element: `${left.page.selector} → ${element}`, example: `${left.page.text.slice(0, 20)}» → «${pair.page.text.slice(0, 20)}`, what: 'gap', expected: round(expected), actual: round(actual) });
    }
    return;
  }
  differences.push({ kind: 'row', element, example: pair.page.text, what: 'from the left edge', expected: round(designInk.x), actual: round(pageInk.x) });
}

const mostCommon = (items, keyOf) => [...Map.groupBy(items, keyOf).values()].sort((a, b) => b.length - a.length);

function elementLine(element, items) {
  const byWhat = mostCommon(items, (item) => item.what);
  const quote = (item) => `«${item.example.slice(0, 50)}»`;
  const oneValue = byWhat.every((same) => new Set(same.map((item) => `${item.expected} → ${item.actual}`)).size === 1);
  const values = byWhat.map((same) => {
    const variants = mostCommon(same, (item) => `${item.expected} → ${item.actual}`);
    const shown = variants.slice(0, VALUES_PER_LINE).map((variant) => {
      const value = `${variant[0].expected} → ${variant[0].actual}`;
      return oneValue ? value : `${value}${variant.length > 1 ? ` ×${variant.length}` : ''} (${quote(variant[0])})`;
    });
    return `${same[0].what} ${shown.join(', ')}${variants.length > VALUES_PER_LINE ? `, +${variants.length - VALUES_PER_LINE} more` : ''}`;
  });
  const count = byWhat[0].length;
  const examples = oneValue ? ` (${[...new Set(items.map(quote))].slice(0, 2).join(', ')})` : '';
  return `- ${element}${count > 1 ? ` ×${count}` : ''}: ${values.join('; ')}${examples}`;
}

export function report(result) {
  const lines = [`matched ${result.matched} of ${result.total} texts of the frame`];
  const titles = { text: 'Text', box: 'Boxes', gap: 'Gaps down, from the baseline to the next capital top', row: 'Gaps and places in a row' };
  for (const [kind, title] of Object.entries(titles)) {
    const elements = mostCommon(result.differences.filter((item) => item.kind === kind), (item) => item.element);
    if (elements.length) lines.push('', `${title}, frame → page:`, ...elements.map((items) => elementLine(items[0].element, items)));
  }
  const list = (title, texts) => {
    const counts = mostCommon(texts, (item) => item.text);
    if (counts.length) lines.push('', title, counts.map((items) => `«${items[0].text.slice(0, 60)}»${items.length > 1 ? ` ×${items.length}` : ''}`).join(', '));
  };
  list('In the frame, not on the page:', result.missing);
  list('On the page, not in the frame:', result.extra);
  const replaced = mostCommon(result.replaced, (pair) => `«${pair.design.text.slice(0, 50)}» → «${pair.page.text.slice(0, 50)}»`);
  if (replaced.length) lines.push('', 'Other text in the same place, frame → page:', ...replaced.map((pairs) => `- «${pairs[0].design.text.slice(0, 50)}» → «${pairs[0].page.text.slice(0, 50)}»${pairs.length > 1 ? ` ×${pairs.length}` : ''}`));
  return lines.join('\n');
}

function collectPage(rootSelector) {
  const root = rootSelector ? document.querySelector(rootSelector) : document.documentElement;
  if (!root) return { error: `no element ${rootSelector}` };
  const start = rootSelector ? root.getBoundingClientRect() : { left: -window.scrollX, top: -window.scrollY };
  const place = (rect) => ({ x: rect.left - start.left, y: rect.top - start.top, w: rect.width, h: rect.height });
  const canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = (value) => {
    canvas.clearRect(0, 0, 1, 1);
    canvas.fillStyle = '#000';
    canvas.fillStyle = value;
    canvas.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = canvas.getImageData(0, 0, 1, 1).data;
    return { r, g, b, a: a / 255 };
  };
  const selectorOf = (element) => {
    const name = (node) => (node.classList?.length ? `.${node.classList[0]}` : node.localName);
    return element.classList.length || !element.parentElement ? name(element) : `${name(element.parentElement)} > ${name(element)}`;
  };
  const opacityOf = (element) => {
    let opacity = 1;
    for (let node = element; node; node = node.parentElement) opacity *= Number(getComputedStyle(node).opacity);
    return opacity;
  };
  const clippedAway = (element, rect) => {
    for (let node = element; node && node !== document.documentElement; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.overflowX === 'visible' && style.overflowY === 'visible' && style.clipPath === 'none') continue;
      const clip = node.getBoundingClientRect();
      if (clip.width <= 1 || clip.height <= 1 || rect.left >= clip.right - 1 || rect.right <= clip.left + 1) return true;
      if (style.overflowY !== 'visible' && node !== document.body && (rect.top >= clip.bottom - 1 || rect.bottom <= clip.top + 1)) return true;
    }
    return false;
  };
  const visible = (element, rect) => rect.width > 0 && rect.height > 0 && element.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && !clippedAway(element, rect);
  const metricsCache = new Map();
  const metricsOf = (style) => {
    const font = `${style.fontStyle} ${style.fontWeight} 100px ${style.fontFamily}`;
    if (!metricsCache.has(font)) {
      canvas.font = font;
      const measured = canvas.measureText('H');
      metricsCache.set(font, { cap: measured.actualBoundingBoxAscent / 100, ascent: measured.fontBoundingBoxAscent / 100, descent: measured.fontBoundingBoxDescent / 100 });
    }
    return metricsCache.get(font);
  };
  const loadedFonts = new Map();
  const isLoaded = (family, weight) => {
    const id = `${weight} ${family}`;
    if (!loadedFonts.has(id)) {
      const widthIn = (families) => {
        canvas.font = `${weight} 100px ${families}`;
        return canvas.measureText('mmWWliI0Жщ').width;
      };
      loadedFonts.set(id, ['monospace', 'serif'].some((fallback) => widthIn(`"${family}", ${fallback}`) !== widthIn(fallback)));
    }
    return loadedFonts.get(id);
  };
  const usedFamily = (style) => {
    const family = style.fontFamily.split(',')[0].replace(/["']/g, '').trim();
    return isLoaded(family, style.fontWeight) ? family : `${family} (not loaded)`;
  };
  const transformed = (text, style) => (style.textTransform === 'uppercase' ? text.toUpperCase() : style.textTransform === 'lowercase' ? text.toLowerCase() : text);
  const runStyle = (style, element, color) => {
    const own = rgba(color ?? style.color);
    return {
      family: usedFamily(style),
      weight: Number(style.fontWeight),
      size: parseFloat(style.fontSize),
      letterSpacing: parseFloat(style.letterSpacing) || 0,
      color: { ...own, a: own.a * opacityOf(element) },
    };
  };

  const runs = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const element = node.parentElement;
    if (!node.data.trim() || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(element.tagName)) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rects = [...range.getClientRects()].filter((rect) => rect.width > 0.5);
    if (!rects.length || !visible(element, range.getBoundingClientRect())) continue;
    const style = getComputedStyle(element);
    const metrics = metricsOf(style);
    const size = parseFloat(style.fontSize);
    runs.push({ element, metrics, text: transformed(node.data, style), lines: rects.map((rect) => ({ ...place(rect), baseline: rect.top - start.top + metrics.ascent * size })), ...runStyle(style, element) });
  }
  for (const field of root.querySelectorAll('input, textarea')) {
    const text = field.value || field.placeholder;
    const rect = field.getBoundingClientRect();
    if (!text || ['checkbox', 'radio', 'hidden', 'range', 'file'].includes(field.type) || !visible(field, rect)) continue;
    const style = getComputedStyle(field);
    const metrics = metricsOf(style);
    const size = parseFloat(style.fontSize);
    canvas.font = `${style.fontWeight} ${size}px ${style.fontFamily}`;
    const left = rect.left + parseFloat(style.paddingLeft) + parseFloat(style.borderLeftWidth);
    const middle = rect.top - start.top + rect.height / 2;
    const height = (metrics.ascent + metrics.descent) * size;
    const line = { x: left - start.left, y: middle - height / 2, w: Math.min(canvas.measureText(text).width, rect.width), h: height, baseline: middle - height / 2 + metrics.ascent * size };
    runs.push({ element: field, metrics, text, lines: [line], ...runStyle(style, field, field.value ? null : getComputedStyle(field, '::placeholder').color) });
  }

  const unit = (ids, element, whole) => {
    const parts = ids.map((id) => runs[id]);
    const lines = parts.flatMap((run) => run.lines);
    const left = Math.min(...lines.map((line) => line.x));
    const top = Math.min(...lines.map((line) => line.y));
    const levels = [...new Set(lines.map((line) => Math.round(line.baseline / 3)))].sort((a, b) => a - b).filter((level, index, all) => index === 0 || level - all[index - 1] > 1);
    return {
      runIds: ids, whole, text: parts.map((run) => run.text).join(' ').replace(/\s+/g, ' ').trim(), selector: selectorOf(element), metrics: parts[0].metrics,
      x: left, y: top, w: Math.max(...lines.map((line) => line.x + line.w)) - left, h: Math.max(...lines.map((line) => line.y + line.h)) - top,
      first: Math.min(...lines.map((line) => line.baseline)), last: Math.max(...lines.map((line) => line.baseline)), lines: levels.length,
      runs: parts.map(({ text, family, weight, size, letterSpacing, color }) => ({ text, family, weight, size, letterSpacing, color })),
    };
  };
  const texts = [];
  const seen = new Set();
  const addUnit = (ids, element, whole) => {
    const id = ids.join();
    if (seen.has(id)) return;
    seen.add(id);
    texts.push(unit(ids, element, whole));
  };
  runs.forEach((run, id) => addUnit([id], run.element, true));
  const inside = new Map();
  runs.forEach((run, id) => {
    let node = run.element;
    for (let level = 0; level < 5 && node && node !== root; level += 1, node = node.parentElement) inside.set(node, [...(inside.get(node) ?? []), id]);
  });
  for (const [element, ids] of inside) if (ids.length > 1 && ids.length <= 12) addUnit(ids, element, false);

  const boxes = [];
  for (const element of root.querySelectorAll('*')) {
    if (element.closest('svg') && element.localName !== 'svg') continue;
    const rect = element.getBoundingClientRect();
    if (rect.width < 4 || rect.height < 4 || !visible(element, rect)) continue;
    for (const pseudo of [null, '::before', '::after']) {
      const style = getComputedStyle(element, pseudo);
      if (pseudo && (style.content === 'none' || style.position !== 'absolute')) continue;
      const box = place(rect);
      if (pseudo) {
        const [top, right, bottom, left] = [style.top, style.right, style.bottom, style.left].map(parseFloat);
        if ([top, right, bottom, left].some(Number.isNaN)) continue;
        Object.assign(box, { x: box.x + left, y: box.y + top, w: box.w - left - right, h: box.h - top - bottom });
      }
      const opacity = opacityOf(element) * (pseudo ? Number(style.opacity) : 1);
      const background = rgba(style.backgroundColor);
      const fill = style.backgroundImage !== 'none' || element.localName === 'img' ? { picture: true } : background.a * opacity > 0.01 ? { ...background, a: background.a * opacity } : null;
      const borderWidth = Math.max(parseFloat(style.borderTopWidth) || 0, parseFloat(style.borderBottomWidth) || 0);
      const borderColor = rgba(style.borderBottomColor);
      const fullBorder = parseFloat(style.borderTopWidth) > 0 && parseFloat(style.borderLeftWidth) > 0 && borderColor.a > 0;
      const shadow = style.boxShadow !== 'none';
      if (!fill && !fullBorder && !shadow) continue;
      const percent = style.borderTopLeftRadius.endsWith('%');
      const radius = percent ? (parseFloat(style.borderTopLeftRadius) / 100) * Math.min(box.w, box.h) : parseFloat(style.borderTopLeftRadius) || 0;
      boxes.push({ ...box, fill, shadow, radius, border: fullBorder ? { color: { ...borderColor, a: borderColor.a * opacity }, width: borderWidth } : null, selector: selectorOf(element) + (pseudo ?? '') });
    }
  }
  return { width: innerWidth, address: location.href, texts, boxes };
}

function figmaToken() {
  if (process.env.FIGMA_TOKEN) return process.env.FIGMA_TOKEN;
  return execFileSync('security', ['find-generic-password', '-s', 'figma-token', '-w'], { encoding: 'utf8' }).trim();
}

async function loadFrame(link, fresh) {
  const address = new URL(link);
  const parts = address.pathname.split('/');
  const key = parts.includes('branch') ? parts[parts.indexOf('branch') + 1] : parts[2];
  const node = address.searchParams.get('node-id')?.replaceAll('-', ':');
  if (!key || !node) throw new Error('the Figma link needs a file and a node-id');
  const folder = join(homedir(), '.cache', 'design-diff');
  const file = join(folder, `${key}-${node.replaceAll(':', '-')}.json`);
  if (fresh || !existsSync(file)) {
    const response = await fetch(`https://api.figma.com/v1/files/${key}/nodes?ids=${encodeURIComponent(node)}`, { headers: { 'X-Figma-Token': figmaToken() } });
    if (!response.ok) throw new Error(`Figma answered ${response.status}: ${(await response.text()).slice(0, 200)}`);
    mkdirSync(folder, { recursive: true });
    writeFileSync(file, await response.text());
  }
  const frame = JSON.parse(readFileSync(file, 'utf8')).nodes[node]?.document;
  if (!frame) throw new Error(`no layer ${node} in the file`);
  return { frame, readAt: statSync(file).mtime.toISOString().slice(0, 16).replace('T', ' ') };
}

function connect(address) {
  const socket = new WebSocket(address);
  const waiting = new Map();
  let lastId = 0;
  socket.addEventListener('message', ({ data }) => {
    const message = JSON.parse(data);
    waiting.get(message.id)?.(message);
    waiting.delete(message.id);
  });
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      lastId += 1;
      waiting.set(lastId, ({ result, error }) => (error ? reject(new Error(`${method}: ${error.message}`)) : resolve(result)));
      socket.send(JSON.stringify({ id: lastId, method, params }));
    });
  return new Promise((resolve, reject) => {
    socket.addEventListener('open', () => resolve({ send, close: () => socket.close() }));
    socket.addEventListener('error', () => reject(new Error(`no connection to ${address}`)));
  });
}

async function evaluate(tab, expression) {
  const { result, exceptionDetails } = await tab.send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
  return result.value;
}

async function settle(scrollThrough) {
  const pause = (ms) => new Promise((done) => setTimeout(done, ms));
  if (document.readyState !== 'complete') await new Promise((done) => addEventListener('load', done, { once: true }));
  if (scrollThrough) {
    for (let top = 0; top < document.documentElement.scrollHeight; top += innerHeight / 2) {
      scrollTo({ top, behavior: 'instant' });
      await pause(100);
    }
    scrollTo({ top: 0, behavior: 'instant' });
  }
  await document.fonts.ready;
  await pause(500);
}

async function findBrowser(port) {
  const ports = port ? [port] : DEFAULT_PORTS;
  for (const candidate of ports) {
    const browser = `http://127.0.0.1:${candidate}/json`;
    if (await fetch(`${browser}/version`).then((answer) => answer.ok, () => false)) return browser;
  }
  throw new Error(`no Chrome with remote debugging on port ${ports.join(' or ')}`);
}

async function measure({ url, tab: part, root, port, width }) {
  const browser = await findBrowser(port);
  const target = url
    ? await (await fetch(`${browser}/new?about:blank`, { method: 'PUT' })).json()
    : (await (await fetch(browser)).json()).find((item) => item.type === 'page' && item.url.includes(part));
  if (!target) throw new Error(`no open tab with "${part}" in its address`);
  const tab = await connect(target.webSocketDebuggerUrl);
  try {
    if (url) {
      await tab.send('Emulation.setDeviceMetricsOverride', { width, height: width < PHONE_WIDTH ? 812 : 900, deviceScaleFactor: 1, mobile: width < PHONE_WIDTH });
      await tab.send('Emulation.setScrollbarsHidden', { hidden: true });
      const { errorText } = await tab.send('Page.navigate', { url });
      if (errorText) throw new Error(`${url}: ${errorText}`);
      await new Promise((done) => setTimeout(done, 300));
    }
    await evaluate(tab, `(${settle})(${Boolean(url)})`);
    const page = await evaluate(tab, `(${collectPage})(${JSON.stringify(root ?? null)})`);
    if (page.error) throw new Error(page.error);
    return { ...page, boxes: keepVisibleBoxes(page.boxes) };
  } finally {
    tab.close();
    if (url) await fetch(`${browser}/close/${target.id}`);
  }
}

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: { url: { type: 'string' }, tab: { type: 'string' }, root: { type: 'string' }, width: { type: 'string' }, port: { type: 'string' }, fresh: { type: 'boolean' } },
  });
  if (positionals.length !== 1 || Boolean(values.url) === Boolean(values.tab)) throw new Error(USAGE);
  const { frame, readAt } = await loadFrame(positionals[0], values.fresh);
  const design = readFrame(frame);
  const width = Number(values.width ?? Math.round(design.width));
  const page = await measure({ ...values, port: values.port ?? process.env.CHROME_DEVTOOLS_PORT, width });
  console.log(`frame «${frame.name}» ${round(design.width)}×${round(design.height)}, read ${readAt} UTC; page ${page.address} at ${page.width}px`);
  if (!values.root && Math.abs(page.width - design.width) > 1) console.log(`WARNING: the window is ${page.width}px, the frame ${round(design.width)}px: widths and sides do not compare`);
  console.log(report(compare(design, page)));
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
