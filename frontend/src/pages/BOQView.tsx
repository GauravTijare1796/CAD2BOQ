import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { BOQResponse } from '../types';
import { ArrowLeft, Download, AlertTriangle, GitBranch, TableProperties } from 'lucide-react';

const BOQView: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [boqData, setBoqData] = useState<BOQResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    const fetchBOQ = async () => {
      try {
        const res = await apiClient.getBOQ(Number(id));
        setBoqData(res.data);
      } catch (error) {
        console.error('Failed to load BOQ', error);
      } finally {
        setLoading(false);
      }
    };
    fetchBOQ();
  }, [id]);

  const handleExport = async () => {
    if (!id) return;
    try {
      const response = await apiClient.exportExcel(Number(id));
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${boqData?.drawing_name || 'BOQ'}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      console.error('Export failed', error);
      alert('Failed to export BOQ');
    }
  };

  if (loading) return <div className="p-12 flex justify-center"><div className="w-10 h-10 border-4 border-slate-200 border-t-blue-600 rounded-full animate-spin"></div></div>;
  if (!boqData) return <div className="p-12 text-center text-slate-500">Failed to load BOQ data.</div>;

  return (
    <div className="p-8 max-w-7xl mx-auto h-full flex flex-col">
      <button onClick={() => navigate(`/drawing/${id}`)} className="flex items-center gap-2 text-slate-500 hover:text-slate-800 mb-6 w-fit transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back to Drawing
      </button>

      <div className="flex justify-between items-end mb-6">
        <div>
          <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-3">
            <TableProperties className="w-8 h-8 text-blue-600" /> Bill of Quantities
          </h1>
          <p className="text-slate-500 mt-2">Drawing: <strong className="text-slate-700">{boqData.drawing_name}</strong></p>
        </div>
        <div className="flex gap-3">
          <button 
            onClick={() => navigate(`/drawing/${id}/traceability`)}
            className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-300 rounded-lg font-medium flex items-center gap-2 transition-colors"
          >
            <GitBranch className="w-4 h-4" /> Traceability Report
          </button>
          <button 
            onClick={handleExport}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium flex items-center gap-2 transition-colors shadow-sm"
          >
            <Download className="w-4 h-4" /> Export to Excel
          </button>
        </div>
      </div>

      {!boqData.all_verified && (
        <div className="mb-6 p-4 bg-amber-50 border border-amber-200 rounded-lg flex items-start gap-3 text-amber-800">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-amber-500" />
          <div>
            <h3 className="font-semibold text-amber-900">Incomplete Verification</h3>
            <p className="text-sm mt-1">Only {boqData.verified_count} out of {boqData.total_elements} elements have been verified. The generated quantities may change if elements are rejected or modified.</p>
            <button onClick={() => navigate(`/drawing/${id}/verify`)} className="mt-2 text-sm font-medium underline text-amber-700 hover:text-amber-900">
              Go to Verification
            </button>
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden flex-1 flex flex-col min-h-0">
        <div className="overflow-auto flex-1">
          <table className="w-full text-left border-collapse">
            <thead className="bg-slate-50 text-slate-600 font-semibold text-sm sticky top-0 border-b border-slate-200 shadow-sm z-10">
              <tr>
                <th className="px-6 py-4 border-r border-slate-200 w-20 text-center">Sr. No.</th>
                <th className="px-6 py-4 border-r border-slate-200">Description of Work</th>
                <th className="px-6 py-4 border-r border-slate-200 w-32 text-center">Unit</th>
                <th className="px-6 py-4 border-r border-slate-200 w-32 text-right">Quantity</th>
                <th className="px-6 py-4 border-r border-slate-200 w-32 text-right">Rate</th>
                <th className="px-6 py-4 w-32 text-right">Amount</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {boqData.items.map((item) => (
                <tr key={item.id} className="hover:bg-blue-50/50 transition-colors group">
                  <td className="px-6 py-4 border-r border-slate-100 text-center font-medium text-slate-500">{item.sr_no}</td>
                  <td className="px-6 py-4 border-r border-slate-100">
                    <div className="font-medium text-slate-900 mb-1">{item.description}</div>
                    <div className="text-xs text-slate-400 font-mono">
                      [Derived from {item.source_element_ids.length} {item.element_type} element(s)]
                    </div>
                  </td>
                  <td className="px-6 py-4 border-r border-slate-100 text-center font-medium text-slate-600">{item.unit}</td>
                  <td className="px-6 py-4 border-r border-slate-100 text-right font-bold text-slate-900 font-mono text-base">
                    {item.quantity.toFixed(2)}
                  </td>
                  <td className="px-6 py-4 border-r border-slate-100 text-right text-slate-400 italic text-xs">
                    V2 Feature
                  </td>
                  <td className="px-6 py-4 text-right text-slate-400 italic text-xs">
                    V2 Feature
                  </td>
                </tr>
              ))}
              {boqData.items.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center text-slate-500">
                    No BOQ items generated. Make sure elements are detected and processed.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <div className="bg-slate-50 border-t border-slate-200 px-6 py-4 flex justify-between items-center text-sm">
          <div className="text-slate-500">Total Items: <strong className="text-slate-800">{boqData.total_items}</strong></div>
          <div className="text-slate-500">Powered by CAD2BOQ Deterministic Engine</div>
        </div>
      </div>
    </div>
  );
};

export default BOQView;
