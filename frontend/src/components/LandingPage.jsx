import React, { useState, useEffect } from 'react';
import { Button } from './ui/button';
import { useMsal } from "@azure/msal-react";
import { loginRequest } from '../authConfig';
import { 
  Receipt, 
  Sparkles, 
  ArrowRight, 
  Zap,
  TrendingUp,
  Shield,
  Camera,
  BarChart3,
  ChevronRight,
  FileText
} from 'lucide-react';

const LandingPage = ({ onLogin }) => {
  const { instance, accounts } = useMsal();
  const [isLoaded, setIsLoaded] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setIsLoaded(true);
  }, []);

  const handleMicrosoftLogin = async () => {
    setLoading(true);
    try {
      // Use loginRedirect instead of loginPopup for iOS compatibility
      await instance.loginRedirect(loginRequest);
      // Note: After redirect, auth will be handled in App.js AuthCallback
    } catch (error) {
      console.error('Microsoft login error:', error);
      alert('Giriş başarısız: ' + error.message);
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-600 via-purple-600 to-pink-500 relative overflow-hidden">
      {/* Background Elements */}
      <div className="absolute inset-0">
        <div className="absolute top-20 left-10 w-72 h-72 bg-white/10 rounded-full blur-3xl animate-pulse"></div>
        <div className="absolute bottom-20 right-10 w-96 h-96 bg-white/5 rounded-full blur-3xl animate-pulse delay-1000"></div>
        <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-white/5 rounded-full blur-2xl"></div>
      </div>

      {/* Content */}
      <div className="relative z-10 min-h-screen flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6">
          <div className="flex items-center gap-4">
            <span className="text-white font-bold text-xl">Masraf Yönetimi</span>
          </div>
          <div className="w-8 h-8 bg-white/20 backdrop-blur-xl rounded-full"></div>
        </div>

        {/* Main Content */}
        <div className="flex-1 flex flex-col items-center justify-center px-6 pb-20">
          {/* App Icon */}
          <div className={`mb-8 transition-all duration-1000 ${isLoaded ? 'scale-100 opacity-100' : 'scale-50 opacity-0'}`}>
            <div className="relative">
              <div className="w-40 h-40 bg-gradient-to-br from-white to-white/90 rounded-3xl shadow-2xl flex items-center justify-center mb-6 transform rotate-3 hover:rotate-0 transition-transform duration-500">
                <FileText className="w-20 h-20 text-indigo-600" />
              </div>
              <div className="absolute -top-3 -right-3 w-10 h-10 bg-gradient-to-r from-red-500 to-red-600 rounded-full flex items-center justify-center">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
            </div>
          </div>

          {/* App Title */}
          <div className={`text-center mb-8 transition-all duration-1000 delay-300 ${isLoaded ? 'translate-y-0 opacity-100' : 'translate-y-10 opacity-0'}`}>
            <h1 className="text-4xl md:text-5xl font-black text-white mb-4 leading-tight">
              Masraf
              <span className="block bg-gradient-to-r from-yellow-300 to-pink-300 bg-clip-text text-transparent">
                Yönetimi
              </span>
            </h1>
            <p className="text-white/80 text-lg font-medium max-w-sm mx-auto leading-relaxed">
              Faturalarınızı AI ile saniyeler içinde işleyin ve masraf yönetiminizi otomatikleştirin
            </p>
          </div>

          {/* Features Preview */}
          <div className={`grid grid-cols-3 gap-4 mb-12 w-full max-w-sm transition-all duration-1000 delay-500 ${isLoaded ? 'translate-y-0 opacity-100' : 'translate-y-10 opacity-0'}`}>
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-4 text-center">
              <Camera className="w-6 h-6 text-white mx-auto mb-2" />
              <p className="text-white/80 text-xs font-medium">Kamera</p>
            </div>
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-4 text-center">
              <Zap className="w-6 h-6 text-yellow-300 mx-auto mb-2" />
              <p className="text-white/80 text-xs font-medium">AI İşlem</p>
            </div>
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-4 text-center">
              <BarChart3 className="w-6 h-6 text-green-300 mx-auto mb-2" />
              <p className="text-white/80 text-xs font-medium">Rapor</p>
            </div>
          </div>

          {/* Login Buttons */}
          <div className={`w-full max-w-sm space-y-4 transition-all duration-1000 delay-700 ${isLoaded ? 'translate-y-0 opacity-100' : 'translate-y-10 opacity-0'}`}>
            {/* Microsoft Login */}
            <Button
              onClick={handleMicrosoftLogin}
              disabled={loading}
              className="w-full bg-white text-slate-700 hover:bg-white/90 font-bold text-lg py-6 rounded-2xl shadow-2xl transition-all duration-300 hover:scale-105 hover:shadow-3xl group disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <span className="flex items-center justify-center gap-3">
                <svg className="w-6 h-6" viewBox="0 0 23 23">
                  <path fill="#f3f3f3" d="M0 0h23v23H0z"/>
                  <path fill="#f35325" d="M1 1h10v10H1z"/>
                  <path fill="#81bc06" d="M12 1h10v10H12z"/>
                  <path fill="#05a6f0" d="M1 12h10v10H1z"/>
                  <path fill="#ffba08" d="M12 12h10v10H12z"/>
                </svg>
                Microsoft ile Giriş Yap
              </span>
            </Button>

            {/* Demo Login */}
            <Button
              data-testid="demo-login-btn"
              onClick={() => onLogin()}
              variant="outline"
              className="w-full bg-white/10 text-white hover:bg-white/20 font-semibold text-lg py-6 rounded-2xl shadow-2xl transition-all duration-300 hover:scale-105 border-2 border-white/30 backdrop-blur-sm group"
            >
              <span className="flex items-center justify-center gap-3">
                Demo ile Devam Et
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </span>
            </Button>
            
            <p className="text-center text-white/60 text-sm mt-4 font-medium">
              Ücretsiz deneyin • Microsoft hesabınızla giriş yapın
            </p>
          </div>
        </div>

        {/* Bottom Features */}
        <div className={`px-6 pb-8 transition-all duration-1000 delay-1000 ${isLoaded ? 'translate-y-0 opacity-100' : 'translate-y-10 opacity-0'}`}>
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-4 group cursor-pointer hover:bg-white/15 transition-all">
              <div className="flex items-center justify-between mb-2">
                <TrendingUp className="w-5 h-5 text-green-300" />
                <ChevronRight className="w-4 h-4 text-white/60 group-hover:translate-x-1 transition-transform" />
              </div>
              <p className="text-white font-semibold text-sm">Aylık Rapor</p>
              <p className="text-white/60 text-xs">Detaylı analiz</p>
            </div>
            
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-4 group cursor-pointer hover:bg-white/15 transition-all">
              <div className="flex items-center justify-between mb-2">
                <Shield className="w-5 h-5 text-blue-300" />
                <ChevronRight className="w-4 h-4 text-white/60 group-hover:translate-x-1 transition-transform" />
              </div>
              <p className="text-white font-semibold text-sm">Güvenli</p>
              <p className="text-white/60 text-xs">Şifreli veri</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LandingPage;
