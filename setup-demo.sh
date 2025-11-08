#!/bin/bash

# PowerMind Expense - iOS Demo Setup (Local Network)
# Bu script tüm kurulumu otomatik yapar

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}"
echo "=========================================="
echo "  📱 iOS Demo Setup (Local Network)"
echo "=========================================="
echo -e "${NC}"

# 1. IP adresini bul
echo -e "${YELLOW}🔍 Adım 1: IP Adresi Tespiti${NC}"
echo "------------------------------"

# WiFi IP'sini bul (Mac)
if [[ "$OSTYPE" == "darwin"* ]]; then
    IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "")
else
    IP=$(hostname -I | awk '{print $1}')
fi

if [ -z "$IP" ]; then
    echo -e "${RED}❌ IP adresi bulunamadı!${NC}"
    echo "Lütfen manuel olarak IP adresinizi girin:"
    read -p "IP: " IP
fi

echo -e "${GREEN}✅ IP Adresi: $IP${NC}"
echo ""

# 2. SSL Sertifikası Oluştur
echo -e "${YELLOW}🔒 Adım 2: SSL Sertifikası${NC}"
echo "-------------------------"

cd /app/backend
mkdir -p ssl

if [ -f "ssl/cert.pem" ]; then
    echo -e "${YELLOW}⚠️  Mevcut sertifika bulundu. Yeniden oluştur? (y/n)${NC}"
    read -p "> " RECREATE
    if [ "$RECREATE" != "y" ]; then
        echo "Mevcut sertifika kullanılacak."
    else
        rm -f ssl/*.pem
    fi
fi

if [ ! -f "ssl/cert.pem" ]; then
    echo "Self-signed SSL sertifikası oluşturuluyor..."
    openssl req -x509 -newkey rsa:4096 -nodes \
        -keyout ssl/key.pem \
        -out ssl/cert.pem \
        -days 3650 \
        -subj "/C=TR/ST=Istanbul/L=Istanbul/O=PowerMind Demo/CN=$IP" \
        2>/dev/null
    
    echo -e "${GREEN}✅ SSL sertifikası oluşturuldu${NC}"
    echo "   📄 ssl/cert.pem"
    echo "   🔑 ssl/key.pem"
else
    echo -e "${GREEN}✅ SSL sertifikası mevcut${NC}"
fi
echo ""

# 3. Frontend Yapılandırma
echo -e "${YELLOW}⚙️  Adım 3: Frontend Yapılandırma${NC}"
echo "--------------------------------"

cd /app/frontend

# .env.local oluştur
cat > .env.local << EOF
REACT_APP_BACKEND_URL=https://$IP:8001

REACT_APP_MICROSOFT_CLIENT_ID=demo
REACT_APP_MICROSOFT_TENANT_ID=demo
REACT_APP_MICROSOFT_REDIRECT_URI=https://$IP:8001/auth/callback
EOF

echo -e "${GREEN}✅ .env.local oluşturuldu${NC}"

# capacitor.config.json güncelle
cat > capacitor.config.json << EOF
{
  "appId": "com.powermind.expense",
  "appName": "PowerMind Demo",
  "webDir": "build",
  "server": {
    "url": "https://$IP:8001",
    "cleartext": true,
    "androidScheme": "https",
    "iosScheme": "https",
    "allowNavigation": ["*"]
  },
  "ios": {
    "contentInset": "automatic",
    "limitsNavigationsToAppBoundDomains": false
  },
  "plugins": {
    "Camera": {
      "permissions": {
        "camera": "Fatura fotoğrafı çekmek için",
        "photos": "Galeri erişimi için"
      }
    },
    "SplashScreen": {
      "launchShowDuration": 2000,
      "backgroundColor": "#6366f1",
      "showSpinner": true,
      "spinnerColor": "#ffffff"
    },
    "StatusBar": {
      "style": "light",
      "backgroundColor": "#6366f1"
    }
  }
}
EOF

echo -e "${GREEN}✅ capacitor.config.json güncellendi${NC}"
echo ""

# 4. Build
echo -e "${YELLOW}🔨 Adım 4: Frontend Build${NC}"
echo "------------------------"

echo "Building..."
REACT_APP_ENV=local yarn build > /dev/null 2>&1

if [ $? -eq 0 ]; then
    BUILD_SIZE=$(du -sh build/ | cut -f1)
    echo -e "${GREEN}✅ Build başarılı ($BUILD_SIZE)${NC}"
else
    echo -e "${RED}❌ Build başarısız!${NC}"
    exit 1
fi
echo ""

# 5. Capacitor Sync
echo -e "${YELLOW}📱 Adım 5: Capacitor Sync${NC}"
echo "------------------------"

npx cap sync ios > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ iOS sync başarılı${NC}"
else
    echo -e "${RED}❌ iOS sync başarısız!${NC}"
    exit 1
fi
echo ""

# 6. Backend Kontrolü
echo -e "${YELLOW}🔍 Adım 6: Backend Kontrolü${NC}"
echo "--------------------------"

if pgrep -f "uvicorn.*server:app" > /dev/null; then
    echo -e "${GREEN}✅ Backend çalışıyor${NC}"
else
    echo -e "${YELLOW}⚠️  Backend çalışmıyor${NC}"
    echo ""
    echo "Backend'i başlatmak ister misiniz? (y/n)"
    read -p "> " START_BACKEND
    
    if [ "$START_BACKEND" = "y" ]; then
        cd /app/backend
        
        # Supervisor'ı durdur
        sudo supervisorctl stop backend 2>/dev/null || true
        
        # HTTPS ile başlat
        echo "Backend başlatılıyor (HTTPS)..."
        nohup python3 -c "
import uvicorn
import os
os.chdir('/app/backend')
uvicorn.run(
    'server:app',
    host='0.0.0.0',
    port=8001,
    ssl_keyfile='ssl/key.pem',
    ssl_certfile='ssl/cert.pem',
    reload=False
)" > /tmp/backend-https.log 2>&1 &
        
        echo -e "${GREEN}✅ Backend başlatıldı${NC}"
        sleep 2
    fi
fi
echo ""

# 7. Test
echo -e "${YELLOW}🧪 Adım 7: Bağlantı Testi${NC}"
echo "------------------------"

echo "Test ediliyor: https://$IP:8001/api/health"
if curl -k -s "https://$IP:8001/api/health" | grep -q "ok\|200"; then
    echo -e "${GREEN}✅ Backend erişilebilir${NC}"
else
    echo -e "${RED}❌ Backend erişilemiyor${NC}"
    echo "   Backend log: /tmp/backend-https.log"
fi
echo ""

# 8. Özet
echo -e "${BLUE}"
echo "=========================================="
echo "  ✅ Setup Tamamlandı!"
echo "=========================================="
echo -e "${NC}"
echo ""
echo -e "${GREEN}📋 Yapılandırma Özeti:${NC}"
echo "  • IP Adresi: $IP"
echo "  • Backend URL: https://$IP:8001"
echo "  • SSL: Self-signed (10 yıl geçerli)"
echo "  • Mode: Local Network Demo"
echo ""
echo -e "${YELLOW}📱 iPhone'a Deploy:${NC}"
echo "  1. iPhone'u Mac'e USB ile bağlayın"
echo "  2. Aşağıdaki komutu çalıştırın:"
echo ""
echo -e "${GREEN}     cd /app/frontend && npx cap open ios${NC}"
echo ""
echo "  3. Xcode'da:"
echo "     • Üst bardan iPhone'unuzu seçin"
echo "     • Run (▶️) butonuna tıklayın veya ⌘+R"
echo ""
echo "  4. iPhone'da ilk kez çalıştırma:"
echo "     • Settings → General → VPN & Device Management"
echo "     • Apple ID'nizi bulun → Trust"
echo ""
echo -e "${YELLOW}🔓 SSL Sertifikasını Trust Etme (iPhone):${NC}"
echo "  1. Safari'de açın: https://$IP:8001"
echo "  2. 'This connection is not private' → Show Details"
echo "  3. 'visit this website' → Visit Website"
echo ""
echo "  Veya sertifikayı manuel yükleyin:"
echo "  1. /app/backend/ssl/cert.pem dosyasını iPhone'a gönderin"
echo "  2. Yükleyin: Settings → Profile Downloaded → Install"
echo "  3. Trust edin: Settings → General → About → Certificate Trust Settings"
echo ""
echo -e "${GREEN}🎬 Demo Senaryosu:${NC}"
echo "  1. Uygulamayı açın"
echo "  2. 'Demo ile Devam Et' → Tıklayın"
echo "  3. 'Fatura Yükle' → 'Fotoğraf Çek'"
echo "  4. Kamera ile fatura çekin"
echo "  5. Otomatik işlenir → Dashboard'da görünür"
echo ""
echo -e "${BLUE}📚 Detaylı Bilgi:${NC}"
echo "  • IOS_DEMO_SETUP.md - Tam kılavuz"
echo "  • Backend log: /tmp/backend-https.log"
echo ""
echo -e "${GREEN}🎉 Başarılar!${NC}"
