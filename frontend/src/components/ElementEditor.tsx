import { measurementUnit } from './Measurement';
import React, { useState } from 'react';
import { apiClient } from '../api';
import type { Element } from '../types';

export default function ElementEditor({ element, onSaved, onCancel }: {
  element: Element; onSaved: (element: Element) => void; onCancel: () => void;
}) {
  const [measurements, setMeasurements] = useState<Record<string, number>>(
    Object.fromEntries(Object.entries(element.measurements).filter(([, value]) => typeof value === 'number'))
  );
  const [actor, setActor] = useState('demo_user');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const unit = measurementUnit;
  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true); setError('');
    try {
      const response = await apiClient.updateElement(element.id, { measurements, performed_by: actor });
      onSaved(response.data);
    } catch { setError('Could not save changes. Check your values and retry.'); }
    finally { setSaving(false); }
  };
  return <form onSubmit={save} className="p-4 border-t border-indigo-200 bg-indigo-50 space-y-3">
    <h3 className="font-semibold">Edit {element.element_id}</h3>
    <p className="text-xs">Saving records your review, recalculates quantities, and marks the BOQ out of date.</p>
    {Object.entries(measurements).map(([key, value]) => <label key={key} className="block text-sm">
      {key} ({key === 'value' ? element.measurements.value_unit || unit(key) : unit(key)})
      <small className="block text-slate-500">{element.properties.measurement_sources?.[key] || 'provenance unavailable'}</small>
      <input aria-label={`${element.element_id} ${key}`} type="number" min="0" step="any" required
        value={value} onChange={e => setMeasurements({ ...measurements, [key]: Number(e.target.value) })}
        className="block border rounded px-2 py-1 w-full" />
    </label>)}
    <label className="block text-sm">Performed by
      <input aria-label="Performed by" required value={actor} onChange={e => setActor(e.target.value)}
        className="block border rounded px-2 py-1 w-full" />
    </label>
    {error && <p role="alert" className="text-red-700">{error}</p>}
    <button disabled={saving} className="px-3 py-2 bg-indigo-700 text-white rounded disabled:opacity-50">{saving ? 'Saving…' : 'Save changes'}</button>
    <button type="button" disabled={saving} onClick={onCancel} className="ml-3 px-3 py-2 border rounded">Cancel</button>
  </form>;
}
