import React from 'react';

export const measurementUnit = (key: string) => {
  if (key === 'count') return 'nos';
  if (key === 'area') return 'm²';
  if (key === 'volume') return 'm³';
  if (['length', 'width', 'height', 'thickness', 'perimeter', 'sill_height'].includes(key)) return 'm';
  if (key === 'value') return 'drawing units';
  return '';
};

export default function Measurement({ name, value, sources = {}, units = {} }: {
  name: string; value: unknown; sources?: Record<string, string>; units?: Record<string, string>;
}) {
  return <span>{typeof value === 'number' ? value.toFixed(3) : String(value)} {units[name] || measurementUnit(name)}
    <small className="block text-slate-500 font-sans">{sources[name] || 'provenance unavailable'}</small>
  </span>;
}
