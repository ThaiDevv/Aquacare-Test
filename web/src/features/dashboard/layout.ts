import type { WidgetCard } from '../../api/generated';
import { channels } from '../pond/telemetry';

// Object spread preserves this key through moves, resizing and undo.
// JSON skips symbols, so neither the API nor offline drafts receive a synthetic id.
const viewKey = Symbol('dashboardCard');
export type Card = WidgetCard & { [viewKey]: string };
// WidgetCard persists widgetType as a string. A position, including (0,0),
// never identifies a pin. Keep the sensor targetCode and UUID unchanged.
const pinnedType = 'PINNED_SENSOR';
export const featured = (c: Card) => c.widgetType === pinnedType;
export const isSensor = (c: Card) => c.widgetType === 'SENSOR' || featured(c);
export const labels: Record<string, string> = {
  PH: 'Độ pH', TEMP: 'Nhiệt độ', TDS: 'TDS', LEVEL: 'Mực nước',
  CONNECTION: 'Kết nối', PUMP: 'Máy bơm', AERATOR: 'Sục khí',
};
export const code = (card: Card) => card.targetCode || card.widgetType;
export const title = (card: Card) => labels[code(card)] ?? code(card);

export const keyOf = (c: Card) => c[viewKey];
export const sizes = [
  { label: 'Nhỏ', w: 1, h: 1 },
  { label: 'Rộng', w: 2, h: 1 },
  { label: 'Lớn', w: 2, h: 2 },
];
const order = (a: Card, b: Card) => a.y - b.y || a.x - b.x;
const fits = (c: Card, placed: Card[]) => placed.every(p =>
  c.x >= p.x + p.w || p.x >= c.x + c.w || c.y >= p.y + p.h || p.y >= c.y + c.h);

function vacant(card: Card, placed: Card[], columns: number, start = 0) {
  const slot = { ...card, w: Math.min(card.w,columns) };
  for (let pos = start; ; pos++) {
    slot.x = pos % columns;
    slot.y = Math.floor(pos / columns);
    if (slot.x + slot.w <= columns && fits(slot, placed)) return slot;
  }
}

// Compact only on explicit actions or when projecting a wider layout onto a phone.
export function pack(cards: Card[], columns = 4) {
  const result: Card[] = [];
  const anchor = cards.find(featured);
  if (anchor) result.push({ ...anchor, x:0, y:0, w:2, h:3 });
  for (const card of cards) {
    if (card !== anchor) result.push(vacant(card, result, columns));
  }
  return result.sort(order);
}

export const defaults = pack([...channels, 'CONNECTION', 'PUMP', 'AERATOR'].map(key => ({
  widgetType: key === 'CONNECTION' ? key : ['PUMP','AERATOR'].includes(key) ? 'RELAY' : 'SENSOR',
  [viewKey]: 'default:' + key, targetCode: key, x: 0, y: 0, w: key === 'CONNECTION' ? 2 : 1, h: 1,
})));

export function display(cards: WidgetCard[]): Card[] {
  if (!cards.length) return defaults;
  // Assign once per loaded layout, before sorting. Never derive keys from live grid positions.
  return cards.map((card, index) => ({
    ...card, [viewKey]: card.id ? 'id:' + card.id : 'local:' + index,
  })).sort(order);
}

export function extent(cards: Card[]) {
  return Math.max(...cards.map(c => c.x + c.w));
}

// A mobile drop already has exact coordinates, including intentional gaps.
// Do not repack it on render, on save or after reloading.
export function projectGrid(cards: Card[], columns: number) {
  const width = extent(cards);
  if (width <= columns) return cards;
  return pack(cards.map(c => ({
    ...c, w: width <= 4 ? Math.min(columns, c.w) : Math.max(1, Math.round(c.w * columns / width)),
  })), columns);
}

// Keep unrelated tiles in place. Try the vacated cells before finding the next opening.
export function place(cards: Card[], key: string, x: number, y: number, columns: number) {
  const old = cards.find(c => keyOf(c) === key)!;
  const next = { ...old, x: Math.max(0, Math.min(x, columns-old.w)), y: Math.max(0,y) };
  if (old.x === next.x && old.y === next.y) return cards;
  return relocate(cards, old, next, columns);
}

export function stretch(cards: Card[], old: Card, w: number, h: number, columns: number) {
  const next = { ...old, w: Math.max(1, Math.min(w, columns - old.x)), h: Math.max(1, h) };
  if (next.w === old.w && next.h === old.h) return cards;
  return relocate(cards, old, next, columns);
}

function relocate(cards: Card[], old: Card, next: Card, columns: number) {
  const rest = cards.filter(c => keyOf(c) !== keyOf(old));
  if (featured(old) || rest.some(c => featured(c) && !fits(c,[next]))) return cards;
  const fixed = [next, ...rest.filter(c => fits(c,[next]))];
  for (const c of rest.filter(c => !fits(c,[next]))) {
    const swap = { ...c, x: old.x, y: old.y };
    fixed.push(swap.x+c.w <= columns && fits(swap,fixed) ? swap : vacant(c,fixed,columns));
  }
  return fixed.sort(order);
}

export function resize(cards: Card[], key: string, size: number, columns: number) {
  const {w,h} = sizes[size];
  const selected = cards.find(c => keyOf(c) === key);
  if (!selected) return cards;
  // Shrinking one card must not compact the rest of a saved, sparse layout.
  if (!featured(selected) && w <= selected.w && h <= selected.h) {
    return stretch(cards,selected,w,h,columns);
  }
  const normal = featured(selected) ? unpin(cards) : cards;
  return pack(normal.map(c => keyOf(c) === key ? { ...c, w, h } : c),columns);
}

function unpin(cards: Card[]) {
  return cards.map(c => isSensor(c) ? {...c,widgetType:'SENSOR',w:1,h:1} : c);
}

export function pin(cards: Card[], selected: Card, columns: number) {
  if (!isSensor(selected)) return cards;
  if (featured(selected)) return pack(unpin(cards),columns);
  const sides = cards.filter(c => isSensor(c) && keyOf(c) !== keyOf(selected));
  return pack([{ ...selected, widgetType:pinnedType, w:2, h:3 },
    ...sides.map(c => ({ ...c,widgetType:'SENSOR',w:2,h:1 })),
    ...cards.filter(c => !isSensor(c))],columns);
}

export function hasSpotlight(cards: Card[], columns: number) {
  return cards.length >= 4 && featured(cards[0]) && cards.slice(1,4).every((c,i) =>
    c.widgetType === 'SENSOR' && c.w === 2 && c.h === 1 &&
    c.x === (columns===2 ? 0 : 2) && c.y === (columns===2 ? 3+i : i));
}

export function removeCard(cards: Card[], selected: Card, columns: number) {
  if (cards.length <= 1) return cards;
  const all = featured(selected) ? unpin(cards) : cards;
  return pack(all.filter(c => keyOf(c) !== keyOf(selected)), columns);
}

export function equal(a: WidgetCard[], b: WidgetCard[]) {
  return a.length === b.length && a.every((c, i) => {
    const other = b[i];
    return c.id === other.id && c.widgetType === other.widgetType && c.targetCode === other.targetCode
      && c.x === other.x && c.y === other.y && c.w === other.w && c.h === other.h;
  });
}
