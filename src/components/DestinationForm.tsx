/**
 * DestinationForm — hero form with destination input, days, preferences, pace, and start date.
 */

import { useState } from 'react';
import PreferenceChips from './PreferenceChips';
import PaceSelector from './PaceSelector';
import type { Pace, Preference, GenerateRequest, GeocodingCandidate } from '../types';

interface DestinationFormProps {
  onSubmit: (data: GenerateRequest) => void;
  isLoading: boolean;
  preselectedDestination?: GeocodingCandidate;
}

export default function DestinationForm({
  onSubmit,
  isLoading,
  preselectedDestination,
}: DestinationFormProps) {
  const [destination, setDestination] = useState(
    preselectedDestination?.display_name || '',
  );
  const [days, setDays] = useState(3);
  const [preferences, setPreferences] = useState<Preference[]>([]);
  const [pace, setPace] = useState<Pace>('balanced');
  const [startDate, setStartDate] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const data: GenerateRequest = {
      destination,
      days,
      preferences: [...preferences],
      pace,
      start_date: startDate || undefined,
    };

    // If we have a preselected destination from disambiguation
    if (preselectedDestination) {
      data.lat = preselectedDestination.lat;
      data.lng = preselectedDestination.lng;
      data.bbox = preselectedDestination.bbox || undefined;
    }

    onSubmit(data);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6" id="destination-form">
      {/* Destination */}
      <div>
        <label htmlFor="destination-input" className="block text-sm font-semibold text-gray-700 mb-2">
          Where are you going?
        </label>
        <input
          id="destination-input"
          type="text"
          value={destination}
          onChange={(e) => setDestination(e.target.value)}
          placeholder="e.g., Kyoto, Japan"
          className="input-field text-lg"
          required
          autoFocus
          disabled={!!preselectedDestination}
          aria-describedby="destination-hint"
        />
        <p id="destination-hint" className="text-xs text-gray-400 mt-1">
          Enter a city, town, or region name
        </p>
      </div>

      {/* Days */}
      <div>
        <label htmlFor="days-input" className="block text-sm font-semibold text-gray-700 mb-2">
          How many days?
        </label>
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setDays(Math.max(1, days - 1))}
            className="w-10 h-10 rounded-xl bg-white border-2 border-gray-200 text-lg font-bold
                       hover:border-teal-300 transition-all disabled:opacity-30"
            disabled={days <= 1}
            aria-label="Decrease days"
          >
            −
          </button>
          <input
            id="days-input"
            type="number"
            min={1}
            max={14}
            value={days}
            onChange={(e) => setDays(Math.max(1, Math.min(14, Number(e.target.value))))}
            className="w-16 text-center input-field text-lg font-bold"
            aria-label="Number of days"
          />
          <button
            type="button"
            onClick={() => setDays(Math.min(14, days + 1))}
            className="w-10 h-10 rounded-xl bg-white border-2 border-gray-200 text-lg font-bold
                       hover:border-teal-300 transition-all disabled:opacity-30"
            disabled={days >= 14}
            aria-label="Increase days"
          >
            +
          </button>
          <span className="text-sm text-gray-500">
            {days === 1 ? 'day' : 'days'}
          </span>
        </div>
      </div>

      {/* Preferences */}
      <div>
        <label className="block text-sm font-semibold text-gray-700 mb-2">
          What interests you? <span className="font-normal text-gray-400">(optional)</span>
        </label>
        <PreferenceChips
          selected={preferences}
          onChange={setPreferences}
        />
      </div>

      {/* Pace */}
      <div>
        <label className="block text-sm font-semibold text-gray-700 mb-2">
          Trip pace
        </label>
        <PaceSelector value={pace} onChange={setPace} />
      </div>

      {/* Start date */}
      <div>
        <label htmlFor="start-date-input" className="block text-sm font-semibold text-gray-700 mb-2">
          Start date <span className="font-normal text-gray-400">(optional, for day labeling)</span>
        </label>
        <input
          id="start-date-input"
          type="date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="input-field"
          aria-label="Trip start date"
        />
      </div>

      {/* Submit */}
      <button
        type="submit"
        disabled={isLoading || !destination.trim()}
        className="btn-primary w-full text-lg py-4"
        id="generate-btn"
      >
        {isLoading ? (
          <span className="flex items-center justify-center gap-2">
            <span className="animate-spin">⏳</span> Generating...
          </span>
        ) : (
          '✨ Generate Itinerary'
        )}
      </button>
    </form>
  );
}
