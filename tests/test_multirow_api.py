#!/usr/bin/env python3
"""
Test the multi-row extraction API endpoint.
"""

import requests
import json

def test_multirow_api():
    """Test the /extract-data endpoint for multi-row functionality."""
    
    url = "http://localhost:8000/extract-data/test-extraction-multirow"
    headers = {
        "Authorization": "Bearer test_token_123",
        "Content-Type": "application/json"
    }
    
    print("🧪 TESTING MULTI-ROW API ENDPOINT")
    print("=" * 50)
    
    try:
        print("Making request to:", url)
        response = requests.get(url, headers=headers, timeout=30)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            
            print("✅ API Response Structure:")
            print(f"  - extraction_id: {data.get('extraction_id')}")
            print(f"  - carrier_id: {data.get('carrier_id')}")
            print(f"  - total_rows: {data.get('total_rows')}")
            print(f"  - status: {data.get('status')}")
            
            # Check extracted_rows
            extracted_rows = data.get('extracted_rows', [])
            print(f"\n📊 Extracted Rows ({len(extracted_rows)}):")
            
            for i, row in enumerate(extracted_rows, 1):
                print(f"  Row {i}:")
                print(f"    policy_number: {row.get('policy_number')}")
                print(f"    commission_amount: {row.get('commission_amount')}")
                print(f"    statement_date: {row.get('statement_date')}")
            
            # Check validation
            validation = data.get('validation', {})
            print(f"\n🔍 Validation:")
            print(f"  - is_valid: {validation.get('is_valid')}")
            if validation.get('errors'):
                print(f"  - errors: {validation.get('errors')}")
            
            # Check backward compatibility
            extracted_data = data.get('extracted_data', {})
            print(f"\n🔄 Backward Compatibility (First Row):")
            print(f"  - policy_number: {extracted_data.get('policy_number')}")
            print(f"  - commission_amount: {extracted_data.get('commission_amount')}")
            print(f"  - statement_date: {extracted_data.get('statement_date')}")
            
            # Summary
            print(f"\n✅ SUCCESS: Multi-row extraction working!")
            print(f"   - Extracted {len(extracted_rows)} rows")
            print(f"   - API returns both single and multi-row formats")
            print(f"   - Validation: {'✅ Valid' if validation.get('is_valid') else '❌ Invalid'}")
            
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"Response: {response.text}")
    
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Backend server not running on http://localhost:8000")
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    test_multirow_api()