#!/usr/bin/env python3
"""
PowerMind Expense - HTTPS Backend Server
Demo için self-signed SSL ile çalışır
"""

import os
import sys

# Backend dizinine geç
os.chdir('/app/backend')
sys.path.insert(0, '/app/backend')

import uvicorn

if __name__ == "__main__":
    ssl_keyfile = "ssl/key.pem"
    ssl_certfile = "ssl/cert.pem"
    
    print("🚀 PowerMind Expense Backend (HTTPS)")
    print("====================================")
    
    if os.path.exists(ssl_keyfile) and os.path.exists(ssl_certfile):
        print("🔒 SSL Enabled")
        print(f"   Certificate: {ssl_certfile}")
        print(f"   Key: {ssl_keyfile}")
        print("")
        print("✅ Starting backend on https://0.0.0.0:8001")
        print("")
        
        uvicorn.run(
            "server:app",
            host="0.0.0.0",
            port=8001,
            ssl_keyfile=ssl_keyfile,
            ssl_certfile=ssl_certfile,
            reload=False,
            log_level="info"
        )
    else:
        print("⚠️  SSL files not found!")
        print(f"   Looking for: {ssl_certfile}, {ssl_keyfile}")
        print("")
        print("Run: bash /app/setup-demo.sh")
        sys.exit(1)
