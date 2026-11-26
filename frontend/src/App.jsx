import { Navigate, Route, Routes } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import { useAuth } from './context/AuthContext'
import AppLayout from './components/Layout'
import Landing from './pages/Landing'
import { ForgotPassword, Login, Register, ResetPassword } from './pages/Auth'
import Dashboard from './pages/Dashboard'
import Profile from './pages/Profile'
import { ResumeManagement, ResumeUpload } from './pages/Resumes'
import { ATSAnalyzer, ATSHistory, ATSResults } from './pages/ATS'
import { CareerRecommendations, CareerRoadmap, SkillGap } from './pages/Career'
import ResumeEnhancement from './pages/Enhancement'
import { InterviewPrep, InterviewQuestions } from './pages/Interview'
import Settings from './pages/Settings'
import Help from './pages/Help'

function Protected({ children }) {
  const { isAuthenticated, loading } = useAuth()
  if (loading) return <div className="flex min-h-screen items-center justify-center bg-canvas"><Loader2 className="animate-spin text-primary-500" size={32} /></div>
  return isAuthenticated ? children : <Navigate to="/login" replace />
}

function Guest({ children }) {
  const { isAuthenticated, loading } = useAuth()
  if (loading) return <div className="flex min-h-screen items-center justify-center bg-canvas"><Loader2 className="animate-spin text-primary-500" size={32} /></div>
  return isAuthenticated ? <Navigate to="/app/dashboard" replace /> : children
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Guest><Login /></Guest>} />
      <Route path="/register" element={<Guest><Register /></Guest>} />
      <Route path="/forgot-password" element={<Guest><ForgotPassword /></Guest>} />
      <Route path="/reset-password" element={<Guest><ResetPassword /></Guest>} />
      <Route path="/app" element={<Protected><AppLayout /></Protected>}>
        <Route index element={<Navigate to="/app/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="profile" element={<Profile />} />
        <Route path="resumes" element={<ResumeManagement />} />
        <Route path="resumes/upload" element={<ResumeUpload />} />
        <Route path="ats" element={<ATSAnalyzer />} />
        <Route path="ats/results/:id" element={<ATSResults />} />
        <Route path="ats/history" element={<ATSHistory />} />
        <Route path="career" element={<CareerRecommendations />} />
        <Route path="career/skill-gap" element={<SkillGap />} />
        <Route path="career/roadmap" element={<CareerRoadmap />} />
        <Route path="enhancement" element={<ResumeEnhancement />} />
        <Route path="interview" element={<InterviewPrep />} />
        <Route path="interview/questions/:id" element={<InterviewQuestions />} />
        <Route path="settings" element={<Settings />} />
        <Route path="help" element={<Help />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
