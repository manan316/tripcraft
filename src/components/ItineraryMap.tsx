/**
 * ItineraryMap — react-leaflet map with numbered markers, route polyline, and OSM attribution.
 *
 * OpenStreetMap attribution is REQUIRED per OSM tile usage policy — non-negotiable.
 */

import { useEffect } from 'react';
import {
  MapContainer,
  TileLayer,
  Marker,
  Polyline,
  Popup,
  useMap,
} from 'react-leaflet';
import L from 'leaflet';
import type { Stop } from '../types';
import { CATEGORY_ICONS } from '../types';

interface ItineraryMapProps {
  stops: Stop[];
  routeGeometry?: { type: string; coordinates: number[][] } | null;
  center?: [number, number];
}

// Custom numbered marker icon
function createNumberedIcon(number: number): L.DivIcon {
  return L.divIcon({
    className: '',
    html: `<div class="numbered-marker">${number}</div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    popupAnchor: [0, -20],
  });
}

// Component to fit map bounds to markers
function FitBounds({ stops }: { stops: Stop[] }) {
  const map = useMap();

  useEffect(() => {
    if (stops.length === 0) return;

    const bounds = L.latLngBounds(
      stops.map((s) => [s.lat, s.lng] as [number, number]),
    );

    map.fitBounds(bounds, { padding: [40, 40], maxZoom: 15 });
  }, [stops, map]);

  return null;
}

export default function ItineraryMap({
  stops,
  routeGeometry,
  center,
}: ItineraryMapProps) {
  const defaultCenter: [number, number] = center || [35.0116, 135.7681]; // Default: Kyoto

  // Extract route coordinates from GeoJSON (if available)
  const routePositions: [number, number][] = [];
  if (routeGeometry?.coordinates) {
    for (const coord of routeGeometry.coordinates) {
      routePositions.push([coord[1], coord[0]] as [number, number]); // GeoJSON is [lng, lat]
    }
  }

  return (
    <div className="h-full min-h-[300px] rounded-2xl overflow-hidden shadow-lg" id="itinerary-map">
      <MapContainer
        center={defaultCenter}
        zoom={13}
        className="h-full w-full"
        style={{ minHeight: '300px' }}
        scrollWheelZoom={true}
      >
        {/* OSM Tile Layer — attribution is REQUIRED per usage policy */}
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          maxZoom={19}
        />

        {/* Fit bounds to stops */}
        <FitBounds stops={stops} />

        {/* Route polyline */}
        {routePositions.length > 1 && (
          <Polyline
            positions={routePositions}
            pathOptions={{
              color: '#0F766E',
              weight: 4,
              opacity: 0.7,
              dashArray: undefined,
            }}
          />
        )}

        {/* Fallback: straight lines between stops if no route geometry */}
        {routePositions.length === 0 && stops.length > 1 && (
          <Polyline
            positions={stops.map((s) => [s.lat, s.lng] as [number, number])}
            pathOptions={{
              color: '#0F766E',
              weight: 3,
              opacity: 0.5,
              dashArray: '8 8',
            }}
          />
        )}

        {/* Numbered stop markers */}
        {stops.map((stop) => (
          <Marker
            key={stop.id}
            position={[stop.lat, stop.lng]}
            icon={createNumberedIcon(stop.sequence_order)}
          >
            <Popup>
              <div className="font-body text-sm">
                <strong className="text-base">
                  {CATEGORY_ICONS[stop.category]} {stop.name}
                </strong>
                <br />
                <span className="text-gray-500">
                  {stop.suggested_start_time} · {stop.suggested_duration_minutes} min
                </span>
                {stop.description && (
                  <p className="text-xs text-gray-600 mt-1">{stop.description}</p>
                )}
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
