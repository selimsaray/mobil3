#!/bin/bash

# PowerMind Expense - iOS Mobile Deployment Script
# Bu script mobil uygulamayı production için hazırlar

set -e  # Exit on error

echo "🚀 PowerMind Expense - iOS Deployment"
echo "======================================"
echo ""

# Renkler
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 1. Sunucu URL kontrolü
echo "📋 Adım 1: Yapılandırma Kontrolü"
echo "---------------------------------"

if [ ! -f "/app/frontend/.env.production" ]; then
    echo -e "${RED}❌ .env.production dosyası bulunamadı!${NC}"
    echo "Lütfen önce .env.production dosyasını oluşturun:"
    echo "  nano /app/frontend/.env.production"
    exit 1
fi

BACKEND_URL=$(grep REACT_APP_BACKEND_URL /app/frontend/.env.production | cut -d '=' -f2)
echo -e "${GREEN}✅ Backend URL: $BACKEND_URL${NC}"

# 2. Backend erişim kontrolü
echo ""
echo "🔍 Adım 2: Backend Bağlantı Testi"
echo "---------------------------------"

if curl -s --head --request GET "$BACKEND_URL/api/health" | grep "200\|404" > /dev/null; then 
    echo -e "${GREEN}✅ Backend erişilebilir${NC}"
else
    echo -e "${YELLOW}⚠️  Backend şu anda erişilemiyor (normal olabilir)${NC}"
    echo "Sunucu çalışır durumda olmalı: $BACKEND_URL"
fi

# 3. Node modules kontrolü
echo ""
echo "📦 Adım 3: Bağımlılıklar"
echo "-----------------------"

cd /app/frontend

if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    yarn install
else
    echo -e "${GREEN}✅ Node modules mevcut${NC}"
fi

# 4. Production Build
echo ""
echo "🔨 Adım 4: Production Build"
echo "---------------------------"

echo "Building frontend..."
REACT_APP_ENV=production yarn build

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Build başarılı${NC}"
else
    echo -e "${RED}❌ Build başarısız!${NC}"
    exit 1
fi

# 5. Build boyutu
BUILD_SIZE=$(du -sh build/ | cut -f1)
echo -e "${GREEN}✅ Build boyutu: $BUILD_SIZE${NC}"

# 6. Capacitor Sync
echo ""
echo "📱 Adım 5: Capacitor iOS Sync"
echo "-----------------------------"

npx cap sync ios

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Capacitor sync başarılı${NC}"
else
    echo -e "${RED}❌ Capacitor sync başarısız!${NC}"
    exit 1
fi

# 7. Config kontrol
echo ""
echo "⚙️  Adım 6: Yapılandırma Özeti"
echo "-----------------------------"

if grep -q '"url"' capacitor.config.json; then
    SERVER_URL=$(grep '"url"' capacitor.config.json | cut -d '"' -f4)
    echo -e "${YELLOW}📡 Mode: Server Mode${NC}"
    echo "   Server URL: $SERVER_URL"
    echo "   Uygulama doğrudan sunucudan yüklenecek"
else
    echo -e "${GREEN}💾 Mode: Local Build Mode${NC}"
    echo "   Build cihaza yüklenecek"
    echo "   API istekleri: $BACKEND_URL"
fi

# 8. iOS klasör kontrolü
echo ""
echo "📂 Adım 7: iOS Dosyaları"
echo "------------------------"

if [ -d "ios/App/App/public" ]; then
    PUBLIC_SIZE=$(du -sh ios/App/App/public/ | cut -f1)
    echo -e "${GREEN}✅ iOS public klasörü: $PUBLIC_SIZE${NC}"
else
    echo -e "${RED}❌ iOS public klasörü bulunamadı!${NC}"
    exit 1
fi

# 9. Özet
echo ""
echo "✅ Deployment Hazırlığı Tamamlandı!"
echo "===================================="
echo ""
echo "🎯 Sonraki Adımlar:"
echo "1. Xcode'u açın:"
echo "   cd /app/frontend && npx cap open ios"
echo ""
echo "2. Xcode'da:"
echo "   - Signing & Capabilities → Team seçin"
echo "   - Product → Archive"
echo "   - Distribute App → App Store Connect"
echo ""
echo "3. Test için:"
echo "   - Simulator seçin ve Run (⌘ + R)"
echo "   - Veya iPhone bağlayın ve Run"
echo ""
echo "📚 Detaylı bilgi için:"
echo "   - IOS_MOBILE_BUILD.md"
echo "   - MOBILE_SERVER_CONFIGURATION.md"
echo ""
echo -e "${GREEN}🎉 Başarılar!${NC}"
