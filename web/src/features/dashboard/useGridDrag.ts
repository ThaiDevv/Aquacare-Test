import { useEffect, useRef, useState, type PointerEvent } from 'react';
import { keyOf, place, stretch, type Card } from './layout';

type Edge = 'right' | 'bottom' | 'corner';
type Gesture = {
  edge?: Edge; result?: Preview;
  pointer: number; card: Card; box: DOMRect; startX: number; startY: number;
  grid: HTMLElement; x: number; y: number; moved: boolean;
};
type Preview = { resizing: boolean; key: string; cards: Card[]; left: number; top: number; width: number; height: number };

export function useGridDrag(cards: Card[], columns: number, commit: (next: Card[], key: string) => void) {
  const [preview, setPreview] = useState<Preview>();
  const gesture = useRef<Gesture>();
  const scroll = useRef(0);
  const dragged = useRef(false);

  function stop() {
    cancelAnimationFrame(scroll.current);
    gesture.current = undefined;
    setPreview(undefined);
  }
  useEffect(() => {
    stop();
    return () => cancelAnimationFrame(scroll.current);
  }, [columns]);

  function start(e: PointerEvent<HTMLButtonElement>, card: Card, edge?: Edge) {
    if (e.button !== 0 || !e.isPrimary) return;
    dragged.current = false;
    // Leave the body of each card scrollable on touch screens.
    if (!edge && e.pointerType !== 'mouse' && !(e.target as HTMLElement).closest('.db-grip')) return;
    const button = e.currentTarget;
    const grid = button.closest<HTMLElement>('.db-grid')!;
    button.setPointerCapture(e.pointerId);
    gesture.current = { pointer:e.pointerId, card, grid, edge,
      box:button.closest('article')!.getBoundingClientRect(),
      startX:e.clientX, startY:e.clientY, x:e.clientX, y:e.clientY, moved:false };
  }

  function project(d: Gesture) {
    const area = d.grid.getBoundingClientRect();
    const gap = parseFloat(getComputedStyle(d.grid).columnGap);
    const stepX = (area.width + gap) / columns;
    // The focused grid has compact sensor rows above normal-sized device rows.
    const heights = getComputedStyle(d.grid).gridTemplateRows.split(' ').map(parseFloat);
    function rowAt(y: number) {
      let top = area.top;
      for (let i=0; i<heights.length; i++) {
        top += heights[i]+gap;
        if (y < top-gap/2) return i;
      }
      return heights.length-1;
    }
    const last = Math.max(...cards.map(c => c.y + c.h)) - d.card.h;
    const x = Math.floor((d.x - area.left + gap/2) / stepX) -
      Math.floor((d.startX - d.box.left) / stepX);
    const y = rowAt(d.y) - (d.card.h > 1 ? Math.floor((d.startY-d.box.top)*d.card.h/d.box.height) : 0);
    const key = keyOf(d.card);
    const stepY = (d.box.height + gap) / d.card.h;
    const dw = d.edge === 'bottom' ? 0 : Math.round((d.x - d.startX) / stepX);
    const dh = d.edge === 'right' ? 0 : Math.round((d.y - d.startY) / stepY);
    const next = d.edge ? stretch(cards, d.card, d.card.w + dw, d.card.h + dh, columns)
      : place(cards, key, x, Math.min(last, y), columns);
    return { resizing: !!d.edge, key, cards:next, width:d.box.width, height:d.box.height,
      left:d.box.left + d.x - d.startX, top:d.box.top + d.y - d.startY };
  }

  function tick() {
    const d = gesture.current;
    if (!d?.moved) return;
    const tools = d.grid.parentElement?.querySelector('.db-tools');
    const edge = tools ? Math.max(72,tools.getBoundingClientRect().height + 12) : 72;
    const delta = d.y < edge ? -10 : d.y > window.innerHeight - 72 ? 10 : 0;
    const previousY = window.scrollY;
    if (delta) window.scrollBy({ top:delta, behavior:'instant' });
    d.result = project(d);
    setPreview(d.result);
    if (delta && previousY !== window.scrollY) scroll.current = requestAnimationFrame(tick);
  }

  function move(e: PointerEvent) {
    const d = gesture.current;
    if (!d || e.pointerId !== d.pointer) return;
    d.x=e.clientX; d.y=e.clientY;
    if (!d.moved && Math.hypot(d.x-d.startX,d.y-d.startY)<6) return;
    d.moved = dragged.current = true;
    cancelAnimationFrame(scroll.current);
    tick();
  }

  function end(e: PointerEvent) {
    const d = gesture.current;
    if (!d || e.pointerId !== d.pointer) return;
    if (d.result) {
      const { cards:next, key } = d.result;
      commit(next,key);
    }
    stop();
  }
  function cancel(e: PointerEvent) {
    if (gesture.current?.pointer === e.pointerId) stop();
  }
  return { preview, start, dragged, handlers:{ onPointerMove:move, onPointerUp:end,
    onPointerCancel:cancel, onLostPointerCapture:cancel } };
}
