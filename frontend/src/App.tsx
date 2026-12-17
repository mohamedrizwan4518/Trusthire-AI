import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { AppShell } from "@/components/layout/AppShell";
import { LoginPage, RegisterPage } from "@/pages/AuthPages";
import { OverviewPage } from "@/pages/OverviewPage";
import { ResumesPage } from "@/pages/ResumesPage";
import { JobsPage } from "@/pages/JobsPage";
import { MatchingPage } from "@/pages/MatchingPage";
import { CandidateProfilesPage } from "@/pages/CandidateProfilesPage";
import { EvidencePage } from "@/pages/EvidencePage";
import { CTFSPage } from "@/pages/CTFSPage";
import { ExplainabilityPage } from "@/pages/ExplainabilityPage";
import { FairnessPage } from "@/pages/FairnessPage";
import { SkillGapsPage } from "@/pages/SkillGapsPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SettingsPage } from "@/pages/SettingsPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-background text-foreground flex items-center justify-center text-sm">
        Loading TrustHire AI...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route index element={<OverviewPage />} />
              <Route path="resumes" element={<ResumesPage />} />
              <Route path="jobs" element={<JobsPage />} />
              <Route path="matching" element={<MatchingPage />} />
              <Route path="candidates" element={<CandidateProfilesPage />} />
              <Route path="evidence" element={<EvidencePage />} />
              <Route path="ctfs" element={<CTFSPage />} />
              <Route path="explainability" element={<ExplainabilityPage />} />
              <Route path="fairness" element={<FairnessPage />} />
              <Route path="skill-gaps" element={<SkillGapsPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
