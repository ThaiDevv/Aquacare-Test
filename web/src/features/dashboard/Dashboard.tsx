import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { usePondLive } from '../pond/usePondPh';
import type { Pond } from '../access/model';
import { code, labels, defaults, extent, projectGrid, equal, featured, isSensor, hasSpotlight, keyOf, pack, pin, place, removeCard, resize, stretch, sizes, title, type Card } from './layout';
import { useLayout } from './useLayout';
import { useGridDrag } from './useGridDrag';
import SensorDialog from './SensorDialog';
import { pending } from '../pond/controls';
import { channels, type Channel } from '../pond/telemetry';
import Tile from './Tile';
import './dashboard.css';

type Props = {
  summary: Pond; mac?: string; name: string; info: ReactNode;
  onEditPond: () => void; onEditing: (editing: boolean) => void;
};

const paths = {
  pause:'M8 5v14M16 5v14', play:'M6 4l13 8-13 8z',
  settings:'M3 6h4m4 0h10M3 18h10m4 0h4M7 4h4v4H7zM13 16h4v4h-4z',
  pin:'M8 3h8l-1 7 4 4v1H5v-1l4-4zM12 15v6',
  undo:'M9 5 3 11l6 6M4 11h10q6 0 6 7',
  swap:'M3 7h18l-4-4M21 17H3l4 4',
  minus:'M4 12h16', plus:'M4 12h16M12 4v16', check:'m4 12 5 5L20 6',
};
function Icon({name}: {name: keyof typeof paths}) {
  return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]}/></svg>;
}

