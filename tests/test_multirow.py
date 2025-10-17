#!/usr/bin/env python3
"""
Test multi-row extraction functionality.
"""

import sys
import os
import json

sys.path.append('backend')
from services.extraction_service import ExtractionService

def test_multi_row_extraction():
    """Test the multi-row extraction logic."""
    
    # Load JSON
    with open('backend/docs/HNE_comm_system_response_20251010_155447.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    mappings = {
        'mappings': [
            {'db_field': 'policy_number', 'source_field': 'Member ID', 'extraction_path': 'markdown_table', 'extraction_method': 'direct'},
            {'db_field': 'commission_amount', 'source_field': 'commission', 'extraction_path': 'markdown_table', 'extraction_method': 'currency'},
            {'db_field': 'statement_date', 'source_field': 'date', 'extraction_path': 'markdown_table', 'extraction_method': 'date_parse'}
        ]
    }
    
    service = ExtractionService()
    result = service.extract_values(data, mappings)
    
    print(f"🎯 MULTI-ROW EXTRACTION TEST")
    print("=" * 50)
    print(f"Total rows extracted: {result['total_rows']}")
    print()
    
    if result.get('extracted_rows'):
        print("📋 All Rows:")
        for i, row in enumerate(result['extracted_rows'], 1):
            print(f"  Row {i}:")
            for field, value in row.items():
                print(f"    {field}: {value}")
        print()
    
    print("✅ First row (backward compatibility):")
    for field, value in result['extracted_values'].items():
        print(f"  {field}: {value}")
    
    print(f"\n🔍 Validation: {result['validation']['is_valid']}")

if __name__ == "__main__":
    test_multi_row_extraction()