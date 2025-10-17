#!/usr/bin/env python3
"""
Quick test script for the extract-data endpoint.
"""

import requests
import json

def test_extraction():
    url = "http://localhost:8000/extract-data/test-extraction"
    headers = {
        "Authorization": "Bearer test-token-123"
    }
    
    try:
        print("Testing extract-data endpoint...")
        response = requests.get(url, headers=headers)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("Response:")
            print(json.dumps(data, indent=2))
        else:
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"Error making request: {str(e)}")

if __name__ == "__main__":
    test_extraction()