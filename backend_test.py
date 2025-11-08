#!/usr/bin/env python3
"""
Backend API Testing for Agentic AI Workflow Platform
Tests all endpoints including auth, workflows, expenses, approvals, chat, and voice
"""

import requests
import json
import sys
import uuid
from datetime import datetime
import base64
import io
from pathlib import Path

class AgenticWorkflowAPITester:
    def __init__(self, base_url="https://expense-ai-15.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            status = "✅ PASS"
        else:
            status = "❌ FAIL"
        
        result = f"{status} - {name}"
        if details:
            result += f" | {details}"
        
        print(result)
        self.test_results.append({
            "name": name,
            "success": success,
            "details": details
        })
        return success

    def make_request(self, method, endpoint, data=None, files=None, headers=None):
        """Make HTTP request with proper headers"""
        url = f"{self.api_url}/{endpoint}"
        
        # Default headers
        req_headers = {}
        if self.session_token:
            req_headers['Cookie'] = f'session_token={self.session_token}'
        
        if headers:
            req_headers.update(headers)
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=req_headers, timeout=10)
            elif method == 'POST':
                if files:
                    response = requests.post(url, data=data, files=files, headers=req_headers, timeout=10)
                else:
                    if data and not isinstance(data, dict):
                        req_headers['Content-Type'] = 'application/json'
                        response = requests.post(url, data=data, headers=req_headers, timeout=10)
                    else:
                        response = requests.post(url, data=data, headers=req_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, data=data, headers=req_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=req_headers, timeout=10)
            
            print(f"DEBUG: {method} {url} -> {response.status_code}")
            return response
        except Exception as e:
            print(f"Request error for {method} {url}: {e}")
            return None

    def test_health_check(self):
        """Test basic connectivity"""
        print("\n🔍 Testing Basic Connectivity...")
        
        try:
            response = requests.get(self.base_url, timeout=10)
            return self.log_test("Health Check", response.status_code == 200, 
                               f"Status: {response.status_code}")
        except Exception as e:
            return self.log_test("Health Check", False, f"Error: {str(e)}")

    def test_auth_endpoints(self):
        """Test authentication endpoints"""
        print("\n🔍 Testing Authentication...")
        
        # Test /auth/me without session (should return 401)
        response = self.make_request('GET', 'auth/me')
        success1 = self.log_test("Auth Me (No Session)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        # Test session creation with mock session ID (should return 401 for invalid session)
        mock_session_id = f"test_session_{uuid.uuid4().hex[:8]}"
        response = self.make_request('POST', 'auth/session', 
                                   headers={'X-Session-ID': mock_session_id})
        
        success2 = self.log_test("Auth Session Creation", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        # Test logout endpoint (should return 200)
        response = self.make_request('POST', 'auth/logout')
        success3 = self.log_test("Auth Logout", 
                                response and response.status_code == 200,
                                f"Status: {response.status_code if response else 'No response'}")
        
        return success1 and success2 and success3

    def test_workflow_endpoints(self):
        """Test workflow management endpoints"""
        print("\n🔍 Testing Workflow Management...")
        
        # Test list workflows (without auth - should return 401)
        response = self.make_request('GET', 'workflows')
        success1 = self.log_test("List Workflows (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        # Test create workflow (without auth - should return 401)
        workflow_data = {
            'name': 'Test Workflow',
            'nodes': json.dumps([{"id": "1", "type": "input", "data": {"label": "Start"}}]),
            'edges': json.dumps([])
        }
        response = self.make_request('POST', 'workflows', data=workflow_data)
        success2 = self.log_test("Create Workflow (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        return success1 and success2

    def test_expense_endpoints(self):
        """Test expense processing endpoints"""
        print("\n🔍 Testing Expense Processing...")
        
        # Test list expenses (without auth - should return 401)
        response = self.make_request('GET', 'expenses')
        success1 = self.log_test("List Expenses (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        # Test upload expense (without auth - should return 401)
        # Create a dummy image file
        dummy_image = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\nIDATx\x9cc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82'
        
        files = {'file': ('test.png', io.BytesIO(dummy_image), 'image/png')}
        data = {
            'workflow_id': 'test_workflow_id',
            'provider': 'openai',
            'model': 'gpt-4o-mini'
        }
        
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        success2 = self.log_test("Upload Expense (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        return success1 and success2

    def test_approval_endpoints(self):
        """Test approval system endpoints"""
        print("\n🔍 Testing Approval System...")
        
        # Test list approvals (without auth - should return 401)
        response = self.make_request('GET', 'approvals')
        success1 = self.log_test("List Approvals (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        # Test request approval (without auth - should return 401)
        approval_data = {
            'expense_id': 'test_expense_id',
            'approver_email': 'test@example.com'
        }
        response = self.make_request('POST', 'approvals/request', data=approval_data)
        success2 = self.log_test("Request Approval (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        return success1 and success2

    def test_chat_endpoints(self):
        """Test chat functionality endpoints"""
        print("\n🔍 Testing Chat Functionality...")
        
        # Test chat history (without auth - should return 401)
        response = self.make_request('GET', 'chat/history')
        success1 = self.log_test("Chat History (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        # Test send message (without auth - should return 401)
        message_data = {
            'message': 'Test message',
            'session_id': f'test_session_{uuid.uuid4().hex[:8]}'
        }
        response = self.make_request('POST', 'chat/message', data=message_data)
        success2 = self.log_test("Send Chat Message (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        return success1 and success2

    def test_voice_endpoints(self):
        """Test voice functionality endpoints"""
        print("\n🔍 Testing Voice Functionality...")
        
        # Test transcribe (without auth - should return 401)
        # Create dummy audio file
        dummy_audio = b'dummy_audio_data'
        files = {'audio': ('test.wav', io.BytesIO(dummy_audio), 'audio/wav')}
        
        response = self.make_request('POST', 'voice/transcribe', files=files)
        success1 = self.log_test("Voice Transcribe (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        # Test text-to-speech (without auth - should return 401)
        tts_data = {'text': 'Test speech'}
        response = self.make_request('POST', 'voice/speak', data=tts_data)
        success2 = self.log_test("Text to Speech (No Auth)", 
                                response and response.status_code == 401,
                                f"Status: {response.status_code if response else 'No response'}")
        
        return success1 and success2

    def test_cors_headers(self):
        """Test CORS configuration"""
        print("\n🔍 Testing CORS Configuration...")
        
        try:
            response = requests.options(f"{self.api_url}/auth/me", 
                                      headers={'Origin': 'https://example.com'})
            
            has_cors = 'access-control-allow-origin' in [h.lower() for h in response.headers.keys()]
            return self.log_test("CORS Headers", has_cors, 
                               f"Status: {response.status_code}, CORS: {has_cors}")
        except Exception as e:
            return self.log_test("CORS Headers", False, f"Error: {str(e)}")

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Agentic AI Workflow Platform Backend Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Run all test suites
        self.test_health_check()
        self.test_auth_endpoints()
        self.test_workflow_endpoints()
        self.test_expense_endpoints()
        self.test_approval_endpoints()
        self.test_chat_endpoints()
        self.test_voice_endpoints()
        self.test_cors_headers()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    """Main test runner"""
    tester = AgenticWorkflowAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())