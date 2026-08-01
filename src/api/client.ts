/**
 * API client — typed fetch wrappers for all backend endpoints.
 */

import type {
  GeocodeResponse,
  GenerateRequest,
  Itinerary,
  SaveResponse,
  SwapResponse,
} from '../types';

const API_BASE = '/api';

class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const url = `${API_BASE}${path}`;
  const response = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    let errorData;
    try {
      errorData = await response.json();
    } catch {
      throw new ApiError(
        response.status,
        'UNKNOWN',
        `Request failed with status ${response.status}`,
      );
    }

    const detail = errorData?.detail?.error || errorData?.error || errorData?.detail;
    throw new ApiError(
      response.status,
      detail?.code || 'UNKNOWN',
      detail?.message || detail || `Request failed with status ${response.status}`,
    );
  }

  return response.json();
}

export const api = {
  geocode: (query: string) =>
    request<GeocodeResponse>('/geocode', {
      method: 'POST',
      body: JSON.stringify({ query }),
    }),

  generateItinerary: (data: GenerateRequest) =>
    request<Itinerary>('/itinerary/generate', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  saveItinerary: (itinerary: Itinerary) =>
    request<SaveResponse>('/itinerary/save', {
      method: 'POST',
      body: JSON.stringify({ itinerary }),
    }),

  getItinerary: (id: string) =>
    request<Itinerary>(`/itinerary/${id}`),

  removeStop: (itineraryId: string, dayNumber: number, stopId: string) =>
    request<unknown>(`/itinerary/${itineraryId}/day/${dayNumber}/remove-stop`, {
      method: 'PATCH',
      body: JSON.stringify({ stop_id: stopId }),
    }),

  swapStop: (itineraryId: string, dayNumber: number, stopId: string) =>
    request<SwapResponse>(
      `/itinerary/${itineraryId}/day/${dayNumber}/swap-stop`,
      {
        method: 'POST',
        body: JSON.stringify({ stop_id: stopId }),
      },
    ),
};

export { ApiError };
