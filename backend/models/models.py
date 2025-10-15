from sqlalchemy import Column, String, Integer, Float, DateTime, Text, JSON, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

class Extraction(Base):
    """
    Stores information about each PDF extraction process.
    """
    __tablename__ = "extractions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    landingai_response = Column(JSON, nullable=False)  # Full Landing AI JSON response
    status = Column(String, default="processing")  # processing, processed, error
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    commission_statements = relationship("CommissionStatement", back_populates="extraction")

class CarrierMapping(Base):
    """
    Stores field mappings for each carrier/format combination.
    """
    __tablename__ = "carrier_mappings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    carrier_id = Column(String, unique=True, nullable=False)  # Auto-generated or user-defined carrier ID
    carrier_name = Column(String)  # Human-readable name
    mappings = Column(JSON, nullable=False)  # Mapping configuration
    created_by = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Example mappings JSON structure:
    # {
    #   "policy_number": {"field_path": "chunks.0.markdown", "extraction_method": "regex", "pattern": "Policy.*?(\\d+)"},
    #   "commission_amount": {"field_path": "tables.0.rows.1.cells.3", "extraction_method": "direct"},
    #   "statement_date": {"field_path": "chunks.5.markdown", "extraction_method": "date_parse", "format": "%m/%d/%Y"}
    # }

class CommissionStatement(Base):
    """
    Stores the final extracted commission statement data.
    """
    __tablename__ = "commission_statements"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    extraction_id = Column(String, ForeignKey("extractions.id"), nullable=False)
    
    # Required fields (as specified in requirements)
    policy_number = Column(String, nullable=False)
    commission_amount = Column(Float, nullable=False)
    statement_date = Column(DateTime, nullable=False)
    
    # Additional metadata
    carrier_id = Column(String)
    raw_data = Column(JSON)  # Store any additional extracted data
    validation_status = Column(String, default="pending")  # pending, validated, error
    created_by = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    extraction = relationship("Extraction", back_populates="commission_statements")

class User(Base):
    """
    Simple user model for authentication.
    """
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class AuditLog(Base):
    """
    Audit trail for all mapping confirmations and data operations.
    """
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, nullable=False)
    action = Column(String, nullable=False)  # mapping_created, mapping_updated, data_extracted, etc.
    entity_type = Column(String, nullable=False)  # extraction, mapping, commission_statement
    entity_id = Column(String, nullable=False)
    details = Column(JSON)  # Additional context data
    timestamp = Column(DateTime, default=datetime.utcnow)