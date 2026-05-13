import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer';

export interface GenAiResponse {
  sql?: string;
  data: any;
  dtype: 'geojson' | 'text' | 'table' | null;
  meta?: any;
  message?: string;
}

export interface GenAiChatResponse {
  message: string;
  call?: string | null;
  follow_on?: string[];
  data?: any;
}

/**
 * New wrapped response from the /{kb}/chat/{graph} endpoint.
 * Falls back to the flat GenAiChatResponse for legacy servers.
 */
export interface GetChatResponse {
  content: GenAiChatResponse;
  headers: Record<string, string>;
}

export interface GeoJsonFeature {
  type: 'Feature';
  properties: Record<string, any>;
  geometry: {
    type: string;
    coordinates: any[];
  };
}

export interface GeoJsonData {
  type: 'FeatureCollection';
  features: GeoJsonFeature[];
  bbox?: number[];
}

export interface TableData {
  columns: string[];
  rows: any[][];
}

export interface GeoDocuments {
  [key: string]: { name: string; layer: GeoJSONLayer };
}

export interface FEL1 {
  type: 'fel1';
  layer: string;
  where: string;
}

export interface FEL2 {
  type: 'fel' | 'fel2';
  layer1: string;
  where1: string;
  layer2: string;
  where2: string;
  relation: string;
  distance: number;
  unit: string;
}

export type FEL = FEL1 | FEL2;
