import React, { useState } from 'react';
import { apiClient } from '../api';
import type { Drawing } from '../types';

export default function UnitSelector({ drawing, onSaved }: { drawing: Drawing; onSaved: () => void | Promise<void> }) {
  const [unit, setUnit] = useState(['mm', 'cm', 'm', 'ft'].includes(drawing.unit) ? drawing.unit : 'm');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  if (drawing.status !== 'processed') return null;
  return <div className="mb-4 p-4 bg-amber-50 border border-amber-200 rounded" role="status">
    <p>{drawing.unit_confident ? `Drawing units: ${drawing.unit} (${drawing.unit_source}).` : 'Drawing units unknown: metres assumed provisionally. Confirm units before final BOQ.'}</p>
    <p className="text-sm">Changing units reruns detection and resets all reviews and measurement edits.</p>
    <label>Drawing units <select aria-label="Drawing units" value={unit} disabled={busy} onChange={e => setUnit(e.target.value)} className="m-2 border rounded">
      {['mm', 'cm', 'm', 'ft'].map(u => <option key={u}>{u}</option>)}
    </select></label>
    <button disabled={busy} className="border px-3 py-1 rounded bg-white" onClick={async () => {
      if (!window.confirm('Rerun detection and reset all reviews and measurement edits?')) return;
      setBusy(true); setMessage('');
      try {
        const response = await apiClient.selectUnit(drawing.id, unit);
        setMessage(response.data.warning);
        await onSaved();
      } catch { setMessage('Could not save units. Retry after checking the drawing.'); }
      finally { setBusy(false); }
    }}>{busy ? 'Saving…' : 'Confirm units and reprocess'}</button>
    {message && <p>{message}</p>}
  </div>;
}
