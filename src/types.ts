/**
 * TripCraft — shared TypeScript types.
 */

export interface BBox {
  south: number;
  north: number;
  west: number;
  east: number;
}

export interface GeocodingCandidate {
  place_id: number | null;
  display_name: string;
  lat: number;
  lng: number;
  osm_type: string;
  osm_id: string;
  category: string;
  type: string;
  importance: number;
  address_type: string;
  bbox: BBox | null;
}

export interface GeocodeResponse {
  result?: GeocodingCandidate;
  candidates?: GeocodingCandidate[];
  error?: string;
}

export interface Stop {
  id: string;
  osm_id: string;
  name: string;
  category: string;
  lat: number;
  lng: number;
  score: number;
  wikipedia_title?: string;
  description?: string;
  sequence_order: number;
  suggested_start_time: string;
  suggested_duration_minutes: number;
  travel_time_to_next_minutes?: number;
  hours_confidence: 'known' | 'estimated';
  routing_confidence: 'routed' | 'estimated';
}

export interface ItineraryDay {
  id: string;
  day_number: number;
  date?: string;
  stops: Stop[];
  route_geometry?: GeoJSON.Geometry;
}

export interface Itinerary {
  id: string;
  destination_name: string;
  destination_lat: number;
  destination_lng: number;
  days: number;
  pace: string;
  preferences: string[];
  start_date?: string;
  warnings: string[];
  itinerary_days: ItineraryDay[];
  owner_token?: string;
  needs_disambiguation?: boolean;
  candidates?: GeocodingCandidate[];
}

export interface SaveResponse {
  itinerary_id: string;
  share_url: string;
  owner_token: string;
}

export interface AlternativeStop {
  osm_id: string;
  name: string;
  category: string;
  lat: number;
  lng: number;
  score: number;
  description?: string;
}

export interface SwapResponse {
  alternatives: AlternativeStop[];
}

export interface GenerateRequest {
  destination: string;
  lat?: number;
  lng?: number;
  bbox?: BBox;
  days: number;
  preferences: string[];
  pace: string;
  start_date?: string;
}

export type Pace = 'relaxed' | 'balanced' | 'packed';

export const PREFERENCE_OPTIONS = [
  'Sightseeing',
  'Food & Cafes',
  'Culture',
  'Nature',
  'Shopping',
  'Nightlife',
] as const;

export type Preference = (typeof PREFERENCE_OPTIONS)[number];

export const CATEGORY_ICONS: Record<string, string> = {
  Sightseeing: '🏛️',
  'Food & Cafes': '☕',
  Culture: '🎭',
  Nature: '🌿',
  Shopping: '🛍️',
  Nightlife: '🌙',
};

export const CATEGORY_COLORS: Record<string, string> = {
  Sightseeing: '#0F766E',
  'Food & Cafes': '#C2410C',
  Culture: '#7C3AED',
  Nature: '#16A34A',
  Shopping: '#DB2777',
  Nightlife: '#7C3AED',
};
