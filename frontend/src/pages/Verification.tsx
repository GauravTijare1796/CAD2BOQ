import Measurement from '../components/Measurement';
import UnitSelector from '../components/UnitSelector';
import ValidationPanel, { FlagBadges } from '../components/ValidationPanel';
import type { ValidationFlagItem } from '../types';
import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { Element, Drawing } from '../types';
import StatusBadge from '../components/StatusBadge';
import ConfidenceBadge from '../components/ConfidenceBadge';
import ElementEditor from '../components/ElementEditor';
import { ArrowLeft, CheckCircle2, XCircle, Edit3, Filter, Layers, Zap } from 'lucide-react';

const Verification: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [drawing, setDrawing] = useState<Drawing | null>(null);
  const [elements, setElements] = useState<Element[]>([]);
  const [filter, setFilter] = useState<'all' | 'pending' | 'verified' | 'rejected'>('all');
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [notice, setNotice] = useState('');
  const [validationFlags,setValidationFlags] = useState<ValidationFlagItem[]>([]);

  useEffect(() => {
    if (!id) return;
    const loadData = async () => {
      try {
        const [docRes, elRes] = await Promise.all([
          apiClient.getDrawing(Number(id)),
          apiClient.getElements(Number(id))
        ]);
        setDrawing(docRes.data);
        setElements(elRes.data.elements);
      } catch (error) {
        console.error('Failed to load verification data', error);
      } finally {
        setLoading(false);
      }
    };
    loadData();
  }, [id]);

  const handleVerify = async (elId: number) => {
    setActionLoading(elId);
    try {
      await apiClient.verifyElement(elId);
      setElements(elements.map(e => e.id === elId ? { ...e, verification_status: 'verified' } : e));
    } catch (error) {
      console.error('Failed to verify', error);
    } finally {
      setActionLoading(null);
    }
  };

  const handleReject = async (elId: number) => {
    const reason = window.prompt("Rejection Reason:");
    if (reason === null) return;
    
    setActionLoading(elId);
    try {
      await apiClient.rejectElement(elId, reason || 'Manually rejected');
      setElements(elements.map(e => e.id === elId ? { ...e, verification_status: 'rejected', rejection_reason: reason } : e));
    } catch (error) {
      console.error('Failed to reject', error);
    } finally {
      setActionLoading(null);
    }
  };

  const handleVerifyAllPending = async () => {
    const pendingIds = elements.filter(e => e.verification_status === 'pending').map(e => e.id);
    if (!pendingIds.length) return;
    
    if (!window.confirm(`Are you sure you want to verify all ${pendingIds.length} pending elements?`)) return;

    for (const elId of pendingIds) {
      try {
        await apiClient.verifyElement(elId);
        setElements(prev => prev.map(e => e.id === elId ? { ...e, verification_status: 'verified' } : e));
      } catch (error) {
        console.error('Failed to verify', elId);
      }
    }
  };

  const filteredElements = elements.filter(e => filter === 'all' || e.verification_status === filter);
  
  const pendingCount = elements.filter(e => e.verification_status === 'pending').length;
  const verifiedCount = elements.filter(e => e.verification_status === 'verified').length;

  if (loading) return <div className="p-12 flex justify-center"><div className="w-10 h-10 border-4 border-slate-200 border-t-blue-600 rounded-full animate-spin"></div></div>;

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <button onClick={() => navigate(`/drawing/${id}/boq`)} className="float-right px-4 py-2 bg-indigo-100 rounded">Review / generate BOQ</button>
      {drawing && <UnitSelector drawing={drawing} onSaved={async () => {
        const [doc, els] = await Promise.all([apiClient.getDrawing(Number(id)), apiClient.getElements(Number(id))]);
        setDrawing(doc.data); setElements(els.data.elements); setEditing(null);
      }} />}
      {notice && <p role="status" className="mb-4 p-3 bg-amber-50 text-amber-900">{notice}</p>}
      {drawing && <ValidationPanel drawingId={Number(id)} revision={drawing.updated_at+JSON.stringify(elements.map(e=>[e.id,e.type,e.verification_status,e.measurements]))} onFlagsLoaded={setValidationFlags} onReprocessed={async()=>{
        const [doc,els]=await Promise.all([apiClient.getDrawing(Number(id)),apiClient.getElements(Number(id))]);
        setDrawing(doc.data);setElements(els.data.elements);setEditing(null);setNotice('Detection rerun; review all elements and reassign openings.');
      }} />}
      <button onClick={() => navigate(`/drawing/${id}`)} className="flex items-center gap-2 text-slate-500 hover:text-slate-800 mb-6 transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back to Drawing
      </button>

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 mb-8 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 mb-1">Element Verification</h1>
          <p className="text-slate-500 text-sm">Review and approve detected elements before BOQ generation</p>
        </div>
        
        <div className="flex flex-col items-end gap-2">
          <div className="text-sm text-slate-600">
            <strong className="text-slate-900">{verifiedCount}</strong> of <strong className="text-slate-900">{elements.length}</strong> verified
          </div>
          <div className="w-64 bg-slate-100 rounded-full h-2.5 overflow-hidden">
            <div className="bg-green-500 h-2.5 rounded-full transition-all duration-500" style={{ width: `${(verifiedCount / Math.max(1, elements.length)) * 100}%` }}></div>
          </div>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row justify-between items-center gap-4 mb-6">
        <div className="flex bg-white rounded-lg border border-slate-200 p-1 shadow-sm">
          {[
            { id: 'all', label: 'All Elements' },
            { id: 'pending', label: `Pending (${pendingCount})` },
            { id: 'verified', label: 'Verified' },
            { id: 'rejected', label: 'Rejected' }
          ].map(f => (
            <button
              key={f.id}
              onClick={() => setFilter(f.id as any)}
              className={`px-4 py-1.5 text-sm font-medium rounded-md transition-colors ${
                filter === f.id ? 'bg-slate-100 text-slate-900 shadow-sm' : 'text-slate-500 hover:text-slate-700 hover:bg-slate-50'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
        
        {pendingCount > 0 && (
          <button 
            onClick={handleVerifyAllPending}
            className="px-4 py-2 bg-indigo-50 text-indigo-700 hover:bg-indigo-100 border border-indigo-200 rounded-lg text-sm font-medium flex items-center gap-2 transition-colors"
          >
            <CheckCircle2 className="w-4 h-4" /> Verify All Pending
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredElements.map(el => (
          <div key={el.id} className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">
            <div className="px-5 py-4 border-b border-slate-100 bg-slate-50/50 flex justify-between items-start">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <span className={`px-2 py-0.5 text-xs font-bold rounded uppercase ${
                    el.type === 'wall' ? 'bg-slate-200 text-slate-700' :
                    el.type === 'door' ? 'bg-blue-100 text-blue-700' :
                    el.type === 'window' ? 'bg-emerald-100 text-emerald-700' :
                    'bg-purple-100 text-purple-700'
                  }`}>
                    {el.type}
                  </span>
                  <span className="text-xs font-mono text-slate-400">{el.element_id}</span>
                </div>
                <div className="flex items-center gap-3 mt-2 text-xs text-slate-500">
                  <span className="flex items-center gap-1"><Layers className="w-3 h-3" /> {el.layer || '0'}</span>
                  <span className="flex items-center gap-1"><Zap className="w-3 h-3" /> {el.detection_method}</span>
                </div>
              </div>
              <StatusBadge status={el.verification_status} />
            </div>

            <div className="p-5 flex-1">
              <FlagBadges flags={validationFlags} elementId={el.element_id}/>
              {el.properties.room_label && <p className="font-semibold">Room: {el.properties.room_label}</p>}
              <div className="mb-4">
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Rule match score</div>
                <ConfidenceBadge confidence={el.confidence} />
              </div>

              <div>
                <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Measurements</div>
                <div className="grid grid-cols-2 gap-y-2 text-sm">
                  {Object.entries(el.measurements || {}).filter(([k]) => k !== 'value_unit').map(([k, v]) => (
                    <div key={k} className="flex flex-col">
                      <span className="text-slate-500 text-xs capitalize">{k}</span>
                      <span className="font-medium text-slate-900 font-mono">
                        <Measurement name={k} value={v} sources={el.properties.measurement_sources} units={{value: el.measurements.value_unit}} />
                      </span>
                    </div>
                  ))}
                  {(!el.measurements || Object.keys(el.measurements).length === 0) && (
                    <span className="text-slate-400 text-xs italic">No measurements extracted</span>
                  )}
                </div>
              </div>

              {el.verification_status === 'rejected' && el.rejection_reason && (
                <div className="mt-4 p-2 bg-red-50 border border-red-100 rounded text-xs text-red-700">
                  <strong>Reason:</strong> {el.rejection_reason}
                </div>
              )}
            </div>

            {editing === el.id && <ElementEditor element={el} onCancel={() => setEditing(null)} onSaved={updated => {
              setElements(prev => prev.map(e => e.id === updated.id ? updated : e));
              setEditing(null);
              setNotice('Changes saved. BOQ out of date - regenerate.');
            }} />}
            <div className="p-3 bg-slate-50 border-t border-slate-100 grid grid-cols-2 gap-2">
              <button onClick={() => setEditing(el.id)} disabled={actionLoading !== null} className="col-span-2 py-2 border rounded bg-white">Edit measurements</button>
              <button 
                onClick={() => handleVerify(el.id)}
                disabled={actionLoading === el.id || el.verification_status === 'verified'}
                className={`py-2 flex items-center justify-center gap-1.5 rounded-lg text-sm font-medium transition-colors ${
                  el.verification_status === 'verified' 
                    ? 'bg-green-100 text-green-700 cursor-not-allowed opacity-50' 
                    : 'bg-white border border-slate-200 text-slate-700 hover:bg-green-50 hover:text-green-700 hover:border-green-200'
                }`}
              >
                {actionLoading === el.id ? <span className="w-4 h-4 border-2 border-slate-300 border-t-slate-700 rounded-full animate-spin"></span> : <CheckCircle2 className="w-4 h-4" />}
                {el.verification_status === 'verified' ? 'Verified' : 'Verify'}
              </button>
              
              <button 
                onClick={() => handleReject(el.id)}
                disabled={actionLoading === el.id || el.verification_status === 'rejected'}
                className={`py-2 flex items-center justify-center gap-1.5 rounded-lg text-sm font-medium transition-colors ${
                  el.verification_status === 'rejected' 
                    ? 'bg-red-100 text-red-700 cursor-not-allowed opacity-50' 
                    : 'bg-white border border-slate-200 text-slate-700 hover:bg-red-50 hover:text-red-700 hover:border-red-200'
                }`}
              >
                <XCircle className="w-4 h-4" /> Reject
              </button>
            </div>
          </div>
        ))}
      </div>

      {filteredElements.length === 0 && (
        <div className="text-center p-12 bg-white rounded-xl border border-slate-200">
          <Filter className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <p className="text-slate-500 font-medium">No elements found matching the current filter.</p>
        </div>
      )}
    </div>
  );
};

export default Verification;
