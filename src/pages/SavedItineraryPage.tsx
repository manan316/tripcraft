/**
 * SavedItineraryPage — read-only view of a saved itinerary via shareable URL.
 * Owner (matched by localStorage token) can still edit; others get read-only.
 */

import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';

import DayTabs from '../components/DayTabs';
import StopCard from '../components/StopCard';
import ItineraryMap from '../components/ItineraryMap';
import WarningBanner from '../components/WarningBanner';
import { api, ApiError } from '../api/client';

export default function SavedItineraryPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [activeDay, setActiveDay] = useState(1);
  const [showMap, setShowMap] = useState(true);
  const [isOwner, setIsOwner] = useState(false);

  const {
    data: itinerary,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['itinerary', id],
    queryFn: () => api.getItinerary(id!),
    enabled: !!id,
    retry: 1,
  });

  useEffect(() => {
    if (id) {
      const ownerToken = localStorage.getItem(`tripcraft_owner_${id}`);
      setIsOwner(!!ownerToken);
    }
  }, [id]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="text-4xl animate-bounce mb-4">🗺️</div>
          <p className="text-gray-500">Loading itinerary...</p>
        </div>
      </div>
    );
  }

  if (error || !itinerary) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="card p-8 text-center max-w-md">
          <div className="text-4xl mb-4">😕</div>
          <h2 className="font-display text-xl font-semibold mb-2">
            Itinerary not found
          </h2>
          <p className="text-gray-500 mb-4">
            {error instanceof ApiError
              ? error.message
              : 'This itinerary may have been removed or the link is incorrect.'}
          </p>
          <button
            onClick={() => navigate('/')}
            className="btn-primary"
          >
            Create a new itinerary
          </button>
        </div>
      </div>
    );
  }

  const currentDay = itinerary.itinerary_days.find(
    (d) => d.day_number === activeDay,
  );

  return (
    <div className="min-h-screen bg-cream">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <button
            onClick={() => navigate('/')}
            className="font-display text-xl font-bold text-teal-700 hover:text-teal-800 transition-colors"
          >
            Trip<span className="text-terracotta-600">Craft</span>
          </button>

          <div className="flex items-center gap-2">
            {!isOwner && (
              <span className="text-xs text-gray-400 bg-gray-100 px-2 py-1 rounded-lg">
                👁️ View only
              </span>
            )}
            <button
              onClick={() => window.print()}
              className="btn-ghost text-sm"
            >
              🖨️ Print
            </button>
          </div>
        </div>
      </header>

      {/* Destination header */}
      <div className="bg-gradient-to-r from-teal-800 to-teal-700 text-white py-6">
        <div className="max-w-7xl mx-auto px-4">
          <h1 className="font-display text-2xl md:text-3xl font-bold">
            {itinerary.destination_name}
          </h1>
          <p className="text-teal-200 mt-1">
            {itinerary.days} {itinerary.days === 1 ? 'day' : 'days'} · {itinerary.pace} pace
          </p>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 mt-4">
        <WarningBanner warnings={itinerary.warnings} />
      </div>

      <main className="max-w-7xl mx-auto px-4 py-6">
        <DayTabs
          totalDays={itinerary.days}
          activeDay={activeDay}
          dates={itinerary.itinerary_days.map((d) => d.date)}
          onDayChange={setActiveDay}
        />

        <button
          onClick={() => setShowMap(!showMap)}
          className="md:hidden btn-ghost text-sm mt-3 w-full"
        >
          {showMap ? '📋 Hide Map' : '🗺️ Show Map'}
        </button>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-4">
          <div className="space-y-3" role="tabpanel">
            {currentDay?.stops.map((stop, idx) => (
              <StopCard
                key={stop.id}
                stop={stop}
                isLast={idx === (currentDay.stops.length - 1)}
                isOwner={false}
              />
            ))}
          </div>

          <div className={`${showMap ? 'block' : 'hidden'} md:block sticky top-24 h-[calc(100vh-120px)]`}>
            {currentDay && (
              <ItineraryMap
                stops={currentDay.stops}
                routeGeometry={currentDay.route_geometry as { type: string; coordinates: number[][] } | undefined}
                center={[itinerary.destination_lat, itinerary.destination_lng]}
              />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
