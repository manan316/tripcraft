/**
 * StopCard — single stop display with name, time, description, and confidence badges.
 */

import type { Stop } from '../types';
import { CATEGORY_ICONS } from '../types';

interface StopCardProps {
  stop: Stop;
  isLast: boolean;
  isOwner: boolean;
  onRemove?: () => void;
  onSwap?: () => void;
}

export default function StopCard({
  stop,
  isLast,
  isOwner,
  onRemove,
  onSwap,
}: StopCardProps) {
  const icon = CATEGORY_ICONS[stop.category] || '📍';

  return (
    <div className="animate-fade-up">
      <div className="card p-4 group" id={`stop-${stop.id}`}>
        <div className="flex items-start gap-3">
          {/* Sequence number */}
          <div className="flex-shrink-0 w-8 h-8 rounded-full bg-teal-700 text-white
                          flex items-center justify-center text-sm font-bold shadow-sm">
            {stop.sequence_order}
          </div>

          <div className="flex-1 min-w-0">
            {/* Header */}
            <div className="flex items-center gap-2 mb-1">
              <span className="text-lg" aria-hidden="true">{icon}</span>
              <h4 className="font-display font-semibold text-lg text-charcoal truncate">
                {stop.name}
              </h4>
            </div>

            {/* Category & time */}
            <div className="flex flex-wrap items-center gap-2 text-sm text-gray-500 mb-2">
              <span>{stop.category}</span>
              <span className="text-gray-300">·</span>
              <span className="font-medium text-teal-700">{stop.suggested_start_time}</span>
              <span className="text-gray-300">·</span>
              <span>{stop.suggested_duration_minutes} min</span>
            </div>

            {/* Description */}
            {stop.description && (
              <p className="text-sm text-gray-600 leading-relaxed mb-2">
                {stop.description}
              </p>
            )}

            {/* Badges */}
            <div className="flex flex-wrap gap-1.5 mb-2">
              {stop.hours_confidence === 'estimated' && (
                <span
                  className="badge badge-estimated"
                  title="Opening hours are estimated based on typical hours for this venue type"
                >
                  ⏰ Hours estimated
                </span>
              )}
              {stop.hours_confidence === 'known' && (
                <span className="badge badge-routed" title="Opening hours confirmed from OpenStreetMap data">
                  ✓ Hours confirmed
                </span>
              )}
              {stop.routing_confidence === 'estimated' && (
                <span
                  className="badge badge-estimated"
                  title="Route time estimated from straight-line distance (OSRM unavailable)"
                >
                  📏 Route estimated
                </span>
              )}
              {stop.wikipedia_title && (
                <span className="badge bg-blue-100 text-blue-700" title="Description from Wikipedia">
                  📖 Wikipedia
                </span>
              )}
            </div>

            {/* Actions (owner only) */}
            {isOwner && (
              <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
                {onSwap && (
                  <button
                    onClick={onSwap}
                    className="btn-ghost text-xs py-1 px-2"
                    id={`swap-${stop.id}`}
                    aria-label={`Find alternatives for ${stop.name}`}
                  >
                    🔄 Swap
                  </button>
                )}
                {onRemove && (
                  <button
                    onClick={onRemove}
                    className="btn-ghost text-xs py-1 px-2 text-red-600 hover:bg-red-50"
                    id={`remove-${stop.id}`}
                    aria-label={`Remove ${stop.name}`}
                  >
                    ✕ Remove
                  </button>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Travel time connector */}
        {!isLast && stop.travel_time_to_next_minutes && (
          <div className="flex items-center gap-2 ml-4 mt-3 pt-3 border-t border-gray-100">
            <div className="w-8 flex justify-center">
              <div className="w-0.5 h-6 bg-teal-200" />
            </div>
            <span className="text-xs text-gray-400 font-medium">
              🚶 {stop.travel_time_to_next_minutes} min walk
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
