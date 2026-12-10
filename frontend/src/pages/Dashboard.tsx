import { useAuth } from '../AuthContext';
import React, { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { Drawing } from '../types';
import {
  FileText, Layers, CheckCircle2, Table as TableIcon,
  Upload, Sparkles, Pencil, Trash2, Check, X
} from 'lucide-react';

export function DrawingActions({ drawing, onRename, onDelete, disabled = false }: {
  drawing: Drawing;
  onRename: (event: React.MouseEvent, drawing: Drawing) => void;
  onDelete: (event: React.MouseEvent, id: number) => void;
  disabled?: boolean;
}) {
  return <div className="flex flex-wrap items-center justify-end gap-2">
    <button type="button" disabled={disabled} aria-label={`Rename ${drawing.name}`} onClick={event => onRename(event, drawing)}
      className="inline-flex items-center gap-1 px-3 py-2 text-sm text-blue-700 bg-blue-50 border border-blue-200 rounded-lg hover:bg-blue-100 disabled:opacity-40">
      <Pencil className="w-4 h-4" />Rename
    </button>
    <button type="button" disabled={disabled} aria-label={`Delete ${drawing.name}`} onClick={event => onDelete(event, drawing.id)}
      className="inline-flex items-center gap-1 px-3 py-2 text-sm text-red-700 border border-red-200 rounded-lg hover:bg-red-50 disabled:opacity-40">
      <Trash2 className="w-4 h-4" />Delete
    </button>
  </div>;
}

const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const auth = useAuth();
  const [drawings, setDrawings] = useState<Drawing[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isDemoLoading, setIsDemoLoading] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState('');
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [isSavingName, setIsSavingName] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [actionError, setActionError] = useState('');
  const [notice, setNotice] = useState('');
  const editInputRef = useRef<HTMLInputElement>(null);

  const fetchDrawings = async () => {
    try {
      const response = await apiClient.getDrawings();
      setDrawings(response.data.drawings);
    } catch (error) {
      setActionError('Could not load your drawings. Refresh to retry.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => { fetchDrawings(); }, []);

  useEffect(() => {
    if (editingId !== null) editInputRef.current?.focus();
  }, [editingId]);

  const handleTrySample = async () => {
    setIsDemoLoading(true);
    try {
      if (!auth.user?.is_demo) {
        if (!window.confirm('Switch to the shared demo account? Your private drawings remain in your account.')) return;
        await auth.tryDemo();
      }
      const response = await apiClient.processSample();
      navigate('/drawing/' + response.data.id);
    } catch (error) {
      console.error('Failed to process sample', error);
      setActionError('Could not load the shared demo. Please retry.');
    } finally {
      setIsDemoLoading(false);
    }
  };

  const startEdit = (e: React.MouseEvent, d: Drawing) => {
    e.stopPropagation();
    setActionError(''); setNotice('');
    setEditingId(d.id);
    setEditName(d.name);
  };

  const cancelEdit = (e: React.SyntheticEvent) => {
    e.stopPropagation();
    if (isSavingName) return;
    setEditingId(null);
    setEditName(''); setActionError('');
  };

  const saveEdit = async (event: React.SyntheticEvent) => {
    event.stopPropagation();
    if (editingId === null || isSavingName) return;
    if (!editName.trim()) { setActionError('Enter a drawing name before saving.'); return; }
    setIsSavingName(true); setActionError(''); setNotice('');
    try {
      const result = await apiClient.renameDrawing(editingId, editName.trim());
      setDrawings(current => current.map(drawing => drawing.id === editingId ? result.data : drawing));
      setEditingId(null); setEditName(''); setNotice('Drawing name saved.');
    } catch { setActionError('Could not save the name. Your edit is still open; please retry.'); }
    finally { setIsSavingName(false); }
  };
  const handleEditKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter') { event.preventDefault(); void saveEdit(event); }
    if (event.key === 'Escape') { event.preventDefault(); cancelEdit(event); }
  };

  const startDelete = (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    setActionError(''); setNotice(''); setDeletingId(id);
  };

  const cancelDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (isDeleting) return;
    setDeletingId(null); setActionError('');
  };

  const confirmDelete = async (event: React.MouseEvent, id: number) => {
    event.stopPropagation();
    if (isDeleting) return;
    setIsDeleting(true); setActionError(''); setNotice('');
    try {
      await apiClient.deleteDrawing(id);
      setDrawings(current => current.filter(drawing => drawing.id !== id));
      setDeletingId(null); setNotice('Drawing deleted.');
    } catch { setActionError('Could not delete the drawing. Please retry or cancel.'); }
    finally { setIsDeleting(false); }
  };

  const totalElements = drawings.reduce((sum, d) => sum + (d.total_elements || 0), 0);
  const totalVerified = drawings.reduce((sum, d) => sum + (d.verified_elements || 0), 0);
  const completedDrawings = drawings.filter(d => d.status === 'processed').length;

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <header className="mb-8 flex flex-wrap gap-4 justify-between items-end">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 tracking-tight">Dashboard</h1>
          <p className="text-slate-500 mt-1">Overview of your CAD to BOQ projects</p>
        </div>
        <div className="flex gap-4">
          <button
            onClick={handleTrySample}
            disabled={isDemoLoading}
            className="flex items-center gap-2 px-4 py-2 bg-slate-100 text-slate-700 hover:bg-slate-200 font-medium rounded-lg transition-colors border border-slate-300 shadow-sm"
          >
            {isDemoLoading
              ? <span className="w-5 h-5 border-2 border-slate-400 border-t-slate-700 rounded-full animate-spin"></span>
              : <Sparkles className="w-5 h-5 text-amber-500" />}
            Try demo
          </button>
          <button
            onClick={() => navigate('/new')}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition-colors shadow-sm"
          >
            <Upload className="w-5 h-5" />
            Upload Drawing
          </button>
        </div>
      </header>

      {auth.user?.is_demo && <button className="mb-4 border rounded px-3 py-2" disabled={isDemoLoading} onClick={async () => {
        if (!window.confirm('Reset the shared demo sample? All demo visitors see this reset.')) return;
        setIsDemoLoading(true);
        try { await apiClient.resetDemo(); await fetchDrawings(); }
        catch { alert('Demo reset failed. Please retry.'); }
        finally { setIsDemoLoading(false); }
      }}>Reset shared demo sample</button>}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        {[
          { label: 'Total Drawings', value: drawings.length, icon: FileText, color: 'text-blue-600', bg: 'bg-blue-100' },
          { label: 'Elements Detected', value: totalElements, icon: Layers, color: 'text-purple-600', bg: 'bg-purple-100' },
          { label: 'Verified Elements', value: totalVerified, icon: CheckCircle2, color: 'text-green-600', bg: 'bg-green-100' },
          { label: 'Processed Drawings', value: completedDrawings, icon: TableIcon, color: 'text-amber-600', bg: 'bg-amber-100' },
        ].map((stat, i) => (
          <div key={i} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex items-center gap-4">
            <div className={'p-4 rounded-lg ' + stat.bg}>
              <stat.icon className={'w-8 h-8 ' + stat.color} />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-500">{stat.label}</p>
              <p className="text-2xl font-bold text-slate-900">{stat.value}</p>
            </div>
          </div>
        ))}
      </div>

      {actionError && <p role="alert" className="mb-4 p-3 bg-red-50 border border-red-200 text-red-800 rounded-lg">{actionError}</p>}
      {notice && <p role="status" className="mb-4 p-3 bg-green-50 text-green-800 rounded-lg">{notice}</p>}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden mb-8">
        <div className="px-6 py-4 border-b border-slate-200">
          <h2 className="text-lg font-semibold text-slate-800">Recent Drawings</h2>
        </div>

        {isLoading ? (
          <div className="p-12 flex justify-center">
            <div className="w-8 h-8 border-4 border-slate-200 border-t-blue-600 rounded-full animate-spin"></div>
          </div>
        ) : drawings.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="w-12 h-12 text-slate-300 mx-auto mb-3" />
            <p className="text-slate-500 font-medium">No drawings uploaded yet.</p>
            <button onClick={() => navigate('/new')} className="mt-4 text-blue-600 font-medium hover:underline">
              Upload your first DXF
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto"><table className="w-full min-w-[720px] text-left">
            <thead className="bg-slate-50 text-slate-500 text-xs uppercase font-semibold">
              <tr>
                <th className="px-6 py-4">Name</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4">Elements</th>
                <th className="px-6 py-4">Date</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {drawings.map((d) => (
                <tr
                  key={d.id}
                  className="hover:bg-slate-50 transition-colors group cursor-pointer"
                  onClick={() => editingId !== d.id && deletingId !== d.id && navigate('/drawing/' + d.id)}
                >
                  <td className="px-6 py-4" onClick={e => e.stopPropagation()}>
                    {editingId === d.id ? (
                      <div className="flex flex-wrap items-center gap-2 min-w-[260px]">
                        <input
                          ref={editInputRef}
                          aria-label={`New name for ${d.name}`}
                          maxLength={200}
                          disabled={isSavingName}
                          value={editName}
                          onChange={e => setEditName(e.target.value)}
                          onKeyDown={handleEditKeyDown}
                          className="flex-1 min-w-0 px-2 py-2 text-sm border border-blue-400 rounded focus:outline-none focus:ring-2 focus:ring-blue-400"
                        />
                        <button type="button" onClick={saveEdit} disabled={isSavingName || !editName.trim()} className="inline-flex items-center gap-1 px-3 py-2 text-sm text-green-700 border border-green-200 rounded disabled:opacity-40">
                          <Check className="w-4 h-4" />{isSavingName ? 'Saving...' : 'Save'}
                        </button>
                        <button type="button" onClick={cancelEdit} disabled={isSavingName} className="inline-flex items-center gap-1 px-3 py-2 text-sm text-slate-600 border rounded disabled:opacity-40">
                          <X className="w-4 h-4" />Cancel
                        </button>
                      </div>
                    ) : (
                      <div>
                        <button type="button" onClick={() => navigate(`/drawing/${d.id}`)} className="block font-medium text-blue-800 hover:underline text-left max-w-[300px] break-words">{d.name}</button>
                        <div className="text-xs text-slate-500 max-w-[300px] break-all">{d.filename}</div>
                      </div>
                    )}
                  </td>

                  <td className="px-6 py-4">
                    <span className={'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ' + (
                      d.status === 'processed' ? 'bg-green-100 text-green-800' :
                      d.status === 'processing' ? 'bg-blue-100 text-blue-800' :
                      d.status === 'error' ? 'bg-red-100 text-red-800' :
                      'bg-slate-100 text-slate-800'
                    )}>
                      {d.status.charAt(0).toUpperCase() + d.status.slice(1)}
                    </span>
                  </td>

                  <td className="px-6 py-4 text-sm text-slate-600">{d.total_elements || '-'}</td>

                  <td className="px-6 py-4 text-sm text-slate-500">
                    {new Date(d.created_at).toLocaleDateString()}
                  </td>

                  <td className="px-6 py-4" onClick={e => e.stopPropagation()}>
                    {deletingId === d.id ? (
                      <div className="flex items-center justify-end gap-2">
                        <span className="text-xs text-red-600 font-medium">Delete?</span>
                        <button type="button" disabled={isDeleting} onClick={(e) => confirmDelete(e, d.id)} className="px-2 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700">{isDeleting ? 'Deleting...' : 'Delete'}</button>
                        <button type="button" disabled={isDeleting} onClick={cancelDelete} className="px-2 py-1 text-xs bg-slate-100 text-slate-600 rounded hover:bg-slate-200">Cancel</button>
                      </div>
                    ) : (
                      <DrawingActions drawing={d} onRename={startEdit} onDelete={startDelete}
                        disabled={isSavingName || isDeleting || editingId !== null || deletingId !== null} />
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table></div>
        )}
      </div>

      <div className="bg-gradient-to-r from-navy-900 to-navy-800 rounded-xl p-8 text-white shadow-md relative overflow-hidden">
        <div className="absolute top-0 right-0 w-64 h-64 bg-blue-500/10 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2"></div>
        <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
          <Layers className="w-5 h-5 text-blue-400" />
          How it works
        </h3>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 relative z-10">
          {[
            { step: '1', title: 'Upload DXF', desc: 'Upload your 2D CAD floor plan in DXF format.' },
            { step: '2', title: 'Detect Elements', desc: 'Our deterministic engine identifies walls, doors, and rooms.' },
            { step: '3', title: 'Verify', desc: 'Review rule matches, geometry and assumed measurements.' },
            { step: '4', title: 'Generate BOQ', desc: 'Review and export the Bill of Quantities to Excel.' },
          ].map((item, i) => (
            <div key={i} className="bg-white/5 border border-white/10 rounded-lg p-4">
              <div className="w-6 h-6 bg-blue-500 text-white rounded-full flex items-center justify-center text-xs font-bold mb-3">
                {item.step}
              </div>
              <h4 className="font-medium text-slate-100 text-sm mb-1">{item.title}</h4>
              <p className="text-xs text-slate-400">{item.desc}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
