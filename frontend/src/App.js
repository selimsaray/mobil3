import { useEffect, useState } from 'react';
import '@/App.css';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import { MsalProvider } from "@azure/msal-react";
import { PublicClientApplication } from "@azure/msal-browser";
import { msalConfig } from './authConfig';
import LandingPage from './components/LandingPage';
import Dashboard from './components/Dashboard';
import { Toaster } from './components/ui/sonner';
import { useMobileOptimization } from './hooks/useMobileOptimization';
import { Capacitor } from '@capacitor/core';

const msalInstance = new PublicClientApplication(msalConfig);

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
// BACKEND_URL already contains /api path, so we use it directly
const API = BACKEND_URL;

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const { isMobile, isOnline, platform } = useMobileOptimization();

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const response = await axios.get(`${API}/auth/me`, { withCredentials: true });
      setUser(response.data);
    } catch (error) {
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = async (name = "Demo User", email = "demo@example.com") => {
    console.log('[LOGIN] Starting login...', { name, email, apiUrl: `${API}/auth/login` });
    
    try {
      const formData = new FormData();
      formData.append('name', name);
      formData.append('email', email);
      
      console.log('[LOGIN] Sending request to backend...');
      const response = await axios.post(`${API}/auth/login`, formData, { withCredentials: true });
      
      console.log('[LOGIN] Login successful!', response.data);
      setUser(response.data.user);
    } catch (error) {
      console.error('[LOGIN ERROR]', error);
      console.error('[LOGIN ERROR] Details:', error.response?.data);
      console.error('[LOGIN ERROR] Status code:', error.response?.status);
      
      const errorMsg = error.response?.data?.detail || error.message || 'Bilinmeyen hata';
      alert(`Giris basarisiz!\n\nHata: ${errorMsg}\n\nKonsolu kontrol edin (F12)`);
    }
  };

  const handleLogout = async () => {
    try {
      await axios.post(`${API}/auth/logout`, {}, { withCredentials: true });
      setUser(null);
      window.location.href = '/';
    } catch (error) {
      console.error('Logout failed:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-600">Yükleniyor...</p>
        </div>
      </div>
    );
  }

  return (
    <MsalProvider instance={msalInstance}>
      <div className="App">
        <Toaster position="top-right" />
        <BrowserRouter basename="/expense">
          <Routes>
            <Route path="/" element={user ? <Navigate to="/dashboard" /> : <LandingPage onLogin={handleLogin} />} />
            <Route path="/dashboard" element={user ? <Dashboard user={user} onLogout={handleLogout} /> : <Navigate to="/" />} />
            <Route path="/auth/callback" element={<AuthCallback setUser={setUser} />} />
          </Routes>
        </BrowserRouter>
      </div>
    </MsalProvider>
  );
}

// Auth Callback Component
function AuthCallback({ setUser }) {
  const [loading, setLoading] = useState(true);
  
  useEffect(() => {
    handleCallback();
  }, []);
  
  const handleCallback = async () => {
    try {
      // Handle Microsoft redirect response
      const response = await msalInstance.handleRedirectPromise();
      
      if (response && response.accessToken) {
        // Send token to backend
        const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
        const authResponse = await fetch(`${API}/auth/microsoft`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
          body: JSON.stringify({ access_token: response.accessToken })
        });
        
        if (authResponse.ok) {
          const userData = await authResponse.json();
          setUser(userData.user);
          window.location.href = '/dashboard';
        } else {
          console.error('Backend auth failed');
          window.location.href = '/';
        }
      } else {
        // No response, check if already authenticated
        const meResponse = await axios.get(`${API}/auth/me`, { withCredentials: true });
        setUser(meResponse.data);
        window.location.href = '/dashboard';
      }
    } catch (error) {
      console.error('Auth callback failed:', error);
      window.location.href = '/';
    } finally {
      setLoading(false);
    }
  };
  
  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p>Giriş yapılıyor...</p>
        </div>
      </div>
    );
  }
  
  return null;
}

export default App;
