from fastapi import UploadFile, HTTPException
import os
import uuid
import aiofiles
from pathlib import Path
from typing import List

try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False

# File upload configuration
UPLOAD_DIR = "uploads"
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
ALLOWED_MIME_TYPES = ["application/pdf"]
ALLOWED_EXTENSIONS = [".pdf"]

def validate_pdf(file: UploadFile) -> bool:
    """
    Validate that uploaded file is a valid PDF.
    """
    try:
        # Check file extension
        if not file.filename:
            raise HTTPException(status_code=400, detail="Filename is required")
        
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid file type. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
            )
        
        # Check file size (if available)
        if hasattr(file, 'size') and file.size and file.size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        # Check content type
        if file.content_type and file.content_type not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid content type: {file.content_type}"
            )
        
        return True
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"File validation error: {str(e)}")

async def save_upload_file(file: UploadFile, extraction_id: str) -> str:
    """
    Save uploaded file to disk and return the file path.
    """
    try:
        # Create upload directory if it doesn't exist
        upload_path = Path(UPLOAD_DIR)
        upload_path.mkdir(exist_ok=True)
        
        # Generate unique filename
        file_extension = Path(file.filename).suffix.lower()
        unique_filename = f"{extraction_id}_{uuid.uuid4().hex[:8]}{file_extension}"
        file_path = upload_path / unique_filename
        
        # Save file
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        # Additional validation after saving
        await validate_saved_file(file_path)
        
        return str(file_path)
        
    except Exception as e:
        # Clean up file if there was an error
        if 'file_path' in locals() and Path(file_path).exists():
            Path(file_path).unlink()
        raise HTTPException(status_code=500, detail=f"Error saving file: {str(e)}")

async def validate_saved_file(file_path: Path) -> bool:
    """
    Validate saved file using python-magic for MIME type detection.
    """
    try:
        # Check if file exists and has content
        if not file_path.exists():
            raise HTTPException(status_code=400, detail="File was not saved properly")
        
        if file_path.stat().st_size == 0:
            raise HTTPException(status_code=400, detail="File is empty")
        
        if file_path.stat().st_size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File exceeds maximum size limit")
        
        # Use python-magic to detect actual file type
        if MAGIC_AVAILABLE:
            try:
                mime_type = magic.from_file(str(file_path), mime=True)
                if mime_type not in ALLOWED_MIME_TYPES:
                    raise HTTPException(
                        status_code=400,
                        detail=f"File is not a valid PDF. Detected type: {mime_type}"
                    )
            except Exception as e:
                # If python-magic fails, skip MIME type validation
                print(f"Warning: Could not validate MIME type: {str(e)}")
        else:
            print("Warning: python-magic not available, skipping MIME type validation")
        
        return True
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"File validation error: {str(e)}")

def cleanup_old_files(days: int = 30) -> List[str]:
    """
    Clean up uploaded files older than specified days.
    Returns list of deleted files.
    """
    try:
        upload_path = Path(UPLOAD_DIR)
        if not upload_path.exists():
            return []
        
        import time
        current_time = time.time()
        cutoff_time = current_time - (days * 24 * 60 * 60)
        
        deleted_files = []
        
        for file_path in upload_path.iterdir():
            if file_path.is_file():
                file_mtime = file_path.stat().st_mtime
                if file_mtime < cutoff_time:
                    try:
                        file_path.unlink()
                        deleted_files.append(str(file_path))
                    except Exception as e:
                        print(f"Error deleting file {file_path}: {str(e)}")
        
        return deleted_files
        
    except Exception as e:
        print(f"Error during cleanup: {str(e)}")
        return []

def get_file_info(file_path: str) -> dict:
    """
    Get information about an uploaded file.
    """
    try:
        path = Path(file_path)
        if not path.exists():
            return {"error": "File not found"}
        
        stat = path.stat()
        
        return {
            "filename": path.name,
            "size": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "created": stat.st_ctime,
            "modified": stat.st_mtime,
            "exists": True
        }
        
    except Exception as e:
        return {"error": str(e), "exists": False}