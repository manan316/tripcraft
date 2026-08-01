/**
 * LoadingProgress — staged progress with status text and skeleton.
 */

import { useState, useEffect } from 'react';

interface LoadingProgressProps {
  isLoading: boolean;
}

const STAGES = [
  { text: 'Locating destination...', icon: '📍', duration: 2000 },
  { text: 'Finding places to visit...', icon: '🔍', duration: 3000 },
  { text: 'Optimizing your route...', icon: '🗺️', duration: 3000 },
  { text: 'Finalizing itinerary...', icon: '✨', duration: 2000 },
];

export default function LoadingProgress({ isLoading }: LoadingProgressProps) {
  const [stageIndex, setStageIndex] = useState(0);

  useEffect(() => {
    if (!isLoading) {
      setStageIndex(0);
      return;
    }

    const timers: ReturnType<typeof setTimeout>[] = [];
    let cumulative = 0;

    STAGES.forEach((_, idx) => {
      if (idx > 0) {
        cumulative += STAGES[idx - 1].duration;
        timers.push(setTimeout(() => setStageIndex(idx), cumulative));
      }
    });

    return () => timers.forEach(clearTimeout);
  }, [isLoading]);

  if (!isLoading) return null;

  const stage = STAGES[stageIndex];
  const progress = ((stageIndex + 1) / STAGES.length) * 100;

  return (
    <div className="animate-fade-up" role="status" aria-live="polite">
      <div className="card-glass p-8 max-w-md mx-auto text-center">
        <div className="text-4xl mb-4 animate-bounce">{stage.icon}</div>
        <p className="font-display text-lg font-semibold text-charcoal mb-4">
          {stage.text}
        </p>

        {/* Progress bar */}
        <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden mb-6">
          <div
            className="h-full bg-gradient-to-r from-teal-600 to-terracotta-500 rounded-full transition-all duration-700 ease-out"
            style={{ width: `${progress}%` }}
          />
        </div>

        {/* Skeleton preview */}
        <div className="space-y-3">
          <div className="skeleton h-4 w-3/4 mx-auto" />
          <div className="skeleton h-3 w-1/2 mx-auto" />
          <div className="skeleton h-3 w-2/3 mx-auto" />
        </div>

        <p className="text-xs text-gray-400 mt-4">
          This may take 5–12 seconds due to free API rate limits
        </p>
      </div>
    </div>
  );
}
