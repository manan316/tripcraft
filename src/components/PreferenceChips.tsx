/**
 * PreferenceChips — multi-select chip toggles for trip categories.
 */

import { PREFERENCE_OPTIONS, CATEGORY_ICONS, type Preference } from '../types';

interface PreferenceChipsProps {
  selected: Preference[];
  onChange: (selected: Preference[]) => void;
}

export default function PreferenceChips({ selected, onChange }: PreferenceChipsProps) {
  const toggle = (pref: Preference) => {
    if (selected.includes(pref)) {
      onChange(selected.filter((p) => p !== pref));
    } else {
      onChange([...selected, pref]);
    }
  };

  return (
    <div className="flex flex-wrap gap-2" role="group" aria-label="Trip preferences">
      {PREFERENCE_OPTIONS.map((pref) => {
        const isActive = selected.includes(pref);
        return (
          <button
            key={pref}
            type="button"
            onClick={() => toggle(pref)}
            className={`chip ${isActive ? 'chip-active' : 'chip-inactive'}`}
            aria-pressed={isActive}
            id={`pref-chip-${pref.replace(/\s+/g, '-').toLowerCase()}`}
          >
            <span className="mr-1.5">{CATEGORY_ICONS[pref]}</span>
            {pref}
          </button>
        );
      })}
    </div>
  );
}
