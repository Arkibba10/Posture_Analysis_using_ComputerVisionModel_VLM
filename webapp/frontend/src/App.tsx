import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { MotionConfig } from 'framer-motion';
import { AppShell } from './components/AppShell';
import { ThemeProvider } from './lib/theme';
import Home from './pages/Home';
import Review from './pages/Review';
import ReviewUpload from './pages/ReviewUpload';
import ReviewLive from './pages/ReviewLive';
import Processing from './pages/Processing';
import SampleResult from './pages/SampleResult';
import WeeklyReportPage from './pages/WeeklyReport';
import Onboarding from './pages/Onboarding';
import Programs from './pages/Programs';
import Plan from './pages/Plan';
import Library from './pages/Library';
import WorkoutPlayer from './pages/WorkoutPlayer';
import Streaks from './pages/Streaks';
import ProgressPage from './pages/Progress';
import Nutrition from './pages/Nutrition';
import Recovery from './pages/Recovery';
import ConnectedDevices from './pages/Devices';
import Profile from './pages/Profile';
import AdminOverview from './pages/AdminOverview';
import AdminReviewer from './pages/AdminReviewer';
import Labs from './pages/Labs';

function App() {
  return (
    <MotionConfig reducedMotion="user">
      <ThemeProvider>
        <BrowserRouter>
          <AppShell>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/review" element={<Review />} />
              <Route path="/review/upload" element={<ReviewUpload />} />
              <Route path="/review/session/:id" element={<Processing />} />
              <Route path="/review/sample/:name" element={<SampleResult />} />
              <Route path="/review/live" element={<ReviewLive />} />
              <Route path="/review/report" element={<WeeklyReportPage />} />
              <Route path="/labs" element={<Labs />} />
              <Route path="/train" element={<Programs />} />
              <Route path="/train/plan" element={<Plan />} />
              <Route path="/train/library" element={<Library />} />
              <Route path="/train/workout" element={<WorkoutPlayer />} />
              <Route path="/progress" element={<ProgressPage />} />
              <Route path="/progress/streaks" element={<Streaks />} />
              <Route path="/nutrition" element={<Nutrition />} />
              <Route path="/recovery" element={<Recovery />} />
              <Route path="/onboarding" element={<Onboarding />} />
              <Route path="/profile" element={<Profile />} />
              <Route path="/profile/devices" element={<ConnectedDevices />} />
              <Route path="/admin" element={<AdminOverview />} />
              <Route path="/admin/reviewer" element={<AdminReviewer />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </AppShell>
        </BrowserRouter>
      </ThemeProvider>
    </MotionConfig>
  );
}

export default App;
