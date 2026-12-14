import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ProtectedRoute, PublicRoute } from "./components/auth/ProtectedRoute";
import { ToastContainer } from "./components/ui/Toast";
import { PageSkeleton } from "./components/ui/Skeleton";
import ErrorBoundary from "./components/ui/ErrorBoundary";

const LandingPage = lazy(() => import("./pages/LandingPage"));
const LoginSelector = lazy(() => import("./pages/LoginSelector"));
const AboutPage = lazy(() => import("./pages/AboutPage"));
const ContactPage = lazy(() => import("./pages/ContactPage"));
const ReportPage = lazy(() => import("./pages/ReportPage"));

const AlbusLogin = lazy(() => import("./pages/AlbusLogin"));
const AlbusDashboard = lazy(() => import("./pages/AlbusDashboard"));

const CompanyRegister = lazy(() => import("./pages/CompanyRegister"));
const CompanyLogin = lazy(() => import("./pages/CompanyLogin"));
const CompanyDashboard = lazy(() => import("./pages/CompanyDashboard"));
const CreateAssessment = lazy(() => import("./pages/CreateAssessment"));
const CreateQuestion = lazy(() => import("./pages/CreateQuestion"));
const SendAssessment = lazy(() => import("./pages/SendAssessment"));
const CompanyResults = lazy(() => import("./pages/CompanyResults"));
const AIDashboard = lazy(() => import("./pages/AIDashboard"));
const AnalyticsPage = lazy(() => import("./pages/AnalyticsPage"));
const QuestionBank = lazy(() => import("./pages/QuestionBank"));

const StudentLogin = lazy(() => import("./pages/StudentLogin"));
const StudentDashboard = lazy(() => import("./pages/StudentDashboard"));
const ExamPage = lazy(() => import("./pages/ExamPage"));
const ResultsPage = lazy(() => import("./pages/ResultsPage"));
const StudentRegister = lazy(() => import("./pages/StudentRegister"));
const StudentResults = lazy(() => import("./pages/StudentResults"));
const StudentProfile = lazy(() => import("./pages/StudentProfile"));
const TalentSearch = lazy(() => import("./pages/TalentSearch"));
const TalentProfile = lazy(() => import("./pages/TalentProfile"));
const Assistant = lazy(() => import("./pages/Assistant"));

const SuspenseWrapper = ({ children }) => {
  const { pathname } = useLocation();
  return (
    <ErrorBoundary resetKey={pathname}>
      <Suspense fallback={<div className="min-h-screen bg-surface flex items-center justify-center"><PageSkeleton /></div>}>
        {children}
      </Suspense>
    </ErrorBoundary>
  );
};

export default function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <ThemeProvider>
          <AuthProvider>
            <a href="#main-content" className="skip-link">Skip to content</a>
            <ToastContainer />
            <Routes>
              <Route path="/" element={<SuspenseWrapper><LandingPage /></SuspenseWrapper>} />
              <Route path="/login" element={<SuspenseWrapper><PublicRoute><LoginSelector /></PublicRoute></SuspenseWrapper>} />
              <Route path="/about" element={<SuspenseWrapper><AboutPage /></SuspenseWrapper>} />
              <Route path="/contact" element={<SuspenseWrapper><ContactPage /></SuspenseWrapper>} />
              <Route path="/report" element={<SuspenseWrapper><ReportPage /></SuspenseWrapper>} />

              <Route path="/albus/login" element={<SuspenseWrapper><AlbusLogin /></SuspenseWrapper>} />
              <Route path="/albus/dashboard" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["albus"]}><AlbusDashboard /></ProtectedRoute></SuspenseWrapper>
              } />

              <Route path="/company/register" element={<SuspenseWrapper><CompanyRegister /></SuspenseWrapper>} />
              <Route path="/company/login" element={<SuspenseWrapper><CompanyLogin /></SuspenseWrapper>} />
              <Route path="/company/dashboard" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><CompanyDashboard /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/assessments/create" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><CreateAssessment /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/questions" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><QuestionBank /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/questions/create" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><CreateQuestion /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/assessments/:id/send" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><SendAssessment /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/results/:id" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><CompanyResults /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/ai-dashboard" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><AIDashboard /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/analytics" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><AnalyticsPage /></ProtectedRoute></SuspenseWrapper>
              } />

              <Route path="/company/students" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><TalentSearch /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/company/students/:albusId" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company"]}><TalentProfile /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/assistant" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["company", "student", "albus"]}><Assistant /></ProtectedRoute></SuspenseWrapper>
              } />

              <Route path="/student/login" element={<SuspenseWrapper><StudentLogin /></SuspenseWrapper>} />
              <Route path="/student/register" element={<SuspenseWrapper><StudentRegister /></SuspenseWrapper>} />
              <Route path="/student/results" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["student"]}><StudentResults /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/student/profile" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["student"]}><StudentProfile /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/student/dashboard" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["student"]}><StudentDashboard /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/exam/:sessionId" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["student"]}><ExamPage /></ProtectedRoute></SuspenseWrapper>
              } />
              <Route path="/results/:sessionId" element={
                <SuspenseWrapper><ProtectedRoute allowedRoles={["student"]}><ResultsPage /></ProtectedRoute></SuspenseWrapper>
              } />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </AuthProvider>
        </ThemeProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
