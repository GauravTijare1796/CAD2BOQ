import React, { useRef, useState, useEffect, useCallback, useId } from 'react';
import type { Element, ViewerPreferences } from '../types';
import Measurement from './Measurement';

interface SVGViewerProps {
  elements: Element[];
  onElementClick?: (element: Element) => void;
  selectedElementId?: string | null;
  preferences?: Partial<ViewerPreferences>;
  onPreferencesChange?: (preferences: ViewerPreferences) => Promise<void>;
}
type Box = { x: number; y: number; w: number; h: number };
type Pan = { x: number; y: number };
export const DEFAULT_VIEWER_PREFERENCES: ViewerPreferences = {
  theme: 'light', labels: 'selected', showGrid: true, showCadText: false, zoom: 1, panX: 0, panY: 0,
};
export function getViewerTransform(box: Box, pan: Pan, zoom: number) {
  const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
  return `translate(${pan.x}, ${pan.y}) translate(${cx}, ${cy}) scale(${zoom}, ${-zoom}) translate(${-cx}, ${-cy})`;
}

export function layoutViewerLabels(elements: Element[], box: Box, pan: Pan, zoom: number,
  pixel: number, mode: ViewerPreferences['labels'], selectedId?: string | null) {
  const labels: { id: string; x: number; y: number; fontSize: number; selected: boolean;
    rect: { left: number; right: number; top: number; bottom: number } }[] = [];
  if (mode === 'none') return labels;
  const ordered = [...elements].sort((a, b) => Number(b.element_id === selectedId) - Number(a.element_id === selectedId));
  const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
  for (const element of ordered) {
    const selected = element.element_id === selectedId;
    if ((mode === 'selected' && !selected) || (element.type === 'dimension' && !selected)) continue;
    const points: number[][] = element.geometry?.points || [];
    if (!points.length) continue;
    const anchor = element.geometry.centroid || [
      points.reduce((sum, p) => sum + p[0], 0) / points.length,
      points.reduce((sum, p) => sum + p[1], 0) / points.length,
    ];
    const ax = cx + zoom * (anchor[0] - cx) + pan.x;
    const ay = cy - zoom * (anchor[1] - cy) + pan.y;
    const fontSize = pixel * (selected ? 12 : 10);
    const width = element.element_id.length * fontSize * .65 + 10 * pixel;
    const height = fontSize + 10 * pixel;
    const candidates = [[ax, ay - 16 * pixel], [ax, ay + 20 * pixel],
      [ax + width / 2 + 12 * pixel, ay], [ax - width / 2 - 12 * pixel, ay]];
    for (const [x, y] of candidates) {
      const rect = { left: x - width / 2, right: x + width / 2, top: y - height / 2, bottom: y + height / 2 };
      if (rect.left < box.x || rect.right > box.x + box.w || rect.top < box.y || rect.bottom > box.y + box.h) continue;
      if (labels.some(label => rect.left < label.rect.right && rect.right > label.rect.left && rect.top < label.rect.bottom && rect.bottom > label.rect.top)) continue;
      labels.push({ id: element.element_id, x, y, fontSize, selected, rect });
      break;
    }
  }
  return labels;
}

