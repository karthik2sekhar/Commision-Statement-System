#!/usr/bin/env python3
"""
Test script to check the exact LLM response structure for available_fields debugging.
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

async def debug_llm_response():
    """Debug the exact structure returned by LLM service."""
    print("🔍 Loading LandingAI JSON response...")
    landingai_response = load_landingai_response()
    
    print(f"✅ Loaded response with {len(landingai_response.get('chunks', []))} chunks")
    
    print("\n🔍 Initializing LLM service...")
    llm_service = LLMService()
    
    print("🔍 Testing LLM response structure...")
    try:
        response = await llm_service.suggest_mappings(landingai_response)
        
        print("\n" + "="*60)
        print("🔍 ANALYZING LLM RESPONSE STRUCTURE:")
        print("="*60)
        
        print(f"Response type: {type(response)}")
        print(f"Top-level keys: {list(response.keys()) if isinstance(response, dict) else 'Not a dict'}")
        
        # Check for available_fields
        if 'available_fields' in response:
            print(f"✅ Found available_fields: {len(response['available_fields'])} fields")
            print(f"   Fields: {response['available_fields']}")
        else:
            print("❌ NO available_fields found at top level")
        
        # Check for mappings
        if 'mappings' in response:
            print(f"✅ Found mappings: {len(response['mappings'])} mappings")
            for mapping in response['mappings']:
                db_field = mapping.get('db_field', 'Unknown')
                source_field = mapping.get('source_field', 'Unknown')
                print(f"   {db_field} -> {source_field}")
        else:
            print("❌ NO mappings found at top level")
            
        print(f"\n📄 Full response:")
        print(json.dumps(response, indent=2))
        
    except Exception as e:
        print(f"❌ Error calling LLM service: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import asyncio
    asyncio.run(debug_llm_response())