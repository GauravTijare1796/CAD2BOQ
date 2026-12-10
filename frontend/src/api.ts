import type { ViewerPreferences } from './types';
import type { CostTemplate, CostConfig, CostSnapshot, VersionHeader, VersionDiff } from './types';
import type { LayerMappingData, LayerRule, ValidationData } from './types';
import type { Account } from './AuthContext';
import axios from 'axios';
import type { Drawing, ElementListResponse, BOQResponse, TraceabilityResponse, Element } from './types';

const api = axios.create({
  baseURL: '/api',
});

let token: string | null = typeof window === 'undefined' ? null : window.localStorage.getItem('cad2boq_token');
export const getAccessToken = () => token;
export function setAccessToken(value: string | null) {
  token = value;
  if (typeof window !== 'undefined') {
    if (value) window.localStorage.setItem('cad2boq_token', value);
    else window.localStorage.removeItem('cad2boq_token');
  }
}
api.interceptors.request.use(config => {
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
api.interceptors.response.use(response => response, error => {
  if (error.response?.status === 401 && error.config?.headers?.Authorization === `Bearer ${token}`) {
    setAccessToken(null);
    if (typeof window !== 'undefined') window.dispatchEvent(new Event('auth-expired'));
  }
  return Promise.reject(error);
});

export const apiClient = {
  register: (username: string, password: string) => api.post('/auth/register', { username, password }),
  login: (username: string, password: string) => api.post<{ access_token: string; user: Account }>('/auth/login', { username, password }),
  demoLogin: () => api.post<{ access_token: string; user: Account }>('/auth/demo'),
  me: () => api.get<Account>('/auth/me'),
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
  
  saveViewerPreferences: (id: number, preferences: ViewerPreferences) => api.patch<ViewerPreferences>(`/drawings/${id}/viewer-preferences`, preferences),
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
  getCostTemplates: (id: number) => api.get<CostTemplate[]>(`/drawings/${id}/templates`),
  createCostTemplate: (id: number, body: CostTemplate) => api.post<CostTemplate>(`/drawings/${id}/templates`, body),
  getCostConfig: (id: number) => api.get<CostConfig>(`/drawings/${id}/boq-config`),
  saveCostConfig: (id: number, body: CostConfig) => {
    const { selected_version_id, compare_version_id, ...config } = body;
    return api.put<CostConfig>(`/drawings/${id}/boq-config`, config);
  },
  getCostVersions: (id: number) => api.get<VersionHeader[]>(`/drawings/${id}/boq-versions`),
  generateCostVersion: (id: number) => api.post<{id: number}>(`/drawings/${id}/boq-versions`),
  getCostVersion: (id: number, version: number) => api.get<CostSnapshot>(`/drawings/${id}/boq-versions/${version}`),
  getCostDiff: (id: number, version: number, before: number) => api.get<VersionDiff[]>(`/drawings/${id}/boq-versions/${version}/diff`, { params: { compare_to: before } }),
  saveCostVersionView: (id: number, selected_version_id: number | null, compare_version_id: number | null) =>
    api.patch(`/drawings/${id}/boq-version-view`, { selected_version_id, compare_version_id }),
  exportCostVersion: (id: number, version: number) => api.get(`/drawings/${id}/boq-versions/${version}/excel`, { responseType: 'blob' }),
  exportCostPDF: (id: number, version: number) => api.get(`/drawings/${id}/boq-versions/${version}/pdf`, { responseType: 'blob' }),
  getLayerMapping: (id: number) => api.get<LayerMappingData>(`/drawings/${id}/layer-mapping`),
  saveLayerMapping: (id: number, layers: Record<string, LayerRule>) => api.put<{warning: string}>(`/drawings/${id}/layer-mapping`, { layers }),
  getValidation: (id: number) => api.get<ValidationData>(`/drawings/${id}/validation`),
  recheckValidation: (id: number) => api.post<ValidationData>(`/drawings/${id}/validation/recheck`),
  
  // Demo
  resetDemo: () => api.post('/demo/reset'),
  processSample: () => api.post('/demo/process-sample'),
};
