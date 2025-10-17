#!/usr/bin/env python3
"""
Test script to verify OpenAI API key is working.
"""

import openai
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_openai_api():
    """Test if OpenAI API key is valid and working."""
    
    # Get API key from environment
    api_key = os.getenv("OPENAI_API_KEY")
    print(f"Testing OpenAI API key: {api_key[:20]}...")
    
    # Initialize OpenAI client
    client = openai.OpenAI(api_key=api_key)
    
    try:
        # Make a simple API call
        print("Making test API call to OpenAI...")
        
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant."
                },
                {
                    "role": "user", 
                    "content": "Say 'Hello, API test successful!' if you can read this."
                }
            ],
            max_tokens=50,
            temperature=0
        )
        
        # Print the response
        result = response.choices[0].message.content
        print(f"✅ OpenAI API Response: {result}")
        print("✅ OpenAI API key is working correctly!")
        
        return True
        
    except Exception as e:
        print(f"❌ OpenAI API Error: {e}")
        return False

if __name__ == "__main__":
    test_openai_api()