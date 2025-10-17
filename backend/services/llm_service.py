import openai
import json
import os
from typing import Dict, Any, List
from dotenv import load_dotenv

load_dotenv()

class LLMService:
    """
    Service for interacting with OpenAI API to suggest field mappings.
    """
    
    def __init__(self):
        self.client = openai.OpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
        self.model = "gpt-4o-mini"
    
    async def suggest_mappings(self, landingai_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use LLM to suggest field mappings from Landing AI JSON to database fields.
        """
        try:
            # Prepare the prompt
            prompt = self._build_mapping_prompt(landingai_response)
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at analyzing commission statement documents and mapping fields to database schema. Always respond with valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=1500
            )
            
            # Parse the response
            content = response.choices[0].message.content
            print(f"DEBUG: Raw LLM response:\n{content[:500]}...")
            
            try:
                # Clean the content first
                content = content.strip()
                
                # Try direct parsing first
                mappings = json.loads(content)
                
                # Ensure available_fields is always present
                if 'available_fields' not in mappings:
                    available_fields = self._extract_all_fields(landingai_response)
                    mappings['available_fields'] = available_fields
                    print(f"DEBUG: Added missing available_fields: {available_fields[:5]}...")
                
                print(f"DEBUG: Final available_fields in response: {mappings.get('available_fields', 'NONE')}")
                
                return mappings
            except json.JSONDecodeError as e:
                print(f"DEBUG: JSON parsing failed: {e}")
                # Fallback: extract JSON from response if it's wrapped in other text
                import re
                
                # Look for JSON block between ```json and ``` or just { }
                json_patterns = [
                    r'```json\s*(\{.*?\})\s*```',
                    r'```\s*(\{.*?\})\s*```', 
                    r'(\{.*\})',
                ]
                
                for pattern in json_patterns:
                    json_match = re.search(pattern, content, re.DOTALL)
                    if json_match:
                        try:
                            json_str = json_match.group(1).strip()
                            print(f"DEBUG: Extracted JSON: {json_str[:200]}...")
                            parsed_response = json.loads(json_str)
                            
                            # Ensure available_fields is always present
                            if 'available_fields' not in parsed_response:
                                available_fields = self._extract_all_fields(landingai_response)
                                parsed_response['available_fields'] = available_fields
                                print(f"DEBUG: Added missing available_fields: {available_fields[:5]}...")
                            
                            print(f"DEBUG: Final available_fields in parsed response: {parsed_response.get('available_fields', 'NONE')}")
                            
                            return parsed_response
                        except json.JSONDecodeError:
                            continue
                
                raise Exception("Could not parse LLM response as JSON")
            
        except Exception as e:
            print(f"LLM API error: {str(e)}, falling back to mock response")
            return self._get_mock_mappings()
    
    def _build_mapping_prompt(self, landingai_response: Dict[str, Any]) -> str:
        """
        Build the LLM prompt for field mapping suggestions.
        """
        # Extract available fields for context
        available_fields = self._extract_all_fields(landingai_response)
        
        prompt = f"""You are an expert at analyzing insurance commission statements and mapping fields to database schemas. Commission statements typically contain BOTH summary-level totals AND individual transaction rows. Your task is to identify the correct fields for INDIVIDUAL transaction-level data extraction.

LEARN FROM THESE EXAMPLES:

Example 1 - Carrier A:
Available fields: ["Member ID", "Payout Amt", "Effective Date"]
Correct mapping:
{{
  "mappings": [
    {{"db_field": "policy_number", "source_field": "Member ID", "confidence": "high"}},
    {{"db_field": "commission_amount", "source_field": "Payout Amt", "confidence": "high"}},
    {{"db_field": "statement_date", "source_field": "Effective Date", "confidence": "high"}}
  ]
}}

Example 2 - Carrier B:
Available fields: ["Policy No.", "Commission Paid", "Statement Period", "Total Premium"]
Correct mapping:
{{
  "mappings": [
    {{"db_field": "policy_number", "source_field": "Policy No.", "confidence": "high"}},
    {{"db_field": "commission_amount", "source_field": "Commission Paid", "confidence": "high"}},
    {{"db_field": "statement_date", "source_field": "Statement Period", "confidence": "high"}}
  ]
}}

Example 3 - Carrier C:
Available fields: ["Contract Number", "Agent Earnings", "Period End", "Broker Name"]
Correct mapping:
{{
  "mappings": [
    {{"db_field": "policy_number", "source_field": "Contract Number", "confidence": "high"}},
    {{"db_field": "commission_amount", "source_field": "Agent Earnings", "confidence": "high"}},
    {{"db_field": "statement_date", "source_field": "Period End", "confidence": "high"}}
  ]
}}

Example 4 - Carrier D:
Available fields: ["Account ID", "Net Payout", "Commission Date", "Gross Premium"]
Correct mapping:
{{
  "mappings": [
    {{"db_field": "policy_number", "source_field": "Account ID", "confidence": "high"}},
    {{"db_field": "commission_amount", "source_field": "Net Payout", "confidence": "high"}},
    {{"db_field": "statement_date", "source_field": "Commission Date", "confidence": "high"}}
  ]
}}

CRITICAL STRUCTURAL UNDERSTANDING:

Commission statements contain two types of data:
1. SUMMARY DATA (chunks): Aggregate totals like "Net Payout Amt: 1,199.84", "Gross Payout Amt", etc.
2. TRANSACTION DATA (tables): Individual rows with policy-level details

**ALWAYS prefer transaction-level table data over summary chunks for the following fields:**
- policy_number: Must come from individual transaction rows, NOT summary sections
- commission_amount: Must be the per-policy payout amount from transaction rows, NOT total amounts
- statement_date: Should be the effective/transaction date from individual rows when available

MULTI-ROW TABLE HEADERS:

Some commission statements have tables with MULTIPLE header rows where field labels are split across rows or have both full names and abbreviations.

When analyzing tables with multiple header rows:
1. Identify ALL header rows (they typically appear before data rows and contain field labels)
2. For each target database field, search across ALL header rows
3. Prefer MORE SPECIFIC/COMPLETE field names over abbreviated ones:
   - Prefer full descriptive names (e.g., "Member ID", "Policy Number") over single-word abbreviations (e.g., "ID", "No")
   - Prefer complete phrases (e.g., "Payout Amount", "Commission Amt") over generic terms (e.g., "Amt", "Total")
   - Prefer specific date labels (e.g., "Effective Date", "Statement Date") over generic "Date"
4. If a field appears in multiple header rows for the same column, choose the MORE DESCRIPTIVE label
5. Ensure all selected fields come from the SAME column across header rows (check column alignment)
6. For policy_number specifically: Prefer individual policy/member/account identifiers over contract or organizational IDs

NOW ANALYZE THIS NEW DOCUMENT:

Target database fields with SEMANTIC and STRUCTURAL descriptions:

- policy_number: A unique identifier for EACH INDIVIDUAL insurance policy/member/contract found in TRANSACTION ROWS. Look in table data for fields like: "Member ID", "Policy No", "Policy Number", "Account ID", "Certificate Number", "Insured ID", etc. Prefer fields that identify the INSURED INDIVIDUAL over organizational contract IDs. This should identify INDIVIDUAL policies, not summary-level identifiers.

- commission_amount: The commission/payout amount for EACH INDIVIDUAL policy found in TRANSACTION ROWS. Look in table data for fields like: "Payout Amount", "Payout Amt", "Payout", "Commission", "Commission Amount", "Commission Amt", "Amount", "Earned Amount", etc. This should be the PER-POLICY amount, NOT summary totals like "Net Payout Amt", "Grand Total", "Sub Total", or "Total" which appear in chunks or summary rows. Prefer descriptive payout/commission labels over generic "Amt" or "Amount" when available.

- statement_date: The effective date or transaction date for EACH INDIVIDUAL policy found in TRANSACTION ROWS. Look in table data for fields like: "Effective Date", "Effective", "Statement Date", "Transaction Date", "Period Date", "Period End", "As Of Date", etc. Prefer specific date descriptors over generic "Date" when available.

IMPORTANT PRIORITIZATION:
1. First, look for tables in the JSON (identified by type: "table")
2. Examine ALL table header rows (not just the first one) for field names
3. Choose the most descriptive field name for each target database field
4. Only use chunks if NO suitable table data exists
5. For extraction_path, specify table structure like: "tables[table_id].rows[N].cells[column_index].text" where N represents data row indices (not header rows)

EDGE CASE GUIDANCE:
- Ignore summary rows containing "Sub Total", "Grand Total", "Total", etc.
- Ignore aggregate fields like "Net Payout Amt", "Gross Payout Amt" in chunks unless no table data exists
- If a table has multiple header rows, identify the correct header row containing the most descriptive field names
- Mark confidence as "medium" if field location is ambiguous or multiple candidates exist
- Mark confidence as "low" if making an educated guess between unclear options
- Include in reasoning whether you selected from table rows or chunks and why, and which header row you selected from if multiple exist

CRITICAL: Return ONLY valid JSON with this exact structure (no additional text, explanations, or markdown formatting):
{{
  "mappings": [
    {{
      "db_field": "policy_number",
      "source_field": "<exact field name from table header - prefer most descriptive option>",
      "extraction_path": "tables[table_id].rows[N].cells[column_index].text",
      "extraction_method": "direct",
      "extraction_pattern": null,
      "confidence": "high/medium/low",
      "reasoning": "Selected from table [table_id], header row [X], column [Y] because it contains individual member/policy identifiers. Chose this over [alternative] because it is more descriptive/specific."
    }},
    {{
      "db_field": "commission_amount", 
      "source_field": "<exact field name from table header - prefer most descriptive option>",
      "extraction_path": "tables[table_id].rows[N].cells[column_index].text",
      "extraction_method": "regex or direct", 
      "extraction_pattern": "\\\\$?([\\\\d,]+\\\\.?\\\\d*)",
      "confidence": "high/medium/low",
      "reasoning": "Selected from table [table_id], header row [X], column [Y] for individual row payout amounts. Chose this over [alternative] because it specifically indicates commission/payout rather than generic amount."
    }},
    {{
      "db_field": "statement_date",
      "source_field": "<exact field name from table header - prefer most descriptive option>", 
      "extraction_path": "tables[table_id].rows[N].cells[column_index].text",
      "extraction_method": "date_parse",
      "date_format": "%m/%d/%Y or detected format",
      "confidence": "high/medium/low",
      "reasoning": "Selected from table [table_id], header row [X], column [Y] for transaction-level effective dates. Chose this over [alternative] because it specifically indicates effective/statement date."
    }}
  ],
  "available_fields": {json.dumps(available_fields)},
  "document_analysis": "Document contains [X] tables and [Y] chunks. Transaction data found in table [table_id] with [number] header rows. Summary data includes [list summary fields]. Selected transaction-level data because [reason]. Chose fields from header row [X] because [reason]."
}}

JSON Document to analyze:
{json.dumps(landingai_response, indent=2)[:8000]}...
"""
        return prompt
    
    def _extract_all_fields(self, landingai_response: Dict[str, Any]) -> List[str]:
        """
        Extract all potential field names from the Landing AI response.
        """
        fields = set()
        
        print(f"DEBUG: Extracting fields from response with {len(landingai_response.get('chunks', []))} chunks and {len(landingai_response.get('tables', []))} tables")
        
        try:
            # From chunks (text content)
            for chunk in landingai_response.get("chunks", []):
                content = chunk.get("markdown", "")
                
                # Look for field patterns like "Field Name:", "Field Name |", etc.
                import re
                patterns = [
                    r'([A-Za-z][A-Za-z\s\-\_\.]+)[:|\s]+',
                    r'<td[^>]*>([^<]+)</td>',  # Table cells
                    r'\*\*([^*]+)\*\*',  # Bold text
                    r'([A-Z][A-Za-z\s]+)\s*\|',  # Pipe separated
                ]
                
                for pattern in patterns:
                    matches = re.findall(pattern, content)
                    for match in matches:
                        clean_field = match.strip()
                        if 3 <= len(clean_field) <= 50 and clean_field.replace(' ', '').isalpha():
                            fields.add(clean_field)
            
            # From tables (structured data)
            for table in landingai_response.get("tables", []):
                if "rows" in table and len(table["rows"]) > 0:
                    # Check all rows for potential headers
                    for row in table["rows"][:3]:  # Check first 3 rows
                        for cell in row.get("cells", []):
                            cell_text = cell.get("text", "").strip()
                            if cell_text and 3 <= len(cell_text) <= 50:
                                fields.add(cell_text)
            
        except Exception as e:
            print(f"Error extracting fields: {str(e)}")
        
        extracted_fields = sorted(list(fields))
        print(f"DEBUG: Extracted {len(extracted_fields)} fields: {extracted_fields[:10]}")
        return extracted_fields
    
    def _find_closest_field_match(self, suggested_field: str, available_fields: List[str]) -> str:
        """Find the closest matching field name from available fields."""
        suggested_lower = suggested_field.lower()
        
        # Exact match first
        for field in available_fields:
            if field.lower() == suggested_lower:
                return field
        
        # Partial matches based on keywords
        mappings = {
            'member id': ['contract id', 'member', 'id'],
            'payout': ['payout', 'gross payout', 'amt'],
            'effective date': ['effective', 'date'],
            'commission amount': ['payout', 'amt', 'gross'],
            'policy number': ['contract id', 'member', 'id']
        }
        
        if suggested_lower in mappings:
            keywords = mappings[suggested_lower]
            for field in available_fields:
                field_lower = field.lower()
                if any(keyword in field_lower for keyword in keywords):
                    return field
        
        # Fuzzy matching - look for partial word matches
        suggested_words = suggested_lower.split()
        best_match = None
        best_score = 0
        
        for field in available_fields:
            field_words = field.lower().split()
            score = sum(1 for word in suggested_words if any(word in field_word for field_word in field_words))
            if score > best_score:
                best_score = score
                best_match = field
        
        return best_match if best_score > 0 else None
    
    async def validate_mapping(self, mapping: Dict[str, Any], landingai_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that a proposed mapping can actually extract meaningful data.
        """
        try:
            validation_results = {}
            
            for field_mapping in mapping.get("mappings", []):
                db_field = field_mapping["db_field"]
                extraction_path = field_mapping["extraction_path"]
                
                # Test extraction
                try:
                    extracted_value = self._test_extraction(landingai_response, field_mapping)
                    validation_results[db_field] = {
                        "status": "success",
                        "extracted_value": extracted_value,
                        "valid": bool(extracted_value and str(extracted_value).strip())
                    }
                except Exception as e:
                    validation_results[db_field] = {
                        "status": "error",
                        "error": str(e),
                        "valid": False
                    }
            
            return validation_results
            
        except Exception as e:
            raise Exception(f"Error validating mapping: {str(e)}")
    
    def _test_extraction(self, landingai_response: Dict[str, Any], field_mapping: Dict[str, Any]) -> str:
        """
        Test extracting a value using the provided mapping configuration.
        """
        extraction_path = field_mapping["extraction_path"]
        extraction_method = field_mapping.get("extraction_method", "direct")
        
        # Navigate to the data using the path
        data = landingai_response
        path_parts = extraction_path.replace("[", ".").replace("]", "").split(".")
        
        for part in path_parts:
            if part.isdigit():
                data = data[int(part)]
            elif part:
                data = data[part]
        
        # Apply extraction method
        if extraction_method == "regex" and "extraction_pattern" in field_mapping:
            import re
            match = re.search(field_mapping["extraction_pattern"], str(data))
            return match.group(1) if match else ""
        elif extraction_method == "date_parse":
            # Return raw value for date parsing later
            return str(data)
        else:
            # Direct extraction
            return str(data)
    
    def _get_mock_mappings(self) -> Dict[str, Any]:
        """
        Return mock LLM mapping suggestions for testing purposes.
        """
        return {
            "mappings": [
                {
                    "db_field": "policy_number",
                    "source_field": "Member ID",
                    "extraction_path": "chunks[5].markdown", 
                    "extraction_method": "regex",
                    "extraction_pattern": r"Member ID.*?(\w+)",
                    "confidence": "high"
                },
                {
                    "db_field": "commission_amount",
                    "source_field": "Payout Amt",
                    "extraction_path": "chunks[3].markdown",
                    "extraction_method": "regex",
                    "extraction_pattern": r"\$?([\d,]+\.?\d*)",
                    "confidence": "high"
                },
                {
                    "db_field": "statement_date",
                    "source_field": "Effective Date",
                    "extraction_path": "chunks[1].markdown",
                    "extraction_method": "date_parse",
                    "date_format": "%m/%d/%Y",
                    "confidence": "high"
                }
            ],
            "available_fields": ["Member ID", "Payout Amt", "Effective Date", "Payee Name"],
            "carrier": "Health New England",
            "document_type": "commission_statement",
            "confidence_score": 0.87
        }