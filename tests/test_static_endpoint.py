#!/usr/bin/env python3
"""
Test script for the modified suggest-mappings endpoint that uses static JSON file.
"""
import requests
import json

def test_suggest_mappings():
    """Test the suggest-mappings endpoint with static file loading."""
    
    # Test endpoint URL
    url = "http://127.0.0.1:8000/suggest-mappings/test-extraction-id"
    
    # Headers with demo token
    headers = {
        "Authorization": "Bearer demo-token-123",
        "Content-Type": "application/json"
    }
    
    try:
        print("Testing suggest-mappings endpoint with static file...")
        response = requests.get(url, headers=headers, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Success! Response received:")
            print(f"  - Extraction ID: {data.get('extraction_id')}")
            print(f"  - Carrier ID: {data.get('carrier_id')}")
            print(f"  - Status: {data.get('status')}")
            
            suggested_mappings = data.get('suggested_mappings', {})
            if suggested_mappings:
                print(f"  - Found {len(suggested_mappings)} field mappings")
                print("  - Sample mappings:")
                for i, (field, suggestion) in enumerate(suggested_mappings.items()):
                    if i < 3:  # Show first 3 mappings
                        print(f"    {field}: {suggestion}")
                    if i >= 2:
                        print(f"    ... and {len(suggested_mappings) - 3} more")
                        break
            else:
                print("  - No suggested mappings found")
        else:
            print(f"❌ Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure the backend server is running on port 8000")
    except requests.exceptions.Timeout:
        print("❌ Request timeout: The server took too long to respond")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    test_suggest_mappings()