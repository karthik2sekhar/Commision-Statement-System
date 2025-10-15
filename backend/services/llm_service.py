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
        self.model = "gpt-3.5-turbo"
    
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
            
            try:
                mappings = json.loads(content)
                return mappings
            except json.JSONDecodeError:
                # Fallback: extract JSON from response if it's wrapped in other text
                import re
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    raise Exception("Could not parse LLM response as JSON")
            
        except Exception as e:
            raise Exception(f"Error generating LLM suggestions: {str(e)}")
    
    def _build_mapping_prompt(self, landingai_response: Dict[str, Any]) -> str:
        """
        Build the LLM prompt for field mapping suggestions.
        """
        # Extract available fields for context
        available_fields = self._extract_all_fields(landingai_response)
        
        prompt = f"""
Given the following JSON document extracted from a commission statement, your task is to:

1. Analyze all available fields and data in the document
2. For each of the target database fields below, identify the most appropriate source field/location in the JSON
3. Provide confidence scores (high/medium/low) for each mapping
4. Include the exact path to extract the data (e.g., "chunks[0].markdown", "tables[0].rows[1].cells[2].text")

Target database fields that MUST be mapped:
- policy_number: The insurance policy number/ID
- commission_amount: The monetary commission amount 
- statement_date: The date of the commission statement

Available fields detected in document: {', '.join(available_fields[:20])}

Return the result as a JSON object with this exact structure:
{{
  "mappings": [
    {{
      "db_field": "policy_number",
      "source_field": "Policy No.",
      "extraction_path": "chunks[2].markdown",
      "extraction_method": "regex",
      "extraction_pattern": "Policy.*?(\\\\d+)",
      "confidence": "high"
    }},
    {{
      "db_field": "commission_amount", 
      "source_field": "Commission Amount",
      "extraction_path": "tables[0].rows[1].cells[3].text",
      "extraction_method": "direct",
      "confidence": "high"
    }},
    {{
      "db_field": "statement_date",
      "source_field": "Statement Date", 
      "extraction_path": "chunks[0].markdown",
      "extraction_method": "date_parse",
      "date_format": "%m/%d/%Y",
      "confidence": "medium"
    }}
  ],
  "available_fields": {json.dumps(available_fields[:20])},
  "document_analysis": "Brief description of document structure and key observations"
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
        
        return sorted(list(fields))
    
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
            return str(data).strip()