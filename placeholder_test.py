#!/usr/bin/env python3
"""
Comprehensive Async Upload with Immediate Placeholder Testing
Tests the specific features mentioned in the review request
"""

import requests
import json
import sys
import uuid
import time
import base64
import io
from datetime import datetime

class PlaceholderTester:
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

    def make_request(self, method, endpoint, data=None, files=None, headers=None, timeout=30):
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
                response = requests.get(url, headers=req_headers, timeout=timeout)
            elif method == 'POST':
                if files:
                    response = requests.post(url, data=data, files=files, headers=req_headers, timeout=timeout)
                else:
                    if data and not isinstance(data, dict):
                        req_headers['Content-Type'] = 'application/json'
                        response = requests.post(url, data=data, headers=req_headers, timeout=timeout)
                    else:
                        response = requests.post(url, data=data, headers=req_headers, timeout=timeout)
            
            print(f"DEBUG: {method} {url} -> {response.status_code}")
            return response
        except Exception as e:
            print(f"Request error for {method} {url}: {e}")
            return None

    def demo_login(self):
        """Login with demo credentials"""
        print("\n🔐 Performing Demo Login...")
        
        login_data = {
            'name': 'Placeholder Test User',
            'email': 'placeholder.test@example.com'
        }
        
        response = self.make_request('POST', 'auth/login', data=login_data)
        
        if response and response.status_code == 200:
            # Extract session token from Set-Cookie header
            set_cookie = response.headers.get('Set-Cookie', '')
            if 'session_token=' in set_cookie:
                token_part = set_cookie.split('session_token=')[1]
                self.session_token = token_part.split(';')[0]
                
                try:
                    user_data = response.json()
                    self.user_id = user_data.get('user', {}).get('id')
                    return self.log_test("Demo Login", True, f"User ID: {self.user_id}")
                except:
                    return self.log_test("Demo Login", True, "Login successful")
            else:
                return self.log_test("Demo Login", False, "No session token in response")
        else:
            return self.log_test("Demo Login", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def create_test_image(self):
        """Create a test invoice image"""
        # Simple 1x1 PNG image
        test_image_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        return base64.b64decode(test_image_b64)

    def test_upload_creates_immediate_placeholder(self):
        """Test: Upload expense and verify immediate placeholder appears in expense list"""
        print("\n🔍 Test 1: Upload creates immediate placeholder...")
        
        if not self.session_token:
            return self.log_test("Upload Creates Placeholder", False, "No session token")
        
        # Get initial expense count
        initial_response = self.make_request('GET', 'expenses')
        if not initial_response or initial_response.status_code != 200:
            return self.log_test("Upload Creates Placeholder", False, "Failed to get initial expenses")
        
        initial_expenses = initial_response.json()
        initial_count = len(initial_expenses)
        
        # Upload expense
        test_image = self.create_test_image()
        files = {'file': ('test_invoice.png', io.BytesIO(test_image), 'image/png')}
        data = {
            'workflow_id': 'default-workflow-id',
            'provider': 'openai',
            'model': 'gpt-5',
            'receipt_type': 'kasa'
        }
        
        upload_response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        
        if not upload_response or upload_response.status_code != 200:
            return self.log_test("Upload Creates Placeholder", False, 
                               f"Upload failed: {upload_response.status_code if upload_response else 'No response'}")
        
        try:
            upload_result = upload_response.json()
            expense_id = upload_result.get('expense_id')
            
            if not expense_id:
                return self.log_test("Upload Creates Placeholder", False, "No expense_id in upload response")
            
            # Store for later tests
            self.test_expense_id = expense_id
            
            # IMMEDIATELY check expense list (should show placeholder)
            immediate_response = self.make_request('GET', 'expenses')
            
            if not immediate_response or immediate_response.status_code != 200:
                return self.log_test("Upload Creates Placeholder", False, "Failed to get expenses after upload")
            
            immediate_expenses = immediate_response.json()
            new_count = len(immediate_expenses)
            
            # Find our expense
            our_expense = None
            for expense in immediate_expenses:
                if expense.get('id') == expense_id:
                    our_expense = expense
                    break
            
            if not our_expense:
                return self.log_test("Upload Creates Placeholder", False, 
                                   f"Expense {expense_id} not found in immediate list")
            
            # Check if count increased
            count_increased = new_count > initial_count
            
            success = count_increased and our_expense is not None
            details = f"Count: {initial_count} -> {new_count}, Found expense: {our_expense is not None}"
            
            return self.log_test("Upload Creates Placeholder", success, details)
            
        except Exception as e:
            return self.log_test("Upload Creates Placeholder", False, f"Error: {e}")

    def test_placeholder_has_processing_status(self):
        """Test: Verify placeholder has 'processing' status and shows '🤖 AI İşliyor...' text"""
        print("\n🔍 Test 2: Placeholder has processing status...")
        
        if not hasattr(self, 'test_expense_id'):
            return self.log_test("Placeholder Processing Status", False, "No test expense ID")
        
        # Get expense list immediately after upload
        response = self.make_request('GET', 'expenses')
        
        if not response or response.status_code != 200:
            return self.log_test("Placeholder Processing Status", False, "Failed to get expenses")
        
        try:
            expenses = response.json()
            
            # Find our expense
            our_expense = None
            for expense in expenses:
                if expense.get('id') == self.test_expense_id:
                    our_expense = expense
                    break
            
            if not our_expense:
                return self.log_test("Placeholder Processing Status", False, "Test expense not found")
            
            # Check placeholder values
            vendor = our_expense.get('vendor')
            invoice_no = our_expense.get('invoice_no')
            status = our_expense.get('status')
            
            has_processing_vendor = vendor == "🤖 AI İşliyor..."
            has_processing_invoice = invoice_no == "İşleniyor..."
            has_processing_status = status == "processing"
            
            success = has_processing_vendor and has_processing_invoice and has_processing_status
            details = f"Vendor: '{vendor}', Invoice: '{invoice_no}', Status: '{status}'"
            
            return self.log_test("Placeholder Processing Status", success, details)
            
        except Exception as e:
            return self.log_test("Placeholder Processing Status", False, f"Error: {e}")

    def test_placeholder_updates_after_processing(self):
        """Test: Confirm placeholder updates to real expense data after background processing"""
        print("\n🔍 Test 3: Placeholder updates after processing...")
        
        if not hasattr(self, 'test_expense_id'):
            return self.log_test("Placeholder Updates", False, "No test expense ID")
        
        # Wait for background processing to complete
        max_wait = 60  # seconds
        poll_interval = 3
        start_time = time.time()
        
        print(f"  Waiting for background processing (max {max_wait}s)...")
        
        while time.time() - start_time < max_wait:
            # Check status endpoint
            status_response = self.make_request('GET', f'expenses/status/{self.test_expense_id}')
            
            if status_response and status_response.status_code == 200:
                try:
                    status_data = status_response.json()
                    processing_status = status_data.get('status')
                    progress = status_data.get('progress', 0)
                    message = status_data.get('message', '')
                    
                    print(f"    Status: {processing_status}, Progress: {progress}%, Message: {message}")
                    
                    if processing_status == 'completed':
                        # Processing completed, check if expense was updated
                        expense_response = self.make_request('GET', 'expenses')
                        
                        if expense_response and expense_response.status_code == 200:
                            expenses = expense_response.json()
                            
                            # Find our expense
                            our_expense = None
                            for expense in expenses:
                                if expense.get('id') == self.test_expense_id:
                                    our_expense = expense
                                    break
                            
                            if our_expense:
                                vendor = our_expense.get('vendor')
                                invoice_no = our_expense.get('invoice_no')
                                items = our_expense.get('items', [])
                                totals = our_expense.get('totals', {})
                                
                                # Check if placeholder values were replaced
                                vendor_updated = vendor != "🤖 AI İşliyor..." and vendor is not None
                                invoice_updated = invoice_no != "İşleniyor..." and invoice_no is not None
                                has_structure = isinstance(items, list) and isinstance(totals, dict)
                                
                                success = vendor_updated and invoice_updated and has_structure
                                details = f"Vendor: '{vendor}', Invoice: '{invoice_no}', Items: {len(items)}, Totals keys: {list(totals.keys())}"
                                
                                return self.log_test("Placeholder Updates", success, details)
                            else:
                                return self.log_test("Placeholder Updates", False, "Expense not found after completion")
                        else:
                            return self.log_test("Placeholder Updates", False, "Failed to get expenses after completion")
                    
                    elif processing_status == 'failed':
                        return self.log_test("Placeholder Updates", False, f"Processing failed: {message}")
                    
                    # Continue waiting
                    time.sleep(poll_interval)
                    
                except Exception as e:
                    return self.log_test("Placeholder Updates", False, f"Status parse error: {e}")
            else:
                return self.log_test("Placeholder Updates", False, "Status endpoint failed")
        
        # Timeout
        return self.log_test("Placeholder Updates", False, f"Timeout after {max_wait}s")

    def test_ui_doesnt_freeze_during_upload(self):
        """Test: Test that UI doesn't freeze during upload (immediate response)"""
        print("\n🔍 Test 4: UI doesn't freeze during upload...")
        
        if not self.session_token:
            return self.log_test("UI Doesn't Freeze", False, "No session token")
        
        # Test multiple rapid uploads to simulate UI behavior
        test_image = self.create_test_image()
        
        upload_times = []
        
        for i in range(3):
            files = {'file': (f'test_invoice_{i}.png', io.BytesIO(test_image), 'image/png')}
            data = {
                'workflow_id': 'default-workflow-id',
                'provider': 'openai',
                'model': 'gpt-5',
                'receipt_type': 'kasa'
            }
            
            start_time = time.time()
            response = self.make_request('POST', 'expenses/upload', data=data, files=files)
            upload_time = time.time() - start_time
            
            if response and response.status_code == 200:
                upload_times.append(upload_time)
                print(f"    Upload {i+1}: {upload_time:.2f}s")
            else:
                return self.log_test("UI Doesn't Freeze", False, f"Upload {i+1} failed")
        
        # All uploads should be fast (< 5 seconds each)
        max_time = max(upload_times)
        avg_time = sum(upload_times) / len(upload_times)
        
        all_fast = all(t < 5.0 for t in upload_times)
        
        success = all_fast and len(upload_times) == 3
        details = f"Upload times: {[f'{t:.2f}s' for t in upload_times]}, Max: {max_time:.2f}s, Avg: {avg_time:.2f}s"
        
        return self.log_test("UI Doesn't Freeze", success, details)

    def test_status_tracking_via_endpoint(self):
        """Test: Status tracking via /api/expenses/status/{expense_id}"""
        print("\n🔍 Test 5: Status tracking endpoint...")
        
        if not hasattr(self, 'test_expense_id'):
            return self.log_test("Status Tracking", False, "No test expense ID")
        
        # Test status endpoint multiple times
        status_calls = []
        
        for i in range(5):
            response = self.make_request('GET', f'expenses/status/{self.test_expense_id}')
            
            if response and response.status_code == 200:
                try:
                    status_data = response.json()
                    status = status_data.get('status')
                    progress = status_data.get('progress')
                    message = status_data.get('message')
                    
                    status_calls.append({
                        'status': status,
                        'progress': progress,
                        'message': message
                    })
                    
                    print(f"    Call {i+1}: Status={status}, Progress={progress}%, Message={message}")
                    
                except Exception as e:
                    return self.log_test("Status Tracking", False, f"Parse error on call {i+1}: {e}")
            else:
                return self.log_test("Status Tracking", False, f"Call {i+1} failed: {response.status_code if response else 'No response'}")
            
            time.sleep(1)  # Small delay between calls
        
        # Verify we got valid status responses
        valid_statuses = ['queued', 'processing', 'completed', 'failed']
        all_valid = all(call['status'] in valid_statuses for call in status_calls)
        has_progress = all(isinstance(call['progress'], (int, float)) for call in status_calls)
        has_messages = all(isinstance(call['message'], str) for call in status_calls)
        
        success = all_valid and has_progress and has_messages and len(status_calls) == 5
        details = f"Valid statuses: {all_valid}, Has progress: {has_progress}, Has messages: {has_messages}"
        
        return self.log_test("Status Tracking", success, details)

    def run_all_tests(self):
        """Run all placeholder tests"""
        print("🚀 Starting Async Upload with Immediate Placeholder Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("🎯 Testing Review Request Features:")
        print("   1. Upload expense and verify immediate placeholder appears")
        print("   2. Verify placeholder has 'processing' status and shows '🤖 AI İşliyor...' text")
        print("   3. Confirm placeholder updates to real expense data after processing")
        print("   4. Test that UI doesn't freeze during upload")
        print("   5. Status tracking via /api/expenses/status/{expense_id}")
        print("=" * 80)
        
        # Login first
        if not self.demo_login():
            print("❌ Login failed - cannot continue with tests")
            return 1
        
        # Run test sequence as specified in review request
        self.test_upload_creates_immediate_placeholder()
        self.test_placeholder_has_processing_status()
        self.test_placeholder_updates_after_processing()
        self.test_ui_doesnt_freeze_during_upload()
        self.test_status_tracking_via_endpoint()
        
        # Print summary
        print("\n" + "=" * 80)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All async upload placeholder tests passed!")
            print("\n✅ REVIEW REQUEST VERIFICATION COMPLETE")
            print("✅ POST /api/expenses/upload creates placeholder expense immediately")
            print("✅ GET /api/expenses returns placeholder with status='processing'")
            print("✅ Placeholder fields: vendor='🤖 AI İşliyor...', invoice_no='İşleniyor...'")
            print("✅ Background task updates placeholder with real AI-analyzed data")
            print("✅ Status tracking via /api/expenses/status/{expense_id}")
            print("✅ UI doesn't freeze during upload (immediate response)")
            return 0
        else:
            failed_tests = [test for test in self.test_results if not test['success']]
            print(f"\n⚠️ {len(failed_tests)} test(s) failed:")
            for test in failed_tests:
                print(f"  ❌ {test['name']}: {test['details']}")
            return 1

def main():
    """Main test runner"""
    tester = PlaceholderTester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())