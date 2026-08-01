/**
 * ItineraryPage — results page displaying generated itinerary with day tabs,
 * stop cards, interactive map, and save/share controls.
 */

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import DayTabs from '../components/DayTabs';
import StopCard from '../components/StopCard';
import ItineraryMap from '../components/ItineraryMap';
import WarningBanner from '../components/WarningBanner';
import SaveShareBar from '../components/SaveShareBar';
import AlternativesModal from '../components/AlternativesModal';
import { api, ApiError } from '../api/client';
import type { Itinerary, AlternativeStop } from '../types';

export default function ItineraryPage() {
  const navigate = useNavigate();
  const [itinerary, setItinerary] = useState<Itinerary | null>(null);
  const [activeDay, setActiveDay] = useState(1);
  const [isSaved, setIsSaved] = useState(false);
  const [showMap, setShowMap] = useState(true);

  // Swap alternatives modal state
  const [swapModalOpen, setSwapModalOpen] = useState(false);
  const [swapStopName, setSwapStopName] = useState('');
  const [swapAlternatives, setSwapAlternatives] = useState<AlternativeStop[]>([]);
  const [swapLoading, setSwapLoading] = useState(false);

  useEffect(() => {
    const stored = sessionStorage.getItem('tripcraft_current_itinerary');
    if (stored) {
      setItinerary(JSON.parse(stored));
    } else {
      navigate('/');
    }
  }, [navigate]);

  if (!itinerary) return null;

  const currentDay = itinerary.itinerary_days.find(
    (d) => d.day_number === activeDay,
  );

  const handleRemoveStop = async (stopId: string) => {
    if (!currentDay) return;

    try {
      await api.removeStop(itinerary.id, activeDay, stopId);
      // Remove from local state
      const updatedDays = itinerary.itinerary_days.map((day) => {
        if (day.day_number === activeDay) {
          return {
            ...day,
            stops: day.stops.filter((s) => s.id !== stopId),
          };
        }
        return day;
      });
      setItinerary({ ...itinerary, itinerary_days: updatedDays });
      toast.success('Stop removed');
    } catch (err) {
      // For unsaved itinerary, just remove locally
      const updatedDays = itinerary.itinerary_days.map((day) => {
        if (day.day_number === activeDay) {
          return {
            ...day,
            stops: day.stops.filter((s) => s.id !== stopId)
              .map((s, idx) => ({ ...s, sequence_order: idx + 1 })),
          };
        }
        return day;
      });
      setItinerary({ ...itinerary, itinerary_days: updatedDays });
      toast.success('Stop removed');
    }
  };

  const handleSwapStop = async (stopId: string, stopName: string) => {
    setSwapStopName(stopName);
    setSwapModalOpen(true);
    setSwapLoading(true);

    try {
      const result = await api.swapStop(itinerary.id, activeDay, stopId);
      setSwapAlternatives(result.alternatives);
    } catch (err) {
      if (err instanceof ApiError) {
        toast.error(err.message);
      } else {
        toast.error('Could not load alternatives');
      }
      setSwapModalOpen(false);
    } finally {
      setSwapLoading(false);
    }
  };

  const handleSelectAlternative = (alt: AlternativeStop) => {
    // Replace the stop in local state
    const updatedDays = itinerary.itinerary_days.map((day) => {
      if (day.day_number === activeDay) {
        return {
          ...day,
          stops: day.stops.map((s) =>
            s.name === swapStopName
              ? {
                  ...s,
                  osm_id: alt.osm_id,
                  name: alt.name,
                  category: alt.category,
                  lat: alt.lat,
                  lng: alt.lng,
                  score: alt.score,
                  description: alt.description || s.description,
                }
              : s,
          ),
        };
      }
      return day;
    });
    setItinerary({ ...itinerary, itinerary_days: updatedDays });
    setSwapModalOpen(false);
    toast.success(`Swapped to ${alt.name}`);
  };

  const handleSaved = (shareUrl: string) => {
    setIsSaved(true);
    // Update URL without full reload
    window.history.pushState({}, '', shareUrl);
  };

  return (
    <div className="min-h-screen bg-cream">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-30 no-print">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <button
            onClick={() => navigate('/')}
            className="font-display text-xl font-bold text-teal-700 hover:text-teal-800 transition-colors"
            id="logo-link"
          >
            Trip<span className="text-terracotta-600">Craft</span>
          </button>

          <SaveShareBar
            itinerary={itinerary}
            isSaved={isSaved}
            onSaved={handleSaved}
          />
        </div>
      </header>

      {/* Destination header */}
      <div className="bg-gradient-to-r from-teal-800 to-teal-700 text-white py-6 print:py-4">
        <div className="max-w-7xl mx-auto px-4">
          <h1 className="font-display text-2xl md:text-3xl font-bold">
            {itinerary.destination_name}
          </h1>
          <p className="text-teal-200 mt-1">
            {itinerary.days} {itinerary.days === 1 ? 'day' : 'days'} · {itinerary.pace} pace
            {itinerary.preferences.length > 0 && ` · ${itinerary.preferences.join(', ')}`}
          </p>
        </div>
      </div>

      {/* Warnings */}
      <div className="max-w-7xl mx-auto px-4 mt-4">
        <WarningBanner warnings={itinerary.warnings} />
      </div>

      {/* Main content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {/* Day tabs */}
        <DayTabs
          totalDays={itinerary.days}
          activeDay={activeDay}
          dates={itinerary.itinerary_days.map((d) => d.date)}
          onDayChange={setActiveDay}
        />

        {/* Mobile map toggle */}
        <button
          onClick={() => setShowMap(!showMap)}
          className="md:hidden btn-ghost text-sm mt-3 w-full no-print"
          id="toggle-map"
        >
          {showMap ? '📋 Hide Map' : '🗺️ Show Map'}
        </button>

        {/* Content grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-4">
          {/* Stops list */}
          <div
            className="space-y-3"
            role="tabpanel"
            id={`day-panel-${activeDay}`}
            aria-labelledby={`day-tab-${activeDay}`}
          >
            {currentDay?.stops.map((stop, idx) => (
              <StopCard
                key={stop.id}
                stop={stop}
                isLast={idx === (currentDay.stops.length - 1)}
                isOwner={!isSaved}
                onRemove={() => handleRemoveStop(stop.id)}
                onSwap={() => handleSwapStop(stop.osm_id, stop.name)}
              />
            ))}

            {currentDay?.stops.length === 0 && (
              <div className="card p-8 text-center text-gray-400">
                <p>No stops for this day.</p>
              </div>
            )}
          </div>

          {/* Map */}
          <div className={`${showMap ? 'block' : 'hidden'} md:block sticky top-24 h-[calc(100vh-120px)] print:hidden`}>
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

      {/* Alternatives modal */}
      <AlternativesModal
        isOpen={swapModalOpen}
        alternatives={swapAlternatives}
        stopName={swapStopName}
        onSelect={handleSelectAlternative}
        onClose={() => setSwapModalOpen(false)}
        isLoading={swapLoading}
      />
    </div>
  );
}
