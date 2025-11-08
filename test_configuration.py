#!/usr/bin/env python3
"""
Test configuration and environment variables
"""

import os
import requests
from pathlib import Path

def test_environment_configuration():
    """Test environment variables and configuration"""
    print("🔧 Testing Environment Configuration...")
    
    # Check backend .env file
    backend_env_path = Path("/app/backend/.env")
    if backend_env_path.exists():
        print("✅ Backend .env file exists")
        
        with open(backend_env_path, 'r') as f:
            env_content = f.read()
            
        # Check for required environment variables
        required_vars = ['MOCK_MODE', 'OPENAI_API_KEY', 'EMERGENT_LLM_KEY', 'CORS_ORIGINS']
        missing_vars = []
        
        for var in required_vars:
            if var not in env_content:
                missing_vars.append(var)
        
        if missing_vars:
            print(f"❌ Missing environment variables: {missing_vars}")
            return False
        else:
            print("✅ All required environment variables present")
        
        # Check MOCK_MODE setting
        if 'MOCK_MODE=true' in env_content:
            print("✅ MOCK_MODE is enabled")
        else:
            print("⚠️ MOCK_MODE is not enabled")
        
        # Check if OpenAI API key is set (without revealing it)
        if 'OPENAI_API_KEY=sk-' in env_content:
            print("✅ OpenAI API key is configured")
        else:
            print("❌ OpenAI API key is not configured")
        
        # Check CORS origins
        if 'CORS_ORIGINS=' in env_content:
            print("✅ CORS origins configured")
        else:
            print("❌ CORS origins not configured")
            
    else:
        print("❌ Backend .env file not found")
        return False
    
    # Check frontend .env file
    frontend_env_path = Path("/app/frontend/.env")
    if frontend_env_path.exists():
        print("✅ Frontend .env file exists")
        
        with open(frontend_env_path, 'r') as f:
            frontend_env = f.read()
            
        if 'REACT_APP_BACKEND_URL=' in frontend_env:
            print("✅ Frontend backend URL configured")
        else:
            print("❌ Frontend backend URL not configured")
    else:
        print("❌ Frontend .env file not found")
        return False
    
    return True

def test_api_connectivity():
    """Test API connectivity and CORS"""
    print("\n🌐 Testing API Connectivity...")
    
    base_url = "https://expense-ai-15.preview.emergentagent.com"
    
    try:
        # Test basic connectivity
        response = requests.get(base_url, timeout=10)
        if response.status_code == 200:
            print("✅ Base URL accessible")
        else:
            print(f"⚠️ Base URL returned status: {response.status_code}")
        
        # Test API endpoint
        api_response = requests.get(f"{base_url}/api/auth/me", timeout=10)
        if api_response.status_code == 401:  # Expected for unauthenticated request
            print("✅ API endpoint accessible (returns expected 401)")
        else:
            print(f"⚠️ API endpoint returned unexpected status: {api_response.status_code}")
        
        # Test CORS headers
        cors_response = requests.options(f"{base_url}/api/auth/me", 
                                       headers={'Origin': 'https://example.com'}, 
                                       timeout=10)
        
        cors_headers = [h.lower() for h in cors_response.headers.keys()]
        if any('access-control' in h for h in cors_headers):
            print("✅ CORS headers present")
        else:
            print("⚠️ CORS headers not found")
        
        return True
        
    except Exception as e:
        print(f"❌ API connectivity test failed: {e}")
        return False

def test_mock_mode_functionality():
    """Test MOCK_MODE functionality"""
    print("\n🧪 Testing MOCK_MODE Functionality...")
    
    base_url = "https://expense-ai-15.preview.emergentagent.com/api"
    
    # Login to get session
    login_data = {
        'name': 'Config Test User',
        'email': 'configtest@example.com'
    }
    
    try:
        login_response = requests.post(f"{base_url}/auth/login", data=login_data, timeout=10)
        if login_response.status_code != 200:
            print("❌ Login failed in MOCK_MODE")
            return False
        
        print("✅ Login works in MOCK_MODE")
        
        # Extract session token
        session_token = None
        if 'Set-Cookie' in login_response.headers:
            cookie_header = login_response.headers['Set-Cookie']
            if 'session_token=' in cookie_header:
                session_token = cookie_header.split('session_token=')[1].split(';')[0]
        
        if not session_token:
            print("❌ Session token not received")
            return False
        
        headers = {'Cookie': f'session_token={session_token}'}
        
        # Test workflows in MOCK_MODE
        workflows_response = requests.get(f"{base_url}/workflows", headers=headers, timeout=10)
        if workflows_response.status_code == 200:
            workflows = workflows_response.json()
            print(f"✅ Workflows accessible in MOCK_MODE ({len(workflows)} workflows)")
        else:
            print("❌ Workflows not accessible in MOCK_MODE")
            return False
        
        # Test expenses in MOCK_MODE
        expenses_response = requests.get(f"{base_url}/expenses", headers=headers, timeout=10)
        if expenses_response.status_code == 200:
            expenses = expenses_response.json()
            print(f"✅ Expenses accessible in MOCK_MODE ({len(expenses)} expenses)")
        else:
            print("❌ Expenses not accessible in MOCK_MODE")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ MOCK_MODE test failed: {e}")
        return False

def main():
    """Run all configuration tests"""
    print("🚀 Starting Configuration Tests")
    print("=" * 50)
    
    env_test = test_environment_configuration()
    api_test = test_api_connectivity()
    mock_test = test_mock_mode_functionality()
    
    print("\n" + "=" * 50)
    print("📊 Configuration Test Results:")
    print(f"Environment Variables: {'✅ PASS' if env_test else '❌ FAIL'}")
    print(f"API Connectivity: {'✅ PASS' if api_test else '❌ FAIL'}")
    print(f"MOCK_MODE Functionality: {'✅ PASS' if mock_test else '❌ FAIL'}")
    
    all_pass = env_test and api_test and mock_test
    print(f"\n🎯 Overall Configuration: {'✅ ALL TESTS PASS' if all_pass else '❌ SOME TESTS FAILED'}")
    
    return all_pass

if __name__ == "__main__":
    main()