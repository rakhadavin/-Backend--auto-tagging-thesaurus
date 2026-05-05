from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from models.schemas import DocumentRequest, DocumentResponse
from services.extraction_service import extract_text, clean_text
from services.ai_service import categorize_text
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    confidence_threshold: float = Form(default=60.0),
):
    """Upload a PDF/DOCX/TXT file, extract text, and categorize it."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    allowed_ext = {".pdf", ".docx", ".doc", ".txt", ".md", ".csv"}
    ext = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in allowed_ext:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(allowed_ext)}"
        )

    try:
        file_bytes = await file.read()
        if len(file_bytes) > 20 * 1024 * 1024:  # 20MB limit
            raise HTTPException(status_code=413, detail="File too large (max 20MB)")

        raw_text, page_count = extract_text(file.filename, file_bytes)
        clean = clean_text(raw_text)

        if len(clean) < 20:
            raise HTTPException(
                status_code=422,
                detail="Could not extract meaningful text from the document"
            )

        logger.info(f"Extracted {len(clean)} chars from '{file.filename}' ({page_count} pages)")
        result = categorize_text(clean, confidence_threshold)

        return DocumentResponse(
            success=True,
            filename=file.filename,
            extracted_text_preview=clean[:500] + ("..." if len(clean) > 500 else ""),
            char_count=len(clean),
            page_count=page_count,
            result=result,
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error processing '{file.filename}': {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/categorize", response_model=DocumentResponse)
async def categorize_text_input(request: DocumentRequest):
    """Categorize raw text directly (no file upload needed)."""
    try:
        result = categorize_text(request.text, request.confidence_threshold)
        return DocumentResponse(
            success=True,
            extracted_text_preview=request.text[:500],
            char_count=len(request.text),
            result=result,
        )
    except Exception as e:
        logger.error(f"Categorization error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=list[DocumentResponse])
async def batch_categorize(
    files: list[UploadFile] = File(...),
    confidence_threshold: float = Form(default=60.0),
):
    """Batch upload and categorize multiple documents."""
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="Max 20 files per batch")

    results = []
    for file in files:
        try:
            file_bytes = await file.read()
            raw_text, page_count = extract_text(file.filename, file_bytes)
            clean = clean_text(raw_text)
            result = categorize_text(clean, confidence_threshold)
            results.append(DocumentResponse(
                success=True,
                filename=file.filename,
                extracted_text_preview=clean[:300],
                char_count=len(clean),
                page_count=page_count,
                result=result,
            ))
        except Exception as e:
            logger.error(f"Batch error for '{file.filename}': {e}")
            results.append(DocumentResponse(
                success=False,
                filename=file.filename,
                char_count=0,
                error=str(e),
            ))
    return results
