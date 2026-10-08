import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { SettingsProvider } from './context/SettingsContext';
import Home from './pages/Home';
import Login from './pages/Login';
import Signup from './pages/Signup';
import Application from './pages/Application';
import ForgotPassword from './pages/ForgotPassword';
import ForgotUsername from './pages/ForgotUsername';
import ResetPassword from './pages/ResetPassword';
import AdminDashboard from './pages/AdminDashboard';
import Platform from './pages/Platform';
import Compliance from './pages/Compliance';
import Security from './pages/Security';
import Support from './pages/Support';
import PrivacyPolicy from './pages/PrivacyPolicy';
import TermsOfService from './pages/TermsOfService';
import UserSupport from './pages/UserSupport';
import { SupportProvider } from './context/SupportContext';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <div className="flex items-center justify-center min-h-screen bg-gray-50">Loading...</div>;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
};

const AdminRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, user, isLoading } = useAuth();

  if (isLoading) {
    return <div className="flex items-center justify-center min-h-screen bg-gray-50">Loading...</div>;
  }

  if (!isAuthenticated || user?.role !== 'admin') {
    return <Navigate to="/app" replace />;
  }

  return <>{children}</>;
};

const App: React.FC = () => {
  return (
    <AuthProvider>
      <SettingsProvider>
        <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/forgot-username" element={<ForgotUsername />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          <Route path="/platform" element={<Platform />} />
          <Route path="/compliance" element={<Compliance />} />
          <Route path="/security" element={<Security />} />
          <Route path="/support" element={<Support />} />
          <Route path="/privacy-policy" element={<PrivacyPolicy />} />
          <Route path="/terms-of-service" element={<TermsOfService />} />
          <Route 
            path="/app" 
            element={
              <ProtectedRoute>
                <Application />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/app/support" 
            element={
              <ProtectedRoute>
                <SupportProvider>
                  <UserSupport />
                </SupportProvider>
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/app/:chatId" 
            element={
              <ProtectedRoute>
                <Application />
              </ProtectedRoute>
            } 
          />
          <Route 
            path="/admin" 
            element={
              <AdminRoute>
                <SupportProvider>
                  <AdminDashboard />
                </SupportProvider>
              </AdminRoute>
            } 
          />
        </Routes>
      </BrowserRouter>
      </SettingsProvider>
    </AuthProvider>
  );
};

export default App;
