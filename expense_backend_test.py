#!/usr/bin/env python3
"""
Focused Backend Testing for Expense Management - CLOB Reading & Details
Tests critical expense management functionality with focus on:
1. GET /api/expenses - CLOB reading for items and totals
2. POST /api/expenses/upload - Image upload, expense saving, categories extraction  
3. GET /api/expenses/{id}/details - Image base64 and categories return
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

class ExpenseBackendTester:
    def __init__(self, base_url="https://expense-ai-15.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.workflow_id = None
        self.uploaded_expense_id = None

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

    def setup_demo_session(self):
        """Setup demo user session as specified in requirements"""
        print("\n🔍 Setting up Demo Session...")
        
        # Test demo login with specified credentials
        login_data = {
            'name': 'Demo User',
            'email': 'demo@example.com'
        }
        
        response = self.make_request('POST', 'auth/login', data=login_data)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                self.user_id = result.get('user', {}).get('id')
                
                # Extract session token from cookies
                if 'Set-Cookie' in response.headers:
                    cookie_header = response.headers['Set-Cookie']
                    if 'session_token=' in cookie_header:
                        self.session_token = cookie_header.split('session_token=')[1].split(';')[0]
                
                success = self.log_test("Demo Login Setup", True, 
                                      f"User ID: {self.user_id}, Session: {'Yes' if self.session_token else 'No'}")
                return success
            except Exception as e:
                return self.log_test("Demo Login Setup", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Demo Login Setup", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def setup_workflow(self):
        """Get available workflows for expense processing"""
        print("\n🔍 Setting up Workflow...")
        
        if not self.session_token:
            return self.log_test("Workflow Setup", False, "No session token available")
        
        # Get existing workflows (should have demo workflow in MOCK_MODE)
        response = self.make_request('GET', 'workflows')
        
        if response and response.status_code == 200:
            try:
                workflows = response.json()
                if workflows:
                    self.workflow_id = workflows[0]['id']
                    return self.log_test("Get Workflows", True, 
                                       f"Found {len(workflows)} workflows, using: {self.workflow_id}")
                else:
                    return self.log_test("Get Workflows", False, "No workflows available")
            except Exception as e:
                return self.log_test("Workflow Setup", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Get Workflows", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_get_expenses_clob_reading(self):
        """Test GET /api/expenses - Verify CLOB reading for items and totals"""
        print("\n🔍 Testing GET /api/expenses - CLOB Reading...")
        
        if not self.session_token:
            return self.log_test("GET Expenses CLOB", False, "No session token available")
        
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                
                if not expenses:
                    return self.log_test("GET Expenses CLOB", True, "No expenses found (empty list is valid)")
                
                # Check CLOB reading - items and totals should be properly parsed
                clob_issues = []
                for expense in expenses:
                    expense_id = expense.get('id', 'unknown')
                    
                    # Check items field (should be list, not string)
                    items = expense.get('items')
                    if items is None:
                        clob_issues.append(f"Expense {expense_id}: items is None")
                    elif isinstance(items, str):
                        clob_issues.append(f"Expense {expense_id}: items is string (CLOB not read)")
                    elif not isinstance(items, list):
                        clob_issues.append(f"Expense {expense_id}: items is not list")
                    
                    # Check totals field (should be dict, not string)
                    totals = expense.get('totals')
                    if totals is None:
                        clob_issues.append(f"Expense {expense_id}: totals is None")
                    elif isinstance(totals, str):
                        clob_issues.append(f"Expense {expense_id}: totals is string (CLOB not read)")
                    elif not isinstance(totals, dict):
                        clob_issues.append(f"Expense {expense_id}: totals is not dict")
                    
                    # Validate items structure if it's a list
                    if isinstance(items, list):
                        for i, item in enumerate(items):
                            if not isinstance(item, dict):
                                clob_issues.append(f"Expense {expense_id}: item {i} is not dict")
                            else:
                                required_item_fields = ['desc', 'qty', 'unit_price', 'vat_rate']
                                missing_fields = [f for f in required_item_fields if f not in item]
                                if missing_fields:
                                    clob_issues.append(f"Expense {expense_id}: item {i} missing fields: {missing_fields}")
                    
                    # Validate totals structure if it's a dict
                    if isinstance(totals, dict):
                        required_total_fields = ['net', 'vat', 'gross']
                        missing_fields = [f for f in required_total_fields if f not in totals]
                        if missing_fields:
                            clob_issues.append(f"Expense {expense_id}: totals missing fields: {missing_fields}")
                
                success = len(clob_issues) == 0
                details = f"Checked {len(expenses)} expenses. Issues: {'; '.join(clob_issues) if clob_issues else 'None'}"
                
                return self.log_test("GET Expenses CLOB", success, details)
                
            except Exception as e:
                return self.log_test("GET Expenses CLOB", False, f"JSON parse error: {e}")
        else:
            return self.log_test("GET Expenses CLOB", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def create_test_invoice_image(self):
        """Create a test invoice image for upload testing"""
        # Create a simple but valid PNG image
        png_data = base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
        )
        return png_data

    def test_expense_upload_comprehensive(self):
        """Test POST /api/expenses/upload - Comprehensive upload testing"""
        print("\n🔍 Testing POST /api/expenses/upload - Comprehensive...")
        
        if not self.session_token:
            return self.log_test("Expense Upload", False, "No session token available")
        
        if not self.workflow_id:
            return self.log_test("Expense Upload", False, "No workflow ID available")
        
        # Create test invoice image
        test_image = self.create_test_invoice_image()
        
        files = {'file': ('turkish_invoice.png', io.BytesIO(test_image), 'image/png')}
        data = {
            'workflow_id': self.workflow_id,
            'provider': 'openai',
            'model': 'gpt-5'  # As specified in requirements
        }
        
        response = self.make_request('POST', 'expenses/upload', data=data, files=files)
        
        if response and response.status_code == 200:
            try:
                result = response.json()
                
                # Check if expense was created and saved to mock DB
                expense_id = result.get('expense_id')
                expense = result.get('expense', {})
                llm_result = result.get('llm_result', {})
                
                upload_issues = []
                
                # 1. Check expense is saved to mock DB
                if not expense_id:
                    upload_issues.append("No expense_id returned")
                else:
                    self.uploaded_expense_id = expense_id
                
                # 2. Check expense details are saved separately
                if not expense.get('id'):
                    upload_issues.append("Expense object missing ID")
                
                # 3. Check image is stored as base64 (will verify in details endpoint)
                
                # 4. Check categories are extracted from items
                items = expense.get('items', [])
                categories_found = []
                for item in items:
                    category = item.get('category')
                    if category:
                        categories_found.append(category)
                
                # 5. Check LLM processing
                llm_processed = llm_result is not None
                
                # 6. Check Turkish currency default
                currency_correct = expense.get('currency') == 'TRY'
                
                success = len(upload_issues) == 0 and expense_id is not None
                details = f"Expense ID: {expense_id}, Categories: {categories_found}, LLM: {'Yes' if llm_processed else 'No'}, Currency: {expense.get('currency')}, Issues: {'; '.join(upload_issues) if upload_issues else 'None'}"
                
                return self.log_test("Expense Upload", success, details)
                
            except Exception as e:
                return self.log_test("Expense Upload", False, f"JSON parse error: {e}")
        else:
            return self.log_test("Expense Upload", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_expense_details_endpoint(self):
        """Test GET /api/expenses/{id}/details - Image and categories return"""
        print("\n🔍 Testing GET /api/expenses/{id}/details...")
        
        if not self.session_token:
            return self.log_test("Expense Details", False, "No session token available")
        
        # Use uploaded expense ID or get first available expense
        expense_id = self.uploaded_expense_id
        
        if not expense_id:
            # Get first expense from list
            response = self.make_request('GET', 'expenses')
            if response and response.status_code == 200:
                try:
                    expenses = response.json()
                    if expenses:
                        expense_id = expenses[0]['id']
                    else:
                        return self.log_test("Expense Details", False, "No expenses available for testing")
                except Exception as e:
                    return self.log_test("Expense Details", False, f"Could not get expense list: {e}")
            else:
                return self.log_test("Expense Details", False, "Could not get expense list")
        
        # Test the details endpoint
        response = self.make_request('GET', f'expenses/{expense_id}/details')
        
        if response and response.status_code == 200:
            try:
                details = response.json()
                
                detail_issues = []
                
                # 1. Check image is returned in base64 format
                image_base64 = details.get('image_base64')
                if not image_base64:
                    detail_issues.append("No image_base64 field")
                elif not isinstance(image_base64, str):
                    detail_issues.append("image_base64 is not string")
                elif len(image_base64) < 10:  # Should be substantial base64 data
                    detail_issues.append("image_base64 seems too short")
                
                # 2. Check categories are returned as array
                categories = details.get('categories')
                if categories is None:
                    detail_issues.append("No categories field")
                elif not isinstance(categories, list):
                    detail_issues.append("categories is not array")
                
                # 3. Check GPT analysis text
                gpt_analysis = details.get('gpt_analysis')
                if gpt_analysis is not None and not isinstance(gpt_analysis, str):
                    detail_issues.append("gpt_analysis is not string")
                
                # 4. Check required fields
                required_fields = ['id', 'expense_id', 'created_at']
                missing_fields = [f for f in required_fields if f not in details]
                if missing_fields:
                    detail_issues.append(f"Missing required fields: {missing_fields}")
                
                # 5. Check expense_id matches
                if details.get('expense_id') != expense_id:
                    detail_issues.append(f"expense_id mismatch: {details.get('expense_id')} vs {expense_id}")
                
                success = len(detail_issues) == 0
                details_summary = f"Image: {'Yes' if image_base64 else 'No'}, Categories: {len(categories) if isinstance(categories, list) else 'Invalid'}, GPT: {'Yes' if gpt_analysis else 'No'}, Issues: {'; '.join(detail_issues) if detail_issues else 'None'}"
                
                return self.log_test("Expense Details", success, details_summary)
                
            except Exception as e:
                return self.log_test("Expense Details", False, f"JSON parse error: {e}")
        elif response and response.status_code == 404:
            return self.log_test("Expense Details", False, f"Expense details not found for ID: {expense_id}")
        else:
            return self.log_test("Expense Details", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_categories_extraction(self):
        """Test categories extraction from items"""
        print("\n🔍 Testing Categories Extraction...")
        
        if not self.session_token:
            return self.log_test("Categories Extraction", False, "No session token available")
        
        # Get expenses and check category extraction
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                
                if not expenses:
                    return self.log_test("Categories Extraction", True, "No expenses to check")
                
                category_issues = []
                total_categories_found = set()
                
                for expense in expenses:
                    expense_id = expense.get('id', 'unknown')
                    items = expense.get('items', [])
                    
                    # Check if items have categories
                    item_categories = []
                    for item in items:
                        category = item.get('category')
                        if category:
                            item_categories.append(category)
                            total_categories_found.add(category)
                    
                    # Get details to check if categories are properly extracted
                    details_response = self.make_request('GET', f'expenses/{expense.get("id")}/details')
                    if details_response and details_response.status_code == 200:
                        try:
                            details = details_response.json()
                            stored_categories = details.get('categories', [])
                            
                            # Check if categories match items
                            expected_categories = list(set(item_categories))
                            if set(stored_categories) != set(expected_categories):
                                category_issues.append(f"Expense {expense_id}: stored categories {stored_categories} don't match item categories {expected_categories}")
                        except:
                            category_issues.append(f"Expense {expense_id}: could not parse details")
                
                # Check for Turkish categories (as specified in requirements)
                turkish_categories = ['Yemek', 'Ulaşım', 'Konaklama', 'Ofis', 'IT', 'Danışmanlık', 'Pazarlama', 'Diğer']
                turkish_found = [cat for cat in total_categories_found if cat in turkish_categories]
                
                success = len(category_issues) == 0
                details = f"Categories found: {list(total_categories_found)}, Turkish: {turkish_found}, Issues: {'; '.join(category_issues) if category_issues else 'None'}"
                
                return self.log_test("Categories Extraction", success, details)
                
            except Exception as e:
                return self.log_test("Categories Extraction", False, f"Error: {e}")
        else:
            return self.log_test("Categories Extraction", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def test_mock_mode_configuration(self):
        """Test MOCK_MODE configuration is working"""
        print("\n🔍 Testing MOCK_MODE Configuration...")
        
        if not self.session_token:
            return self.log_test("MOCK_MODE Config", False, "No session token available")
        
        # In MOCK_MODE, we should have sample data
        response = self.make_request('GET', 'expenses')
        
        if response and response.status_code == 200:
            try:
                expenses = response.json()
                
                # Check for sample expenses (should exist in MOCK_MODE)
                has_sample_data = len(expenses) > 0
                
                # Check sample data structure
                sample_valid = True
                if expenses:
                    sample_expense = expenses[0]
                    # Check for demo user ID or consistent structure
                    if sample_expense.get('user_id') and sample_expense.get('vendor'):
                        sample_valid = True
                    else:
                        sample_valid = False
                
                mock_working = has_sample_data and sample_valid
                details = f"Sample expenses: {len(expenses)}, Valid structure: {'Yes' if sample_valid else 'No'}"
                
                return self.log_test("MOCK_MODE Config", mock_working, details)
                
            except Exception as e:
                return self.log_test("MOCK_MODE Config", False, f"Error: {e}")
        else:
            return self.log_test("MOCK_MODE Config", False, 
                               f"Status: {response.status_code if response else 'No response'}")

    def run_focused_tests(self):
        """Run focused backend tests for expense management"""
        print("🚀 Starting Focused Expense Management Backend Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("🎯 Focus: CLOB reading, expense upload, and details endpoint")
        print("=" * 80)
        
        # Setup
        if not self.setup_demo_session():
            print("❌ Could not setup demo session - aborting tests")
            return 1
        
        if not self.setup_workflow():
            print("❌ Could not setup workflow - aborting tests")
            return 1
        
        # Critical Tests as specified in requirements
        print("\n🔥 CRITICAL TESTS:")
        self.test_get_expenses_clob_reading()
        self.test_expense_upload_comprehensive()
        self.test_expense_details_endpoint()
        
        # Additional validation tests
        print("\n🔍 VALIDATION TESTS:")
        self.test_categories_extraction()
        self.test_mock_mode_configuration()
        
        # Print summary
        print("\n" + "=" * 80)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        # Print failed tests details
        failed_tests = [test for test in self.test_results if not test['success']]
        if failed_tests:
            print("\n❌ Failed Tests:")
            for test in failed_tests:
                print(f"  - {test['name']}: {test['details']}")
        
        # Print critical issues
        critical_failed = [test for test in failed_tests if 'CLOB' in test['name'] or 'Upload' in test['name'] or 'Details' in test['name']]
        if critical_failed:
            print(f"\n🚨 CRITICAL ISSUES FOUND: {len(critical_failed)} critical tests failed")
            for test in critical_failed:
                print(f"  🔥 {test['name']}: {test['details']}")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    """Main test runner"""
    tester = ExpenseBackendTester()
    return tester.run_focused_tests()

if __name__ == "__main__":
    sys.exit(main())