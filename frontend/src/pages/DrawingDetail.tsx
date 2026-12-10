import UnitSelector from '../components/UnitSelector';
import ValidationPanel from '../components/ValidationPanel';
import React, { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { Drawing, Element, ViewerPreferences } from '../types';
import SVGViewer from '../components/SVGViewer';
import ElementTable from '../components/ElementTable';
import { FileText, Play, CheckCircle, AlertTriangle, Table as TableIcon, GitBranch, Download, RefreshCw } from 'lucide-react';

const DrawingDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [drawing, setDrawing] = useState<Drawing | null>(null);
  const [elements, setElements] = useState<Element[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isProcessing, setIsProcessing] = useState(false);
  const [selectedElement, setSelectedElement] = useState<Element | null>(null);

  const saveViewerPreferences = useCallback(async (preferences: ViewerPreferences) => {
    if (!id) return;
    await apiClient.saveViewerPreferences(Number(id), preferences);
  }, [id]);

  const fetchData = async () => {
    if (!id) return;
    try {
      const docRes = await apiClient.getDrawing(Number(id));
      setDrawing(docRes.data);
      
      if (docRes.data.status === 'processed') {
        const elRes = await apiClient.getElements(Number(id));
        setElements(elRes.data.elements);
      }
    } catch (error) {
      console.error('Failed to fetch drawing details', error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Poll if processing
    let interval: ReturnType<typeof setInterval>;
    if (drawing?.status === 'processing') {
      interval = setInterval(fetchData, 3000);
    }
    return () => clearInterval(interval);
  }, [id, drawing?.status]);

  const handleProcess = async () => {
    if (!id) return;
    setIsProcessing(true);
    try {
      await apiClient.processDrawing(Number(id));
      fetchData();
    } catch (error) {
      console.error(error);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleExport = async () => {
    if (!id) return;
    try {
      const response = await apiClient.exportExcel(Number(id));
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${drawing?.name || 'BOQ'}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      console.error('Export failed', error);
      alert('Failed to export BOQ');
    }
  };

  if (isLoading) {
    return <div className="p-12 flex justify-center"><div className="w-10 h-10 border-4 border-slate-200 border-t-blue-600 rounded-full animate-spin"></div></div>;
  }

  if (!drawing) {
    return <div className="p-12 text-center text-slate-500">Drawing not found.</div>;
  }

  const verifiedCount = elements.filter(e => e.verification_status === 'verified').length;
  const progressPercent = elements.length ? Math.round((verifiedCount / elements.length) * 100) : 0;

  return (
    <div className="p-6 min-h-full flex flex-col">
      <header className="mb-6 flex justify-between items-center bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
        <div className="flex items-center gap-4">
          <div className="p-3 bg-blue-100 text-blue-600 rounded-lg">
            <FileText className="w-8 h-8" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{drawing.name}</h1>
            <div className="flex items-center gap-3 mt-1">
              <span className="text-sm text-slate-500">{drawing.filename}</span>
              <span className="text-slate-300">•</span>
              <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                drawing.status === 'processed' ? 'bg-green-100 text-green-800' :
                drawing.status === 'processing' ? 'bg-blue-100 text-blue-800' :
                drawing.status === 'error' ? 'bg-red-100 text-red-800' :
                'bg-slate-100 text-slate-800'
              }`}>
                {drawing.status.toUpperCase()}
              </span>
            </div>
          </div>
        </div>

        {drawing.status === 'uploaded' && (
          <button 
            onClick={handleProcess}
            disabled={isProcessing}
            className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg flex items-center gap-2"
          >
            {isProcessing ? <RefreshCw className="w-5 h-5 animate-spin" /> : <Play className="w-5 h-5" />}
            {isProcessing ? 'Processing...' : 'Start Processing'}
          </button>
        )}
      </header>

      <UnitSelector drawing={drawing} onSaved={fetchData} />
      <ValidationPanel drawingId={Number(id)} revision={drawing.updated_at} onReprocessed={async()=>{setSelectedElement(null);await fetchData();}} />
      {drawing.status === 'error' && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3 text-red-700">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-semibold">Processing Failed</h3>
            <p className="text-sm mt-1">{drawing.error_message}</p>
            <button onClick={handleProcess} className="mt-3 px-4 py-1.5 bg-red-100 hover:bg-red-200 rounded text-sm font-medium border border-red-300 transition-colors">
              Retry Processing
            </button>
          </div>
        </div>
      )}

      {drawing.status === 'processing' && (
        <div className="flex-1 flex flex-col items-center justify-center bg-white rounded-xl border border-slate-200">
          <div className="w-16 h-16 border-4 border-slate-100 border-t-blue-500 rounded-full animate-spin mb-6"></div>
          <h2 className="text-xl font-semibold text-slate-800 mb-2">Analyzing Drawing...</h2>
          <p className="text-slate-500 max-w-md text-center">Our deterministic engine is parsing entities, resolving geometry, and detecting architectural elements.</p>
        </div>
      )}

      {drawing.status === 'processed' && (
        <div className="flex-1 flex flex-col lg:flex-row gap-6 min-h-0">
          <div className="w-full lg:w-3/5 flex flex-col gap-6">
            <div className="flex-1 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden flex flex-col">
              <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 flex justify-between items-center">
                <h3 className="font-semibold text-slate-700 text-sm">Visual Verification</h3>
                {!drawing.unit_confident && (
                  <span className="flex items-center gap-1 text-xs text-amber-700 bg-amber-100 px-2 py-1 rounded border border-amber-200">
                    <AlertTriangle className="w-3 h-3" /> Units provisional ({drawing.unit})
                  </span>
                )}
              </div>
              <div className="flex-1 min-h-[400px]">
                <SVGViewer 
                  key={drawing.id}
                  preferences={drawing.viewer_preferences}
                  onPreferencesChange={saveViewerPreferences}
                  elements={elements} 
                  onElementClick={setSelectedElement} 
                  selectedElementId={selectedElement?.element_id} 
                />
              </div>
            </div>
          </div>

          <div className="w-full lg:w-2/5 flex flex-col gap-6">
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
              <h3 className="font-semibold text-slate-800 mb-4">Verification Progress</h3>
              <div className="flex justify-between text-sm mb-2">
                <span className="text-slate-500">Verified Elements</span>
                <span className="font-medium text-slate-900">{verifiedCount} / {elements.length} ({progressPercent}%)</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-2.5 mb-6 overflow-hidden">
                <div className="bg-green-500 h-2.5 rounded-full transition-all duration-500" style={{ width: `${progressPercent}%` }}></div>
              </div>

              <div className="grid grid-cols-2 gap-3 mb-6">
                {Object.entries(elements.reduce((acc, el) => {
                  acc[el.type] = (acc[el.type] || 0) + 1;
                  return acc;
                }, {} as Record<string, number>)).map(([type, count]) => (
                  <div key={type} className="bg-slate-50 p-3 rounded-lg border border-slate-100 flex justify-between items-center">
                    <span className="text-sm text-slate-600 capitalize">{type}s</span>
                    <span className="font-semibold text-slate-900">{count}</span>
                  </div>
                ))}
              </div>

              <div className="flex flex-col gap-3">
                <button 
                  onClick={() => navigate(`/drawing/${id}/verify`)}
                  className="w-full py-2.5 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 rounded-lg font-medium flex items-center justify-center gap-2 transition-colors"
                >
                  <CheckCircle className="w-4 h-4" /> Review & Verify Elements
                </button>
                <button 
                  onClick={() => navigate(`/drawing/${id}/boq`)}
                  className="w-full py-2.5 bg-amber-50 hover:bg-amber-100 text-amber-700 border border-amber-200 rounded-lg font-medium flex items-center justify-center gap-2 transition-colors"
                >
                  <TableIcon className="w-4 h-4" /> View Bill of Quantities
                </button>
                <div className="grid grid-cols-2 gap-3">
                  <button 
                    onClick={() => navigate(`/drawing/${id}/traceability`)}
                    className="py-2.5 bg-slate-50 hover:bg-slate-100 text-slate-700 border border-slate-200 rounded-lg font-medium flex items-center justify-center gap-2 transition-colors text-sm"
                  >
                    <GitBranch className="w-4 h-4" /> Traceability
                  </button>
                  <button 
                    onClick={handleExport}
                    className="py-2.5 bg-green-50 hover:bg-green-100 text-green-700 border border-green-200 rounded-lg font-medium flex items-center justify-center gap-2 transition-colors text-sm"
                  >
                    <Download className="w-4 h-4" /> Export Excel
                  </button>
                </div>
              </div>
            </div>

            <div className="flex-1 bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col overflow-hidden min-h-[300px]">
              <div className="px-4 py-3 border-b border-slate-200 bg-slate-50 flex justify-between items-center">
                <h3 className="font-semibold text-slate-700 text-sm">Detected Elements</h3>
              </div>
              <div className="flex-1 overflow-auto">
                <ElementTable 
                  elements={elements} 
                  onRowClick={setSelectedElement}
                  selectedId={selectedElement?.element_id}
                />
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DrawingDetail;
