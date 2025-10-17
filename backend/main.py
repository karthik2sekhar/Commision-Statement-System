from fastapi import FastAPI, File, UploadFile, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import uvicorn
import os
from typing import List, Dict, Any
import uuid
import json
from datetime import datetime

from sqlalchemy.orm import Session
from models.database import engine, Base, get_db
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

# Initialize services (without database dependency)
landingai_service = LandingAIService()
llm_service = LLMService()

@app.get("/")
async def root():
    return {"message": "Commission Statement Extraction System API"}

@app.post("/upload-statement")
async def upload_statement(
    file: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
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
        
        # Save to database using dependency injection
        mapping_service = MappingService(db)
        mapping_service.save_extraction(extraction)
        
        return {
            "extraction_id": extraction_id,
            "filename": file.filename,
            "status": "processed",
            "message": "Document processed successfully"
        }
        
    except Exception as e:
        print(f"ERROR in upload_statement: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

@app.get("/suggest-mappings/{extraction_id}")
async def suggest_mappings(
    extraction_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Use LLM to suggest field mappings from static Landing AI JSON file for testing.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Load static JSON file for testing
        static_file_path = os.path.join(os.path.dirname(__file__), "docs", "HNE_comm_system_response_20251010_155447.json")
        
        if not os.path.exists(static_file_path):
            raise HTTPException(status_code=404, detail="Static test file not found")
        
        with open(static_file_path, 'r', encoding='utf-8') as file:
            landingai_response = json.load(file)
        
        # For testing purposes, use a default carrier_id
        carrier_id = "test_carrier_hne"
        
        # Generate LLM suggestions using the static data
        suggested_mappings = await llm_service.suggest_mappings(landingai_response)
        
        # Return the exact LLM output
        response = {
            "extraction_id": extraction_id,
            "carrier_id": carrier_id,
            "suggested_mappings": suggested_mappings,
            "status": "suggestions_generated_from_static_file"
        }
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Suggestion error: {str(e)}")

@app.post("/confirm-mappings")
async def confirm_mappings(
    mapping_data: Dict[str, Any],
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Save confirmed field mappings to database.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Initialize service
        mapping_service = MappingService(db)
        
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
        mapping_service.save_carrier_mapping(carrier_mapping)
        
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
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Extract structured data using static file and saved mappings for testing.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Load static JSON file for testing
        static_file_path = os.path.join(os.path.dirname(__file__), "docs", "HNE_comm_system_response_20251010_155447.json")
        
        if not os.path.exists(static_file_path):
            raise HTTPException(status_code=404, detail="Static test file not found")
        
        with open(static_file_path, 'r', encoding='utf-8') as file:
            landingai_response = json.load(file)
        
        # For testing purposes, use a default carrier_id
        carrier_id = "test_carrier_hne"
        
        # Initialize services
        mapping_service = MappingService(db)
        extraction_service = ExtractionService()
        
        # Try to get saved mapping from database
        carrier_mapping = mapping_service.get_carrier_mapping(carrier_id)
        
        if not carrier_mapping:
            # Create a mock mapping structure for testing with working field names
            mock_mappings = {
                "mappings": [
                    {
                        "db_field": "policy_number",
                        "source_field": "Member ID",
                        "extraction_path": "markdown_table",
                        "extraction_method": "direct"
                    },
                    {
                        "db_field": "commission_amount", 
                        "source_field": "commission",
                        "extraction_path": "markdown_table",
                        "extraction_method": "currency"
                    },
                    {
                        "db_field": "statement_date",
                        "source_field": "date", 
                        "extraction_path": "markdown_table",
                        "extraction_method": "date_parse"
                    }
                ]
            }
        else:
            mock_mappings = carrier_mapping.mappings
        
        # Extract structured data using the static landingai_response and mappings
        extraction_result = extraction_service.extract_values(
            landingai_response,
            mock_mappings
        )
        
        return {
            "success": True,
            "extracted_data": {
                "extracted_rows": extraction_result.get("extracted_rows", []),
                "total_rows": len(extraction_result.get("extracted_rows", [])),
                "validation": extraction_result.get("validation", {"is_valid": False}),
                "extraction_timestamp": extraction_result.get("extraction_timestamp", datetime.utcnow().isoformat())
            },
            "extraction_id": extraction_id,
            "carrier_id": carrier_id,
            "status": "data_extracted"
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Data extraction error: {str(e)}")

@app.post("/ingest-data")
async def ingest_data(
    ingest_request: Dict[str, Any],
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Insert extracted commission data into database (supports multi-row).
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Extract data from request
        extraction_id = ingest_request.get("extraction_id")
        extracted_rows = ingest_request.get("extracted_rows", [])
        
        # Fallback to single row format for backward compatibility
        if not extracted_rows and "extracted_data" in ingest_request:
            extracted_rows = [ingest_request["extracted_data"]]
        
        if not extraction_id:
            raise HTTPException(status_code=400, detail="Missing extraction_id")
        
        if not extracted_rows:
            raise HTTPException(status_code=400, detail="No data to insert")
        
        # Initialize service
        mapping_service = MappingService(db)
        
        # Insert all rows
        inserted_count = 0
        for idx, row in enumerate(extracted_rows):
            # Convert string date to Python date object
            statement_date = None
            if row.get("statement_date"):
                try:
                    date_str = row.get("statement_date")
                    if isinstance(date_str, str):
                        # Handle ISO format (YYYY-MM-DD)
                        statement_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                except Exception as e:
                    print(f"ERROR: Date conversion failed for '{date_str}': {e}")
                    statement_date = None
            
            # Create commission statement record
            commission_statement = CommissionStatement(
                extraction_id=extraction_id,
                policy_number=row.get("policy_number"),
                commission_amount=float(row.get("commission_amount", 0)) if row.get("commission_amount") else None,
                statement_date=statement_date,  # Now a proper date object
                created_by=user_id
            )
            
            # Save to database
            statement_id = mapping_service.save_commission_statement(commission_statement)
            inserted_count += 1
        
        return {
            "success": True,
            "rows_inserted": inserted_count,
            "extraction_id": extraction_id,
            "status": "data_ingested",
            "message": f"Successfully saved {inserted_count} commission records"
        }
        
    except Exception as e:
        import traceback
        print(f"ERROR in ingest_data: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Data ingestion error: {str(e)}")

@app.get("/extractions")
async def list_extractions(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    List all extractions for the authenticated user.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Initialize service
        mapping_service = MappingService(db)
        
        # Get user's extractions
        extractions = mapping_service.get_user_extractions(user_id)
        
        return {
            "extractions": extractions,
            "count": len(extractions)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving extractions: {str(e)}")

@app.get("/carriers")
async def list_carriers(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """
    List all configured carriers and their mappings.
    """
    try:
        # Verify authentication
        user_id = verify_token(credentials.credentials)
        
        # Initialize service
        mapping_service = MappingService(db)
        
        # Get all carrier mappings
        carriers = mapping_service.get_all_carrier_mappings()
        
        return {
            "carriers": carriers,
            "count": len(carriers)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving carriers: {str(e)}")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)