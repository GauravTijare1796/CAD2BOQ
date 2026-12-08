import React, { useEffect, useState } from 'react';
import axios from 'axios';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { BOQResponse } from '../types';

export default function BOQView() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [data, setData] = useState<BOQResponse | null>(null);
  const [pending, setPending] = useState<string[]>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const showError = (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const body = error.response?.data;
      setPending(body?.pending_element_ids || []);
      setError(typeof body?.detail === 'string' ? body.detail : 'Could not load BOQ. Please retry.');
    } else setError('Could not load BOQ. Please retry.');
  };
  const load = async () => {
    setLoading(true); setError(''); setPending([]);
    try { setData((await apiClient.getBOQ(Number(id))).data); }
    catch (error) { setData(null); showError(error); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, [id]);
  const generate = async () => {
    setBusy(true); setError(''); setPending([]);
    try { setData((await apiClient.generateBOQ(Number(id))).data); }
    catch (error) { showError(error); }
    finally { setBusy(false); }
  };
  const download = async () => {
    setBusy(true); setError('');
    try {
      const response = await apiClient.exportExcel(Number(id));
      const url = URL.createObjectURL(response.data);
      const link = document.createElement('a');
      link.href = url; link.download = `${data?.drawing_name || 'BOQ'}.xlsx`;
      document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url);
    } catch (error) {
      if (axios.isAxiosError(error) && error.response?.data instanceof Blob) {
        try { error.response.data = JSON.parse(await error.response.data.text()); } catch { /* retain generic error */ }
      }
      showError(error);
      // Another review action may have invalidated this screen; reload current state.
      try { setData((await apiClient.getBOQ(Number(id))).data); } catch { setData(null); }
    } finally { setBusy(false); }
  };
  return <main className="p-8 max-w-7xl mx-auto space-y-5">
    <button onClick={() => navigate(`/drawing/${id}`)} className="text-blue-700 underline">Back to Drawing</button>
    <h1 className="text-3xl font-bold">Bill of Quantities</h1>
    {data && <p>Drawing: <strong>{data.drawing_name}</strong></p>}
    <div className="flex gap-3 flex-wrap">
      <button onClick={() => navigate(`/drawing/${id}/verify`)} className="px-4 py-2 border rounded">Go to Verification</button>
      <button onClick={() => navigate(`/drawing/${id}/traceability`)} className="px-4 py-2 border rounded">Traceability Report</button>
      <button onClick={load} disabled={busy || loading} className="px-4 py-2 border rounded disabled:opacity-50">Refresh status</button>
    </div>
    {loading && <p role="status">Loading BOQ…</p>}
    {error && <div role="alert" className="p-4 bg-amber-50 border border-amber-300 rounded">
      <p className="font-semibold">{pending.length ? `${pending.length} elements still need review` : error}</p>
      {pending.length > 0 && <><p className="text-sm mt-2">{pending.join(', ')}</p>
        <button onClick={() => navigate(`/drawing/${id}/verify`)} className="mt-3 text-blue-700 underline">Review pending elements</button></>}
    </div>}
    {data && <>
      {data.boq_stale && <div role="status" className="p-4 bg-amber-50 border border-amber-300 rounded">
        <strong>BOQ out of date - regenerate</strong>
        <p>Stored quantities below are from the previous generation. Export is blocked until regeneration.</p>
      </div>}
      <div className="flex gap-3">
        <button onClick={generate} disabled={busy || pending.length > 0} className="px-4 py-2 rounded bg-blue-700 text-white disabled:opacity-50">
          {busy ? 'Working…' : data.boq_stale ? 'Generate / regenerate BOQ' : 'Regenerate BOQ'}
        </button>
        <button onClick={download} disabled={busy || data.boq_stale || pending.length > 0}
          className="px-4 py-2 rounded bg-green-700 text-white disabled:opacity-50">Export to Excel</button>
      </div>
      <div className="overflow-auto bg-white border rounded">
        <table className="w-full text-left">
          <thead className="bg-slate-100"><tr>{['Sr. No.', 'Description of Work', 'Unit', 'Quantity', 'Rate', 'Amount'].map(label => <th key={label} className="p-3">{label}</th>)}</tr></thead>
          <tbody>{data.items.map(item => <tr key={item.id} className="border-t">
            <td className="p-3">{item.sr_no}</td><td className="p-3">{item.description}<p className="text-xs text-slate-500">Sources: {item.source_element_ids.join(', ')}</p></td>
            <td className="p-3">{item.unit}</td><td className="p-3 font-mono">{item.quantity.toFixed(4)}</td>
            <td className="p-3">Not configured</td><td className="p-3">Not configured</td>
          </tr>)}</tbody>
        </table>
        {data.items.length === 0 && <p className="p-5">No stored BOQ items. Generate after completing review. Rejected elements are excluded.</p>}
      </div>
    </>}
  </main>;
}
