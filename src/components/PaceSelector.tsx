/**
 * PaceSelector — radio group for trip pace (Relaxed / Balanced / Packed).
 */

import type { Pace } from '../types';

interface PaceSelectorProps {
  value: Pace;
  onChange: (pace: Pace) => void;
}

const PACE_OPTIONS: { value: Pace; label: string; icon: string; description: string }[] = [
  { value: 'relaxed', label: 'Relaxed', icon: '🌅', description: '2–3 stops/day' },
  { value: 'balanced', label: 'Balanced', icon: '⚖️', description: '4–5 stops/day' },
  { value: 'packed', label: 'Packed', icon: '🚀', description: '6+ stops/day' },
];

export default function PaceSelector({ value, onChange }: PaceSelectorProps) {
  return (
    <div className="flex gap-3" role="radiogroup" aria-label="Trip pace">
      {PACE_OPTIONS.map((opt) => (
        <button
          key={opt.value}
          type="button"
          role="radio"
          aria-checked={value === opt.value}
          onClick={() => onChange(opt.value)}
          id={`pace-${opt.value}`}
          className={`flex-1 p-3 rounded-xl border-2 text-center transition-all duration-200 cursor-pointer
            ${
              value === opt.value
                ? 'border-teal-700 bg-teal-50 shadow-sm'
                : 'border-gray-200 bg-white hover:border-teal-300'
            }`}
        >
          <div className="text-xl mb-1">{opt.icon}</div>
          <div className="font-semibold text-sm">{opt.label}</div>
          <div className="text-xs text-gray-500 mt-0.5">{opt.description}</div>
        </button>
      ))}
    </div>
  );
}