export default function Dashboard({ summary, mac, name, info, onEditPond, onEditing }: Props) {
  const live = usePondLive(summary.id, undefined, mac);
  const layout = useLayout(summary);
  const { phase, editing } = layout;
  const [paused,setPaused] = useState(false);
  const [compact, setCompact] = useState(false);
  const grid = useRef<HTMLElement>(null);
  const [chosen,setChosen] = useState('');
  const [history,setHistory] = useState<{ cards: Card[]; selected: string }[]>([]);
  const [swap,setSwap] = useState(false);
  const [adding,setAdding] = useState(false);
  const [announcement,setAnnouncement] = useState('');
  const saving = phase === 'saving';
  const width = extent(layout.cards);
  const columns = compact || width <= 2 ? 2 : Math.max(4, width);
  const [channel, configure] = useState<Channel>();
  // The PATCH response has no config version. Compare each channel with the
  // last sync observed when its request started, including ACKs before HTTP returns.
  const [baseline, setBaseline] = useState<Partial<Record<Channel, number>>>({});
  const pendingChannels = channels.filter(key => layout.sensors?.some(s =>
    s.channel === key && pending(s, live.controls, baseline[key])));
  const hidden = channels.filter(key => layout.sensors?.some(s => s.channel === key && s.isHidden));
  const projected = projectGrid(layout.cards, columns);
  // Hiding a channel is a view filter. Layout editing always operates on the complete grid.
  const cards = editing ? projected : projected.filter(c => !hidden.some(key => key === code(c)));
  const selected = cards.find(c => keyOf(c) === chosen) ?? cards[0];
  const gridStyle = {
    '--columns': columns,
    gridTemplateColumns: 'repeat(var(--columns), minmax(0,1fr))',
  } as CSSProperties;
  const spotlight = (compact || columns === 4) && hasSpotlight(projected, columns);
  const available = defaults.filter(c => !cards.some(other => code(other) === code(c)));

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setCompact(entry.contentRect.width < 720));
    observer.observe(grid.current!);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    onEditing(editing || saving);
    return () => onEditing(false);
  }, [editing,saving,onEditing]);

  function choose(key: string) {
    setChosen(key); setSwap(false); setAdding(false);
  }
  function commit(next: Card[], key = keyOf(selected)) {
    if (!editing || saving) return;
    choose(key);
    if (equal(cards,next)) return;
    setHistory(old => [...old.slice(-49), { cards:layout.cards, selected:keyOf(selected) }]);
    layout.update(next);
    const moved = next.find(c => keyOf(c) === key);
    if (moved) setAnnouncement(title(moved) + ', hàng ' + (moved.y+1) + ', cột ' + (moved.x+1));
  }
  function undo() {
    const last = history[history.length-1];
    if (!last) return;
    layout.update(last.cards); choose(last.selected);
    setHistory(history.slice(0,-1)); setAnnouncement('Đã hoàn tác.');
  }
  function remove() {
    if (cards.length <= 1) return;
    const next = removeCard(cards,selected,columns);
    commit(next,keyOf(next[0]));
    setAnnouncement('Đã gỡ thẻ ' + title(selected));
  }
  function pick(c: Card) {
    if (swap && featured(c)) return;
    if (swap && c !== selected) {
      const other = cards.map(t => t === selected ? {...c,x:t.x,y:t.y} :
        t === c ? {...selected,x:t.x,y:t.y} : t);
      commit(c.w===selected.w && c.h===selected.h ? other : pack(other,columns));
    } else choose(keyOf(c));
  }
  const drag = useGridDrag(cards,columns,commit);
  const ghost = drag.preview;
  const moving = cards.find(c => keyOf(c) === ghost?.key);
  const tileProps = { editing, pendingChannels, configure: !editing && phase === 'ready' ? configure : undefined, live, sensors:layout.sensors, mac };
  const extras = <div className="db-actions db-extra">
    {!equal(cards,pack(cards,columns)) && <button className="btn" disabled={saving}
      onClick={() => commit(pack(cards,columns))}>Xếp gọn</button>}
    <button className="btn" disabled={saving} onClick={() => commit(pack(defaults,compact ? 2 : 4),keyOf(defaults[0]))}>Về mặc định</button>
  </div>;
  const motionLabel = paused ? 'Bật chuyển động' : 'Tạm dừng chuyển động';
  return <section className="db" data-still={paused || editing} ref={grid} aria-label="Bảng điều khiển">
    <div className="db-bar">
      <div className="db-heading"><h1>{name}</h1><p>{info}</p></div>
      {editing ? <div className="db-actions">
        <button className="btn" aria-label="Hoàn tác" title="Hoàn tác" disabled={saving || !history.length} onClick={undo}><Icon name="undo"/></button>
        <button className="btn" disabled={saving} onClick={layout.cancel}>Hủy</button>
        <button className="btn btn-primary" disabled={saving} onClick={layout.save}><Icon name="check"/>Lưu bố cục</button>
      </div> : <div className="db-actions">
        <button type="button" className="btn db-motion" title={motionLabel} aria-label={motionLabel}
          onClick={() => setPaused(value => !value)}><Icon name={paused ? 'play' : 'pause'}/></button>
        <button className="btn" disabled={saving} onClick={onEditPond}>Sửa ao</button>
        {phase === 'ready' && layout.loaded && <button className="btn btn-primary" onClick={() => {
          setHistory([]); setAnnouncement(''); choose(keyOf(projected[0])); layout.begin();
        }}><Icon name="settings"/>Tùy chỉnh</button>}
      </div>}
    </div>
    {!editing && hidden.length > 0 && <div className="db-actions">
      <strong>Thẻ ẩn</strong>
      {hidden.map(key => {
        const current = layout.sensors?.find(s => s.channel === key);
        const state = pendingChannels.includes(key) ? ' · Pending Sync'
          : current?.isSamplingEnabled === false ? ' · Đã tắt' : '';
        return <button key={key} className="btn" disabled={phase !== 'ready'}
          onClick={() => configure(key)}>{labels[key]}{state}</button>;
      })}
    </div>}
    {channel && layout.sensors && <SensorDialog pondId={summary.id} channel={channel}
      sensors={layout.sensors} bound={!!mac} close={() => configure(undefined)} saved={next => {
        const previous = layout.sensors?.find(s => s.channel === channel);
        if (next.isSamplingEnabled !== previous?.isSamplingEnabled) {
          setBaseline(old => ({ ...old, [channel]: live.controls.maskRevision ?? 0 }));
        }
        layout.updateSensor(next);
      }}/>}
    {(phase === 'saving' || phase === 'loading') && <p role="status">{phase === 'saving' ? 'Đang lưu…' : 'Đang tải bố cục…'}</p>}
    {layout.message && <div className={phase === 'ready' && !editing ? 'db-saved' : 'notice'} role="status">
      {layout.message}
      {phase === 'conflict' && <div className="db-actions">
        <button className="btn btn-white" onClick={layout.discard}>Dùng bản máy chủ</button>
        <button className="btn btn-primary" onClick={layout.overwrite}>Giữ bản của tôi</button>
      </div>}
      {(phase === 'pending' || phase === 'error') && !editing && <div className="db-actions">
        <button className="btn btn-white" onClick={layout.retry}>Thử lại</button>
        {layout.pending && <button className="btn" onClick={layout.discard}>Bỏ bản tạm</button>}
      </div>}
    </div>}
    {editing && layout.changed && <p role="alert" className="notice">Tab khác đã lưu. Hủy để tải lại hoặc lưu để đối chiếu.</p>}
    {editing && <fieldset className="db-tools" disabled={saving} aria-label="Chỉnh bố cục">
      <div className="db-actions">
        <strong>{title(selected)}</strong>
        <div className="db-sizes" role="group" aria-label="Kích thước">
          {sizes.map(({label,w,h},i) => <button type="button" key={label}
            aria-pressed={selected.w===w && selected.h===h}
            onClick={() => commit(resize(cards,keyOf(selected),i,columns))}>{label}</button>)}
        </div>
      </div>
      <div className="db-actions">
        {isSensor(selected) && <button className="btn" aria-pressed={featured(selected)}
          onClick={() => commit(pin(cards,selected,columns))}><Icon name="pin"/>{featured(selected)?'Bỏ ghim':'Ghim'}</button>}
        <button className="btn" disabled={featured(selected) || cards.filter(c => !featured(c)).length<2} aria-pressed={swap} onClick={() => {
          setSwap(!swap); setAdding(false);
        }}><Icon name="swap"/>{swap ? 'Bỏ chọn' : 'Đổi chỗ'}</button>
        <button className="btn db-remove" disabled={cards.length<2} onClick={remove}><Icon name="minus"/>Gỡ thẻ</button>
        {!!available.length && <button className="btn db-add" aria-expanded={adding} onClick={() => {
          setAdding(!adding); setSwap(false);
        }}><Icon name="plus"/>Thêm thẻ</button>}
      </div>
      {!compact && extras}
      {adding && <div className="db-actions db-options">
        {available.map(c => <button className="btn" key={code(c)} onClick={() =>
          commit(pack([...cards,c],columns),keyOf(c))}>+ {title(c)}</button>)}
      </div>}
      {swap && <p className="hint">Chọn thẻ muốn đổi chỗ với {title(selected)}.</p>}
    </fieldset>}
    <span className="db-sr" role="status">{announcement}</span>
    {moving && ghost && !ghost.resizing && createPortal(<div className="db-tile db-ghost" data-kind={code(moving)} aria-hidden="true"
      style={{ left:ghost.left, top:ghost.top, width:ghost.width, height:ghost.height }}>
      <Tile card={moving} {...tileProps}/>
    </div>,document.body)}
    {layout.loaded && <div className="db-viewport">
      <div className={'db-grid' + (columns > 4 ? ' db-dense' : '') + (editing ? ' db-edit' : '') + (spotlight ? ' db-spotlight' : cards.length && featured(cards[0]) ? ' db-with-pin' : '')}
        style={gridStyle} {...drag.handlers}>
      {cards.map(c => {
        const key = keyOf(c);
        const slot = ghost?.cards.find(t => keyOf(t)===key) ?? c;
        return <article key={key} aria-label={title(c)} data-kind={code(c)}
          className={'db-tile' + (editing && selected===c ? ' db-selected':'') +
            (moving===c ? ' db-moving':'') + (featured(slot)?' db-featured':'') + (spotlight && slot.widgetType==='SENSOR' && !featured(slot) ? ' db-line':'')}
          style={{gridColumn:(slot.x+1)+' / span '+slot.w,gridRow:(slot.y+1)+' / span '+slot.h}}>
          <Tile card={slot} {...tileProps}/>
          {featured(slot) && <span className="db-pin"><Icon name="pin"/>Đã ghim</span>}
          {editing && <button className="db-handle" disabled={saving || (swap && featured(c))} aria-pressed={selected===c}
            aria-label={(featured(c) ? 'Thẻ ghim ' : 'Di chuyển ')+title(c)}
            title={featured(c) ? 'Chọn để bỏ ghim' : 'Chọn thẻ, kéo hoặc dùng phím mũi tên'}
            onPointerDown={e => {if (!swap && !featured(c)) drag.start(e,c);}}
            onClick={e => {if (featured(c) || e.detail===0 || swap || !drag.dragged.current) pick(c);}}
            onKeyDown={e => {
              if (!e.key.startsWith('Arrow')) return;
              e.preventDefault();
              const x=c.x+Number(e.key==='ArrowRight')-Number(e.key==='ArrowLeft');
              const y=c.y+Number(e.key==='ArrowDown')-Number(e.key==='ArrowUp');
              if (y+c.h <= Math.max(...cards.map(a => a.y+a.h))) commit(place(cards,key,x,y,columns),key);
            }}>
              {!featured(slot) && <span className="db-grip" aria-hidden="true">⠿</span>}
          </button>}
          {editing && !swap && !featured(c) && (['right','bottom','corner'] as const).map(edge =>
            <button key={edge} type="button" className={'db-resize db-' + edge} disabled={saving}
              aria-label={'Đổi ' + (edge==='right' ? 'chiều rộng' : edge==='bottom' ? 'chiều cao' : 'kích thước') + ' ' + title(c)}
              onPointerDown={e => drag.start(e,c,edge)}
              onKeyDown={e => {
                if (!e.key.startsWith('Arrow')) return;
                e.preventDefault();
                const dw = edge==='bottom' ? 0 : Number(e.key==='ArrowRight')-Number(e.key==='ArrowLeft');
                const dh = edge==='right' ? 0 : Number(e.key==='ArrowDown')-Number(e.key==='ArrowUp');
                commit(stretch(cards,c,c.w+dw,c.h+dh,columns),key);
              }}/>)}
        </article>;
      })}
      </div>
    </div>}
    {editing && compact && extras}
  </section>;
}
