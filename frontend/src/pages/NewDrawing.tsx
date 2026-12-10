import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { apiClient } from '../api';
import { useAuth } from '../AuthContext';
import type { Drawing } from '../types';
import { UploadCloud, FileText, AlertCircle, Sparkles, X, Play, CheckCircle, ArrowLeft, Loader2, Pencil } from 'lucide-react';

export function validateDrawingFile(file: Pick<File, 'name' | 'size'>): string | null {
  if (!file.name.toLowerCase().endsWith('.dxf')) return 'Choose a .dxf drawing. Other formats are not supported here.';
  if (file.size === 0) return 'This file is empty. Choose a DXF containing drawing data.';
  return null;
}
function errorMessage(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map(item => item.msg || 'Invalid input').join('. ');
  } else if (error instanceof Error) return error.message;
  return fallback;
}
const baseName = (filename: string) => filename.replace(/\.dxf$/i, '');

const NewDrawing: React.FC = () => {
  const navigate = useNavigate();
  const auth = useAuth();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSavingName, setIsSavingName] = useState(false);
  const [isDemoLoading, setIsDemoLoading] = useState(false);
  const [uploadedDrawing, setUploadedDrawing] = useState<Drawing | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState('');
  const busy = isUploading || isProcessing || isSavingName || isDemoLoading;
  const clearFile = () => {
    if (file && name === baseName(file.name)) setName('');
    setFile(null); setError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };
  const chooseFile = (candidate: File | null) => {
    if (!candidate || busy) return;
    const validation = validateDrawingFile(candidate);
    if (validation) {
      if (file && name === baseName(file.name)) setName('');
      setFile(null); setError(validation);
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }
    if (!name.trim() || (file && name === baseName(file.name))) setName(baseName(candidate.name));
    setFile(candidate); setError(null); setNotice('');
  };
  const upload = async (event: React.FormEvent) => {
    event.preventDefault();
    if (busy || !file || !name.trim()) return;
    setIsUploading(true); setError(null);
    try {
      const result = await apiClient.uploadDrawing(file, name.trim());
      setUploadedDrawing(result.data); setName(result.data.name);
      setNotice('File saved. Review its name, then start analysis.');
    } catch (error) { setError(errorMessage(error, 'Upload failed. Your file is still selected; retry when ready.')); }
    finally { setIsUploading(false); }
  };
  const saveName = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!uploadedDrawing || !name.trim() || busy) return;
    setIsSavingName(true); setError(null); setNotice('');
    try {
      const result = await apiClient.renameDrawing(uploadedDrawing.id, name.trim());
      setUploadedDrawing(result.data); setName(result.data.name); setNotice('Drawing name saved.');
    } catch (error) { setError(errorMessage(error, 'Could not save the name. Retry or restore the saved name.')); }
    finally { setIsSavingName(false); }
  };
  const process = async () => {
    if (!uploadedDrawing || !name.trim() || busy) return;
    setIsProcessing(true); setError(null);
    try {
      if (name.trim() !== uploadedDrawing.name) {
        const result = await apiClient.renameDrawing(uploadedDrawing.id, name.trim());
        setUploadedDrawing(result.data); setName(result.data.name);
      }
      const result = await apiClient.processDrawing(uploadedDrawing.id);
      if (result.data.status !== 'processed') throw new Error(result.data.error_message || 'Drawing analysis did not complete. Please retry.');
      navigate(`/drawing/${uploadedDrawing.id}`);
    } catch (error) { setError(errorMessage(error, 'Analysis failed. The uploaded drawing remains saved; please retry.')); }
    finally { setIsProcessing(false); }
  };
  const tryDemo = async () => {
    if (busy) return;
    if (!auth.user?.is_demo && !window.confirm('Switch to the shared demo account? Other demo visitors can see and change its sample.')) return;
    setIsDemoLoading(true); setError(null);
    try {
      if (!auth.user?.is_demo) await auth.tryDemo();
      const result = await apiClient.processSample();
      navigate(`/drawing/${result.data.id}`);
    } catch (error) { setError(errorMessage(error, 'Could not open the shared demo. Please retry.')); }
    finally { setIsDemoLoading(false); }
  };
  const alerts = <>
    {error && <div role="alert" className="flex items-start gap-2 p-3 bg-red-50 text-red-800 border border-red-200 rounded-lg text-sm"><AlertCircle className="w-5 h-5 shrink-0" /><p>{error}</p></div>}
    {notice && <p role="status" className="text-sm text-green-800 bg-green-50 rounded-lg p-3">{notice}</p>}
  </>;
  const inputClass = 'block w-full min-w-0 px-3 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-slate-100';
  const primaryClass = 'w-full flex items-center justify-center gap-2 py-3 px-4 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold disabled:opacity-50 disabled:cursor-not-allowed';

  return <div className="w-full max-w-3xl mx-auto px-4 py-6 sm:px-8 sm:py-8">
    <button type="button" disabled={busy} onClick={() => navigate('/')} className="inline-flex items-center gap-2 mb-5 text-sm text-slate-600 hover:text-blue-700"><ArrowLeft className="w-4 h-4" />Back to drawings</button>
    <header className="mb-6">
      <h1 className="text-3xl font-bold text-slate-900">{uploadedDrawing ? 'Review uploaded drawing' : 'Upload Drawing'}</h1>
      <p className="text-slate-500 mt-2">Upload a DXF floor plan for visual review and quantity calculation.</p>
      <ol aria-label="Upload steps" className="flex flex-wrap gap-3 mt-4 text-xs font-medium">
        <li className={uploadedDrawing ? 'text-slate-500' : 'text-blue-700'}>1. Select file and name</li>
        <li className={uploadedDrawing ? 'text-blue-700' : 'text-slate-500'}>2. Review and analyze</li>
        <li className="text-slate-500">3. Verify elements</li>
      </ol>
    </header>
    {uploadedDrawing ? <section className="bg-white rounded-xl shadow-sm border border-slate-200 p-5 sm:p-6 space-y-5">
      {alerts}
      <div className="flex gap-3 p-4 bg-green-50 border border-green-200 rounded-lg">
        <CheckCircle className="w-6 h-6 text-green-600 shrink-0" />
        <div className="min-w-0"><h2 className="font-semibold text-green-900">File uploaded and saved</h2>
          <p className="text-sm text-green-800 break-all">{uploadedDrawing.filename}</p>
          <p className="text-xs text-green-700 mt-1">{(uploadedDrawing.file_size / 1024).toFixed(1)} KB</p>
        </div>
      </div>
      <form onSubmit={saveName} className="space-y-2">
        <label htmlFor="uploaded-drawing-name" className="font-medium text-sm text-slate-700 flex items-center gap-2"><Pencil className="w-4 h-4" />Drawing name</label>
        <div className="flex flex-wrap gap-2">
          <input id="uploaded-drawing-name" required maxLength={200} value={name} disabled={busy} onChange={event => setName(event.target.value)} className={`${inputClass} flex-1 basis-52`} />
          <button type="submit" disabled={busy || !name.trim() || name.trim() === uploadedDrawing.name} className="px-4 py-2 border border-blue-300 text-blue-700 rounded-lg font-medium disabled:opacity-40">{isSavingName ? 'Saving...' : 'Save name'}</button>
          {name !== uploadedDrawing.name && <button type="button" disabled={busy} onClick={() => setName(uploadedDrawing.name)} className="px-3 py-2 border rounded-lg text-sm">Cancel rename</button>}
        </div>
        <p className="text-xs text-slate-500">The name is also editable later from Dashboard. Start analysis saves any name change first.</p>
      </form>
      <div className="bg-blue-50 text-blue-900 p-4 rounded-lg text-sm">
        <h2 className="font-semibold mb-1">Next: inspect the detected elements</h2>
        <p>Analysis detects architectural elements and calculates quantities. Review their units, measurements and assumptions before generating the BOQ.</p>
      </div>
      <button type="button" disabled={busy || !name.trim()} onClick={() => void process()} className={primaryClass}>
        {isProcessing ? <Loader2 className="w-5 h-5 animate-spin" /> : <Play className="w-5 h-5" />}{isProcessing ? 'Analyzing drawing...' : 'Start analysis'}
      </button>
      <div className="flex flex-wrap gap-3 text-sm">
        <button type="button" disabled={busy} onClick={() => navigate(`/drawing/${uploadedDrawing.id}`)} className="text-blue-700 underline">Open saved drawing</button>
        <button type="button" disabled={busy} onClick={() => { setUploadedDrawing(null); setFile(null); setName(''); setError(null); setNotice(''); }} className="text-slate-600 underline">Upload another drawing</button>
      </div>
    </section> : <>
      <section className="bg-white rounded-xl shadow-sm border border-slate-200">
        <form onSubmit={upload} className="p-5 sm:p-6 space-y-5">
          {alerts}
          <input id="dxf-file" ref={fileInputRef} type="file" accept=".dxf" disabled={busy} className="hidden" aria-label="DXF file"
            onChange={event => chooseFile(event.target.files?.[0] || null)} />
          <div onDragOver={event => { event.preventDefault(); if (!busy) setIsDragging(true); }} onDragLeave={event => { event.preventDefault(); setIsDragging(false); }}
            onDrop={event => {
              event.preventDefault(); setIsDragging(false);
              if (busy) return;
              if (event.dataTransfer.files.length !== 1) { clearFile(); setError('Choose one DXF file at a time.'); return; }
              chooseFile(event.dataTransfer.files[0]);
            }} className={`border-2 border-dashed rounded-lg p-5 ${isDragging ? 'border-blue-500 bg-blue-50' : 'border-slate-300 bg-slate-50'}`}>
            {file ? <div className="flex flex-wrap items-center gap-3">
              <div className="p-3 bg-blue-100 rounded-lg text-blue-600 shrink-0"><FileText className="w-7 h-7" /></div>
              <div className="flex-1 min-w-0 basis-40"><p className="font-semibold text-slate-900 break-all">{file.name}</p><p className="text-xs text-slate-500 mt-1">{(file.size / 1024).toFixed(1)} KB - selected</p></div>
              <div className="flex flex-wrap gap-2">
                <button type="button" disabled={busy} onClick={() => fileInputRef.current?.click()} className="border rounded-lg bg-white px-3 py-2 text-sm">Change file</button>
                <button type="button" disabled={busy} onClick={clearFile} className="inline-flex items-center gap-1 px-3 py-2 text-sm text-red-700 border border-red-200 rounded-lg"><X className="w-4 h-4" />Remove</button>
              </div>
            </div> : <div className="text-center py-2">
              <UploadCloud className="w-10 h-10 text-blue-500 mx-auto mb-2" />
              <p className="font-medium text-slate-700">Drop a DXF drawing here</p>
              <button type="button" disabled={busy} onClick={() => fileInputRef.current?.click()} className="mt-3 px-4 py-2 text-sm font-medium text-blue-700 bg-white border border-blue-300 rounded-lg">Choose DXF file</button>
            </div>}
          </div>
          <div>
            <label htmlFor="drawing-name" className="flex items-center gap-2 text-sm font-medium text-slate-700 mb-2"><Pencil className="w-4 h-4" />Drawing name</label>
            <input id="drawing-name" type="text" required maxLength={200} value={name} disabled={busy} onChange={event => setName(event.target.value)} placeholder="e.g. Ground floor plan" className={inputClass} aria-describedby="drawing-name-help" />
            <p id="drawing-name-help" className="mt-2 text-xs text-slate-500">Automatically filled from the filename. Edit it before uploading.</p>
          </div>
          <div className="border-t border-slate-100 pt-4 space-y-2">
            <button type="submit" disabled={!file || !name.trim() || busy} className={primaryClass}>
              {isUploading ? <Loader2 className="w-5 h-5 animate-spin" /> : <UploadCloud className="w-5 h-5" />}{isUploading ? 'Uploading...' : 'Upload & continue'}
            </button>
            <p className="text-xs text-center text-slate-500">DXF only. File size and drawing contents are validated by the server.</p>
          </div>
        </form>
      </section>
      <div className="mt-5 p-4 border border-slate-200 rounded-lg bg-white flex flex-wrap items-center justify-between gap-3">
        <div className="max-w-sm"><p className="font-medium text-sm text-slate-800">Explore a sample instead</p><p className="text-xs text-slate-500 mt-1">Opens the shared demo account. Other demo visitors can change its sample.</p></div>
        <button type="button" disabled={busy} onClick={() => void tryDemo()} className="inline-flex gap-2 items-center px-4 py-2 text-sm text-blue-700 border border-blue-200 rounded-lg">
          {isDemoLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}{isDemoLoading ? 'Opening demo...' : 'Try shared demo'}
        </button>
      </div>
    </>}
  </div>;
};
export default NewDrawing;
