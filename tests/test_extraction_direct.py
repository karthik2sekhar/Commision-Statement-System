#!/usr/bin/env python3
"""
Direct test of extraction service logic without HTTP requests.
This tests the extraction logic directly without interfering with the server.
"""

import sys
import os
import json

# Add the backend directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

# Import the extraction service
from services.extraction_service import ExtractionService

def test_extraction_logic():
    """Test the extraction service logic directly."""
    
    print("🔍 Testing Extraction Service Logic")
    print("=" * 50)
    
    # Load the static JSON file
    static_file_path = os.path.join(os.path.dirname(__file__), "backend", "docs", "HNE_comm_system_response_20251010_155447.json")
    
    if not os.path.exists(static_file_path):
        print(f"❌ Static file not found: {static_file_path}")
        return
    
    with open(static_file_path, 'r', encoding='utf-8') as file:
        landingai_response = json.load(file)
    
    print(f"✅ Loaded static JSON file with {len(landingai_response.get('chunks', []))} chunks")
    
    # Create test mappings
    test_mappings = {
        "mappings": [
            {
                "db_field": "policy_number",
                "source_field": "Member ID",
                "extraction_path": "markdown_table",
                "extraction_method": "direct"
            },
            {
                "db_field": "commission_amount", 
                "source_field": "Payout Amt",
                "extraction_path": "markdown_table",
                "extraction_method": "currency"
            },
            {
                "db_field": "statement_date",
                "source_field": "Effective Date", 
                "extraction_path": "markdown_table",
                "extraction_method": "date_parse"
            }
        ]
    }
    
    print(f"📋 Testing {len(test_mappings['mappings'])} field mappings...")
    
    # Test extraction
    extraction_service = ExtractionService()
    
    try:
        result = extraction_service.extract_values(landingai_response, test_mappings)
        
        print("\n📊 Extraction Results:")
        print(json.dumps(result, indent=2))
        
        # Analyze results
        extracted_values = result.get("extracted_values", {})
        successful_extractions = sum(1 for v in extracted_values.values() if v and v != "Not found")
        total_fields = len(extracted_values)
        
        print(f"\n📈 Summary:")
        print(f"   Total fields: {total_fields}")
        print(f"   Successful: {successful_extractions}")
        print(f"   Failed: {total_fields - successful_extractions}")
        
        if successful_extractions > 0:
            print("✅ Some fields extracted successfully!")
        else:
            print("❌ No fields extracted successfully")
            
    except Exception as e:
        print(f"❌ Error during extraction: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_extraction_logic()