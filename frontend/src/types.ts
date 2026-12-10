export interface Drawing {
  id: number;
  name: string;
  filename: string;
  status: string; // uploaded, processing, processed, error
  file_size: number;
  unit: string;
  viewer_preferences?: Partial<ViewerPreferences>;
  unit_confident: boolean;
  unit_source: string;
  total_elements: number;
  verified_elements: number;
  boq_stale: boolean;
  created_at: string;
  updated_at: string;
  error_message: string | null;
}

export interface Element {
  id: number;
  element_id: string;
  drawing_id: number;
  type: string; // wall, door, window, room, dimension
  source_entity_id: string | null;
  source_entity_type: string | null;
  layer: string | null;
  detection_method: string;
  confidence: number;
  geometry: Record<string, any>;
  properties: Record<string, any>;
  measurements: Record<string, any>;
  verification_status: string; // pending, verified, rejected, modified
  verified_by: string | null;
  verified_at: string | null;
  rejection_reason: string | null;
  created_at: string;
}

export interface ElementListResponse {
  elements: Element[];
  total: number;
  verified: number;
  pending: number;
  rejected: number;
}

export interface BOQItem {
  id: number;
  sr_no: number;
  description: string;
  unit: string;
  quantity: number;
  element_type: string;
  formula: string | null;
  source_element_ids: string[];
  rate: number | null;
  amount: number | null;
}

export interface BOQResponse {
  boq_stale: boolean;
  drawing_id: number;
  drawing_name: string;
  items: BOQItem[];
  total_items: number;
  all_verified: boolean;
  verified_count: number;
  total_elements: number;
}

export interface TraceabilityItem {
  properties: Record<string, any>;
  element_id: string;
  element_type: string;
  source_entity_id: string | null;
  source_entity_type: string | null;
  layer: string | null;
  detection_method: string;
  confidence: number;
  measurements: Record<string, any>;
  verification_status: string;
  formula: string | null;
  formula_expression: string | null;
  inputs: Record<string, any>;
  quantity: number | null;
  unit: string | null;
  boq_item_sr_no: number | null;
  boq_description: string | null;
}

export interface TraceabilityResponse {
  drawing_id: number;
  drawing_name: string;
  items: TraceabilityItem[];
  total: number;
}


export interface ViewerPreferences {
  theme: 'light' | 'dark';
  labels: 'selected' | 'all' | 'none';
  showGrid: boolean;
  showCadText: boolean;
  zoom: number;
  panX: number;
  panY: number;
}

export interface CostRule {
  id?: number;
  key: string;
  element_type: 'wall' | 'room' | 'door' | 'window';
  description: string;
  formula: string;
  unit: 'm' | 'm2' | 'm3' | 'nos';
  category: string;
  rate: string;
}
export interface CostTemplate {
  id?: number;
  name: string;
  source: string;
  source_date: string;
  rules: CostRule[];
}
export interface ManualCostItem {
  description: string;
  category: string;
  unit: 'm' | 'm2' | 'm3' | 'nos' | 'item';
  quantity: string;
  rate: string;
}
export interface CostConfig {
  template_id: number | null;
  opening_map: Record<string, string>;
  rates: Record<string, string>;
  manual_items: ManualCostItem[];
  contingency_percent: string;
  selected_version_id?: number | null;
  compare_version_id?: number | null;
}
export interface VersionHeader { id: number; drawing_id: number; created_by: string; created_at: string }
export interface StoredCostRow {
  key: string; sr_no: number; description: string; category: string; unit: string;
  quantity: string; rate: string; amount: string; element_type: string;
  formula: string; calc_status: string; traces: Record<string, unknown>[];
  source_element_ids: string[];
}
export interface CostSnapshot {
  drawing_name: string; rate_label: string; template: CostTemplate;
  items: StoredCostRow[];
  summary: { categories: Record<string, string>; subtotal: string; contingency_percent: string;
    contingency: string; grand_total: string };
}
export interface VersionDiff {
  key: string; status: string; changes: Record<string, {before: unknown; after: unknown}>;
}

export type LayerKind = 'wall' | 'door' | 'window' | 'room' | 'dimension' | 'text' | 'ignore';
export interface LayerRule { type: LayerKind; wall_mode?: 'centerline' | 'double_line' }
export interface LayerMappingData {
  layers: Record<string, LayerRule>;
  inventory: { name: string; entity_count: number; detected_type: string }[];
  cleanup: { wall_entities_before?: number; wall_entities_after?: number; snaps?: unknown[] };
}
export interface ValidationFlagItem {
  id: number; code: string; severity: string; message: string;
  element_id: string | null; details: Record<string, unknown>;
}
export interface ValidationData { advisory_only: boolean; stale: boolean; flags: ValidationFlagItem[] }
