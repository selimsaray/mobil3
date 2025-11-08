import { useEffect, useState } from 'react';
import { Capacitor } from '@capacitor/core';

export const useMobileOptimization = () => {
  const [isMobile, setIsMobile] = useState(false);
  const [isOnline, setIsOnline] = useState(true);
  const [platform, setPlatform] = useState('web');

  useEffect(() => {
    const platform = Capacitor.getPlatform();
    const isNative = Capacitor.isNativePlatform();
    
    setIsMobile(isNative);
    setPlatform(platform);

    if (isNative) {
      initMobileFeatures();
    }
  }, []);

  const initMobileFeatures = async () => {
    try {
      // Dynamically import mobile-only modules
      const { StatusBar, Style } = await import('@capacitor/status-bar');
      const { SplashScreen } = await import('@capacitor/splash-screen');
      const { Keyboard } = await import('@capacitor/keyboard');
      const { App } = await import('@capacitor/app');
      const { Network } = await import('@capacitor/network');

      // Status Bar - iOS için
      if (Capacitor.getPlatform() === 'ios') {
        await StatusBar.setStyle({ style: Style.Light });
        await StatusBar.setBackgroundColor({ color: '#6366f1' });
      }

      // Splash Screen'i gizle
      await SplashScreen.hide();

      // Keyboard listeners
      Keyboard.addListener('keyboardWillShow', (info) => {
        console.log('Keyboard will show:', info);
      });

      Keyboard.addListener('keyboardWillHide', () => {
        console.log('Keyboard will hide');
      });

      // App state listeners
      App.addListener('appStateChange', ({ isActive }) => {
        console.log('App state changed. Is active?', isActive);
      });

      // Back button handler (Android)
      App.addListener('backButton', ({ canGoBack }) => {
        if (!canGoBack) {
          App.exitApp();
        } else {
          window.history.back();
        }
      });

      // Network status
      const status = await Network.getStatus();
      setIsOnline(status.connected);

      Network.addListener('networkStatusChange', (status) => {
        setIsOnline(status.connected);
        console.log('Network status:', status);
      });

    } catch (error) {
      console.error('Mobile features init error:', error);
    }
  };

  return {
    isMobile,
    isOnline,
    platform,
    isIOS: platform === 'ios',
    isAndroid: platform === 'android',
    isWeb: platform === 'web'
  };
};

export default useMobileOptimization;
