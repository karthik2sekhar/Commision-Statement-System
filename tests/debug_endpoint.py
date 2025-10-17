#!/usr/bin/env python3
"""
Debug script to test the suggest-mappings endpoint and see exactly what it returns.
"""
import requests
import json

def debug_suggest_mappings():
    """Debug the suggest-mappings endpoint response."""
    
    # Test endpoint URL
    url = "http://127.0.0.1:8000/suggest-mappings/test-extraction-id"
    
    # Headers with demo token
    headers = {
        "Authorization": "Bearer demo-token-123",
        "Content-Type": "application/json"
    }
    
    try:
        print("🔍 Testing suggest-mappings endpoint response structure...")
        response = requests.get(url, headers=headers, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("\n✅ Full Response Structure:")
            print(json.dumps(data, indent=2))
            
            print("\n🔍 Checking for available_fields:")
            
            # Check top level
            if 'available_fields' in data:
                print(f"✅ Found available_fields at top level: {len(data['available_fields'])} fields")
                print(f"   Fields: {data['available_fields'][:5]}...")
            
            # Check in suggested_mappings
            if 'suggested_mappings' in data:
                print(f"✅ Found suggested_mappings")
                sm = data['suggested_mappings']
                
                if 'available_fields' in sm:
                    print(f"✅ Found available_fields in suggested_mappings: {len(sm['available_fields'])} fields")
                    print(f"   Fields: {sm['available_fields']}")
                else:
                    print("❌ NO available_fields found in suggested_mappings")
                
                if 'mappings' in sm:
                    print(f"✅ Found mappings: {len(sm['mappings'])} mappings")
                    for mapping in sm['mappings']:
                        print(f"   {mapping.get('db_field')} -> {mapping.get('source_field')}")
                else:
                    print("❌ NO mappings found in suggested_mappings")
            else:
                print("❌ NO suggested_mappings found in response")
                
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
    debug_suggest_mappings()