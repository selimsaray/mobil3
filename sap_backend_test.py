#!/usr/bin/env python3
"""
SAP Transfer Feature Backend Testing
Tests the new SAP transfer functionality and related backend features
"""

import requests
import json
import sys
import uuid
from datetime import datetime
import base64
import io
from pathlib import Path

class SAPBackendTester:
    def __init__(self, base_url="https://expense-ai-15.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.demo_expense_id = None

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
                    response = requests.post(url, data=data, headers=req_headers, timeout=10)
            elif method == 'PATCH':
                response = requests.patch(url, data=data, headers=req_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, data=data, headers=req_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=req_headers, timeout=10)
            
            print(f"DEBUG: {method} {url} -> {response.status_code}")
            if response.status_code >= 400:
                print(f"ERROR RESPONSE: {response.text}")
            return response
        except Exception as e:
            print(f"Request error for {method} {url}: {e}")
            return None

    def test_demo_login(self):
        """Test demo login functionality"""
        print("\n🔍 Testing Demo Login...")
        
        login_data = {
            'name': 'Demo User',
            'email': 'demo@example.com'
        }
        
        response = self.make_request('POST', 'auth/login', data=login_data)
        
        if response and response.status_code == 200:
            # Extract session token from cookies
            cookies = response.cookies
            if 'session_token' in cookies:
                self.session_token = cookies['session_token']
                try:
                    response_data = response.json()
                    self.user_id = response_data.get('user', {}).get('id')
                    return self.log_test("Demo Login", True, 
                                       f"Logged in as {response_data.get('user', {}).get('email')}")
                except:
                    return self.log_test("Demo Login", True, "Login successful")
            else:
                return self.log_test("Demo Login", False, "No session token in response")
        else:
            return self.log_test("Demo Login", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_get_expenses_with_sap_field(self):
        """Test GET /api/expenses includes sap_transferred field"""
        print("\n🔍 Testing GET /api/expenses with SAP field...")
        
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                if isinstance(expenses, list) and len(expenses) > 0:
                    # Check if sap_transferred field exists in expenses
                    first_expense = expenses[0]
                    has_sap_field = 'sap_transferred' in first_expense
                    
                    if has_sap_field:
                        # Store first expense ID for later tests
                        self.demo_expense_id = first_expense.get('id')
                        sap_value = first_expense.get('sap_transferred')
                        return self.log_test("GET Expenses SAP Field", True, 
                                           f"Found {len(expenses)} expenses, sap_transferred={sap_value}")
                    else:
                        return self.log_test("GET Expenses SAP Field", False, 
                                           "sap_transferred field missing from expense response")
                else:
                    return self.log_test("GET Expenses SAP Field", False, 
                                       "No expenses found in response")
            except Exception as e:
                return self.log_test("GET Expenses SAP Field", False, f"JSON parse error: {e}")
        else:
            return self.log_test("GET Expenses SAP Field", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_sap_status_toggle(self):
        """Test PATCH /api/expenses/{id}/sap-status endpoint"""
        print("\n🔍 Testing SAP Status Toggle...")
        
        if not self.demo_expense_id:
            return self.log_test("SAP Status Toggle", False, "No expense ID available for testing")
        
        # Test setting SAP status to true
        toggle_data = {'transferred': 'true'}
        response = self.make_request('PATCH', f'expenses/{self.demo_expense_id}/sap-status', 
                                   data=toggle_data)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                if result.get('success') and result.get('sap_transferred') == True:
                    success1 = True
                    details1 = "Set to true: SUCCESS"
                else:
                    success1 = False
                    details1 = f"Set to true failed: {result}"
            except:
                success1 = False
                details1 = "Set to true: JSON parse error"
        else:
            success1 = False
            details1 = f"Set to true failed: {response.status_code if response else 'No response'}"
        
        # Test setting SAP status to false
        toggle_data = {'transferred': 'false'}
        response = self.make_request('PATCH', f'expenses/{self.demo_expense_id}/sap-status', 
                                   data=toggle_data)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                if result.get('success') and result.get('sap_transferred') == False:
                    success2 = True
                    details2 = "Set to false: SUCCESS"
                else:
                    success2 = False
                    details2 = f"Set to false failed: {result}"
            except:
                success2 = False
                details2 = "Set to false: JSON parse error"
        else:
            success2 = False
            details2 = f"Set to false failed: {response.status_code if response else 'No response'}"
        
        overall_success = success1 and success2
        combined_details = f"{details1}, {details2}"
        
        return self.log_test("SAP Status Toggle", overall_success, combined_details)

    def test_workflows_default_created(self):
        """Test GET /api/workflows includes default workflow"""
        print("\n🔍 Testing Default Workflow Creation...")
        
        response = self.make_request('GET', 'workflows')
        
        if response and response.status_code == 200:
            try:
                workflows = response.json()
                if isinstance(workflows, list) and len(workflows) > 0:
                    # Look for default workflow
                    default_workflow = None
                    for wf in workflows:
                        if wf.get('name') == 'Varsayılan Fatura İşleme':
                            default_workflow = wf
                            break
                    
                    if default_workflow:
                        nodes_count = len(default_workflow.get('nodes', []))
                        edges_count = len(default_workflow.get('edges', []))
                        return self.log_test("Default Workflow", True, 
                                           f"Found default workflow with {nodes_count} nodes, {edges_count} edges")
                    else:
                        workflow_names = [wf.get('name', 'Unknown') for wf in workflows]
                        return self.log_test("Default Workflow", False, 
                                           f"Default workflow not found. Available: {workflow_names}")
                else:
                    return self.log_test("Default Workflow", False, 
                                       "No workflows found")
            except Exception as e:
                return self.log_test("Default Workflow", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Default Workflow", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_expense_details_endpoint(self):
        """Test GET /api/expenses/{id}/details endpoint"""
        print("\n🔍 Testing Expense Details Endpoint...")
        
        if not self.demo_expense_id:
            return self.log_test("Expense Details", False, "No expense ID available for testing")
        
        response = self.make_request('GET', f'expenses/{self.demo_expense_id}/details')
        
        if response and response.status_code == 200:
            try:
                details = response.json()
                required_fields = ['id', 'expense_id', 'categories', 'created_at']
                missing_fields = [field for field in required_fields if field not in details]
                
                if not missing_fields:
                    categories = details.get('categories', [])
                    has_image = 'image_base64' in details and details['image_base64'] is not None
                    return self.log_test("Expense Details", True, 
                                       f"Categories: {categories}, Has image: {has_image}")
                else:
                    return self.log_test("Expense Details", False, 
                                       f"Missing fields: {missing_fields}")
            except Exception as e:
                return self.log_test("Expense Details", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Expense Details", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_mock_mode_verification(self):
        """Verify MOCK_MODE is enabled and working"""
        print("\n🔍 Testing MOCK_MODE Configuration...")
        
        # Test that we can access expenses (indicates MOCK_MODE is working)
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                if isinstance(expenses, list):
                    return self.log_test("MOCK_MODE Verification", True, 
                                       f"MOCK_MODE working - {len(expenses)} expenses available")
                else:
                    return self.log_test("MOCK_MODE Verification", False, 
                                       "Unexpected response format")
            except:
                return self.log_test("MOCK_MODE Verification", False, "JSON parse error")
        else:
            return self.log_test("MOCK_MODE Verification", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def run_sap_tests(self):
        """Run all SAP-related backend tests"""
        print("🚀 Starting SAP Transfer Feature Backend Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Run authentication first
        if not self.test_demo_login():
            print("❌ Authentication failed - cannot continue with other tests")
            return 1
        
        # Run SAP-specific tests
        self.test_mock_mode_verification()
        self.test_get_expenses_with_sap_field()
        self.test_sap_status_toggle()
        self.test_workflows_default_created()
        self.test_expense_details_endpoint()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All SAP backend tests passed!")
            return 0
        else:
            failed_tests = [t for t in self.test_results if not t['success']]
            print(f"⚠️  {len(failed_tests)} tests failed:")
            for test in failed_tests:
                print(f"   - {test['name']}: {test['details']}")
            return 1

def main():
    """Main test runner"""
    tester = SAPBackendTester()
    return tester.run_sap_tests()

if __name__ == "__main__":
    sys.exit(main())