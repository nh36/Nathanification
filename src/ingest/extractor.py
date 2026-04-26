"""Text extraction from various document formats (PDF, Word, ODT)."""

from pathlib import Path
from typing import Optional
import chardet


def detect_encoding(file_path: Path) -> str:
    """Detect file encoding using chardet."""
    with open(file_path, "rb") as f:
        raw = f.read(10000)
    result = chardet.detect(raw)
    return result.get("encoding", "utf-8") or "utf-8"


def extract_from_pdf(file_path: Path) -> Optional[str]:
    """Extract text from PDF file using pdfplumber."""
    try:
        import pdfplumber
        
        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n\n".join(text_parts) if text_parts else None
    except Exception as e:
        print(f"Warning: Failed to extract PDF {file_path}: {e}")
        return None


def extract_from_docx(file_path: Path) -> Optional[str]:
    """Extract text from Word .docx file."""
    try:
        from docx import Document
        
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs) if paragraphs else None
    except Exception as e:
        print(f"Warning: Failed to extract DOCX {file_path}: {e}")
        return None


def extract_from_doc(file_path: Path) -> Optional[str]:
    """Extract text from legacy Word .doc file.
    
    Requires antiword or similar to be installed.
    Falls back to textract if available.
    """
    import subprocess
    
    # Try antiword first
    try:
        result = subprocess.run(
            ["antiword", str(file_path)],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    
    # Try catdoc as fallback
    try:
        result = subprocess.run(
            ["catdoc", str(file_path)],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    
    print(f"Warning: Could not extract .doc file {file_path}. Install antiword or catdoc.")
    return None


def extract_from_odt(file_path: Path) -> Optional[str]:
    """Extract text from OpenDocument .odt file."""
    try:
        from odf import text as odf_text
        from odf.opendocument import load
        
        doc = load(file_path)
        paragraphs = []
        for p in doc.getElementsByType(odf_text.P):
            text_content = "".join(
                node.data for node in p.childNodes 
                if hasattr(node, "data")
            )
            if text_content.strip():
                paragraphs.append(text_content)
        return "\n\n".join(paragraphs) if paragraphs else None
    except Exception as e:
        print(f"Warning: Failed to extract ODT {file_path}: {e}")
        return None


def extract_from_txt(file_path: Path) -> Optional[str]:
    """Extract text from plain text file with encoding detection."""
    try:
        encoding = detect_encoding(file_path)
        with open(file_path, "r", encoding=encoding, errors="replace") as f:
            return f.read()
    except Exception as e:
        print(f"Warning: Failed to read text file {file_path}: {e}")
        return None


def extract_text(file_path: Path) -> Optional[str]:
    """Extract text from a file based on its extension.
    
    Args:
        file_path: Path to the document file
        
    Returns:
        Extracted text content, or None if extraction fails
    """
    file_path = Path(file_path)
    suffix = file_path.suffix.lower()
    
    extractors = {
        ".pdf": extract_from_pdf,
        ".docx": extract_from_docx,
        ".doc": extract_from_doc,
        ".odt": extract_from_odt,
        ".txt": extract_from_txt,
        ".md": extract_from_txt,
        ".tex": extract_from_txt,
    }
    
    extractor = extractors.get(suffix)
    if extractor:
        return extractor(file_path)
    
    print(f"Warning: Unsupported file format {suffix} for {file_path}")
    return None


def extract_all_from_directory(
    directory: Path,
    extensions: Optional[list[str]] = None
) -> dict[Path, str]:
    """Extract text from all supported files in a directory.
    
    Args:
        directory: Directory to scan
        extensions: List of extensions to include (e.g., ['.pdf', '.docx'])
                   If None, includes all supported formats
    
    Returns:
        Dictionary mapping file paths to extracted text
    """
    if extensions is None:
        extensions = [".pdf", ".docx", ".doc", ".odt", ".txt"]
    
    results = {}
    directory = Path(directory)
    
    for ext in extensions:
        for file_path in directory.rglob(f"*{ext}"):
            if file_path.name.startswith("."):
                continue
            text = extract_text(file_path)
            if text:
                results[file_path] = text
    
    return results
