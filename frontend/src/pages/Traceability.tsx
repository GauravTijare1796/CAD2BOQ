import Measurement from '../components/Measurement';
import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { TraceabilityResponse, TraceabilityItem } from '../types';
import { ArrowLeft, GitBranch, Box, Search, Ruler, Calculator, Database } from 'lucide-react';
import ConfidenceBadge from '../components/ConfidenceBadge';
import StatusBadge from '../components/StatusBadge';

const TraceabilityCard: React.FC<{ item: TraceabilityItem }> = ({ item }) => {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 flex flex-col md:flex-row gap-6 relative overflow-hidden">
      {/* Decorative vertical line connecting steps on desktop */}
      <div className="hidden md:block absolute left-[22%] top-6 bottom-6 w-0.5 bg-slate-100 z-0"></div>
      <div className="hidden md:block absolute left-[48%] top-6 bottom-6 w-0.5 bg-slate-100 z-0"></div>
      <div className="hidden md:block absolute left-[74%] top-6 bottom-6 w-0.5 bg-slate-100 z-0"></div>

      {/* Step 1: CAD Source */}
      <div className="flex-1 relative z-10 bg-slate-50 p-4 rounded-lg border border-slate-100">
        <div className="flex items-center gap-2 text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">
          <Box className="w-4 h-4 text-slate-500" /> 1. CAD Entity
        </div>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between border-b border-slate-200 pb-1">
            <span className="text-slate-500">Handle ID:</span>
            <span className="font-mono text-slate-800">{item.source_entity_id || 'Virtual'}</span>
          </div>
          <div className="flex justify-between border-b border-slate-200 pb-1">
            <span className="text-slate-500">Type:</span>
            <span className="font-mono text-slate-800">{item.source_entity_type || 'Multiple'}</span>
          </div>
          <div className="flex justify-between pb-1">
            <span className="text-slate-500">Layer:</span>
            <span className="font-mono text-slate-800">{item.layer || 'N/A'}</span>
          </div>
        </div>
      </div>

      {/* Step 2: Detection & Measurement */}
      <div className="flex-1 relative z-10 bg-blue-50/30 p-4 rounded-lg border border-blue-100/50">
        <div className="flex justify-between items-start mb-4">
          <div className="flex items-center gap-2 text-xs font-bold text-blue-500 uppercase tracking-wider">
            <Search className="w-4 h-4" /> 2. Detection
          </div>
          <ConfidenceBadge confidence={item.confidence} />
        </div>
        <div className="space-y-3">
          <div>
            <span className="inline-block px-2 py-0.5 bg-blue-100 text-blue-800 text-xs font-bold rounded uppercase mb-1">
              {item.element_type}
            </span>
            <span className="text-xs text-slate-500 ml-2 font-mono">{item.element_id}</span>
          </div>
          <div className="text-xs text-slate-600 bg-white p-2 rounded border border-slate-100 shadow-sm">
            Method: <strong className="text-slate-800">{item.detection_method}</strong>
          </div>
          <div className="pt-2 border-t border-blue-100">
            <div className="text-[10px] text-slate-400 font-bold uppercase mb-1 flex items-center gap-1"><Ruler className="w-3 h-3" /> Measurements</div>
            <div className="text-xs font-mono text-slate-700">
              {Object.entries(item.measurements).filter(([k]) => k !== 'value_unit').map(([k, v]) => (
                <div key={k} className="flex justify-between">
                  <span>{k}:</span> <span><Measurement name={k} value={v} sources={item.properties.measurement_sources} units={{value: item.measurements.value_unit}} /></span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Step 3: Math / Formula */}
      <div className="flex-1 relative z-10 bg-purple-50/30 p-4 rounded-lg border border-purple-100/50">
        <div className="flex items-center gap-2 text-xs font-bold text-purple-500 uppercase tracking-wider mb-4">
          <Calculator className="w-4 h-4" /> 3. Calculation
        </div>
        {item.formula ? (
          <div className="space-y-3 text-sm">
            <div className="text-xs text-slate-500">Formula Used:</div>
            <div className="font-mono bg-purple-900 text-purple-100 p-2 rounded text-xs overflow-x-auto whitespace-nowrap">
              {item.formula}
            </div>
            <div className="text-xs text-slate-500 mt-2">Evaluation:</div>
            <div className="font-mono bg-white p-2 border border-purple-200 rounded text-xs text-slate-800">
              {item.formula_expression || 'N/A'}
            </div>
          </div>
        ) : (
          <div className="text-sm text-slate-400 italic h-full flex items-center justify-center">
            Direct mapping (No formula)
          </div>
        )}
      </div>

      {/* Step 4: BOQ Output */}
      <div className="flex-1 relative z-10 bg-green-50/30 p-4 rounded-lg border border-green-100/50 flex flex-col">
        <div className="flex items-center gap-2 text-xs font-bold text-green-600 uppercase tracking-wider mb-4">
          <Database className="w-4 h-4" /> 4. BOQ Item
        </div>
        
        <div className="flex-1 flex flex-col justify-center items-center text-center p-3 bg-white rounded-lg shadow-sm border border-green-200 mb-3">
          <div className="text-3xl font-bold text-slate-900 font-mono mb-1">
            {item.quantity !== null ? item.quantity.toFixed(2) : '-'}
          </div>
          <div className="text-xs font-medium text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
            {item.unit || 'units'}
          </div>
        </div>

        <div className="text-xs text-slate-600 text-center line-clamp-2" title={item.boq_description || ''}>
          {item.boq_item_sr_no ? `Maps to BOQ Item #${item.boq_item_sr_no}` : 'Not mapped to BOQ yet'}
        </div>
      </div>
    </div>
  );
};

const Traceability: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [data, setData] = useState<TraceabilityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [typeFilter, setTypeFilter] = useState<string>('all');

  useEffect(() => {
    if (!id) return;
    const loadTraceability = async () => {
      try {
        const res = await apiClient.getTraceability(Number(id));
        setData(res.data);
      } catch (error) {
        console.error('Failed to load traceability', error);
      } finally {
        setLoading(false);
      }
    };
    loadTraceability();
  }, [id]);

  if (loading) return <div className="p-12 flex justify-center"><div className="w-10 h-10 border-4 border-slate-200 border-t-blue-600 rounded-full animate-spin"></div></div>;
  if (!data) return <div className="p-12 text-center text-slate-500">Failed to load Traceability report.</div>;

  const types = ['all', ...Array.from(new Set(data.items.map(i => i.element_type)))];
  const filteredItems = typeFilter === 'all' ? data.items : data.items.filter(i => i.element_type === typeFilter);

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <button onClick={() => navigate(`/drawing/${id}`)} className="flex items-center gap-2 text-slate-500 hover:text-slate-800 mb-6 transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back to Drawing
      </button>

      <div className="mb-8">
        <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-3 mb-2">
          <GitBranch className="w-8 h-8 text-purple-600" /> Full Traceability Chain
        </h1>
        <p className="text-slate-600 text-lg">Every number in the BOQ is mathematically traceable to the source CAD file.</p>
        <p className="text-slate-500 text-sm mt-1">Proof of Deterministic Analysis — No Black Box AI.</p>
      </div>

      <div className="mb-6 flex gap-2">
        {types.map(t => (
          <button
            key={t}
            onClick={() => setTypeFilter(t)}
            className={`px-4 py-1.5 rounded-full text-sm font-medium capitalize transition-colors border ${
              typeFilter === t 
                ? 'bg-purple-600 text-white border-purple-700 shadow-sm' 
                : 'bg-white text-slate-600 border-slate-300 hover:bg-slate-50'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      <div className="space-y-6">
        {filteredItems.map((item, idx) => (
          <TraceabilityCard key={idx} item={item} />
        ))}
        {filteredItems.length === 0 && (
          <div className="text-center p-12 bg-white rounded-xl border border-slate-200 text-slate-500">
            No items found for the selected filter.
          </div>
        )}
      </div>
    </div>
  );
};

export default Traceability;
