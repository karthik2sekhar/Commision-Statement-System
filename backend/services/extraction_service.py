from typing import Dict, Any, List
import re
from datetime import datetime
import json

class ExtractionService:
    """
    Service for extracting values from Landing AI JSON using saved mappings.
    """
    
    def __init__(self):
        pass
    
    async def extract_values(self, landingai_response: Dict[str, Any], mappings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract values from Landing AI response using the configured mappings.
        """
        try:
            extracted_data = {}
            
            for field_mapping in mappings.get("mappings", []):
                db_field = field_mapping["db_field"]
                
                try:
                    value = await self._extract_single_value(landingai_response, field_mapping)
                    extracted_data[db_field] = value
                except Exception as e:
                    print(f"Error extracting {db_field}: {str(e)}")
                    extracted_data[db_field] = None
            
            # Validate required fields
            validation_result = self._validate_extracted_data(extracted_data)
            
            return {
                "extracted_values": extracted_data,
                "validation": validation_result,
                "extraction_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            raise Exception(f"Error during value extraction: {str(e)}")
    
    async def _extract_single_value(self, landingai_response: Dict[str, Any], field_mapping: Dict[str, Any]) -> Any:
        """
        Extract a single value using the field mapping configuration.
        """
        extraction_path = field_mapping["extraction_path"]
        extraction_method = field_mapping.get("extraction_method", "direct")
        
        # Navigate to the data location
        data = self._navigate_json_path(landingai_response, extraction_path)
        
        if data is None:
            return None
        
        # Apply extraction method
        if extraction_method == "regex":
            return self._extract_with_regex(data, field_mapping)
        elif extraction_method == "date_parse":
            return self._extract_date(data, field_mapping)
        elif extraction_method == "currency":
            return self._extract_currency(data)
        else:
            # Direct extraction
            return self._clean_text_value(str(data))
    
    def _navigate_json_path(self, data: Dict[str, Any], path: str) -> Any:
        """
        Navigate through JSON structure using a path like 'chunks[0].markdown' or 'tables[0].rows[1].cells[2].text'.
        """
        try:
            current = data
            
            # Parse the path
            # Convert array notation to dot notation: chunks[0] -> chunks.0
            path = path.replace("[", ".").replace("]", "")
            parts = [part for part in path.split(".") if part]
            
            for part in parts:
                if part.isdigit():
                    # Array index
                    current = current[int(part)]
                else:
                    # Object key
                    current = current[part]
            
            return current
            
        except (KeyError, IndexError, TypeError) as e:
            print(f"Error navigating path '{path}': {str(e)}")
            return None
    
    def _extract_with_regex(self, data: str, field_mapping: Dict[str, Any]) -> str:
        """
        Extract value using regular expression.
        """
        try:
            pattern = field_mapping.get("extraction_pattern", "")
            if not pattern:
                return self._clean_text_value(str(data))
            
            match = re.search(pattern, str(data), re.IGNORECASE)
            if match:
                # Return the first capture group or the whole match
                return match.group(1) if match.groups() else match.group(0)
            else:
                return None
                
        except Exception as e:
            print(f"Error in regex extraction: {str(e)}")
            return None
    
    def _extract_date(self, data: str, field_mapping: Dict[str, Any]) -> str:
        """
        Extract and parse date value.
        """
        try:
            date_str = self._clean_text_value(str(data))
            
            # Common date patterns to try
            date_patterns = [
                r'(\d{1,2}/\d{1,2}/\d{4})',  # MM/DD/YYYY or M/D/YYYY
                r'(\d{1,2}-\d{1,2}-\d{4})',  # MM-DD-YYYY
                r'(\d{4}-\d{1,2}-\d{1,2})',  # YYYY-MM-DD
                r'(\d{1,2}/\d{1,2}/\d{2})',  # MM/DD/YY
                r'([A-Za-z]+\s+\d{1,2},?\s+\d{4})',  # Month DD, YYYY
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, date_str)
                if match:
                    date_found = match.group(1)
                    # Try to parse and standardize the date
                    try:
                        from datetime import datetime as dt
                        
                        # Try different parsing formats
                        formats = ['%m/%d/%Y', '%m-%d-%Y', '%Y-%m-%d', '%m/%d/%y', '%B %d, %Y', '%b %d, %Y']
                        
                        for fmt in formats:
                            try:
                                parsed_date = dt.strptime(date_found, fmt)
                                return parsed_date.strftime('%Y-%m-%d')  # Standardize to ISO format
                            except ValueError:
                                continue
                        
                        # If no format worked, return the raw date
                        return date_found
                        
                    except Exception:
                        return date_found
            
            # If no date pattern found, return the original value
            return date_str
            
        except Exception as e:
            print(f"Error in date extraction: {str(e)}")
            return None
    
    def _extract_currency(self, data: str) -> float:
        """
        Extract currency value and convert to float.
        """
        try:
            text = str(data)
            
            # Remove currency symbols and clean up
            cleaned = re.sub(r'[$,\s]', '', text)
            
            # Find numeric pattern
            match = re.search(r'(\d+\.?\d*)', cleaned)
            if match:
                return float(match.group(1))
            else:
                return 0.0
                
        except Exception as e:
            print(f"Error in currency extraction: {str(e)}")
            return 0.0
    
    def _clean_text_value(self, text: str) -> str:
        """
        Clean and normalize text value.
        """
        if not text:
            return ""
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def _validate_extracted_data(self, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that extracted data meets requirements.
        """
        validation = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        # Check required fields
        required_fields = ["policy_number", "commission_amount", "statement_date"]
        
        for field in required_fields:
            value = extracted_data.get(field)
            
            if not value or (isinstance(value, str) and not value.strip()):
                validation["errors"].append(f"Missing required field: {field}")
                validation["is_valid"] = False
            else:
                # Field-specific validation
                if field == "commission_amount":
                    try:
                        amount = float(str(value).replace('$', '').replace(',', ''))
                        if amount <= 0:
                            validation["warnings"].append(f"Commission amount is zero or negative: {amount}")
                    except (ValueError, TypeError):
                        validation["errors"].append(f"Invalid commission amount format: {value}")
                        validation["is_valid"] = False
                
                elif field == "policy_number":
                    if len(str(value).strip()) < 3:
                        validation["warnings"].append(f"Policy number seems too short: {value}")
                
                elif field == "statement_date":
                    if not self._is_valid_date(value):
                        validation["errors"].append(f"Invalid date format: {value}")
                        validation["is_valid"] = False
        
        return validation
    
    def _is_valid_date(self, date_value: str) -> bool:
        """
        Check if date value is in a valid format.
        """
        if not date_value:
            return False
        
        try:
            from datetime import datetime as dt
            
            # Try common date formats
            formats = ['%Y-%m-%d', '%m/%d/%Y', '%m-%d-%Y', '%d/%m/%Y']
            
            for fmt in formats:
                try:
                    dt.strptime(str(date_value), fmt)
                    return True
                except ValueError:
                    continue
            
            return False
            
        except Exception:
            return False