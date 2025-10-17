#!/usr/bin/env python3
"""
Test script to verify the extraction fix without stopping the server.
This script will make HTTP requests to the running server.
"""

import requests
import json
import time

def test_extraction():
    """Test the extraction endpoint with the current server."""
    
    base_url = "http://localhost:8000"
    
    # Test credentials (using the same test token from previous tests)
    headers = {
        "Authorization": "Bearer test_token_123",
        "Content-Type": "application/json"
    }
    
    print("🔍 Testing Extraction Fix")
    print("=" * 50)
    
    try:
        # Test the extract-data endpoint
        print("1. Testing extract-data endpoint...")
        extraction_id = "test_extraction_001"
        
        response = requests.get(
            f"{base_url}/extract-data/{extraction_id}",
            headers=headers,
            timeout=30
        )
        
        print(f"   Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("   ✅ Success! Response structure:")
            
            # Print extracted values
            if "extracted_values" in data:
                print("   📋 Extracted Values:")
                for field, value in data["extracted_values"].items():
                    print(f"      {field}: {value}")
            
            # Print validation results
            if "validation" in data:
                validation = data["validation"]
                print(f"   ✅ Validation - Valid: {validation.get('is_valid', False)}")
                if validation.get("errors"):
                    print(f"   ❌ Errors: {validation['errors']}")
                if validation.get("warnings"):
                    print(f"   ⚠️  Warnings: {validation['warnings']}")
            
            print("\n📊 Full Response:")
            print(json.dumps(data, indent=2))
            
        else:
            print(f"   ❌ Failed with status {response.status_code}")
            print(f"   Response: {response.text}")
    
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server. Make sure it's running on http://localhost:8000")
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    print("Starting extraction test...")
    print("Note: Make sure the server is running on http://localhost:8000")
    print()
    
    # Wait a moment for server to be ready
    time.sleep(1)
    
    test_extraction()