from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uvicorn
import os
from typing import List, Dict, Any
import uuid
import json

from models.database import engine, Base
from models.models import *
from services.landingai_service import LandingAIService
from services.llm_service import LLMService
from services.mapping_service import MappingService
from services.extraction_service import ExtractionService
from utils.auth import verify_token
from utils.file_handler import validate_pdf, save_upload_file

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Commission Statement Extraction System", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Initialize services
landingai_service = LandingAIService()
llm_service = LLMService()
mapping_service = MappingService()
extraction_service = ExtractionService()

@app.get("/")
async def root():
    return {"message": "Commission Statement Extraction System API"}

@app.post("/upload-statement")
async def upload_statement(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Accept PDF upload, process with Landing AI, and return extraction ID.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Validate file
        if not validate_pdf(file):
            raise HTTPException(status_code=400, detail="Invalid PDF file")
        
        # Generate extraction ID
        extraction_id = str(uuid.uuid4())
        
        # Save uploaded file
        file_path = await save_upload_file(file, extraction_id)
        
        # Process with Landing AI
        landingai_response = await landingai_service.process_document(file_path)
        
        # Create extraction record
        extraction = Extraction(
            id=extraction_id,
            user_id=user_id,
            filename=file.filename,
            file_path=file_path,
            landingai_response=landingai_response,
            status="processed"
        )
        
        # Save to database (implementation needed in mapping_service)
        await mapping_service.save_extraction(extraction)
        
        return {
            "extraction_id": extraction_id,
            "filename": file.filename,
            "status": "processed",
            "message": "Document processed successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

@app.get("/suggest-mappings/{extraction_id}")
async def suggest_mappings(
    extraction_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Use LLM to suggest field mappings from Landing AI JSON.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Get extraction record
        extraction = await mapping_service.get_extraction(extraction_id)
        if not extraction:
            raise HTTPException(status_code=404, detail="Extraction not found")
        
        # Check if mapping already exists for this carrier
        carrier_id = await mapping_service.identify_carrier(extraction.landingai_response)
        existing_mapping = await mapping_service.get_carrier_mapping(carrier_id)
        
        if existing_mapping:
            return {
                "extraction_id": extraction_id,
                "carrier_id": carrier_id,
                "mappings": existing_mapping.mappings,
                "status": "existing_mapping_found"
            }
        
        # Generate LLM suggestions
        suggested_mappings = await llm_service.suggest_mappings(extraction.landingai_response)
        
        return {
            "extraction_id": extraction_id,
            "carrier_id": carrier_id,
            "suggested_mappings": suggested_mappings,
            "status": "suggestions_generated"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Suggestion error: {str(e)}")

@app.post("/confirm-mappings")
async def confirm_mappings(
    mapping_data: Dict[str, Any],
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Save confirmed field mappings to database.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Validate required fields
        required_fields = ["extraction_id", "carrier_id", "mappings"]
        for field in required_fields:
            if field not in mapping_data:
                raise HTTPException(status_code=400, detail=f"Missing field: {field}")
        
        # Create carrier mapping
        carrier_mapping = CarrierMapping(
            carrier_id=mapping_data["carrier_id"],
            mappings=mapping_data["mappings"],
            created_by=user_id
        )
        
        # Save mapping
        await mapping_service.save_carrier_mapping(carrier_mapping)
        
        return {
            "carrier_id": mapping_data["carrier_id"],
            "status": "mapping_saved",
            "message": "Field mappings confirmed and saved successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mapping save error: {str(e)}")

@app.get("/extract-data/{extraction_id}")
async def extract_data(
    extraction_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Extract structured data using saved mappings.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Get extraction record
        extraction = await mapping_service.get_extraction(extraction_id)
        if not extraction:
            raise HTTPException(status_code=404, detail="Extraction not found")
        
        # Identify carrier and get mapping
        carrier_id = await mapping_service.identify_carrier(extraction.landingai_response)
        carrier_mapping = await mapping_service.get_carrier_mapping(carrier_id)
        
        if not carrier_mapping:
            raise HTTPException(status_code=400, detail="No mapping found for this carrier")
        
        # Extract structured data
        extracted_data = await extraction_service.extract_values(
            extraction.landingai_response,
            carrier_mapping.mappings
        )
        
        return {
            "extraction_id": extraction_id,
            "carrier_id": carrier_id,
            "extracted_data": extracted_data,
            "status": "data_extracted"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data extraction error: {str(e)}")

@app.post("/ingest-data")
async def ingest_data(
    ingest_request: Dict[str, Any],
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Insert extracted data into commission statements database.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Validate required fields
        required_fields = ["extraction_id", "extracted_data"]
        for field in required_fields:
            if field not in ingest_request:
                raise HTTPException(status_code=400, detail=f"Missing field: {field}")
        
        # Create commission statement record
        commission_statement = CommissionStatement(
            extraction_id=ingest_request["extraction_id"],
            policy_number=ingest_request["extracted_data"].get("policy_number"),
            commission_amount=ingest_request["extracted_data"].get("commission_amount"),
            statement_date=ingest_request["extracted_data"].get("statement_date"),
            created_by=user_id
        )
        
        # Save to database
        statement_id = await mapping_service.save_commission_statement(commission_statement)
        
        return {
            "statement_id": statement_id,
            "extraction_id": ingest_request["extraction_id"],
            "status": "data_ingested",
            "message": "Commission statement data saved successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data ingestion error: {str(e)}")

@app.get("/extractions")
async def list_extractions(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    List all extractions for the authenticated user.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Get user's extractions
        extractions = await mapping_service.get_user_extractions(user_id)
        
        return {
            "extractions": extractions,
            "count": len(extractions)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving extractions: {str(e)}")

@app.get("/carriers")
async def list_carriers(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    List all configured carriers and their mappings.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Get all carrier mappings
        carriers = await mapping_service.get_all_carrier_mappings()
        
        return {
            "carriers": carriers,
            "count": len(carriers)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving carriers: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)