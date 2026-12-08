import React, { useRef, useState, useEffect, useCallback } from 'react';
import type { Element } from '../types';

interface SVGViewerProps {
  elements: Element[];
  onElementClick?: (element: Element) => void;
  selectedElementId?: string | null;
}

const TYPE_STYLES: Record<string, { stroke: string; fill: string; fillOpacity: number; strokeWidth: number; dash?: string }> = {
  wall:      { stroke: '#1e293b', fill: 'none',    fillOpacity: 0,   strokeWidth: 3 },
  door:      { stroke: '#3b82f6', fill: '#eff6ff',  fillOpacity: 0.4, strokeWidth: 2 },
  window:    { stroke: '#10b981', fill: 'none',    fillOpacity: 0,   strokeWidth: 2, dash: '12,6' },
  room:      { stroke: '#94a3b8', fill: '#f1f5f9',  fillOpacity: 0.5, strokeWidth: 1 },
  dimension: { stroke: '#f59e0b', fill: 'none',    fillOpacity: 0,   strokeWidth: 1, dash: '4,4' },
};

const SVGViewer: React.FC<SVGViewerProps> = ({ elements, onElementClick, selectedElementId }) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const [viewBox, setViewBox] = useState({ x: 0, y: 0, w: 100, h: 100 });
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [scale, setScale] = useState(1);
  const [dragging, setDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });

  // Compute bounding box from all element geometries
  useEffect(() => {
    if (!elements.length) return;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;

    elements.forEach(el => {
      const geo = el.geometry || {};
      const pts: number[][] = geo.points || [];
      pts.forEach((p: number[]) => {
        if (p[0] < minX) minX = p[0];
        if (p[1] < minY) minY = p[1];
        if (p[0] > maxX) maxX = p[0];
        if (p[1] > maxY) maxY = p[1];
      });
    });

    if (minX === Infinity) return;
    const pad = Math.max(maxX - minX, maxY - minY) * 0.08;
    setViewBox({ x: minX - pad, y: minY - pad, w: maxX - minX + pad * 2, h: maxY - minY + pad * 2 });
    setPan({ x: 0, y: 0 });
    setScale(1);
  }, [elements]);

  const handleWheel = useCallback((e: React.WheelEvent) => {
    e.preventDefault();
    setScale(s => Math.min(8, Math.max(0.2, s * (e.deltaY < 0 ? 1.15 : 0.87))));
  }, []);

  const handleMouseDown = (e: React.MouseEvent) => {
    if (e.button !== 0) return;
    setDragging(true);
    setDragStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
  };

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!dragging) return;
    setPan({ x: e.clientX - dragStart.x, y: e.clientY - dragStart.y });
  };

  const handleMouseUp = () => setDragging(false);

  const renderElement = (el: Element) => {
    const geo = el.geometry || {};
    const pts: number[][] = geo.points || [];
    if (!pts.length) return null;

    const isSelected = el.element_id === selectedElementId;
    const style = TYPE_STYLES[el.type] || TYPE_STYLES.dimension;
    const sw = isSelected ? style.strokeWidth * 2.5 : style.strokeWidth;
    const stroke = isSelected ? '#f97316' : style.stroke;

    if (geo.type === 'polygon' && pts.length >= 3) {
      const d = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${p[0]},${p[1]}`).join(' ') + ' Z';
      return (
        <path key={el.id} d={d} stroke={stroke} strokeWidth={sw}
          fill={style.fill} fillOpacity={style.fillOpacity}
          strokeDasharray={style.dash}
          className="cursor-pointer hover:opacity-75 transition-opacity"
          onClick={(e) => { e.stopPropagation(); onElementClick?.(el); }} />
      );
    }

    // line / polyline — draw segments between consecutive points
    const lines = [];
    for (let i = 0; i < pts.length - 1; i++) {
      lines.push(
        <line key={i} x1={pts[i][0]} y1={pts[i][1]} x2={pts[i+1][0]} y2={pts[i+1][1]}
          stroke={stroke} strokeWidth={sw} strokeDasharray={style.dash}
          strokeLinecap="round" />
      );
    }

    // Draw a small circle at midpoint for doors/windows so they're visible
    if ((el.type === 'door' || el.type === 'window') && pts.length >= 2) {
      const mx = (pts[0][0] + pts[pts.length-1][0]) / 2;
      const my = (pts[0][1] + pts[pts.length-1][1]) / 2;
      const r = viewBox.w * 0.012;
      lines.push(
        <circle key="marker" cx={mx} cy={my} r={r}
          fill={stroke} fillOpacity={0.25} stroke={stroke} strokeWidth={sw * 0.6} />
      );
    }

    return (
      <g key={el.id} className="cursor-pointer hover:opacity-75 transition-opacity"
        onClick={(e) => { e.stopPropagation(); onElementClick?.(el); }}>
        {lines}
      </g>
    );
  };

  // Flip Y axis — DXF Y grows up, SVG Y grows down
  const cy = viewBox.y + viewBox.h / 2;
  const transform = `translate(${pan.x}, ${pan.y}) scale(${scale}) translate(${-viewBox.x - viewBox.w/2}, ${-cy}) scale(1,-1) translate(${viewBox.x + viewBox.w/2}, ${cy})`;

  const vb = `${viewBox.x} ${viewBox.y} ${viewBox.w} ${viewBox.h}`;

  return (
    <div className="relative w-full h-full bg-slate-50 rounded-lg overflow-hidden" style={{ minHeight: 400 }}>
      {/* Legend */}
      <div className="absolute top-3 right-3 bg-white/95 border border-slate-200 rounded-lg shadow-sm p-3 z-10 text-xs space-y-1.5">
        <div className="font-semibold text-slate-600 mb-2 text-[11px] uppercase tracking-wide">Legend</div>
        {[
          { label: 'Wall',      color: '#1e293b', dash: false, fill: false },
          { label: 'Door',      color: '#3b82f6', dash: false, fill: true  },
          { label: 'Window',    color: '#10b981', dash: true,  fill: false },
          { label: 'Room',      color: '#94a3b8', dash: false, fill: true  },
          { label: 'Dimension', color: '#f59e0b', dash: true,  fill: false },
        ].map(item => (
          <div key={item.label} className="flex items-center gap-2">
            <svg width="22" height="10">
              {item.fill
                ? <rect x="1" y="1" width="20" height="8" fill={item.color} fillOpacity="0.3" stroke={item.color} strokeWidth="1.5" rx="1" />
                : <line x1="1" y1="5" x2="21" y2="5" stroke={item.color} strokeWidth="2"
                    strokeDasharray={item.dash ? '4,3' : 'none'} />}
            </svg>
            <span className="text-slate-600">{item.label}</span>
          </div>
        ))}
        <div className="border-t border-slate-100 pt-1.5 mt-1 text-[10px] text-slate-400">
          Scroll to zoom · Drag to pan
        </div>
      </div>

      {/* Element count badge */}
      <div className="absolute top-3 left-3 bg-white/95 border border-slate-200 rounded-lg shadow-sm px-3 py-2 z-10 text-xs text-slate-600">
        <span className="font-semibold text-slate-800">{elements.length}</span> elements detected
      </div>

      {elements.length === 0 ? (
        <div className="w-full h-full flex items-center justify-center text-slate-400 text-sm">
          No elements to display
        </div>
      ) : (
        <svg
          ref={svgRef}
          className="w-full h-full"
          style={{ cursor: dragging ? 'grabbing' : 'grab' }}
          viewBox={vb}
          preserveAspectRatio="xMidYMid meet"
          onWheel={handleWheel}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={handleMouseUp}
        >
          {/* Grid background */}
          <defs>
            <pattern id="grid" width={viewBox.w / 20} height={viewBox.h / 20} patternUnits="userSpaceOnUse">
              <path d={`M ${viewBox.w/20} 0 L 0 0 0 ${viewBox.h/20}`}
                fill="none" stroke="#e2e8f0" strokeWidth="0.5" />
            </pattern>
          </defs>
          <rect x={viewBox.x} y={viewBox.y} width={viewBox.w} height={viewBox.h} fill="url(#grid)" />

          <g transform={transform}>
            {/* Render rooms first (filled), then others on top */}
            {elements.filter(e => e.type === 'room').map(renderElement)}
            {elements.filter(e => e.type !== 'room').map(renderElement)}

            {/* Labels — rendered in a separate non-flipped group so text reads normally */}
            {elements.map(el => {
              const geo = el.geometry || {};
              const pts: number[][] = geo.points || [];
              if (!pts.length) return null;
              let lx = 0, ly = 0;
              if (geo.centroid) { lx = geo.centroid[0]; ly = geo.centroid[1]; }
              else { lx = pts.reduce((s, p) => s + p[0], 0) / pts.length; ly = pts.reduce((s, p) => s + p[1], 0) / pts.length; }
              const fs = viewBox.w * 0.022;
              const isSelected = el.element_id === selectedElementId;
              // counter-flip: the parent group flips Y, so we place text at (lx, ly)
              // and apply scale(1,-1) around that point so text is upright
              return (
                <text key={'lbl-' + el.id}
                  x={lx} y={ly}
                  textAnchor="middle" dominantBaseline="middle"
                  fontSize={fs}
                  fill={isSelected ? '#f97316' : '#334155'}
                  fontFamily="ui-monospace, monospace"
                  fontWeight={isSelected ? 'bold' : 'normal'}
                  transform={`scale(1,-1) translate(0,${-2 * ly})`}
                  style={{ userSelect: 'none', pointerEvents: 'none' }}>
                  {el.element_id}
                </text>
              );
            })}
          </g>
        </svg>
      )}
    </div>
  );
};

export default SVGViewer;
