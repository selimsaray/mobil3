#!/usr/bin/env python3
"""
Test real image upload with proper Turkish invoice processing
"""

import requests
import json
import base64
import io
from PIL import Image, ImageDraw, ImageFont

def create_realistic_invoice_image():
    """Create a realistic Turkish invoice image"""
    # Create a white image
    img = Image.new('RGB', (800, 600), color='white')
    draw = ImageDraw.Draw(img)
    
    # Try to use a default font, fallback to basic if not available
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except:
        font = ImageFont.load_default()
        small_font = ImageFont.load_default()
    
    # Draw invoice content in Turkish
    draw.text((50, 50), "FATURA / INVOICE", fill='black', font=font)
    draw.text((50, 100), "Firma: Teknoloji AŞ", fill='black', font=small_font)
    draw.text((50, 130), "Fatura No: FAT-2024-001", fill='black', font=small_font)
    draw.text((50, 160), "Tarih: 2024-01-15", fill='black', font=small_font)
    draw.text((50, 190), "Para Birimi: TRY", fill='black', font=small_font)
    
    # Draw items table
    draw.text((50, 250), "ÜRÜN/HİZMET", fill='black', font=small_font)
    draw.text((300, 250), "ADET", fill='black', font=small_font)
    draw.text((400, 250), "BİRİM FİYAT", fill='black', font=small_font)
    draw.text((550, 250), "KDV %", fill='black', font=small_font)
    draw.text((650, 250), "TOPLAM", fill='black', font=small_font)
    
    # Item 1
    draw.text((50, 280), "Yazılım Lisansı", fill='black', font=small_font)
    draw.text((300, 280), "1", fill='black', font=small_font)
    draw.text((400, 280), "1000.00", fill='black', font=small_font)
    draw.text((550, 280), "18", fill='black', font=small_font)
    draw.text((650, 280), "1180.00", fill='black', font=small_font)
    
    # Item 2
    draw.text((50, 310), "Danışmanlık Hizmeti", fill='black', font=small_font)
    draw.text((300, 310), "2", fill='black', font=small_font)
    draw.text((400, 310), "500.00", fill='black', font=small_font)
    draw.text((550, 310), "18", fill='black', font=small_font)
    draw.text((650, 310), "1180.00", fill='black', font=small_font)
    
    # Totals
    draw.text((450, 380), "Ara Toplam: 2000.00 TRY", fill='black', font=small_font)
    draw.text((450, 410), "KDV: 360.00 TRY", fill='black', font=small_font)
    draw.text((450, 440), "GENEL TOPLAM: 2360.00 TRY", fill='black', font=font)
    
    # Convert to bytes
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr.getvalue()

def test_realistic_invoice_processing():
    """Test with a realistic Turkish invoice"""
    base_url = "https://expense-ai-15.preview.emergentagent.com/api"
    
    # Login first
    login_data = {
        'name': 'Test User',
        'email': 'testuser@example.com'
    }
    
    login_response = requests.post(f"{base_url}/auth/login", data=login_data)
    if login_response.status_code != 200:
        print("❌ Login failed")
        return False
    
    # Extract session token
    session_token = None
    if 'Set-Cookie' in login_response.headers:
        cookie_header = login_response.headers['Set-Cookie']
        if 'session_token=' in cookie_header:
            session_token = cookie_header.split('session_token=')[1].split(';')[0]
    
    if not session_token:
        print("❌ No session token received")
        return False
    
    headers = {'Cookie': f'session_token={session_token}'}
    
    # Get workflows
    workflows_response = requests.get(f"{base_url}/workflows", headers=headers)
    if workflows_response.status_code != 200:
        print("❌ Failed to get workflows")
        return False
    
    workflows = workflows_response.json()
    if not workflows:
        print("❌ No workflows available")
        return False
    
    workflow_id = workflows[0]['id']
    
    # Create realistic invoice image
    print("🖼️ Creating realistic Turkish invoice image...")
    invoice_image = create_realistic_invoice_image()
    
    # Upload the invoice
    files = {'file': ('turkish_invoice.png', io.BytesIO(invoice_image), 'image/png')}
    data = {
        'workflow_id': workflow_id,
        'provider': 'openai',
        'model': 'gpt-4o-mini'
    }
    
    print("📤 Uploading invoice for LLM processing...")
    upload_response = requests.post(f"{base_url}/expenses/upload", data=data, files=files, headers=headers)
    
    if upload_response.status_code != 200:
        print(f"❌ Upload failed: {upload_response.status_code}")
        print(f"Response: {upload_response.text}")
        return False
    
    result = upload_response.json()
    print("✅ Upload successful!")
    
    # Analyze the results
    expense = result.get('expense', {})
    llm_result = result.get('llm_result', {})
    
    print(f"\n📊 LLM Processing Results:")
    print(f"LLM Success: {llm_result.get('success', False)}")
    print(f"Vendor: {expense.get('vendor', 'N/A')}")
    print(f"Invoice No: {expense.get('invoice_no', 'N/A')}")
    print(f"Date: {expense.get('date', 'N/A')}")
    print(f"Currency: {expense.get('currency', 'N/A')}")
    print(f"Items: {len(expense.get('items', []))}")
    
    if expense.get('items'):
        print("\n📋 Extracted Items:")
        for i, item in enumerate(expense.get('items', []), 1):
            print(f"  {i}. {item.get('desc', 'N/A')} - {item.get('qty', 0)} x {item.get('unit_price', 0)} TRY (KDV: {item.get('vat_rate', 0)}%)")
    
    totals = expense.get('totals', {})
    print(f"\n💰 Totals:")
    print(f"Net: {totals.get('net', 0)} TRY")
    print(f"VAT: {totals.get('vat', 0)} TRY")
    print(f"Gross: {totals.get('gross', 0)} TRY")
    
    if llm_result.get('success'):
        print("\n✅ LLM Integration working correctly!")
        print("✅ Turkish prompt processing successful!")
        print("✅ JSON extraction working!")
        return True
    else:
        print(f"\n❌ LLM Processing failed: {llm_result.get('error', 'Unknown error')}")
        if llm_result.get('raw'):
            print(f"Raw response: {llm_result.get('raw')[:200]}...")
        return False

if __name__ == "__main__":
    success = test_realistic_invoice_processing()
    print(f"\n🎯 Turkish Invoice Processing: {'✅ WORKING' if success else '❌ ISSUES FOUND'}")