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
    
    def extract_values(self, landingai_response: Dict[str, Any], mappings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract values from Landing AI response using the configured mappings.
        Now extracts all rows instead of just the first match.
        """
        try:
            # Extract all rows from commission table
            extracted_rows = self._extract_all_commission_rows(landingai_response, mappings.get("mappings", []))
            
            # For backward compatibility, also provide single extracted_values (first row)
            extracted_data = {}
            if extracted_rows:
                extracted_data = extracted_rows[0]
            else:
                # Fallback to old single-value extraction
                for field_mapping in mappings.get("mappings", []):
                    db_field = field_mapping["db_field"]
                    extracted_data[db_field] = "Not found"
            
            # Validate first row (for compatibility)
            validation_result = self._validate_extracted_data(extracted_data)
            
            return {
                "extracted_values": extracted_data,  # First row (backward compatibility)
                "extracted_rows": extracted_rows,    # All rows (new feature)
                "total_rows": len(extracted_rows),
                "validation": validation_result,
                "extraction_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            raise Exception(f"Error during value extraction: {str(e)}")
    
    def _extract_single_value(self, landingai_response: Dict[str, Any], field_mapping: Dict[str, Any]) -> Any:
        """
        Extract a single value using the field mapping configuration.
        """
        extraction_path = field_mapping["extraction_path"]
        extraction_method = field_mapping.get("extraction_method", "direct")
        source_field = field_mapping.get("source_field", "")
        
        # For markdown table format, search in table chunks directly
        if source_field and 'chunks' in landingai_response:
            data = self._extract_from_markdown_tables(landingai_response, source_field)
            if data is not None:
                # Apply extraction method to the found data
                if extraction_method == "regex":
                    return self._extract_with_regex(data, field_mapping)
                elif extraction_method == "date_parse":
                    return self._extract_date(data, field_mapping)
                elif extraction_method == "currency":
                    return self._extract_currency(data)
                else:
                    return self._clean_text_value(str(data))
        
        # Fallback to original path navigation
        data = self._navigate_json_path(landingai_response, extraction_path)
        
        if data is None:
            return "Not found"
        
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
    
    def _extract_from_markdown_tables(self, landingai_response: Dict[str, Any], source_field: str) -> str:
        """
        Extract data from markdown format tables by searching for the source field.
        Focus on the commission data table (Table 1) which contains the actual transaction data.
        """
        try:
            chunks = landingai_response.get('chunks', [])
            table_chunks = [chunk for chunk in chunks if chunk.get('type') == 'table']
            
            # Focus on commission data table (Table 1) first since it has the transaction data
            if len(table_chunks) > 1:
                commission_table = table_chunks[1]  # Table 1 has commission data
                result = self._extract_from_commission_table(commission_table, source_field)
                if result:
                    return result
            
            # Fallback to general table search
            for i, chunk in enumerate(table_chunks):
                result = self._extract_from_single_table(chunk, source_field, i)
                if result:
                    return result
            
            return None
            
        except Exception as e:
            print(f"Error extracting from markdown tables: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def _extract_all_commission_rows(self, landingai_response: Dict[str, Any], mappings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extract all commission rows from the commission data table.
        """
        try:
            chunks = landingai_response.get('chunks', [])
            table_chunks = [chunk for chunk in chunks if chunk.get('type') == 'table']
            
            if len(table_chunks) < 2:
                return []
            
            commission_table = table_chunks[1]  # Table 1 has commission data
            markdown = commission_table.get('markdown', '')
            if not markdown:
                return []
            
            # Parse HTML table rows using regex
            import re
            tr_pattern = r'<tr>(.*?)</tr>'
            tr_matches = re.findall(tr_pattern, markdown, re.DOTALL)
            
            if len(tr_matches) < 2:  # Need at least header + 1 data row
                return []
            
            extracted_rows = []
            
            # Skip header row (index 0), process data rows (index 1+)
            for i, tr_content in enumerate(tr_matches[1:], 1):
                cells = self._extract_table_cells(tr_content)
                
                if len(cells) < 13:  # Need at least 13 columns for full data
                    continue
                
                # Skip summary/total rows - check multiple cells for total indicators
                row_text = ' '.join(cells).lower()
                if any(keyword in row_text for keyword in ['sub total', 'subtotal', 'grand total', 'total :', 'incentive id']):
                    continue
                
                # Skip empty rows
                if not any(cell.strip() for cell in cells):
                    continue
                
                # Skip rows that don't have valid member ID (main data indicator)
                member_id = cells[2].strip() if len(cells) > 2 else ''
                if not re.match(r'^\d{10,}$', member_id):
                    continue
                
                # Extract row data
                row_data = self._extract_row_data(cells, mappings)
                if row_data and self._is_valid_row_data(row_data):
                    extracted_rows.append(row_data)
            
            return extracted_rows
            
        except Exception as e:
            print(f"Error extracting all commission rows: {str(e)}")
            import traceback
            traceback.print_exc()
            return []

    def _extract_row_data(self, cells: List[str], mappings: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Extract data from a single table row based on field mappings.
        """
        try:
            row_data = {}
            
            for field_mapping in mappings:
                db_field = field_mapping["db_field"]
                source_field = field_mapping.get("source_field", "")
                extraction_method = field_mapping.get("extraction_method", "direct")
                
                # Extract based on known column positions
                value = None
                if source_field.lower() in ['member id', 'policy number', 'member', 'policy']:
                    value = cells[2].strip() if len(cells) > 2 else ""  # Column 2
                elif source_field.lower() in ['payout', 'payout amt', 'amount', 'commission', 'commission_amount']:
                    value = cells[12].strip() if len(cells) > 12 else ""  # Column 12
                elif source_field.lower() in ['effective', 'effective date', 'date', 'statement_date']:
                    value = cells[3].strip() if len(cells) > 3 else ""  # Column 3
                
                # Apply extraction method
                if value and extraction_method == "currency":
                    value = self._extract_currency(value)
                elif value and extraction_method == "date_parse":
                    value = self._extract_date(value, field_mapping)
                elif value:
                    value = self._clean_text_value(value)
                
                row_data[db_field] = value if value else "Not found"
            
            return row_data
            
        except Exception as e:
            print(f"Error extracting row data: {str(e)}")
            return {}

    def _is_valid_row_data(self, row_data: Dict[str, Any]) -> bool:
        """
        Check if extracted row data is valid (has at least one meaningful field).
        """
        return any(
            value and value != "Not found" and str(value).strip()
            for value in row_data.values()
        )

    def _extract_from_commission_table(self, table_chunk: Dict[str, Any], source_field: str) -> str:
        """
        Extract data specifically from the commission data table.
        """
        try:
            markdown = table_chunk.get('markdown', '')
            if not markdown:
                return None
            
            # Parse HTML table rows
            import re
            tr_pattern = r'<tr>(.*?)</tr>'
            tr_matches = re.findall(tr_pattern, markdown, re.DOTALL)
            
            if len(tr_matches) < 2:  # Need at least header + 1 data row
                return None
            
            print(f"Processing commission table with {len(tr_matches)} rows")
            
            # Skip header row (index 0), process data rows (index 1+)
            for i, tr_content in enumerate(tr_matches[1:], 1):
                cells = self._extract_table_cells(tr_content)
                
                if len(cells) < 13:  # Need at least 13 columns for full data
                    continue
                
                # Extract based on known column positions in commission table
                if source_field.lower() in ['member id', 'policy number', 'member', 'policy']:
                    member_id = cells[2].strip()  # Column 2
                    if re.match(r'^\d{10,}$', member_id):
                        return member_id
                
                elif source_field.lower() in ['payout', 'payout amt', 'amount', 'commission', 'commission_amount']:
                    amount = cells[12].strip()  # Column 12 (last column)
                    if re.match(r'^\d+\.\d{2}$', amount):
                        return amount
                
                elif source_field.lower() in ['effective', 'effective date', 'date', 'statement_date']:
                    date = cells[3].strip()  # Column 3
                    if re.match(r'^\d{1,2}/\d{1,2}/\d{4}$', date):
                        return date
            
            return None
            
        except Exception as e:
            print(f"Error extracting from commission table: {str(e)}")
            return None
    
    def _extract_from_single_table(self, table_chunk: Dict[str, Any], source_field: str, table_index: int) -> str:
        """
        Extract data from a single table using pattern matching.
        """
        try:
            markdown = table_chunk.get('markdown', '')
            if not markdown:
                return None
            
            # Parse HTML table rows
            import re
            tr_pattern = r'<tr>(.*?)</tr>'
            tr_matches = re.findall(tr_pattern, markdown, re.DOTALL)
            
            if not tr_matches:
                return None
            
            # Look for patterns in all cells
            for tr_content in tr_matches:
                cells = self._extract_table_cells(tr_content)
                
                for cell in cells:
                    cell = cell.strip()
                    
                    # Pattern-based extraction
                    if source_field.lower() in ['member id', 'policy number'] and re.match(r'^\d{10,}$', cell):
                        return cell
                    
                    elif source_field.lower() in ['payout', 'amount', 'commission'] and re.match(r'^\d+\.\d{2}$', cell):
                        return cell
                    
                    elif source_field.lower() in ['date', 'effective'] and re.match(r'^\d{1,2}/\d{1,2}/\d{4}$', cell):
                        return cell
            
            return None
            
        except Exception as e:
            print(f"Error extracting from table {table_index}: {str(e)}")
            return None
    
    def _extract_table_cells(self, html_line: str) -> List[str]:
        """
        Extract cell contents from HTML table row.
        """
        import re
        
        # Find all <td...>content</td> patterns
        pattern = r'<td[^>]*>([^<]*)</td>'
        matches = re.findall(pattern, html_line)
        
        # Clean up the cell contents
        return [cell.strip() for cell in matches]
    
    def _find_field_index(self, header_row: List[str], field_name: str) -> int:
        """
        Find the index of a field in the header row.
        """
        field_lower = field_name.lower()
        
        for i, header in enumerate(header_row):
            header_lower = header.lower().strip()
            
            # Exact match
            if header_lower == field_lower:
                return i
            
            # Partial match (for compound fields like "Member ID")
            if field_lower in header_lower or header_lower in field_lower:
                return i
        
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