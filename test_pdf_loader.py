"""
Test PDF Loader - Debug and validation for PDF parsing.
Run: python test_pdf_loader.py [path/to/test.pdf]
"""

import logging
import sys
from pathlib import Path

# Configure debug logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from app.pdf_parser import parse_pdf, get_page_count, PDFParseError
    from app.config import CHUNK_SIZE, CHUNK_OVERLAP
except ImportError as e:
    logger.error("Import failed: %s. Run: pip install -r requirements.txt", e)
    sys.exit(1)


def test_parse(pdf_path: str | Path) -> None:
    """Parse PDF and print debug info."""
    path = Path(pdf_path)
    if not path.exists():
        logger.error("File not found: %s", path)
        sys.exit(1)

    if path.suffix.lower() != ".pdf":
        logger.error("Not a PDF file: %s", path)
        sys.exit(1)

    logger.info("Testing PDF: %s", path)
    logger.info("Chunk config: size=%d, overlap=%d", CHUNK_SIZE, CHUNK_OVERLAP)

    try:
        page_count = get_page_count(path)
        logger.info("Page count: %d", page_count)

        full_text, chunks = parse_pdf(path)
        logger.info("Full text length: %d chars", len(full_text))
        logger.info("Chunk count: %d", len(chunks))

        for i, c in enumerate(chunks[:3]):
            text_preview = c["text"][:150].replace("\n", " ")
            logger.info("Chunk %d: %d chars, preview: %s...", i, len(c["text"]), text_preview)

        if len(chunks) > 3:
            logger.info("... and %d more chunks", len(chunks) - 3)

        logger.info("SUCCESS: PDF parsed correctly")
    except PDFParseError as e:
        logger.exception("PDF parse error: %s", e)
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error: %s", e)
        sys.exit(1)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python test_pdf_loader.py <path/to/test.pdf>")
        print("Creates a minimal test PDF if none provided.")
        # Create minimal test PDF using PyMuPDF if available
        try:
            import fitz
            test_path = Path(__file__).parent / "uploads" / "test_sample.pdf"
            test_path.parent.mkdir(parents=True, exist_ok=True)
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((72, 72), "Sample PDF for testing. This is page 1.")
            page.insert_text((72, 100), "Key features: Test document, minimal content.")
            doc.save(str(test_path))
            doc.close()
            print(f"Created test PDF: {test_path}")
            test_parse(test_path)
        except ImportError:
            print("Provide a PDF path: python test_pdf_loader.py path/to/file.pdf")
            sys.exit(1)
    else:
        test_parse(sys.argv[1])


if __name__ == "__main__":
    main()
