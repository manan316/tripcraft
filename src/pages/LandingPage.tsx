/**
 * LandingPage — hero section with form, handles disambiguation and generation.
 */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import DestinationForm from '../components/DestinationForm';
import DisambiguationList from '../components/DisambiguationList';
import LoadingProgress from '../components/LoadingProgress';
import { api, ApiError } from '../api/client';
import type {
  GenerateRequest,
  GeocodingCandidate,
  Itinerary,
} from '../types';

export default function LandingPage() {
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(false);
  const [candidates, setCandidates] = useState<GeocodingCandidate[] | null>(null);
  const [selectedCandidate, setSelectedCandidate] = useState<GeocodingCandidate | null>(null);
  const [lastRequest, setLastRequest] = useState<GenerateRequest | null>(null);

  const handleSubmit = async (data: GenerateRequest) => {
    setIsLoading(true);
    setCandidates(null);
    setLastRequest(data);

    try {
      const result = await api.generateItinerary(data) as Itinerary;

      // Check if disambiguation is needed
      if (result.needs_disambiguation && result.candidates) {
        setCandidates(result.candidates);
        setIsLoading(false);
        return;
      }

      // Success — navigate to results
      // Store itinerary in sessionStorage for the results page
      sessionStorage.setItem('tripcraft_current_itinerary', JSON.stringify(result));
      navigate('/itinerary/new');
    } catch (err) {
      if (err instanceof ApiError) {
        toast.error(err.message);
      } else {
        toast.error('Something went wrong. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleCandidateSelect = async (candidate: GeocodingCandidate) => {
    setSelectedCandidate(candidate);
    setCandidates(null);

    if (lastRequest) {
      const data: GenerateRequest = {
        ...lastRequest,
        destination: candidate.display_name,
        lat: candidate.lat,
        lng: candidate.lng,
        bbox: candidate.bbox || undefined,
      };
      await handleSubmit(data);
    }
  };

  const handleCancelDisambiguation = () => {
    setCandidates(null);
    setSelectedCandidate(null);
  };

  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <header className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-teal-800 via-teal-700 to-teal-900" />
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-20 left-10 w-72 h-72 bg-terracotta-400 rounded-full blur-3xl" />
          <div className="absolute bottom-10 right-10 w-96 h-96 bg-teal-400 rounded-full blur-3xl" />
        </div>

        <div className="relative z-10 max-w-5xl mx-auto px-4 py-16 md:py-24">
          <div className="text-center mb-12 animate-fade-up">
            <h1 className="font-display text-5xl md:text-7xl font-bold text-white mb-4 tracking-tight">
              Trip<span className="text-terracotta-300">Craft</span>
            </h1>
            <p className="text-teal-200 text-lg md:text-xl max-w-2xl mx-auto leading-relaxed">
              Craft your perfect travel itinerary with AI-powered recommendations.
              Enter your destination and we'll build a day-by-day plan with interactive maps.
            </p>
          </div>

          {/* Form Card */}
          <div className="max-w-xl mx-auto">
            <div className="card-glass p-6 md:p-8 animate-slide-up">
              {candidates ? (
                <DisambiguationList
                  candidates={candidates}
                  onSelect={handleCandidateSelect}
                  onCancel={handleCancelDisambiguation}
                />
              ) : isLoading ? (
                <LoadingProgress isLoading={isLoading} />
              ) : (
                <DestinationForm
                  onSubmit={handleSubmit}
                  isLoading={isLoading}
                  preselectedDestination={selectedCandidate || undefined}
                />
              )}
            </div>
          </div>
        </div>
      </header>

      {/* Features Section */}
      <section className="max-w-5xl mx-auto px-4 py-16">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            {
              icon: '🗺️',
              title: 'Smart Routing',
              desc: 'Stops optimized by location to minimize travel time between attractions.',
            },
            {
              icon: '⏰',
              title: 'Time-Aware',
              desc: 'Scheduling respects opening hours and suggests realistic visit durations.',
            },
            {
              icon: '🆓',
              title: '100% Free',
              desc: 'Powered by open data from OpenStreetMap, Wikipedia, and OSRM — no hidden fees.',
            },
          ].map((feature) => (
            <div key={feature.title} className="card p-6 text-center hover:scale-[1.02] transition-transform duration-300">
              <div className="text-4xl mb-3">{feature.icon}</div>
              <h3 className="font-display text-lg font-semibold mb-2">{feature.title}</h3>
              <p className="text-sm text-gray-500">{feature.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-200 py-8 text-center text-sm text-gray-400">
        <p>
          TripCraft — Built with OpenStreetMap, Wikipedia, and OSRM open data.
        </p>
        <p className="mt-1">
          Data © <a href="https://www.openstreetmap.org/copyright" className="underline hover:text-teal-700">OpenStreetMap</a> contributors
        </p>
      </footer>
    </div>
  );
}
