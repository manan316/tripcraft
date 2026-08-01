/**
 * DayTabs — tab bar for Day 1...N navigation.
 */

interface DayTabsProps {
  totalDays: number;
  activeDay: number;
  dates?: (string | undefined)[];
  onDayChange: (dayNumber: number) => void;
}

export default function DayTabs({
  totalDays,
  activeDay,
  dates,
  onDayChange,
}: DayTabsProps) {
  const formatDate = (dateStr?: string) => {
    if (!dateStr) return null;
    const d = new Date(dateStr);
    return d.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
  };

  return (
    <div className="flex gap-1.5 overflow-x-auto pb-2 scrollbar-none" role="tablist" aria-label="Itinerary days">
      {Array.from({ length: totalDays }, (_, i) => {
        const dayNum = i + 1;
        const isActive = dayNum === activeDay;
        const dateLabel = dates?.[i] ? formatDate(dates[i]) : null;

        return (
          <button
            key={dayNum}
            role="tab"
            aria-selected={isActive}
            aria-controls={`day-panel-${dayNum}`}
            onClick={() => onDayChange(dayNum)}
            id={`day-tab-${dayNum}`}
            className={`flex-shrink-0 px-4 py-2.5 rounded-xl font-medium text-sm transition-all duration-200
              ${
                isActive
                  ? 'bg-teal-700 text-white shadow-md'
                  : 'bg-white text-gray-600 border border-gray-200 hover:border-teal-300 hover:text-teal-700'
              }`}
          >
            <div>Day {dayNum}</div>
            {dateLabel && (
              <div className={`text-xs mt-0.5 ${isActive ? 'text-teal-200' : 'text-gray-400'}`}>
                {dateLabel}
              </div>
            )}
          </button>
        );
      })}
    </div>
  );
}
