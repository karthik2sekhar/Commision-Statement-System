#!/usr/bin/env python3
"""
Generate a valid JWT token for API testing.
"""

import sys
sys.path.append('backend')

from utils.auth import create_access_token
from datetime import timedelta

def generate_test_token():
    """Generate a valid JWT token for testing."""
    
    # Create a token with test user data
    token_data = {
        "sub": "test_user_123",  # subject (user ID)
        "username": "test_user"
    }
    
    # Create token with 1 hour expiration
    access_token = create_access_token(
        data=token_data,
        expires_delta=timedelta(hours=1)
    )
    
    return access_token

if __name__ == "__main__":
    token = generate_test_token()
    print("Valid JWT Token for testing:")
    print(token)
    
    # Test the token with the extraction API
    import requests
    
    url = "http://localhost:8000/extract-data/test-multirow"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    print(f"\nTesting with valid token...")
    try:
        response = requests.get(url, headers=headers, timeout=30)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ SUCCESS! Total rows: {data.get('total_rows')}")
            print(f"Extracted rows: {len(data.get('extracted_rows', []))}")
        else:
            print(f"Error: {response.text}")
    
    except Exception as e:
        print(f"Request failed: {e}")