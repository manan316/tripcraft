/**
 * SaveShareBar — save itinerary, copy share link, export/print.
 */

import { useState } from 'react';
import toast from 'react-hot-toast';
import { api } from '../api/client';
import type { Itinerary } from '../types';

interface SaveShareBarProps {
  itinerary: Itinerary;
  isSaved: boolean;
  onSaved?: (shareUrl: string, ownerToken: string) => void;
}

export default function SaveShareBar({
  itinerary,
  isSaved,
  onSaved,
}: SaveShareBarProps) {
  const [saving, setSaving] = useState(false);
  const [shareUrl, setShareUrl] = useState<string | null>(null);

  const handleSave = async () => {
    setSaving(true);
    try {
      const result = await api.saveItinerary(itinerary);
      setShareUrl(result.share_url);

      // Store owner token in localStorage
      localStorage.setItem(`tripcraft_owner_${result.itinerary_id}`, result.owner_token);

      onSaved?.(result.share_url, result.owner_token);
      toast.success('Itinerary saved! Share link copied.');

      // Copy share URL
      const fullUrl = `${window.location.origin}${result.share_url}`;
      await navigator.clipboard.writeText(fullUrl);
    } catch (err) {
      toast.error('Failed to save itinerary. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  const handleCopyLink = async () => {
    if (!shareUrl) return;
    const fullUrl = `${window.location.origin}${shareUrl}`;
    await navigator.clipboard.writeText(fullUrl);
    toast.success('Share link copied!');
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="flex flex-wrap items-center gap-2 no-print" id="save-share-bar">
      {!isSaved && !shareUrl && (
        <button
          onClick={handleSave}
          disabled={saving}
          className="btn-primary text-sm"
          id="save-itinerary-btn"
        >
          {saving ? (
            <span className="flex items-center gap-2">
              <span className="animate-spin">⏳</span> Saving...
            </span>
          ) : (
            '💾 Save Itinerary'
          )}
        </button>
      )}

      {shareUrl && (
        <button
          onClick={handleCopyLink}
          className="btn-secondary text-sm"
          id="copy-link-btn"
        >
          🔗 Copy Share Link
        </button>
      )}

      <button
        onClick={handlePrint}
        className="btn-ghost text-sm"
        id="print-btn"
        aria-label="Print or export as PDF"
      >
        🖨️ Print / PDF
      </button>
    </div>
  );
}
