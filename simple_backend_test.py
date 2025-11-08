#!/usr/bin/env python3
"""
Simple Backend API Test for Agentic AI Workflow Platform
"""

import requests

def test_backend_apis():
    base_url = "https://expense-ai-15.preview.emergentagent.com/api"
    
    endpoints_to_test = [
        ("GET", "auth/me", 401),
        ("POST", "auth/logout", 200),
        ("GET", "workflows", 401),
        ("GET", "expenses", 401),
        ("GET", "approvals", 401),
        ("GET", "chat/history", 401),
    ]
    
    print("🚀 Testing Backend API Endpoints")
    print("=" * 50)
    
    passed = 0
    total = len(endpoints_to_test)
    
    for method, endpoint, expected_status in endpoints_to_test:
        url = f"{base_url}/{endpoint}"
        
        try:
            if method == "GET":
                response = requests.get(url, timeout=10)
            elif method == "POST":
                response = requests.post(url, timeout=10)
            
            if response.status_code == expected_status:
                print(f"✅ {method} /{endpoint} -> {response.status_code} (Expected: {expected_status})")
                passed += 1
            else:
                print(f"❌ {method} /{endpoint} -> {response.status_code} (Expected: {expected_status})")
                
        except Exception as e:
            print(f"❌ {method} /{endpoint} -> Error: {e}")
    
    print("=" * 50)
    print(f"📊 Backend API Tests: {passed}/{total} passed")
    
    return passed == total

if __name__ == "__main__":
    success = test_backend_apis()
    print(f"\n🎯 Backend Status: {'✅ WORKING' if success else '❌ ISSUES FOUND'}")