const SVGViewer: React.FC<SVGViewerProps> = ({ elements, onElementClick, selectedElementId, preferences, onPreferencesChange }) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const gridId = useId();
  const [viewBox, setViewBox] = useState<Box>({ x: 0, y: 0, w: 100, h: 100 });
  const [size, setSize] = useState({ width: 800, height: 500 });
  const [options, setOptions] = useState<ViewerPreferences>({ ...DEFAULT_VIEWER_PREFERENCES, ...preferences });
  const [localSelected, setLocalSelected] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const drag = useRef<{ startX: number; startY: number; panX: number; panY: number; pixel: number } | null>(null);
  const suppressClick = useRef(false);
  const [dirty, setDirty] = useState(false);
  const [saveState, setSaveState] = useState<'idle' | 'saving' | 'saved' | 'error'>('idle');
  const [retry, setRetry] = useState(0);
  const saveQueue = useRef<Promise<void>>(Promise.resolve());
  useEffect(() => { setOptions({ ...DEFAULT_VIEWER_PREFERENCES, ...preferences }); setDirty(false); }, [preferences]);
  const update = useCallback((patch: Partial<ViewerPreferences> | ((current: ViewerPreferences) => Partial<ViewerPreferences>)) => {
    setOptions(current => ({ ...current, ...(typeof patch === 'function' ? patch(current) : patch) }));
    setDirty(true);
  }, []);
  useEffect(() => {
    if (!dirty || !onPreferencesChange) return;
    let active = true;
    setSaveState('saving');
    const timer = setTimeout(() => {
      saveQueue.current = saveQueue.current.catch(() => {}).then(() => onPreferencesChange(options));
      void saveQueue.current.then(() => { if (active) { setSaveState('saved'); setDirty(false); } },
        () => { if (active) setSaveState('error'); });
    }, 350);
    return () => { active = false; clearTimeout(timer); };
  }, [options, dirty, onPreferencesChange, retry]);

  useEffect(() => {
    const points: number[][] = elements.flatMap(element => element.geometry?.points || []);
    if (!points.length) return;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const [x, y] of points) {
      minX = Math.min(minX, x); minY = Math.min(minY, y);
      maxX = Math.max(maxX, x); maxY = Math.max(maxY, y);
    }
    const pad = Math.max(maxX - minX, maxY - minY, 1) * .12;
    setViewBox({ x: minX - pad, y: minY - pad, w: maxX - minX + pad * 2, h: maxY - minY + pad * 2 });
  }, [elements]);
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    const resize = () => { const rect = svg.getBoundingClientRect(); setSize({ width: rect.width || 800, height: rect.height || 500 }); };
    const observer = new ResizeObserver(resize);
    observer.observe(svg); resize();
    const wheel = (event: WheelEvent) => {
      event.preventDefault();
      update(current => ({ zoom: Math.min(8, Math.max(.2, current.zoom * (event.deltaY < 0 ? 1.15 : 1 / 1.15))) }));
    };
    svg.addEventListener('wheel', wheel, { passive: false });
    return () => { observer.disconnect(); svg.removeEventListener('wheel', wheel); };
  }, [elements.length, update]);

  const dark = options.theme === 'dark';
  const palette = dark ? { bg: '#0b1220', panel: '#111c2f', border: '#334155', text: '#e2e8f0', muted: '#94a3b8', grid: '#334155' }
    : { bg: '#f8fafc', panel: '#ffffff', border: '#e2e8f0', text: '#334155', muted: '#64748b', grid: '#cbd5e1' };
  const colors: Record<string, string> = { wall: dark ? '#cbd5e1' : '#334155', door: dark ? '#60a5fa' : '#2563eb',
    window: dark ? '#34d399' : '#059669', room: dark ? '#64748b' : '#94a3b8', dimension: dark ? '#fbbf24' : '#b45309' };
  const selectedId = selectedElementId ?? localSelected;
  const selected = elements.find(element => element.element_id === selectedId);
  const pan = { x: options.panX, y: options.panY };
  const pixel = Math.max(viewBox.w / size.width, viewBox.h / size.height);
  const labels = layoutViewerLabels(elements, viewBox, pan, options.zoom, pixel, options.labels, selectedId);
  const controlStyle = { border: `1px solid ${palette.border}`, background: palette.panel, color: palette.text };
  const zoom = (factor: number) => update(current => ({ zoom: Math.min(8, Math.max(.2, current.zoom * factor)) }));
  const fit = () => update({ zoom: 1, panX: 0, panY: 0 });
  const renderElement = (element: Element) => {
    const stroke = element.element_id === selectedId ? '#f97316' : colors[element.type] || colors.dimension;
    const renderGeometry = (shape: Record<string, any>, key: string): React.ReactNode => {
      if (shape.children?.length) return <g key={key}>{shape.children.map((child: Record<string, any>, i: number) => renderGeometry(child, `${key}-${i}`))}</g>;
      if (shape.type === 'text') return options.showCadText ? <text key={key} x={shape.x} y={shape.y}
        fontSize={shape.height || viewBox.w * .02} fill={stroke} transform={`translate(0,${2 * shape.y}) scale(1,-1)`}>{shape.text}</text> : null;
      const points: number[][] = shape.points || [];
      if (points.length < 2) return null;
      const closed = shape.type === 'polygon' || shape.is_closed || shape.type === 'circle' || shape.type === 'block_ref';
      const d = points.map((p, i) => `${i ? 'L' : 'M'}${p[0]},${p[1]}`).join(' ') + (closed ? ' Z' : '');
      return <path key={key} d={d} stroke={stroke} strokeWidth={element.element_id === selectedId ? 3 : element.type === 'wall' ? 1.8 : 1.3}
        vectorEffect="non-scaling-stroke" fill={shape.type === 'polygon' ? (dark ? '#1e293b' : '#e2e8f0') : 'none'} fillOpacity={.35} />;
    };
    return <g key={element.id} className="cursor-pointer" onClick={event => {
      event.stopPropagation();
      if (suppressClick.current) return;
      setLocalSelected(element.element_id); onElementClick?.(element);
    }}><title>{`${element.element_id} - ${element.type}`}</title>{renderGeometry(element.geometry || {}, String(element.id))}</g>;
  };
  return <section data-viewer-theme={options.theme} aria-label="Drawing viewer" className="w-full rounded-xl overflow-hidden border" style={{ background: palette.bg, color: palette.text, borderColor: palette.border }}>
    <div className="flex flex-wrap items-center gap-2 p-3 border-b" style={{ background: palette.panel, borderColor: palette.border }}>
      <div className="inline-flex items-center rounded-md overflow-hidden" style={controlStyle}>
        <button type="button" aria-label="Zoom out" title="Zoom out (-)" disabled={options.zoom <= .2} className="px-3 py-1 text-xl disabled:opacity-30" onClick={() => zoom(1 / 1.25)}>-</button>
        <output className="min-w-[52px] text-center text-xs font-mono" aria-label="Zoom level">{Math.round(options.zoom * 100)}%</output>
        <button type="button" aria-label="Zoom in" title="Zoom in (+)" disabled={options.zoom >= 8} className="px-3 py-1 text-xl disabled:opacity-30" onClick={() => zoom(1.25)}>+</button>
      </div>
      <button type="button" style={controlStyle} className="px-3 py-2 rounded-md text-xs" onClick={fit}>Fit drawing</button>
      <label className="flex items-center gap-1 text-xs">Labels
        <select aria-label="Element labels" style={controlStyle} className="p-2 rounded-md" value={options.labels} onChange={event => update({ labels: event.target.value as ViewerPreferences['labels'] })}>
          <option value="selected">Selected only</option><option value="all">All IDs</option><option value="none">Off</option>
        </select>
      </label>
      <button type="button" style={controlStyle} className="px-3 py-2 rounded-md text-xs" aria-pressed={options.showCadText} onClick={() => update({ showCadText: !options.showCadText })}>CAD text {options.showCadText ? 'on' : 'off'}</button>
      <button type="button" style={controlStyle} className="px-3 py-2 rounded-md text-xs" aria-pressed={options.showGrid} onClick={() => update({ showGrid: !options.showGrid })}>Grid</button>
      <button type="button" style={controlStyle} className="px-3 py-2 rounded-md text-xs ml-auto" aria-pressed={dark} onClick={() => update({ theme: dark ? 'light' : 'dark' })}>{dark ? 'Light mode' : 'Dark mode'}</button>
    </div>
    <div className="relative" style={{ height: 'clamp(360px, 60vh, 640px)' }}>
      {!elements.length ? <p className="p-8 text-center">No elements to display</p> : <svg ref={svgRef}
        aria-label="Interactive drawing. Use plus or minus to zoom and zero to fit." tabIndex={0}
        width="100%" height="100%" viewBox={`${viewBox.x} ${viewBox.y} ${viewBox.w} ${viewBox.h}`} preserveAspectRatio="xMidYMid meet"
        style={{ display: 'block', cursor: dragging ? 'grabbing' : 'grab', touchAction: 'none' }}
        onKeyDown={event => { if (['+', '=', '-', '0'].includes(event.key)) { event.preventDefault(); if (event.key === '0') fit(); else zoom(event.key === '-' ? 1 / 1.25 : 1.25); } }}
        onPointerDown={event => {
          if (event.button !== 0) return;
          suppressClick.current = false;
          drag.current = { startX: event.clientX, startY: event.clientY, panX: options.panX, panY: options.panY, pixel };
        }}
        onPointerMove={event => {
          const start = drag.current;
          if (!start) return;
          if ((event.buttons & 1) === 0) { drag.current = null; setDragging(false); return; }
          const dx = event.clientX - start.startX, dy = event.clientY - start.startY;
          if (Math.hypot(dx, dy) < 3 && !suppressClick.current) return;
          suppressClick.current = true; setDragging(true);
          event.currentTarget.setPointerCapture(event.pointerId);
          update({ panX: start.panX + dx * start.pixel, panY: start.panY + dy * start.pixel });
        }}
        onPointerUp={event => {
          drag.current = null; setDragging(false);
          if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
          setTimeout(() => { suppressClick.current = false; }, 0);
        }}
        onPointerCancel={() => { drag.current = null; setDragging(false); }}>
        <defs><pattern id={gridId} width={pixel * 24} height={pixel * 24} patternUnits="userSpaceOnUse">
          <circle cx={pixel} cy={pixel} r={pixel * .75} fill={palette.grid} />
        </pattern></defs>
        <rect x={viewBox.x} y={viewBox.y} width={viewBox.w} height={viewBox.h} fill={options.showGrid ? `url(#${gridId})` : palette.bg} />
        <g transform={getViewerTransform(viewBox, pan, options.zoom)}>
          {elements.filter(element => element.type === 'room').map(renderElement)}
          {elements.filter(element => element.type !== 'room').map(renderElement)}
        </g>
        <g style={{ pointerEvents: 'none' }}>{labels.map(label => <g key={label.id} data-element-label={label.id}>
          <rect x={label.rect.left} y={label.rect.top} width={label.rect.right - label.rect.left} height={label.rect.bottom - label.rect.top}
            rx={pixel * 4} fill={palette.panel} fillOpacity={.94} stroke={label.selected ? '#f97316' : palette.border} strokeWidth={pixel} />
          <text x={label.x} y={label.y} textAnchor="middle" dominantBaseline="central" fontSize={label.fontSize}
            fontFamily="ui-monospace, monospace" fill={label.selected ? '#f97316' : palette.text}>{label.id}</text>
        </g>)}</g>
      </svg>}
    </div>
    <div className="flex flex-wrap gap-x-4 gap-y-2 px-3 py-2 border-t text-xs" style={{ background: palette.panel, borderColor: palette.border }}>
      <span>{elements.length} elements</span>
      {['wall', 'door', 'window', 'room', 'dimension'].map(type => <span key={type} className="inline-flex items-center gap-1 capitalize"><span style={{ background: colors[type] }} className="inline-block w-4 h-0.5" />{type}</span>)}
      {options.labels === 'all' && <span style={{ color: palette.muted }}>Labels avoid overlaps; zoom in to reveal more.</span>}
      <span className="ml-auto" style={{ color: palette.muted }}>Click for details - scroll to zoom - drag to pan - 0 to fit</span>
      <span role="status">{saveState === 'saving' ? 'Saving view...' : saveState === 'saved' ? 'View saved' : ''}</span>
      {saveState === 'error' && <button type="button" className="text-red-500 underline" onClick={() => setRetry(value => value + 1)}>View not saved - retry</button>}
    </div>
    {selected && <div className="px-4 py-3 border-t flex flex-wrap gap-4 items-start text-xs" style={{ background: palette.panel, borderColor: palette.border }}>
      <div><strong className="block">{selected.element_id}</strong><span>{selected.type} - {selected.layer || 'No layer'}</span></div>
      {Object.entries(selected.measurements || {}).filter(([key, value]) => typeof value === 'number' && key !== 'value_unit').map(([key, value]) => <div key={key}>
        <span className="block capitalize" style={{ color: palette.muted }}>{key}</span>
        <Measurement name={key} value={value} sources={selected.properties?.measurement_sources} units={{ value: selected.measurements.value_unit }} />
      </div>)}
    </div>}
  </section>;
};
export default SVGViewer;
