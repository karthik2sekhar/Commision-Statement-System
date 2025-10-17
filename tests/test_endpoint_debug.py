#!/usr/bin/env python3
"""
Test the exact endpoint logic to debug available_fields issue.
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

async def test_endpoint_directly():
    """Test the exact logic in the suggest-mappings endpoint."""
    
    print("🔍 Loading static JSON file...")
    static_file_path = "docs/HNE_comm_system_response_20251010_155447.json"
    
    with open(static_file_path, 'r', encoding='utf-8') as file:
        landingai_response = json.load(file)
    
    print(f"✅ Loaded JSON with {len(landingai_response.get('chunks', []))} chunks")
    
    print("\n🔍 Calling LLM service...")
    llm_service = LLMService()
    
    try:
        suggested_mappings = await llm_service.suggest_mappings(landingai_response)
        
        print("\n" + "="*60)
        print("🔍 ENDPOINT RESPONSE STRUCTURE:")
        print("="*60)
        
        # Simulate the exact response structure the endpoint returns
        response = {
            "extraction_id": "test-extraction-id",
            "carrier_id": "test_carrier_hne", 
            "suggested_mappings": suggested_mappings,
            "status": "suggestions_generated_from_static_file"
        }
        
        print(f"Response keys: {list(response.keys())}")
        print(f"suggested_mappings keys: {list(response['suggested_mappings'].keys())}")
        
        # Check what frontend is looking for
        if 'available_fields' in response['suggested_mappings']:
            available_fields = response['suggested_mappings']['available_fields']
            print(f"✅ Found available_fields: {len(available_fields)} fields")
            print(f"   Fields: {available_fields}")
            
            # Simulate frontend logic
            frontend_fields = ['-- Select Field --'] + available_fields
            print(f"✅ Frontend dropdown would show: {len(frontend_fields)} options")
            print(f"   Options: {frontend_fields}")
        else:
            print("❌ NO available_fields found - this is the problem!")
            
        # Check mappings
        if 'mappings' in response['suggested_mappings']:
            mappings = response['suggested_mappings']['mappings']
            print(f"✅ Found mappings: {len(mappings)} mappings")
            for mapping in mappings:
                db_field = mapping.get('db_field', 'Unknown')
                source_field = mapping.get('source_field', 'Unknown')
                print(f"   {db_field} -> {source_field}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_endpoint_directly())