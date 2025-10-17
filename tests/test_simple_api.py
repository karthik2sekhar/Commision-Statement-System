#!/usr/bin/env python3
"""
Simple test to check extraction endpoint.
"""

import requests
import json

def test_simple_extraction():
    """Test basic extraction endpoint."""
    
    url = "http://localhost:8000/extract-data/simple-test"
    headers = {
        "Authorization": "Bearer test_token_123"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("Keys:", list(data.keys()))
            print("Status:", data.get('status'))
        else:
            print("Error:", response.text)
    
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_simple_extraction()