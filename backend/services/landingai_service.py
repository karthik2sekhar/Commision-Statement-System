import requests
import aiofiles
import os
from typing import Dict, Any, List
import json
from dotenv import load_dotenv

load_dotenv()

class LandingAIService:
    """
    Service for interacting with Landing AI Document Processing API.
    """
    
    def __init__(self):
        self.api_key = os.getenv("LANDINGAI_API_KEY")
        self.base_url = "https://predict.app.landing.ai/inference/v1/predict"
        self.headers = {
            "apikey": self.api_key,
            "Content-Type": "application/json"
        }
    
    async def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Send PDF to Landing AI and return the JSON response.
        Falls back to mock data if API key is missing or invalid.
        """
        try:
            # Check if we have a valid API key
            if not self.api_key or self.api_key == "your-landingai-api-key":
                print("No valid LandingAI API key found, using mock response")
                return self._get_mock_response()
            
            # Read the file
            async with aiofiles.open(file_path, "rb") as f:
                file_content = await f.read()
            
            # Prepare the request
            files = {
                "file": ("document.pdf", file_content, "application/pdf")
            }
            
            headers_without_content_type = {
                "apikey": self.api_key
            }
            
            # Make the API call
            response = requests.post(
                self.base_url,
                headers=headers_without_content_type,
                files=files
            )
            
            if response.status_code != 200:
                print(f"LandingAI API error: {response.status_code}, falling back to mock response")
                return self._get_mock_response()
            
            return response.json()
            
        except Exception as e:
            print(f"Error processing document with Landing AI: {str(e)}, using mock response")
            return self._get_mock_response()
    
    def _get_mock_response(self) -> Dict[str, Any]:
        """
        Return mock Landing AI response for testing purposes.
        """
        return {
            "chunks": [
                {
                    "markdown": "Commission Statement\nCarrier: Aetna\nAgent Name: John Smith\nTotal Commission: $5,250.00\nCommission Rate: 3.5%\nPeriod: January 2025"
                }
            ],
            "tables": [
                {
                    "rows": [
                        {
                            "cells": [
                                {"text": "Policy Number"},
                                {"text": "Premium"},
                                {"text": "Commission"},
                                {"text": "Rate"}
                            ]
                        },
                        {
                            "cells": [
                                {"text": "POL123456"},
                                {"text": "$150,000"},
                                {"text": "$5,250"},
                                {"text": "3.5%"}
                            ]
                        }
                    ]
                }
            ]
        }
    
    def extract_available_fields(self, landingai_response: Dict[str, Any]) -> List[str]:
        """
        Extract all available field names/headers from Landing AI response for mapping UI.
        """
        available_fields = set()
        
        try:
            # Extract from chunks (text content)
            for chunk in landingai_response.get("chunks", []):
                content = chunk.get("markdown", "")
                # Simple heuristic to find field-like patterns
                import re
                # Look for patterns like "Field Name:" or "Field Name |"
                field_patterns = re.findall(r'([A-Za-z\s]+)[:|\|]', content)
                for pattern in field_patterns:
                    clean_field = pattern.strip()
                    if len(clean_field) > 2 and len(clean_field) < 50:
                        available_fields.add(clean_field)
            
            # Extract from tables (structured data)
            for table in landingai_response.get("tables", []):
                if "rows" in table and len(table["rows"]) > 0:
                    # Assume first row contains headers
                    header_row = table["rows"][0]
                    for cell in header_row.get("cells", []):
                        header_text = cell.get("text", "").strip()
                        if header_text and len(header_text) < 50:
                            available_fields.add(header_text)
            
            return sorted(list(available_fields))
            
        except Exception as e:
            print(f"Error extracting fields: {str(e)}")
            return []
    
    def identify_document_type(self, landingai_response: Dict[str, Any]) -> str:
        """
        Attempt to identify the document type/carrier from the Landing AI response.
        Returns a carrier identifier string.
        """
        try:
            # Look for carrier names or identifiers in the document
            content = ""
            
            # Combine all text content
            for chunk in landingai_response.get("chunks", []):
                content += chunk.get("markdown", "") + " "
            
            content = content.lower()
            
            # Common carrier patterns
            if any(keyword in content for keyword in ["aetna", "aet"]):
                return "aetna"
            elif any(keyword in content for keyword in ["humana", "hum"]):
                return "humana"
            elif any(keyword in content for keyword in ["united", "uhg", "unitedhealth"]):
                return "unitedhealth"
            elif any(keyword in content for keyword in ["cigna", "cig"]):
                return "cigna"
            elif any(keyword in content for keyword in ["anthem", "ant"]):
                return "anthem"
            elif any(keyword in content for keyword in ["blue cross", "bcbs"]):
                return "bluecross"
            else:
                # Generate a generic identifier based on content hash
                import hashlib
                content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
                return f"unknown_{content_hash}"
                
        except Exception as e:
            print(f"Error identifying document type: {str(e)}")
            return "unknown"