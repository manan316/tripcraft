import { Routes, Route } from 'react-router-dom';
import LandingPage from './pages/LandingPage';
import ItineraryPage from './pages/ItineraryPage';
import SavedItineraryPage from './pages/SavedItineraryPage';

function App() {
  return (
    <div className="min-h-screen bg-cream">
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/itinerary/new" element={<ItineraryPage />} />
        <Route path="/itinerary/:id" element={<SavedItineraryPage />} />
      </Routes>
    </div>
  );
}

export default App;
