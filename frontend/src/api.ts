import axios from 'axios';
import type { Drawing, ElementListResponse, BOQResponse, TraceabilityResponse, Element } from './types';

const api = axios.create({
  baseURL: '/api',
});

export const apiClient = {
  // Health
  health: () => api.get('/health'),
  
  // Drawings
  getDrawings: () => api.get<{ drawings: Drawing[]; total: number }>('/drawings'),
  getDrawing: (id: number) => api.get<Drawing>(`/drawings/${id}`),
  uploadDrawing: (file: File, name: string) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('name', name);
    return api.post<Drawing>('/drawings/upload', formData);
  },
  processDrawing: (id: number) => api.post<Drawing>(`/drawings/${id}/process`),
  selectUnit: (id: number, unit: string) => api.post<{ drawing: Drawing; warning: string }>(`/drawings/${id}/unit`, { unit }),
  renameDrawing: (id: number, name: string) => api.patch<Drawing>(`/drawings/${id}`, { name }),
  deleteDrawing: (id: number) => api.delete(`/drawings/${id}`),
  
  // Elements  
  getElements: (drawingId: number) => api.get<ElementListResponse>(`/drawings/${drawingId}/elements`),
  updateElement: (id: number, data: Partial<Element> & { performed_by?: string }) => api.patch<Element>(`/elements/${id}`, data),
  verifyElement: (id: number) => api.post(`/elements/${id}/verify`, { verified_by: 'demo_user' }),
  rejectElement: (id: number, reason: string) => api.post(`/elements/${id}/reject`, { reason, rejected_by: 'demo_user' }),
  
  // BOQ
  getBOQ: (drawingId: number) => api.get<BOQResponse>(`/drawings/${drawingId}/boq`),
  generateBOQ: (drawingId: number) => api.post<BOQResponse>(`/drawings/${drawingId}/boq/generate`),
  getTraceability: (drawingId: number) => api.get<TraceabilityResponse>(`/drawings/${drawingId}/traceability`),
  exportExcel: (drawingId: number) => api.get(`/drawings/${drawingId}/export/excel`, { responseType: 'blob' }),
  
  // Demo
  resetDemo: () => api.post('/demo/reset'),
  processSample: () => api.post('/demo/process-sample'),
};
