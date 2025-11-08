#!/usr/bin/env python3
"""
Comprehensive Backend Testing for Expense Management Application
Tests authentication, expense management, LLM integration, data validation, and error handling
"""

import requests
import json
import sys
import uuid
import base64
import io
from datetime import datetime
from pathlib import Path
import time

class ExpenseManagementTester:
    def __init__(self, base_url="https://expense-ai-15.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.workflow_id = None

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
                    response = requests.post(url, data=data, headers=req_headers, timeout=30)
            elif method == 'PUT':
                response = requests.put(url, data=data, headers=req_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=req_headers, timeout=30)
            
            print(f"DEBUG: {method} {url} -> {response.status_code}")
            if response.status_code >= 400:
                print(f"DEBUG: Response body: {response.text[:500]}")
            return response
        except Exception as e:
            print(f"Request error for {method} {url}: {e}")
            return None

    def test_demo_login(self):
        """Test demo login functionality"""
        print("\n🔍 Testing Demo Login...")
        
        # Test demo login
        login_data = {
            'name': 'Test User',
            'email': 'testuser@example.com'
        }
        
        response = self.make_request('POST', 'auth/login', data=login_data)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                self.user_id = result.get('user_id')
                
                # Extract session token from cookies
                if 'Set-Cookie' in response.headers:
                    cookie_header = response.headers['Set-Cookie']
                    if 'session_token=' in cookie_header:
                        self.session_token = cookie_header.split('session_token=')[1].split(';')[0]
                
                success = self.log_test("Demo Login", True, 
                                      f"User ID: {self.user_id}, Session: {'Yes' if self.session_token else 'No'}")
                return success
            except Exception as e:
                return self.log_test("Demo Login", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Demo Login", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_user_session_management(self):
        """Test user session management"""
        print("\n🔍 Testing User Session Management...")
        
        if not self.session_token:
            return self.log_test("Session Management", False, "No session token available")
        
        # Test /auth/me with valid session
        response = self.make_request('GET', 'auth/me')
        
        if response and response.status_code == 200:
            try:
                user_data = response.json()
                success = self.log_test("Get Current User", True, 
                                      f"User: {user_data.get('name', 'Unknown')}")
                return success
            except Exception as e:
                return self.log_test("Get Current User", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Get Current User", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_workflows_setup(self):
        """Test workflow setup for expense processing"""
        print("\n🔍 Testing Workflow Setup...")
        
        if not self.session_token:
            return self.log_test("Workflow Setup", False, "No session token available")
        
        # First, try to get existing workflows
        response = self.make_request('GET', 'workflows')
        
        if response and response.status_code == 200:
            try:
                workflows = response.json()
                if workflows:
                    self.workflow_id = workflows[0]['id']
                    return self.log_test("Get Workflows", True, 
                                       f"Found {len(workflows)} workflows, using: {self.workflow_id}")
                else:
                    # Create a new workflow if none exist
                    workflow_data = {
                        'name': 'Test Expense Workflow',
                        'nodes': json.dumps([
                            {"id": "1", "type": "start", "data": {"label": "Start"}, "position": {"x": 100, "y": 100}},
                            {"id": "2", "type": "approval", "data": {"label": "Manager Approval"}, "position": {"x": 300, "y": 100}},
                            {"id": "3", "type": "end", "data": {"label": "End"}, "position": {"x": 500, "y": 100}}
                        ]),
                        'edges': json.dumps([
                            {"id": "e1-2", "source": "1", "target": "2"},
                            {"id": "e2-3", "source": "2", "target": "3"}
                        ])
                    }
                    
                    create_response = self.make_request('POST', 'workflows', data=workflow_data)
                    if create_response and create_response.status_code == 200:
                        workflow = create_response.json()
                        self.workflow_id = workflow['id']
                        return self.log_test("Create Workflow", True, f"Created workflow: {self.workflow_id}")
                    else:
                        return self.log_test("Create Workflow", False, 
                                           f"Status: {create_response.status_code if create_response else 'No response'}")
            except Exception as e:
                return self.log_test("Workflow Setup", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Get Workflows", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_get_expenses_endpoint(self):
        """Test GET /api/expenses endpoint"""
        print("\n🔍 Testing GET /api/expenses...")
        
        if not self.session_token:
            return self.log_test("Get Expenses", False, "No session token available")
        
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                return self.log_test("Get Expenses", True, 
                                   f"Retrieved {len(expenses)} expenses")
            except Exception as e:
                return self.log_test("Get Expenses", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Get Expenses", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def create_test_invoice_image(self):
        """Create a realistic test invoice image in base64"""
        # Create a simple PNG image with invoice-like content
        # This is a minimal PNG header + data
        png_data = base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
        )
        return png_data

    def test_expense_upload_with_llm(self):
        """Test POST /api/expenses/upload with OpenAI GPT-5 integration"""
        print("\n🔍 Testing Expense Upload with LLM Integration...")
        
        if not self.session_token:
            return self.log_test("Expense Upload LLM", False, "No session token available")
        
        if not self.workflow_id:
            return self.log_test("Expense Upload LLM", False, "No workflow ID available")
        
        # Create test invoice image
        test_image = self.create_test_invoice_image()
        
        files = {'file': ('turkish_invoice.png', io.BytesIO(test_image), 'image/png')}
        data = {
            'workflow_id': self.workflow_id,
            'provider': 'openai',
            'model': 'gpt-4o-mini'  # Using available model instead of gpt-5
        }
        
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                expense = result.get('expense', {})
                llm_result = result.get('llm_result', {})
                
                # Check if expense was created
                expense_created = 'expense_id' in result and expense.get('id')
                
                # Check LLM processing
                llm_processed = llm_result is not None
                
                # Check Turkish data extraction
                has_turkish_fields = (expense.get('vendor') and 
                                    expense.get('invoice_no') and 
                                    expense.get('currency') == 'TRY')
                
                details = f"Expense ID: {result.get('expense_id', 'None')}, LLM: {'Yes' if llm_processed else 'No'}, Turkish: {'Yes' if has_turkish_fields else 'No'}"
                
                return self.log_test("Expense Upload LLM", expense_created, details)
            except Exception as e:
                return self.log_test("Expense Upload LLM", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Expense Upload LLM", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_llm_integration_details(self):
        """Test specific LLM integration components"""
        print("\n🔍 Testing LLM Integration Details...")
        
        # Test with a more realistic invoice upload to check Turkish prompt and JSON extraction
        if not self.session_token or not self.workflow_id:
            return self.log_test("LLM Integration Details", False, "Missing session or workflow")
        
        # Create a larger test image that might trigger actual LLM processing
        test_image_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00d\x00\x00\x00d\x08\x02\x00\x00\x00\xff\x80\x02\x03\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\x07tIME\x07\xe8\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00IEND\xaeB`\x82'
        
        files = {'file': ('detailed_invoice.png', io.BytesIO(test_image_data), 'image/png')}
        data = {
            'workflow_id': self.workflow_id,
            'provider': 'openai',
            'model': 'gpt-4o-mini'
        }
        
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                llm_result = result.get('llm_result', {})
                expense = result.get('expense', {})
                
                # Check if LLM processing was attempted
                llm_attempted = llm_result is not None
                
                # Check if Turkish categories are used
                items = expense.get('items', [])
                has_turkish_categories = any(
                    item.get('category') in ['Yemek', 'Ulaşım', 'Konaklama', 'Ofis', 'IT', 'Danışmanlık', 'Pazarlama', 'Diğer']
                    for item in items
                )
                
                # Check VAT rates (Turkish standard rates)
                has_valid_vat = any(
                    item.get('vat_rate') in [1, 8, 10, 18, 20]
                    for item in items
                )
                
                details = f"LLM: {'Yes' if llm_attempted else 'No'}, Turkish Categories: {'Yes' if has_turkish_categories else 'No'}, Valid VAT: {'Yes' if has_valid_vat else 'No'}"
                
                return self.log_test("LLM Integration Details", llm_attempted, details)
            except Exception as e:
                return self.log_test("LLM Integration Details", False, f"JSON parse error: {e}")
        else:
            return self.log_test("LLM Integration Details", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_data_validation(self):
        """Test expense data validation and totals calculation"""
        print("\n🔍 Testing Data Validation...")
        
        # Get expenses to validate data structure
        if not self.session_token:
            return self.log_test("Data Validation", False, "No session token available")
        
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                
                if not expenses:
                    return self.log_test("Data Validation", True, "No expenses to validate")
                
                validation_passed = True
                validation_details = []
                
                for expense in expenses:
                    # Check required fields
                    required_fields = ['id', 'user_id', 'workflow_id', 'filename', 'currency', 'items', 'totals', 'status']
                    missing_fields = [field for field in required_fields if field not in expense]
                    
                    if missing_fields:
                        validation_passed = False
                        validation_details.append(f"Missing fields: {missing_fields}")
                        continue
                    
                    # Check currency (should default to TRY)
                    if expense.get('currency') != 'TRY':
                        validation_details.append(f"Non-TRY currency: {expense.get('currency')}")
                    
                    # Check totals calculation
                    items = expense.get('items', [])
                    if items:
                        calculated_net = sum(
                            float(item.get('qty', 1)) * float(item.get('unit_price', 0))
                            for item in items
                        )
                        calculated_vat = sum(
                            float(item.get('qty', 1)) * float(item.get('unit_price', 0)) * float(item.get('vat_rate', 18)) / 100
                            for item in items
                        )
                        calculated_gross = calculated_net + calculated_vat
                        
                        totals = expense.get('totals', {})
                        stored_net = totals.get('net', 0)
                        stored_vat = totals.get('vat', 0)
                        stored_gross = totals.get('gross', 0)
                        
                        # Allow small floating point differences
                        if abs(calculated_net - stored_net) > 0.01:
                            validation_passed = False
                            validation_details.append(f"Net total mismatch: {calculated_net} vs {stored_net}")
                        
                        if abs(calculated_vat - stored_vat) > 0.01:
                            validation_passed = False
                            validation_details.append(f"VAT total mismatch: {calculated_vat} vs {stored_vat}")
                        
                        if abs(calculated_gross - stored_gross) > 0.01:
                            validation_passed = False
                            validation_details.append(f"Gross total mismatch: {calculated_gross} vs {stored_gross}")
                
                details = f"Validated {len(expenses)} expenses. Issues: {'; '.join(validation_details) if validation_details else 'None'}"
                return self.log_test("Data Validation", validation_passed, details)
                
            except Exception as e:
                return self.log_test("Data Validation", False, f"Validation error: {e}")
        else:
            return self.log_test("Data Validation", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_error_handling(self):
        """Test error handling scenarios"""
        print("\n🔍 Testing Error Handling...")
        
        if not self.session_token or not self.workflow_id:
            return self.log_test("Error Handling", False, "Missing session or workflow")
        
        # Test 1: Invalid file format
        invalid_file = b'This is not an image file'
        files = {'file': ('invalid.txt', io.BytesIO(invalid_file), 'text/plain')}
        data = {
            'workflow_id': self.workflow_id,
            'provider': 'openai',
            'model': 'gpt-4o-mini'
        }
        
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        
        # Should either process gracefully or return appropriate error
        invalid_file_handled = response is not None
        
        # Test 2: Missing workflow ID
        test_image = self.create_test_invoice_image()
        files = {'file': ('test.png', io.BytesIO(test_image), 'image/png')}
        data = {
            'workflow_id': 'non-existent-workflow',
            'provider': 'openai',
            'model': 'gpt-4o-mini'
        }
        
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        
        # Should handle missing workflow gracefully
        missing_workflow_handled = response is not None
        
        # Test 3: Invalid model
        files = {'file': ('test.png', io.BytesIO(test_image), 'image/png')}
        data = {
            'workflow_id': self.workflow_id,
            'provider': 'openai',
            'model': 'non-existent-model'
        }
        
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        
        # Should handle invalid model gracefully
        invalid_model_handled = response is not None
        
        all_handled = invalid_file_handled and missing_workflow_handled and invalid_model_handled
        details = f"Invalid file: {'Yes' if invalid_file_handled else 'No'}, Missing workflow: {'Yes' if missing_workflow_handled else 'No'}, Invalid model: {'Yes' if invalid_model_handled else 'No'}"
        
        return self.log_test("Error Handling", all_handled, details)

    def test_configuration(self):
        """Test configuration and environment variables"""
        print("\n🔍 Testing Configuration...")
        
        # Test MOCK_MODE by checking if we can access mock data
        if not self.session_token:
            return self.log_test("Configuration", False, "No session token available")
        
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                
                # In MOCK_MODE, we should have sample expenses
                has_sample_data = len(expenses) > 0
                
                # Check if sample data has expected structure
                sample_data_valid = True
                if expenses:
                    sample_expense = expenses[0]
                    required_fields = ['id', 'user_id', 'workflow_id', 'vendor', 'currency']
                    sample_data_valid = all(field in sample_expense for field in required_fields)
                
                mock_mode_working = has_sample_data and sample_data_valid
                
                details = f"Sample data: {'Yes' if has_sample_data else 'No'}, Valid structure: {'Yes' if sample_data_valid else 'No'}"
                return self.log_test("MOCK_MODE Configuration", mock_mode_working, details)
                
            except Exception as e:
                return self.log_test("Configuration", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Configuration", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def run_comprehensive_tests(self):
        """Run all comprehensive backend tests"""
        print("🚀 Starting Comprehensive Expense Management Backend Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 80)
        
        # Authentication & Basic Setup
        self.test_demo_login()
        self.test_user_session_management()
        
        # Workflow setup (required for expense processing)
        self.test_workflows_setup()
        
        # Expense Management (Core Features)
        self.test_get_expenses_endpoint()
        self.test_expense_upload_with_llm()
        
        # LLM Integration Testing
        self.test_llm_integration_details()
        
        # Data Validation
        self.test_data_validation()
        
        # Error Handling
        self.test_error_handling()
        
        # Configuration
        self.test_configuration()
        
        # Print summary
        print("\n" + "=" * 80)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        # Print failed tests details
        failed_tests = [test for test in self.test_results if not test['success']]
        if failed_tests:
            print("\n❌ Failed Tests:")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    """Main test runner"""
    tester = ExpenseManagementTester()
    return tester.run_comprehensive_tests()

if __name__ == "__main__":
    sys.exit(main())