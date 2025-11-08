#!/usr/bin/env python3
"""
Asynchronous Invoice Upload Feature Test
Tests the async upload functionality with BackgroundTasks
"""

import requests
import json
import sys
import uuid
import time
import base64
import io
from datetime import datetime

class AsyncUploadTester:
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
                response = requests.get(url, headers=req_headers, timeout=30)
            elif method == 'POST':
                if files:
                    response = requests.post(url, data=data, files=files, headers=req_headers, timeout=30)
                else:
                    if data and not isinstance(data, dict):
                        req_headers['Content-Type'] = 'application/json'
                        response = requests.post(url, data=data, headers=req_headers, timeout=30)
                    else:
                        response = requests.post(url, data=data, headers=req_headers, timeout=30)
            elif method == 'PATCH':
                response = requests.patch(url, data=data, headers=req_headers, timeout=30)
            
            print(f"DEBUG: {method} {url} -> {response.status_code}")
            if response.status_code >= 400:
                print(f"ERROR RESPONSE: {response.text}")
            return response
        except Exception as e:
            print(f"Request error for {method} {url}: {e}")
            return None

    def demo_login(self):
        """Perform demo login to get session"""
        print("\n🔐 Performing Demo Login...")
        
        login_data = {
            'name': 'Test User',
            'email': 'testuser@example.com'
        }
        
        response = self.make_request('POST', 'auth/login', data=login_data)
        
        if response and response.status_code == 200:
            # Extract session token from Set-Cookie header
            set_cookie = response.headers.get('Set-Cookie', '')
            if 'session_token=' in set_cookie:
                # Parse session token
                token_part = set_cookie.split('session_token=')[1]
                self.session_token = token_part.split(';')[0]
                
                # Get user info from response
                try:
                    user_data = response.json()
                    self.user_id = user_data.get('user', {}).get('id')
                    print(f"✅ Login successful - User ID: {self.user_id}")
                    return True
                except:
                    print("❌ Failed to parse login response")
                    return False
            else:
                print("❌ No session token in response")
                return False
        else:
            print(f"❌ Login failed - Status: {response.status_code if response else 'No response'}")
            return False

    def create_sample_invoice_image(self):
        """Create a sample invoice image for testing"""
        # Create a simple base64 encoded image (1x1 PNG)
        png_data = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==')
        return io.BytesIO(png_data)

    def test_async_upload_endpoint(self):
        """Test 1: Verify /api/expenses/upload returns immediate response"""
        print("\n🔍 Test 1: Testing Async Upload Endpoint...")
        
        if not self.session_token:
            return self.log_test("Async Upload Endpoint", False, "No session token")
        
        # Create sample invoice file
        invoice_file = self.create_sample_invoice_image()
        
        files = {
            'file': ('test_invoice.png', invoice_file, 'image/png')
        }
        
        data = {
            'workflow_id': 'default-workflow-id',  # This should trigger fallback logic
            'receipt_type': 'kasa',
            'provider': 'openai',
            'model': 'gpt-5'
        }
        
        start_time = time.time()
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        response_time = time.time() - start_time
        
        if not response:
            return self.log_test("Async Upload Endpoint", False, "No response received")
        
        if response.status_code != 200:
            return self.log_test("Async Upload Endpoint", False, 
                               f"Status: {response.status_code}, Response: {response.text}")
        
        try:
            response_data = response.json()
            
            # Check required fields in response
            has_expense_id = 'expense_id' in response_data
            has_status = 'status' in response_data and response_data['status'] == 'processing'
            has_message = 'message' in response_data
            is_fast = response_time < 5.0  # Should be immediate (< 5 seconds)
            
            success = has_expense_id and has_status and has_message and is_fast
            
            details = f"Response time: {response_time:.2f}s, expense_id: {response_data.get('expense_id', 'missing')}, status: {response_data.get('status', 'missing')}"
            
            if success:
                # Store expense_id for next test
                self.expense_id = response_data.get('expense_id')
            
            return self.log_test("Async Upload Endpoint", success, details)
            
        except json.JSONDecodeError:
            return self.log_test("Async Upload Endpoint", False, "Invalid JSON response")

    def test_status_endpoint(self):
        """Test 2: Test /api/expenses/status/{expense_id} endpoint"""
        print("\n🔍 Test 2: Testing Status Tracking Endpoint...")
        
        if not hasattr(self, 'expense_id') or not self.expense_id:
            return self.log_test("Status Endpoint", False, "No expense_id from previous test")
        
        # Poll status endpoint multiple times - start immediately after upload
        max_polls = 15
        poll_interval = 2  # seconds
        statuses_seen = []
        
        # First poll immediately to catch initial status
        print("  Starting immediate status polling...")
        
        for i in range(max_polls):
            response = self.make_request('GET', f'expenses/status/{self.expense_id}')
            
            if not response or response.status_code != 200:
                return self.log_test("Status Endpoint", False, 
                                   f"Poll {i+1}: Status {response.status_code if response else 'No response'}")
            
            try:
                status_data = response.json()
                current_status = status_data.get('status', 'unknown')
                progress = status_data.get('progress', 0)
                message = status_data.get('message', '')
                
                if current_status not in statuses_seen:
                    statuses_seen.append(current_status)
                
                print(f"  Poll {i+1}: Status={current_status}, Progress={progress}%, Message={message}")
                
                # If completed, wait a bit more to ensure it's stable
                if current_status == 'completed':
                    if i >= 2:  # Give it at least 3 polls to see progression
                        break
                elif current_status == 'failed':
                    return self.log_test("Status Endpoint", False, f"Processing failed: {message}")
                
                # Wait before next poll
                if i < max_polls - 1:
                    time.sleep(poll_interval)
                    
            except json.JSONDecodeError:
                return self.log_test("Status Endpoint", False, f"Poll {i+1}: Invalid JSON response")
        
        # Check if we saw expected status progression or at least valid statuses
        has_valid_status = any(status in ['queued', 'processing', 'completed'] for status in statuses_seen)
        has_completed = 'completed' in statuses_seen
        
        # Accept if we see valid async statuses, even if processing is very fast
        success = has_valid_status and has_completed
        details = f"Statuses seen: {' -> '.join(statuses_seen)}"
        
        return self.log_test("Status Endpoint", success, details)

    def test_background_processing_completion(self):
        """Test 3: Verify expense appears in database after processing"""
        print("\n🔍 Test 3: Testing Background Processing Completion...")
        
        if not hasattr(self, 'expense_id') or not self.expense_id:
            return self.log_test("Background Processing", False, "No expense_id from previous test")
        
        # Wait a bit more to ensure processing is complete
        time.sleep(2)
        
        # Check if expense appears in expenses list
        response = self.make_request('GET', 'expenses')
        
        if not response or response.status_code != 200:
            return self.log_test("Background Processing", False, 
                               f"Failed to get expenses list: {response.status_code if response else 'No response'}")
        
        try:
            expenses = response.json()
            
            # Look for our expense in the list
            expense_found = False
            for expense in expenses:
                if expense.get('id') == self.expense_id:
                    expense_found = True
                    # Check if expense has expected structure (not necessarily valid data since we used test image)
                    has_items_list = isinstance(expense.get('items'), list)
                    has_totals_dict = isinstance(expense.get('totals'), dict)
                    has_status = expense.get('status') in ['completed', 'pending', 'failed']
                    has_currency = expense.get('currency') is not None
                    has_filename = expense.get('filename') is not None
                    
                    details = f"Found expense - filename: {expense.get('filename')}, items: {len(expense.get('items', []))}, status: {expense.get('status')}, currency: {expense.get('currency')}"
                    
                    # Success if expense exists with proper structure (data can be null/empty for test image)
                    success = has_items_list and has_totals_dict and has_status and has_currency and has_filename
                    return self.log_test("Background Processing", success, details)
            
            if not expense_found:
                return self.log_test("Background Processing", False, 
                                   f"Expense {self.expense_id} not found in expenses list")
                
        except json.JSONDecodeError:
            return self.log_test("Background Processing", False, "Invalid JSON response from expenses list")

    def test_mock_mode_verification(self):
        """Test 4: Verify system is running in MOCK_MODE"""
        print("\n🔍 Test 4: Verifying MOCK_MODE Configuration...")
        
        # Check if we can access expenses (this works in MOCK_MODE)
        response = self.make_request('GET', 'expenses')
        
        if not response:
            return self.log_test("MOCK_MODE Verification", False, "No response from expenses endpoint")
        
        if response.status_code == 200:
            try:
                expenses = response.json()
                # In MOCK_MODE, we should have some sample expenses
                has_sample_data = len(expenses) > 0
                
                details = f"Found {len(expenses)} expenses in MOCK_MODE"
                return self.log_test("MOCK_MODE Verification", has_sample_data, details)
                
            except json.JSONDecodeError:
                return self.log_test("MOCK_MODE Verification", False, "Invalid JSON response")
        else:
            return self.log_test("MOCK_MODE Verification", False, 
                               f"Unexpected status code: {response.status_code}")

    def run_async_upload_tests(self):
        """Run all async upload tests"""
        print("🚀 Starting Asynchronous Invoice Upload Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Step 1: Login
        if not self.demo_login():
            print("❌ Cannot proceed without authentication")
            return 1
        
        # Step 2: Run async upload tests
        self.test_async_upload_endpoint()
        self.test_status_endpoint()
        self.test_background_processing_completion()
        self.test_mock_mode_verification()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All async upload tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            
            # Print failed tests
            print("\n❌ Failed Tests:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['name']}: {result['details']}")
            
            return 1

def main():
    """Main test runner"""
    tester = AsyncUploadTester()
    return tester.run_async_upload_tests()

if __name__ == "__main__":
    sys.exit(main())