from sqlalchemy.orm import Session
from models.database import SessionLocal, get_db
from models.models import Extraction, CarrierMapping, CommissionStatement, AuditLog
from typing import Dict, Any, List, Optional
import json
from datetime import datetime

class MappingService:
    """
    Service for managing extraction records, carrier mappings, and commission data.
    """
    
    def __init__(self):
        self.db = SessionLocal()
    
    async def save_extraction(self, extraction: Extraction) -> str:
        """
        Save an extraction record to the database.
        """
        try:
            self.db.add(extraction)
            self.db.commit()
            self.db.refresh(extraction)
            return extraction.id
        except Exception as e:
            self.db.rollback()
            raise Exception(f"Error saving extraction: {str(e)}")
    
    async def get_extraction(self, extraction_id: str) -> Optional[Extraction]:
        """
        Retrieve an extraction record by ID.
        """
        try:
            return self.db.query(Extraction).filter(Extraction.id == extraction_id).first()
        except Exception as e:
            raise Exception(f"Error retrieving extraction: {str(e)}")
    
    async def identify_carrier(self, landingai_response: Dict[str, Any]) -> str:
        """
        Identify carrier from Landing AI response content.
        """
        try:
            # Combine all text content
            content = ""
            for chunk in landingai_response.get("chunks", []):
                content += chunk.get("markdown", "") + " "
            
            content = content.lower()
            
            # Carrier identification patterns
            carriers = {
                "aetna": ["aetna", "aet"],
                "humana": ["humana", "hum"],
                "unitedhealth": ["united", "uhg", "unitedhealth", "united healthcare"],
                "cigna": ["cigna", "cig"],
                "anthem": ["anthem", "ant"],
                "bluecross": ["blue cross", "bcbs", "blue shield"],
                "kaiser": ["kaiser", "kp"],
                "molina": ["molina"],
                "centene": ["centene", "wellcare"]
            }
            
            for carrier_id, keywords in carriers.items():
                if any(keyword in content for keyword in keywords):
                    return carrier_id
            
            # Generate unique identifier for unknown carriers
            import hashlib
            content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
            return f"unknown_{content_hash}"
            
        except Exception as e:
            print(f"Error identifying carrier: {str(e)}")
            return "unknown"
    
    async def get_carrier_mapping(self, carrier_id: str) -> Optional[CarrierMapping]:
        """
        Retrieve carrier mapping configuration.
        """
        try:
            return self.db.query(CarrierMapping).filter(
                CarrierMapping.carrier_id == carrier_id,
                CarrierMapping.is_active == True
            ).first()
        except Exception as e:
            raise Exception(f"Error retrieving carrier mapping: {str(e)}")
    
    async def save_carrier_mapping(self, carrier_mapping: CarrierMapping) -> int:
        """
        Save carrier mapping configuration.
        """
        try:
            # Check if mapping already exists for this carrier
            existing = self.db.query(CarrierMapping).filter(
                CarrierMapping.carrier_id == carrier_mapping.carrier_id
            ).first()
            
            if existing:
                # Update existing mapping
                existing.mappings = carrier_mapping.mappings
                existing.updated_at = datetime.utcnow()
                existing.is_active = True
                self.db.commit()
                
                # Log the update
                await self._log_action(
                    carrier_mapping.created_by,
                    "mapping_updated",
                    "carrier_mapping",
                    existing.carrier_id,
                    {"mappings": carrier_mapping.mappings}
                )
                
                return existing.id
            else:
                # Create new mapping
                self.db.add(carrier_mapping)
                self.db.commit()
                self.db.refresh(carrier_mapping)
                
                # Log the creation
                await self._log_action(
                    carrier_mapping.created_by,
                    "mapping_created",
                    "carrier_mapping",
                    carrier_mapping.carrier_id,
                    {"mappings": carrier_mapping.mappings}
                )
                
                return carrier_mapping.id
                
        except Exception as e:
            self.db.rollback()
            raise Exception(f"Error saving carrier mapping: {str(e)}")
    
    async def save_commission_statement(self, commission_statement: CommissionStatement) -> int:
        """
        Save commission statement data.
        """
        try:
            self.db.add(commission_statement)
            self.db.commit()
            self.db.refresh(commission_statement)
            
            # Log the data ingestion
            await self._log_action(
                commission_statement.created_by,
                "data_ingested",
                "commission_statement",
                str(commission_statement.id),
                {
                    "extraction_id": commission_statement.extraction_id,
                    "policy_number": commission_statement.policy_number,
                    "commission_amount": commission_statement.commission_amount
                }
            )
            
            return commission_statement.id
            
        except Exception as e:
            self.db.rollback()
            raise Exception(f"Error saving commission statement: {str(e)}")
    
    async def get_user_extractions(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Get all extractions for a user.
        """
        try:
            extractions = self.db.query(Extraction).filter(
                Extraction.user_id == user_id
            ).order_by(Extraction.created_at.desc()).all()
            
            result = []
            for extraction in extractions:
                # Get associated commission statements
                statements = self.db.query(CommissionStatement).filter(
                    CommissionStatement.extraction_id == extraction.id
                ).all()
                
                result.append({
                    "id": extraction.id,
                    "filename": extraction.filename,
                    "status": extraction.status,
                    "created_at": extraction.created_at.isoformat(),
                    "commission_statements_count": len(statements)
                })
            
            return result
            
        except Exception as e:
            raise Exception(f"Error retrieving user extractions: {str(e)}")
    
    async def get_all_carrier_mappings(self) -> List[Dict[str, Any]]:
        """
        Get all carrier mappings.
        """
        try:
            mappings = self.db.query(CarrierMapping).filter(
                CarrierMapping.is_active == True
            ).order_by(CarrierMapping.created_at.desc()).all()
            
            result = []
            for mapping in mappings:
                result.append({
                    "id": mapping.id,
                    "carrier_id": mapping.carrier_id,
                    "carrier_name": mapping.carrier_name,
                    "created_at": mapping.created_at.isoformat(),
                    "mappings_count": len(mapping.mappings.get("mappings", [])) if mapping.mappings else 0
                })
            
            return result
            
        except Exception as e:
            raise Exception(f"Error retrieving carrier mappings: {str(e)}")
    
    async def _log_action(self, user_id: str, action: str, entity_type: str, entity_id: str, details: Dict[str, Any]):
        """
        Log an action to the audit trail.
        """
        try:
            audit_log = AuditLog(
                user_id=user_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                details=details
            )
            self.db.add(audit_log)
            self.db.commit()
        except Exception as e:
            print(f"Warning: Could not log action: {str(e)}")
    
    def __del__(self):
        """
        Clean up database connection.
        """
        if hasattr(self, 'db'):
            self.db.close()