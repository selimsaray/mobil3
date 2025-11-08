#!/usr/bin/env python3
"""
Test the compute_totals function for accuracy
"""

def compute_totals(items):
    """Same function as in server.py"""
    net = sum(float(i.get("qty",1)) * float(i.get("unit_price",0)) for i in items)
    vat = sum(float(i.get("qty",1)) * float(i.get("unit_price",0)) * float(i.get("vat_rate",18))/100 for i in items)
    return {"net": net, "vat": vat, "gross": net + vat}

def test_totals_calculation():
    """Test various scenarios for totals calculation"""
    print("🧮 Testing Totals Calculation Function...")
    
    # Test Case 1: Simple single item
    items1 = [
        {"desc": "Test Item", "qty": 1, "unit_price": 100.0, "vat_rate": 18}
    ]
    result1 = compute_totals(items1)
    expected1 = {"net": 100.0, "vat": 18.0, "gross": 118.0}
    
    test1_pass = (result1["net"] == expected1["net"] and 
                  result1["vat"] == expected1["vat"] and 
                  result1["gross"] == expected1["gross"])
    
    print(f"✅ Test 1 - Single Item: {'PASS' if test1_pass else 'FAIL'}")
    print(f"   Expected: {expected1}")
    print(f"   Got: {result1}")
    
    # Test Case 2: Multiple items with different VAT rates
    items2 = [
        {"desc": "Software", "qty": 1, "unit_price": 1000.0, "vat_rate": 18},
        {"desc": "Food", "qty": 2, "unit_price": 50.0, "vat_rate": 10},
        {"desc": "Book", "qty": 1, "unit_price": 30.0, "vat_rate": 1}
    ]
    result2 = compute_totals(items2)
    # Net: 1000 + (2*50) + 30 = 1130
    # VAT: (1000*18/100) + (100*10/100) + (30*1/100) = 180 + 10 + 0.3 = 190.3
    # Gross: 1130 + 190.3 = 1320.3
    expected2 = {"net": 1130.0, "vat": 190.3, "gross": 1320.3}
    
    test2_pass = (abs(result2["net"] - expected2["net"]) < 0.01 and 
                  abs(result2["vat"] - expected2["vat"]) < 0.01 and 
                  abs(result2["gross"] - expected2["gross"]) < 0.01)
    
    print(f"✅ Test 2 - Multiple Items: {'PASS' if test2_pass else 'FAIL'}")
    print(f"   Expected: {expected2}")
    print(f"   Got: {result2}")
    
    # Test Case 3: Edge case with zero values
    items3 = [
        {"desc": "Free Item", "qty": 1, "unit_price": 0.0, "vat_rate": 18},
        {"desc": "Normal Item", "qty": 1, "unit_price": 100.0, "vat_rate": 18}
    ]
    result3 = compute_totals(items3)
    expected3 = {"net": 100.0, "vat": 18.0, "gross": 118.0}
    
    test3_pass = (result3["net"] == expected3["net"] and 
                  result3["vat"] == expected3["vat"] and 
                  result3["gross"] == expected3["gross"])
    
    print(f"✅ Test 3 - Zero Values: {'PASS' if test3_pass else 'FAIL'}")
    print(f"   Expected: {expected3}")
    print(f"   Got: {result3}")
    
    # Test Case 4: Missing fields (should use defaults)
    items4 = [
        {"desc": "Item with defaults"},  # Should use qty=1, unit_price=0, vat_rate=18
        {"desc": "Partial item", "unit_price": 50.0}  # Should use qty=1, vat_rate=18
    ]
    result4 = compute_totals(items4)
    expected4 = {"net": 50.0, "vat": 9.0, "gross": 59.0}
    
    test4_pass = (result4["net"] == expected4["net"] and 
                  result4["vat"] == expected4["vat"] and 
                  result4["gross"] == expected4["gross"])
    
    print(f"✅ Test 4 - Default Values: {'PASS' if test4_pass else 'FAIL'}")
    print(f"   Expected: {expected4}")
    print(f"   Got: {result4}")
    
    # Test Case 5: Turkish VAT rates
    items5 = [
        {"desc": "Standard Rate", "qty": 1, "unit_price": 100.0, "vat_rate": 18},
        {"desc": "Reduced Rate", "qty": 1, "unit_price": 100.0, "vat_rate": 10},
        {"desc": "Super Reduced", "qty": 1, "unit_price": 100.0, "vat_rate": 1},
        {"desc": "Higher Rate", "qty": 1, "unit_price": 100.0, "vat_rate": 20}
    ]
    result5 = compute_totals(items5)
    # Net: 400, VAT: 18+10+1+20 = 49, Gross: 449
    expected5 = {"net": 400.0, "vat": 49.0, "gross": 449.0}
    
    test5_pass = (result5["net"] == expected5["net"] and 
                  result5["vat"] == expected5["vat"] and 
                  result5["gross"] == expected5["gross"])
    
    print(f"✅ Test 5 - Turkish VAT Rates: {'PASS' if test5_pass else 'FAIL'}")
    print(f"   Expected: {expected5}")
    print(f"   Got: {result5}")
    
    all_tests_pass = test1_pass and test2_pass and test3_pass and test4_pass and test5_pass
    
    print(f"\n🎯 Totals Calculation: {'✅ ALL TESTS PASS' if all_tests_pass else '❌ SOME TESTS FAILED'}")
    return all_tests_pass

if __name__ == "__main__":
    test_totals_calculation()