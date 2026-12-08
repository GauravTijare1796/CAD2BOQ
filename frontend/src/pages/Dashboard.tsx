import React, { useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { Drawing } from '../types';
import {
  FileText, Layers, CheckCircle2, Table as TableIcon,
  Upload, Sparkles, ChevronRight, Pencil, Trash2, Check, X
} from 'lucide-react';

const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const [drawings, setDrawings] = useState<Drawing[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isDemoLoading, setIsDemoLoading] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState('');
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const editInputRef = useRef<HTMLInputElement>(null);

  const fetchDrawings = async () => {
    try {
      const response = await apiClient.getDrawings();
      setDrawings(response.data.drawings);
    } catch (error) {
      console.error('Failed to fetch drawings', error);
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
      const response = await apiClient.processSample();
      navigate('/drawing/' + response.data.id);
    } catch (error) {
      console.error('Failed to process sample', error);
      alert('Failed to load sample drawing.');
    } finally {
      setIsDemoLoading(false);
    }
  };

  const startEdit = (e: React.MouseEvent, d: Drawing) => {
    e.stopPropagation();
    setEditingId(d.id);
    setEditName(d.name);
  };

  const cancelEdit = (e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(null);
    setEditName('');
  };

  const saveEdit = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!editName.trim() || editingId === null) return;
    try {
      const res = await apiClient.renameDrawing(editingId, editName.trim());
      setDrawings(prev => prev.map(d => d.id === editingId ? res.data : d));
    } catch (err) {
      console.error('Rename failed', err);
    } finally {
      setEditingId(null);
      setEditName('');
    }
  };

  const handleEditKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') saveEdit(e as any);
    if (e.key === 'Escape') { setEditingId(null); setEditName(''); }
  };

  const startDelete = (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    setDeletingId(id);
  };

  const cancelDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    setDeletingId(null);
  };

  const confirmDelete = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    try {
      await apiClient.deleteDrawing(id);
      setDrawings(prev => prev.filter(d => d.id !== id));
    } catch (err) {
      console.error('Delete failed', err);
    } finally {
      setDeletingId(null);
    }
  };

  const totalElements = drawings.reduce((sum, d) => sum + (d.total_elements || 0), 0);
  const totalVerified = drawings.reduce((sum, d) => sum + (d.verified_elements || 0), 0);
  const completedDrawings = drawings.filter(d => d.status === 'processed').length;

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <header className="mb-8 flex justify-between items-end">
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
            Try Sample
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

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        {[
          { label: 'Total Drawings', value: drawings.length, icon: FileText, color: 'text-blue-600', bg: 'bg-blue-100' },
          { label: 'Elements Detected', value: totalElements, icon: Layers, color: 'text-purple-600', bg: 'bg-purple-100' },
          { label: 'Verified Elements', value: totalVerified, icon: CheckCircle2, color: 'text-green-600', bg: 'bg-green-100' },
          { label: 'BOQs Generated', value: completedDrawings, icon: TableIcon, color: 'text-amber-600', bg: 'bg-amber-100' },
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
          <table className="w-full text-left">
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
                      <div className="flex items-center gap-2">
                        <input
                          ref={editInputRef}
                          value={editName}
                          onChange={e => setEditName(e.target.value)}
                          onKeyDown={handleEditKeyDown}
                          className="flex-1 px-2 py-1 text-sm border border-blue-400 rounded focus:outline-none focus:ring-2 focus:ring-blue-400"
                        />
                        <button onClick={saveEdit} className="p-1 text-green-600 hover:bg-green-50 rounded">
                          <Check className="w-4 h-4" />
                        </button>
                        <button onClick={cancelEdit} className="p-1 text-slate-500 hover:bg-slate-100 rounded">
                          <X className="w-4 h-4" />
                        </button>
                      </div>
                    ) : (
                      <div>
                        <div className="font-medium text-slate-900">{d.name}</div>
                        <div className="text-xs text-slate-500">{d.filename}</div>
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
                        <button onClick={(e) => confirmDelete(e, d.id)} className="px-2 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700">Yes</button>
                        <button onClick={cancelDelete} className="px-2 py-1 text-xs bg-slate-100 text-slate-600 rounded hover:bg-slate-200">No</button>
                      </div>
                    ) : (
                      <div className="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={(e) => startEdit(e, d)}
                          className="p-2 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                          title="Rename"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                        <button
                          onClick={(e) => startDelete(e, d.id)}
                          className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                          title="Delete"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                        <ChevronRight className="w-5 h-5 text-slate-300 group-hover:text-blue-500 ml-1" />
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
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
            { step: '3', title: 'Verify', desc: 'Review the detections with 100% mathematical confidence.' },
            { step: '4', title: 'Generate BOQ', desc: 'Export an accurate Bill of Quantities to Excel.' },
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
