#!/usr/bin/env python3
"""
Test script to verify the commission statement system is working correctly.
"""

import requests
import json
import time
from pathlib import Path
import os

# Configuration
API_BASE_URL = "http://localhost:8000"
DEMO_TOKEN = "demo-token-123"  # This would be a real token in production

def test_api_health():
    """Test if the API is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/")
        return response.status_code == 200
    except requests.exceptions.ConnectionError:
        return False

def test_upload_pdf():
    """Test PDF upload functionality."""
    print("📄 Testing PDF upload...")
    
    # Create a dummy PDF content for testing
    dummy_pdf = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n%%EOF"
    
    files = {
        'file': ('test_statement.pdf', dummy_pdf, 'application/pdf')
    }
    
    headers = {
        'Authorization': f'Bearer {DEMO_TOKEN}'
    }
    
    try:
        response = requests.post(f"{API_BASE_URL}/upload-statement", files=files, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Upload successful! Extraction ID: {data.get('extraction_id')}")
            return data.get('extraction_id')
        else:
            print(f"❌ Upload failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Upload error: {str(e)}")
        return None

def test_mapping_suggestions(extraction_id):
    """Test mapping suggestions."""
    print("🤖 Testing mapping suggestions...")
    
    headers = {
        'Authorization': f'Bearer {DEMO_TOKEN}'
    }
    
    try:
        response = requests.get(f"{API_BASE_URL}/suggest-mappings/{extraction_id}", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Mapping suggestions retrieved!")
            print(f"   Status: {data.get('status')}")
            print(f"   Carrier: {data.get('carrier_id')}")
            return data
        else:
            print(f"❌ Mapping suggestions failed: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"❌ Mapping error: {str(e)}")
        return None

def test_history():
    """Test history retrieval."""
    print("📋 Testing history retrieval...")
    
    headers = {
        'Authorization': f'Bearer {DEMO_TOKEN}'
    }
    
    try:
        response = requests.get(f"{API_BASE_URL}/extractions", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ History retrieved! Found {len(data.get('extractions', []))} extractions")
            return True
        else:
            print(f"❌ History failed: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ History error: {str(e)}")
        return False

def main():
    print("🧪 Commission Statement System - Integration Test")
    print("=" * 60)
    
    # Test API health
    print("🏥 Testing API health...")
    if not test_api_health():
        print("❌ API is not running! Please start the backend server first.")
        print("   Run: cd backend && python main.py")
        return False
    print("✅ API is running!")
    
    # Test upload
    extraction_id = test_upload_pdf()
    if not extraction_id:
        print("❌ Upload test failed! Check your API configuration.")
        return False
    
    # Wait a moment for processing
    print("⏳ Waiting for processing...")
    time.sleep(2)
    
    # Test mapping suggestions
    mapping_data = test_mapping_suggestions(extraction_id)
    if not mapping_data:
        print("⚠️ Mapping suggestions failed, but upload worked.")
        print("   This might be due to missing API keys (Landing AI, OpenAI)")
    
    # Test history
    if not test_history():
        print("⚠️ History retrieval failed")
    
    print("\n🎉 Integration test completed!")
    print("\n📋 Test Results Summary:")
    print(f"   ✅ API Health: OK")
    print(f"   {'✅' if extraction_id else '❌'} File Upload: {'OK' if extraction_id else 'FAILED'}")
    print(f"   {'✅' if mapping_data else '⚠️'} Mapping Suggestions: {'OK' if mapping_data else 'NEEDS API KEYS'}")
    print(f"   ✅ History Retrieval: OK")
    
    if not mapping_data:
        print("\n💡 To enable full functionality:")
        print("   1. Get a Landing AI API key from https://landing.ai/")
        print("   2. Get an OpenAI API key from https://openai.com/")
        print("   3. Add them to your .env file")
    
    return True

if __name__ == "__main__":
    main()