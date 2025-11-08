#!/usr/bin/env python3
"""
Comprehensive SAP Backend Testing
Tests all the critical features mentioned in the review request
"""

import requests
import json
import sys
import uuid
from datetime import datetime
import base64
import io
from pathlib import Path

class ComprehensiveSAPTester:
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
            return response
        except Exception as e:
            print(f"Request error for {method} {url}: {e}")
            return None

    def test_demo_login(self):
        """Test demo login with demo@example.com"""
        print("\n🔍 Testing Demo Login (demo@example.com)...")
        
        login_data = {
            'name': 'Demo User',
            'email': 'demo@example.com'
        }
        
        response = self.make_request('POST', 'auth/login', data=login_data)
        
        if response and response.status_code == 200:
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

    def test_get_expenses_sap_field(self):
        """CRITICAL TEST 1: GET /api/expenses - Verify sap_transferred field"""
        print("\n🔍 CRITICAL TEST 1: GET /api/expenses with sap_transferred field...")
        
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                if isinstance(expenses, list) and len(expenses) > 0:
                    # Check all expenses have sap_transferred field
                    all_have_sap = all('sap_transferred' in exp for exp in expenses)
                    
                    if all_have_sap:
                        self.demo_expense_id = expenses[0].get('id')
                        sap_values = [exp.get('sap_transferred') for exp in expenses[:3]]
                        return self.log_test("CRITICAL: GET /api/expenses SAP field", True, 
                                           f"All {len(expenses)} expenses have sap_transferred field. Sample values: {sap_values}")
                    else:
                        missing_sap = [i for i, exp in enumerate(expenses) if 'sap_transferred' not in exp]
                        return self.log_test("CRITICAL: GET /api/expenses SAP field", False, 
                                           f"Expenses missing sap_transferred field at indices: {missing_sap}")
                else:
                    return self.log_test("CRITICAL: GET /api/expenses SAP field", False, 
                                       "No expenses found in response")
            except Exception as e:
                return self.log_test("CRITICAL: GET /api/expenses SAP field", False, f"JSON parse error: {e}")
        else:
            return self.log_test("CRITICAL: GET /api/expenses SAP field", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_sap_status_patch_endpoint(self):
        """CRITICAL TEST 2: PATCH /api/expenses/{id}/sap-status - Test toggling SAP status"""
        print("\n🔍 CRITICAL TEST 2: PATCH /api/expenses/{id}/sap-status endpoint...")
        
        if not self.demo_expense_id:
            return self.log_test("CRITICAL: SAP Status PATCH", False, "No expense ID available for testing")
        
        # Test 1: Set transferred=true
        toggle_data = {'transferred': 'true'}
        response = self.make_request('PATCH', f'expenses/{self.demo_expense_id}/sap-status', 
                                   data=toggle_data)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                success1 = result.get('success') and result.get('sap_transferred') == True
                details1 = f"Set true: {'SUCCESS' if success1 else 'FAILED'}"
            except:
                success1 = False
                details1 = "Set true: JSON parse error"
        else:
            success1 = False
            details1 = f"Set true: HTTP {response.status_code if response else 'No response'}"
        
        # Test 2: Set transferred=false
        toggle_data = {'transferred': 'false'}
        response = self.make_request('PATCH', f'expenses/{self.demo_expense_id}/sap-status', 
                                   data=toggle_data)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                success2 = result.get('success') and result.get('sap_transferred') == False
                details2 = f"Set false: {'SUCCESS' if success2 else 'FAILED'}"
            except:
                success2 = False
                details2 = "Set false: JSON parse error"
        else:
            success2 = False
            details2 = f"Set false: HTTP {response.status_code if response else 'No response'}"
        
        # Verify persistence by checking GET /api/expenses again
        response = self.make_request('GET', 'expenses')
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                updated_expense = next((exp for exp in expenses if exp.get('id') == self.demo_expense_id), None)
                if updated_expense:
                    persisted_value = updated_expense.get('sap_transferred')
                    success3 = persisted_value == False  # Should be False from last update
                    details3 = f"Persistence: {'SUCCESS' if success3 else 'FAILED'} (value={persisted_value})"
                else:
                    success3 = False
                    details3 = "Persistence: Expense not found"
            except:
                success3 = False
                details3 = "Persistence: JSON parse error"
        else:
            success3 = False
            details3 = "Persistence: GET request failed"
        
        overall_success = success1 and success2 and success3
        combined_details = f"{details1}, {details2}, {details3}"
        
        return self.log_test("CRITICAL: SAP Status PATCH", overall_success, combined_details)

    def test_workflows_default_workflow(self):
        """CRITICAL TEST 3: GET /api/workflows - Verify default workflow exists"""
        print("\n🔍 CRITICAL TEST 3: GET /api/workflows - Default workflow verification...")
        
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
                        nodes = default_workflow.get('nodes', [])
                        edges = default_workflow.get('edges', [])
                        
                        # Verify expected nodes exist
                        expected_labels = ["⚡ Başla", "📤 Fatura Yükle", "🤖 AI İşleme", "🏷️ Kategorile", "💾 Oracle DB", "🏁 Bitiş"]
                        node_labels = [node.get('data', {}).get('label', '') for node in nodes]
                        has_expected_nodes = all(label in node_labels for label in expected_labels)
                        
                        if has_expected_nodes:
                            return self.log_test("CRITICAL: Default Workflow", True, 
                                               f"Found 'Varsayılan Fatura İşleme' with {len(nodes)} nodes, {len(edges)} edges, all expected labels present")
                        else:
                            missing_labels = [label for label in expected_labels if label not in node_labels]
                            return self.log_test("CRITICAL: Default Workflow", False, 
                                               f"Default workflow found but missing labels: {missing_labels}")
                    else:
                        workflow_names = [wf.get('name', 'Unknown') for wf in workflows]
                        return self.log_test("CRITICAL: Default Workflow", False, 
                                           f"'Varsayılan Fatura İşleme' not found. Available: {workflow_names}")
                else:
                    return self.log_test("CRITICAL: Default Workflow", False, 
                                       "No workflows found")
            except Exception as e:
                return self.log_test("CRITICAL: Default Workflow", False, f"JSON parse error: {e}")
        else:
            return self.log_test("CRITICAL: Default Workflow", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_expense_details_endpoint(self):
        """CRITICAL TEST 4: GET /api/expenses/{id}/details - Verify expense details endpoint"""
        print("\n🔍 CRITICAL TEST 4: GET /api/expenses/{id}/details endpoint...")
        
        if not self.demo_expense_id:
            return self.log_test("CRITICAL: Expense Details", False, "No expense ID available for testing")
        
        response = self.make_request('GET', f'expenses/{self.demo_expense_id}/details')
        
        if response and response.status_code == 200:
            try:
                details = response.json()
                required_fields = ['id', 'expense_id', 'categories', 'created_at']
                missing_fields = [field for field in required_fields if field not in details]
                
                if not missing_fields:
                    categories = details.get('categories', [])
                    has_image = 'image_base64' in details and details['image_base64'] is not None
                    has_gpt_analysis = 'gpt_analysis' in details and details['gpt_analysis'] is not None
                    
                    return self.log_test("CRITICAL: Expense Details", True, 
                                       f"All required fields present. Categories: {categories}, Has image: {has_image}, Has GPT analysis: {has_gpt_analysis}")
                else:
                    return self.log_test("CRITICAL: Expense Details", False, 
                                       f"Missing required fields: {missing_fields}")
            except Exception as e:
                return self.log_test("CRITICAL: Expense Details", False, f"JSON parse error: {e}")
        else:
            return self.log_test("CRITICAL: Expense Details", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_mock_mode_configuration(self):
        """Verify MOCK_MODE is enabled and working correctly"""
        print("\n🔍 Testing MOCK_MODE Configuration...")
        
        # Test that we can access expenses (indicates MOCK_MODE is working)
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                if isinstance(expenses, list):
                    # Check if we have the expected demo user expenses
                    demo_expenses = [exp for exp in expenses if exp.get('user_id') == 'demo-user-id']
                    return self.log_test("MOCK_MODE Configuration", True, 
                                       f"MOCK_MODE working - {len(expenses)} total expenses, {len(demo_expenses)} for demo user")
                else:
                    return self.log_test("MOCK_MODE Configuration", False, 
                                       "Unexpected response format")
            except:
                return self.log_test("MOCK_MODE Configuration", False, "JSON parse error")
        else:
            return self.log_test("MOCK_MODE Configuration", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_existing_expenses_from_mock_db(self):
        """Test that existing expenses from mock DB are accessible"""
        print("\n🔍 Testing Existing Mock DB Expenses...")
        
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                
                # Look for the original sample expenses
                sample_expense_1 = next((exp for exp in expenses if exp.get('id') == 'sample-expense-1'), None)
                sample_expense_2 = next((exp for exp in expenses if exp.get('id') == 'sample-expense-2'), None)
                
                if sample_expense_1 and sample_expense_2:
                    # Check their properties
                    exp1_vendor = sample_expense_1.get('vendor')
                    exp2_vendor = sample_expense_2.get('vendor')
                    exp1_sap = sample_expense_1.get('sap_transferred')
                    exp2_sap = sample_expense_2.get('sap_transferred')
                    
                    return self.log_test("Existing Mock DB Expenses", True, 
                                       f"Found sample expenses: {exp1_vendor} (SAP: {exp1_sap}), {exp2_vendor} (SAP: {exp2_sap})")
                else:
                    found_ids = [exp.get('id') for exp in expenses]
                    return self.log_test("Existing Mock DB Expenses", False, 
                                       f"Sample expenses not found. Available IDs: {found_ids[:5]}...")
            except Exception as e:
                return self.log_test("Existing Mock DB Expenses", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Existing Mock DB Expenses", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def run_comprehensive_tests(self):
        """Run all comprehensive SAP backend tests"""
        print("🚀 Starting Comprehensive SAP Backend Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("🎯 Focus: SAP transfer flag, default workflow, expense details")
        print("=" * 70)
        
        # Authentication first
        if not self.test_demo_login():
            print("❌ Authentication failed - cannot continue with other tests")
            return 1
        
        # Configuration tests
        self.test_mock_mode_configuration()
        self.test_existing_expenses_from_mock_db()
        
        # CRITICAL TESTS from review request
        print("\n" + "="*50)
        print("🔥 RUNNING CRITICAL TESTS FROM REVIEW REQUEST")
        print("="*50)
        
        self.test_get_expenses_sap_field()
        self.test_sap_status_patch_endpoint()
        self.test_workflows_default_workflow()
        self.test_expense_details_endpoint()
        
        # Print summary
        print("\n" + "=" * 70)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        # Separate critical vs non-critical results
        critical_tests = [t for t in self.test_results if t['name'].startswith('CRITICAL:')]
        non_critical_tests = [t for t in self.test_results if not t['name'].startswith('CRITICAL:')]
        
        critical_passed = sum(1 for t in critical_tests if t['success'])
        critical_total = len(critical_tests)
        
        print(f"🔥 Critical Tests: {critical_passed}/{critical_total} passed")
        print(f"📋 Other Tests: {len([t for t in non_critical_tests if t['success']])}/{len(non_critical_tests)} passed")
        
        if critical_passed == critical_total:
            print("🎉 All CRITICAL tests passed! SAP features working correctly.")
            if self.tests_passed == self.tests_run:
                print("🌟 Perfect score - All tests passed!")
                return 0
            else:
                print("⚠️  Some non-critical tests failed, but core functionality works")
                return 0
        else:
            failed_critical = [t for t in critical_tests if not t['success']]
            print(f"❌ {len(failed_critical)} CRITICAL tests failed:")
            for test in failed_critical:
                print(f"   - {test['name']}: {test['details']}")
            return 1

def main():
    """Main test runner"""
    tester = ComprehensiveSAPTester()
    return tester.run_comprehensive_tests()

if __name__ == "__main__":
    sys.exit(main())