import re
import io
from pathlib import Path
from utils.logger import get_logger

logger = get_logger(__name__)


def extract_text_from_pdf(file_bytes: bytes) -> tuple[str, int]:
    """Extract text from PDF bytes. Returns (text, page_count)."""
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            pages = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages.append(text.strip())
            return "\n\n".join(pages), len(pdf.pages)
    except ImportError:
        logger.warning("pdfplumber not installed, trying PyMuPDF")

    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        pages = []
        for page in doc:
            pages.append(page.get_text())
        return "\n\n".join(pages), len(doc)
    except ImportError:
        raise RuntimeError(
            "No PDF library available. Install pdfplumber or PyMuPDF:\n"
            "  pip install pdfplumber  OR  pip install pymupdf"
        )


def extract_text_from_docx(file_bytes: bytes) -> tuple[str, int]:
    """Extract text from .docx bytes. Returns (text, page_count)."""
    try:
        import docx
        doc = docx.Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs), 1
    except ImportError:
        raise RuntimeError(
            "python-docx not installed. Run: pip install python-docx"
        )


def extract_text_from_txt(file_bytes: bytes) -> tuple[str, int]:
    """Extract text from plain text file."""
    for encoding in ["utf-8", "latin-1", "cp1252"]:
        try:
            return file_bytes.decode(encoding), 1
        except UnicodeDecodeError:
            continue
    return file_bytes.decode("utf-8", errors="replace"), 1


def extract_text(filename: str, file_bytes: bytes) -> tuple[str, int]:
    """Route to correct extractor based on file extension."""
    ext = Path(filename).suffix.lower()
    logger.info(f"Extracting text from {filename} ({ext}), {len(file_bytes)} bytes")

    if ext == ".pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext in (".docx", ".doc"):
        return extract_text_from_docx(file_bytes)
    elif ext in (".txt", ".md", ".csv"):
        return extract_text_from_txt(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Supported: pdf, docx, txt, md, csv")


def clean_text(text: str) -> str:
    """Clean extracted text: remove artifacts, normalize whitespace."""
    # Remove null bytes and control chars (keep newlines/tabs)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # Collapse excessive whitespace
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse more than 2 consecutive newlines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove lines that are only punctuation/numbers (likely table artifacts)
    lines = text.split("\n")
    lines = [l for l in lines if len(re.sub(r"[^a-zA-Z\u00C0-\u024F\u0080-\u00FF]", "", l)) > 1]
    return "\n".join(lines).strip()


def chunk_text(text: str, max_chars: int = 3000) -> list[str]:
    """Split long text into chunks for AI processing."""
    if len(text) <= max_chars:
        return [text]

    chunks = []
    paragraphs = text.split("\n\n")
    current = ""
    for para in paragraphs:
        if len(current) + len(para) < max_chars:
            current += para + "\n\n"
        else:
            if current:
                chunks.append(current.strip())
            current = para + "\n\n"
    if current:
        chunks.append(current.strip())
    return chunks
