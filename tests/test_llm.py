#!/usr/bin/env python3
"""
Test script for LLM service using the LandingAI JSON response.
"""

import json
import sys
import os
from pathlib import Path

# Add backend to path so we can import services
backend_path = Path(__file__).parent / "backend"
sys.path.append(str(backend_path))

# Change working directory to backend for proper imports
os.chdir(backend_path)

from services.llm_service import LLMService

def load_landingai_response():
    """Load the LandingAI JSON response from docs folder."""
    json_path = "docs/HNE_comm_system_response_20251010_155447.json"
    
    with open(json_path, 'r') as f:
        return json.load(f)

async def test_llm_mapping():
    """Test the LLM service with real LandingAI data."""
    print("Loading LandingAI JSON response...")
    landingai_response = load_landingai_response()
    
    print(f"Loaded response with {len(landingai_response.get('chunks', []))} chunks")
    
    print("\nInitializing LLM service...")
    llm_service = LLMService()
    
    print("Calling LLM to suggest mappings...")
    try:
        mappings = await llm_service.suggest_mappings(landingai_response)
        
        print("\n" + "="*60)
        print("LLM SUGGESTED MAPPINGS:")
        print("="*60)
        print(json.dumps(mappings, indent=2))
        
    except Exception as e:
        print(f"Error calling LLM service: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_llm_mapping())