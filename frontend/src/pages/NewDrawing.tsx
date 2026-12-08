import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '../api';
import type { Drawing } from '../types';
import { UploadCloud, FileText, AlertCircle, Sparkles, X, Play, CheckCircle, ArrowLeft } from 'lucide-react';

type Step = 'upload' | 'confirm';

const NewDrawing: React.FC = () => {
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [step, setStep] = useState<Step>('upload');
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isDemoLoading, setIsDemoLoading] = useState(false);
  const [uploadedDrawing, setUploadedDrawing] = useState<Drawing | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = (selectedFile: File | null) => {
    if (!selectedFile) return;
    if (!selectedFile.name.toLowerCase().endsWith('.dxf')) {
      setError('Please upload a .dxf file.');
      return;
    }
    setFile(selectedFile);
    if (!name) setName(selectedFile.name.replace(/\.dxf$/i, ''));
    setError(null);
  };

  const handleDragOver = (e: React.DragEvent) => { e.preventDefault(); setIsDragging(true); };
  const handleDragLeave = (e: React.DragEvent) => { e.preventDefault(); setIsDragging(false); };
  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault(); setIsDragging(false);
    if (e.dataTransfer.files?.[0]) handleFileChange(e.dataTransfer.files[0]);
  };

  // Step 1: Upload file (no processing yet)
  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !name) return;
    setIsUploading(true);
    setError(null);
    try {
      const response = await apiClient.uploadDrawing(file, name);
      setUploadedDrawing(response.data);
      setStep('confirm');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload drawing.');
    } finally {
      setIsUploading(false);
    }
  };

  // Step 2: Trigger processing
  const handleProcess = async () => {
    if (!uploadedDrawing) return;
    setIsProcessing(true);
    setError(null);
    try {
      await apiClient.processDrawing(uploadedDrawing.id);
      navigate(`/drawing/${uploadedDrawing.id}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Processing failed.');
      setIsProcessing(false);
    }
  };

  const handleTrySample = async () => {
    setIsDemoLoading(true);
    setError(null);
    try {
      const response = await apiClient.processSample();
      navigate(`/drawing/${response.data.id}`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to process sample drawing.');
      setIsDemoLoading(false);
    }
  };

  const resetUpload = () => {
    setStep('upload');
    setFile(null);
    setName('');
    setUploadedDrawing(null);
    setError(null);
  };

  // ── Step 2: Confirm & Process ──────────────────────────────────────────────
  if (step === 'confirm' && uploadedDrawing) {
    return (
      <div className="p-8 max-w-2xl mx-auto h-full flex flex-col justify-center">
        <div className="text-center mb-10">
          <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <CheckCircle className="w-10 h-10 text-green-600" />
          </div>
          <h1 className="text-3xl font-bold text-slate-900">File Uploaded</h1>
          <p className="text-slate-500 mt-2">Your DXF file is ready. Click below to start analysis.</p>
        </div>

        <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-8 mb-6">
          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3 text-red-700">
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
              <div className="text-sm">{error}</div>
            </div>
          )}

          <div className="flex items-start gap-4 p-4 bg-slate-50 rounded-xl border border-slate-200 mb-8">
            <div className="p-3 bg-blue-100 rounded-lg shrink-0">
              <FileText className="w-7 h-7 text-blue-600" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="font-semibold text-slate-900 truncate">{uploadedDrawing.name}</div>
              <div className="text-sm text-slate-500 mt-0.5">{uploadedDrawing.filename}</div>
              <div className="text-xs text-slate-400 mt-1">
                {(uploadedDrawing.file_size / 1024).toFixed(1)} KB · Uploaded successfully
              </div>
            </div>
            <span className="shrink-0 px-2.5 py-1 bg-green-100 text-green-700 text-xs font-semibold rounded-full border border-green-200">
              Ready
            </span>
          </div>

          <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 mb-8 text-sm text-blue-800">
            <p className="font-semibold mb-1">What happens next:</p>
            <ol className="list-decimal list-inside space-y-1 text-blue-700">
              <li>DXF parsed — entities extracted with layer metadata</li>
              <li>Elements detected — walls, doors, windows, rooms via layer rules</li>
              <li>Quantities calculated — deterministic formulas (no AI)</li>
              <li>BOQ generated — ready for your review and verification</li>
            </ol>
          </div>

          <button
            onClick={handleProcess}
            disabled={isProcessing}
            className="w-full py-4 rounded-xl font-semibold text-lg flex items-center justify-center gap-3 bg-blue-600 hover:bg-blue-700 text-white shadow-md hover:shadow-lg transition-all disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {isProcessing ? (
              <>
                <span className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
                Analysing Drawing...
              </>
            ) : (
              <>
                <Play className="w-6 h-6" />
                Start Visual Verification & Analysis
              </>
            )}
          </button>
        </div>

        <button
          onClick={resetUpload}
          disabled={isProcessing}
          className="flex items-center gap-2 text-slate-500 hover:text-slate-700 mx-auto text-sm transition-colors"
        >
          <ArrowLeft className="w-4 h-4" /> Upload a different file
        </button>
      </div>
    );
  }

  // ── Step 1: Upload ─────────────────────────────────────────────────────────
  return (
    <div className="p-8 max-w-3xl mx-auto h-full flex flex-col justify-center">
      <div className="text-center mb-10">
        <h1 className="text-3xl font-bold text-slate-900">Upload Drawing</h1>
        <p className="text-slate-500 mt-2">Upload a DXF floor plan to generate an intelligent BOQ</p>
      </div>

      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 overflow-hidden mb-8">
        <form onSubmit={handleUpload} className="p-8">
          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3 text-red-700">
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
              <div className="text-sm">{error}</div>
            </div>
          )}

          <div
            className={`border-2 border-dashed rounded-xl p-10 text-center transition-colors mb-6 cursor-pointer
              ${isDragging ? 'border-blue-500 bg-blue-50' : 'border-slate-300 hover:border-slate-400 bg-slate-50 hover:bg-slate-100'}
            `}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              type="file"
              className="hidden"
              ref={fileInputRef}
              accept=".dxf"
              onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
            />

            {file ? (
              <div className="flex flex-col items-center">
                <div className="w-16 h-16 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center mb-4">
                  <FileText className="w-8 h-8" />
                </div>
                <div className="font-medium text-slate-900">{file.name}</div>
                <div className="text-xs text-slate-500 mt-1">{(file.size / 1024).toFixed(1)} KB</div>
                <button
                  type="button"
                  onClick={(e) => { e.stopPropagation(); setFile(null); setName(''); }}
                  className="mt-4 px-3 py-1 text-sm text-red-600 hover:bg-red-50 rounded-md transition-colors flex items-center gap-1"
                >
                  <X className="w-4 h-4" /> Remove
                </button>
              </div>
            ) : (
              <div className="flex flex-col items-center pointer-events-none">
                <div className="w-16 h-16 bg-slate-200 text-slate-500 rounded-full flex items-center justify-center mb-4">
                  <UploadCloud className="w-8 h-8" />
                </div>
                <div className="text-lg font-medium text-slate-700 mb-1">Click or drag file here</div>
                <div className="text-sm text-slate-500">Supported format: .dxf</div>
                <div className="mt-4 text-xs font-medium px-3 py-1 bg-amber-100 text-amber-800 rounded-full border border-amber-200">
                  DWG & PDF support planned for V2
                </div>
              </div>
            )}
          </div>

          <div className="mb-8">
            <label className="block text-sm font-medium text-slate-700 mb-2">Project / Drawing Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Ground Floor Plan"
              className="w-full px-4 py-3 rounded-lg border border-slate-300 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-shadow outline-none"
              required
            />
          </div>

          <button
            type="submit"
            disabled={!file || !name || isUploading}
            className={`w-full py-3.5 rounded-lg font-medium text-lg flex items-center justify-center gap-2 transition-all
              ${(!file || !name || isUploading)
                ? 'bg-slate-100 text-slate-400 cursor-not-allowed'
                : 'bg-blue-600 hover:bg-blue-700 text-white shadow-md hover:shadow-lg'}
            `}
          >
            {isUploading ? (
              <>
                <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
                Uploading...
              </>
            ) : (
              <>
                <UploadCloud className="w-5 h-5" />
                Upload Drawing
              </>
            )}
          </button>
        </form>
      </div>

      <div className="relative text-center">
        <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-slate-300"></div></div>
        <div className="relative flex justify-center"><span className="bg-slate-50 px-4 text-sm text-slate-500">OR</span></div>
      </div>

      <div className="mt-8 text-center">
        <button
          onClick={handleTrySample}
          disabled={isDemoLoading}
          className="inline-flex items-center gap-2 px-6 py-3 bg-white border-2 border-blue-200 hover:border-blue-500 text-blue-700 font-medium rounded-xl transition-all shadow-sm hover:shadow-md"
        >
          {isDemoLoading ? (
            <span className="w-5 h-5 border-2 border-blue-200 border-t-blue-600 rounded-full animate-spin"></span>
          ) : (
            <Sparkles className="w-5 h-5 text-blue-500" />
          )}
          {isDemoLoading ? 'Processing Sample...' : 'Try Sample Drawing Instantly'}
        </button>
        <p className="text-xs text-slate-500 mt-3">Loads a pre-configured sample to demonstrate the capabilities.</p>
      </div>
    </div>
  );
};

export default NewDrawing;
