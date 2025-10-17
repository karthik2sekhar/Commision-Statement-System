#!/usr/bin/env python3
"""
Check raw date values in commission table.
"""

import sys
import json
import re
sys.path.append('backend')

# Load data and examine the actual table content
with open('backend/docs/HNE_comm_system_response_20251010_155447.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Find commission table (Table 1)
table_chunks = [chunk for chunk in data['chunks'] if chunk.get('type') == 'table']
commission_table = table_chunks[1]
markdown = commission_table.get('markdown', '')

# Parse table rows
tr_pattern = r'<tr>(.*?)</tr>'
tr_matches = re.findall(tr_pattern, markdown, re.DOTALL)

print('Raw date values in commission table:')
for i, tr_content in enumerate(tr_matches[1:4], 1):  # Check first 3 data rows
    # Extract cells
    pattern = r'<td[^>]*>([^<]*)</td>'
    cells = re.findall(pattern, tr_content)
    if len(cells) > 3:
        date_cell = cells[3]  # Column 3 should have the date
        print(f'Row {i} - Column 3 (Date): "{date_cell}"')
        
print('\nAll cells in first data row:')
if len(tr_matches) > 1:
    cells = re.findall(r'<td[^>]*>([^<]*)</td>', tr_matches[1])
    for j, cell in enumerate(cells):
        print(f'  Column {j}: "{cell}"')